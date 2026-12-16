"""유리 (백스물여섯째 장 "유리").

- 강가 진흙·조개 자리에서 일하다 보면 B["glass.sand"] 확률로 고운 **모래**가 함께 나온다 (gathering → glass_sand).
- 가마 곁(B["glass.kiln"]m)에서만 **유리**를 녹인다: 모래와 숯을 가마 불에 녹여 맑은 덩이를 얻는다 (레시피 "유리", glass_check).
- 유리를 갈아 **돋보기**를 만든다. 해가 높고(어둠 B["glass.sun_dark"] 밑) 비·눈·황사가 없으면,
  돋보기로 볕을 모아 마른풀에 불을 붙인다 (fire._start_light: 라이터 가스를 아낀다, 시간 B["glass.sun_time"], 확률 B["glass.sun_chance"]).
- 기록: sand_found, glass_made, sun_fires.
"""
from ..config import B
from ..terrain import dist

SAND, GLASS, LENS = "모래", "유리", "돋보기"


class GlassSystem:
    COMMANDS = {}

    def glass_sand(self, p, r):
        if r.kind not in ("clay", "shell") or self.rng.random() >= B["glass.sand"]:
            return
        if p.add(SAND, 1) > 0:
            p.sand_found = getattr(p, "sand_found", 0) + 1
            p.out.append({"k": "got", "m": f"+{SAND}", "item": SAND})
            if not p.bot and p.sand_found <= 1:
                p.say("진흙 아래 반짝이는 고운 모래가 섞여 나왔다. 아주 뜨겁게 녹이면... 유리가 된다고 배웠지.", "good")

    def glass_check(self, p, name):
        if name != GLASS:
            return None
        if not any(s.kind == "가마" and dist(s.x, s.y, p.x, p.y) <= B["glass.kiln"] for s in self.structs.values()):
            return "모래를 녹이려면 가마 곁이어야 한다. 모닥불로는 뜨겁지 않다."
        return None

    def glass_made_note(self, p, name):
        if name == GLASS:
            p.glass_made = getattr(p, "glass_made", 0) + 1

    def glass_sunny(self):
        return self.dark < B["glass.sun_dark"] and self.weather not in ("rain", "storm", "snow") and not self.whiteout()

    def glass_light(self, p, fid):
        """돋보기로 불 붙이기를 시작했으면 True."""
        if not p.has(LENS) or not p.has("마른풀") or not self.glass_sunny():
            return False
        self._set_action(p, "light", B["glass.sun_time"], {"id": fid, "tool": LENS, "chance": B["glass.sun_chance"]})
        return True

    def glass_lit(self, p, tool):
        if tool == LENS:
            p.sun_fires = getattr(p, "sun_fires", 0) + 1
            if not p.bot and p.sun_fires <= 2:
                p.say("돋보기 아래 하얀 점이 모이자 마른풀이 연기를 뿜더니 화르륵 붙었다! 해만 있으면 불은 공짜다.", "good")
