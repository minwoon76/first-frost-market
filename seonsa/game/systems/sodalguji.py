"""소달구지 (칠백아흔셋째 장 "소달구지").

- 말이 없어도 다 자란 소가 있으면 달구지를 짓고 멜 수 있다 (recipes 달구지 "after_or": "소").
- 소 + 달구지 (말 없이): 소가 달구지를 끈다.
  · 짐을 B["sdj.cap"]개 더 싣는다 (entities.inv_cap). 소는 힘이 세서 말 달구지보다 더 싣는다.
  · 소걸음이라 느리다: 걸음 B["sdj.slow"]배. 오늘 여물을 못 먹은 소는 더 느릿느릿 B["sdj.hungry"]배.
  · 돌길(road) 위에선 바퀴가 잘 굴러 덜 느리다 (B["sdj.road"]배를 더 곱한다).
- 기록: sdj_haul(한 번에 실은 가장 많은 짐), sdj_days(소달구지를 끈 날 수).
"""
from ..config import B

OX, CART, HORSE = "소", "달구지", "말"


class SodalgujiSystem:
    COMMANDS = {}

    def sdj_on(self, p):
        return bool(p.inv.get(OX)) and bool(p.inv.get(CART)) and not p.inv.get(HORSE)

    def sdj_speed(self, p):
        """survival 걸음 배율."""
        if not self.sdj_on(p):
            return 1.0
        k = B["sdj.slow"] * self.cil_slow(p)   # 앓는 소 (soalli.py)
        if getattr(p, "cow_fed_day", None) != self.day_no:
            k *= B["sdj.hungry"]
        if self.road_at(p.x, p.y):
            k *= B["sdj.road"]
        if getattr(p, "sdj_day", None) != self.day_no:
            p.sdj_day = self.day_no
            p.sdj_days = getattr(p, "sdj_days", 0) + 1
        n = p.count()
        if n > getattr(p, "sdj_haul", 0):
            p.sdj_haul = n
        return min(1.0, k)

    def sdj_view(self, p):
        if not self.sdj_on(p):
            return None
        return [getattr(p, "sdj_haul", 0), 1 if getattr(p, "cow_fed_day", None) == self.day_no else 0]
