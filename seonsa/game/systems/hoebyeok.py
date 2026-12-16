"""회벽 (백서른셋째 장 "회벽").

- 굴에서 캐 온 석회석 2와 장작을 가마 곁에서 구우면 **석회**가 된다 (레시피, 모닥불로는 안 된다: hoe_check).
- 석회 1, 모래 1, 물 토기로 **회반죽** 2를 갠다 (토기는 돌려받는다).
- 내 집 곁(B["hoe.reach"]m)에서 회벽 바르기(hoebyeok{id}): 회반죽 B["hoe.need"]으로 흙벽에 하얗게 회칠한다 (집 inv "회벽").
  회벽 집은 틈이 메워져 집 안 추위가 B["hoe.cold"]배 (thatch_cold),
  석회가 벌레와 나쁜 기운을 막아 집 안에서는 돌림병이 B["hoe.plague"]배로만 옮는다 (plague).
- 남의 집에 발라 주면 고마움이 쌓인다 (bot helped).
- 기록: lime_made, hoe_done, hoe_helps.
"""
from ..config import B
from .village import struct_role

LIME = "석회"
PLASTER = "회반죽"
WALL = "회벽"


class HoebyeokSystem:
    COMMANDS = {
        "hoebyeok": ("_cmd_hoebyeok", True),
    }

    def hoe_check(self, p, name):
        if name != LIME:
            return None
        if not any(s.kind == "가마" and dist2(s.x, s.y, p.x, p.y) <= B["glass.kiln"] ** 2 for s in self.structs.values()):
            return "석회석은 가마 불에 구워야 한다. 모닥불로는 덜 익는다."
        return None

    def hoe_made_note(self, p, name):
        if name == LIME:
            p.lime_made = getattr(p, "lime_made", 0) + 1

    def hoe_cold(self, s):
        return B["hoe.cold"] if s is not None and s.inv.get(WALL) else 1.0

    def hoe_guard(self, p):
        s = self.in_shelter(p.x, p.y)
        return B["hoe.plague"] if s is not None and s.inv.get(WALL) else 1.0

    def _cmd_hoebyeok(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["hoe.reach"])
        if not s or struct_role(s.kind) != "shelter":
            return p.say("집 곁에서 바른다.")
        if s.inv.get(WALL):
            return p.say("벌써 하얗게 회칠한 집이다.")
        need = int(B["hoe.need"])
        if p.inv.get(PLASTER, 0) < need:
            return p.say(f"회반죽이 {need}덩이 있어야 한다.")
        p.take(PLASTER, need)
        s.inv[WALL] = 1
        self.structs_changed = True
        p.hoe_done = getattr(p, "hoe_done", 0) + 1
        o = self.people.get(s.owner)
        if o is not None and o is not p:
            p.hoe_helps = getattr(p, "hoe_helps", 0) + 1
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            o.say(f"{self.label_for(o, p)}이(가) 내 집 벽에 회칠을 해 주었다.", "good")
        p.say("흙벽 틈을 메우고 회반죽을 하얗게 펴 발랐다. 마르면서 돌처럼 단단해진다. 벌레도 바람도 못 든다.", "good")


def dist2(ax, ay, bx, by):
    return (ax - bx) ** 2 + (ay - by) ** 2
