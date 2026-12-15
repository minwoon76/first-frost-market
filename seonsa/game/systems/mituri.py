"""미투리 (칠백쉰다섯째 장 "미투리").

- 미투리(레시피: 실 4 + 끈 1): 물레로 자은 삼실을 촘촘히 꼬아 삼은 신. 짚신보다 질기고 발에 착 붙는다.
  가방에 있으면 신은 것이다 (짚신보다 먼저 신는다): 뭍 걸음 B["mtr.speed"]배, B["mtr.life"]m 걸어야 닳는다 (짚신의 네 배쯤).
  진창에선 짚신처럼 B["jin.shoe"]배 빨리 닳는다 (나막신·장화가 있으면 안 닳는다).
- 이웃에게 건네면 (social._give) 먼 길 가는 이에게 주는 귀한 선물: 정 +3 (mtr_gifts).
- 기록: mtr_walk(신고 걸은 m), mtr_worn(닳아 버린 켤레), mtr_gifts. 남은 거리 p.mtr_left (저장).
"""
from ..config import B

SHOE = "미투리"


class MituriSystem:
    def mtr_on(self, p):
        return p.inv.get(SHOE, 0) > 0

    def mtr_wear(self, p, d):
        left = getattr(p, "mtr_left", 0.0)
        if left <= 0:
            left = B["mtr.life"]
        left -= d
        p.mtr_walk = getattr(p, "mtr_walk", 0.0) + d
        if left <= 0:
            p.take(SHOE)
            p.mtr_worn = getattr(p, "mtr_worn", 0) + 1
            left = 0.0
            if not p.bot:
                p.say("미투리 바닥이 마침내 닳아 구멍이 났다. 짚신보다 몇 곱절은 오래 신었다. 삼실로 새로 삼자.", "warn")
        elif not p.bot and left < B["mtr.life"] * 0.1 <= left + d:
            p.say("미투리 바닥이 얇아졌다. 머지않아 해지겠다.", "info")
        p.mtr_left = left

    def mtr_gift(self, p, o, item):
        if item != SHOE:
            return
        p.mtr_gifts = getattr(p, "mtr_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 3

    def mtr_view(self, p):
        """미투리를 신었으면 남은 m (int), 아니면 -1."""
        if not self.mtr_on(p):
            return -1
        left = getattr(p, "mtr_left", 0.0)
        return int(left if left > 0 else B["mtr.life"])
