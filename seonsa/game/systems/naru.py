"""나루터 (백열넷째 장 "나루터").

- 강가(물가에서 B["naru.bank"]m 안)에 **나루터**(장작 6, 밧줄 1, 돌 4, 돌도끼)를 짓는다. 같은 강가에선 B["naru.gap"]m 넘게 떨어져야 한다.
- 맞은편 강가 B["naru.pair"]m 안(강을 따라)에 나루터가 또 있으면 둘이 짝이 되어 나룻배가 오간다.
- 나루터 곁에서 건너기(naru_cross{id}): B["naru.time"]초 노를 저어 맞은편 나루터로 건넌다. 몸이 젖지 않는다.
  남의 나루터면 뱃삯 조가비 B["naru.fee"]을 이쪽 나루터 주인에게 낸다 (같은 마을이거나 주인이면 공짜). 강이 얼면 배를 못 띄운다.
- 마을 없는 떠돌이도 가끔 뱃삯을 내고 건너 준다 (bots → naru_ride_maybe 없음: 주인 장부에만 손님으로 적는다).
- 기록: naru_built, naru_crossings, naru_fares(받은 뱃삯), naru_guests.
"""
import math

from ..config import B
from ..terrain import dist, river_x, river_w

NARU = "나루터"


class NaruSystem:
    COMMANDS = {
        "naru_cross": ("_cmd_naru_cross", True),
    }

    def naru_side(self, x, y):
        return 1 if x > river_x(y) else -1

    def naru_check_place(self, p):
        edge = abs(p.x - river_x(p.y)) - river_w(p.y) / 2
        if edge > B["naru.bank"]:
            return f"나루터는 강가({int(B['naru.bank'])}m 안)에 짓는다."
        side = self.naru_side(p.x, p.y)
        for s in self.structs.values():
            if s.kind == NARU and self.naru_side(s.x, s.y) == side and dist(s.x, s.y, p.x, p.y) < B["naru.gap"]:
                return f"이쪽 강가엔 곁에 이미 나루터가 있다 ({int(B['naru.gap'])}m 안)."
        return None

    def naru_partner(self, s):
        side = self.naru_side(s.x, s.y)
        best, bd = None, B["naru.pair"]
        for o in self.structs.values():
            if o.kind == NARU and o is not s and self.naru_side(o.x, o.y) != side:
                d = abs(o.y - s.y)
                if d <= bd:
                    best, bd = o, d
        return best

    def naru_free(self, p, s):
        if s.owner == p.id:
            return True
        o = self.people.get(s.owner)
        v = getattr(p, "village", None)
        return bool(o and v and getattr(o, "village", None) == v)

    def naru_built(self, p, name):
        if name == NARU:
            p.naru_built = getattr(p, "naru_built", 0) + 1

    def _cmd_naru_cross(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["naru.reach"])
        if not s or s.kind != NARU:
            return p.say("나루터 곁에서 배를 탄다.")
        if self.river_frozen:
            return p.say("강이 꽁꽁 얼었다. 배는 못 띄우니 얼음 위로 걸어서 건너자.")
        other = self.naru_partner(s)
        if not other:
            return p.say("맞은편 강가에도 나루터가 있어야 배가 오간다.")
        if not self.naru_free(p, s) and p.inv.get("조가비", 0) < B["naru.fee"]:
            return p.say(f"뱃삯 조가비 {int(B['naru.fee'])}개가 있어야 탄다.")
        self._set_action(p, "naru", B["naru.time"], {"sid": s.id, "oid": other.id})
        return True

    def _finish_naru(self, p, a):
        s, other = self.structs.get(a.get("sid")), self.structs.get(a.get("oid"))
        if not s or not other or self.river_frozen:
            return p.say("배를 띄우지 못했다.")
        paid = ""
        if not self.naru_free(p, s):
            fee = int(B["naru.fee"])
            if p.inv.get("조가비", 0) < fee:
                return p.say("뱃삯이 모자란다.")
            p.take("조가비", fee)
            o = self.people.get(s.owner)
            if o:
                o.add("조가비", fee)
                o.naru_fares = getattr(o, "naru_fares", 0) + fee
                o.naru_guests = getattr(o, "naru_guests", 0) + 1
                if not o.bot:
                    o.out.append({"k": "good", "m": f"누군가 내 나루터에서 배를 탔다. 뱃삯 조가비 {fee}."})
            paid = f" 뱃삯 조가비 {fee}개를 냈다."
        side = self.naru_side(other.x, other.y)
        p.x, p.y = other.x + side * 1.6, other.y + 0.6   # 배에서 내려 둑 위로
        p.mx = p.my = 0
        p.facing = 0.0 if side > 0 else math.pi
        p.naru_crossings = getattr(p, "naru_crossings", 0) + 1
        return p.say("삐걱삐걱 노를 저어 강을 건넜다. 발 하나 젖지 않았다." + paid, "good")
