"""모과 (육백예순여섯째 장 "모과").

- 마을 가 풀밭 한 곳(mgw_spot, 앞 장 풀밭들과 25m 떨어진 곳)에 모과나무가 한 그루 있다.
  가을 2일째부터 6일째까지 울퉁불퉁 못생긴 노란 모과가 달린다. 높고 단단해 날마다 바닥에 떨어진 것만 줍는다.
- 줍기 (mgw_pick): 나무 B["mgw.r"]m 안, 하루 한 번 "모과" B["mgw.n"]개.
- 모과는 못생겨도 향이 좋다. 날로는 딱딱하고 시어 못 먹는다(items 먹으면 mgw_ate 투덜).
- 방에 두기 (mgw_put): 내 집(쉼터) 안에서 모과 하나를 머리맡에 둔다. 집 짐 inv "모과향" = 둔 날.
  B["mgw.days"]일 동안 방에 향이 배어, 그 집에서 자면 잠이 B["mgw.rest"]배 깊고 밤마다 외로움이 B["mgw.ease"] 덜하다 (sleep → mgw_rest).
  날이 다 가면 모과가 거뭇거뭇 물러 버린다(새로 두면 다시 처음부터).
- 기록: mgw_picks, mgw_puts, mgw_nights.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist

FRUIT, KEY = "모과", "모과향"


class MogwaSystem:
    COMMANDS = {"mgw_pick": ("_cmd_mgw_pick", True), "mgw_put": ("_cmd_mgw_put", True)}

    def mgw_spot(self):
        c = getattr(self, "_mgw_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot", "kwr_spot", "kmj_spot", "ckk_spot", "sso_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"mgw:{k}".encode())
            a = math.radians(h % 360)
            r = B["mgw.near"] + (h >> 9) % max(1, int(B["mgw.far"] - B["mgw.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._mgw_cache = best or (round(CAMP[0] - B["mgw.near"], 1), round(CAMP[1], 1))
        return self._mgw_cache

    def mgw_ripe(self):
        return self.season == "가을" and (self.day_no - 1) % 6 >= 1

    def _mgw_home(self, p):
        sh = self.in_shelter(p.x, p.y)
        if sh and (sh.owner == p.id or getattr(sh, "village", None) and sh.village == getattr(p, "village", None)):
            return sh
        return None

    def _mgw_fresh(self, sh):
        d = sh.inv.get(KEY) if sh else None
        return d is not None and 0 <= self.day_no - d < B["mgw.days"]

    def _cmd_mgw_pick(self, p, msg):
        if not self.mgw_ripe():
            return p.say("모과는 가을에 노랗게 익는다.") or True
        x, y = self.mgw_spot()
        if dist(x, y, p.x, p.y) > B["mgw.r"]:
            return p.say("모과나무 아래로 가자. 노란 모과가 툭툭 떨어져 있다.") or True
        if getattr(p, "mgw_pick_day", None) == self.day_no:
            return p.say("오늘 떨어진 건 다 주웠다. 내일 또 떨어질 거다.") or True
        n = p.add(FRUIT, int(B["mgw.n"]))
        if n <= 0:
            return p.say("짐이 꽉 찼다.") or True
        p.mgw_pick_day = self.day_no
        p.mgw_picks = getattr(p, "mgw_picks", 0) + 1
        p.say(f"나무 아래 떨어진 모과를 {n}개 주웠다. 울퉁불퉁 참 못생겼는데… 코를 대 보니 향이 기막히다.", "good")
        if p.mgw_picks == 1:
            self.chr_add(f"{p.name}이(가) 모과나무 아래서 모과를 주웠다")
        return True

    def _cmd_mgw_put(self, p, msg):
        if not p.inv.get(FRUIT):
            return p.say("방에 둘 모과가 없다.") or True
        sh = self._mgw_home(p)
        if not sh:
            return p.say("내 집 안에 들어가 머리맡에 두자.") or True
        if self._mgw_fresh(sh) and sh.inv.get(KEY) == self.day_no:
            return p.say("오늘 둔 모과가 아직 싱싱하다.") or True
        p.take(FRUIT, 1)
        sh.inv[KEY] = self.day_no
        p.mgw_puts = getattr(p, "mgw_puts", 0) + 1
        p.say("못생긴 모과 하나를 머리맡에 놓았다. 금세 방 안에 달큰한 향이 은은히 번진다. 오늘 밤은 푹 자겠다.", "good")
        return True

    def mgw_rest(self, p, sh):
        """sleep: 모과 향 밴 방."""
        if p.bot or not sh or not self._mgw_fresh(sh):
            return 1.0
        if getattr(p, "mgw_night_day", None) != self.day_no:
            p.mgw_night_day = self.day_no
            p.mgw_nights = getattr(p, "mgw_nights", 0) + 1
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(p, B["mgw.ease"])
            if p.mgw_nights == 1:
                p.say("머리맡 모과 향을 맡으며 눈을 감는다. 할머니 댁 안방 냄새다.", "good")
        return B["mgw.rest"]

    def mgw_ate(self, p, item):
        """items 먹은 뒤 훅."""
        if item == FRUIT and not p.bot:
            p.say("돌처럼 딱딱하고 시고 떫다! 모과는 먹는 게 아니라 향을 맡는 거였지.")

    def mgw_view(self, p):
        """[나무 x, y, 익었나, 곁인가, 오늘 주웠나, 집 x, 집 y, 남은 날(없으면 0), 집 안인가] — 나무 B["mgw.show"]m 안이거나 내 집 안."""
        if p.bot:
            return None
        x, y = self.mgw_spot()
        sh = self._mgw_home(p)
        fresh = sh is not None and self._mgw_fresh(sh)
        near_tree = dist(x, y, p.x, p.y) <= B["mgw.show"]
        if not near_tree and not fresh and not (sh and p.inv.get(FRUIT)):
            return None
        left = int(B["mgw.days"] - (self.day_no - sh.inv[KEY])) if fresh else 0
        inside = 1 if self._mgw_home(p) else 0
        return [x, y, 1 if self.mgw_ripe() else 0, 1 if dist(x, y, p.x, p.y) <= B["mgw.r"] else 0,
                1 if getattr(p, "mgw_pick_day", None) == self.day_no else 0,
                sh.x if sh else None, sh.y if sh else None, left, inside]
