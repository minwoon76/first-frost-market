"""도장 (칠백여든둘째 장 "도장").

- 도장(레시피, 돌 1, 돌날): 손바닥만 한 돌 끝에 내 이름을 거꾸로 새긴다. 회사에서 결재 서류마다 찍던 그것.
- 도장과 한지가 있으면 빌려주고 빌릴 때 차용증을 써서 도장을 꾹 찍는다 (한지 1):
  · 빌려줄 때(billyeo brw_lend): 손버릇 나쁜 주민도 차용증이 있으면 '잃어버렸다' 잡아떼지 못하고 돌려준다.
    이미 잡아뗀 것도 차용증을 내밀며 따지면(brw_back) 꼭 돌려받는다.
  · 빌릴 때(brw_ask): 아직 정이 덜 쌓인 주민도 차용증을 써 주면 믿고 빌려준다 (서운하게 한 적이 있으면 그래도 안 된다).
- 기록: djn_seals(찍은 차용증), djn_saved(돌려받은 것), djn_notes {봇 id: 날}.
"""
from ..config import B

SEAL, PAPER = "도장", "한지"


class DojangSystem:
    COMMANDS = {}

    def djn_ready(self, p):
        return p.has(SEAL) and p.inv.get(PAPER, 0) >= int(B["djn.paper"])

    def djn_stamp(self, p, bid=None):
        """차용증에 도장을 찍는다 (한지를 쓴다). 찍었으면 True."""
        if not self.djn_ready(p):
            return False
        p.take(PAPER, int(B["djn.paper"]))
        p.djn_seals = getattr(p, "djn_seals", 0) + 1
        if bid is not None:
            notes = dict(getattr(p, "djn_notes", None) or {})
            notes[str(bid)] = self.day_no
            p.djn_notes = notes
        return True

    def djn_sealed(self, p, bid):
        return str(bid) in (getattr(p, "djn_notes", None) or {})

    def djn_clear(self, p, bid, saved=False):
        notes = dict(getattr(p, "djn_notes", None) or {})
        if notes.pop(str(bid), None) is not None and saved:
            p.djn_saved = getattr(p, "djn_saved", 0) + 1
        p.djn_notes = notes
