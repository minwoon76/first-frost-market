"""새뱅이 (칠백마흔한째 장 "새뱅이").

- 봄·여름·가을 밤(어둠 B["sby.dark"] 넘게), 횃불을 들고 강가 물가에 서면 물풀 사이에서 빨간 점이 반짝반짝한다.
  민물새우 새뱅이의 눈이 불빛을 받아 빛나는 것이다 (sby_view: 둘레 물가에 점 B["sby.n"]개).
- 뜨기 (sby_scoop): 소쿠리로 물풀 밑을 훑는다 (B["sby.gap"]초에 한 번). B["sby.hit"] 확률로 새뱅이 2~5마리.
  한 자리(강을 따라 B["sby.seg"]m 토막)는 하룻밤 B["sby.max"]번까지 — 다 뜨면 옆으로 옮겨야 한다.
- 새뱅이 무찌개 (레시피: 새뱅이 4 + 무 1, 토기·불): 칼칼하고 시원한 밤참.
- 기록: sby_scoops, sby_got.
"""
import zlib

from ..config import B
from ..terrain import dist, river_w, river_x

SHRIMP = "새뱅이"


class SaebaengiSystem:
    COMMANDS = {"sby_scoop": ("_cmd_sby_scoop", True)}

    def _sby_ok(self, p):
        return (self.season != "겨울" and not self.river_frozen and self.dark >= B["sby.dark"]
                and getattr(p, "torch", 0) > 0 and self.muk_water(p))

    def _sby_seg(self, p):
        return (self.day_no, int(p.y // B["sby.seg"]))

    def _sby_left(self, p):
        used = (getattr(p, "_sby_used", None) or {}).get(self._sby_seg(p), 0)
        return max(0, int(B["sby.max"]) - used)

    def _cmd_sby_scoop(self, p, msg):
        if self.season == "겨울" or self.river_frozen:
            return p.say("겨울엔 새뱅이가 깊은 데로 숨는다.") or True
        if self.dark < B["sby.dark"]:
            return p.say("새뱅이는 밤에 불을 비추면 눈이 빨갛게 빛난다. 해 지고 오자.") or True
        if getattr(p, "torch", 0) <= 0:
            return p.say("깜깜해서 안 보인다. 횃불을 들고 물가를 비춰 보자.") or True
        if not self.muk_water(p):
            return p.say("강가 물풀 곁으로 가자.") or True
        if not p.has("소쿠리"):
            return p.say("빨간 점이 반짝이는데 손으로는 못 뜬다. 소쿠리가 있어야 한다.") or True
        if self.t - getattr(p, "_sby_t", -99.0) < B["sby.gap"]:
            return True
        p._sby_t = self.t
        if self._sby_left(p) <= 0:
            return p.say("이 물가는 다 떴다. 빨간 점이 안 보인다. 강을 따라 조금 옮겨 보자.", "info") or True
        used = getattr(p, "_sby_used", None) or {}
        p._sby_used = {k: v for k, v in used.items() if k[0] == self.day_no}
        seg = self._sby_seg(p)
        p._sby_used[seg] = p._sby_used.get(seg, 0) + 1
        p.sby_scoops = getattr(p, "sby_scoops", 0) + 1
        if self.rng.random() >= B["sby.hit"]:
            return p.say("소쿠리를 휙 훑었는데 물풀만 걸려 나왔다. 빨간 점들이 톡톡 튀어 달아난다.") or True
        n = 2 + int(self.rng.random() * 4)
        got = p.add(SHRIMP, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.sby_got = getattr(p, "sby_got", 0) + got
        p.say(f"물풀 밑을 소쿠리로 쓱 훑으니 투명한 새뱅이 {got}마리가 톡톡 튄다! (모두 {p.inv.get(SHRIMP, 0)}마리 — 무 하나 넣고 찌개를 끓이면 좋겠다)", "good")
        if p.sby_got == got:
            self.chr_add(f"{p.name}이(가) 밤 강가에서 횃불을 비춰 새뱅이를 떴다")
        return True

    def sby_view(self, p):
        """[[빛나는 눈 x, y]…, 물가에 섰나] (불을 든 밤, 강 B["sby.near"]m 안) 또는 None. 다 뜬 자리는 눈 목록이 빈다."""
        if p.bot or self.season == "겨울" or self.river_frozen or self.dark < B["sby.dark"] or getattr(p, "torch", 0) <= 0:
            return None
        if abs(p.x - river_x(p.y)) > river_w(p.y) / 2 + B["sby.near"]:
            return None
        if not self.muk_water(p):
            return [[], 0]
        if self._sby_left(p) <= 0:
            return [[], 1]
        rx, hw = river_x(p.y), river_w(p.y) / 2
        side = 1 if p.x >= rx else -1
        out = []
        for i in range(int(B["sby.n"])):
            h = zlib.crc32(f"sby:{p.id}:{self.day_no}:{int(p.y // 2)}:{i}".encode())
            y = p.y + ((h % 1000) / 1000.0 - 0.5) * 8.0
            x = river_x(y) + side * (river_w(y) / 2 - 0.4 - (h >> 10) % 100 / 100.0 * 1.2)
            if dist(x, y, p.x, p.y) <= 7.0:
                out.append([round(x, 2), round(y, 2)])
        return [out, 1]
