"""무서운 이야기 (오백예순셋째 장 "무서운 이야기").

- 밤(어둠 ≥ 0.6) 타는 불가에서, 곁(B["gwd.r"]m)에 아는 주민이 있으면 무서운 이야기를 한다 (gwd_tell{lvl}, 밤마다 한 번).
  lvl 0 오싹한 이야기 · 1 무서운 이야기 · 2 아주 무서운 이야기.
- 주민마다 견디는 무서움이 다르다: 겁쟁이 0, 요리사·회사원 1, 체육교사 2 (bots role).
  - lvl == 견딤: "딱 좋게 무서웠다" 정 +2. lvl < 견딤: "에이, 하나도 안 무섭네" 정 +1.
  - lvl == 견딤 + 1: 비명을 지르고 깔깔 (정 그대로). lvl ≥ 견딤 + 2: 밤새 잠 못 잔다며 앙금 +1.
- 겁이 많은 이웃은 얼굴에 드러난다 (view 에 곁 주민마다 겁 [이름, 견딤 짐작]).
- 기록: gwd_told, gwd_hits(딱 좋게 무섭게 한 번), gwd_day.
"""
from ..config import B
from ..terrain import dist

NERVE = {"timid": 0, "keeper": 1, "thief": 1, "explorer": 2}
STORIES = (
    "막차를 놓친 밤, 텅 빈 역 승강장 끝에서 누가 내 이름을 부르더라고…",
    "이 골짜기엔 밤마다 불빛 하나가 강을 거슬러 올라간대. 따라간 사람은 아무도 돌아오지 않았고…",
    "열차 칸 맨 끝, 아무도 없는 좌석에 아직 따뜻한 손자국이 남아 있었어. 그런데 그 칸엔 처음부터…",
)


class GoedamSystem:
    COMMANDS = {"gwd_tell": ("_cmd_gwd_tell", True)}

    def _gwd_listeners(self, p):
        return [o for o in self.people.values() if o.bot and o.alive and o.active and not o.downed and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["gwd.r"]]

    def gwd_nerve(self, o):
        return NERVE.get(getattr(o.bot, "role", ""), 1)

    def gwd_can(self, p):
        return (not p.bot and self.dark >= 0.6 and getattr(p, "gwd_day", None) != self.day_no
                and self.fire_at(p.x, p.y) is not None)

    def _cmd_gwd_tell(self, p, msg):
        if not self.gwd_can(p):
            return p.say("무서운 이야기는 밤에 불가에 둘러앉아야 제맛이다. (밤마다 한 번)") or True
        ls = self._gwd_listeners(p)
        if not ls:
            return p.say("들어 줄 이웃이 곁에 없다.") or True
        try:
            lvl = max(0, min(2, int(msg.get("lvl", 1))))
        except (TypeError, ValueError):
            lvl = 1
        p.gwd_day = self.day_no
        p.gwd_told = getattr(p, "gwd_told", 0) + 1
        lines = [f"불빛이 일렁인다. 목소리를 낮췄다. \"{STORIES[lvl]}\""]
        hit = False
        for o in ls:
            n = self.gwd_nerve(o)
            h = o.bot.helped.get(p.id, 0)
            if lvl == n:
                o.bot.helped[p.id] = h + 2
                hit = True
                lines.append(f"{o.name}: \"으으… 딱 좋게 소름 돋았어요!\"")
            elif lvl < n:
                o.bot.helped[p.id] = h + 1
                lines.append(f"{o.name}: \"에이, 하나도 안 무섭네. 그래도 재밌었어요.\"")
            elif lvl == n + 1:
                lines.append(f"{o.name}: \"꺄악!\" 비명을 지르더니 같이 깔깔 웃는다.")
            else:
                o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
                lines.append(f"{o.name}이(가) 하얗게 질렸다. \"오늘 밤 잠은 다 잤네요… 너무해요.\"")
        if hit:
            p.gwd_hits = getattr(p, "gwd_hits", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["gwd.joy"])
        p.say(" ".join(lines), "good" if hit else "info")
        return True

    def gwd_view(self, p):
        if not self.gwd_can(p):
            return None
        ls = self._gwd_listeners(p)
        if not ls:
            return None
        return {"who": [[o.id, o.name, self.gwd_nerve(o)] for o in ls[:4]], "best": min(self.gwd_nerve(o) for o in ls)}
