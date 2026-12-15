"""길앞잡이 (칠백서른일곱째 장 "길앞잡이").

- 여름·가을 맑은 낮, 불터에서 B["gap.camp"]m 넘게 떨어진 들·숲길에 있으면 B["gap.every"]초마다 B["gap.chance"] 확률로
  발 앞 몇 걸음에 반짝이는 길앞잡이가 내려앉는다 (p.gap, 저장 안 함, 하루 한 번만 끝까지 따라갈 수 있다).
  옛말에 "길앞잡이를 따라가면 좋은 데가 나온다".
- 길앞잡이는 다가가면(B["gap.near"]m) 폴짝 날아 B["gap.hop"]m쯤 앞에 앉는다 — 늘 한 곳(gap 목표, B["gap.far"]m 안팎)을 향해.
  사람이 B["gap.wait"]초 넘게 안 따라오거나 B["gap.lose"]m 넘게 멀어지면 날아가 버린다.
- 목표에 닿으면 숨은 자리가 나온다: 철마다 산딸기 덤불·약초·버섯·머루 넝쿨·밤나무… (crc32), 아주 드물게(B["gap.rare"]) 산삼.
- 기록: gap_seen, gap_found, gap_lost, gap_ginseng.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, FOREST, GRAVEL, MEADOW, dist, in_wreck

FINDS = {
    "여름": [("산딸기", 5, "가시덤불 그늘에 빨간 산딸기가 주렁주렁!"), ("약초", 2, "볕 드는 비탈에 약초가 소복이 났다."),
             ("버섯", 3, "썩은 나무 밑동에 버섯이 옹기종기 돋았다."), ("도라지", 2, "보랏빛 도라지꽃이 무더기로 피었다. 뿌리를 캤다."),
             ("꿀", 1, "고목 구멍에서 벌이 드나든다. 연기로 쫓고 꿀 한 덩이를 땄다.")],
    "가을": [("머루", 5, "넝쿨에 까만 머루가 송이송이!"), ("다래", 4, "덩굴 위에 말랑한 다래가 잔뜩 익었다."),
             ("밤", 6, "밤송이가 입을 벌리고 알밤이 떨어져 있다."), ("버섯", 3, "참나무 밑에 버섯이 동그랗게 돋았다."),
             ("오미자", 3, "빨간 오미자 송이가 덩굴째 늘어졌다.")],
}
OPEN = (MEADOW, GRAVEL, FOREST)


class GilapjabiSystem:
    COMMANDS = {}

    def gap_on(self):
        return self.season in ("여름", "가을") and self.dark < 0.2 and self.weather in ("clear", "cloudy")

    def _gap_goal(self, p, a):
        for k in range(24):
            h = zlib.crc32(f"gapg:{p.id}:{self.day_no}:{k}".encode())
            aa = a + ((h % 120) - 60) * math.pi / 180.0
            r = B["gap.far"] * (0.8 + (h >> 8) % 40 / 100.0)
            gx, gy = p.x + math.cos(aa) * r, p.y + math.sin(aa) * r
            if self.cell(gx, gy) in OPEN and not in_wreck(gx, gy) and dist(gx, gy, *CAMP) > B["gap.camp"]:
                return gx, gy
        return None

    def _step_gilapjabi(self, dt):
        self._gap_acc = getattr(self, "_gap_acc", 0.0) + dt
        if self._gap_acc < 0.5:
            return
        step, self._gap_acc = self._gap_acc, 0.0
        on = self.gap_on()
        self._gap_roll = getattr(self, "_gap_roll", 0.0) + step
        roll = self._gap_roll >= B["gap.every"]
        if roll:
            self._gap_roll = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            g = getattr(p, "gap", None)
            if g:
                self._gap_follow(p, g, on)
                continue
            if not on or not roll or getattr(p, "_gap_day", None) == self.day_no:
                continue
            if dist(p.x, p.y, *CAMP) < B["gap.camp"] or self.cell(p.x, p.y) not in OPEN or self.in_shelter(p.x, p.y):
                continue
            if self.rng.random() >= B["gap.chance"]:
                continue
            mx, my = getattr(p, "mx", 0.0), getattr(p, "my", 0.0)
            a = math.atan2(my, mx) if abs(mx) + abs(my) > 0.01 else self.rng.random() * math.tau
            goal = self._gap_goal(p, a)
            if goal is None:
                continue
            b = (p.x + math.cos(a) * 4.0, p.y + math.sin(a) * 4.0)
            p.gap = {"x": b[0], "y": b[1], "gx": goal[0], "gy": goal[1], "hops": 0, "seen": self.t}
            p.gap_seen = getattr(p, "gap_seen", 0) + 1
            p.say("발 앞에서 초록빛으로 반짝이는 벌레가 폴짝 날아 몇 걸음 앞에 앉는다. 길앞잡이다! "
                  "옛말에 길앞잡이를 따라가면 좋은 데가 나온다던데… 따라가 볼까?", "info")

    def _gap_follow(self, p, g, on):
        d = dist(p.x, p.y, g["x"], g["y"])
        if not on or d > B["gap.lose"] or self.t - g["seen"] > B["gap.wait"]:
            p.gap = None
            p.gap_lost = getattr(p, "gap_lost", 0) + 1
            p._gap_day = self.day_no   # 놓치면 그날은 끝 (재미 시험: r34 반나절에 17번 나타났다 놓쳤다)
            p.say("길앞잡이가 반짝 날아올라 풀숲 너머로 사라졌다. 놓쳤다.", "warn")
            return
        if d > B["gap.near"]:
            return
        g["seen"] = self.t
        left = dist(g["x"], g["y"], g["gx"], g["gy"])
        if left <= B["gap.near"] + 0.5:
            self._gap_find(p, g)
            return
        a = math.atan2(g["gy"] - g["y"], g["gx"] - g["x"]) + (self.rng.random() - 0.5) * 0.6
        hop = min(left, B["gap.hop"] * (0.8 + self.rng.random() * 0.4))
        g["x"] += math.cos(a) * hop
        g["y"] += math.sin(a) * hop
        g["hops"] += 1

    def _gap_find(self, p, g):
        p.gap = None
        p._gap_day = self.day_no
        p.gap_found = getattr(p, "gap_found", 0) + 1
        h = zlib.crc32(f"gapf:{p.id}:{self.day_no}".encode())
        if (h % 1000) < B["gap.rare"] * 1000:
            got = p.add("산삼", 1)
            if got:
                p.gap_ginseng = getattr(p, "gap_ginseng", 0) + 1
                p.say("길앞잡이가 앉은 자리, 바위 그늘에 빨간 열매 달린 풀 한 포기… 산삼이다! 심봤다!", "good")
                self.chr_add(f"{p.name}이(가) 길앞잡이를 따라갔다가 산삼을 캤다")
                return
        item, n, msg = FINDS.get(self.season, FINDS["여름"])[(h >> 10) % 5]
        got = p.add(item, n)
        p.say(f"길앞잡이가 마지막으로 내려앉은 곳… {msg} ({item} {got})" + ("" if got else " 그런데 가방이 꽉 찼다."), "good")
        if p.gap_found == 1:
            self.chr_add(f"{p.name}이(가) 길앞잡이를 따라가 숨은 {item} 자리를 찾았다")

    def gap_view(self, p):
        """[벌레 x, y, 뛴 번] 또는 None."""
        g = getattr(p, "gap", None)
        if p.bot or not g:
            return None
        return [round(g["x"], 2), round(g["y"], 2), g["hops"]]
