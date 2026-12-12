"""쇠를 부리다 (여든아홉째 장 "쇠부리").

- 강가 모래에 섞인 검은 **사철**을 토기로 일어 거른다(iron_pan): 물가 B["iron.bank"]m 안, 겨울엔 강이 얼어 못 한다.
  한 번에 B["iron.pan_chance"] 확률로 사철 하나, B["iron.pan_cd"]초에 한 번.
- **쇠부리 가마**(Struct "쇠부리 가마", place "bloomery": 돌 8, 진흙 4, 가죽 1 풀무)에 사철 B["iron.ore"]과 숯 B["iron.coal"]을
  넣고 지피면(iron_smelt) B["iron.time"]초 뒤 **쇠** 한 덩이 (짐 "부리는" = 남은 초, "쇠" = 꺼낼 쇠).
  지핀 사람이 곁(B["iron.bellows"]m)에서 풀무를 밟으면 두 배로 빨리 달아오른다.
- 쇠로 **쇠도끼**: 나무·돌을 B["iron.axe_speed"]배 시간에 캐고, 호랑이에게 B["iron.axe_tiger"].
- 기록: sachul(거른 사철), iron_smelts, iron_made.
"""
from ..config import B
from ..terrain import dist, river_x, river_w

BLOOM = "쇠부리 가마"
SAND = "사철"


class IronSystem:
    COMMANDS = {
        "iron_pan": ("_cmd_iron_pan", True),
        "iron_smelt": ("_cmd_iron_smelt", True),
        "iron_take": ("_cmd_iron_take", True),
    }

    def init_iron(self):
        self._iron_acc = 0.0

    def axe_speed(self, p, kind):
        if kind not in ("tree", "stone", "copper", "tin"):
            return 1.0
        if p.has("쇠도끼"):
            return B["iron.axe_speed"]
        if p.has("구리 도끼"):
            return B["copper.axe_speed"]
        return 1.0

    def iron_bank(self, x, y):
        edge = abs(x - river_x(y)) - river_w(y) / 2
        return -1.0 < edge < B["iron.bank"]

    def _cmd_iron_pan(self, p, msg):
        if not (p.has("토기") or p.has("물 토기")):
            return p.say("사철을 일어 거를 토기가 있어야 한다.")
        if not self.iron_bank(p.x, p.y):
            return p.say("강가 모래톱에서 사철을 거른다. 물가로 가자.")
        if self.season == "겨울":
            return p.say("강이 꽁꽁 얼어 모래를 일 수 없다.")
        if self.t < getattr(p, "pan_next", 0):
            return False
        p.pan_next = self.t + B["iron.pan_cd"]
        p.stamina = max(0.0, p.stamina - B["iron.pan_tire"])
        if self.rng.random() < B["iron.pan_chance"]:
            if max(0, p.add(SAND)) < 1:
                return p.say("가방이 꽉 찼다.")
            p.sachul = getattr(p, "sachul", 0) + 1
            p.out.append({"k": "got", "m": f"+{SAND}", "item": SAND})
            p.say(f"토기를 살살 흔들자 가벼운 모래는 흘러가고 바닥에 검은 사철이 남았다. (사철 {p.inv.get(SAND, 0)})")
        else:
            p.say("모래만 흘러갔다. 다시 일어 보자.")
        return True

    def _cmd_iron_smelt(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != BLOOM:
            return p.say("쇠부리 가마 곁에서 지필 수 있다.")
        if s.inv.get("부리는", 0) > 0:
            return p.say("가마가 이미 달아올라 있다.")
        ore, coal = int(B["iron.ore"]), int(B["iron.coal"])
        if p.inv.get("별똥돌") and p.inv.get(SAND, 0) < ore and p.inv.get("숯", 0) >= coal:   # 별똥돌 (byeol.py): 사철 대신, 쇠가 더 나온다
            p.take("별똥돌")
            p.take("숯", coal)
            s.inv["부리는"] = B["iron.time"]
            s.inv["운철"] = 1
            s.smelter = p.id
            self.structs_changed = True
            p.iron_smelts = getattr(p, "iron_smelts", 0) + 1
            return p.say("하늘에서 떨어진 별똥돌을 숯 사이에 묻고 불을 댕겼다. 속에 박힌 쇠가 녹아 나온다.", "good")
        if p.inv.get(SAND, 0) < ore or p.inv.get("숯", 0) < coal:
            return p.say(f"사철 {ore}과 숯 {coal}이 있어야 쇠를 부린다. 장작으론 쇠가 녹을 만큼 뜨겁지 않다.")
        p.take(SAND, ore)
        p.take("숯", coal)
        s.inv["부리는"] = B["iron.time"]
        s.smelter = p.id
        self.structs_changed = True
        p.iron_smelts = getattr(p, "iron_smelts", 0) + 1
        p.say("사철과 숯을 켜켜이 쌓고 불을 댕겼다. 풀무를 밟으면 더 빨리 달아오른다.", "good")
        self.broadcast("", "sound", s.x, s.y, 30, snd="fire")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 쇠부리 가마에 불을 댕긴다.", s.x, s.y)
        return True

    def _cmd_iron_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != BLOOM or s.inv.get("쇠", 0) < 1:
            return p.say("가마에 꺼낼 쇠가 없다.")
        n = int(s.inv.pop("쇠"))
        got = max(0, p.add("쇠", n))
        if got < n:
            s.inv["쇠"] = n - got
        self.structs_changed = True
        if got:
            p.iron_made = getattr(p, "iron_made", 0) + got
            p.say(f"가마를 허물자 시뻘건 쇠똥 속에서 거뭇한 쇠 {got}덩이가 나왔다! 두드려 단단하게 하자.", "good")
        return got > 0

    def _step_iron(self, dt):
        self._iron_acc += dt
        if self._iron_acc < 1.0:
            return
        step, self._iron_acc = self._iron_acc, 0.0
        for s in list(self.structs.values()):
            if s.kind != BLOOM or s.inv.get("부리는", 0) <= 0:
                continue
            o = self.people.get(getattr(s, "smelter", None))
            k = 2.0 if o and o.active and dist(o.x, o.y, s.x, s.y) < B["iron.bellows"] else 1.0   # 풀무질
            k = max(k, self.bf_k(s, step))   # 전기 풀무 (pulmu.py)
            s.inv["부리는"] = round(max(0.0, s.inv["부리는"] - step * k), 1)
            if s.inv["부리는"] <= 0:
                del s.inv["부리는"]
                self.bf_rest(s)
                s.inv["쇠"] = s.inv.get("쇠", 0) + 1 + (int(B["byeol.iron"]) - 1 if s.inv.pop("운철", 0) else 0)
                self.structs_changed = True
                if o and o.active:
                    o.out.append({"k": "good", "m": "쇠부리 가마의 불이 사그라들었다. 쇠가 다 됐다! 꺼내자."})
            elif int(s.inv["부리는"]) % 10 == 0:
                self.structs_changed = True
