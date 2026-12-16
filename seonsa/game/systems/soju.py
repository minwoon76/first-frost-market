"""소주 (삼백스무째 장 "소주").

- 발명(invent): 소줏고리(토기 2 + 진흙 2): 아래 솥·위 냉각 그릇이 맞물린 흙 증류기. 들고 다니는 연장.
- 소주(막걸리 2, 소줏고리, 불 → 1): 막걸리를 끓여 김을 식혀 받은 맑은 술. 이슬처럼 똑똑 떨어진다.
- 마시면(food "soju") 몸이 확 달아오르고 B["soju.secs"]초 동안 추위를 B["soju.cold"]배로 덜 탄다 (weather_cold).
  다친 몸이면 상처를 소주로 씻어 체력이 B["soju.heal"] 오른다 (소독). 독해서 금방 취한다 (tipsy).
- 기록: soju_still, soju_made, soju_drunk, soju_heals, soju_until.
"""
from ..config import B

STILL, SOJU = "소줏고리", "소주"


class SojuSystem:
    COMMANDS = {}

    def soju_made_note(self, p, name):
        if name == STILL:
            p.soju_still = getattr(p, "soju_still", 0) + 1
            if p.soju_still <= 1 and not p.bot:
                p.say("흙솥 위에 찬물 담을 그릇을 맞물려 소줏고리를 빚었다. 과학 시간의 증류 실험이 이렇게 쓰일 줄이야.", "good")
        elif name == SOJU:
            p.soju_made = getattr(p, "soju_made", 0) + 1
            if p.soju_made <= 1 and not p.bot:
                p.say("막걸리를 끓이자 김이 위 그릇에 맺혀 맑은 이슬로 똑똑 떨어진다. 소주다! 독한 냄새가 코를 찌른다.", "good")

    def soju_drink(self, p):
        """items._eat: 소주를 마신 뒤."""
        p.soju_drunk = getattr(p, "soju_drunk", 0) + 1
        p.soju_until = self.t + B["soju.secs"]
        if p.hp < 100:
            p.hp = min(100.0, p.hp + B["soju.heal"])
            p.soju_heals = getattr(p, "soju_heals", 0) + 1
            if not p.bot:
                p.say("소주를 한 모금 머금어 상처에 뿜었다. 화끈! 소독은 됐다. 남은 한 모금에 온몸이 달아오른다.", "good")
        elif not p.bot:
            p.say(f"캬- 목이 타들어 간다. 온몸이 후끈해졌다. {int(B['soju.secs'] // 60)}분 남짓 추위를 덜 탄다.", "good")

    def soju_cold(self, p):
        return B["soju.cold"] if self.t < getattr(p, "soju_until", 0.0) else 1.0
