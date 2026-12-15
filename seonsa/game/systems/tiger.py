"""호랑이: 해가 지면 깨어나 불빛 밖 혼자인 사람을 노린다.
배회 → 다가옴 → 숨소리 경고하며 맴돌기 → 덮치기. 불빛·횃불·열차 칸·움막·무리 안은 안전.
"""
import math

from ..config import B
from ..entities import Tiger, Grave
from .village import struct_role
from ..terrain import W, H, WATER, CLIFF, CAMP, DEN, in_wreck, dist, clamp


class TigerSystem:
    # ── 밤이 시작되고 끝날 때 ──
    def on_dusk(self):
        n = min(B["tiger.max"], B["tiger.base_count"] + self.night_index // B["tiger.extra_every"])   # 재미 시험 88: 151번째 밤엔 76마리가 1분 간격으로 깨어 "낮게 우는 소리"가 낮까지 이어졌고, 늦게 온 새 사람은 첫날 밤부터 수십 마리를 만났다 → 상한
        for i in range(n):
            tg = Tiger(self.nid(), DEN[0] + i * 15, DEN[1])
            tg.state_t = self.t + B["tiger.wake_delay"] + i * B["tiger.wake_stagger"]
            tg.state = "waking"
            self.tigers[tg.id] = tg

    def on_dawn(self):
        for tg in self.tigers.values():
            if tg.state == "trapped":   # 함정에 빠진 호랑이는 새벽에도 못 나간다 (시간이 다 되면 부수고 달아난다)
                continue
            tg.state, tg.target = "home", None

    def _tiger_flee(self, tg, from_p, secs):
        if tg.state == "trapped":   # 구덩이에 빠졌으면 맞아도 달아나지 못한다
            return
        tg.state = "flee"
        tg.state_t = self.t + secs
        tg.target = None
        tg.flee_from = (from_p.x, from_p.y)

    def _kill_tiger(self, p, tg):
        hide_to = p
        if tg.state == "trapped":
            s = self.structs.get(getattr(tg, "trap", None))
            owner = self.people.get(s.owner) if s else None
            self.tiger_killed_in_trap(p, tg)
            if owner and owner is not p and p.bot:   # 이웃이 내 덫의 호랑이를 잡아 주면 가죽은 덫 주인에게 가져다준다
                hide_to = owner
                owner.out.append({"k": "good", "m": f"{self.label_for(owner, p)}이(가) 내 함정에 빠진 호랑이를 함께 잡고 가죽을 건네주었다!"})
        self.tigers.pop(tg.id, None)
        p.kills += 1
        if not hide_to.add("호랑이 가죽") and not p.add("호랑이 가죽"):   # 재미 시험 120: 짐이 꽉 차 가죽이 소리 없이 사라져 13장 이야기가 막힘 → 땅에 둔다
            g = Grave.bundle(self.nid(), tg.x, tg.y, {"호랑이 가죽": 1})
            self.graves[g.id] = g
            self.graves_changed = True
            p.say("짐이 꽉 차 호랑이 가죽을 그 자리에 내려 두었다. 짐을 덜고 주워 가자.", "warn")
        self.broadcast(f"{p.name}이(가) 호랑이를 쓰러뜨렸다!", "legend")
        for o in self.people.values():
            o.known.add(p.id)

    def _tiger_move(self, tg, tx, ty, speed, dt):
        dx, dy = tx - tg.x, ty - tg.y
        d = math.hypot(dx, dy)
        if d < 0.01:
            return d
        step = min(d, speed * dt * (0.55 if self.cell(tg.x, tg.y) == WATER else 1.0) * self.dok_slow(tg))   # 독화살 (dokhwasal.py)
        nx, ny = tg.x + dx / d * step, tg.y + dy / d * step
        # 불빛 안으로는 들어가지 않는다
        for f in self.light_fires():
            fd = dist(nx, ny, f.x, f.y)
            r = f.radius + 0.5
            if fd < r:
                nx = f.x + (nx - f.x) / max(fd, 0.01) * r
                ny = f.y + (ny - f.y) / max(fd, 0.01) * r
        nx, ny = self.torchpost_push(tg, nx, ny)   # 타는 횃대 불빛도
        fr = B["village.fence_radius"] + 0.6
        for s in self.structs.values():
            if struct_role(s.kind) == "fence":
                fd = dist(nx, ny, s.x, s.y)
                if fd < fr:
                    nx = s.x + (nx - s.x) / max(fd, 0.01) * fr
                    ny = s.y + (ny - s.y) / max(fd, 0.01) * fr
        keep = B["tiger.torch_keepaway"]
        for p in self.people.values():
            if p.active and p.torch > 0:
                pd = dist(nx, ny, p.x, p.y)
                if pd < keep:
                    nx = p.x + (nx - p.x) / max(pd, 0.01) * keep
                    ny = p.y + (ny - p.y) / max(pd, 0.01) * keep
        if self.cell(nx, ny) != CLIFF and not in_wreck(nx, ny):
            tg.x, tg.y = nx, ny
        tg.facing = math.atan2(dy, dx)
        return d

    def _tiger_pick(self, tg):
        best, bd = None, B["tiger.smell_range"]   # 혼자 다니는 사람은 멀리서도 냄새를 맡는다
        for p in self.people.values():
            if not p.active or self.is_safe(p) or getattr(p, "grace_until", 0) > self.t:   # 막 다시 들어온 사람은 잠깐 (away.py)
                continue
            d = dist(p.x, p.y, tg.x, tg.y) * self.snh_far(p)   # 서낭당 (seonang.py)
            if d < bd:
                best, bd = p, d
        return best

    def _step_tigers(self, dt):
        for tg in list(self.tigers.values()):
            self._step_tiger(tg, dt)

    def _step_tiger(self, tg, dt):
        t = self.t
        if tg.state == "waking":
            if t >= tg.state_t:
                tg.state = "prowl"
                if getattr(self, "_growl_far_night", None) != self.night_index:   # 재미 시험: 호랑이 여섯이 차례로 깨며 해 질 녘마다 같은 말 여섯 번 → 밤에 한 번
                    self._growl_far_night = self.night_index
                    self.broadcast("멀리 숲에서 낮게 우는 소리가 들린다.", "growl_far", snd="growl_far")
            return
        if tg.state == "home":
            # 새벽에 굴로 돌아간다. 불빛·열차에 막혀 낮까지 남는 일이 없도록 장애물을 무시하고,
            # 아무도 보지 않는 곳에 오면 숲으로 사라진다.
            dx, dy = DEN[0] - tg.x, DEN[1] - tg.y
            d = math.hypot(dx, dy)
            if d > 0.01:
                step = min(d, B["tiger.home_speed"] * dt)
                tg.x += dx / d * step
                tg.y += dy / d * step
                tg.facing = math.atan2(dy, dx)
            seen = any(p.active and dist(p.x, p.y, tg.x, tg.y) < 30 for p in self.people.values())
            if d < 3 or not seen:
                del self.tigers[tg.id]
            return
        if tg.state == "flee":
            fx, fy = getattr(tg, "flee_from", DEN)
            ang = math.atan2(tg.y - fy, tg.x - fx)
            self._tiger_move(tg, tg.x + math.cos(ang) * 10, tg.y + math.sin(ang) * 10, B["tiger.flee_speed"], dt)
            if t >= tg.state_t:
                tg.state = "prowl"
            return
        if tg.state == "fed":
            self._tiger_move(tg, *DEN, 3.0, dt)
            if t >= tg.state_t:
                tg.state = "prowl"
            return

        if tg.state == "trapped":
            return self.step_tiger_trapped(tg, dt)
        if tg.state == "lured":
            return self.step_tiger_lured(tg, dt)
        target = self.people.get(tg.target) if tg.target else None
        if target and (not target.active or self.is_safe(target) or getattr(target, "grace_until", 0) > self.t):
            if target.active and tg.state in ("stalk", "charge"):
                target.say("호랑이가 낮게 으르렁거리며 물러난다.", "warn")
            target = None
            tg.target = None
            tg.state = "prowl"
            tg.wander = None
        if tg.state == "prowl":
            if not target and self.rng.random() < dt * B["tiger.pick_rate"]:
                bait = self.tiger_lure(tg)   # 미끼 냄새가 사람 냄새보다 먼저
                if bait:
                    tg.state, tg.lure = "lured", bait.id
                    return
            if not target and self.rng.random() < dt * B["tiger.pick_rate"]:
                target = self._tiger_pick(tg)
                if target:
                    tg.target = target.id
                    tg.state = "approach"
            if not target:
                if not tg.wander or dist(tg.x, tg.y, *tg.wander) < 4 or self.t > getattr(tg, "wander_until", 0):
                    tg.wander_until = self.t + 25
                    # 사람 사는 곳 근처를 맴돈다
                    cx, cy = CAMP
                    alive = [p for p in self.people.values() if p.active]
                    if alive and self.rng.random() < 0.7:
                        q = self.rng.choice(alive)
                        cx, cy = q.x, q.y
                    a = self.rng.random() * math.tau
                    r = 30 + self.rng.random() * 40
                    tg.wander = (clamp(cx + math.cos(a) * r, 40, W - 40), clamp(cy + math.sin(a) * r, 40, H - 40))
                self._tiger_move(tg, *tg.wander, B["tiger.prowl_speed"], dt)
            return
        if not target:
            tg.state = "prowl"
            return
        d = dist(tg.x, tg.y, target.x, target.y)
        if tg.state == "approach":
            self._tiger_move(tg, target.x, target.y, B["tiger.approach_speed"], dt)
            if d < B["tiger.stalk_range"]:
                tg.state = "stalk"
                tg.state_t = t + self.rng.uniform(B["tiger.stalk_min"], B["tiger.stalk_max"])
                tg.circle_dir = self.rng.choice((-1, 1))
                if t - getattr(tg, "growl_t", -1e9) > B["tiger.growl_gap"]:   # 재미 시험 10: 불가에서 다가섰다 물러서기를 되풀이하며 2초에 서른 번 울렸다
                    tg.growl_t = t
                    # 듣는 사람마다 간격: 호랑이 여럿이 맴돌면 2초에 일곱 번 "숨소리"가 쏟아졌다 (재미 시험 39)
                    for o in self.people.values():
                        gap = B["tiger.growl_gap"] if o is target else B["tiger.growl_other_gap"]   # 재미 시험 96: 노림받지 않는 곁 사람에게 "어둠 속 숨소리"가 밤새 30초마다 (하루 30번) → 2분에 한 번
                        if not o.alive or o.waiting_train or (o is not target and dist(o.x, o.y, tg.x, tg.y) > 40) or t - getattr(o, "growl_heard", -1e9) < gap:
                            continue
                        o.growl_heard = t
                        if self.gwj_deaf(o):   # 귀지로 먹먹한 귀 (gwiji.py)
                            continue
                        if o is target:
                            o.out.append({"k": "growl", "m": "가까운 풀숲에서 낮은 숨소리가 들린다... 뭔가 지켜보고 있다.",
                                          "snd": "growl", "x": tg.x, "y": tg.y})
                        else:
                            o.out.append({"k": "growl", "m": "어둠 속에서 짐승 숨소리가 들린다.", "snd": "growl", "x": tg.x, "y": tg.y})
                for o in self.people.values():
                    if o.bot and dist(o.x, o.y, tg.x, tg.y) < 45:
                        o.bot.on_tiger(tg)
        elif tg.state in ("stalk", "charge") and self.dog_scares_tiger(tg, target, dt):
            return
        elif tg.state in ("stalk", "charge") and self.jade_scares_tiger(tg, target, dt):
            return
        elif tg.state in ("stalk", "charge") and self.daljip_scares_tiger(tg, target, dt):   # 달집 액막이 (daljip.py)
            return
        elif tg.state == "stalk":
            ang = math.atan2(tg.y - target.y, tg.x - target.x) + tg.circle_dir * 0.6
            want = B["tiger.circle_dist"]
            self._tiger_move(tg, target.x + math.cos(ang) * want, target.y + math.sin(ang) * want,
                             B["tiger.stalk_speed"], dt)
            if t >= tg.state_t and any(o is not tg and o.state == "charge" and o.target == tg.target for o in self.tigers.values()):
                tg.state_t = t + self.rng.uniform(2, 4)   # 재미 시험 48: 불이 꺼진 새벽 호랑이 셋이 한꺼번에 덮쳐 한 숨에 쓰러졌다 → 한 사람은 한 마리씩만 덮친다
            elif t >= tg.state_t:
                tg.state = "charge"
                tg.state_t = t + B["tiger.charge_time"]
                target.out.append({"k": "danger", "m": "호랑이가 덮쳐 온다! 불빛으로 뛰거나 맞서라!", "snd": "roar"})
        elif tg.state == "charge":
            self._tiger_move(tg, target.x, target.y, B["tiger.charge_speed"], dt)
            if d < 1.5 and t >= tg.cool:
                tg.cool = t + B["tiger.bite_cooldown"]
                self.beast_hit(target, B["tiger.bite_damage"])
                target.action = None
                self.broadcast("호랑이가 누군가를 덮쳤다!", "attack", target.x, target.y, 40, snd="roar")
                target.out.append({"k": "hurt", "m": "호랑이에게 물렸다!", "snd": "hit"})
                if self.shd_startle(tg, target):   # 방패로 받아 냈다 (bangpae.py)
                    pass
                elif target.hp <= 0:
                    self._down(target, "호랑이")
                    tg.state = "fed"
                    tg.state_t = t + B["tiger.fed_time"]
                    tg.target = None
                else:
                    tg.state = "stalk"
                    tg.state_t = t + self.rng.uniform(3, 5)
            elif t >= tg.state_t:
                tg.state = "stalk"
                tg.state_t = t + self.rng.uniform(3, 6)
