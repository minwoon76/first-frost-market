"""안경 (삼백일흔째 장 "안경").

- 발명(invent): 안경(유리 1 + 쇠 1, 돌도끼; 얼굴에 쓰는 물건 wear "glasses"):
  유리알 둘을 숯돌에 갈아 쇠줄 테에 끼운다. 지하철에서 깨어났을 때 어디론가 날아가 버린 그 안경.
  이제야 세상이 또렷하다.
- 쓰고 있으면 (가방에 있으면 얼굴에 쓴다)
  - 손으로 하는 잔일(만들기·짓기)이 B["glass.k"]배 시간에 끝난다 (crafting dur),
  - 처음 쓸 때 "세상이 또렷하다" (glass_worn).
- 기록: glass_made, glass_crafts.
"""
from ..config import B

GLASSES = "안경"


class AngyeongSystem:
    COMMANDS = {}

    def glass_made_now(self, p, name):
        if name != GLASSES:
            return
        p.glass_made = getattr(p, "glass_made", 0) + 1
        if p.glass_made <= 1 and not p.bot:
            p.say("유리알 둘을 쇠줄 테에 끼워 썼다. 와... 나뭇잎 결까지 또렷하다. 사고 나던 날 잃어버린 안경이 이제야 돌아왔다.", "good")

    def glass_speed(self, p):
        """crafting._start_craft: 안경을 쓰면 잔일이 빠르다."""
        if not p.inv.get(GLASSES):
            return 1.0
        p.glass_crafts = getattr(p, "glass_crafts", 0) + 1
        return B["glass.k"]
