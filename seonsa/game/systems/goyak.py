"""고약 (이백쉰넷째 장 "고약").

- 고약(레시피, 송진 1 + 들기름 1, 토기·불 → 3): 송진을 들기름에 녹여 졸인 까만 약. 한지에 펴 상처에 붙인다.
- 붙이면(쓰기) 체력이 B["goyak.heal"] 오르고, B["goyak.secs"]초 동안 상처가 덧나지 않아
  저절로 낫는 빠르기가 B["goyak.regen"]배 (survival, goyak_regen).
- 기록: goyak_made, goyak_used, goyak_healed(고약으로 더 나은 체력).
"""
from ..config import B

SALVE = "고약"


class GoyakSystem:
    def goyak_made(self, p, name):
        """crafting 이 만든 뒤 부른다."""
        if name != SALVE:
            return
        p.goyak_made = getattr(p, "goyak_made", 0) + 1
        if p.goyak_made <= 1:
            p.say("송진을 들기름에 녹여 까맣게 졸였다. 고약이다. 상처에 붙이면 고름이 빠지고 새살이 돋는다.", "good")

    def goyak_left(self, p):
        return max(0.0, getattr(p, "goyak_until", 0.0) - self.t)

    def goyak_regen(self, p):
        """survival 이 부른다: 고약 붙인 동안 저절로 낫는 빠르기."""
        if self.goyak_left(p) <= 0:
            return 1.0
        k = B["goyak.regen"]
        p.goyak_healed = getattr(p, "goyak_healed", 0.0) + B["person.regen"] * (k - 1.0) * 0.1
        return k

    def goyak_use(self, p):
        """items.use 가 부른다."""
        if p.hp >= 100.0:
            return p.say("다친 데가 없다. 고약은 아껴 두자.")
        p.take(SALVE)
        before = p.hp
        p.hp = min(100.0, p.hp + B["goyak.heal"])
        p.goyak_until = self.t + B["goyak.secs"]
        p.goyak_used = getattr(p, "goyak_used", 0) + 1
        p.goyak_healed = getattr(p, "goyak_healed", 0.0) + (p.hp - before)
        p.say(f"한지에 고약을 펴 상처에 붙였다. 화끈하더니 욱신거림이 가신다. {int(B['goyak.secs'] // 60)}분 남짓 상처가 빨리 아문다.", "good")
