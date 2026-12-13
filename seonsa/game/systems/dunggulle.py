"""둥굴레 (육백쉰둘째 장 "둥굴레").

- 마을 둘레 숲 그늘 한 곳(dgr_spot)에 둥굴레 무리가 있다. 봄엔 휘어진 줄기 아래 하얀 종 꽃이 조롱조롱 달린다.
- 뿌리 캐기 (dgr_dig): 봄·여름 무리 B["dgr.r"]m 안, 돌괭이로 하루 한 번 "둥굴레 뿌리" B["dgr.n"]개.
- 레시피 둥굴레 차 (둥굴레 뿌리 2, 토기, 불): 구수한 차. 마시면 (items food 따뜻함)
  고단함이 B["dgr.ease"] 더 풀리고 (gwaro), 처음 마신 사람은 "보리차보다 구수하다" (dgr_cups).
- 기록: dgr_digs, dgr_cups.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, FOREST, dist

ROOT = "둥굴레 뿌리"
TEA = "둥굴레 차"


class DunggulleSystem:
    COMMANDS = {"dgr_dig": ("_cmd_dgr_dig", True)}

    def dgr_spot(self):
        c = getattr(self, "_dgr_cache", None)
        if c is not None:
            return c
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"dgr:{k}".encode())
            a = math.radians(h % 360)
            r = B["dgr.near"] + (h >> 9) % max(1, int(B["dgr.far"] - B["dgr.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != FOREST:
                continue
            # 숲 가장자리 (바로 남쪽 6m 는 숲 밖이라 걸어 닿는다)
            if self.cell(x, y + 6) == FOREST:
                continue
            n = sum(1 for dx in (-4, 0, 4) for dy in (-4, 0) if self.cell(x + dx, y + dy) == FOREST)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 6:
                    break
        self._dgr_cache = best or (round(CAMP[0] + B["dgr.near"], 1), round(CAMP[1], 1))
        return self._dgr_cache

    def dgr_season(self):
        return self.season in ("봄", "여름")

    def _cmd_dgr_dig(self, p, msg):
        if not self.dgr_season():
            return p.say("둥굴레는 봄·여름에 잎이 나서 찾기 쉽다. 지금은 시들어 안 보인다.") or True
        x, y = self.dgr_spot()
        if dist(x, y, p.x, p.y) > B["dgr.r"]:
            return p.say("숲 그늘 둥굴레 무리 곁으로 가자.") or True
        if not p.inv.get("돌괭이"):
            return p.say("마디진 뿌리가 땅속으로 길게 뻗었다. 돌괭이가 있어야 캔다.") or True
        if getattr(p, "dgr_day", None) == self.day_no:
            return p.say("오늘은 캘 만큼 캤다. 무리를 다 캐면 내년에 안 난다.") or True
        p.dgr_day = self.day_no
        n = int(B["dgr.n"])
        p.add(ROOT, n)
        p.dgr_digs = getattr(p, "dgr_digs", 0) + 1
        p.say(f"돌괭이로 살살 파서 마디마디 굵은 둥굴레 뿌리 {n}개를 캤다. 토기에 덖어 달이면 구수한 차가 된다.", "good")
        if p.dgr_digs == 1:
            self.chr_add(f"{p.name}이(가) 숲 그늘에서 둥굴레 뿌리를 캤다")
        return True

    def dgr_ate(self, p, item):
        if item != TEA:
            return
        p.dgr_cups = getattr(p, "dgr_cups", 0) + 1
        if hasattr(self, "_mom_set") and hasattr(self, "fatigue_of"):
            self._mom_set(p, self.fatigue_of(p) - B["dgr.ease"])
        if p.dgr_cups == 1:
            p.say("구수하다… 보리차보다 더 구수하다. 회사 탕비실 둥굴레차 티백이 생각난다. 이게 진짜구나.", "good")
        else:
            p.say("구수한 둥굴레 차 한 잔에 뻐근한 몸이 스르르 풀린다.", "good")

    def dgr_view(self, p):
        """[x, y, 곁, 오늘 캤나, 돌괭이 있나] — 봄·여름, B["dgr.show"]m 안."""
        if p.bot or not self.dgr_season():
            return None
        x, y = self.dgr_spot()
        d = dist(x, y, p.x, p.y)
        if d > B["dgr.show"]:
            return None
        return [x, y, 1 if d <= B["dgr.r"] else 0, 1 if getattr(p, "dgr_day", None) == self.day_no else 0,
                1 if p.inv.get("돌괭이") else 0]
