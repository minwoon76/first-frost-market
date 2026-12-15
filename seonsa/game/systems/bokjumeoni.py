"""복주머니 (칠백쉰여섯째 장 "복주머니").

- 복주머니(레시피: 삼베 1 + 실 1): 삼베 조각을 둥글게 오므려 주름 잡고 끈을 꿴 주머니. 허리춤에 단다.
- 가방에 복주머니가 있으면 조가비(돈)를 그 안에 넣어 허리에 꽁꽁 묶어 둔다: 소매치기(social._finish_steal)가
  조가비와 복주머니는 못 빼 간다 (bjm_guard). 대신 다른 것을 빼 간다. 막아 낸 번은 bjm_saved.
- 설날(봄 첫날 ~ B["bjm.days"]일째) 주민에게 세배하면, 복주머니를 차고 있으니 "복 많이 받아라" 하며 세뱃돈을
  B["bjm.money"]닢 더 넣어 준다 (seol._finish_sebae → bjm_sebae).
- 이웃에게 복주머니를 건네면 (social._give) 정 +B["bjm.bond"], 설 무렵이면 두 배 (bjm_gifts).
- 기록: bjm_saved, bjm_money, bjm_gifts.
"""
from ..config import B

POUCH = "복주머니"
MONEY = "조가비"


class BokjumeoniSystem:
    def bjm_on(self, p):
        return p.inv.get(POUCH, 0) > 0

    def bjm_seol_time(self):
        return self.season == "봄" and self.season_day()[0] <= int(B["bjm.days"])

    def bjm_guard(self, o, choices):
        """소매치기가 고를 짐에서 복주머니 속 조가비와 주머니를 뺀다."""
        if not self.bjm_on(o):
            return choices
        kept = [i for i in choices if i not in (POUCH, MONEY)]
        if len(kept) < len(choices) and o.inv.get(MONEY, 0) > 0:
            o.bjm_saved = getattr(o, "bjm_saved", 0) + 1
        return kept

    def bjm_sebae(self, p):
        """주민에게 세배: 복주머니를 찼으면 세뱃돈을 더 받는다. 더 받은 닢 수."""
        if not self.bjm_on(p):
            return 0
        got = max(0, p.add(MONEY, int(B["bjm.money"])))
        p.bjm_money = getattr(p, "bjm_money", 0) + got
        return got

    def bjm_gift(self, p, o, item):
        if item != POUCH:
            return
        p.bjm_gifts = getattr(p, "bjm_gifts", 0) + 1
        if o.bot:
            k = 2 if self.bjm_seol_time() else 1
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["bjm.bond"]) * k
