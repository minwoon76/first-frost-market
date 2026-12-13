"""여우비 (오백여든둘째 장 "여우비").

- 몇 날에 한 번(B["yb.every"]날마다 하루꼴, crc32 로 정함) 맑은 낮(겨울 아님)에 잠깐 해가 쨍한 채 빗방울이 반짝이며 떨어진다.
  하루 낮 길이의 B["yb.len"]만큼. "해 뜬 날 비 오면 여우가 시집간다"는 옛말대로, 그동안 마을 둘레(불에서 B["yb.far"]m 남짓)를
  여우 다섯 마리가 줄지어 지나간다 (가운데 셋째가 붉은 너울을 쓴 새색시). 날씨는 그대로 맑음이다 (눈에만 보이는 비).
- 여우 시집가는 것 구경하기 (yb_watch, 맨 앞 여우에서 B["yb.r"]m 안, 여우비마다 한 번):
  가만히 숨죽여 본다. 기쁨 B["yb.joy"]초, 향수 -B["yb.hyang"]. 곁(B["yb.mate"]m)의 아는 주민은 "여우 시집가네!" 하고 정 +1.
  처음 보면 마을 이야기에 남는다.
- 기록: yb_told, yb_day, yb_watches.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, DAY_LEN, WATER, dist


class YeoubiSystem:
    COMMANDS = {"yb_watch": ("_cmd_yb_watch", True)}

    def _yb_h(self):
        return zlib.crc32(f"yb:{self.day_no}".encode())

    def yb_window(self):
        """오늘 여우비 (시작, 끝) — 없으면 None."""
        h = self._yb_h()
        if h % max(1, int(B["yb.every"])) != 0 or self.season == "겨울":
            return None
        start = DAY_LEN * (0.25 + ((h >> 8) % 40) / 100.0)
        return start, start + DAY_LEN * B["yb.len"]

    def yb_on(self):
        win = self.yb_window()
        return bool(win and win[0] <= self.tod <= win[1] and self.weather == "clear" and self.dark < 0.3)

    def yb_path(self):
        """오늘 여우 행렬의 (시작 x, y, 끝 x, y) — 물이 아닌 곳으로."""
        h = self._yb_h()
        a0 = math.radians((h >> 16) % 360)
        far, half = B["yb.far"], 15.0
        for k in range(12):
            a = a0 + k * math.pi / 6
            cx, cy = CAMP[0] + math.cos(a) * far, CAMP[1] + math.sin(a) * far
            tx, ty = -math.sin(a), math.cos(a)   # 마을을 둘러 비스듬히 지나간다
            x0, y0, x1, y1 = cx - tx * half, cy - ty * half, cx + tx * half, cy + ty * half
            if all(self.cell(x0 + (x1 - x0) * f, y0 + (y1 - y0) * f) != WATER for f in (0, 0.25, 0.5, 0.75, 1)):
                return round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)
        return round(x0, 1), round(y0, 1), round(x1, 1), round(y1, 1)

    def yb_front(self):
        win = self.yb_window()
        x0, y0, x1, y1 = self.yb_path()
        f = 0.0 if not win else max(0.0, min(1.0, (self.tod - win[0]) / max(1.0, win[1] - win[0])))
        return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f, f

    def _cmd_yb_watch(self, p, msg):
        if not self.yb_on():
            return p.say("지금은 여우비가 오지 않는다. 해 뜬 날 비가 올 때 여우가 시집간다.") or True
        if getattr(p, "yb_day", None) == self.day_no:
            return p.say("행렬은 이미 실컷 봤다. 더 따라가면 여우들이 놀란다.") or True
        fx, fy, _ = self.yb_front()
        if dist(fx, fy, p.x, p.y) > B["yb.r"]:
            return p.say("여우 행렬이 너무 멀다. 살금살금 다가가자.") or True
        p.yb_day = self.day_no
        p.yb_watches = getattr(p, "yb_watches", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["yb.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["yb.hyang"])
        mates = [o for o in self.people.values() if o is not p and o.alive and o.active and o.bot and o.id in p.known
                 and dist(o.x, o.y, p.x, p.y) <= B["yb.mate"]]
        for o in mates:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        lines = ["반짝이는 빗방울 사이로 여우 다섯 마리가 줄지어 지나간다. 가운데 여우는 붉은 너울을 썼다. 숨을 죽이고 지켜봤다."]
        if mates:
            lines.append(f"{', '.join(o.name for o in mates[:3])}이(가) 소곤거린다. \"여우 시집가네! 오늘 좋은 일 있겠다.\"")
        lines.append("새색시 여우가 한 번 뒤돌아보더니 풀숲으로 사라졌다. 비가 그치고 햇살만 남았다.")
        if p.yb_watches == 1:
            self.chr_add(f"{p.name}이(가) 여우비 오는 날 여우 시집가는 것을 보았다")
        p.say(" ".join(lines), "good")
        return True

    def _step_yeoubi(self, dt):
        self._yb_acc = getattr(self, "_yb_acc", 0.0) + dt
        if self._yb_acc < 5.0:
            return
        self._yb_acc = 0.0
        if not self.yb_on():
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "yb_told", None) == self.day_no:
                continue
            p.yb_told = self.day_no
            p.say("해가 쨍한데 빗방울이 반짝반짝 떨어진다. 여우비다! 해 뜬 날 비 오면 여우가 시집간다던데...", "info")

    def yb_wx(self):
        """모두에게 (wx): [시작 x, y, 끝 x, y, 지나간 몫] 여우비 동안만."""
        if not self.yb_on():
            return None
        x0, y0, x1, y1 = self.yb_path()
        return [x0, y0, x1, y1, round(self.yb_front()[2], 3)]

    def yb_view(self, p):
        """[맨 앞 x, y, 오늘 아직 안 봤나, 볼 수 있는 거리인가]."""
        if p.bot or not self.yb_on():
            return None
        fx, fy, _ = self.yb_front()
        can = getattr(p, "yb_day", None) != self.day_no
        return [round(fx, 1), round(fy, 1), 1 if can else 0, 1 if can and dist(fx, fy, p.x, p.y) <= B["yb.r"] else 0]
