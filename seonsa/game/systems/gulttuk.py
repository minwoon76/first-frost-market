"""굴뚝 (삼백서른여덟째 장 "굴뚝").

- 만들기: 굴뚝(돌 5 + 진흙 3): 돌을 쌓고 진흙으로 틈을 메운 연기 길. 쓰기(use "굴뚝")는 **내 집 안**에서만:
  집(Struct, place "shelter")의 짐 inv "굴뚝" = 1. 한 집에 하나.
- 굴뚝 있는 집 안에서는
  - 석탄불 연기가 굴뚝으로 빠져 연탄가스를 먹지 않는다 (seoktan.coal_gas → gul_home). 막아 준 밤은 gul_saved.
  - 불이 바람을 고르게 빨아들여 장작이 B["gul.burn"]배로만 닳는다 (fire.fire_burn_rate).
- 화면: 지붕 위 돌 굴뚝, 집 안 불이 타면 연기가 오른다.
- 기록: gul_built, gul_saved.
"""
from ..config import B

CHIMNEY = "굴뚝"


class GulttukSystem:
    COMMANDS = {}

    def gul_home(self, x, y):
        sh = self.in_shelter(x, y)
        return sh if sh is not None and (getattr(sh, "inv", None) or {}).get(CHIMNEY) else None

    def gul_install(self, p):
        """items._use "굴뚝": 내 집 안에서 지붕에 굴뚝을 올린다."""
        sh = self.in_shelter(p.x, p.y)
        if sh is None or sh.owner not in (None, p.id):
            return p.say("굴뚝은 내 집 안에서 지붕 위로 올린다.")
        if sh.inv.get(CHIMNEY):
            return p.say("이 집엔 이미 굴뚝이 있다.")
        p.take(CHIMNEY)
        sh.inv[CHIMNEY] = 1
        self.structs_changed = True
        p.gul_built = getattr(p, "gul_built", 0) + 1
        p.say("지붕을 뚫고 돌 굴뚝을 쌓아 올렸다. 이제 불 연기가 굴뚝으로 빠진다. 석탄을 때도 가스를 덜 먹고, 장작도 덜 닳는다.", "good")
        return True

    def gul_burn(self, f):
        """fire.fire_burn_rate: 굴뚝 있는 집 안 불은 장작이 덜 닳는다"""
        return B["gul.burn"] if self.gul_home(f.x, f.y) else 1.0

    def gul_gas_safe(self, p):
        """seoktan.coal_gas: 굴뚝 있는 집이면 연탄가스가 빠진다 (하룻밤 한 번 센다)"""
        if not self.gul_home(p.x, p.y):
            return False
        if getattr(p, "gul_saved_day", None) != self.day_no:
            p.gul_saved_day = self.day_no
            p.gul_saved = getattr(p, "gul_saved", 0) + 1
        return True
