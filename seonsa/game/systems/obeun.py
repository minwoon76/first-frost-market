"""전기 오븐과 빵 (삼백예순다섯째 장 "빵").

- 발명(invent): 전기 오븐(쇠 3 + 구리 2 + 진흙 3 + 돌 2, 돌도끼; Struct "전기 오븐", place "oven"):
  진흙 벽돌 화덕 속에 구리 열선을 위아래로 두른 쇠 상자. 회사 앞 빵집 유리창 너머 그 오븐.
- 잇기(oven_on{id}): 전지 하나로 B["oven.charge"]초 (짐 inv "전기", 많아야 두 배). 발전기·전기 든 전봇대 곁이면 전지 없이.
- 빵(레시피 oven: 가루 2 + 알 1 → 3): 전기가 든 오븐 B["oven.reach"]m 안에서만 굽는다 (crafting → oven_at).
  한 번 구울 때 B["oven.cost"]초 전기. 갓 구운 빵 냄새는 B["oven.smell"]m 안 이웃을 기쁘게 한다.
  빵은 가볍고 든든해서 길 떠날 때 좋다. 출근길 편의점 빵 한 봉지가 이렇게 귀할 줄이야.
- 기록: oven_built, oven_ons, oven_bakes.
"""
from ..config import B
from ..terrain import dist

OVEN, CELL = "전기 오븐", "전지"


class ObeunSystem:
    COMMANDS = {"oven_on": ("_cmd_oven_on", True)}

    def oven_built(self, p, name):
        if name != OVEN:
            return
        p.oven_built = getattr(p, "oven_built", 0) + 1
        if p.oven_built <= 1 and not p.bot:
            p.say("진흙 화덕 속에 구리 열선을 둘렀다. 전기만 들면 가루와 알로 빵을 굽는다. 빵집 냄새가 벌써 그립다.", "good")

    def _cmd_oven_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != OVEN or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("전기 오븐 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 오븐이 달궈진다.")
        p.take(CELL)
        s.inv["전기"] = min(B["oven.charge"] * 2, s.inv.get("전기", 0) + B["oven.charge"])
        self.structs_changed = True
        p.oven_ons = getattr(p, "oven_ons", 0) + 1
        p.say(f"전지를 이었다. 열선이 붉게 달아오른다. {int(s.inv['전기'] // B['oven.cost'])}번은 굽겠다.", "good")
        return True

    def oven_live(self, s):
        return s.kind == OVEN and (self.grid_near(s.x, s.y) or s.inv.get("전기", 0) >= B["oven.cost"])

    def oven_at(self, p):
        for s in self.structs.values():
            if s.kind == OVEN and dist(s.x, s.y, p.x, p.y) <= B["oven.reach"] and self.oven_live(s):
                return s
        return None

    def oven_check(self, p, rec):
        """crafting._start_craft: oven 레시피는 달궈진 오븐 곁에서만. 쓸 오븐을 적어 둔다. 거짓이면 못 굽는다."""
        if not rec.get("oven"):
            p.oven_on_ = None
            return True
        s = self.oven_at(p)
        p.oven_on_ = s.id if s else None
        return bool(s)

    def oven_used(self, p, name):
        """crafting: 다 구웠다. 전기를 쓰고 냄새가 퍼진다."""
        sid = getattr(p, "oven_on_", None)
        if not sid:
            return
        p.oven_on_ = None
        s = self.structs.get(sid)
        if not s:
            return
        if not self.grid_near(s.x, s.y) and s.inv.get("전기"):
            s.inv["전기"] = max(0.0, s.inv["전기"] - B["oven.cost"])
            if s.inv["전기"] <= 0:
                s.inv.pop("전기", None)
            self.structs_changed = True
        p.oven_bakes = getattr(p, "oven_bakes", 0) + 1
        self.broadcast("", "sound", s.x, s.y, 12, snd="ding")
        for o in self.people.values():
            if o.active and not o.downed and dist(o.x, o.y, s.x, s.y) <= B["oven.smell"]:
                o.joy = max(getattr(o, "joy", 0.0), B["oven.joy"])
        self.witness(p, lambda o: f"{self.label_for(o, p)}의 오븐에서 갓 구운 {name} 냄새가 솔솔 퍼진다.", s.x, s.y)
        if p.oven_bakes == 1 and not p.bot:
            p.say(f"띵! 오븐 문을 여니 노릇노릇한 {name}이(가) 부풀어 있다. 이 냄새... 회사 앞 빵집 그 냄새다.", "good")
