"""시래기 (이백일흔넷째 장 "시래기").

- 무를 거두면 무청도 함께 딴다 (farming 무씨 거두기 → siraegi_tops, 무청 = 무 수만큼).
- 무청을 덕장에 걸면 꾸덕꾸덕 말라 **시래기**가 된다 (rack RAW 무청 → 시래기). 마른 시래기는 겨울 내내 썩지 않는다.
- 시래깃국(레시피, 시래기 2 + 토기, 불, 두 사발): 먹으면 배가 차고 몸이 B["sir.warm"] 데워진다.
  겨울엔 B["sir.full"]초 동안 허기가 B["sir.slow"]배로 천천히 준다 (구수하고 든든하다, sir_hunger).
- 기록: sir_tops, sir_eaten, sir_winter.
"""
from ..config import B

TOPS = "무청"


class SiraegiSystem:
    def siraegi_tops(self, p, n):
        got = p.add(TOPS, n)
        p.sir_tops = getattr(p, "sir_tops", 0) + got
        return f" 무청 {got}단도 따 두었다. 덕장에 걸어 말리면 겨울 시래기." if got else ""

    def siraegi_eat(self, p):
        p.sir_eaten = getattr(p, "sir_eaten", 0) + 1
        p.warmth = min(100.0, p.warmth + B["sir.warm"])
        if self.season == "겨울":
            p.sir_winter = getattr(p, "sir_winter", 0) + 1
            p.sir_until = self.t + B["sir.full"]
            p.say("구수한 시래깃국 한 사발. 뜨끈한 국물이 언 속을 데우고, 한동안 든든하다.", "good")
        else:
            p.say("구수한 시래깃국 한 사발. 속이 따뜻하다.", "good")

    def sir_hunger(self, p):
        return B["sir.slow"] if self.t < getattr(p, "sir_until", 0.0) else 1.0
