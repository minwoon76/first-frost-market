"""고인돌 (열여섯째 장 "고인돌").

- 바위 지대와 들판에 집채만 한 **큰 돌**(Struct "큰 돌", 주인 없음)이 놓여 있다.
- **밧줄**과 **굴림목** B["dolmen.rollers"]개가 있으면 큰 돌을 끌 수 있다 (명령 haul). 끈 사람이 "앞잡이"가 되고,
  돌은 앞잡이의 집(없으면 마을 깃발) 쪽으로 움직인다. 혼자 끌면 아주 느리고, 곁에서 함께 끄는 사람이 많을수록
  훨씬 빨라진다 (n ** dolmen.team_pow). 곁의 주민들도 "영차!" 소리를 듣고 거들러 온다. 강은 얼었을 때만 건넌다.
- 집 곁(B["dolmen.arrive"])에 닿으면 받침돌(돌)과 진흙으로 **고인돌**을 세운다 (명령 dolmen_raise).
- 고인돌 앞에서 익힌 음식을 올려 **제사**를 지내면 (하루 한 번, 명령 dolmen_rite) 둘레 사람들이 기뻐하고,
  그날 밤 B["dolmen.ward_range"] 안으로 다가오는 호랑이가 물러난다 (조상이 지켜 준다).
큰 돌 짐 inv: "앞잡이" = 끄는 사람 id, "닿음" = 1(집 곁에 닿음). 고인돌 짐 inv: "제사" = 지낸 날, "지킴" = 지켜 주는 끝 시각.
"""
import math
import random

from ..config import B
from ..entities import Struct
from ..terrain import dist, in_wreck, CAMP, W, H, CELL, GN, WATER, CLIFF, ROCK, MEADOW
from .village import struct_role

STONE, DOLMEN = "큰 돌", "고인돌"
RITE_FOODS = ("쌀밥", "구운 물고기", "구운 고기", "콩조밥", "조 죽", "고기 국", "육포", "열매")


class DolmenSystem:
    COMMANDS = {
        "haul": ("_cmd_haul", True),
        "dolmen_raise": ("_cmd_dolmen_raise", True),
        "dolmen_rite": ("_cmd_dolmen_rite", True),
    }

    def init_dolmen(self):
        self._dolmen_acc = 0.0
        self._stones_ok = False

    # ── 큰 돌 놓기: 세계에 큰 돌이 하나도 없으면 (새 세계든 예전 저장이든) 한 번 놓는다 ──
    def _gen_stones(self):
        self._stones_ok = True
        if any(s.kind in (STONE, DOLMEN) for s in self.structs.values()):
            return
        rng = random.Random(self.seed + 1616)

        def ok(x, y):
            return (0 < x < W and 0 < y < H and self.cell(x, y) not in (WATER, CLIFF) and not in_wreck(x, y)
                    and all(dist(s.x, s.y, x, y) > 12 for s in self.structs.values())
                    and dist(x, y, *CAMP) > 35)
        for k in range(5):   # 도착 지점에서 걸어갈 만한 곳에 몇 개
            for _try in range(60):
                a, r = rng.random() * math.tau, 55 + rng.random() * 90
                x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
                if ok(x, y):
                    self._add_stone(x, y)
                    break
        n = 0
        for _try in range(4000):
            if n >= int(B["dolmen.world_stones"]):
                break
            gx, gy = rng.randrange(GN), rng.randrange(GN)
            if self.terrain[gy][gx] not in (ROCK, MEADOW):
                continue
            x, y = (gx + rng.random()) * CELL, (gy + rng.random()) * CELL
            if ok(x, y):
                self._add_stone(x, y)
                n += 1
        self.structs_changed = True

    def _stones_near_camp(self):
        """재미 시험: r34 382일째 — 앞 사람들이 도착 지점 둘레 큰 돌을 다 끌어가 새 사람에게 가장 가까운 돌이 274m (혼자 끌면 하루 가까이).
        도착 지점 둘레(dolmen.near_r)에 아무도 안 쓴 큰 돌이 dolmen.near_keep 개보다 적으면 하나를 새로 놓는다 (산사태로 굴러온 바위)."""
        keep, rr = int(B["dolmen.near_keep"]), B["dolmen.near_r"]
        free = sum(1 for s in self.structs.values() if s.kind == STONE and s.owner is None and not s.inv
                   and dist(s.x, s.y, *CAMP) < rr)
        if free >= keep:
            return
        rng = random.Random(self.seed * 31 + self.day_no)
        for _try in range(80):
            a, r = rng.random() * math.tau, rr * (0.4 + 0.55 * rng.random())
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if (0 < x < W and 0 < y < H and self.cell(x, y) not in (WATER, CLIFF) and not in_wreck(x, y)
                    and all(dist(s.x, s.y, x, y) > 12 for s in self.structs.values())):
                self._add_stone(x, y)
                self.structs_changed = True
                return

    def _add_stone(self, x, y):
        s = Struct(self.nid(), STONE, round(x, 1), round(y, 1), None)
        self.structs[s.id] = s
        return s

    def haul_dest(self, p):
        """큰 돌을 끌어 갈 곳: 내 집, 없으면 우리 마을 깃발"""
        best = None
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                if not best or dist(s.x, s.y, p.x, p.y) < dist(best[0], best[1], p.x, p.y):
                    best = (s.x, s.y)
        if not best and getattr(p, "village", None) in self.villages:
            v = self.villages[p.village]
            best = (v["x"], v["y"])
        return best

    def _leader(self, s):
        lid = s.inv.get("앞잡이")
        o = self.people.get(lid) if lid is not None else None
        if o and o.alive and o.active and self.t - getattr(o, "pull_t", -1e9) < B["dolmen.lead_keep"]:
            return o
        return None

    # ── 끌기 ──
    def _cmd_haul(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["dolmen.reach"])
        if not s or s.kind != STONE:
            return p.say("큰 돌 곁에서 끌 수 있다.")
        if s.inv.get("닿음"):
            return p.say("돌이 이미 자리에 닿았다. 받침돌을 괴어 고인돌을 세우자.")
        lead = self._leader(s)
        if not lead or lead is p:
            if not p.has("밧줄") or p.inv.get("굴림목", 0) < int(B["dolmen.rollers"]):
                if lead is None:
                    return p.say(f"밧줄 하나와 굴림목 {int(B['dolmen.rollers'])}개가 있어야 큰 돌을 끌 수 있다.")
            if not self.haul_dest(p):
                return p.say("끌어 갈 내 집이 없다. 집부터 짓자.")
            if lead is None:
                s.inv["앞잡이"] = p.id
                self.structs_changed = True
                p.say("돌 밑에 굴림목을 깔고 밧줄을 걸었다. 영차!", "good")
        self._set_action(p, "haul", B["dolmen.pull_time"], {"id": s.id})
        return True

    def _finish_haul(self, p, a):
        s = self.structs.get(a.get("id"))
        if not s or s.kind != STONE or dist(p.x, p.y, s.x, s.y) > B["dolmen.reach"] + 1:
            return
        p.pull_t = self.t
        p.hauls = getattr(p, "hauls", 0) + 1
        lead = self._leader(s)
        if not lead:
            return
        dest = self.haul_dest(lead)
        if not dest:
            return
        pullers = [o for o in self.people.values() if o.alive and o.active and dist(o.x, o.y, s.x, s.y) < B["dolmen.reach"] + 1.5
                   and self.t - getattr(o, "pull_t", -1e9) < B["dolmen.pull_time"] * 1.8]
        n = max(1, len(pullers))
        step = B["dolmen.step"] * n ** B["dolmen.team_pow"]
        d = dist(s.x, s.y, *dest)
        if d <= B["dolmen.arrive"]:
            return self._stone_arrived(s, lead)
        ang = math.atan2(dest[1] - s.y, dest[0] - s.x)
        moved = False
        # 재미 시험: r34 스물여섯째 432일째 집 96m 앞 죽은 이웃 마당(장독 1.6m·창고 둘·물레)에 끼어 "꿈쩍도 않는다" 반나절 (세우기 70m 밖)
        # → 세 번 막히면 12m 동안은 작은 것·집 곁을 비집고(1.5m) 지나간다
        if getattr(s, "_stuck", 0) >= 3 and d > B["dolmen.arrive_stuck"]:
            s._squeeze = d - B["dolmen.squeeze_len"]
        squeeze = d > getattr(s, "_squeeze", 1e9)
        for turn in (0, 0.5, -0.5, 1.0, -1.0, 1.5, -1.5):   # 막히면 옆으로 비껴 끈다
            nx, ny = s.x + math.cos(ang + turn) * min(step, d), s.y + math.sin(ang + turn) * min(step, d)
            c = self.cell(nx, ny)
            if c == CLIFF or in_wreck(nx, ny) or (c == WATER and not self.river_frozen):
                continue
            # 재미 시험: r34 스물한째 집 84m 앞에서 물독·올가미(5m) 사이에 막혀 "꿈쩍도 않는다" 140번 → 집·창고만 5.5m, 작은 것은 dolmen.small_gap
            if any(o is not s and struct_role(o.kind) not in ("fence", "road") and dist(o.x, o.y, nx, ny) < (1.5 if squeeze else 5.5 if struct_role(o.kind) in ("shelter", "store") else B["dolmen.small_gap"]) for o in self.structs.values()):
                continue
            mdx, mdy = round(nx, 2) - s.x, round(ny, 2) - s.y
            s.x, s.y = round(nx, 2), round(ny, 2)
            s._stuck = 0
            moved = True
            break
        if not moved:
            s._stuck = getattr(s, "_stuck", 0) + 1   # 재미 시험: r34 348일째 붐비는 마을 52m 앞 창고·가판 사이에서 185번 "꿈쩍도 않는다" → 몇 번 막히면 마을 안에선 거기 세운다
            if d <= B["dolmen.arrive"] * 1.8 or d <= B["dolmen.arrive_crowd"] or (s._stuck >= 3 and d <= B["dolmen.arrive_stuck"]):   # 집 곁인데 둘레가 붐빈다: 여기에 세운다 (재미 시험: r34 붐비는 마을 28m 앞 창고·가판 사이에서 하루 반 꿈쩍 않음)
                return self._stone_arrived(s, lead)
            return p.say("돌이 꿈쩍도 않는다. 앞이 막혔다 (강은 얼었을 때만 건넌다).", "warn")
        self.structs_changed = True
        if p is lead and (p.hauls % 4 == 1 or n > 1) and self.t - getattr(s, "_call_t", -1e9) >= B["dolmen.call_gap"]:   # 재미 시험: 저절로 끌기로 한 번 끄는 데 "영차!" 36번 → 돌마다 간격
            s._call_t = self.t
            self.broadcast(f"영차! 영차! {p.name}이(가) 큰 돌을 끈다" + (f" ({n}명)" if n > 1 else ""), "sound", s.x, s.y, B["dolmen.call_range"], snd="haul")
        for o in pullers:
            o.joy = max(getattr(o, "joy", 0.0), 10.0 if n > 1 else 0.0)
        if dist(s.x, s.y, *dest) <= B["dolmen.arrive"]:
            self._stone_arrived(s, lead)
        elif p is lead and p.bot is None and B["dolmen.auto_pull"] > 0 and self.dark >= B["dolmen.dusk_stop"] and not self.lit_by(p.x, p.y):
            # 재미 시험: r34 스물한째 저녁에 260m 밖 돌을 끌기 시작해 한밤 숲에서도 저절로 끌려 다녔다 → 어두워지면 저절로 끌기는 멈춘다
            p.say("해가 저물었다. 큰 돌은 여기 두고 불가로 가자. 날이 밝으면 이어 끌자.", "warn")
        elif p is lead and p.bot is None and B["dolmen.auto_pull"] > 0:   # 재미 시험: 120m 를 0.7m 씩 E 170번 → 앞잡이는 걷거나 멈출 때까지 저절로 이어 끈다 (돌을 따라 한 걸음씩)
            px, py = p.x + mdx, p.y + mdy
            if self.cell(px, py) not in (CLIFF, WATER) and not in_wreck(px, py):
                p.x, p.y = px, py
            if dist(p.x, p.y, s.x, s.y) <= B["dolmen.reach"]:
                self._set_action(p, "haul", B["dolmen.pull_time"], {"id": s.id})

    def _stone_arrived(self, s, lead):
        s.inv.pop("앞잡이", None)
        s.inv["닿음"] = 1
        s.owner = lead.id
        s.village = getattr(lead, "village", None)
        self.structs_changed = True
        lead.take("굴림목", min(lead.inv.get("굴림목", 0), int(B["dolmen.rollers_used"])))
        lead.stones_hauled = getattr(lead, "stones_hauled", 0) + 1
        lead.say(f"큰 돌이 집 곁에 닿았다! 굴림목 몇 개는 닳아 쪼개졌다. 돌 {int(B['dolmen.stones'])}개와 진흙 {int(B['dolmen.clay'])}개로 받침을 괴어 고인돌을 세우자.", "good")
        self.broadcast(f"{lead.name}의 집 곁에 큰 돌이 닿았다.", "info", s.x, s.y, 80)

    # ── 세우기 ──
    def _cmd_dolmen_raise(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["dolmen.reach"])
        if not s or s.kind != STONE or not s.inv.get("닿음"):
            return p.say("집 곁까지 끌어 온 큰 돌로 고인돌을 세울 수 있다.")
        if s.owner != p.id and not self.may_use(p, s):
            return p.say("남이 끌어 온 돌이다.")
        ns, nc = int(B["dolmen.stones"]), int(B["dolmen.clay"])
        if p.inv.get("돌", 0) < ns or p.inv.get("진흙", 0) < nc:
            return p.say(f"받침돌로 쓸 돌 {ns}개와 틈을 메울 진흙 {nc}개가 있어야 한다.")
        p.take("돌", ns)
        p.take("진흙", nc)
        s.kind = DOLMEN
        s.inv = {}
        s.village = getattr(p, "village", None) or s.village
        self.structs_changed = True
        p.dolmens = getattr(p, "dolmens", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), 120.0)
        p.say("받침돌 위로 덮개돌을 밀어 올렸다. 고인돌이 섰다! 오래오래 이 땅을 지킬 것이다.", "good")
        self.broadcast(f"{p.name}이(가) 고인돌을 세웠다. 처음으로 사람이 땅에 남긴 커다란 표지다." if not getattr(self, "_first_dolmen", False)
                       else f"{p.name}이(가) 고인돌을 세웠다.", "legend")
        self._first_dolmen = True
        return True

    # ── 제사 ──
    def _cmd_dolmen_rite(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["dolmen.reach"])
        if not s or s.kind != DOLMEN:
            return p.say("고인돌 앞에서 제사를 지낼 수 있다.")
        if s.inv.get("제사") == self.day_no:
            return p.say("오늘은 이미 제사를 지냈다. 내일 또 지내자.")
        food = msg.get("item") if msg.get("item") in RITE_FOODS else next((f for f in RITE_FOODS if p.inv.get(f)), None)
        if not food or not p.take(food):
            return p.say("고인돌 앞에 올릴 음식이 없다 (구운 물고기·구운 고기·콩조밥·조 죽·고기 국·육포·열매).")
        s.inv["제사"] = self.day_no
        s.inv["지킴"] = round(self.t + B["dolmen.ward_time"], 1)
        self.structs_changed = True
        p.rites = getattr(p, "rites", 0) + 1
        n = 0
        for o in self.people.values():
            if o.alive and o.active and dist(o.x, o.y, s.x, s.y) < B["dolmen.rite_range"]:
                o.joy = max(getattr(o, "joy", 0.0), B["dolmen.rite_joy"])
                n += 1
                if o is not p:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 고인돌 앞에 {food}을(를) 올리고 절했다. 마음이 든든하다."})
        p.say(f"고인돌 앞에 {food}을(를) 올리고 절했다. 오늘 밤은 조상님이 이 둘레를 지켜 줄 것만 같다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 고인돌 앞에서 제사를 지냈다.", p.x, p.y)
        return True

    def dolmen_ward(self, x, y):
        """제사를 지낸 고인돌이 지켜 주는 곳인가"""
        for s in self.structs.values():
            if s.kind == DOLMEN and s.inv.get("지킴", 0) > self.t and dist(s.x, s.y, x, y) < B["dolmen.ward_range"]:
                return s
        return None

    def _step_dolmen(self, dt):
        if not self._stones_ok:
            self._gen_stones()
        self._dolmen_acc += dt
        if self._dolmen_acc < 1.0:
            return
        self._dolmen_acc = 0.0
        if getattr(self, "_stone_day", None) != self.day_no:   # 하루 한 번: 도착 지점 둘레 큰 돌 채우기
            self._stone_day = self.day_no
            self._stones_near_camp()
        for tg in self.tigers.values():   # 제사 지낸 고인돌 둘레엔 호랑이가 들지 못한다
            if tg.state in ("approach", "stalk", "charge", "prowl"):
                s = self.dolmen_ward(tg.x, tg.y)
                if s:
                    self._tiger_flee(tg, s, B["dolmen.ward_flee"])
        for s in self.structs.values():
            if s.kind == STONE and "앞잡이" in s.inv and not self._leader(s):   # 앞잡이가 손을 놓았으면 돌은 그 자리에 선다
                s.inv.pop("앞잡이", None)
                self.structs_changed = True
            elif s.kind == DOLMEN and s.inv.get("지킴", 1e18) <= self.t:   # 지켜 주는 때가 지났다
                s.inv.pop("지킴", None)
                self.structs_changed = True
