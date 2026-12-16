"""방독면 (사백여섯째 장 "방독면").

- 발명(invent): 방독면(가죽 1 + 유리 1 + 숯 2 + 끈 1; 손물건, wear "face"):
  가죽으로 얼굴을 덮고 유리 눈알 둘, 입 앞엔 숯을 채운 토기 통. 민방위 훈련 때 써 보던 그 방독면.
- 숯 거름통(p.mask_filter, 초): 만들 때 B["mask.filter"]초. 먼지·연기·가스를 막을 때만 닳는다.
  다 닳으면 가방의 숯 1을 넣어 다시 채운다 (mask_refills). 숯이 없으면 막지 못한다.
- 막는 것:
  · 황사: 상하는 체력 × B["mask.dust"] (수건보다 낫다) (hwangsa.py).
  · 산불 곁 연기: 상하는 체력 × B["mask.smoke"] (뜨거움은 그대로라 조금은 데인다) (wildfire.py).
  · 연탄가스: 지붕 밑 석탄불 곁에서 자도 가스를 먹지 않는다 (seoktan.coal_gas).
  · 돌림병: 옮을 확률 × B["mask.germ"] (거름통이 없어도 가죽이 막는다) (plague.py).
- 쓰기(use "방독면"): 거름통이 얼마 남았는지 보고, 절반 아래면 숯을 갈아 끼운다.
- 기록: mask_made, mask_saves(막아 준 수), mask_refills.
"""
from ..config import B

MASK, CHAR = "방독면", "숯"


class BangdokSystem:
    COMMANDS = {}

    def mask_made(self, p, name):
        if name != MASK:
            return
        p.mask_made = getattr(p, "mask_made", 0) + 1
        p.mask_filter = float(B["mask.filter"])
        if p.mask_made <= 1 and not p.bot:
            p.say("가죽으로 얼굴을 덮고 유리 눈알 둘, 입 앞엔 숯 통을 달았다. 민방위 훈련 날 쓰던 방독면이다. 쉭- 쉭- 숨소리가 크게 들린다.", "good")

    def _mask_ok(self, p, cost):
        """방독면을 지녔고 거름통에 숯이 있으면 cost초 닳리고 참."""
        if not p.has(MASK):
            return False
        left = getattr(p, "mask_filter", 0.0)
        if left <= 0:
            if not p.take(CHAR):
                if not p.bot and self.t > getattr(p, "_mask_warn", -1e9) + 60:
                    p._mask_warn = self.t
                    p.say("방독면 숯 통이 다 찼다. 숯을 넣어야 다시 걸러 준다.", "warn")
                return False
            left = float(B["mask.filter"])
            p.mask_refills = getattr(p, "mask_refills", 0) + 1
            if not p.bot:
                p.say("방독면 숯 통을 털고 새 숯을 채웠다.", "info")
        p.mask_filter = max(0.0, left - cost)
        p.mask_saves = getattr(p, "mask_saves", 0) + 1
        return True

    def mask_dust(self, p):
        """hwangsa: 상하는 몫 (None 이면 방독면이 막지 못함)."""
        if self._mask_ok(p, B["hwangsa.every"]):
            return B["mask.dust"]
        return None

    def mask_smoke(self, p, step):
        """wildfire: 산불 곁 연기 배율."""
        return B["mask.smoke"] if self._mask_ok(p, step) else 1.0

    def mask_gas_safe(self, p):
        """seoktan.coal_gas: 방독면 쓰고 자면 연탄가스를 먹지 않는다."""
        if self._mask_ok(p, 60.0):
            if not p.bot:
                p.say("석탄불 연기가 매캐한데 방독면 덕에 숨이 편하다.", "info")
            return True
        return False

    def mask_guard(self, o):
        """plague: 옮을 확률 배율."""
        return B["mask.germ"] if o.has(MASK) else 1.0

    def mask_use(self, p):
        """items._use "방독면"."""
        left = getattr(p, "mask_filter", 0.0)
        full = float(B["mask.filter"])
        if left < full * 0.5 and p.take(CHAR):
            p.mask_filter = full
            p.mask_refills = getattr(p, "mask_refills", 0) + 1
            return p.say("방독면 숯 통을 털고 새 숯을 꽉 채웠다.", "good")
        return p.say(f"방독면 숯 통이 {int(left * 100 / full)}% 남았다." + ("" if left >= full * 0.5 else " 숯이 있으면 갈아 끼우자."))
