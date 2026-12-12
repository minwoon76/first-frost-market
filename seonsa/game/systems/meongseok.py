"""멍석 (이백마흔여섯째 장 "멍석").

- 멍석(레시피, 마른풀 6 + 끈 2, place "mat"): 짚을 날줄 삼아 촘촘히 엮은 큰 자리. 마당에 편다.
- 볕 좋은 낮(맑음·흐림, 어둠 < 0.5)에 멍석에 곡식을 널어 말린다 (명령 mung_spread{id}, 멍석마다 하루 한 번):
  곁(B["mung.r"]m) 창고마다 곡식이 바짝 말라 B["mung.days"]일 동안 장마 곰팡이가 B["mung.k"]배로만 핀다
  (jangma, mung_mold; 창고 inv "말림" = 끝나는 날).
- 비 오는 날엔 널 수 없다. 기록: mung_built, mung_spreads.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

MAT = "멍석"


class MeongseokSystem:
    COMMANDS = {"mung_spread": ("_cmd_mung_spread", True)}

    def mung_built(self, p, name):
        if name != MAT:
            return
        p.mung_built = getattr(p, "mung_built", 0) + 1
        p.say("마당에 멍석을 넓게 폈다. 볕 좋은 날 곡식을 널어 말리면 장마에도 곰팡이가 덜 핀다.", "good")

    def mung_mold(self, s):
        """jangma 곰팡이 확률 배율: 바짝 말린 창고."""
        return B["mung.k"] if s.inv.get("말림", -1) >= self.day_no else 1.0

    def _cmd_mung_spread(self, p, msg):
        m = self.structs.get(msg.get("id"))
        if not m or m.kind != MAT or dist(m.x, m.y, p.x, p.y) > 3.5:
            return p.say("멍석 곁에서 곡식을 넌다.")
        if self.weather in ("rain", "storm") or self.dark >= 0.5:
            return p.say("볕이 나야 곡식을 널어 말린다.")
        if m.inv.get("널은 날") == self.day_no:
            return p.say("오늘은 벌써 널어 말렸다.")
        r = B["mung.r"]
        stores = [s for s in self.structs.values() if struct_role(s.kind) == "store" and dist(s.x, s.y, m.x, m.y) <= r and self.may_use(p, s)]
        if not stores:
            return p.say(f"멍석 곁({int(r)}m)에 내 창고가 없다. 창고 앞마당에 멍석을 펴자.")
        until = self.day_no + int(B["mung.days"])
        for s in stores:
            s.inv["말림"] = max(s.inv.get("말림", -1), until)
        m.inv["널은 날"] = self.day_no
        self.structs_changed = True
        p.mung_spreads = getattr(p, "mung_spreads", 0) + 1
        p.say(f"창고 곡식을 멍석에 쫙 널고 고무래로 뒤적였다. 볕에 바짝 말랐다. {int(B['mung.days'])}일 동안 장마가 와도 곰팡이가 덜 핀다.", "good")

