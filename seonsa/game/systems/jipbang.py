"""짚방석 (삼백열한째 장 "짚방석").

- 짚방석(마른풀 5 + 끈 1): 짚을 둥글게 틀어 엮은 깔개. 가방에 넣고 다닌다.
- 불 없는 밤에 짚방석을 깔고 자면 찬 땅 기운이 덜 올라와 체온이 B["jb.sleep"]배로만 식는다 (자는 중일 때만).
  열차 칸·움막·천막에서 자는 밤이 한결 견딜 만하다. 깨어 있으면 소용없다.
- 짚방석을 깔고 아침까지 푹 자면 B["jb.joy"]초 기쁨 (하루 한 번).
- 기록: jb_nights (짚방석 깔고 잔 밤).
"""
from ..config import B

JB = "짚방석"


class JipbangSystem:
    COMMANDS = {}

    def jb_cold(self, p):
        """survival: 자는 밤 체온 식는 배율."""
        a = p.action
        if not a or a.get("kind") != "sleep" or not p.has(JB):
            return 1.0
        if getattr(p, "jb_night", -1) != self.day_no:
            p.jb_night = self.day_no
            p.jb_nights = getattr(p, "jb_nights", 0) + 1
            if p.jb_nights <= 1 and not p.bot:
                p.say("짚방석을 깔고 누웠다. 엉덩이 밑이 포근하다. 땅 냉기가 덜 올라온다.", "info")
        return B["jb.sleep"]

    def jb_wake(self, p):
        """sleep: 아침에 깼을 때."""
        if not p.has(JB) or getattr(p, "jb_night", -1) not in (self.day_no, self.day_no - 1):
            return
        if getattr(p, "jb_joy_day", -1) == self.day_no:
            return
        p.jb_joy_day = self.day_no
        p.joy = max(getattr(p, "joy", 0.0), B["jb.joy"])
