"""우물 (스물일곱째 장 "우물을 파다").

- 강에서 B["well.river_gap"] 넘게 떨어진 곳에 돌괭이로 땅을 파 **우물**(Struct "우물", place "well")을 만든다.
  우물끼리는 B["well.gap"] 넘게 떨어진다.
- 우물에서는 빈 토기에 물을 몇 번이고 긷는다 (farming._cmd_draw: 마르지 않는 물독). 강까지 먼 밭도 물 대기가 쉬워진다.
- 누구든 우물물을 떠 마실 수 있다 (명령 well_drink): 기분이 좋아지고(joy B["well.joy"]초) 기운(stamina)이 돈다. 한여름엔 더.
  남이 내 우물을 쓰면 주인의 well_users 가 는다. 주민도 낮에 가끔 와서 마신다 (bots.well_maybe, B["well.bot_chance"]/분).
"""
from ..config import B
from ..terrain import dist, river_x, river_w

WELL = "우물"


class WellSystem:
    COMMANDS = {
        "well_drink": ("_cmd_well_drink", True),
    }

    def well_check_place(self, p):
        if abs(p.x - river_x(p.y)) - river_w(p.y) / 2 < B["well.river_gap"]:
            return f"강에서 {int(B['well.river_gap'])}m 넘게 떨어진 곳에 파야 우물이 쓸모 있다. 강가에선 강물을 바로 길으면 된다."
        for s in self.structs.values():
            if s.kind == WELL and dist(s.x, s.y, p.x, p.y) < B["well.gap"]:
                return "가까이에 이미 우물이 있다."
        return None

    def well_used(self, s, p):
        """남이 내 우물을 썼다: 주인에게 알린다."""
        self.uchi_sick(s, p)   # 흐린 우물 (uchigi.py)
        o = self.people.get(s.owner) if s.owner != p.id else None
        if not o:
            return
        o.well_users = getattr(o, "well_users", 0) + 1
        if o.active and o.well_users in (1, 5, 20, 50):
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 내 우물을 썼다. (지금까지 {o.well_users}번)", "who": p.id})

    def _cmd_well_drink(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != WELL:
            return p.say("우물 곁에서 물을 떠 마실 수 있다.")
        if self.t - getattr(p, "well_drink_t", -1e9) < B["well.drink_gap"]:
            return p.say("방금 마셨다. 배가 출렁인다.")
        p.well_drink_t = self.t
        p.well_drinks = getattr(p, "well_drinks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["well.joy"])
        hot = self.season == "여름"
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["well.stamina"] * (1.5 if hot else 1.0))
        self.well_used(s, p)
        p.say("두레박으로 길은 우물물을 벌컥벌컥 마셨다. " + ("이가 시릴 만큼 차갑다! 더위가 싹 가신다." if hot else "물맛이 달다."), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 우물물을 마셨다.", p.x, p.y)
        return True
