"""원앙 (육백마흔한째 장 "원앙").

- 봄·가을·겨울 낮(폭우 아님), 마을 아래 강가 물가에 원앙 한 쌍이 나란히 떠 있다. 자리는 날마다 다르다
  (wng_spot: crc32 로 CAMP y+B["wng.from"]~+B["wng.to"], 강물 안쪽 1.5m, 구경 자리는 둑 뭍 쪽 2.5m).
- 구경하기 (wng_watch): 구경 자리 B["wng.r"]m 안, 하루 한 번.
  · 길동무(gildongmu.py)나 곁(B["wng.pair_r"]m)의 아는 이웃과 함께 보면 "원앙 같다": 이웃 정 +B["wng.bond"],
    둘 다 외로움 −B["wng.ease"], 기쁨 B["wng.joy"]초. 처음이면 연대기.
  · 혼자 보면 작은 기쁨(B["wng.joy"]/3초)과 "누군가와 같이 보면 좋겠다".
- 기록: wng_watches, wng_pairs.
"""
import zlib

from ..config import B
from ..terrain import CAMP, DAY_LEN, CYCLE, WATER, dist, river_x, river_w


class WonangSystem:
    COMMANDS = {"wng_watch": ("_cmd_wng_watch", True)}

    def wng_spot(self, day=None):
        """(오리 x, y, 구경 x, y)"""
        day = self.day_no if day is None else day
        h = zlib.crc32(f"wng:{day}".encode())
        span = max(1, int(B["wng.to"] - B["wng.from"]))
        y = CAMP[1] + B["wng.from"] + h % span
        side = 1 if (h >> 11) & 1 else -1
        edge = river_x(y) + side * (river_w(y) / 2)
        dx, sx = edge - side * 1.5, edge + side * 2.5
        for k in range(8):
            if self.cell(sx, y) != WATER:
                break
            sx += side * 1.0
        return round(dx, 1), round(float(y), 1), round(sx, 1), round(float(y), 1)

    def wng_here(self):
        if self.season not in ("봄", "가을", "겨울") or self.weather == "storm":
            return False
        return (self.t % CYCLE) < DAY_LEN

    def wng_mate(self, p):
        g = getattr(p, "gd", None)
        if g:
            o = self.people.get(g.get("bot"))
            if o and o.alive and dist(o.x, o.y, p.x, p.y) <= B["wng.pair_r"] + 4:
                return o
        best = None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["wng.pair_r"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _cmd_wng_watch(self, p, msg):
        if not self.wng_here():
            return p.say("원앙은 봄·가을·겨울 낮에 강가에 온다.") or True
        dx, dy, sx, sy = self.wng_spot()
        if dist(sx, sy, p.x, p.y) > B["wng.r"]:
            return p.say("강가 물가로 가까이 가 보자.") or True
        if getattr(p, "wng_day", None) == self.day_no:
            return p.say("오늘은 벌써 원앙을 봤다.") or True
        p.wng_day = self.day_no
        p.wng_watches = getattr(p, "wng_watches", 0) + 1
        o = self.wng_mate(p)
        if not o:
            p.joy = max(getattr(p, "joy", 0.0), B["wng.joy"] / 3)
            p.say("알록달록한 수컷과 수수한 암컷이 꼭 붙어 물살을 탄다. …누군가와 같이 보면 좋겠다.", "good")
            return True
        p.wng_pairs = getattr(p, "wng_pairs", 0) + 1
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["wng.bond"])
        p.joy = max(getattr(p, "joy", 0.0), B["wng.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["wng.ease"])
            self.lonely_ease(o, B["wng.ease"])
        o.say("둘이 떨어질 줄을 모르네. …우리도 저렇게 오래오래 이웃하자.")
        p.say(f"{o.name}와(과) 나란히 앉아 원앙 한 쌍을 보았다. 한 마리가 자맥질하면 다른 한 마리가 기다린다.", "good")
        if p.wng_pairs == 1:
            self.chr_add(f"{p.name}이(가) {o.name}와(과) 강가에서 원앙 한 쌍을 보았다")
        return True

    def wng_view(self, p):
        """[오리 x, y, 구경 x, y, 오늘 볼 수 있나, 함께 볼 이웃 이름|null] — B["wng.show"]m 안."""
        if p.bot or not self.wng_here():
            return None
        dx, dy, sx, sy = self.wng_spot()
        if dist(sx, sy, p.x, p.y) > B["wng.show"]:
            return None
        o = self.wng_mate(p)
        return [dx, dy, sx, sy, 0 if getattr(p, "wng_day", None) == self.day_no else 1, o.name if o else None]
