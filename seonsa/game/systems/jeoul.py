"""저울 (사백열여섯째 장 "저울").

- 저울(레시피, 장작 1 + 끈 2 + 토기 2 + 돌 1, 돌도끼): 장대 한가운데에 끈을 매고 양 끝에 토기 접시를 단다. 한쪽엔 물건,
  한쪽엔 무게를 아는 돌 추. 재래시장 채소 가게 앞의 그 접시저울.
- 가판 주인이 저울을 지니고 있으면(어디 있든) 그 가판은 "저울로 다는 가판":
  - 속일 걱정이 없으니 값을 B["scale.mult"]배 받는다 (market.stall_price 에 scale_mult).
  - 주민은 가판을 고를 때 저울 가판을 먼저 찾고, B["scale.range"]배 먼 데서도 찾아온다 (bots.shop_maybe).
  - 팔릴 때 산 사람이 "저울 눈금을 확인했다" 하고 주인 기록 scale_sales 가 오른다.
- 저울을 쓰면(items._use) 제 몸을 단다: 배가 고프면 가볍고 든든하면 무겁다. 처음 달면 "지하철 타기 전보다 빠졌다"며
  기쁨 B["scale.joy"]초. 하루 한 번.
- 기록: scale_made, scale_sales, scale_weighs, scale_day.
"""
from ..config import B

SCALE = "저울"


class JeoulSystem:
    COMMANDS = {}

    def scale_made(self, p, name):
        """crafting: 저울을 만들었다."""
        if name == SCALE:
            p.scale_made = getattr(p, "scale_made", 0) + 1

    def scale_stall(self, s):
        """주인이 저울을 지닌 가판인가."""
        o = self.people.get(getattr(s, "owner", None))
        return bool(o and o.alive and o.inv.get(SCALE, 0) > 0)

    def scale_mult(self, s):
        """market.stall_price: 저울로 다는 가판은 제값을 더 받는다."""
        return B["scale.mult"] if self.scale_stall(s) else 1.0

    def scale_range(self, s):
        """bots.shop_maybe: 저울 가판은 더 멀리서도 찾아온다."""
        return B["scale.range"] if self.scale_stall(s) else 1.0

    def scale_sold(self, p, s, item):
        """market._cmd_stall_buy: 팔린 뒤."""
        if not self.scale_stall(s):
            return
        o = self.people.get(s.owner)
        o.scale_sales = getattr(o, "scale_sales", 0) + 1
        if not p.bot and p is not o:
            p.out.append({"k": "", "m": f"{s.name} 저울 접시가 반듯하게 맞는다. 눈금을 속이지 않는 집이다."})

    def scale_weigh(self, p):
        """items._use "저울": 제 몸을 단다."""
        if getattr(p, "scale_day", -1) == self.day_no:
            return p.say("오늘은 벌써 몸을 달아 봤다.")
        p.scale_day = self.day_no
        p.scale_weighs = getattr(p, "scale_weighs", 0) + 1
        kg = round(B["scale.base"] - (100.0 - p.hunger) * B["scale.per"], 1)
        if p.scale_weighs == 1:
            p.joy = max(getattr(p, "joy", 0.0), B["scale.joy"])
            return p.say(f"돌 추를 하나씩 올려 제 몸을 달아 보니 {kg}kg쯤. 지하철 타기 전보다 쏙 빠졌다. 다이어트는 선사시대가 답이었다.", "good")
        if p.hunger < 35:
            return p.say(f"{kg}kg쯤. 눈에 띄게 가벼워졌다. 뭘 좀 든든히 먹자.", "warn")
        return p.say(f"{kg}kg쯤. 몸이 단단해졌다.")

    def scale_view(self, viewer):
        """곁(60m)의 저울로 다는 가판 id."""
        from ..terrain import dist
        return [s.id for s in self.structs.values() if s.kind == "가판" and dist(s.x, s.y, viewer.x, viewer.y) < 60 and self.scale_stall(s)]
