"""쇠죽 (칠백아흔넷째 장 "쇠죽").

- 쇠죽(레시피, 마른풀 2 + 콩 1 + 물 토기 1, 불, 송아지를 들이고 나서): 여물에 콩을 넣어 가마솥에 푹 끓인 소 밥. 두 동이.
- 여물 주기(cow.py)에 가방에 쇠죽이 있으면 마른풀 대신 쇠죽 한 동이를 준다:
  · 뜨끈한 쇠죽은 속까지 데워 겨울에 외양간이 없어도 송아지가 자라고, 그 밤 소가 떨지 않는다.
  · 송아지는 B["sjk.grow"]번 더 먹은 셈으로 자란다. 다 자란 소는 이튿날 아침 소똥 거름이 B["sjk.dung"]개 더.
- 기록: sjk_feeds, sjk_day(쇠죽 준 날).
"""
from ..config import B

MASH = "쇠죽"


class SoejukSystem:
    COMMANDS = {}

    def sjk_feed(self, p):
        """cow_feed: 쇠죽을 줬으면 True (마른풀을 안 쓴다)."""
        if not p.take(MASH, 1):
            return False
        p.sjk_day = self.day_no
        p.sjk_feeds = getattr(p, "sjk_feeds", 0) + 1
        return True

    def sjk_warm(self, p, day):
        """그날 쇠죽을 먹었나."""
        return getattr(p, "sjk_day", None) == day

    def sjk_view(self, p):
        if not self.cow_of(p):
            return None
        return [1 if self.sjk_warm(p, self.day_no) else 0, getattr(p, "sjk_feeds", 0)]
