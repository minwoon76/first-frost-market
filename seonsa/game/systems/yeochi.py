"""여치 (육백예순셋째 장 "여치").

- 늦여름(여름 3일째부터)·가을 낮, 마을 둘레 풀밭 어딘가(날마다 crc32 로 바뀜)에서 여치가 "찌르르 찌르르" 운다.
  B["yci.hear"]m 안이면 소리가 들린다 (yci_view 로 자리).
- 여치는 B["yci.near"]m 안에서 사람이 그냥 걷거나 뛰면 울음을 뚝 그치고 풀숲 다른 데(B["yci.hop"]m 남짓)로 뛴다.
  살금살금(조이스틱 살짝·Ctrl) 다가가 B["yci.near"]m 안에서 B["yci.still"]초 숨죽이면 잡을 수 있다 (yci_catch, 하루 한 번).
- 여치집 (레시피: 마른풀 3, 끈 1)에 여치를 넣으면(yci_put) "여치 든 여치집".
  지니고 자면 찌르르 소리에 잠이 깊다: 잠자리 ×B["yci.rest"] (sleep yci_rest), 밤마다 외로움 −B["yci.ease"].
- 겨울이 오면 여치는 죽는다: 여치 든 여치집은 빈 여치집이 된다 (한 번 쓸쓸한 말).
- 기록: yci_caught, yci_spooked, yci_nights.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, CYCLE, DAY_LEN, MEADOW, dist

BUG, CAGE, FULL = "여치", "여치집", "여치 든 여치집"


class YeochiSystem:
    COMMANDS = {"yci_catch": ("_cmd_yci_catch", True), "yci_put": ("_cmd_yci_put", True)}

    def yci_season(self):
        return (self.season == "여름" and (self.day_no - 1) % 6 >= 2) or self.season == "가을"

    def yci_on(self):
        return self.yci_season() and self.t % CYCLE < DAY_LEN and self.weather not in ("rain", "storm")

    def yci_spot(self, hops=0):
        """오늘 여치 자리 (뛴 횟수 hops 만큼 옮겨 간 곳)."""
        key = (self.day_no, hops)
        c = getattr(self, "_yci_cache", {})
        if key in c:
            return c[key]
        if hops == 0:
            pt = None
            for k in range(120):
                h = zlib.crc32(f"yci:{self.day_no}:{k}".encode())
                a = math.radians(h % 360)
                r = B["yci.near_camp"] + (h >> 9) % max(1, int(B["yci.far_camp"] - B["yci.near_camp"]))
                x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
                if self.cell(x, y) == MEADOW:
                    pt = (round(x, 1), round(y, 1))
                    break
            pt = pt or (round(CAMP[0] + B["yci.near_camp"], 1), round(CAMP[1], 1))
        else:
            x0, y0 = self.yci_spot(hops - 1)
            pt = (x0, y0)
            for k in range(12):
                h = zlib.crc32(f"yci:{self.day_no}:hop{hops}:{k}".encode())
                a = math.radians(h % 360)
                x, y = x0 + math.cos(a) * B["yci.hop"], y0 + math.sin(a) * B["yci.hop"]
                if self.cell(x, y) == MEADOW:
                    pt = (round(x, 1), round(y, 1))
                    break
        c[key] = pt
        self._yci_cache = c
        return pt

    def _yci_hops(self, p):
        h = getattr(p, "yci_hops", None)
        return h[1] if h and h[0] == self.day_no else 0

    def _yci_sneaking(self, p):
        mv = math.hypot(getattr(p, "mx", 0.0), getattr(p, "my", 0.0))
        return mv <= 0.01 or (not getattr(p, "run", False) and mv <= B["hunt.sneak_input"])

    def _step_yeochi(self, dt):
        self._yci_acc = getattr(self, "_yci_acc", 0.0) + dt
        if self._yci_acc < 1.0:
            return
        step, self._yci_acc = self._yci_acc, 0.0
        winter = self.season == "겨울"
        on = self.yci_on()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            if winter and p.inv.get(FULL):
                n = p.inv.pop(FULL)
                p.add(CAGE, n)
                p.say("여치집이 조용하다. 들여다보니 여치가 다리를 오그리고 누워 있다. 찬바람이 불더니... 가을 내내 머리맡에서 울어 주었는데.", "warn")
                continue
            if not on or getattr(p, "yci_day", None) == self.day_no:
                continue
            x, y = self.yci_spot(self._yci_hops(p))
            d = dist(x, y, p.x, p.y)
            if d > B["yci.near"]:
                p.yci_quiet = 0.0
                continue
            if self._yci_sneaking(p):
                still = math.hypot(getattr(p, "mx", 0.0), getattr(p, "my", 0.0)) <= 0.01
                p.yci_quiet = getattr(p, "yci_quiet", 0.0) + (step if still else 0.0)
            else:
                p.yci_hops = (self.day_no, self._yci_hops(p) + 1)
                p.yci_quiet = 0.0
                p.yci_spooked = getattr(p, "yci_spooked", 0) + 1
                p.say("찌르르... 뚝. 쿵쿵 걷는 소리에 여치가 울음을 그치고 풀숲 저쪽으로 폴짝 뛰었다. 살금살금 다가가자.", "warn")

    def _cmd_yci_catch(self, p, msg):
        if not self.yci_on():
            return p.say("여치는 늦여름·가을 낮 풀밭에서 운다.") or True
        if getattr(p, "yci_day", None) == self.day_no:
            return p.say("오늘은 여치를 잡았다. 내일 또 울겠지.") or True
        x, y = self.yci_spot(self._yci_hops(p))
        if dist(x, y, p.x, p.y) > B["yci.near"]:
            return p.say("찌르르 소리 나는 풀숲으로 살금살금 다가가자.") or True
        if getattr(p, "yci_quiet", 0.0) < B["yci.still"]:
            return p.say("아직이다. 숨죽이고 조금만 더 가만히...") or True
        if p.add(BUG, 1) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.yci_day = self.day_no
        p.yci_caught = getattr(p, "yci_caught", 0) + 1
        p.yci_quiet = 0.0
        p.say("두 손을 오므려 풀잎째 덮었다. 손안에서 바스락. 통통한 초록 여치다! 기다란 더듬이가 손가락을 간질인다.", "good")
        if p.yci_caught == 1:
            p.say("마른풀을 엮어 여치집을 만들면 머리맡에 두고 찌르르 소리를 들으며 잘 수 있다.")
            self.chr_add(f"{p.name}이(가) 풀밭에서 여치를 잡았다")
        return True

    def _cmd_yci_put(self, p, msg):
        if not p.has(BUG) or not p.has(CAGE):
            return p.say("여치와 여치집이 있어야 한다.") or True
        p.take(BUG, 1)
        p.take(CAGE, 1)
        p.add(FULL, 1)
        p.say("여치를 여치집에 살며시 넣고 호박꽃잎 하나를 넣어 주었다. 찌르르 찌르르. 오늘 밤은 외롭지 않겠다.", "good")
        return True

    def yci_rest(self, p):
        """sleep: 여치 든 여치집을 머리맡에."""
        if p.bot or not p.has(FULL) or self.season == "겨울":
            return 1.0
        if getattr(p, "yci_night_day", None) != self.day_no:
            p.yci_night_day = self.day_no
            p.yci_nights = getattr(p, "yci_nights", 0) + 1
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(p, B["yci.ease"])
        return B["yci.rest"]

    def yci_view(self, p):
        """[여치 x, y, 거리, 숨죽인 초, 잡을 수 있나] — 들리는 거리 안·오늘 안 잡았을 때만."""
        if p.bot or not self.yci_on() or getattr(p, "yci_day", None) == self.day_no:
            return None
        x, y = self.yci_spot(self._yci_hops(p))
        d = dist(x, y, p.x, p.y)
        if d > B["yci.hear"]:
            return None
        q = getattr(p, "yci_quiet", 0.0) if d <= B["yci.near"] else 0.0
        return [x, y, round(d, 1), int(q), 1 if d <= B["yci.near"] and q >= B["yci.still"] else 0]
