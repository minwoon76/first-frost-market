"""고로쇠 (백아흔여덟째 장 "고로쇠").

- 고로쇠나무(is_gorosoe: 나무 여섯에 하나, 소나무·칡·대숲 빼고. 클라 isGorosoe 와 같은 해시)가 숲에 섞여 있다.
- **수액 받이**(대나무 1, 토기 1, 돌도끼. place "sap"): 고로쇠나무 B["sap.near"]m 안에만 놓는다 (gorosoe_check).
- 밤엔 얼고 낮엔 녹는 늦겨울(겨울 마지막 B["sap.winter_days"]날)·이른 봄(봄 첫 B["sap.spring_days"]날) 낮에만 수액이 똑똑 듣는다:
  받이 inv "수액"이 초당 B["sap.rate"]씩, 많아야 B["sap.cap"].
- sap_take{id}: 내 받이에서 고로쇠물을 따른다 (수액 1 = 고로쇠물 1, 빈 토기 없이도 받이 통째로).
- 고로쇠물: food "gorosoe" → gorosoe_drink: 체력 B["sap.hp"], 기운 B["sap.stamina"] ("뼈에 이로운 물"). 다친 데가 빨리 아문다.
- 기록: sap_set(놓은 받이), sap_cups(따른 고로쇠물), sap_drunk.
"""
from ..config import B
from ..terrain import dist
from .solbang import js_hash, is_pine
from .chik import is_chik
from .daenamu import is_daesup

SAP = "수액"
DRINK = "고로쇠물"
TAP = "수액 받이"


def is_gorosoe(r):
    return r.kind == "tree" and int(js_hash(r.id, 29) * 6) == 2 and not is_pine(r) and not is_chik(r) and not is_daesup(r)


class GorosoeSystem:
    COMMANDS = {
        "sap_take": ("_cmd_sap_take", True),
    }

    def _gorosoe_near(self, x, y):
        best, bd = None, B["sap.near"]
        for _, r in self.res_near(x, y, B["sap.near"] + 1, "tree", need_amt=False):
            d = dist(r.x, r.y, x, y)
            if is_gorosoe(r) and d <= bd:
                best, bd = r, d
        return best

    def gorosoe_check(self, p, name):
        if name == TAP and not self._gorosoe_near(p.x, p.y):
            return "고로쇠나무 곁에 서야 한다. 잎이 손바닥처럼 다섯 갈래로 갈라진 나무다."
        return None

    def gorosoe_built(self, p, name):
        if name == TAP:
            p.sap_set = getattr(p, "sap_set", 0) + 1
            p.say("고로쇠나무 밑동에 작은 구멍을 내고 대나무 대롱을 꽂았다. 밑에 토기를 받쳤다. 얼었다 녹는 날이면 맑은 물이 똑똑 떨어진다.", "good")

    def sap_season(self):
        sd, left = self.season_day()
        return (self.season == "겨울" and left <= B["sap.winter_days"]) or (self.season == "봄" and sd <= B["sap.spring_days"])

    def sap_flowing(self):
        return self.sap_season() and self.dark < 0.3 and self.weather not in ("storm",)

    def _cmd_sap_take(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != TAP or dist(p.x, p.y, s.x, s.y) > B["sap.reach"]:
            return p.say("수액 받이 곁에 서야 한다.")
        if not self.may_use(p, s):
            return p.say("남의 수액 받이다.")
        n = int(s.inv.get(SAP, 0))
        if n <= 0:
            return p.say("아직 수액이 덜 고였다. 얼었다 녹는 늦겨울·이른 봄 낮에 똑똑 듣는다." if not self.sap_season() else "아직 덜 고였다. 조금 더 기다리자.")
        got = p.add(DRINK, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        left = s.inv.get(SAP, 0) - got
        if left > 0.01:
            s.inv[SAP] = round(left, 2)
        else:
            s.inv.pop(SAP, None)
        self.structs_changed = True
        p.out.append({"k": "got", "m": f"+{DRINK} {got}", "item": DRINK})
        p.sap_cups = getattr(p, "sap_cups", 0) + got
        p.say(f"맑은 고로쇠물 {got}사발을 따랐다. 살짝 달큰한 나무 냄새가 난다. 마시면 뼈마디가 시원하다.", "good")
        return True

    def gorosoe_drink(self, p):
        p.sap_drunk = getattr(p, "sap_drunk", 0) + 1
        p.hp = min(100.0, p.hp + B["sap.hp"])
        p.stamina = min(100.0, p.stamina + B["sap.stamina"])

    def _step_gorosoe(self, dt):
        self._sap_acc = getattr(self, "_sap_acc", 0.0) + dt
        if self._sap_acc < 3.0:
            return
        step, self._sap_acc = self._sap_acc, 0.0
        if not self.sap_flowing():
            return
        for s in self.structs.values():
            if s.kind != TAP:
                continue
            v = s.inv.get(SAP, 0.0)
            if v >= B["sap.cap"]:
                continue
            nv = min(B["sap.cap"], v + B["sap.rate"] * step)
            s.inv[SAP] = round(nv, 2)
            if int(nv) != int(v):
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and not o.bot and int(nv) >= B["sap.cap"]:
                    o.out.append({"k": "good", "m": "고로쇠 수액 받이가 가득 찼다. 따라 마시자."})
