"""전기 목욕통 (삼백예순둘째 장 "목욕통").

- 발명(invent): 목욕통(쇠 2 + 구리 2 + 장작 4 + 진흙 2, 돌도끼; Struct "목욕통", place "bath"):
  통나무를 둥글게 짠 큰 통 바닥에 구리 줄 열판을 깔았다. 집 안의 온천. 퇴근 뒤 뜨거운 욕조 그것.
- 물 붓기(bath_fill{id}): 물 토기 하나를 부으면 짐 inv "물" +1 (많아야 B["bath.water"]). 토기는 돌려받는다.
- 잇기(bath_on{id}): 전지 하나로 B["bath.charge"]초 데운다 (짐 inv "전기"). 발전기·전기 든 전봇대 곁이면 전지 없이 데워진다.
- 몸 담그기(bath{id}): 물이 있고 전기가 들면 B["bath.time"]초. 끝나면 체온이 가득, 체력 +B["bath.heal"],
  고뿔이 낫고, B["bath.clean"]초 동안 몸이 깨끗하다 (soap.clean), 기쁨. 물 하나와 전기 B["bath.cost"]초를 쓴다.
  온천까지 멀리 가지 않아도, 한겨울 밤 집 안에서.
- 기록: bath_built, bath_fills, bath_ons, bath_baths, bath_cures.
"""
from ..config import B
from ..terrain import dist

TUB, CELL = "목욕통", "전지"


class MogyokSystem:
    COMMANDS = {
        "bath_fill": ("_cmd_bath_fill", True),
        "bath_on": ("_cmd_bath_on", True),
        "bath": ("_cmd_bath", True),
    }

    def bath_built(self, p, name):
        if name != TUB:
            return
        p.bath_built = getattr(p, "bath_built", 0) + 1
        if p.bath_built <= 1 and not p.bot:
            p.say("통나무 통 바닥에 구리 열판을 깔았다. 물을 붓고 전기만 이으면 집 안에서 뜨거운 물에 몸을 담근다.", "good")

    def _tub(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != TUB or dist(s.x, s.y, p.x, p.y) > 3.5:
            return None
        return s

    def bath_hot(self, s):
        return s.kind == TUB and (self.grid_near(s.x, s.y) or s.inv.get("전기", 0) >= B["bath.cost"])

    def _cmd_bath_fill(self, p, msg):
        s = self._tub(p, msg)
        if not s:
            return p.say("목욕통 곁에서 물을 붓는다.")
        if s.inv.get("물", 0) >= B["bath.water"]:
            return p.say("목욕통에 물이 찰랑찰랑 가득하다.")
        if not p.has("물 토기"):
            return p.say("물 토기가 있어야 물을 붓는다. 강이나 우물에서 떠 오자.")
        p.take("물 토기")
        p.add("토기")
        s.inv["물"] = s.inv.get("물", 0) + 1
        self.structs_changed = True
        p.bath_fills = getattr(p, "bath_fills", 0) + 1
        p.say(f"목욕통에 물을 부었다. ({s.inv['물']}/{int(B['bath.water'])})", "good")
        return True

    def _cmd_bath_on(self, p, msg):
        s = self._tub(p, msg)
        if not s:
            return p.say("목욕통 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 물이 데워진다.")
        p.take(CELL)
        s.inv["전기"] = min(B["bath.charge"] * 2, s.inv.get("전기", 0) + B["bath.charge"])
        self.structs_changed = True
        p.bath_ons = getattr(p, "bath_ons", 0) + 1
        p.say(f"전지를 이었다. 구리 열판이 데워지며 물에서 김이 오른다. {int(s.inv['전기'] // B['bath.cost'])}번은 담그겠다.", "good")
        return True

    def _cmd_bath(self, p, msg):
        s = self._tub(p, msg)
        if not s:
            return p.say("목욕통 곁에서 몸을 담근다.")
        if s.inv.get("물", 0) < 1:
            return p.say("목욕통이 비었다. 물 토기로 물부터 붓자.")
        if not self.bath_hot(s):
            return p.say("물이 차다. 전지를 이어 데우자.")
        self._set_action(p, "ebath", B["bath.time"], {"id": s.id})
        return True

    def _finish_ebath(self, p, a):
        s = self.structs.get(a.get("id"))
        if not s or s.kind != TUB or dist(s.x, s.y, p.x, p.y) > 4.5 or s.inv.get("물", 0) < 1:
            return p.say("목욕통에서 너무 멀어졌다.")
        s.inv["물"] -= 1
        if s.inv["물"] <= 0:
            s.inv.pop("물", None)
        if not self.grid_near(s.x, s.y) and s.inv.get("전기"):
            s.inv["전기"] = max(0.0, s.inv["전기"] - B["bath.cost"])
            if s.inv["전기"] <= 0:
                s.inv.pop("전기", None)
        self.structs_changed = True
        p.warmth = 100.0
        p.hp = min(100.0, p.hp + B["bath.heal"])
        p.joy = max(getattr(p, "joy", 0.0), B["bath.joy"])
        p.clean_until = max(getattr(p, "clean_until", 0.0), self.t + B["bath.clean"])
        p.bath_baths = getattr(p, "bath_baths", 0) + 1
        cured = getattr(p, "ill", "") == "고뿔"
        if cured:
            self.cure(p)
            p.bath_cures = getattr(p, "bath_cures", 0) + 1
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 김 오르는 목욕통에 몸을 담그고 콧노래를 부른다.", p.x, p.y)
        return p.say("어흐... 뜨끈한 물에 어깨까지 담갔다. 퇴근 뒤 욕조가 이랬지." + (" 고뿔 기운도 싹 빠졌다." if cured else ""), "good")
