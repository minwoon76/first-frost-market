"""뱀장어 (육백스물여섯째 장 "뱀장어").

- 여름 비 오는 밤(어둠 B["bje.dark"] 넘게)이면 뱀장어가 강에서 나와 젖은 풀밭을 기어 웅덩이를 찾아간다.
  · 강에서 B["bje.r"]m 안 둠벙·연못(물 B["dbg.life"] 넘게)에 밤마다 crc32 < B["bje.chance"] 이면 장어가 든다
    (inv "장어", B["bje.max"]마리까지). 둠벙 건지기(dbg_scoop)를 하면 미꾸라지와 함께 뱀장어도 나온다.
  · 강가(B["bje.bank"]m 안) 밖에 서 있는 사람 곁으로 장어 한 마리가 꿈틀꿈틀 지나간다 (밤마다 crc32 < B["bje.see"], p.bje, 저장 안 함).
    장어 잡기(bje_grab): B["bje.reach"]m 안에서. 미끌미끌해 맨손이면 crc32 < B["bje.slip"] 로 빠져나간다.
    마른풀(짚)을 손에 감으면 안 미끄러진다 (마른풀 1을 쓴다).
- 뱀장어(food)는 날로 먹으면 피가 독하다. 장어구이(레시피 뱀장어 1, 불): 기운이 솟는다 (먹으면 bje_ate: 피로 −B["bje.rest"], 체력 +B["bje.heal"]).
- 기록: bje_caught, bje_slips, bje_pond, bje_eaten.
"""
import math
import zlib

from ..config import B
from ..terrain import dist, river_x, river_w

EEL = "뱀장어"
DISH = "장어구이"
GRIP = "마른풀"


class BaemjangeoSystem:
    COMMANDS = {"bje_grab": ("_cmd_bje_grab", True)}

    def bje_night(self):
        return self.season == "여름" and self.weather in ("rain", "storm") and self.dark >= B["bje.dark"]

    def _bje_bank(self, x, y):
        return abs(x - river_x(y)) - river_w(y) / 2

    def _step_baemjangeo(self, dt):
        self._bje_acc = getattr(self, "_bje_acc", 0.0) + dt
        if self._bje_acc < 2.0:
            return
        self._bje_acc = 0.0
        for p in self.people.values():
            e = getattr(p, "bje", None)
            if e and (self.t - e["t"] > B["bje.life"] or self.dark < 0.3):
                p.bje = None
            elif e:   # 강에서 멀어지는 쪽으로 꿈틀꿈틀
                side = 1 if e["x"] > river_x(e["y"]) else -1
                e["x"] += side * B["bje.speed"] * 2.0
        if not self.bje_night():
            return
        if getattr(self, "bje_last_night", None) != self.day_no:
            self.bje_last_night = self.day_no
            for s in self.structs.values():
                if s.kind not in ("둠벙", "연못") or s.inv.get("물", 0) < B["dbg.life"] or self._bje_bank(s.x, s.y) > B["bje.r"]:
                    continue
                if zlib.crc32(f"bje:{s.id}:{self.day_no}".encode()) % 1000 / 1000.0 >= B["bje.chance"]:
                    continue
                if s.inv.get("장어", 0) >= B["bje.max"]:
                    continue
                s.inv["장어"] = s.inv.get("장어", 0) + 1
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and not o.bot:
                    o.say(f"비 오는 밤, 풀밭을 기어 온 뱀장어가 내 {s.kind}에 들었다는 걸 아침에 알 수 있겠다.", "info")
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or getattr(p, "bje", None) or getattr(p, "bje_day", None) == self.day_no:
                continue
            if self.in_shelter(p.x, p.y) or (p.action and p.action.get("kind") == "sleep"):
                continue
            if self._bje_bank(p.x, p.y) > B["bje.bank"]:
                continue
            p.bje_day = self.day_no
            if zlib.crc32(f"bjep:{p.id}:{self.day_no}".encode()) % 1000 / 1000.0 >= B["bje.see"]:
                continue
            side = 1 if p.x > river_x(p.y) else -1
            p.bje = {"x": p.x - side * 3.0, "y": p.y + 1.0, "t": self.t}
            p.say("발치 젖은 풀 사이로 시커먼 게 꿈틀꿈틀 기어간다. 뱀...? 아니, 뱀장어다! 비 오는 밤엔 장어가 뭍으로 나온다더니.", "info")

    def _cmd_bje_grab(self, p, msg):
        e = getattr(p, "bje", None)
        if not e:
            return p.say("잡을 장어가 없다. 비 오는 여름밤 강가에 나와 보자.") or True
        if dist(e["x"], e["y"], p.x, p.y) > B["bje.reach"]:
            return p.say("장어 곁으로 다가가자.") or True
        grip = p.has(GRIP)
        n = getattr(p, "bje_slips", 0) + getattr(p, "bje_caught", 0)
        if not grip and zlib.crc32(f"bjeg:{p.id}:{self.day_no}:{n}".encode()) % 1000 / 1000.0 < B["bje.slip"]:
            p.bje_slips = getattr(p, "bje_slips", 0) + 1
            p.bje = None
            p.say("덥석 잡았는데... 미끌! 장어가 손아귀를 빠져나가 풀숲으로 사라졌다. 마른풀을 손에 감고 잡을걸.", "warn")
            return True
        if p.add(EEL, 1) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        if grip:
            p.take(GRIP, 1)
        p.bje = None
        p.bje_caught = getattr(p, "bje_caught", 0) + 1
        p.out.append({"k": "got", "m": f"+{EEL}", "item": EEL})
        p.say(("마른풀을 손에 감고 " if grip else "") + "장어 목덜미를 꽉 움켜쥐었다! 팔뚝만 한 뱀장어가 꿈틀거린다. 구우면 기운이 솟겠다.", "good")
        if p.bje_caught == 1:
            self.chr_add(f"{p.name}이(가) 비 오는 밤 뭍에 나온 뱀장어를 맨손으로 잡았다")
        return True

    def bje_scoop(self, p, s):
        """dumbeong: 둠벙을 건지면 든 장어도 나온다."""
        n = int(s.inv.get("장어", 0))
        if n <= 0:
            return 0
        got = p.add(EEL, n)
        if got > 0:
            s.inv["장어"] = n - got
            p.bje_pond = getattr(p, "bje_pond", 0) + got
            p.say(f"소쿠리 바닥에 굵은 뱀장어가 {got}마리나 꿈틀댄다! 비 오는 밤에 강에서 기어 왔나 보다.", "good")
            self.structs_changed = True
        return got

    def bje_ate(self, p, item):
        """items: 장어구이를 먹었다."""
        if item != DISH:
            return
        p.bje_eaten = getattr(p, "bje_eaten", 0) + 1
        self._mom_set(p, getattr(p, "fatigue", 0.0) - B["bje.rest"])
        p.hp = min(100.0, p.hp + B["bje.heal"])
        p.say("기름진 장어구이 한 토막에 온몸에 기운이 뻗친다. 여름 보양식이 따로 없다!", "good")

    def bje_view(self, p):
        """[x, y, 잡을 수 있음] — 곁에 기어 가는 장어가 있을 때."""
        e = getattr(p, "bje", None)
        if p.bot or not e:
            return None
        return [round(e["x"], 1), round(e["y"], 1), 1 if dist(e["x"], e["y"], p.x, p.y) <= B["bje.reach"] else 0]
