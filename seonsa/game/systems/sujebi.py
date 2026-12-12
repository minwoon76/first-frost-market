"""수제비 (삼백스물넷째 장 "수제비").

- 수제비(가루 2 + 물 토기 1, 불 → 2, 토기는 돌려받는다): 가루 반죽을 손으로 뚝뚝 떼어 끓는 물에 넣는다.
- 먹으면(food "sujebi") 배가 차고 몸이 데워진다. 몸이 B["sj2.cold_below"]보다 식었으면 체온이 B["sj2.warm"] 더 오른다.
  비·눈 오는 날 먹으면 "비 오는 날엔 수제비" 기쁨이 B["sj2.rain_joy"]. 곁(4m) 이웃도 냄새에 웃는다.
- 기록: sj2_made, sj2_eaten, sj2_rain.
"""
from ..config import B
from ..terrain import dist

SOUP = "수제비"


class SujebiSystem:
    COMMANDS = {}

    def sj2_made(self, p, name):
        if name != SOUP:
            return
        p.sj2_made = getattr(p, "sj2_made", 0) + 1
        if p.sj2_made <= 1 and not p.bot:
            p.say("반죽을 얇게 뚝뚝 떼어 끓는 물에 넣었다. 수제비다! 엄마가 비 오는 날 끓여 주던 그 냄새.", "good")

    def sujebi_eat(self, p):
        """items._eat: 수제비를 먹은 뒤."""
        p.sj2_eaten = getattr(p, "sj2_eaten", 0) + 1
        msg = "후루룩, 뜨끈한 국물에 쫄깃한 수제비. 속이 확 풀린다."
        if p.warmth < B["sj2.cold_below"]:
            p.warmth = min(100.0, p.warmth + B["sj2.warm"])
            msg += " 언 몸이 녹는다."
        if self.weather in ("rain", "storm"):
            p.sj2_rain = getattr(p, "sj2_rain", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["sj2.rain_joy"])
            msg += " 역시 비 오는 날엔 수제비다."
            for o in self.people.values():
                if o is not p and o.alive and o.present and dist(o.x, o.y, p.x, p.y) <= 4.0:
                    o.joy = max(getattr(o, "joy", 0.0), B["sj2.rain_joy"] * 0.5)
        if not p.bot:
            p.say(msg, "good")
