"""호반새 (칠백스물넷째 장 "호반새").

- 여름 맑은 아침(낮의 B["hbs.morning"] 안), 날마다 B["hbs.chance"] 확률로 숲 가장자리 나뭇가지에 새빨간 호반새가 앉아
  "쿄로로로—" 운다 (self._hbs = [날, x, y, 떠날 t]). 옛말에 호반새는 "물 달라" 운다: 그날은 B["hbs.lead_min"]~B["hbs.lead_max"]초 안에
  꼭 비가 온다 (dalmuri 의 _halo_force 를 함께 쓴다).
- B["hbs.hear"]m 안 바깥 사람에게 울음이 들린다 (알림).
- 바라보기 (hbs_look): B["hbs.see"]m 안에서 바라보면 부리까지 빨간 새를 본다 — 비 채비를 일러 주고, 처음 본 해엔 기쁨.
  B["hbs.shy"]m 보다 가까이 다가가면 놀라 숲속으로 날아가 버린다.
- 기록: hbs_heard, hbs_seen, hbs_flushed.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, DAY_LEN, FOREST, MEADOW, dist


class HobansaeSystem:
    COMMANDS = {"hbs_look": ("_cmd_hbs_look", True)}

    def _hbs_perch(self, day):
        for k in range(300):
            h = zlib.crc32(f"hbs:{day}:{k}".encode())
            a = math.radians(h % 360)
            r = 30 + (h >> 9) % 60
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW:
                continue
            if any(self.cell(x + dx, y + dy) == FOREST for dx in (-3, 0, 3) for dy in (-3, 0, 3)):
                return (round(x, 1), round(y, 1))
        return (round(CAMP[0] + 30, 1), round(CAMP[1] - 30, 1))

    def _hbs_on(self):
        h = getattr(self, "_hbs", None)
        return h if h and h[0] == self.day_no and self.t < h[3] else None

    def _step_hobansae(self, dt):
        if self.season != "여름" or getattr(self, "_hbs_day", None) == self.day_no:
            return
        if self.dark >= 0.15 or self.tod > DAY_LEN * B["hbs.morning"] or self.weather != "clear":
            return
        self._hbs_day = self.day_no
        if zlib.crc32(f"hbsday:{self.day_no}".encode()) % 1000 / 1000.0 >= B["hbs.chance"]:
            return
        x, y = self._hbs_perch(self.day_no)
        lead = B["hbs.lead_min"] + (zlib.crc32(f"hbslead:{self.day_no}".encode()) % 1000 / 1000.0) * max(0.0, B["hbs.lead_max"] - B["hbs.lead_min"])
        self._hbs = [self.day_no, x, y, self.t + lead]
        self._halo_force = "rain"
        self.weather_until = min(self.weather_until, self.t + lead)
        for p in self.people.values():
            if p.active and not p.bot and p.alive and dist(p.x, p.y, x, y) <= B["hbs.hear"] and not self.in_shelter(p.x, p.y):
                p.hbs_heard = getattr(p, "hbs_heard", 0) + 1
                p.out.append({"k": "weather", "m": "숲 가장자리에서 \"쿄로로로—\" 맑고 구슬픈 새 울음. 호반새다. 호반새가 \"물 달라\" 울면 비가 온다던데..."})

    def _cmd_hbs_look(self, p, msg):
        h = self._hbs_on()
        if not h:
            return p.say("새는 안 보인다.") or True
        d = dist(p.x, p.y, h[1], h[2])
        if d > B["hbs.see"]:
            return p.say("울음은 들리는데 잘 안 보인다. 조금 더 다가가자.") or True
        if d < B["hbs.shy"]:
            h[3] = self.t
            p.hbs_flushed = getattr(p, "hbs_flushed", 0) + 1
            return p.say("너무 다가갔다! 빨간 새가 푸드득 숲속으로 날아가 버렸다. 그래도 비는 오겠지.", "warn") or True
        first = getattr(p, "_hbs_seen_day", None) != self.day_no
        p._hbs_seen_day = self.day_no
        if first:
            p.hbs_seen = getattr(p, "hbs_seen", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["hbs.joy"])
        p.say("나뭇가지에 온몸이 불타는 듯 새빨간 새 — 커다란 부리까지 빨갛다. 호반새가 목을 빼고 \"쿄로로로—\" 운다. 비가 오기 전에 장작을 덮고, 물독을 내놓고, 다 익은 밭은 거두자.", "good")
        return True

    def hbs_view(self, p):
        """우는 호반새 [x, y] (들리는 거리 안)."""
        h = self._hbs_on()
        if p.bot or not h or dist(p.x, p.y, h[1], h[2]) > B["hbs.hear"]:
            return None
        return [h[1], h[2]]
