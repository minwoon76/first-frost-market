"""약초밭 (일흔다섯째 장 "약초밭").

- 산에서 캔 약초 포기를 집 곁에 옮겨 심은 **약초밭**(Struct "약초밭", place "herbbed")은
  겨울이 아니면 B["herbbed.grow"] 초마다 약초가 한 포기씩 자란다 (짐 "약초", 최대 B["herbbed.cap"]). 비가 오면 두 배 빨리.
- 약초 캐기(herbbed_take)로 거둔다. 멀리 산에 가지 않아도 약탕을 달일 수 있다.
- 기록: herbbed_takes, herbbed_herbs.
"""
from ..config import B

BED = "약초밭"


class HerbbedSystem:
    COMMANDS = {
        "herbbed_take": ("_cmd_herbbed_take", True),
    }

    def init_herbbed(self):
        self._herb_acc = 0.0

    def _step_herbbed(self, dt):
        self._herb_acc += dt
        if self._herb_acc < 1.0:
            return
        step, self._herb_acc = self._herb_acc, 0.0
        if self.season == "겨울":
            return
        rain = 2.0 if getattr(self, "weather", None) in ("rain", "storm") else 1.0
        for s in self.structs.values():
            if s.kind != BED or s.inv.get("약초", 0) >= B["herbbed.cap"]:
                continue
            s.inv["자람"] = s.inv.get("자람", 0) + step * rain
            if s.inv["자람"] >= B["herbbed.grow"]:
                s.inv["자람"] = 0
                s.inv["약초"] = s.inv.get("약초", 0) + 1
                self.structs_changed = True

    def _cmd_herbbed_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != BED:
            return p.say("약초밭 곁에서 캘 수 있다.")
        if not self.may_use(p, s):
            return p.say("남의 약초밭이다.")
        n = int(s.inv.get("약초", 0))
        if n <= 0:
            return p.say("아직 약초가 덜 자랐다.")
        got = max(0, p.add("약초", n))
        s.inv["약초"] = n - got
        self.structs_changed = True
        if got:
            p.herbbed_takes = getattr(p, "herbbed_takes", 0) + 1
            p.herbbed_herbs = getattr(p, "herbbed_herbs", 0) + got
            p.out.append({"k": "got", "m": f"+약초 {got}", "item": "약초"})
            p.say(f"약초밭에서 약초 {got}포기를 캤다. 뿌리는 남겨 두었으니 또 자란다.", "good")
        return True
