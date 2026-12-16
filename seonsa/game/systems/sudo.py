"""수도 (삼백일흔여섯째 장 "수도").

- 발명(invent): 수도(쇠 2 + 구리 1 + 대나무 3 + 진흙 2, 돌도끼; Struct "수도", place "tap"):
  양수기에서 땅에 묻은 대나무 관을 끌어와 쇠 꼭지를 달았다. 비틀면 물이 콸콸. 자취방 싱크대 그 꼭지.
- 세울 곳: 양수기 B["tap.pipe"]m 안 (관을 묻을 수 있는 거리).
- 물 받기(draw{id} 수도 곁): 이어진 양수기가 물을 끌 수 있으면(우물 곁이거나 얼지 않은 강가) 빈 토기에 물을 받는다.
  철에 상관없이 받는다 (밭은 겨울에 쉬지만 사람은 겨울에도 물을 마신다). 양수기가 전기 길(grid_near)에 있으면 그냥,
  아니면 양수기 짐 inv "전기"를 B["tap.cost"]초씩 쓴다. 남의 수도도 쓸 수 있다 (주인 기록 tap_users).
- 기록: tap_built, tap_draws, tap_users, tap_winter.
"""
from ..config import B
from ..terrain import dist

TAP, PUMP = "수도", "양수기"


class SudoSystem:
    COMMANDS = {}

    def _tap_pump(self, x, y):
        best, bd = None, B["tap.pipe"]
        for s in self.structs.values():
            if s.kind == PUMP:
                d = dist(s.x, s.y, x, y)
                if d <= bd:
                    best, bd = s, d
        return best

    def tap_check_place(self, p):
        if self._tap_pump(p.x, p.y):
            return None
        return f"수도는 양수기에서 {int(B['tap.pipe'])}m 안에 놓는다. 관을 거기까지 묻어야 하니."

    def tap_built(self, p, name):
        if name != TAP:
            return
        p.tap_built = getattr(p, "tap_built", 0) + 1
        if p.tap_built <= 1 and not p.bot:
            p.say("양수기에서 대나무 관을 땅에 묻어 끌어오고 쇠 꼭지를 달았다. 비틀면 콸콸. 이제 강까지 물 길으러 안 가도 된다.", "good")

    def tap_flow(self, s):
        """물이 나오면 (양수기, 전기 길인가), 아니면 (None, 까닭)."""
        pump = self._tap_pump(s.x, s.y)
        if not pump:
            return None, "이어진 양수기가 없다."
        if not self.pump_source(pump):
            return None, "양수기가 끌 물이 없다. 강이 얼었다 (우물 곁 양수기는 겨울에도 돈다)."
        wired = self.grid_near(pump.x, pump.y)
        if not wired and pump.inv.get("전기", 0) < B["tap.cost"]:
            return None, "양수기에 전기가 없다. 양수기에 전지를 잇거나 전봇대로 전기를 끌자."
        return pump, wired

    def tap_draw(self, p, s):
        """farming._cmd_draw: 수도 곁. 받았으면 True, 못 받으면 False (까닭은 말한다)."""
        pump, wired = self.tap_flow(s)
        if not pump:
            p.say(f"꼭지를 비틀어도 물이 안 나온다. {wired}", "warn")
            return False
        if not wired:
            pump.inv["전기"] = max(0.0, pump.inv["전기"] - B["tap.cost"])
            self.structs_changed = True
        p.tap_draws = getattr(p, "tap_draws", 0) + 1
        if self.season == "겨울":
            p.tap_winter = getattr(p, "tap_winter", 0) + 1
        if s.owner != p.id:
            o = self.people.get(s.owner)
            if o is not None:
                o.tap_users = getattr(o, "tap_users", 0) + 1
        return True
