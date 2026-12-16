"""태양열 조리기 (삼백여든여섯째 장 "태양열 조리기").

- 발명(invent): 태양열 조리기(구리 4 + 유리 2 + 장작 2 + 토기 1, 돌도끼; Struct "태양열 조리기", place "solar"):
  두드려 편 구리판을 우산처럼 오목하게 펴고, 가운데 검게 그을린 토기 냄비를 건다. 유리 뚜껑.
  초등학교 과학 시간 돋보기로 종이 태우던 그 햇빛.
- 맑은 낮(어둠 B["sol.dark"] 밑, 날씨 맑음)이면 곁(B["sol.reach"]m)에서 먹을 것을 불 없이 짓는다 (불 곁처럼).
  땔감이 들지 않는다. 구름 낀 날은 B["sol.cloudy"]배로 느리게, 비·밤엔 못 쓴다.
- 기록: sol_built, sol_meals(햇빛으로 지은 먹을 것), sol_wood(아낀 땔감 어림).
"""
from ..config import B, ITEMS
from ..terrain import dist

SOL = "태양열 조리기"


class TaeyangSystem:
    COMMANDS = {}

    def sol_built(self, p, name):
        if name != SOL:
            return
        p.sol_built = getattr(p, "sol_built", 0) + 1
        if p.sol_built <= 1 and not p.bot:
            p.say("구리판을 오목하게 펴 우산처럼 세우고 가운데 그을린 토기를 걸었다. 과학 시간 돋보기로 종이 태우던 그 햇빛.", "good")

    def sol_live(self, s=None):
        return self.dark < B["sol.dark"] and self.weather in ("clear", "cloudy")

    def sol_at(self, p, name):
        """crafting: 불 대신 햇빛 (먹을 것만, 맑은 낮)."""
        if not (ITEMS.get(name) or {}).get("food") or not self.sol_live():
            return None
        for s in self.structs.values():
            if s.kind == SOL and dist(s.x, s.y, p.x, p.y) <= B["sol.reach"]:
                return s
        return None

    def sol_speed(self, p, name):
        """crafting._start_craft: 불 곁이 아니고 햇빛으로 지으면 표시, 흐리면 느리다."""
        s = None if self.fire_at(p.x, p.y, 3.0) else self.sol_at(p, name)
        p.sol_on_ = bool(s)
        return B["sol.cloudy"] if s and self.weather == "cloudy" else 1.0

    def sol_used(self, p, name):
        if not getattr(p, "sol_on_", False):
            return
        p.sol_on_ = False
        p.sol_meals = getattr(p, "sol_meals", 0) + 1
        if p.sol_meals == 1 and not p.bot:
            p.say(f"땔감 한 개비 없이 햇빛만으로 {name}을(를) 지었다. 구리판이 눈부시다.", "good")
