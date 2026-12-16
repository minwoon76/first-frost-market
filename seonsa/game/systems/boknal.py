"""복날 삼계탕 (백여든한째 장 "복날").

- 여름 B["boknal.cho"]·B["boknal.jung"]·B["boknal.mal"]째 날이 초복·중복·말복 (bok_name, wx.bok).
- 닭장에 닭이 둘 넘게 있으면 한 마리를 잡는다 (dak_take, 내 닭장만): 짐 "닭"이 하나 줄고 가방에 **닭**.
- **삼계탕**(닭 1 + 쌀 1 + 약초 1, 토기, 불, 두 그릇): 먹으면 배가 부르고 기운이 B["boknal.stamina"] 돈다.
  B["boknal.days"]일 동안 땡볕 더위가 B["boknal.heat"]배로 덜 쌓인다 (이열치열, heat.heat_k).
  복날에 먹으면 날 수가 두 배이고, 곁(B["boknal.share_r"]m)의 이웃도 기뻐한다.
- 기록: dak_taken, boknal_eaten, boknal_bok (복날에 먹은 그릇), boknal_until.
"""
from ..config import B
from ..terrain import CYCLE, dist

COOP, DAK, SOUP = "닭장", "닭", "삼계탕"


class BoknalSystem:
    COMMANDS = {
        "dak_take": ("_cmd_dak_take", True),
    }

    def bok_name(self):
        if self.season != "여름":
            return ""
        d = self.season_day()[0]
        for key, name in (("boknal.cho", "초복"), ("boknal.jung", "중복"), ("boknal.mal", "말복")):
            if d == int(B[key]):
                return name
        return ""

    def _cmd_dak_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != COOP:
            return p.say("닭장 곁에서 할 수 있다.")
        if s.owner != p.id:
            return p.say("남의 닭장 닭은 잡을 수 없다.")
        if int(s.inv.get(DAK, 0)) < 2:
            return p.say("닭이 한 마리뿐이다. 알을 낳을 닭은 남겨 두자.")
        if p.add(DAK) <= 0:
            return p.say("가방이 꽉 찼다.")
        s.inv[DAK] = int(s.inv[DAK]) - 1
        self.structs_changed = True
        p.dak_taken = getattr(p, "dak_taken", 0) + 1
        p.out.append({"k": "got", "m": "+닭", "item": DAK})
        p.say("꼬꼬댁! 닭장에서 통통한 닭 한 마리를 잡았다. 삼계탕을 끓이자.", "good")
        return True

    def boknal_eat(self, p):
        bok = self.bok_name()
        days = B["boknal.days"] * (2 if bok else 1)
        p.boknal_until = max(self.t, getattr(p, "boknal_until", 0.0)) + days * CYCLE
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["boknal.stamina"])
        p.boknal_eaten = getattr(p, "boknal_eaten", 0) + 1
        if bok:
            p.boknal_bok = getattr(p, "boknal_bok", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), 100.0)
            for o in self.people.values():
                if o is not p and o.alive and o.present and dist(o.x, o.y, p.x, p.y) <= B["boknal.share_r"]:
                    o.joy = max(getattr(o, "joy", 0.0), 60.0)
            p.say(f"{bok}날 뜨끈한 삼계탕 한 그릇! 땀을 뻘뻘 흘리고 나니 오히려 몸이 가뿐하다. 이열치열이다.", "good")
        else:
            p.say("뜨끈한 삼계탕을 먹었다. 땀이 쭉 나고 기운이 돈다. 복날에 먹으면 더 좋다던데.", "good")

    def boknal_heat(self, p):
        return B["boknal.heat"] if self.t < getattr(p, "boknal_until", 0.0) else 1.0
