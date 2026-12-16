"""꾀꼬리 (육백여섯째 장 "꾀꼬리").

- 여름 아침(낮 앞 B["kko.morning"]), 비 오지 않는 날이면 마을 둘레 숲(불에서 B["kko.near"]~B["kko.far"]m 나무)
  어딘가에서 꾀꼬리가 운다. "꾀꼴 꾀꼴 꾀꼬르르." 꾀꼬리는 소리만 들리고 잎에 숨어 잘 안 보인다.
- 소리는 B["kko.hear"]m 안이면 들린다: 어느 쪽(여덟 방위)에서, 얼마나 크게(멀다·가깝다·바로 위) — 소리를 따라가 찾는다.
  꾀꼬리는 B["kko.hop"]초마다 곁(B["kko.hop_r"]m 안) 다른 나무로 옮겨 앉는다 (crc32 로 정해짐, 모두에게 같다).
- 꾀꼬리 찾기(kko_find, 앉은 나무 B["kko.find"]m 안, 하루 한 번): 노란 꾀꼬리를 본다 — 기쁨 B["kko.joy"]초,
  고향 생각 −B["kko.hyang"]. 처음이면 마을 이야기. 곁(B["kko.with"]m) 아는 이웃이 있으면 하루 한 번 정 +1.
- 기록: kko_day, kko_finds, kko_cheer_day.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, DAY_LEN, dist

DIRS = ("동", "남동", "남", "남서", "서", "북서", "북", "북동")
LOUD = ("멀리서", "가까이서", "바로 머리 위에서")


class KkoekkoriSystem:
    COMMANDS = {"kko_find": ("_cmd_kko_find", True)}

    def _kko_trees(self):
        c = getattr(self, "_kko_cache", None)
        if c is None:
            c = self._kko_cache = sorted(
                (r.id, r.x, r.y) for r in self.res.values()
                if r.kind == "tree" and B["kko.near"] <= dist(r.x, r.y, CAMP[0], CAMP[1]) <= B["kko.far"])
        return c

    def kko_on(self):
        return (self.season == "여름" and self.tod < DAY_LEN * B["kko.morning"]
                and self.weather not in ("rain", "storm") and bool(self._kko_trees()))

    def kko_spot(self):
        """오늘 이 때 꾀꼬리가 앉은 나무 (x, y)."""
        trees = self._kko_trees()
        k = int(self.tod // max(10.0, B["kko.hop"]))
        key = (self.day_no, k)
        memo = getattr(self, "_kko_memo", None)
        if memo and memo[0] == key:
            return memo[1]
        _, x, y = trees[zlib.crc32(f"kko:{self.day_no}".encode()) % len(trees)]
        for j in range(1, k + 1):
            near = [t for t in trees if 0 < dist(t[1], t[2], x, y) <= B["kko.hop_r"]]
            if near:
                _, x, y = near[zlib.crc32(f"kko:{self.day_no}:{j}".encode()) % len(near)]
        self._kko_memo = (key, (x, y))
        return x, y

    def kko_hear(self, p):
        """(방위, 크기 0~2, 거리) — 들리지 않으면 None."""
        if not self.kko_on():
            return None
        x, y = self.kko_spot()
        d = dist(x, y, p.x, p.y)
        if d > B["kko.hear"]:
            return None
        a = math.atan2(y - p.y, x - p.x)
        i = int(round(a / (math.pi / 4))) % 8
        loud = 2 if d <= B["kko.find"] else (1 if d <= B["kko.hear"] * 0.4 else 0)
        return DIRS[i], loud, d

    def _cmd_kko_find(self, p, msg):
        h = self.kko_hear(p)
        if h is None:
            return p.say("꾀꼬리 소리가 들리지 않는다. 여름 아침 숲 가에서 귀를 기울여 보자.") or True
        if getattr(p, "kko_day", None) == self.day_no:
            return p.say("오늘은 이미 꾀꼬리를 봤다.") or True
        if h[1] < 2:
            return p.say(f"꾀꼴 꾀꼴... {h[0]}쪽 {LOUD[h[1]]} 들린다. 더 가까이 가 보자.") or True
        p.kko_day = self.day_no
        p.kko_finds = getattr(p, "kko_finds", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["kko.joy"])
        self._hyang_add(p, -B["kko.hyang"])
        self._kko_cheer(p)
        p.say("찾았다! 잎 사이에 샛노란 꾀꼬리. 눈에 까만 띠, 붉은 부리. 꾀꼴 꾀꼬르르 — 목청을 한껏 뽑더니 휙 날아간다.", "good")
        if p.kko_finds == 1:
            self.chr_add(f"{p.name}이(가) 소리만 들리던 꾀꼬리를 숲에서 찾아냈다")
        return True

    def _kko_cheer(self, p):
        if getattr(p, "kko_cheer_day", None) == self.day_no:
            return
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["kko.with"]:
                p.kko_cheer_day = self.day_no
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say("어디, 어디? 우와, 진짜 노랗다! 꾀꼬리 같은 목소리가 저 소리구나.")
                return

    def kko_view(self, p):
        """[방위, 크기, 오늘 봄, 새 x, 새 y(가까울 때만, 아니면 null)] — 들릴 때만."""
        if p.bot:
            return None
        h = self.kko_hear(p)
        if h is None:
            return None
        seen = 1 if getattr(p, "kko_day", None) == self.day_no else 0
        x, y = self.kko_spot()
        close = h[2] <= B["kko.show"]
        return [h[0], h[1], seen, round(x, 1) if close else None, round(y, 1) if close else None]
