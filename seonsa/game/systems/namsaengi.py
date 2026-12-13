"""남생이 (육백서른여섯째 장 "남생이").

- 봄·여름 맑은 낮(해 뜬 뒤 낮의 B["nsg.from"]~B["nsg.to"] 몫)엔 남생이가 강가 바위에 올라 등딱지를 말린다.
  자리는 날마다 다르다 (nsg_spot: crc32 로 CAMP y±B["nsg.span"] 둑, 물가에서 1m 뭍 쪽).
- 살금살금 다가가기 (_step_namsaengi 1초):
  · B["nsg.alert"]m 안에서 뛰면(p.run) 퐁당! 물로 뛰어든다. 그날은 다시 안 올라온다 (nsg_gone, 모두에게).
  · 뛰지 않고 B["nsg.close"]m 안에 B["nsg.watch"]초 머무르면 가까이서 본다 (하루 한 번): 등딱지 나이테를 세어 몇 살인지 안다.
    기쁨 B["nsg.joy"]초. 처음이면 연대기.
- 남생이 놀이(옛 놀이 노래 "남생아 놀아라")처럼 곁(B["nsg.close"]+3m)의 아는 이웃은 같이 보고 웃는다 (정 +1).
- 기록: nsg_seen, nsg_spooked.
"""
import zlib

from ..config import B
from ..terrain import CAMP, DAY_LEN, CYCLE, WATER, dist, river_x, river_w


class NamsaengiSystem:
    COMMANDS = {}

    def nsg_spot(self, day=None):
        day = self.day_no if day is None else day
        h = zlib.crc32(f"nsg:{day}".encode())
        span = int(B["nsg.span"])
        y = CAMP[1] + (h % (2 * span + 1)) - span
        side = 1 if (h >> 13) & 1 else -1
        x = river_x(y) + side * (river_w(y) / 2 + 1.0)
        for k in range(6):
            if self.cell(x, y) != WATER:
                break
            x += side * 1.0
        return round(x, 1), round(float(y), 1), side

    def nsg_here(self):
        if self.season not in ("봄", "여름") or self.weather not in ("clear",) or getattr(self, "nsg_gone", None) == self.day_no:
            return False
        tod = self.t % CYCLE
        return DAY_LEN * B["nsg.from"] <= tod <= DAY_LEN * B["nsg.to"]

    def nsg_age(self):
        return 3 + zlib.crc32(f"nsga:{self.day_no // 24}".encode()) % 40

    def _step_namsaengi(self, dt):
        self._nsg_acc = getattr(self, "_nsg_acc", 0.0) + dt
        if self._nsg_acc < 1.0:
            return
        step, self._nsg_acc = self._nsg_acc, 0.0
        if not self.nsg_here():
            return
        x, y, _ = self.nsg_spot()
        for p in self.people.values():
            if not p.alive or not p.active:
                continue
            last = getattr(p, "_nsg_last", None)
            p._nsg_last = (p.x, p.y)
            d = dist(x, y, p.x, p.y)
            moved = last is not None and dist(last[0], last[1], p.x, p.y) > 0.3
            if d <= B["nsg.alert"] and p.run and moved:
                self.nsg_gone = self.day_no
                if not p.bot:
                    p.nsg_spooked = getattr(p, "nsg_spooked", 0) + 1
                    p.say("우당탕 뛰어가자 바위 위 남생이가 퐁당! 물속으로 사라졌다. 오늘은 안 나오겠다. 살금살금 걸었어야지.", "warn")
                return
            if p.bot:
                continue
            if d <= B["nsg.close"] and getattr(p, "nsg_day", None) != self.day_no:
                p.nsg_t = getattr(p, "nsg_t", 0.0) + step
                if p.nsg_t >= B["nsg.watch"]:
                    p.nsg_day = self.day_no
                    p.nsg_t = 0.0
                    p.nsg_seen = getattr(p, "nsg_seen", 0) + 1
                    p.joy = max(getattr(p, "joy", 0.0), B["nsg.joy"])
                    p.say(f"숨죽이고 다가갔다. 남생이가 목을 쭉 빼고 눈을 감은 채 볕을 쬔다. 등딱지 나이테를 세어 보니 {self.nsg_age()}살쯤. 나보다 형님이다.", "good")
                    if p.nsg_seen == 1:
                        self.chr_add(f"{p.name}이(가) 강가 바위의 남생이에게 살금살금 다가갔다")
                    for o in self.people.values():
                        if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                            continue
                        if dist(o.x, o.y, p.x, p.y) <= B["nsg.close"] + 3:
                            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                            o.say("남생아 놀아라~ 촐래촐래가 잘 논다~ (속삭이며)")
                            break
            else:
                p.nsg_t = 0.0

    def nsg_view(self, p):
        """[x, y, 쪽, 있나, 다가간 초, 필요한 초, 오늘 봤나] — 봄·여름 낮, B["nsg.show"]m 안 (못 봤으면 더 멀리서도)."""
        if p.bot or self.season not in ("봄", "여름"):
            return None
        tod = self.t % CYCLE
        if not (DAY_LEN * B["nsg.from"] <= tod <= DAY_LEN * B["nsg.to"]):
            return None
        x, y, side = self.nsg_spot()
        far = B["nsg.show"] * (3 if not getattr(p, "nsg_seen", 0) else 1)
        if dist(x, y, p.x, p.y) > far:
            return None
        return [x, y, side, 1 if self.nsg_here() else 0, round(getattr(p, "nsg_t", 0.0), 1), B["nsg.watch"],
                1 if getattr(p, "nsg_day", None) == self.day_no else 0]
