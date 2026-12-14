"""초피 (칠백열째 장 "초피").

- 숲 가장자리 가시덤불 한 곳(chp_spot)에 초피나무. 늦여름(여름 B["chp.from"]일째~)·가을에 붉은 열매 껍질이 벌어진다.
  따기 (chp_pick, 하루 한 번) → "초피" B["chp.n"]줌. 가지마다 가시라 맨손이면 찔린다 (체력 −B["chp.prick"]) —
  털장갑·매 장갑을 끼면 안 찔린다.
- 초피 가루 (레시피: 초피 3 → 가루 1): 비린 물고기 음식(FISH)을 먹을 때 가루가 있으면 한 꼬집 뿌린다 (가루 하나에 B["chp.pinches"]꼬집):
  혀가 알알하고 비린내가 싹 — 입맛이 돌아 배가 B["chp.more"] 더 차고 기쁘다 (items._eat → chp_side·chp_ate).
- 기록: chp_picks, chp_pricks, chp_made, chp_pinch_n.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, FOREST, MEADOW, WRECK, dist, river_w, river_x

HUSK, POWDER = "초피", "초피 가루"
GLOVES = ("털장갑", "매 장갑")
FISH = ("물고기", "구운 물고기", "말린 생선", "다슬기국", "연어", "구운 연어", "훈제 연어", "추어탕", "구운 참게",
        "빙어", "빙어구이", "메기탕", "생선 통조림", "뱀장어", "장어구이")


class ChopiSystem:
    COMMANDS = {"chp_pick": ("_cmd_chp_pick", True)}

    def chp_spot(self):
        c = getattr(self, "_chp_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("gym_spot", "mdm_spot", "wcr_spot", "cnr_spot", "sbj_spot", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "chs_spot", "dld_spot", "omj_spot", "ckk_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        best = None
        for k in range(400):
            h = zlib.crc32(f"chp:{k}".encode())
            a = math.radians(h % 360)
            r = 30 + (h >> 9) % 60
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or dist(x, y, WRECK[0], WRECK[1]) < 30 or any(dist(x, y, ax, ay) < 20 for ax, ay in avoid):
                continue
            if (x - river_x(y)) * side <= river_w(y) / 2 + 5:
                continue
            if not any(self.cell(x + dx, y + dy) == FOREST for dx in (-4, 0, 4) for dy in (-4, 0, 4)):
                continue
            best = (round(x, 1), round(y, 1))
            break
        self._chp_cache = best or (round(CAMP[0] + 30, 1), round(CAMP[1] + 40, 1))
        return self._chp_cache

    def chp_ripe(self):
        return (self.season == "여름" and self.season_day()[0] >= int(B["chp.from"])) or self.season == "가을"

    def _cmd_chp_pick(self, p, msg):
        if not self.chp_ripe():
            return p.say("초피 열매는 늦여름부터 가을에 붉게 벌어진다.") or True
        x, y = self.chp_spot()
        if dist(x, y, p.x, p.y) > B["chp.reach"]:
            return p.say("초피나무 곁으로 가자.") or True
        if getattr(p, "chp_day", None) == self.day_no:
            return p.say("오늘 딸 만한 건 다 땄다.") or True
        got = p.add(HUSK, int(B["chp.n"]))
        if not got:
            return p.say("가방이 꽉 찼다.") or True
        p.chp_day = self.day_no
        p.chp_picks = getattr(p, "chp_picks", 0) + 1
        gloved = any(p.inv.get(g) for g in GLOVES)
        if not gloved:
            p.chp_pricks = getattr(p, "chp_pricks", 0) + 1
            p.hp = max(1.0, p.hp - B["chp.prick"])
        if p.chp_picks == 1:
            p.say(f"붉게 벌어진 초피 열매 {got}줌을 땄다. 손끝을 비비니 톡 쏘는 향이 확 퍼진다. 혀에 대 보니 알알하다! "
                  "말려 빻아 가루를 내면 비린 물고기에 뿌릴 양념이다."
                  + (" 아얏, 가시에 손등을 찔렸다." if not gloved else " 장갑 덕에 가시도 괜찮다."), "good")
            self.chr_add(f"{p.name}이(가) 숲 가장자리에서 초피를 땄다")
        else:
            p.say(f"초피 {got}줌을 땄다." + (" 가시에 또 찔렸다. 장갑이 있으면 좋을 텐데." if not gloved else ""), "good" if gloved else "info")
        return True

    def _chp_has(self, p, item):
        return item in FISH and bool(p.inv.get(POWDER))

    def chp_side(self, p, item):
        """items._eat gain: 초피 가루 뿌린 물고기는 입맛이 돈다."""
        return B["chp.more"] if self._chp_has(p, item) else 0

    def chp_ate(self, p, item):
        if not self._chp_has(p, item):
            return
        n = getattr(p, "chp_pinch", 0) + 1
        p.chp_pinch_n = getattr(p, "chp_pinch_n", 0) + 1
        if n >= int(B["chp.pinches"]):
            p.take(POWDER)
            n = 0
        p.chp_pinch = n
        p.joy = max(getattr(p, "joy", 0.0), B["chp.joy"])
        if p.chp_pinch_n == 1 or p.chp_pinch_n % 10 == 0:
            p.say(f"{item}에 초피 가루를 한 꼬집 뿌렸다. 혀끝이 알알하고 비린내가 싹 가신다! 입맛이 돌아 더 맛있다.", "good")
        elif n == 0:
            p.say("초피 가루 한 봉을 다 썼다.", "info")

    def chp_made(self, p, name):
        if name == POWDER:
            p.chp_made = getattr(p, "chp_made", 0) + 1

    def chp_view(self, p):
        """[x, y, 익었나, 오늘 땄나, 장갑 끼었나] — B["chp.show"]m 안."""
        if p.bot:
            return None
        x, y = self.chp_spot()
        if dist(x, y, p.x, p.y) > B["chp.show"]:
            return None
        return [x, y, 1 if self.chp_ripe() else 0, 1 if getattr(p, "chp_day", None) == self.day_no else 0,
                1 if any(p.inv.get(g) for g in GLOVES) else 0]
