"""구절초 (육백마흔셋째 장 "구절초").

- 마을 둘레 풀밭 한 곳(gjc_spot, 할미꽃·종다리 풀밭과 25m 떨어진 곳)에 구절초 무리가 있다.
  가을 B["gjc.from"]일째부터 흰 꽃(끝이 연분홍)이 핀다.
- 꽃 꺾기 (gjc_pick): 핀 동안 무리 B["gjc.r"]m 안, 하루 한 번 "구절초" B["gjc.n"]송이.
- 레시피 구절초 차 (구절초 2, 토기, 불): 마시면 몸이 따뜻하고(items food), B["gjc.secs"]초 동안 잠이 깊다
  (sleep 잠자리 ×B["gjc.rest"], gjc_rest). 그 차를 마시고 처음 잠든 밤마다 gjc_sleeps +1.
- 기록: gjc_picks, gjc_sleeps.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist

FLOWER = "구절초"
TEA = "구절초 차"


class GujeolchoSystem:
    COMMANDS = {"gjc_pick": ("_cmd_gjc_pick", True)}

    def gjc_spot(self):
        c = getattr(self, "_gjc_cache", None)
        if c is not None:
            return c
        avoid = []
        if hasattr(self, "hlm_spot"):
            avoid.append(self.hlm_spot())
        if hasattr(self, "jdr_field"):
            avoid.append(self.jdr_field())
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"gjc:{k}".encode())
            a = math.radians(h % 360)
            r = B["gjc.near"] + (h >> 9) % max(1, int(B["gjc.far"] - B["gjc.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            n = sum(1 for dx in (-4, 0, 4) for dy in (-4, 0, 4) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._gjc_cache = best or (round(CAMP[0] - B["gjc.near"], 1), round(CAMP[1], 1))
        return self._gjc_cache

    def gjc_bloom(self):
        return self.season == "가을" and self.season_day()[0] >= B["gjc.from"]

    def _cmd_gjc_pick(self, p, msg):
        if not self.gjc_bloom():
            return p.say("구절초는 가을이 깊어야 핀다.") or True
        x, y = self.gjc_spot()
        if dist(x, y, p.x, p.y) > B["gjc.r"]:
            return p.say("구절초 무리 곁으로 가자.") or True
        if getattr(p, "gjc_day", None) == self.day_no:
            return p.say("오늘은 꺾을 만큼 꺾었다. 내일 또 피어 있다.") or True
        p.gjc_day = self.day_no
        n = int(B["gjc.n"])
        p.add(FLOWER, n)
        p.gjc_picks = getattr(p, "gjc_picks", 0) + 1
        p.say(f"마디가 아홉인 구절초를 {n}송이 꺾었다. 국화 냄새가 은은하다. 토기에 달여 차로 마시면 잠이 깊다던데.", "good")
        if p.gjc_picks == 1:
            self.chr_add(f"{p.name}이(가) 가을 풀밭에서 구절초를 꺾었다")
        return True

    def gjc_ate(self, p, item):
        if item != TEA:
            return
        p.gjc_until = self.t + B["gjc.secs"]
        p.say("구절초 차 향이 코끝에 맴돈다. 몸이 노곤노곤… 오늘 밤은 푹 자겠다.", "good")

    def gjc_rest(self, p):
        until = getattr(p, "gjc_until", 0.0)
        if self.t >= until:
            return 1.0
        if getattr(p, "_gjc_counted", None) != until:
            p._gjc_counted = until
            p.gjc_sleeps = getattr(p, "gjc_sleeps", 0) + 1
        return B["gjc.rest"]

    def gjc_view(self, p):
        """[x, y, 피었나, 오늘 꺾을 수 있나, 차 남은 초] — B["gjc.show"]m 안이거나 차 기운이 남았을 때."""
        if p.bot:
            return None
        tea = max(0, int(getattr(p, "gjc_until", 0.0) - self.t))
        x, y = self.gjc_spot()
        if dist(x, y, p.x, p.y) > B["gjc.show"] and not tea:
            return None
        bloom = self.gjc_bloom()
        return [x, y, 1 if bloom else 0, 1 if bloom and getattr(p, "gjc_day", None) != self.day_no else 0, tea]
