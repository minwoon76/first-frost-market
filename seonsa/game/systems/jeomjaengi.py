"""점쟁이 (팔백마흔여섯째 장 "점쟁이").

- B["jjg.every"]일마다(day_no % every == 2) 낮, 지팡이 짚은 **점쟁이**가 사람 가까운 불가(없으면 곁)에 자리를 편다 (w.jjg, 저장 안 함).
- 점 보기(jjg_read, 조가비 B["jjg.price"], 찾아올 때마다 한 사람 한 번): 엽전 대신 조가비를 던지고 세 가지를 짚는다. 다 맞는 말이다.
  1. 내일 하늘 — 첨성대처럼 내일 징조(불볕더위·꽃샘·한파·황사·안개)를 미리 굴려(omen_roll) 맞힌다. 없으면 "무탈".
  2. 범 조심 — 내 집(없으면 나)에서 가장 가까운 범이 있는 쪽과 거리(B["jjg.tiger_r"]m 안). 없으면 "범 기운이 멀다".
  3. 오늘 길한 쪽 — 동서남북 하나. 오늘 그쪽(집에서 본 방향)에서 채집하면 B["jjg.luck"] 확률로 하나 더 (gathering → jjg_extra).
- 기록: jjg_reads, jjg_luck_n.
"""
import math
import random

from ..config import B, RESOURCES
from ..terrain import dist
from .village import struct_role

MONEY = "조가비"
DIRS = ("동", "남", "서", "북")


def _quad(dx, dy):
    a = math.atan2(dy, dx)   # y 아래가 남
    k = int(((a + math.pi / 4) % (2 * math.pi)) // (math.pi / 2))
    return DIRS[k]


def _dir8(dx, dy):
    ns = "남" if dy > 0 else "북"
    ew = "동" if dx > 0 else "서"
    if abs(dx) > 2.5 * abs(dy):
        return ew + "쪽"
    if abs(dy) > 2.5 * abs(dx):
        return ns + "쪽"
    return ns + ew + "쪽"


class JeomjaengiSystem:
    COMMANDS = {"jjg_read": ("_cmd_jjg_read", True)}

    def _jjg_rng(self):
        r = getattr(self, "_jjg_r", None)
        if r is None:
            r = self._jjg_r = random.Random(846)
        return r

    def jjg_day(self):
        return self.day_no % max(1, int(B["jjg.every"])) == 2 and self.dark < 0.4

    def _jjg_home(self, p):
        best = None
        for s in self.structs.values():
            if s.owner == p.id and struct_role(s.kind) == "shelter":
                d = dist(s.x, s.y, p.x, p.y)
                if best is None or d < best[0]:
                    best = (d, s)
        return best[1] if best else None

    def _jjg_omen(self):
        n = int(B["time.season_days"])
        tomorrow = self.day_no + 1
        ts = ("여름", "가을", "겨울", "봄")[((tomorrow - 1) // n) % 4]
        if ts == "여름" and self.omen_roll("heat", B["heat.chance"], tomorrow):
            return "내일은 불볕이 내리쬐겠소. 물 챙기고 한낮엔 그늘로."
        if ts == "봄" and (tomorrow - 1) % n + 1 <= B["ggot.days"] and self.omen_roll("ggot", B["ggot.chance"], tomorrow):
            return "내일 꽃샘추위가 닥치겠소. 어린 싹을 덮어 두시오."
        if ts == "겨울" and self.omen_roll("hanpa", B["hanpa.chance"], tomorrow):
            return "내일 한파가 몰려오겠소. 땔감을 넉넉히."
        if ts == "봄" and self.omen_roll("hwangsa", B["hwangsa.chance"], tomorrow):
            return "내일 누런 흙바람이 불겠소. 입을 가리시오."
        if ts in ("봄", "가을") and self.omen_roll("fog", B["fog.chance"], tomorrow):
            return "내일 아침 안개가 짙겠소. 길 잃지 마시오."
        return "내일 하늘은 무탈하겠소."

    def _jjg_tiger(self, p):
        h = self._jjg_home(p)
        cx, cy = (h.x, h.y) if h else (p.x, p.y)
        best = None
        for tg in self.tigers.values():
            d = dist(tg.x, tg.y, cx, cy)
            if d <= B["jjg.tiger_r"] and (best is None or d < best[0]):
                best = (d, tg)
        if not best:
            return "범 기운은 멀리 있소."
        d, tg = best
        return f"{'집에서 ' if h else ''}{_dir8(tg.x - cx, tg.y - cy)} {int(d // 10) * 10}걸음 남짓에 범 기운이 서렸소. 그쪽은 밤길을 삼가시오."

    def jjg_extra(self, p, r):
        """gathering 이 자원을 딴 뒤: 오늘 길한 쪽이면 하나 더."""
        luck = getattr(p, "jjg_luck", None)
        if not luck or luck[1] != self.day_no or p.bot:
            return False
        h = self._jjg_home(p)
        cx, cy = (h.x, h.y) if h else (luck[2], luck[3])
        if dist(r.x, r.y, cx, cy) < 8.0 or _quad(r.x - cx, r.y - cy) != luck[0]:
            return False
        if self._jjg_rng().random() >= B["jjg.luck"]:
            return False
        item = (RESOURCES.get(r.kind) or {}).get("item")
        if not item or p.add(item, 1) <= 0:
            return False
        p.jjg_luck_n = getattr(p, "jjg_luck_n", 0) + 1
        p.out.append({"k": "got", "m": f"+{item} 1 (길한 쪽)", "item": item})
        return True

    def _cmd_jjg_read(self, p, msg):
        g = getattr(self, "jjg", None)
        if not g or g["day"] != self.day_no or not self.jjg_day():
            return p.say("점쟁이는 오늘 오지 않았다.") or True
        if dist(g["x"], g["y"], p.x, p.y) > B["jjg.r"]:
            return p.say("점쟁이 곁으로 가자.") or True
        if p.id in g["read"]:
            return p.say("\"한 번 본 점을 또 보면 복이 달아나오.\"") or True
        price = int(B["jjg.price"])
        if p.inv.get(MONEY, 0) < price:
            return p.say(f"복채가 모자란다 (조가비 {price}).") or True
        p.take(MONEY, price)
        g["read"].append(p.id)
        p.jjg_reads = getattr(p, "jjg_reads", 0) + 1
        lucky = self._jjg_rng().choice(DIRS)
        p.jjg_luck = [lucky, self.day_no, round(p.x, 1), round(p.y, 1)]
        p.say(f"점쟁이가 조가비 {price}개를 자리에 촤르르 던지더니 한참 더듬는다. \"흠… {self._jjg_omen()} 그리고 {self._jjg_tiger(p)} "
              f"오늘은 {'집에서 ' if self._jjg_home(p) else ''}{lucky}쪽이 길하오. 그쪽에서 손을 놀리면 하나 얻을 걸 둘 얻으리다.\"", "good")
        return True

    def _step_jeomjaengi(self, dt):
        self._jjg_acc = getattr(self, "_jjg_acc", 0.0) + dt
        if self._jjg_acc < 5.0:
            return
        self._jjg_acc = 0.0
        if not self.jjg_day():
            self.jjg = None
            return
        g = getattr(self, "jjg", None)
        if g and g["day"] == self.day_no:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "waiting_train", False):
                continue
            best = None
            for f in self.fires.values():
                if f.lit:
                    d = dist(f.x, f.y, p.x, p.y)
                    if d <= 80 and (best is None or d < best[0]):
                        best = (d, f)
            x, y = (best[1].x + 0.6, best[1].y - 2.4) if best else (p.x - 3.0, p.y - 1.0)
            self.jjg = {"x": x, "y": y, "day": self.day_no, "read": []}
            self.broadcast("\"신수 보시오, 신수! 내일 하늘도, 범 기운도, 길한 쪽도 짚어 드리오.\" 지팡이 짚은 점쟁이가 불가에 자리를 편다.", "info", x, y, 120)
            return

    def jjg_view(self, p):
        """[x, y, 곁인가, 오늘 봤나, 복채, 오늘 길한 쪽 또는 None]"""
        if p is None or p.bot:
            return None
        luck = getattr(p, "jjg_luck", None)
        lk = luck[0] if luck and luck[1] == self.day_no else None
        g = getattr(self, "jjg", None)
        if not g or g["day"] != self.day_no or not self.jjg_day() or dist(g["x"], g["y"], p.x, p.y) > 300:
            return [None, None, 0, 1, 0, lk] if lk else None
        return [round(g["x"], 1), round(g["y"], 1), 1 if dist(g["x"], g["y"], p.x, p.y) <= B["jjg.r"] else 0,
                1 if p.id in g["read"] else 0, int(B["jjg.price"]), lk]
