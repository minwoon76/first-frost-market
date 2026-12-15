"""골무 (칠백쉰아홉째 장 "골무").

- 뼈바늘을 쓰는 바느질 레시피(털신·삼베옷·두루마기·털장갑…)를 마치면, 골무가 없을 때 B["gmu.prick"] 확률로
  바늘에 손끝을 찔린다: 체력 -B["gmu.hurt"], "아야!" (gmu_pricks). 사람만 (주민은 손에 익어 안 찔린다).
- 골무(레시피: 가죽 1 + 실 1, 뼈바늘): 손끝에 끼우는 가죽 고깔. 가방에 있으면 끼운 것이다:
  바늘에 안 찔리고, 바느질이 B["gmu.speed"]배 시간으로 빨라진다 (crafting → gmu_speed).
  B["gmu.life"]벌을 지으면 구멍이 나 해진다 (남은 벌 p.gmu_left, 저장).
- 기록: gmu_pricks(찔린 번), gmu_saved(골무 덕에 안 찔린 바느질), gmu_worn(해진 골무).
"""
from ..config import B, RECIPES

THIMBLE = "골무"
NEEDLE = "뼈바늘"


class GolmuSystem:
    def gmu_sewing(self, name):
        rec = RECIPES.get(name) or {}
        return NEEDLE in (rec.get("tools") or ())

    def gmu_on(self, p):
        return p.inv.get(THIMBLE, 0) > 0

    def gmu_speed(self, p, name):
        if self.gmu_sewing(name) and self.gmu_on(p):
            return B["gmu.speed"]
        return 1.0

    def gmu_made(self, p, name):
        """바느질 레시피를 마친 뒤: 골무가 있으면 닳고, 없으면 찔릴 수 있다."""
        if not self.gmu_sewing(name) or p.bot:
            return
        if self.gmu_on(p):
            p.gmu_saved = getattr(p, "gmu_saved", 0) + 1
            left = getattr(p, "gmu_left", 0) or int(B["gmu.life"])
            left -= 1
            if left <= 0:
                p.take(THIMBLE)
                p.gmu_worn = getattr(p, "gmu_worn", 0) + 1
                left = 0
                p.say("골무 끝에 바늘구멍이 숭숭 나 해졌다. 가죽 한 조각으로 새로 꿰매자.", "warn")
            elif p.gmu_saved == 1:
                p.say("골무 낀 손끝으로 바늘 뒤를 꾹 밀었다. 찔릴 걱정 없이 술술 나간다.", "good")
            p.gmu_left = left
            return
        if self.rng.random() >= B["gmu.prick"]:
            return
        p.hp -= B["gmu.hurt"]
        p.gmu_pricks = getattr(p, "gmu_pricks", 0) + 1
        p.cause = "바늘"
        if p.gmu_pricks == 1:
            p.say("아야! 바늘 뒤를 밀다 손끝을 콕 찔렸다. 빨간 피가 송골송골. 가죽 골무를 끼우면 안 찔린다.", "warn")
        else:
            p.say("아야! 또 바늘에 찔렸다. 골무가 있어야겠다.", "warn")
        if p.hp <= 0:
            self._down(p, "바늘")

    def gmu_view(self, p):
        """[찔린 번, 골무 남은 벌(없으면 -1)]."""
        left = -1
        if self.gmu_on(p):
            left = getattr(p, "gmu_left", 0) or int(B["gmu.life"])
        return [getattr(p, "gmu_pricks", 0), left]
