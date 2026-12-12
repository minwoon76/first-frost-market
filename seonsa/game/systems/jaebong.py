"""재봉틀 (삼백예순한째 장 "재봉틀").

- 발명(invent): 재봉틀(쇠 3 + 구리 2 + 장작 2 + 뼈 1, 돌도끼; Struct "재봉틀", place "sewing"):
  뼈 바늘이 쇠 굴대 끝에서 오르내리고, 구리 전동기가 바퀴를 돌린다. 어머니가 밤새 드르륵 돌리던 그 재봉틀.
- 잇기(sew_on{id}): 전지 하나로 B["sew.charge"]초 (짐 inv "전기", 많아야 두 배). 발전기·전기 든 전봇대 곁이면 전지 없이 돈다.
- 전기가 든 재봉틀 B["sew.reach"]m 안에서 옷가지(SEW)를 지으면 시간이 B["sew.speed"]배 (crafting → sew_speed),
  자투리 천으로 끈 B["sew.scrap"]개가 덤으로 나온다. 한 벌에 B["sew.cost"]초 전기가 닳는다 (전봇대 전기면 안 닳는다).
- 기록: sew_built, sew_ons, sew_made(재봉틀로 지은 옷).
"""
from ..config import B, RECIPES
from ..terrain import dist

SEWER, CELL = "재봉틀", "전지"
SEW = tuple(k for k in ("가죽옷", "털신", "삼베 자루", "삼베옷", "명주옷", "곰가죽 옷", "가죽 갑옷", "도롱이", "두루마기", "수건",
                        "여우 목도리", "털장갑", "버선", "짚신", "모시옷", "솜옷", "누비옷", "털옷", "설피") if k in RECIPES)


class JaebongSystem:
    COMMANDS = {"sew_on": ("_cmd_sew_on", True)}

    def sew_built(self, p, name):
        if name != SEWER:
            return
        p.sew_built = getattr(p, "sew_built", 0) + 1
        if p.sew_built <= 1 and not p.bot:
            p.say("뼈 바늘을 쇠 굴대 끝에 물렸다. 전기만 이으면 드르륵드르륵 옷을 지을 것이다. 어머니 재봉틀 소리가 귀에 선하다.", "good")

    def _cmd_sew_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != SEWER or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("재봉틀 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 재봉틀이 돈다.")
        p.take(CELL)
        s.inv["전기"] = min(B["sew.charge"] * 2, s.inv.get("전기", 0) + B["sew.charge"])
        self.structs_changed = True
        p.sew_ons = getattr(p, "sew_ons", 0) + 1
        p.say(f"전지를 이었다. 재봉틀 바퀴가 가볍게 돈다. 옷 {int(s.inv['전기'] // B['sew.cost'])}벌은 짓겠다.", "good")
        return True

    def sew_live(self, s):
        return s.kind == SEWER and (self.grid_near(s.x, s.y) or s.inv.get("전기", 0) >= B["sew.cost"])

    def sew_at(self, p, name):
        if name not in SEW:
            return None
        for s in self.structs.values():
            if s.kind == SEWER and dist(s.x, s.y, p.x, p.y) <= B["sew.reach"] and self.sew_live(s):
                return s
        return None

    def sew_speed(self, p, name):
        """crafting._start_craft: 재봉틀 곁에서 짓는 옷은 빠르다. 쓴 재봉틀을 표시해 둔다."""
        s = self.sew_at(p, name)
        p.sew_on_ = s.id if s else None
        return B["sew.speed"] if s else 1.0

    def sew_used(self, p, name):
        """crafting: 다 지었다. 전기를 쓰고, 자투리 끈을 덤으로."""
        sid = getattr(p, "sew_on_", None)
        if not sid or name not in SEW:
            return
        p.sew_on_ = None
        s = self.structs.get(sid)
        if not s:
            return
        if not self.grid_near(s.x, s.y) and s.inv.get("전기"):
            s.inv["전기"] = max(0.0, s.inv["전기"] - B["sew.cost"])
            if s.inv["전기"] <= 0:
                s.inv.pop("전기", None)
            self.structs_changed = True
        p.sew_made = getattr(p, "sew_made", 0) + 1
        n = p.add("끈", int(B["sew.scrap"])) if B["sew.scrap"] >= 1 else 0
        if n:
            p.out.append({"k": "got", "m": f"+끈 {n}", "item": "끈"})
        self.broadcast("", "sound", s.x, s.y, 12, snd="saw")
        if p.sew_made == 1 and not p.bot:
            p.say(f"드르르르륵-! 바늘이 쉴 새 없이 오르내리더니 {name}이(가) 금세 지어졌다. 자투리 천으로 끈도 꼬았다.", "good")
