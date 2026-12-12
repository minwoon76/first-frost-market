"""전기밥솥 (삼백마흔일곱째 장 "전기밥솥").

- 발명(invent): 전기밥솥(쇠 2 + 구리 1 + 토기 1 + 진흙 2, 돌도끼; Struct "전기밥솥", place "cooker"):
  토기 속솥을 쇠 겉솥에 앉히고 바닥에 구리 줄 열판을 깐 밥솥. 자취방에서 "취사가 완료되었습니다" 하던 그것.
- 잇기(cook_on{id}): 전지 하나로 B["cook.charge"]초 (짐 inv "전기", 많아야 두 배). 발전기·전기 든 전봇대 곁이면 전지 없이 돈다.
- 전기가 든 밥솥 B["cook.reach"]m 안에서는 불 없이도 먹을 것(food 아이템)을 짓는다 (crafting fire 검사 → cooker_at).
  시간이 B["cook.speed"]배, 한 번 지을 때 B["cook.cost"]초 전기가 닳는다 (전봇대 전기면 안 닳는다).
  비 오는 날, 한밤 집 안, 땔감 없는 겨울에도 따뜻한 밥.
- 기록: cook_built, cook_ons, cook_meals.
"""
from ..config import B, ITEMS
from ..terrain import dist

COOKER, CELL = "전기밥솥", "전지"


class BapsotSystem:
    COMMANDS = {"cook_on": ("_cmd_cook_on", True)}

    def cook_built(self, p, name):
        if name != COOKER:
            return
        p.cook_built = getattr(p, "cook_built", 0) + 1
        if p.cook_built <= 1 and not p.bot:
            p.say("토기 속솥을 쇠 겉솥에 앉혔다. 전기만 이으면 불 없이도 밥이 된다. \"취사가 완료되었습니다\" 그 소리가 그립다.", "good")

    def _cmd_cook_on(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != COOKER or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("전기밥솥 곁에서 전지를 잇는다.")
        if not p.has(CELL):
            return p.say("전지가 있어야 밥솥이 데워진다.")
        p.take(CELL)
        s.inv["전기"] = min(B["cook.charge"] * 2, s.inv.get("전기", 0) + B["cook.charge"])
        self.structs_changed = True
        p.cook_ons = getattr(p, "cook_ons", 0) + 1
        p.say(f"전지를 이었다. 밥솥 빨간 불이 켜졌다. 불 없이 {int(s.inv['전기'] // B['cook.cost'])}번은 짓겠다.", "good")
        return True

    @staticmethod
    def _cook_food(name):
        return bool((ITEMS.get(name) or {}).get("food"))

    def cooker_live(self, s):
        return s.kind == COOKER and (self.grid_near(s.x, s.y) or s.inv.get("전기", 0) >= B["cook.cost"])

    def cooker_at(self, p, name):
        """crafting: 불 대신 전기밥솥 (먹을 것만)"""
        if not self._cook_food(name):
            return None
        for s in self.structs.values():
            if s.kind == COOKER and dist(s.x, s.y, p.x, p.y) <= B["cook.reach"] and self.cooker_live(s):
                return s
        return None

    def cooker_speed(self, p, name):
        """crafting._start_craft: 밥솥 곁에서 짓는 먹을 것은 빠르다. 쓴 밥솥을 표시해 둔다."""
        s = self.cooker_at(p, name)
        p.cook_on_ = s.id if s else None
        return B["cook.speed"] if s else 1.0

    def cooker_used(self, p, name):
        """crafting: 다 지었다. 전기를 쓰고 센다."""
        sid = getattr(p, "cook_on_", None)
        if not sid or not self._cook_food(name):
            return
        p.cook_on_ = None
        s = self.structs.get(sid)
        if not s:
            return
        if not self.grid_near(s.x, s.y) and s.inv.get("전기"):
            s.inv["전기"] = max(0.0, s.inv["전기"] - B["cook.cost"])
            if s.inv["전기"] <= 0:
                s.inv.pop("전기", None)
            self.structs_changed = True
        p.cook_meals = getattr(p, "cook_meals", 0) + 1
        self.broadcast("", "sound", s.x, s.y, 12, snd="ding")
        if p.cook_meals == 1 and not p.bot:
            p.say(f"띠리리- 밥솥이 김을 푹 뿜는다. 불 한 번 안 지피고 {name}을(를) 지었다!", "good")
