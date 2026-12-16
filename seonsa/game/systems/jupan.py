"""주판 (칠백일흔째 장 "주판").

- 주판(레시피: 대나무 2 + 나뭇가지 1 + 도토리 10, 돌날): 대쪽 틀에 가는 가지 살을 꿰고, 도토리 알을 줄줄이 꿴 셈틀.
  위 알 하나가 다섯, 아래 알 넷이 하나씩. 엑셀 대신 손끝으로 튕긴다.
- 가방에 주판이 있으면:
  · 보부상에게 팔 때 (bobu_sell): 알을 튕겨 셈을 맞춰 보이니 값을 B["jpn.sell"]배로 쳐 준다 (jpn_offer, 늘어난 조가비 jpn_extra).
  · 보부상과 흥정할 때 (hgl_offer 가 퇴짜 맞으면): 보부상 표정과 짐 무게를 셈해 오늘 밑값이 "조가비 N개쯤"인지 짚는다 (jpn_hint, jpn_hints).
- 기록: jpn_extra(더 받은 조가비), jpn_hints(밑값 짚은 번).
"""
import math

from ..config import B

ABACUS = "주판"


class JupanSystem:
    COMMANDS = {}

    def jpn_on(self, p):
        return p is not None and not p.bot and p.has(ABACUS)

    def jpn_offer(self, p, offer):
        """보부상이 사 주는 값: 주판이 있으면 B["jpn.sell"]배."""
        if not self.jpn_on(p):
            return offer
        return max(offer, int(round(offer * B["jpn.sell"])))

    def jpn_sold(self, p, base, got):
        if got > base:
            p.jpn_extra = getattr(p, "jpn_extra", 0) + (got - base)

    def jpn_hint(self, p, full, floor_frac):
        """흥정 퇴짜 뒤 붙일 말 (주판 없으면 "")."""
        if not self.jpn_on(p):
            return ""
        p.jpn_hints = getattr(p, "jpn_hints", 0) + 1
        n = max(1, math.ceil(full * floor_frac))
        return f" 주판알을 탁탁 튕겨 보니, 오늘 밑값은 조가비 {n}개쯤이다."

    def jpn_view(self, p):
        """[주판 있나 1/0, 더 받은 조가비, 밑값 짚은 번] 또는 None."""
        if p.bot or not (p.has(ABACUS) or getattr(p, "jpn_extra", 0) or getattr(p, "jpn_hints", 0)):
            return None
        return [1 if p.has(ABACUS) else 0, getattr(p, "jpn_extra", 0), getattr(p, "jpn_hints", 0)]
