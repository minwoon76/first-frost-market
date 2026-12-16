"""주먹밥 (삼백스물둘째 장 "주먹밥").

- 주먹밥(쌀밥 1 + 소금 1 → 3): 소금 친 밥을 꼭꼭 뭉친다. 상하지 않고 한 덩이에 배가 든든하다 (food).
- 머리맡 주먹밥: 자다가 배가 B["jm.hungry"] 아래로 꺼지면 가방의 주먹밥을 하나 꺼내 먹고 도로 잠든다
  (주먹밥이 없으면 배고파 깬다, sleep.py). 긴 겨울밤에 굶주려 깨지 않는다.
- 기록: jm_made, jm_night.
"""
from ..config import B, ITEMS

RICEBALL = "주먹밥"


class JumeokSystem:
    COMMANDS = {}

    def jm_made(self, p, name):
        if name != RICEBALL:
            return
        p.jm_made = getattr(p, "jm_made", 0) + 1
        if p.jm_made <= 1 and not p.bot:
            p.say("소금 친 밥을 꼭꼭 뭉쳐 주먹밥을 만들었다. 엄마가 소풍 날 싸 주던 그 맛. 머리맡에 두면 밤에 배고파 깨지 않는다.", "good")

    def jm_night(self, p):
        """sleep.py: 자다가 배가 꺼졌을 때. 먹었으면 True (계속 잔다)."""
        if p.hunger >= B["jm.hungry"] or not p.has(RICEBALL):
            return False
        spec = (ITEMS.get(RICEBALL) or {}).get("food") or {}
        p.take(RICEBALL)
        p.hunger = min(100.0, p.hunger + spec.get("hunger", 40))
        p.jm_night = getattr(p, "jm_night", 0) + 1
        if not p.bot:
            p.say("자다가 배가 꺼져 머리맡 주먹밥을 더듬어 먹었다. 우물우물... 도로 잠이 든다.", "good")
        return True
