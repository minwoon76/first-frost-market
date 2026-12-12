"""통조림 (삼백일흔넷째 장 "통조림").

- 발명(invent): 깡통(쇠 1, 돌도끼; 한 번에 셋): 쇠를 얇게 펴서 둥글게 말고 바닥을 접어 붙인 통.
- 통조림(깡통 1 + 생고기 1 + 소금 1, 불), 생선 통조림(깡통 1 + 물고기 1 + 소금 1, 불):
  소금 친 고기를 깡통에 담아 끓는 물에 푹 삶고 뚜껑을 두드려 막는다. 여름에도 가방·창고에서 상하지 않는다
  (farming._step_spoil 은 생고기·물고기만 썩힌다).
- 먹으면(food "can": 1) 빈 깡통이 돌아와 다시 쓴다. 겨울에 먹으면 B["can.winter_joy"]초 기쁨
  ("한겨울에 여름 고기 맛"), 배고픔이 B["can.hungry"] 아래일 때 먹으면 B["can.hungry_bonus"] 더 찬다.
- 기록: can_made(통조림 담근 수), can_eaten, can_winter.
"""
from ..config import B

CAN = "깡통"
CANNED = ("통조림", "생선 통조림")


class TongjorimSystem:
    COMMANDS = {}

    def can_made(self, p, name):
        if name not in CANNED:
            return
        p.can_made = getattr(p, "can_made", 0) + 1
        if p.can_made <= 1 and not p.bot:
            p.say("소금 친 고기를 깡통에 담아 끓는 물에 푹 삶고 뚜껑을 두드려 막았다. 이제 한여름에도 상하지 않는다. 편의점 선반의 참치캔이 떠오른다.", "good")

    def can_eat(self, p, hunger_before):
        """items._eat: 통조림을 먹은 뒤."""
        p.can_eaten = getattr(p, "can_eaten", 0) + 1
        p.add(CAN)
        msg = "뚜껑을 비틀어 따니 짭짤한 고기 냄새. 빈 깡통은 씻어서 다시 쓴다."
        if hunger_before < B["can.hungry"]:
            p.hunger = min(100.0, p.hunger + B["can.hungry_bonus"])
            msg += " 굶주린 배에 쏙 들어간다."
        if self.season == "겨울":
            p.can_winter = getattr(p, "can_winter", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["can.winter_joy"])
            msg += " 눈 덮인 한겨울에 여름 고기 맛이라니!"
        p.say(msg, "good")
