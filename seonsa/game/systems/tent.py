"""텐트 (삼백마흔둘째 장 "텐트").

- 발명(invent): 텐트(삼베 3 + 대나무 2 + 끈 2, 돌도끼; Struct "텐트", place "shelter"): 대나무 활대 둘을 엇갈려 휘고
  삼베 천을 씌운 돔 텐트. 주말 캠핑장의 그 텐트. 만들면 그 자리에 펴진다.
- 집처럼 지붕 밑이다 (풀 천막보다 덜 춥다, recipes.json home). 그 안에서 자고, 비·눈을 피한다.
- 걷기(tent_pack{id}): 내 텐트 곁에서 걷으면 가방에 "텐트"로 들어간다 (tent_packs).
- 펴기(use "텐트"): 가방의 텐트를 선 자리 앞에 다시 편다 (village.check_place 그대로, tent_pitches). 먼 나들이에 들고 다니는 집.
- 기록: tent_pitches, tent_packs.
"""
from ..terrain import dist

TENT = "텐트"


class TentSystem:
    COMMANDS = {"tent_pack": ("_cmd_tent_pack", True)}

    def _cmd_tent_pack(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != TENT or dist(s.x, s.y, p.x, p.y) > 4.0:
            return p.say("텐트 곁에서 걷는다.")
        if s.owner is not None and s.owner != p.id:
            return p.say("남의 텐트다. 함부로 걷으면 안 된다.")
        if any(o is not p and o.active and dist(o.x, o.y, s.x, s.y) < 2.0 for o in self.people.values()):
            return p.say("텐트 안에 누가 있다. 나오면 걷자.")
        del self.structs[s.id]
        self.structs_changed = True
        p.add(TENT, 1)
        p.tent_packs = getattr(p, "tent_packs", 0) + 1
        p.say("활대를 빼고 천을 착착 개어 돌돌 말았다. 가방에 쏙 들어간다. 어디서든 다시 펴자.", "good")
        return True

    def tent_pitch(self, p):
        """items._use "텐트"""
        why = self.check_place(p, TENT)
        if why:
            return p.say(why)
        p.take(TENT)
        self._place_struct(p, TENT)
        p.tent_pitches = getattr(p, "tent_pitches", 0) + 1
        p.say("활대를 엇갈려 휘고 천을 씌웠다. 금세 집 한 채다. 오늘 밤은 여기서 자도 되겠다.", "good")
        return True
