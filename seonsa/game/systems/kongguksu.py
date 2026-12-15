"""콩국수 (칠백여든여덟째 장 "콩국수").

- 콩국수(레시피, 콩물 1 + 가루 1 + 소금 1, 불, 콩물을 내고 나서): 밀가루 반죽을 밀어 썬 국수를 삶아 찬물에 헹구고
  뽀얀 콩물에 말아 소금 간을 한다. 두 그릇.
- 먹기 (items._eat → kgs_ate):
  · 속까지 시원해 몸에 쌓인 더위가 B["kgs.cool"] 내린다.
  · B["kgs.secs"]초 동안 땡볕 더위가 B["kgs.heat"]배로 덜 쌓인다 (heat.heat_k).
  · 고소한 콩 기운에 기력이 B["kgs.stam"] 찬다.
  · 가방에 얼음덩이가 있으면 하나 띄워 먹는다: 더위가 B["kgs.ice"] 더 내리고 더 기쁘다.
  · 여름이 아니면 시원하기만 하고 덜 반갑다 (더위 막기 없음).
- 기록: kgs_eaten, kgs_iced.
"""
from ..config import B

NOODLE = "콩국수"
ICE = "얼음덩이"


class KongguksuSystem:
    COMMANDS = {}

    def kgs_heat(self, p):
        """heat.heat_k: 콩국수 먹은 뒤 땡볕 더위 배율."""
        return B["kgs.heat"] if self.t < getattr(p, "kgs_until", 0.0) else 1.0

    def kgs_ate(self, p, item):
        if item != NOODLE:
            return
        p.kgs_eaten = getattr(p, "kgs_eaten", 0) + 1
        p.stamina = min(100.0, p.stamina + B["kgs.stam"])
        cool = B["kgs.cool"]
        iced = p.take(ICE, 1)
        if iced:
            cool += B["kgs.ice"]
            p.kgs_iced = getattr(p, "kgs_iced", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["kgs.ice_joy"])
        p.heat = max(0.0, getattr(p, "heat", 0.0) - cool)
        if self.season != "여름":
            p.say("콩국수를 후루룩 먹었다. 고소하긴 한데 날이 서늘해 국물이 좀 차다. 콩국수는 역시 한여름이지.", "info")
            return
        p.kgs_until = self.t + B["kgs.secs"]
        p.say(("얼음덩이 하나 동동 띄운 콩국수를 국물까지 들이켰다. 이가 시리게 시원하다!" if iced else
               "뽀얀 콩국물에 만 국수를 후루룩, 국물까지 들이켰다. 속이 시원하고 고소하다.")
              + " (한동안 땡볕 더위가 덜 쌓인다)", "good")

    def kgs_view(self, p):
        left = max(0, int(getattr(p, "kgs_until", 0.0) - self.t))
        if not (left or p.inv.get(NOODLE) or getattr(p, "kgs_eaten", 0)):
            return None
        return [left, getattr(p, "kgs_eaten", 0), getattr(p, "kgs_iced", 0)]
