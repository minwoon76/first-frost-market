"""따오기 (칠백째 장 "따오기").

- 가을·겨울 맑은 아침(해 뜬 뒤 하루의 B["tog.morning"] 동안), B["tog.pct"]% 날에 강가 얕은 여울 한 곳(tog_spot, 날마다 다른 자리)에
  따오기가 내려앉으려 한다. 보일 듯 보일 듯 보이지 않는 새 — 사람이 움직이면 내려오지 않는다.
- 그 자리에서 B["tog.near"]m 안에 B["tog.still"]초 꼼짝 않고 있으면 (B["tog.shy"]m 보다는 떨어져서) 따오기가 내려앉아
  B["tog.stay"]초 동안 여울을 뒤진다.
- 앉아 있는 동안 B["tog.shy"]m 안에서 누가 움직이면 "따옥 따옥" 소리치며 날아가고 그날은 다시 오지 않는다 (tog_scared).
- 지켜보기 (tog_watch, 앉은 동안 B["tog.near"]m 안, 하루 한 번): 분홍빛 날개, 붉은 얼굴. 기쁨, 고향 그리움·외로움이 조금 풀린다
  ("내 어머니 가신 나라 해 돋는 나라"). B["tog.feather"] 확률로 떨어뜨린 깃 하나 → "따오기 깃".
- 기록: tog_seen, tog_scared, tog_feathers.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, CYCLE, DAY_LEN, GRAVEL, MEADOW, dist, river_w, river_x

FEATHER = "따오기 깃"


class TtaogiSystem:
    COMMANDS = {"tog_watch": ("_cmd_tog_watch", True)}

    def init_ttaogi(self):
        self._tog_acc = 0.0
        self._tog_pos = {}   # pid -> (x, y, 멈춘 때부터)
        self._tog_land = None   # [day, until]
        self._tog_gone = -1

    def tog_window(self):
        if self.season not in ("가을", "겨울") or self.weather in ("rain", "storm") or self.dark > 0.3:
            return False
        if self.t % CYCLE > DAY_LEN * B["tog.morning"]:
            return False
        return zlib.crc32(f"tog:{self.day_no}".encode()) % 100 < B["tog.pct"]

    def tog_spot(self):
        c = getattr(self, "_tog_cache", None)
        if c and c[0] == self.day_no:
            return c[1], c[2]
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        spot = wait = None
        for k in range(200):
            h = zlib.crc32(f"togs:{self.day_no}:{k}".encode())
            y = CAMP[1] + (h % 300) - 150
            x = river_x(y) + side * (river_w(y) / 2 + 1.5)
            if self.cell(x, y) not in (GRAVEL, MEADOW):
                continue
            wx, wy = x + side * 14, y
            if self.cell(wx, wy) not in (GRAVEL, MEADOW) or self.in_shelter(wx, wy):
                continue
            spot, wait = (round(x, 1), round(y, 1)), (round(wx, 1), round(wy, 1))
            break
        if spot is None:
            y = CAMP[1]
            spot = (round(river_x(y) + side * (river_w(y) / 2 + 1.5), 1), round(y, 1))
            wait = (round(spot[0] + side * 14, 1), spot[1])
        self._tog_cache = (self.day_no, spot, wait)
        return spot, wait

    def tog_landed(self):
        return bool(self._tog_land and self._tog_land[0] == self.day_no and self.t < self._tog_land[1])

    def _step_ttaogi(self, dt):
        self._tog_acc += dt
        if self._tog_acc < 1.0:
            return
        step, self._tog_acc = self._tog_acc, 0.0
        if not self.tog_window() or self._tog_gone == self.day_no:
            self._tog_pos.clear()
            return
        (sx, sy), _ = self.tog_spot()
        landed = self.tog_landed()
        stillest = None
        for p in self.people.values():
            if not p.alive or not p.present:
                continue
            d = dist(p.x, p.y, sx, sy)
            if d > B["tog.near"]:
                self._tog_pos.pop(p.id, None)
                continue
            last = self._tog_pos.get(p.id)
            moved = last is None or dist(p.x, p.y, last[0], last[1]) > B["tog.jitter"] * step
            since = self.t if moved or last is None else last[2]
            self._tog_pos[p.id] = (p.x, p.y, since)
            if moved and d < B["tog.shy"]:
                if landed:   # 가까이서 움직였다 → 날아간다
                    self._tog_land = None
                    self._tog_gone = self.day_no
                    for o in self.people.values():
                        if not o.bot and o.present and dist(o.x, o.y, sx, sy) <= B["tog.near"] + 10:
                            o.out.append({"k": "warn", "m": "따옥 따옥— 따오기가 분홍 날개를 펴고 날아가 버렸다. 오늘은 다시 안 올 것 같다."})
                    if not p.bot:
                        p.tog_scared = getattr(p, "tog_scared", 0) + 1
                    return
                stillest = -1   # 곁에서 서성이면 안 내려온다
            if not p.bot and stillest != -1 and d >= B["tog.shy"]:
                stillest = max(stillest or 0.0, self.t - since)
        once = self._tog_land is not None and self._tog_land[0] == self.day_no   # 하루 한 번만 내려온다
        if not landed and not once and stillest is not None and stillest >= B["tog.still"]:
            self._tog_land = [self.day_no, self.t + B["tog.stay"]]
            for o in self.people.values():
                if not o.bot and o.present and dist(o.x, o.y, sx, sy) <= B["tog.near"]:
                    o.out.append({"k": "good", "m": "숨죽이고 있었더니… 하늘에서 하얀 새 한 마리가 사뿐 여울에 내려앉는다. 따오기다! 움직이지 말고 지켜보자."})

    def _cmd_tog_watch(self, p, msg):
        if not self.tog_landed():
            return p.say("따오기가 안 보인다. 강가에서 꼼짝 않고 기다려 보자.") or True
        (sx, sy), _ = self.tog_spot()
        if dist(p.x, p.y, sx, sy) > B["tog.near"]:
            return p.say("너무 멀다.") or True
        if getattr(p, "tog_day", None) == self.day_no:
            return p.say("오늘은 실컷 봤다. 숨죽이고 더 지켜보자.") or True
        p.tog_day = self.day_no
        p.tog_seen = getattr(p, "tog_seen", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["tog.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["tog.hyang"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["tog.ease"])
        line = "보일 듯이 보일 듯이 보이지 않는 따옥 따옥 따옥 소리… 어릴 적 어머니가 불러 주던 노래가 입안에 맴돈다."
        p.say(f"따오기가 붉은 얼굴을 숙이고 긴 부리로 여울을 뒤진다. 날개 안쪽이 노을처럼 분홍빛이다. {line}", "good")
        if self.rng.random() < B["tog.feather"] and p.add(FEATHER, 1) > 0:
            p.tog_feathers = getattr(p, "tog_feathers", 0) + 1
            p.out.append({"k": "got", "m": "+따오기 깃", "item": FEATHER})
            p.say("물가에 분홍빛 깃털 하나가 떨어져 있다. 살며시 주웠다.", "good")
        if p.tog_seen == 1:
            self.chr_add(f"{p.name}이(가) 숨죽여 기다린 끝에 따오기를 보았다")
        return True

    def tog_view(self, p):
        """[x, y, 앉았나, 날아갔나, 오늘 봤나, 꼼짝 않은 초, 기다릴 자리 x, y] — 아침 창이고 B["tog.show"]m 안일 때만."""
        if p.bot or not self.tog_window():
            return None
        (sx, sy), (wx, wy) = self.tog_spot()
        if dist(p.x, p.y, sx, sy) > B["tog.show"]:
            return None
        last = self._tog_pos.get(p.id)
        still = round(self.t - last[2]) if last else 0
        return [sx, sy, 1 if self.tog_landed() else 0, 1 if self._tog_gone == self.day_no else 0,
                1 if getattr(p, "tog_day", None) == self.day_no else 0, still, wx, wy]
