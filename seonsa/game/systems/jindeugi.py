"""진드기 (이백예순둘째 장 "진드기").

- 여름 풀숲·약초·덤불을 뜯다 보면 B["tick.chance"] 확률로 진드기가 옷 속으로 기어든다 (tick_bite, 소리 없이).
  삼베옷·모시옷처럼 긴 옷을 입었으면 ×B["tick.cloth"], 가방에 쑥이 있으면 냄새로 ×B["tick.ssuk"].
- 붙은 지 B["tick.itch"]초가 지나면 근질근질하다 (me.tickItch). 몸 살피기(tick_check)로 떼어 낸다.
- B["tick.time"]초 안에 떼지 않으면 피를 빨고 **진드기열**을 앓는다 (sickness.fall_ill, B["tick.ill"]초). 약탕·침으로 낫는다.
- 기록: tick_got, tick_removed, tick_fever.
"""
from ..config import B

CLOTHES = ("삼베옷", "모시옷", "갈옷")
FEVER = "진드기열"


class JindeugiSystem:
    COMMANDS = {"tick_check": ("_cmd_tick_check", True)}

    def tick_bite(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or self.season != "여름" or r.kind not in ("grass", "herb", "bush") or getattr(p, "tick_on", None) is not None:
            return False
        k = B["tick.chance"]
        if any(p.has(c) for c in CLOTHES):
            k *= B["tick.cloth"]
        if p.has("쑥"):
            k *= B["tick.ssuk"]
        k *= self.pr_tick(p)   # 빨래한 뽀송한 옷 (ppallae.py)
        if not self.boot_roll(p, k, "tick"):   # 가죽 장화 (janghwa.py)
            return False
        p.tick_on = self.t
        p.tick_got = getattr(p, "tick_got", 0) + 1
        return True

    def tick_itch(self, p):
        t0 = getattr(p, "tick_on", None)
        return t0 is not None and self.t - t0 >= B["tick.itch"]

    def _step_jindeugi(self, dt):
        acc = getattr(self, "_tick_acc", 0.0) + dt
        if acc < 5.0:
            self._tick_acc = acc
            return
        self._tick_acc = 0.0
        for p in self.people.values():
            t0 = getattr(p, "tick_on", None)
            if t0 is None or not p.alive:
                continue
            if self.t - t0 >= B["tick.time"]:
                p.tick_on = None
                if self.fall_ill(p, FEVER, B["tick.ill"]):
                    p.tick_fever = getattr(p, "tick_fever", 0) + 1
            elif not getattr(p, "tick_told", False) and self.tick_itch(p) and p.active:
                p.tick_told = True
                p.say("오금 언저리가 자꾸 근질근질하다. 풀숲에서 뭐가 붙었나? 몸을 살펴보자.", "warn")

    def _cmd_tick_check(self, p, msg):
        if getattr(p, "tick_on", None) is None:
            p.tick_told = False
            return p.say("옷을 털고 몸을 구석구석 살폈다. 붙은 것은 없다.")
        p.tick_on = None
        p.tick_told = False
        p.tick_removed = getattr(p, "tick_removed", 0) + 1
        p.say("오금에 콩알만 한 진드기가 박혀 있었다! 머리까지 살살 비틀어 떼어 냈다. 큰일 날 뻔했다.", "good")
        return True
