"""화로 (백아흔셋째 장 "화로").

- **화로**(진흙 3, 돌 1, 불에 구움): 흙을 빚어 구운 둥근 화로. 내 집(움막·흙집 등 지붕 있는 집)에 들인다 (hwaro_set{id}).
  집 짐 "화로" = 1.
- 화로에 숯(B["hwaro.char"]초)이나 장작(B["hwaro.wood"]초)을 넣는다 (hwaro_fill{id}). 집 짐 "숯불" = 남은 초, 최대 B["hwaro.cap"]초.
  숯불이 남아 있으면 그 집 안 사람은 추위가 B["hwaro.cold"]배 (weather_cold) — 지붕 밑 모닥불 없이도 겨울밤을 난다.
- 불씨: 숯불 남은 화로 B["hwaro.ember_r"]m 안에선 부싯돌 없이도 화롯불을 옮겨 모닥불을 붙인다 (fire.py _start_light).
- 기록: hwaro_set, hwaro_fills, hwaro_nights(화로 곁에서 잔 밤), hwaro_embers(불씨로 붙인 번).
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

POT = "화로"
COAL = "숯불"


class HwaroSystem:
    COMMANDS = {
        "hwaro_set": ("_cmd_hwaro_set", True),
        "hwaro_fill": ("_cmd_hwaro_fill", True),
    }

    def _hwaro_home(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or struct_role(s.kind) != "shelter" or dist(p.x, p.y, s.x, s.y) > B["hwaro.reach"]:
            return None
        return s

    def hwaro_lit(self, s):
        return bool(s and s.inv.get(POT) and s.inv.get(COAL, 0) > 0)

    def hwaro_cold(self, s):
        """weather_cold: 숯불 든 화로가 있는 집 안이면 덜 춥다."""
        return B["hwaro.cold"] if self.hwaro_lit(s) else 1.0

    def hwaro_ember(self, p):
        r = B["hwaro.ember_r"]
        for s in self.structs.values():
            if self.hwaro_lit(s) and dist(p.x, p.y, s.x, s.y) <= r:
                return s
        return None

    def _cmd_hwaro_set(self, p, msg):
        s = self._hwaro_home(p, msg)
        if not s:
            return p.say("지붕 있는 집 곁에 서야 한다.")
        if not self.may_use(p, s):
            return p.say("남의 집이다.")
        if s.inv.get(POT):
            return p.say("이 집엔 벌써 화로가 있다.")
        if not p.has(POT):
            return p.say("화로가 없다. 진흙을 빚어 불에 구워 만들자.")
        p.take(POT, 1)
        s.inv[POT] = 1
        self.structs_changed = True
        p.hwaro_set = getattr(p, "hwaro_set", 0) + 1
        p.say("집 안 한가운데 화로를 들였다. 숯을 담으면 밤새 은근히 데워 준다. 할머니 댁 아랫목 냄새가 난다.", "good")

    def _cmd_hwaro_fill(self, p, msg):
        s = self._hwaro_home(p, msg)
        if not s or not s.inv.get(POT):
            return p.say("화로 든 집 곁에 서야 한다.")
        cap = B["hwaro.cap"]
        if s.inv.get(COAL, 0) >= cap - 1:
            return p.say("화로가 숯으로 그득하다.")
        if p.has("숯"):
            item, secs = "숯", B["hwaro.char"]
        elif p.has("장작"):
            item, secs = "장작", B["hwaro.wood"]
        else:
            return p.say("화로에 넣을 숯이나 장작이 없다.")
        p.take(item, 1)
        s.inv[COAL] = round(min(cap, s.inv.get(COAL, 0) + secs), 1)
        self.structs_changed = True
        p.hwaro_fills = getattr(p, "hwaro_fills", 0) + 1
        p.say("화로에 숯을 묻었다. 발갛게 달아오르며 은근한 온기가 퍼진다." if item == "숯"
              else "화로에 장작을 넣었다. 금방 타 버리고 연기가 맵다. 숯이 있으면 오래 간다.", "good")

    def _step_hwaro(self, dt):
        self._hw_acc = getattr(self, "_hw_acc", 0.0) + dt
        if self._hw_acc < 2.0:
            return
        step, self._hw_acc = self._hw_acc, 0.0
        for s in self.structs.values():
            c = s.inv.get(COAL, 0)
            if not c:
                continue
            left = max(0.0, c - step)
            if left <= 0:
                s.inv.pop(COAL, None)
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and not o.bot and dist(o.x, o.y, s.x, s.y) < 20:
                    o.say("화로의 숯불이 사그라들어 재만 남았다. 숯을 더 묻자.", "warn")
            else:
                s.inv[COAL] = round(left, 1)
                if int(c) // 60 != int(left) // 60:
                    self.structs_changed = True
        if self.dark > 0.6:
            for p in self.people.values():
                if p.action and p.action.get("kind") == "sleep" and not getattr(p, "_hw_night", False):
                    s = self.in_shelter(p.x, p.y)
                    if self.hwaro_lit(s):
                        p._hw_night = True
                        p.hwaro_nights = getattr(p, "hwaro_nights", 0) + 1
        else:
            for p in self.people.values():
                if getattr(p, "_hw_night", False):
                    p._hw_night = False
