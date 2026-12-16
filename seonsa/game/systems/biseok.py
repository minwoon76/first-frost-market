"""비석치기 (이백아흔여덟째 장 "비석치기").

- 납작한 돌 둘(가방에 돌 2)로 논다: 하나는 금 너머에 세우고(비석), 하나를 던지거나 몸에 얹어 가서 쓰러뜨린다.
- 집 밖, 해 있고 비 아닐 때, 들판·자갈밭에서 (명령 biseok, 행동 B["bi.time"]초).
- 단계(STAGES)를 차례로 깬다: 던지기 → 한 발 뛰어 던지기 → 발등 → 무릎 → 배 → 어깨 → 머리. 단계가 오를수록 어렵다.
  맞힐 확률 = B["bi.base"] + 솜씨×B["bi.per"] - 단계×B["bi.step"] (0.05~0.95). 맞히면 다음 단계, 놓치면 처음부터.
  머리까지 다 깨면 한 판 다 깼다 (bi_clears, 큰 기쁨 B["bi.joy"]).
- 맞힐 때마다 솜씨(bi_skill)가 1씩 (많아야 B["bi.cap"]). 눈대중이 좋아져 돌팔매(sling.py)가 솜씨×B["bi.sling"]만큼 더 잘 맞는다.
- 곁(B["bi.r"]m) 이웃이 있으면 같이 논다: 이웃도 기뻐한다 (반).
- 기록: bi_plays, bi_stage, bi_best(가장 높이 깬 단계), bi_clears, bi_skill.
"""
from ..config import B
from ..terrain import MEADOW, GRAVEL

STAGES = ("던지기", "한 발 뛰어 던지기", "발등에 얹어 차기", "무릎에 끼워 가기", "배에 얹어 가기", "어깨에 얹어 가기", "머리에 이고 가기")


class BiseokSystem:
    COMMANDS = {"biseok": ("_cmd_biseok", True)}

    def bi_aim(self, p):
        """돌팔매가 더 잘 맞는 몫 (sling.py)."""
        return min(int(B["bi.cap"]), getattr(p, "bi_skill", 0)) * B["bi.sling"]

    def _cmd_biseok(self, p, msg):
        if p.inv.get("돌", 0) < 2:
            return p.say("납작한 돌 둘이 있어야 한다. 하나는 세우고 하나는 던진다.")
        if self.in_shelter(p.x, p.y):
            return p.say("마당으로 나가서 하자.")
        if self.dark > 0.6:
            return p.say("어두워서 비석이 안 보인다.")
        if self.weather in ("rain", "storm"):
            return p.say("땅이 질어 비석이 안 선다.")
        if self.cell(p.x, p.y) not in (MEADOW, GRAVEL):
            return p.say("판판한 들판이나 자갈밭에서 금을 긋자.")
        self._set_action(p, "biseok", B["bi.time"], {})
        return True

    def _bi_roll(self):
        return self.rng.random()

    def _finish_biseok(self, p, a):
        if p.inv.get("돌", 0) < 2:
            return False
        p.bi_plays = getattr(p, "bi_plays", 0) + 1
        st = min(getattr(p, "bi_stage", 0), len(STAGES) - 1)
        skill = min(int(B["bi.cap"]), getattr(p, "bi_skill", 0))
        chance = max(0.05, min(0.95, B["bi.base"] + skill * B["bi.per"] - st * B["bi.step"]))
        mate = self._jc_mate(p) if hasattr(self, "_jc_mate") else None
        name = STAGES[st]
        if self._bi_roll() >= chance:
            p.bi_stage = 0
            tail = f" {self.label_for(p, mate)}이(가) 깔깔 웃는다." if mate else ""
            return p.say(f"{name}… 탁! 돌이 비석 옆으로 빗나갔다. 처음부터 다시.{tail}", "info")
        p.bi_skill = min(int(B["bi.cap"]), skill + 1)
        p.bi_best = max(getattr(p, "bi_best", 0), st + 1)
        if mate:
            mate.joy = max(getattr(mate, "joy", 0.0), B["bi.joy"] * 0.5)
            p.known.add(mate.id)
            mate.known.add(p.id)
        if st + 1 >= len(STAGES):
            p.bi_stage = 0
            p.bi_clears = getattr(p, "bi_clears", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["bi.joy"])
            return p.say(f"머리에 이고 사뿐사뿐… 툭! 비석이 넘어졌다. 일곱 단계를 다 깼다! 눈대중이 한결 날카로워졌다.", "good")
        p.bi_stage = st + 1
        p.joy = max(getattr(p, "joy", 0.0), B["bi.joy"] * 0.3)
        return p.say(f"{name} 성공! 딱 소리와 함께 비석이 넘어졌다. 다음은 '{STAGES[st + 1]}'.", "good")
