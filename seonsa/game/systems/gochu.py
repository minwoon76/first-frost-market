"""고추 (칠백일흔아홉째 장 "고추").

- 바다 건너 왔다는 매운 열매. 장날 보부상이 고추씨를 판다 (bobusang SELL "고추씨").
  붉은 고추 배를 갈라 씨를 털면 이듬해 씨가 된다 (레시피 "고추씨").
- 심기 (gcu_plant): 봄·여름, 내 집 B["gcu.home"]m 안 맨땅 (세계 키 "gcu_beds": [x, y, 임자, 심은 날, 딴 날]).
  한 사람 B["gcu.max"]포기. 겨울 서리에 다 시든다.
- 자람 (gcu_stage): 심고 B["gcu.grow"]일 지나면 여름엔 풋고추, 가을엔 빨갛게 익는다.
- 따기 (gcu_pick): 포기 곁 B["gcu.reach"]m, 포기마다 하루 한 번.
  여름: 풋고추 B["gcu.green"]개, 가을: 붉은 고추 B["gcu.red"]개.
- 풋고추: 날로 씹으면 매워서 땀이 쭉 — 이열치열, 더위가 B["gcu.cool"] 가신다 (food "gochu").
  밥 먹을 때 가방에 있으면 하나 곁들여 배가 B["gcu.side"] 더 찬다 (items._eat → gcu_side). 된장까지 있으면 찍어 먹어 기쁨.
- 붉은 고추 3을 볕에 말려 맷돌에 갈면 고춧가루 (레시피). 김장 때 가방에 고춧가루가 있으면 하나 넣어
  빨갛게 버무려 김치가 B["gcu.kimchi"]포기 더 나온다 (kimchi → gcu_kimchi).
- 기록: gcu_planted, gcu_picks, gcu_green, gcu_red, gcu_side_n, gcu_kimchi_n, gcu_hot.
"""
import math

from ..config import B
from ..terrain import dist, MEADOW, GRAVEL
from .village import struct_role

SEED, GREEN, RED, POWDER = "고추씨", "풋고추", "붉은 고추", "고춧가루"
PLANT_SEASONS = ("봄", "여름")
RICE = ("쌀밥", "보리밥", "콩조밥", "조 죽")


class GochuSystem:
    COMMANDS = {"gcu_plant": ("_cmd_gcu_plant", True), "gcu_pick": ("_cmd_gcu_pick", True)}

    def gcu_beds(self):
        b = getattr(self, "gcu_beds_list", None)
        if b is None:
            b = self.gcu_beds_list = []
        return b

    def gcu_stage(self, b):
        """0 싹·잎, 1 풋고추 달림(여름), 2 붉게 익음(가을)."""
        if self.day_no - b[3] < int(B["gcu.grow"]):
            return 0
        if self.season == "여름":
            return 1
        if self.season == "가을":
            return 2
        return 0

    def _gcu_home(self, p):
        best = None
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                d = dist(s.x, s.y, p.x, p.y)
                if best is None or d < best[0]:
                    best = (d, s)
        return best[1] if best else None

    def gcu_plant_why(self, p, at=None):
        px, py = at if at else (p.x, p.y)
        if not at and not p.has(SEED):
            return "고추씨가 없다."
        if self.season not in PLANT_SEASONS:
            return "고추는 봄·여름에 심는다. 추위에 약하다."
        s = self._gcu_home(p)
        if s is None or not (2.0 <= dist(s.x, s.y, px, py) <= B["gcu.home"]):
            return "고추는 내 집 곁 텃밭에 심자."
        if self.cell(px, py) not in (MEADOW, GRAVEL):
            return "풀밭 맨땅에 심자."
        if any(o is not s and dist(o.x, o.y, px, py) < 2.0 for o in self.structs.values()):
            return "다른 것이 놓인 자리다. 빈 맨땅에 심자."
        if any(dist(f.x, f.y, px, py) < 2.5 for f in self.fires.values()):
            return "불 곁이다. 빈 맨땅에 심자."
        if any(dist(b[0], b[1], px, py) < 1.5 for b in self.gcu_beds() + self.jpk_beds() + self.ssh_beds() + self.gnr_hedges() + self.bkt_beds()):
            return "곁이 비좁다. 빈 맨땅에 심자."
        if sum(1 for b in self.gcu_beds() if b[2] == p.id) >= int(B["gcu.max"]):
            return "고추는 이만하면 넉넉하다."
        return None

    def gcu_free_spot(self, p):
        s = self._gcu_home(p)
        if s is None:
            return None
        for r in (4.0, 5.5, 3.0, 6.5):
            for k in range(12):
                a = 2.2 + k * (math.pi / 6)
                x, y = s.x + math.cos(a) * r, s.y + math.sin(a) * r
                if self.gcu_plant_why(p, (x, y)) is None:
                    return [round(x, 1), round(y, 1)]
        return None

    def _cmd_gcu_plant(self, p, msg):
        at = None
        try:
            if msg.get("x") is not None:
                at = (float(msg["x"]), float(msg["y"]))
        except (TypeError, ValueError, KeyError):
            at = None
        if at and dist(at[0], at[1], p.x, p.y) > 3.0:
            at = None
        if not p.has(SEED):
            return p.say("고추씨가 없다. 장날 보부상이 판다.") or True
        why = self.gcu_plant_why(p, at)
        if why:
            return p.say(why) or True
        x, y = at if at else (p.x, p.y)
        p.take(SEED)
        self.gcu_beds().append([round(x, 1), round(y, 1), p.id, self.day_no, -1])
        p.gcu_planted = getattr(p, "gcu_planted", 0) + 1
        self.structs_changed = True
        g = int(B["gcu.grow"])
        p.say(f"집 곁 텃밭에 고추씨를 묻었다. {g}일쯤 지나면 여름엔 풋고추가, 가을엔 빨간 고추가 주렁주렁 달린다.", "good")
        return True

    def _gcu_pickable(self, p):
        for b in self.gcu_beds():
            if b[2] == p.id and self.gcu_stage(b) > 0 and b[4] != self.day_no and dist(b[0], b[1], p.x, p.y) <= B["gcu.reach"]:
                return b
        return None

    def _cmd_gcu_pick(self, p, msg):
        if self.is_night:
            return p.say("어두워서 고추가 안 보인다.") or True
        mine = [b for b in self.gcu_beds() if b[2] == p.id and dist(b[0], b[1], p.x, p.y) <= B["gcu.reach"]]
        if not mine:
            return p.say("내 고추 포기 곁으로 가자.") or True
        b = self._gcu_pickable(p)
        if b is None:
            if all(self.gcu_stage(q) == 0 for q in mine):
                return p.say("아직 고추가 안 달렸다. 꽃이 지고 나면 달린다.") or True
            return p.say("오늘은 다 땄다. 내일이면 또 달린다.") or True
        st = self.gcu_stage(b)
        item, n = (GREEN, int(B["gcu.green"])) if st == 1 else (RED, int(B["gcu.red"]))
        if p.add(item, n) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        b[4] = self.day_no
        self.structs_changed = True
        p.gcu_picks = getattr(p, "gcu_picks", 0) + 1
        if st == 1:
            p.gcu_green = getattr(p, "gcu_green", 0) + n
            p.say(f"반들반들한 풋고추 {n}개를 똑똑 땄다. 밥에 곁들이면 아삭하고, 날로 씹으면 땀이 쭉 난다.", "good")
        else:
            p.gcu_red = getattr(p, "gcu_red", 0) + n
            p.say(f"빨갛게 익은 고추 {n}개를 땄다. 볕에 바싹 말려 맷돌에 갈면 고춧가루, 김장 양념이 된다.", "good")
        p.out.append({"k": "got", "m": f"+{item} {n}", "item": item})
        return True

    def gcu_eat(self, p):
        """items._eat food "gochu": 이열치열."""
        p.heat = max(0.0, getattr(p, "heat", 0.0) - B["gcu.cool"])
        p.gcu_hot = getattr(p, "gcu_hot", 0) + 1
        if self.season == "여름":
            p.say("으아, 맵다! 혀가 얼얼하고 이마에 땀이 쭉 — 그런데 땀이 식으니 더위가 싹 가신다. 이열치열이다.", "good")
        else:
            p.say("으아, 맵다! 혀가 얼얼하다. 물, 물!", "info")

    def gcu_side(self, p, item):
        """items._eat: 밥 먹을 때 풋고추 하나 곁들이기. 더 부른 배를 돌려준다."""
        if item not in RICE or not p.has(GREEN):
            return 0.0
        p.take(GREEN)
        p.gcu_side_n = getattr(p, "gcu_side_n", 0) + 1
        if p.has("된장"):
            p.joy = max(getattr(p, "joy", 0.0), B["gcu.joy"])
            if p.gcu_side_n <= 2:
                p.say("풋고추를 된장에 푹 찍어 아삭 베어 물었다. 매콤하고 구수해서 밥 한 그릇이 뚝딱!", "good")
        elif p.gcu_side_n <= 2:
            p.say("밥에 풋고추를 곁들여 아삭 베어 물었다. 매콤해서 입맛이 돈다. 된장이 있으면 찍어 먹을 텐데.", "good")
        return B["gcu.side"]

    def gcu_kimchi(self, p):
        """kimchi 김장: 고춧가루가 있으면 하나 넣어 빨갛게 버무린다."""
        if not p.has(POWDER):
            return 0
        p.take(POWDER)
        p.gcu_kimchi_n = getattr(p, "gcu_kimchi_n", 0) + 1
        p.say("고춧가루를 듬뿍 넣어 배추를 빨갛게 버무렸다. 칼칼한 김칫소에 김치가 넉넉히 나온다.", "good")
        return int(B["gcu.kimchi"])

    def _step_gochu(self, dt):
        if self.season != "겨울" or not self.gcu_beds():
            return
        gone = self.gcu_beds()
        owners = {b[2] for b in gone}
        self.gcu_beds_list = []
        self.structs_changed = True
        for pid in owners:
            o = self.people.get(pid)
            if o and o.active and not o.bot:
                o.say("서리에 고춧대가 까맣게 시들었다. 고추는 한 해살이다. 봄에 붉은 고추 씨를 털어 다시 심자.", "info")

    def gcu_view(self, p):
        """{"b": [[x, y, 단계, 내 것, 딸 수 있나]…] (60m), "pl", "sp", "mine", "pk"} 또는 None."""
        if p.bot:
            return None
        out = {"b": [], "pl": 0, "sp": None, "mine": sum(1 for b in self.gcu_beds() if b[2] == p.id), "pk": 0}
        for b in self.gcu_beds():
            if dist(b[0], b[1], p.x, p.y) <= 60:
                st = self.gcu_stage(b)
                out["b"].append([b[0], b[1], st, 1 if b[2] == p.id else 0, 1 if (b[2] == p.id and st > 0 and b[4] != self.day_no) else 0])
        if not self.is_night and self._gcu_pickable(p) is not None:
            out["pk"] = 1
        if p.has(SEED) and self.season in PLANT_SEASONS:
            out["sp"] = self.gcu_free_spot(p)
            if out["sp"] and dist(out["sp"][0], out["sp"][1], p.x, p.y) <= 3.0:
                out["pl"] = 1
            elif self.gcu_plant_why(p) is None:
                out["pl"] = 1
        if not out["b"] and not p.has(SEED):
            return None
        return out
