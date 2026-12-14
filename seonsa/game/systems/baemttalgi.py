"""뱀딸기 (육백아흔일곱째 장 "뱀딸기").

- 해마다 마을 쪽 강둑 축축한 풀밭 B["bmd.n"]군데에 뱀딸기 덤불이 깔린다 (bmd_patches, seol_year 마다 자리가 바뀐다).
- 봄 4~6일째: 노란 꽃. 여름 1~4일째: 빨갛고 탐스러운 열매 (덤불마다 하루 B["bmd.berries"]알).
- 옛말에 뱀딸기 곁엔 뱀이 있다. 날마다 덤불마다 B["bmd.snake_pct"]% 로 독사가 덤불 밑에 숨어 있다.
  B["bmd.hint"]m 안에 오면 숨은 뱀이 풀을 살랑 흔든다 (보는 눈이 있으면 알아챈다).
- 두드리기 (bmd_tap, B["bmd.r"]m 안, 지팡이나 나뭇가지): 덤불을 톡톡 두드리면 숨은 뱀이 스르륵 달아난다 (bmd_shoo).
- 따기 (bmd_pick): 두드리지 않고 손을 넣었는데 뱀이 숨어 있으면 독사가 고개를 쳐든다 (snake.py 의 독사, 물러서야 산다).
  아니면 뱀딸기를 딴다. 맛은 밍밍하다 — 보기만 탐스럽다.
- 뱀딸기 즙 (레시피): 옛사람은 뱀·벌레 물린 데 발랐다. 뱀독에 바르면 남은 독이 B["bmd.salve"]배로 줄고 체력 조금 (bmd_salve).
- 기록: bmd_picks, bmd_shoo, bmd_snake, bmd_ate, bmd_salved.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, WRECK, dist, in_wreck, river_w, river_x

BERRY, SALVE = "뱀딸기", "뱀딸기 즙"
VENOM = "뱀독"
STICKS = ("지팡이", "나뭇가지")


class BaemttalgiSystem:
    COMMANDS = {"bmd_tap": ("_cmd_bmd_tap", True), "bmd_pick": ("_cmd_bmd_pick", True)}

    def init_baemttalgi(self):
        self._bmd_taken = {}   # (day, i) -> 딴 알 수
        self._bmd_shoo = set()   # (day, i) 뱀이 떠난 덤불
        self._bmd_tapped = {}   # pid -> (day, i) 두드린 덤불

    def bmd_patches(self):
        y = self.seol_year()
        c = getattr(self, "_bmd_cache", None)
        if c and c[0] == y:
            return c[1]
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        out = []
        for k in range(600):
            h = zlib.crc32(f"bmd:{y}:{k}".encode())
            py = CAMP[1] + (h % 240) - 120
            off = 4 + (h >> 8) % 14
            px = river_x(py) + side * (river_w(py) / 2 + off)
            if self.cell(px, py) != MEADOW or any(dist(px, py, a, b) < 20 for a, b in out) or dist(px, py, WRECK[0], WRECK[1]) < 30:
                continue
            if any(in_wreck(px + dx, py + dy) for dx in (-4, 0, 4) for dy in (-4, 0, 4)):   # 열차 칸 잔해 곁은 빼고
                continue
            if sum(1 for dx in (-2, 0, 2) for dy in (-2, 0, 2) if self.cell(px + dx, py + dy) == MEADOW) < 7:
                continue
            out.append((round(px, 1), round(py, 1)))
            if len(out) >= int(B["bmd.n"]):
                break
        if not out:
            out = [(round(river_x(CAMP[1]) + side * (river_w(CAMP[1]) / 2 + 8), 1), round(CAMP[1], 1))]
        self._bmd_cache = (y, out)
        return out

    def bmd_stage(self):
        """0 없음, 1 꽃(봄 4~6), 2 열매(여름 1~4)."""
        d = (self.day_no - 1) % 6
        if self.season == "봄" and d >= 3:
            return 1
        if self.season == "여름" and d < 4:
            return 2
        return 0

    def bmd_hidden(self, i):
        """오늘 이 덤불 밑에 뱀이 숨어 있나."""
        if (self.day_no, i) in self._bmd_shoo:
            return False
        return zlib.crc32(f"bmds:{self.day_no}:{i}".encode()) % 100 < B["bmd.snake_pct"]

    def bmd_left(self, i):
        return max(0, int(B["bmd.berries"]) - self._bmd_taken.get((self.day_no, i), 0))

    def _bmd_near(self, p, r=None):
        best = None
        for i, (x, y) in enumerate(self.bmd_patches()):
            d = dist(x, y, p.x, p.y)
            if best is None or d < best[0]:
                best = (d, i, x, y)
        if best is None or best[0] > (B["bmd.r"] if r is None else r):
            return None
        return best

    def _bmd_stick(self, p):
        return next((s for s in STICKS if p.inv.get(s)), None)

    def _cmd_bmd_tap(self, p, msg):
        if self.bmd_stage() == 0:
            return p.say("뱀딸기 덤불이 안 보인다.") or True
        n = self._bmd_near(p)
        if n is None:
            return p.say("뱀딸기 덤불 곁으로 가자.") or True
        st = self._bmd_stick(p)
        if not st:
            return p.say("손으로 두드리다 물리면 어쩌나. 지팡이나 나뭇가지가 있어야 한다.") or True
        _, i, x, y = n
        if self._bmd_tapped.get(p.id) == (self.day_no, i):
            return p.say("벌써 두드렸다. 이제 따도 된다.") or True
        self._bmd_tapped[p.id] = (self.day_no, i)
        if self.bmd_hidden(i):
            self._bmd_shoo.add((self.day_no, i))
            p.bmd_shoo = getattr(p, "bmd_shoo", 0) + 1
            p.say(f"{st}로 덤불을 톡톡 두드리자 — 스르륵! 덤불 밑에 숨어 있던 독사가 풀숲 저쪽으로 달아난다. 휴, 손 넣었으면 큰일 날 뻔했다.", "good")
            if p.bmd_shoo == 1:
                self.chr_add(f"{p.name}이(가) 뱀딸기 덤불을 두드려 숨은 독사를 쫓았다")
        else:
            p.say(f"{st}로 덤불을 톡톡 두드렸다. 조용하다. 이제 안심하고 따자.")
        return True

    def _cmd_bmd_pick(self, p, msg):
        stg = self.bmd_stage()
        if stg == 1:
            return p.say("아직 노란 꽃만 피었다. 여름 들머리에 빨간 열매가 맺힌다.") or True
        if stg != 2:
            return p.say("뱀딸기는 여름 들머리에 열린다.") or True
        n = self._bmd_near(p)
        if n is None:
            return p.say("뱀딸기 덤불 곁으로 가자.") or True
        _, i, x, y = n
        if self.bmd_hidden(i):
            self._bmd_shoo.add((self.day_no, i))   # 들킨 뱀은 그 자리에 똬리를 튼다
            a = math.atan2(p.y - y, p.x - x)
            sid = next(self._snake_ids)
            self.snakes[sid] = [x + math.cos(a) * 0.4, y + math.sin(a) * 0.4, self.t + B["snake.life"], p.id]
            p.bmd_snake = getattr(p, "bmd_snake", 0) + 1
            p.snake_seen = getattr(p, "snake_seen", 0) + 1
            p.out.append({"k": "warn", "m": "손을 넣자 — 쉭! 덤불 밑에서 독사가 고개를 쳐들었다! 얼른 뒤로 물러서자. (따기 전에 막대로 톡톡 두드렸더라면…)"})
            return True
        left = self.bmd_left(i)
        if left <= 0:
            return p.say("오늘 열린 건 다 땄다. 내일 또 빨갛게 익는다.") or True
        got = p.add(BERRY, left)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        self._bmd_taken[(self.day_no, i)] = self._bmd_taken.get((self.day_no, i), 0) + got
        p.bmd_picks = getattr(p, "bmd_picks", 0) + 1
        p.say(f"빨간 뱀딸기를 {got}알 땄다. 오돌토돌 탐스럽다. 맛은… 먹어 봐야 안다." + (" 즙을 내 두면 뱀이나 벌레 물린 데 바른다고 한다." if p.bmd_picks == 1 else ""), "good")
        return True

    def bmd_ate(self, p, name):
        """items.py: 날로 먹은 뱀딸기."""
        if name != BERRY:
            return
        p.bmd_ate = getattr(p, "bmd_ate", 0) + 1
        if p.bmd_ate == 1:
            p.say("…밍밍하다. 보기엔 산딸기보다 탐스러운데 아무 맛이 없다. 그래서 사람 대신 뱀이나 먹는 딸기라 했나 보다.")

    def bmd_salve(self, p):
        """items.py 쓰기: 뱀딸기 즙을 물린 데 바른다."""
        if getattr(p, "ill", "") != VENOM:
            return p.say("바를 데가 없다. 뱀이나 벌레에 물렸을 때 바르자.")
        p.take(SALVE)
        p.ill_t = getattr(p, "ill_t", 0.0) * B["bmd.salve"]
        p.hp = min(100.0, p.hp + B["bmd.heal"])
        p.bmd_salved = getattr(p, "bmd_salved", 0) + 1
        return p.say("부어오른 발목에 뱀딸기 즙을 짓이겨 발랐다. 화끈하던 게 서늘하게 가라앉는다. 독이 한결 덜 퍼진다.", "good")

    def bmd_view(self, p):
        """[x, y, 단계(1꽃 2열매), 남은 알, 두드렸나, 숨은 뱀 살랑(1/0, 가까울 때만 아니면 None), 오늘 들킨 뱀]"""
        if p.bot:
            return None
        stg = self.bmd_stage()
        if stg == 0:
            return None
        n = self._bmd_near(p, B["bmd.show"])
        if n is None:
            return None
        d, i, x, y = n
        rustle = (1 if self.bmd_hidden(i) else 0) if stg == 2 and d <= B["bmd.hint"] else None
        return [x, y, stg, self.bmd_left(i) if stg == 2 else 0, 1 if self._bmd_tapped.get(p.id) == (self.day_no, i) else 0, rustle,
                1 if (self.day_no, i) in self._bmd_shoo else 0]
