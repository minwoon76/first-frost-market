"""전등 (삼백스물여섯째 장 "전등").

- 발명(invent): 전등(유리 1 + 대나무 1 + 구리 1 + 장작 2, 돌도끼; Struct "전등", place "lamp"):
  대나무를 숯이 되게 구운 가는 필라멘트를 유리 알 속에 넣고 구리 줄로 전지에 잇는다. 에디슨의 대나무 필라멘트.
- 켜기(jdg_on{id}): 전지 하나를 끼우면 B["jdg.burn"]초 동안 켜진다 (짐 inv "불" = 남은 초, 많아야 두 배).
  켜진 전등은 횃대처럼 둘레(B["torchpost.radius"]) 맹수를 막는다 (torchpost_lit). 비·폭우에도 꺼지지 않는다.
- 기록: jdg_built, jdg_ons.
"""
from ..config import B
from ..terrain import dist

LAMP, CELL = "전등", "전지"


class JeondeungSystem:
    COMMANDS = {"jdg_on": ("_cmd_jdg_on", True)}

    def jdg_built(self, p, name):
        if name != LAMP:
            return
        p.jdg_built = getattr(p, "jdg_built", 0) + 1
        if p.jdg_built <= 1 and not p.bot:
            p.say("장대 끝에 유리 알을 매달고 구리 줄을 늘였다. 전지만 끼우면 불이 들어온다. 에디슨도 대나무를 태웠다지.", "good")

    def _cmd_jdg_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != LAMP or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("전등 곁에서 전지를 끼운다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 불이 들어온다.")
        p.take(CELL)
        was = s.inv.get("불", 0)
        s.inv["불"] = min(B["jdg.burn"] * 2, was + B["jdg.burn"])
        self.structs_changed = True
        p.jdg_ons = getattr(p, "jdg_ons", 0) + 1
        mins = round(s.inv["불"] / 60)
        if was > 0:
            p.say(f"전지를 하나 더 이었다. {mins}분은 더 켜져 있겠다.", "good")
        else:
            p.say(f"찌릿... 유리 알 속 필라멘트가 주황빛으로 달아오른다! 전등이다. 바람에도 비에도 꺼지지 않는다. {mins}분쯤 간다.", "good")
            self.witness(p, lambda o: f"{self.label_for(o, p)}의 장대 끝 유리 알에 불이 들어왔다! 연기도 없는 불빛이다.", s.x, s.y)
        return True
