"""물지게 (이백서른셋째 장 "물지게").

- 물지게(레시피, 장작 2 + 끈 2, 돌도끼): 어깨에 지는 막대 양 끝에 줄을 늘어뜨려 물동이를 건다.
- 가방에 있으면 강가·우물에서 물을 길을 때 빈 토기를 한 번에 B["mulji.n"]개까지 채운다 (물독에서 뜰 땐 하나씩).
  밭 둘레를 오가는 걸음이 줄어 여름 물 대기가 수월하다.
- 기록: mulji_made, mulji_draws(물지게로 길은 번), mulji_extra(덤으로 더 채운 토기 수).
"""
from ..config import B

YOKE = "물지게"


class MuljiSystem:
    COMMANDS = {}

    def mulji_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name != YOKE:
            return
        p.mulji_made = getattr(p, "mulji_made", 0) + 1
        if p.mulji_made <= 1:
            p.say("어깨 막대 양 끝에 줄을 늘어뜨려 물지게를 맸다. 강가에서 빈 토기 여럿을 한 번에 길어 나르자.", "good")

    def mulji_draw(self, p, jar):
        """_cmd_draw 가 토기 하나를 채운 뒤 부른다 (물독이 아닐 때). 더 채운 수를 돌려준다."""
        if not p.has(YOKE) or (jar is not None and jar.kind == "물독"):
            return 0
        more = 0
        while more < int(B["mulji.n"]) - 1 and p.has("토기"):
            p.take("토기")
            p.add("물 토기")
            more += 1
        if more:
            p.mulji_draws = getattr(p, "mulji_draws", 0) + 1
            p.mulji_extra = getattr(p, "mulji_extra", 0) + more
        return more
