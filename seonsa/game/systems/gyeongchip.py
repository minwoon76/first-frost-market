"""경칩 (칠백스무째 장 "경칩").

- 봄 1~B["gch.days"]일째는 경칩 무렵: 겨울잠 자던 개구리가 깨어 운다 (그날 아침 한 번 알림).
- "경칩에 흙일을 하면 탈이 없다": 이 무렵 내 집 곁(B["gch.r"]m)에서 진흙 B["gch.clay"]덩이로 흙벽 틈을 메워 바른다
  (gch_plaster, 경칩마다 집마다 한 번) → 집 짐 inv "경칩흙" = 바른 날. 그 뒤 B["gch.span"]일 (봄·여름·가을) 동안:
  · 벽 틈이 메워져 빈대가 들지 않고, 들어 있던 빈대도 숨을 데가 없어 사라진다 (bindae → gch_guard).
  · 웃풍이 줄어 그 집에서 자면 잠이 B["gch.rest"]배 깊다 (sleep → gch_rest).
- 기록: gch_plasters, gch_frogs(경칩 개구리 소리 들은 해 수).
"""
from ..config import B
from ..terrain import dist

KEY, CLAY = "경칩흙", "진흙"


class GyeongchipSystem:
    COMMANDS = {"gch_plaster": ("_cmd_gch_plaster", True)}

    def _gch_year(self):
        return (self.day_no - 1) // 24

    def gch_window(self):
        return self.season == "봄" and self.season_day()[0] <= int(B["gch.days"])

    def _gch_home(self, p, r=None):
        from .village import struct_role
        r = B["gch.r"] if r is None else r
        best = None
        for s in self.structs.values():
            if s.owner != p.id or struct_role(s.kind) != "shelter":
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _gch_fresh(self, s):
        d = s.inv.get(KEY)
        return d is not None and 0 <= self.day_no - int(d) < int(B["gch.span"])

    def gch_guard(self, s):
        """bindae: 경칩에 흙벽 바른 집엔 빈대가 안 든다."""
        return self._gch_fresh(s)

    def gch_rest(self, p, sh):
        """sleep: 흙벽 바른 집."""
        if p.bot or not sh:
            return 1.0
        return B["gch.rest"] if self._gch_fresh(sh) else 1.0

    def _step_gyeongchip(self, dt):
        if not self.gch_window() or self.dark >= 0.15:
            return
        y = self._gch_year()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "_gch_heard", None) == y:
                continue
            p._gch_heard = y
            p.gch_frogs = getattr(p, "gch_frogs", 0) + 1
            p.say("개굴... 개굴개굴! 땅속에서 겨울잠 자던 개구리가 깨어 운다. 경칩이다. 경칩에 흙일을 하면 탈이 없다는데, 집 흙벽 틈을 메워 바를까?", "info")

    def _cmd_gch_plaster(self, p, msg):
        s = self._gch_home(p)
        if s is None:
            return p.say("내 집 곁으로 가자.") or True
        if not self.gch_window():
            return p.say("흙일은 경칩 무렵에 해야 탈이 없다.") or True
        if s.inv.get(KEY) is not None and self.day_no - int(s.inv[KEY]) < 12:
            return p.say("올해 흙벽은 벌써 말끔히 발랐다.") or True
        need = int(B["gch.clay"])
        if p.inv.get(CLAY, 0) < need:
            return p.say(f"진흙이 {need}덩이 있어야 한다. 강가에서 캐 오자.") or True
        p.take(CLAY, need)
        s.inv[KEY] = self.day_no
        bugs = s.inv.pop("빈대", None)
        s.inv.pop("빈대날", None)
        self.structs_changed = True
        p.gch_plasters = getattr(p, "gch_plasters", 0) + 1
        tail = " 틈에 숨어 있던 빈대도 갈 데가 없어졌다!" if bugs else " 올해는 빈대가 숨을 틈이 없겠다."
        p.say("진흙을 물에 개어 흙벽 갈라진 틈을 꾹꾹 메우고 매끈하게 발랐다. 웃풍이 덜 들겠다." + tail, "good")
        return True

    def gch_view(self, p):
        """경칩 무렵이면 [내 집 x, y 또는 None, 올해 발랐나, 진흙 수]."""
        if p.bot or not self.gch_window():
            return None
        s = self._gch_home(p, B["gch.r"] * 12)
        if s is None:
            return None
        return [round(s.x, 1), round(s.y, 1), 1 if s.inv.get(KEY) is not None and self.day_no - int(s.inv[KEY]) < 12 else 0, int(p.inv.get(CLAY, 0))]
