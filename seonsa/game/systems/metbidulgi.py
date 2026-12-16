"""멧비둘기 (칠백셋째 장 "멧비둘기").

- 봄·가을·겨울 낮, 마을 둘레 풀밭에 멧비둘기 한 쌍이 내려와 낟알을 쪼는다 (mbd_spot, 날마다 자리가 바뀐다). 둘은 늘 붙어 다닌다.
- 모이 주기 (mbd_feed, B["mbd.r"]m 안, 조·콩·보리·쌀·메밀 하나, 하루 한 번): 한 쌍이 나를 믿게 된다 (mbd_feeds).
  B["mbd.trust"]번 넘게 준 사람이 있으면, 봄에 그 사람 집 곁 나무에 둥지를 튼다 (w.mbd_nest = 주인 id, 저장).
  둥지가 있으면 아침마다 집 곁(B["mbd.home_r"]m)에서 "구구 구구" 소리에 깬다: 기쁨 (mbd_mornings).
- 사냥 (mbd_hunt, 돌팔매나 활, B["mbd.shot_r"]m 안): B["mbd.hit"] 확률로 한 마리를 잡는다 → "멧비둘기" (구워 먹는다).
  남은 한 마리는 B["mbd.mourn"]일 동안 혼자 울며 떠돈다 (w.mbd_widow = 그날까지, 저장). 그 울음이 귀에 맴돌아
  잡은 사람은 사흘 동안 외로움이 B["mbd.guilt"]배로 쌓인다 (oeroum → mbd_lonely). 둥지도 떠난다.
- 기록: mbd_feeds, mbd_mornings, mbd_hunts.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, CYCLE, DAY_LEN, GRAVEL, MEADOW, WRECK, dist, in_wreck, river_w, river_x

GRAINS = ("조", "콩", "보리", "쌀", "메밀")
WEAPONS = ("활", "돌팔매")
MEAT = "멧비둘기"


class MetbidulgiSystem:
    COMMANDS = {"mbd_feed": ("_cmd_mbd_feed", True), "mbd_hunt": ("_cmd_mbd_hunt", True)}

    def init_metbidulgi(self):
        if not hasattr(self, "mbd_widow"):
            self.mbd_widow = -1   # 이날까지 짝 잃은 한 마리
        if not hasattr(self, "mbd_nest"):
            self.mbd_nest = None   # 둥지 튼 집 주인 id
        self._mbd_acc = 0.0

    def mbd_here(self):
        if self.season == "여름" or self.dark > 0.3 or self.t % CYCLE > DAY_LEN or self.weather in ("rain", "storm"):
            return False
        return True

    def mbd_spot(self):
        c = getattr(self, "_mbd_cache", None)
        if c and c[0] == self.day_no:
            return c[1]
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        spot = None
        for k in range(200):
            h = zlib.crc32(f"mbd:{self.day_no}:{k}".encode())
            a = math.radians(h % 360)
            r = B["mbd.near"] + (h >> 9) % 30
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) not in (MEADOW, GRAVEL) or in_wreck(x, y) or dist(x, y, WRECK[0], WRECK[1]) < 25 or self.in_shelter(x, y):
                continue
            if (x - river_x(y)) * side <= river_w(y) / 2 + 4:
                continue
            spot = (round(x, 1), round(y, 1))
            break
        spot = spot or (round(CAMP[0] + B["mbd.near"], 1), round(CAMP[1] + 5, 1))
        self._mbd_cache = (self.day_no, spot)
        return spot

    def mbd_alone(self):
        return self.day_no <= self.mbd_widow

    def _cmd_mbd_feed(self, p, msg):
        if not self.mbd_here():
            return p.say("멧비둘기가 안 보인다.") or True
        x, y = self.mbd_spot()
        if dist(x, y, p.x, p.y) > B["mbd.r"]:
            return p.say("멧비둘기 곁으로 살금살금 가자.") or True
        if self.mbd_alone():
            return p.say("짝 잃은 멧비둘기는 모이도 쪼지 않고 구구… 울기만 한다.") or True
        if getattr(p, "mbd_feed_day", None) == self.day_no:
            return p.say("오늘은 모이를 넉넉히 뿌렸다.") or True
        g = next((k for k in GRAINS if p.inv.get(k)), None)
        if g is None:
            return p.say("뿌려 줄 낟알(조·콩·보리·쌀·메밀)이 없다.") or True
        p.take(g)
        p.mbd_feed_day = self.day_no
        p.mbd_feeds = getattr(p, "mbd_feeds", 0) + 1
        msg2 = ""
        if p.mbd_feeds >= int(B["mbd.trust"]) and self.mbd_nest is None and self._mbd_home(p) is not None:
            msg2 = " 둘이 내 집 쪽을 한참 바라본다. 봄이 오면 집 곁에 둥지를 틀지도 모르겠다."
        p.say(f"{g} 한 줌을 흩뿌렸다. 멧비둘기 한 쌍이 고개를 까딱까딱, 나란히 쪼아 먹는다. 구구 구구.{msg2}", "good")
        return True

    def _mbd_home(self, p):
        best = None
        for s in self.structs.values():
            if s.owner == p.id and self._mbd_role(s) == "shelter":
                d = dist(s.x, s.y, CAMP[0], CAMP[1])
                if best is None or d < best[0]:
                    best = (d, s)
        return best[1] if best else None

    @staticmethod
    def _mbd_role(s):
        from .village import struct_role
        return struct_role(s.kind)

    def _cmd_mbd_hunt(self, p, msg):
        if not self.mbd_here():
            return p.say("멧비둘기가 안 보인다.") or True
        x, y = self.mbd_spot()
        if dist(x, y, p.x, p.y) > B["mbd.shot_r"]:
            return p.say("너무 멀다.") or True
        w = next((k for k in WEAPONS if p.inv.get(k)), None)
        if w is None:
            return p.say("맨손으론 못 잡는다. 활이나 돌팔매가 있어야 한다.") or True
        if self.mbd_alone():
            return p.say("혼자 남은 멧비둘기다. 차마 겨누지 못하겠다.") or True
        p.mbd_hunts = getattr(p, "mbd_hunts", 0) + 1
        if self.rng.random() >= B["mbd.hit"]:
            p.say(f"{w}을(를) 날렸지만 빗나갔다. 한 쌍이 푸드득 날아올랐다가 저만치 다시 내려앉는다.", "info")
            return True
        if p.add(MEAT, 1) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        self.mbd_widow = self.day_no + int(B["mbd.mourn"])
        if self.mbd_nest is not None:
            self.mbd_nest = None
        p.mbd_guilt_until = self.t + CYCLE * 3
        p.out.append({"k": "got", "m": "+멧비둘기", "item": MEAT})
        p.say("한 마리가 툭 떨어졌다. 남은 한 마리가 곁을 떠나지 못하고 맴돈다. 구우… 구우… 그 소리가 가슴에 박힌다.", "warn")
        for o in self.people.values():
            if o is not p and not o.bot and o.present and dist(o.x, o.y, x, y) < 60:
                o.out.append({"k": "info", "m": "어디선가 짝 잃은 멧비둘기 울음이 구슬프게 들린다. 구우… 구우…"})
        return True

    def mbd_lonely(self, p):
        """oeroum.py: 짝 잃은 비둘기 울음이 귀에 맴돈다."""
        return B["mbd.guilt"] if self.t < getattr(p, "mbd_guilt_until", 0.0) else 1.0

    def _step_metbidulgi(self, dt):
        self._mbd_acc += dt
        if self._mbd_acc < 3.0:
            return
        self._mbd_acc = 0.0
        if self.season == "봄" and self.mbd_nest is None and not self.mbd_alone():   # 봄: 가장 믿는 사람 집 곁에 둥지
            best = None
            for p in self.people.values():
                if not p.bot and getattr(p, "mbd_feeds", 0) >= int(B["mbd.trust"]) and self._mbd_home(p) is not None:
                    if best is None or p.mbd_feeds > best.mbd_feeds:
                        best = p
            if best is not None:
                self.mbd_nest = best.id
                if best.present:
                    best.out.append({"k": "good", "m": "집 곁 나무에 멧비둘기 한 쌍이 나뭇가지를 물어 나른다. 둥지를 트나 보다!"})
        if self.mbd_nest is None or self.dark > 0.3:
            return
        if self.t % CYCLE > DAY_LEN * B["mbd.dawn"]:
            return
        p = self.people.get(self.mbd_nest)
        if p is None or p.bot or not p.present or getattr(p, "mbd_morning_day", None) == self.day_no:
            return
        h = self._mbd_home(p)
        if h is None:
            self.mbd_nest = None
            return
        if dist(h.x, h.y, p.x, p.y) > B["mbd.home_r"]:
            return
        p.mbd_morning_day = self.day_no
        p.mbd_mornings = getattr(p, "mbd_mornings", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["mbd.joy"])
        p.out.append({"k": "good", "m": "구구 구구— 집 곁 멧비둘기 소리에 아침이 열린다. 오늘도 둘이 나란히 앉아 있다."})

    def mbd_view(self, p):
        """[x, y, 혼자인가, 오늘 줬나, 믿음(준 수), 둥지 [x, y] 또는 None] — B["mbd.show"]m 안."""
        if p.bot:
            return None
        nest = None
        if self.mbd_nest is not None:
            o = self.people.get(self.mbd_nest)
            h = self._mbd_home(o) if o is not None else None
            if h is not None and dist(h.x, h.y, p.x, p.y) <= B["mbd.show"]:
                nest = [round(h.x + 2.5, 1), round(h.y - 1.5, 1)]
        if not self.mbd_here():
            return [None, None, 0, 0, getattr(p, "mbd_feeds", 0), nest] if nest else None
        x, y = self.mbd_spot()
        if dist(x, y, p.x, p.y) > B["mbd.show"]:
            return [None, None, 0, 0, getattr(p, "mbd_feeds", 0), nest] if nest else None
        return [x, y, 1 if self.mbd_alone() else 0, 1 if getattr(p, "mbd_feed_day", None) == self.day_no else 0, getattr(p, "mbd_feeds", 0), nest]
