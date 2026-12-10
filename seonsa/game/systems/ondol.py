"""구들 (스물여덟째 장 "구들을 놓다").

- 내 집(shelter) 곁 B["ondol.near"] 안에 아궁이와 구들장(Struct "구들", place "ondol")을 놓는다. 집 하나에 구들 하나.
- 아궁이에 장작 B["ondol.wood"]과 불씨로 불을 때면(명령 ondol_fire) B["ondol.time"] 초 동안 구들이 데워진다
  (구들 짐 inv: "데움" = 남은 초). 장작을 더 넣으면 B["ondol.cap"] 초까지 쌓인다.
- 데워진 구들이 놓인 집 지붕 아래(in_shelter)는 모닥불 곁처럼 몸이 데워지고(ondol_warm, B["ondol.warm"]배),
  잠은 B["ondol.sleep"]배 푹 잔다. 불을 밖에 피워 두지 않아도 되니 밤새 불을 지킬 사람이 없어도 된다.
- 데운 구들방에서 B["ondol.night_secs"] 초 넘게 자면 그 밤을 ondol_nights 로 센다 (하룻밤 한 번).
  이웃(내 집에 들어온 다른 사람)이 데운 구들방에서 자면 주인의 ondol_guests 가 는다.
"""
from ..config import B
from ..terrain import dist
from .village import home_of, struct_role

ONDOL = "구들"


class OndolSystem:
    COMMANDS = {
        "ondol_fire": ("_cmd_ondol_fire", True),
    }

    def init_ondol(self):
        self._ondol_acc = 0.0

    def _ondol_home(self, x, y, owner=None):
        for s in self.structs.values():
            if struct_role(s.kind) == "shelter" and (owner is None or s.owner == owner) and dist(s.x, s.y, x, y) < home_of(s.kind)["radius"] + B["ondol.near"]:
                return s
        return None

    def ondol_check_place(self, p):
        h = self._ondol_home(p.x, p.y, p.id)
        if not h:
            return "구들은 내 집 바로 곁에 놓아야 방바닥이 데워진다."
        for s in self.structs.values():
            if s.kind == ONDOL and dist(s.x, s.y, h.x, h.y) < home_of(h.kind)["radius"] + B["ondol.near"]:
                return "이 집엔 이미 구들이 있다."
            if s is not h and struct_role(s.kind) != "shelter" and dist(s.x, s.y, p.x, p.y) < 2.5:
                return "곁에 다른 것이 있어 아궁이를 낼 수 없다."
        return None

    def ondol_of(self, h):
        """집에 딸린 구들 (없으면 None)"""
        for s in self.structs.values():
            if s.kind == ONDOL and dist(s.x, s.y, h.x, h.y) < home_of(h.kind)["radius"] + B["ondol.near"]:
                return s
        return None

    def _ondol_hot(self):
        """데워진 구들들 (1초마다 다시 센다: 사람마다 모든 건물을 훑지 않게)"""
        hot = getattr(self, "_ondol_hot_list", None)
        if hot is None:
            hot = self._ondol_hot_list = [s for s in self.structs.values() if s.kind == ONDOL and s.inv.get("데움", 0) > 0]
        return hot

    def ondol_warm(self, x, y):
        """데운 구들방 지붕 아래인가: 그 구들을 돌려준다."""
        if not any(s.kind == ONDOL and s.inv.get("데움", 0) > 0 and dist(s.x, s.y, x, y) < 12 for s in self._ondol_hot()):
            return None
        h = self.in_shelter(x, y)
        if not h:
            return None
        s = self.ondol_of(h)
        return s if s and s.inv.get("데움", 0) > 0 else None

    def _cmd_ondol_fire(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != ONDOL:
            return p.say("아궁이 곁에서 불을 땔 수 있다.")
        wood = int(B["ondol.wood"])
        if p.inv.get("장작", 0) < wood:
            return p.say(f"아궁이에 넣을 장작 {wood}개가 있어야 한다.")
        lit = s.inv.get("데움", 0) > 0
        if not lit and not (p.has("라이터") or p.has("부싯돌") or p.has("횃불") or any(f.lit and dist(f.x, f.y, p.x, p.y) < 6 for f in self.fires.values())):
            return p.say("불씨가 없다. 부싯돌이나 횃불을 챙기자.")
        if s.inv.get("데움", 0) > B["ondol.cap"] - B["ondol.time"] * 0.5:
            return p.say("구들이 이미 절절 끓는다. 더 넣으면 장판이 탄다.")
        p.take("장작", wood)
        s.inv["데움"] = round(min(B["ondol.cap"], s.inv.get("데움", 0) + B["ondol.time"]), 1)
        self.structs_changed = True
        self._ondol_hot_list = None
        p.ondol_fires = getattr(p, "ondol_fires", 0) + 1
        p.say("아궁이에 장작을 밀어 넣었다. 구들장 아래로 불길이 빨려 들어간다. 방바닥이 차츰 따끈해진다." if not lit else "아궁이에 장작을 더 넣었다.", "good")
        self.broadcast("", "sound", s.x, s.y, 30, snd="fire")
        return True

    def _step_ondol(self, dt):
        self._ondol_acc += dt
        if self._ondol_acc < 1.0:
            return
        step, self._ondol_acc = self._ondol_acc, 0.0
        self._ondol_hot_list = None
        for s in self.structs.values():
            if s.kind == ONDOL and s.inv.get("데움", 0) > 0:
                s.inv["데움"] = round(max(0.0, s.inv["데움"] - step), 1)
                if s.inv["데움"] <= 0 or int(s.inv["데움"]) % 30 == 0:
                    self.structs_changed = True
        for p in self.people.values():
            a = p.action
            if not p.active or not a or a["kind"] != "sleep":
                continue
            s = self.ondol_warm(p.x, p.y)
            if not s:
                continue
            p.ondol_sleep = getattr(p, "ondol_sleep", 0.0) + step
            if p.ondol_sleep >= B["ondol.night_secs"] and getattr(p, "ondol_night_day", -1) != self.day_no:
                p.ondol_night_day = self.day_no
                p.ondol_sleep = 0.0
                p.ondol_nights = getattr(p, "ondol_nights", 0) + 1
                p.say("등이 뜨끈뜨끈하다. 구들방에서 한숨 푹 잤다.", "good")
                o = self.people.get(s.owner)
                if o and o is not p:
                    o.ondol_guests = getattr(o, "ondol_guests", 0) + 1
                    if o.active:
                        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 내 구들방에서 따뜻하게 잤다.", "who": p.id})
