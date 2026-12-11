"""칫솔 (사백스물셋째 장 "칫솔").

- 이에 단것이 낀다(p.teeth 0~100): 단것(엿·꿀·곶감·약과·호떡·뻥튀기·강정·초코바 …)을 먹을 때마다 B["teeth.sweet"],
  다른 것을 먹어도 B["teeth.meal"]씩 쌓인다.
- 날이 밝을 때 쌓인 것이 B["teeth.ache"]를 넘었으면 (넘은 만큼) 이가 욱신거리기 시작한다(치통, p.ache_until,
  B["teeth.ache_secs"]초). 아픈 동안은 씹기가 힘들어 먹어도 배가 B["teeth.k"]배만 찬다 (items._eat).
- 칫솔(레시피, 대나무 1 + 마른풀 1): 대나무 끝을 잘게 쪼개 솔처럼 만들고 마른풀 손잡이를 감았다.
  닦기(use "칫솔"): 소금이 있으면 하나를 찍어 박박 닦아 낀 것이 말끔히 빠지고, 없으면 반쯤만 빠진다.
  아픈 중에 소금으로 닦으면 치통이 B["teeth.cure"]배로 줄어든다.
- 기록: teeth, ache_until, teeth_brushes, teeth_aches.
"""
from ..config import B

BRUSH = "칫솔"
SWEETS = ("엿", "꿀", "곶감", "식혜", "약과", "호떡", "뻥튀기", "팥빙수", "강정", "다식", "송편", "조청", "꿀떡", "건빵", "초코바", "오디청", "대추")


class ChisolSystem:
    COMMANDS = {}

    def teeth_made(self, p, name):
        if name != BRUSH:
            return
        p.teeth_made = getattr(p, "teeth_made", 0) + 1
        if p.teeth_made <= 1 and not p.bot:
            p.say("대나무 끝을 잘게 쪼개 솔처럼 만들고 마른풀로 손잡이를 감았다. 칫솔이다! 소금을 찍어 닦으면 개운하겠다.", "good")

    def teeth_aching(self, p):
        return self.t < getattr(p, "ache_until", 0.0)

    def teeth_chew(self, p, item):
        """items._eat: 먹은 것이 이에 끼고, 아프면 배가 덜 찬다 (곱할 값)."""
        if p.bot:
            return 1.0
        p.teeth = min(100.0, getattr(p, "teeth", 0.0) + (B["teeth.sweet"] if item in SWEETS else B["teeth.meal"]))
        if self.teeth_aching(p):
            if self.rng.random() < 0.3:
                p.say("아야! 씹을 때마다 어금니가 욱신거린다. 칫솔로 닦아야겠다.", "warn")
            return B["teeth.k"]
        return 1.0

    def teeth_brush(self, p):
        """items._use "칫솔"."""
        before = getattr(p, "teeth", 0.0)
        salt = p.has("소금")
        if salt:
            p.take("소금")
            p.teeth = 0.0
        else:
            p.teeth = before * 0.5
        p.teeth_brushes = getattr(p, "teeth_brushes", 0) + 1
        msg = "소금을 찍어 박박 닦았다. 입안이 화하고 개운하다." if salt else "맨 칫솔로 닦았다. 반쯤은 빠졌다. 소금을 찍으면 말끔할 텐데."
        if self.teeth_aching(p) and salt:
            left = p.ache_until - self.t
            p.ache_until = self.t + left * B["teeth.cure"]
            msg += " 욱신거리던 이가 한결 낫다."
        return p.say(msg, "good")

    def _step_chisol(self, dt):
        day = self.day_no
        if getattr(self, "_teeth_day", None) == day:
            return
        first = getattr(self, "_teeth_day", None) is None
        self._teeth_day = day
        if first:
            return
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            over = getattr(p, "teeth", 0.0) - B["teeth.ache"]
            if over <= 0 or self.teeth_aching(p):
                continue
            if self.rng.random() < min(1.0, over / max(1.0, 100.0 - B["teeth.ache"])):
                p.ache_until = self.t + B["teeth.ache_secs"]
                p.teeth_aches = getattr(p, "teeth_aches", 0) + 1
                if p.present:
                    p.say("아침부터 어금니가 욱신욱신 쑤신다. 단것이 끼었나 보다. 소금 찍은 칫솔로 닦자.", "warn")
