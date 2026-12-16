"""금줄 (이백서른여섯째 장 "금줄").

- 금줄(레시피, 끈 2 + 숯 1 + 마른풀 1): 왼새끼를 꼬아 숯과 솔가지를 끼운 줄. 나쁜 것이 들지 말라는 표시.
- 내 집(지붕 있는 집) 곁(B["gj.reach"]m)에서 대문에 건다 (명령 gj_hang{집 id}): 집 inv "금줄" = 걷을 날 (B["gj.days"]일).
- 금줄 친 집 곁(B["gj.r"]m)에선 돌림병이 B["gj.plague"]배로만 옮는다 (plague.py).
  사람들도 조심해서 드나든다: 금줄 걸 때 곁 이웃이 알아보고, 앓는 이가 있으면 기쁨.
- 기록: gj_hung(건 수), gj_saved(금줄 덕에 안 옮은 것으로 셈한 번 — 확률이 줄어든 고비 수).
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

ROPE = "금줄"


class GeumjulSystem:
    COMMANDS = {"gj_hang": ("_cmd_gj_hang", True)}

    def gj_active(self, s):
        return s.inv.get(ROPE, -1) >= self.day_no

    def geumjul_guard(self, p):
        """plague 옮기 확률 배율."""
        r = B["gj.r"]
        for s in self.structs.values():
            if ROPE in s.inv and abs(s.x - p.x) <= r and abs(s.y - p.y) <= r and self.gj_active(s) and dist(s.x, s.y, p.x, p.y) <= r:
                p.gj_saved = getattr(p, "gj_saved", 0) + 1
                return B["gj.plague"]
        return 1.0

    def _cmd_gj_hang(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or struct_role(s.kind) != "shelter" or dist(s.x, s.y, p.x, p.y) > B["gj.reach"]:
            return p.say("내 집 대문 곁에서 건다.")
        if not self.may_use(p, s):
            return p.say("남의 집이다.")
        if not p.has(ROPE):
            return p.say("금줄이 없다. 끈을 왼새끼로 꼬고 숯을 끼우자.")
        if self.gj_active(s):
            return p.say("이미 금줄이 걸려 있다.")
        p.take(ROPE)
        s.inv[ROPE] = self.day_no + int(B["gj.days"])
        self.structs_changed = True
        p.gj_hung = getattr(p, "gj_hung", 0) + 1
        p.say(f"대문 위에 금줄을 둘렀다. 숯과 솔가지가 대롱대롱. {int(B['gj.days'])}일 동안 나쁜 기운이 못 든다. 돌림병도 덜 옮는다.", "good")
        for o in self.people.values():
            if o is not p and o.active and dist(o.x, o.y, s.x, s.y) <= B["gj.r"] * 2 and not o.bot:
                o.say(f"{self.label_for(o, p)}네 대문에 금줄이 걸렸다. 조심조심 드나들자.", "info")
