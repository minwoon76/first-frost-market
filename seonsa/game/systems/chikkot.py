"""칡꽃 (육백예순한째 장 "칡꽃").

- 마을 둘레 숲 가장자리(풀밭인데 B["ckk.edge"]m 안에 숲이 있는 곳, 앞 장 풀밭들과 25m 떨어진 곳)에
  칡넝쿨이 덮인 둔덕이 있다. 늦여름(여름 4~6일째)·첫가을(가을 1·2일째)에 보랏빛 칡꽃이 송이송이 핀다.
  포도 같은 달큰한 냄새가 멀리까지 난다.
- 따기 (ckk_pick): 둔덕 B["ckk.r"]m 안, 하루 한 번 "칡꽃" B["ckk.n"]송이. 냄새에 기쁨 B["ckk.joy"]초.
- 칡꽃 차 (레시피: 칡꽃 2, 토기, 불): 마시면(items 먹은 뒤 ckk_ate) 술기운이 싹 가신다(tipsy_until).
  술기운이 없으면 향긋함에 외로움 −B["ckk.ease"].
- 칡꽃 필 때 둔덕 B["ckk.bee_r"]m 안 벌통은 꿀이 ×B["ckk.bee"] 빨리 고인다 (beebox ckk_bee).
- 기록: ckk_picks, ckk_cups, ckk_sober.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, FOREST, MEADOW, dist

FLOWER, TEA = "칡꽃", "칡꽃 차"


class ChikkotSystem:
    COMMANDS = {"ckk_pick": ("_cmd_ckk_pick", True)}

    def ckk_spot(self):
        c = getattr(self, "_ckk_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        e = B["ckk.edge"]
        best, best_d = None, None
        for k in range(300):
            h = zlib.crc32(f"ckk:{k}".encode())
            a = math.radians(h % 360)
            r = B["ckk.near"] + (h >> 9) % max(1, int(B["ckk.far"] - B["ckk.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            if not any(self.cell(x + dx, y + dy) == FOREST for dx in (-e, 0, e) for dy in (-e, 0, e)):
                continue
            if best_d is None or r < best_d:
                best, best_d = (round(x, 1), round(y, 1)), r
        self._ckk_cache = best or (round(CAMP[0] + B["ckk.near"], 1), round(CAMP[1] - 10, 1))
        return self._ckk_cache

    def ckk_bloom(self):
        d = (self.day_no - 1) % 6
        return (self.season == "여름" and d >= 3) or (self.season == "가을" and d <= 1)

    def _ckk_near(self, p):
        x, y = self.ckk_spot()
        return dist(x, y, p.x, p.y) <= B["ckk.r"]

    def _cmd_ckk_pick(self, p, msg):
        if not self.ckk_bloom():
            return p.say("칡꽃은 늦여름부터 첫가을까지 핀다. 지금은 넝쿨뿐이다.") or True
        if not self._ckk_near(p):
            return p.say("칡넝쿨 덮인 둔덕으로 가자.") or True
        if getattr(p, "ckk_day", None) == self.day_no:
            return p.say("오늘은 딸 만큼 땄다. 벌들 몫도 남겨 두자.") or True
        n = int(B["ckk.n"])
        if p.add(FLOWER, n) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.ckk_day = self.day_no
        p.ckk_picks = getattr(p, "ckk_picks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["ckk.joy"])
        p.say(f"보랏빛 칡꽃 {n}송이를 땄다. 포도 같은 달큰한 냄새가 코끝에 확 퍼진다. 벌들이 윙윙 몰려든 까닭이 있었다.", "good")
        if p.ckk_picks == 1:
            p.say("칡꽃은 토기에 달여 차로 마시면 술기운을 싹 가시게 한다던데. 회식 다음 날 이게 있었으면...")
            self.chr_add(f"{p.name}이(가) 숲 가장자리에서 칡꽃을 땄다")
        return True

    def ckk_ate(self, p, item):
        """items 먹은 뒤 훅."""
        if item != TEA:
            return
        p.ckk_cups = getattr(p, "ckk_cups", 0) + 1
        if getattr(p, "tipsy_until", 0) > self.t:
            p.tipsy_until = self.t
            p.ckk_sober = getattr(p, "ckk_sober", 0) + 1
            p.say("향긋한 칡꽃 차가 속을 훑고 내려가자 술기운이 싹 가신다. 머리가 맑다!", "good")
        else:
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(p, B["ckk.ease"])
            p.say("보랏빛 칡꽃 차. 포도 같은 향이 은은하다. 마음이 차분해진다.", "good")

    def ckk_bee(self, box):
        """beebox 꿀 고임 배율."""
        if not self.ckk_bloom():
            return 1.0
        x, y = self.ckk_spot()
        return B["ckk.bee"] if dist(x, y, box.x, box.y) <= B["ckk.bee_r"] else 1.0

    def ckk_view(self, p):
        """[둔덕 x, y, 피었나, 곁인가, 오늘 땄나] — B["ckk.show"]m 안."""
        if p.bot:
            return None
        x, y = self.ckk_spot()
        if dist(x, y, p.x, p.y) > B["ckk.show"]:
            return None
        return [x, y, 1 if self.ckk_bloom() else 0, 1 if self._ckk_near(p) else 0,
                1 if getattr(p, "ckk_day", None) == self.day_no else 0]
