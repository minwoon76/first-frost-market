"""가재잡기 (오백아흔일곱째 장 "가재잡기").

- 여름·가을 낮, 강가 얕은 물(물에서 B["gjj.reach"]m 안)에서 돌을 들추면(gjj_lift) 밑에 숨은 가재가 있다.
  하루 B["gjj.tries"]번. 들출 때마다 B["gjj.find"] 확률로 가재가 있고, 있으면 B["gjj.grab"] 확률로 잡는다
  (놓치면 뒷걸음질로 쏙 달아난다). 가재가 있을 때 B["gjj.pinch"] 확률로 손가락을 물린다 (체력 -B["gjj.hurt"], 그래도 잡을 수 있다).
  해 볼수록 손이 빨라진다 (잡을 확률 + B["gjj.skill"]×잡은 수, 많아야 0.9).
- 곁(B["gjj.with"]m)에 아는 이웃이 있으면 같이 신이 나 하루 한 번 정 +1.
- 잡은 가재는 불에 구워 먹는다 (가재 구이, 통발 장의 레시피).
- 기록: gjj_day, gjj_n(오늘 들춘 수), gjj_caught, gjj_pinched, gjj_cheer_day.
"""
import zlib

from ..config import B
from ..terrain import dist


class GajaeSystem:
    COMMANDS = {"gjj_lift": ("_cmd_gjj_lift", True)}

    def _gjj_ok(self, p):
        return (self.season in ("여름", "가을") and self.dark < 0.5 and not self.river_frozen
                and self.near_river(p.x, p.y, B["gjj.reach"]))

    def gjj_left(self, p):
        if getattr(p, "gjj_day", None) != self.day_no:
            return int(B["gjj.tries"])
        return max(0, int(B["gjj.tries"]) - getattr(p, "gjj_n", 0))

    def _cmd_gjj_lift(self, p, msg):
        if not self.near_river(p.x, p.y, B["gjj.reach"]):
            return p.say("강가 얕은 물로 가서 돌을 들추자.") or True
        if self.season not in ("여름", "가을") or self.river_frozen:
            return p.say("물이 차서 가재가 깊이 숨었다. 여름·가을에 하자.") or True
        if self.dark >= 0.5:
            return p.say("어두워서 물속이 안 보인다.") or True
        if self.gjj_left(p) <= 0:
            return p.say("손이 퉁퉁 불었다. 오늘은 그만하자.") or True
        if getattr(p, "gjj_day", None) != self.day_no:
            p.gjj_day, p.gjj_n = self.day_no, 0
        p.gjj_n += 1
        h = zlib.crc32(f"gjj:{p.id}:{self.day_no}:{p.gjj_n}".encode())
        r1, r2, r3 = (h % 1000) / 1000.0, ((h >> 10) % 1000) / 1000.0, ((h >> 20) % 1000) / 1000.0
        p.out.append({"k": "fx", "fx": "bubble", "x": p.x, "y": p.y, "n": 6})
        self._gjj_cheer(p)
        if self.kgj_lift(p):   # 꺽지 둥지 (kkeokji.py)
            return True
        if r1 >= B["gjj.find"]:
            return p.say("돌을 살그머니 들췄다... 흙탕물만 피어오른다. 여긴 없다.") or True
        pinch = r3 < B["gjj.pinch"]
        if pinch:
            p.hp = max(1.0, p.hp - B["gjj.hurt"])
            p.gjj_pinched = getattr(p, "gjj_pinched", 0) + 1
        grab = min(0.9, B["gjj.grab"] + B["gjj.skill"] * getattr(p, "gjj_caught", 0))
        if r2 >= grab:
            return p.say(("앗 따가워! 집게에 손가락을 물렸다! " if pinch else "")
                         + "돌 밑에 시커먼 가재가! 잡으려는데 꼬리를 탁 치며 뒷걸음질로 쏙 달아났다. 다른 돌을 들춰 보자.", "warn") or True
        if not p.add("가재"):
            return p.say("가재를 잡았지만 가방이 꽉 찼다. 놓아주었다.", "warn") or True
        p.gjj_caught = getattr(p, "gjj_caught", 0) + 1
        p.out.append({"k": "got", "m": "+가재", "item": "가재"})
        p.say(("앗 따가워! 손가락을 물렸지만 놓치지 않았다! " if pinch else "")
              + "돌 밑에 숨은 가재를 등딱지 쪽으로 잽싸게 집어 올렸다. 잡았다! 집게를 버둥버둥." + (" 불에 구우면 빨갛게 익는다." if p.gjj_caught == 1 else ""), "good")
        if p.gjj_caught == 1:
            self.chr_add(f"{p.name}이(가) 강가에서 돌을 들춰 가재를 잡았다")
        return True

    def _gjj_cheer(self, p):
        if getattr(p, "gjj_cheer_day", None) == self.day_no:
            return
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["gjj.with"]:
                p.gjj_cheer_day = self.day_no
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say("어, 거기 큰 돌 밑! 저기도 있다!")
                return

    def gjj_view(self, p):
        """[남은 횟수, 오늘 들춘 수] — 여름·가을 낮 강가에서만."""
        if p.bot or not self._gjj_ok(p):
            return None
        return [self.gjj_left(p), getattr(p, "gjj_n", 0) if getattr(p, "gjj_day", None) == self.day_no else 0]
