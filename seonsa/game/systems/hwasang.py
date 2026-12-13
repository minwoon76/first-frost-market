"""화상 (오백아흔째 장 "화상").

- 불을 다루다 데기도 한다: 불 붙이다 헛불이 튈 때 B["brn.spark"] 확률(crc32 로, 세계 난수 안 씀), 산불 불길에 데일 때.
  데면 B["brn.secs"]초 동안 손이 쓰라려 하는 일이 B["brn.slow"]배 느려진다 (survival._set_action, brn_work).
- 다스리기:
  · 찬물에 식히기 (brn_cool, 덴 뒤 B["brn.window"]초 안, 강가 B["brn.water"]m 안이거나 물독 곁): 남은 시간이 B["brn.cool"]배로 준다.
    "덴 데는 바로 찬물" — 늦으면 소용이 덜하다.
  · 꿀 바르기 (brn_honey, 꿀 하나): 바로 아문다. 흉도 안 남는다.
  · 그냥 두면 다 나아도 흉이 진다 (brn_scars).
- 기록: brn_until, brn_at, brn_n, brn_cooled, brn_honeyed, brn_scars.
"""
import zlib

from ..config import B
from ..terrain import dist


class HwasangSystem:
    COMMANDS = {"brn_cool": ("_cmd_brn_cool", True), "brn_honey": ("_cmd_brn_honey", True)}

    def brn_on(self, p):
        return self.t < getattr(p, "brn_until", 0.0)

    def brn_work(self, p):
        return B["brn.slow"] if not p.bot and self.brn_on(p) else 1.0

    def brn_burn(self, p, why):
        """데었다. why: "spark"(헛불) · "wild"(산불)."""
        if p.bot or self.brn_on(p):
            return False
        if why == "spark" and zlib.crc32(f"brn:{p.id}:{int(self.t * 10)}".encode()) % 1000 >= B["brn.spark"] * 1000:
            return False
        p.brn_until = self.t + B["brn.secs"]
        p.brn_at = self.t
        p.brn_n = getattr(p, "brn_n", 0) + 1
        p.brn_treated = 0
        msg = "앗 뜨거! 튄 불똥에 손등을 데었다. 화끈화끈하다." if why == "spark" else "불길에 팔을 데었다! 살갗이 벌겋게 부풀어 오른다."
        p.say(msg + " 얼른 찬물에 식히자.", "danger")
        return True

    def _brn_water(self, p):
        if self.near_river(p.x, p.y, B["brn.water"]):
            return True
        return any(s.kind == "물독" and dist(s.x, s.y, p.x, p.y) <= B["brn.water"] + 1 for s in self.structs.values())

    def _cmd_brn_cool(self, p, msg):
        if not self.brn_on(p):
            return p.say("덴 데가 없다.") or True
        if getattr(p, "brn_treated", 0):
            return p.say("벌써 식혔다. 이제 아물기를 기다리거나 꿀을 바르자.") or True
        if not self._brn_water(p):
            return p.say("찬물이 있어야 한다. 강가나 물독으로 가자.") or True
        p.brn_treated = 1
        p.brn_cooled = getattr(p, "brn_cooled", 0) + 1
        left = p.brn_until - self.t
        late = self.t - getattr(p, "brn_at", self.t) > B["brn.window"]
        k = (1 + B["brn.cool"]) / 2 if late else B["brn.cool"]
        p.brn_until = self.t + left * k
        p.say("찬물에 덴 데를 한참 담갔다. 화끈거림이 가라앉는다." + (" 조금 늦었지만 그래도 낫다." if late else " 바로 식혀서 다행이다."), "good")
        return True

    def _cmd_brn_honey(self, p, msg):
        if not self.brn_on(p):
            return p.say("덴 데가 없다.") or True
        if not p.take("꿀", 1):
            return p.say("꿀이 없다.") or True
        p.brn_until = self.t
        p.brn_treated = 2
        p.brn_honeyed = getattr(p, "brn_honeyed", 0) + 1
        p.say("덴 자리에 꿀을 얇게 펴 발랐다. 끈적하지만 쓰라림이 싹 가신다. 할머니가 이렇게 해 주셨지.", "good")
        return True

    def _step_hwasang(self, dt):
        self._brn_acc = getattr(self, "_brn_acc", 0.0) + dt
        if self._brn_acc < 2.0:
            return
        self._brn_acc = 0.0
        for p in self.people.values():
            if p.bot or not getattr(p, "brn_until", 0.0) or self.brn_on(p):
                continue
            if not getattr(p, "brn_treated", 0):
                p.brn_scars = getattr(p, "brn_scars", 0) + 1
                p.say("덴 자리가 아물었지만 거뭇한 흉이 졌다. 다음엔 바로 찬물에 식히자.", "info")
            else:
                p.say("덴 자리가 말끔히 아물었다.", "info")
            p.brn_until = 0.0

    def brn_view(self, p):
        """[남은 초, 찬물 곁인가(식힐 수 있나), 꿀 있나]."""
        if p.bot or not self.brn_on(p):
            return None
        return [int(p.brn_until - self.t), 1 if (not getattr(p, "brn_treated", 0) and self._brn_water(p)) else 0, 1 if p.has("꿀") else 0]
