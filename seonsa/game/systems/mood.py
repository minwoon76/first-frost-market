"""기분: 몸 상태를 얼굴 표정 하나로 줄인다. 화면은 이 값으로 눈·눈썹·입을 그린다.

우선순위 (위가 먼저): 쓰러짐 > 다침 > 겁 > 추위 > 배고픔 > 지침 > 기쁨 > 평온.
기준 값은 data/balance.json 의 mood 그룹 (관리자 화면에서 조절).
"""
from ..config import B
from ..terrain import dist

MOODS = ("calm", "happy", "tired", "hungry", "cold", "scared", "hurt", "down", "sleep", "sick")


class MoodSystem:
    def _step_mood(self, dt):
        for p in self.people.values():
            j = getattr(p, "joy", 0.0)
            if j > 0:
                p.joy = max(0.0, j - dt)

    def _scared(self, p):
        if self.is_safe(p):
            return False
        r = B["mood.fear_range"]
        for tg in self.tigers.values():
            if tg.state in ("approach", "stalk", "charge") and dist(tg.x, tg.y, p.x, p.y) < r:
                return True
        return False

    def mood_of(self, p):
        if p.downed:
            return "down"
        if p.action and p.action.get("kind") == "sleep":
            return "sleep"
        if p.hp < B["mood.hurt_below"]:
            return "hurt"
        if getattr(p, "ill", ""):
            return "sick"
        if self._scared(p):
            return "scared"
        if p.warmth < B["mood.cold_below"]:
            return "cold"
        if p.hunger < B["mood.hungry_below"]:
            return "hungry"
        if p.stamina < B["mood.tired_below"]:
            return "tired"
        if getattr(p, "joy", 0.0) > 0:
            return "happy"
        if p.hunger > 70 and p.warmth > 70 and self.fire_at(p.x, p.y):
            return "happy"    # 배부르고 따뜻한 불가
        return "calm"
