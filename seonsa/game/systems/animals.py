"""동물과 사냥: 토끼·사슴이 돌아다니다 사람을 알아채면 도망간다. 활로 쏘거나 무기로 잡는다.

동물 종류와 능력치는 data/animals.json.
"""
import math
import random

from ..config import B, ANIMALS
from ..entities import Animal, Grave
from ..terrain import W, H, WATER, CLIFF, MEADOW, FOREST, GRAVEL, DEN, WRECK, river_x, river_w, in_wreck, dist, clamp


class AnimalSystem:
    COMMANDS = {
        "shoot": ("_cmd_shoot", True),
    }

    def _cmd_shoot(self, p, msg):
        return self._shoot(p, msg.get("id"))

    def init_animals(self):
        self.animals = {}
        self._animal_acc = 0.0
        rng = random.Random(self.seed + 7)
        # 강가 진흙
        for _ in range(140):
            y = rng.uniform(60, H - 60)
            side = rng.choice((-1, 1))
            x = river_x(y) + side * (river_w(y) / 2 + rng.uniform(0.5, 4))
            if self.cell(x, y) in (GRAVEL, MEADOW, FOREST) and not in_wreck(x, y):
                self._add_res("clay", x, y)
        for kind, a in ANIMALS.items():
            for _ in range(a["pop"]):
                self._spawn_animal(kind, rng)

    def _spawn_animal(self, kind, rng=None, far_from_people=False, near_people=False):
        if near_people:   # 재미 시험: r34 462일째 마을 둘레가 사냥으로 비어 육포 고기 찾아 600m 넘게 세 번 오감 → 다시 나타나는 짐승 몫 일부는 사람(봇 아님) 곁 사냥 갈 만한 거리에
            nr = getattr(self, "_near_rng", None) or random.Random(self.seed + 71)   # 본 난수(self.rng) 차례는 건드리지 않는다
            self._near_rng = nr
            hum = [p for p in self.people.values() if p.present and p.bot is None]
            if hum and nr.random() < B["hunt.near_spawn"]:
                p = nr.choice(hum)
                for _ in range(40):
                    r, ang = nr.uniform(B["hunt.near_min"], max(B["hunt.near_min"], B["hunt.near_max"])), nr.uniform(0, math.tau)
                    x, y = p.x + math.cos(ang) * r, p.y + math.sin(ang) * r
                    if not (60 <= x <= W - 60 and 60 <= y <= H - 60):
                        continue
                    c = self.cell(x, y)
                    if kind in ("rabbit", "pheasant", "horse") and c != MEADOW:
                        continue
                    if kind == "deer" and c not in (MEADOW, FOREST):
                        continue
                    if kind == "boar" and (c != FOREST or dist(x, y, *DEN) < 120):
                        continue
                    if kind == "bear":
                        break   # 곰은 깊은 숲에만
                    if in_wreck(x, y) or any(dist(x, y, q.x, q.y) < 80 for q in self.people.values() if q.present):
                        continue
                    a = Animal(self.nid(), kind, x, y)
                    self.animals[a.id] = a
                    return a
        rng = rng or self.rng
        for _ in range(60):
            x, y = rng.uniform(60, W - 60), rng.uniform(60, H - 60)
            c = self.cell(x, y)
            if kind in ("rabbit", "pheasant", "horse") and c != MEADOW:
                continue
            if kind == "deer" and c not in (MEADOW, FOREST):
                continue
            if kind == "boar" and (c != FOREST or dist(x, y, *DEN) < 120):
                continue
            if kind == "bear" and (c != FOREST or dist(x, y, *DEN) < 150 or dist(x, y, *WRECK) < B["bear.far"]):   # 반달곰: 깊은 숲
                continue
            if far_from_people and any(dist(x, y, p.x, p.y) < 80 for p in self.people.values() if p.present):
                continue
            a = Animal(self.nid(), kind, x, y)
            self.animals[a.id] = a
            return a
        return None

    def _step_animals(self, dt):
        t = self.t
        for a in list(self.animals.values()):
            spec = ANIMALS.get(a.kind)
            if spec is None:
                continue
            if a.kind == "boar" and self._boar_step(a, spec, dt):   # 멧돼지: 건드리면 들이받는다 (boar.py)
                continue
            if a.kind == "bear" and self._bear_step(a, spec, dt):   # 반달곰: 겨울잠, 꿀 냄새, 덮치기 (bear.py)
                continue
            threat = None
            far = spec["notice_run"] * max(1.0, B["jcg.notice"]) * max(1.0, B["season.winter_animal_notice"]) + 1.0   # 이보다 멀면 무엇을 해도 못 알아챈다 (계산 아끼기)
            for p in self.people.values():
                if not p.active:
                    continue
                d = dist(p.x, p.y, a.x, a.y)
                if d > far:
                    continue
                running = p.run and abs(p.mx) + abs(p.my) > 0
                r = spec["notice_run"] if running else spec["notice_walk"]
                if self.season == "겨울":
                    r *= B["season.winter_animal_notice"]   # 겨울 짐승은 겁이 많다: 창보다 활이 낫다
                if not running and math.hypot(p.mx, p.my) <= B["hunt.sneak_input"]:
                    r *= B["hunt.sneak_mul"]
                r *= self.kkw_notice(a, p)   # 꿩피리로 꾀어 온 꿩 (kkwong.py)
                r *= self.jcg_notice(a, p)   # 재채기 (jaechaegi.py)
                r *= self.slk_notice(a, p)   # 소금 핥는 사슴 (sogeum.py)
                if spec.get("calm") and p.has(spec["calm"]):
                    r *= B["horse.calm"]   # 들말은 콩을 쥔 사람을 덜 무서워한다 (horse.py)   # 살금살금(조이스틱 살짝·C 키)이나 가만히 있으면 잘 못 알아챈다
                if d < r:
                    threat = p
                    break
            if threat is None:
                for tg in self.tigers.values():
                    if dist(tg.x, tg.y, a.x, a.y) < 25:
                        threat = tg
                        break
            if threat is not None:
                a.flee_until = t + 3.0
                a.flee_dir = math.atan2(a.y - threat.y, a.x - threat.x) + self.rng.uniform(-0.5, 0.5)
                a.lure_until = 0.0   # 놀라면 꿩피리에도 안 속는다
            if t < a.flee_until:
                speed = spec["speed"]
                ang = a.flee_dir
            else:
                lw = self.kkw_wander(a) or self.slk_wander(a)   # 꿩피리 소리 난 쪽으로 (kkwong.py), 소금 바위로 (sogeum.py)
                if lw:
                    a.wander = lw
                    if dist(a.x, a.y, *lw) < 1.5:
                        continue
                elif t < a.rest_until:
                    continue
                if not lw and (not a.wander or dist(a.x, a.y, *a.wander) < 1.5):
                    a.wander = (clamp(a.x + self.rng.uniform(-30, 30), 40, W - 40),
                                clamp(a.y + self.rng.uniform(-30, 30), 40, H - 40))
                    a.rest_until = t + self.rng.uniform(2, 8)
                    continue
                ang = math.atan2(a.wander[1] - a.y, a.wander[0] - a.x)
                speed = B["hunt.wander_speed"]
            nx, ny = a.x + math.cos(ang) * speed * dt, a.y + math.sin(ang) * speed * dt
            if self.cell(nx, ny) in (CLIFF, WATER):
                a.flee_dir += 1.2
                a.wander = None
                continue
            a.x, a.y, a.facing = nx, ny, ang
        self._animal_acc += dt
        if self._animal_acc > B["hunt.respawn_every"] * (B["season.winter_animal_respawn"] if self.season == "겨울" else 1):   # 겨울엔 짐승도 드물다
            self._animal_acc = 0
            for kind, spec in ANIMALS.items():
                n = sum(1 for a in self.animals.values() if a.kind == kind)
                if n < spec["pop"]:
                    self._spawn_animal(kind, far_from_people=True, near_people=True)

    def _drop_arrow(self, x, y, item="화살"):
        """쏜 화살은 땅에 꽂힌다: 주워서 다시 쓴다 (곁에 떨어진 화살이 있으면 거기에 모은다)"""
        for g in self.graves.values():
            if g.name is None and g.inv.get(item) and dist(g.x, g.y, x, y) < 2.5:
                g.inv[item] += 1
                self.graves_changed = True
                return
        g = Grave.bundle(self.nid(), x, y, {item: 1})
        self.graves[g.id] = g
        self.graves_changed = True

    def _hit_animal(self, p, a, dmg, arrow=False):
        spec = ANIMALS.get(a.kind, {"name": a.kind, "meat": 0, "hide": 0})
        a.hp -= dmg
        a.flee_until = self.t + 4
        a.flee_dir = math.atan2(a.y - p.y, a.x - p.x)
        if a.kind == "bear" and a.hp > 0:   # 반달곰도 성나서 덮친다
            return self.bear_hurt(p, a)
        if a.kind == "boar" and a.hp > 0:   # 멧돼지는 달아나지 않고 성나서 들이받는다
            a.flee_until = 0.0
            a.angry_at, a.angry_until = p.id, self.t + B["boar.angry_time"]
            if a.hp <= B["boar.flee_hp"]:
                a.flee_until = self.t + 6
            return p.say("멧돼지가 꽥 소리를 지르며 성이 났다! " + ("피를 흘리며 달아난다!" if a.hp <= B["boar.flee_hp"] else "들이받으러 온다!"), "danger")
        if a.hp > 0:
            p.say(f"{spec['name']}이(가) 다쳐서 달아난다!", "warn")
            return
        del self.animals[a.id]
        loot = {k: v for k, v in (("생고기", spec["meat"]), ("가죽", spec["hide"])) if v}
        if spec.get("bone"):
            loot["뼈"] = spec["bone"]
        if spec.get("feather"):   # 꿩: 깃털 (깃 화살 재료)
            loot["깃털"] = spec["feather"]
            p.pheasants = getattr(p, "pheasants", 0) + 1
        if a.kind == "bear":
            loot["곰가죽"] = 1
            p.bear_kills = getattr(p, "bear_kills", 0) + 1
            self.broadcast(f"{p.name}이(가) 반달곰을 잡았다! 온 마을이 술렁인다.", "legend")
        if a.kind == "boar":
            loot["엄니"] = 1
            p.boar_kills = getattr(p, "boar_kills", 0) + 1
            p.boar_kill_t = self.t
            self.pig_piglet(p, a, loot)   # 봄·여름엔 새끼 (pigpen.py)
        if arrow:
            loot[arrow if isinstance(arrow, str) else "화살"] = 1   # 잡은 짐승에서 화살도 빼 온다
            p.bow_kills = getattr(p, "bow_kills", 0) + 1
            if p.has("각궁"):
                p.gak_kills = getattr(p, "gak_kills", 0) + 1
        g = Grave.bundle(self.nid(), a.x, a.y, loot)
        self.graves[g.id] = g
        self.graves_changed = True
        p.say(f"{spec['name']}을(를) 잡았다! " + ("고기와 고운 깃털을 챙기자." if spec.get("feather") else "고기와 가죽" + ("과 뼈" if spec.get("bone") else "") + "를 챙기자."), "good")
        p.hunts = getattr(p, "hunts", 0) + 1
        if arrow and self.riding(p):   # 말 위에서 쏘아 잡았다
            p.mounted_kills = getattr(p, "mounted_kills", 0) + 1
            if p.mounted_kills == 1 and not p.bot:
                p.say("말을 달리며 시위를 당겨 짐승을 잡았다! 무덤 벽화 속 사냥꾼 같다.", "good")
        if getattr(p, "tower_looks", 0) > 0:   # 망루에서 살핀 뒤 잡은 짐승 (망루 장)
            p.tower_hunt = getattr(p, "tower_hunt", 0) + 1
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {spec['name']}을(를) 잡았다.", p.x, p.y)

    def _shoot(self, p, aid=None):
        if not p.has("활"):
            return p.say("활이 없다.")
        shaft = "깃 화살" if p.has("깃 화살") else "화살"   # 깃을 단 화살이 있으면 그것부터 (곧게 날아 잘 맞는다)
        if not p.has(shaft) and p.has("독화살"):   # 독화살뿐이면 그것으로 (dokhwasal.py)
            shaft = "독화살"
        if not p.has(shaft):
            return p.say("화살이 없다.")
        if p.action:
            return
        gak = p.has("각궁")   # 쉰한째 장 각궁: 멀리, 세게, 잘 맞는다
        mounted = self.riding(p)   # 말 위에서 쏘면 멀리 본다 (예순둘째 장 "말 위의 활", horse.py)
        best, bd = None, B["hunt.bow_range"] * (B["gak.range"] if gak else 1.0) * (B["horse.bow_range"] if mounted else 1.0)
        aimed = self.animals.get(aid) if aid is not None else None
        if aimed is not None and dist(aimed.x, aimed.y, p.x, p.y) < bd:   # 누른 짐승을 노린다
            best, bd = aimed, dist(aimed.x, aimed.y, p.x, p.y)
        for a in (() if best is not None else self.animals.values()):
            d = dist(a.x, a.y, p.x, p.y)
            if d < bd:
                best, bd = a, d
        for tg in self.tigers.values():
            d = dist(tg.x, tg.y, p.x, p.y)
            if d < bd:
                best, bd = tg, d
        shaft = self.dok_shaft(p, best, shaft)   # 호랑이·곰·멧돼지엔 독화살부터 (dokhwasal.py)
        p.take(shaft)
        p.action = {"kind": "swing", "end": self.t + 0.8, "dur": 0.8, "x": p.x, "y": p.y}
        if best is None:
            return p.say("쏠 만한 게 보이지 않는다. 화살 하나를 잃었다.")
        p.facing = math.atan2(best.y - p.y, best.x - p.x)
        self.broadcast("", "fx", p.x, p.y, 60, fx="arrow", x=p.x, y=p.y, x3=best.x, y3=best.y)
        chance = B["hunt.bow_accuracy"] + self.archery_bonus(p) + (B["gak.acc"] if gak else 0.0) + (B["feather.acc"] if shaft == "깃 화살" else 0.0) - bd / B["hunt.bow_falloff"]   # 과녁에서 익힌 활 솜씨만큼 더 맞는다
        if self.rng.random() > chance:
            ang = math.atan2(best.y - p.y, best.x - p.x)
            if isinstance(best, Animal):
                best.flee_until = self.t + 3
                best.flee_dir = ang
            if self.rng.random() < B["hunt.arrow_recover"]:
                over = self.rng.uniform(1.5, 4)
                self._drop_arrow(best.x + math.cos(ang) * over, best.y + math.sin(ang) * over, shaft)
                return p.say("빗나갔다! 화살이 저 너머 땅에 꽂혔다. 주워 오자.", "warn")
            return p.say("빗나갔다! 화살이 덤불 속으로 사라졌다.", "warn")
        if isinstance(best, Animal):
            if gak:
                p.gak_hits = getattr(p, "gak_hits", 0) + 1
            if shaft == "깃 화살":
                p.feather_hits = getattr(p, "feather_hits", 0) + 1
            if mounted:
                p.mounted_hits = getattr(p, "mounted_hits", 0) + 1
            self._hit_animal(p, best, B["hunt.arrow_animal"] * (B["gak.dmg"] if gak else 1.0), arrow="화살" if shaft == "독화살" else shaft)
            if best.id in self.animals:
                self.dok_hit(p, best, shaft)
        else:
            best.hp -= B["hunt.arrow_tiger"] * (B["gak.dmg"] if gak else 1.0)
            if best.hp <= 0:
                self._kill_tiger(p, best)
            else:
                self._tiger_flee(best, p, B["hunt.arrow_tiger_flee"])
                p.say("화살이 호랑이에게 꽂혔다!", "good")
                self.dok_hit(p, best, shaft)
