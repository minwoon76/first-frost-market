"""하지 감자 (칠백마흔아홉째 장 "하지").

- "하지 감자": 봄에 묻은 감자는 밭 짐 "봄감자"가 붙는다 (farming 씨 뿌리기 → hji_sow).
- 하지 무렵(여름 B["hji.from"]~B["hji.till"]째 날)에 캐면 알이 굵고 분이 나 B["hji.bonus"]배 (hji_yield).
  · 그보다 이르게(봄에) 캐면 알이 덜 굵어 B["hji.early"]배.
  · 하지를 넘겨 장마 속에 두었다 캐면 땅속에서 썩어 B["hji.rot"]배.
- 하지 날(여름 B["hji.day"]째) 아침, 봄감자 밭을 가진 사람에게 한 번 알린다 (한 해 가운데 해가 가장 긴 날).
- 기록: hji_full, hji_small, hji_rotten.
"""
from ..config import B

MARK = "봄감자"


class HajiSystem:
    COMMANDS = {}

    def hji_window(self):
        d = self.season_day()[0]
        return self.season == "여름" and int(B["hji.from"]) <= d <= int(B["hji.till"])

    def hji_sow(self, p, s, crop):
        """farming 씨 뿌리기: 덧붙일 글."""
        if crop != "감자" or self.season != "봄":
            return ""
        s.inv[MARK] = 1
        return f" 봄에 묻은 감자는 하지(여름 {int(B['hji.day'])}째 날) 무렵 캐야 알이 굵고 분이 난다."

    def hji_yield(self, p, s, crop, n):
        """farming 거두기. (n, 덧붙일 글)."""
        spring = s.inv.pop(MARK, None)
        if crop != "감자" or not spring or n <= 0:
            return n, ""
        if self.hji_window():
            m = max(n + 1, int(round(n * B["hji.bonus"])))
            p.hji_full = getattr(p, "hji_full", 0) + 1
            return m, " 하지 감자다! 주먹만 한 알이 줄줄이 딸려 나온다. 쪄 먹으면 분이 포슬포슬 나겠다."
        if self.season == "봄":
            m = max(1, int(round(n * B["hji.early"])))
            p.hji_small = getattr(p, "hji_small", 0) + 1
            return m, f" 아직 알이 덜 굵었다. 하지(여름 {int(B['hji.day'])}째 날)까지 두었으면 더 컸을 텐데."
        m = max(1, int(round(n * B["hji.rot"])))
        p.hji_rotten = getattr(p, "hji_rotten", 0) + (n - m)
        return m, f" 하지를 넘겨 장마 속에 두었더니 {n - m}알이 땅속에서 물러 썩었다."

    def _hji_fields(self, p):
        return [s for s in self.structs.values() if s.kind == "밭" and s.owner == p.id and s.inv.get(MARK)]

    def _step_haji(self, dt):
        if self.season != "여름" or self.season_day()[0] != int(B["hji.day"]) or self.dark >= 0.15:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "_hji_note", None) == self.day_no:
                continue
            p._hji_note = self.day_no
            if self._hji_fields(p):
                p.say("오늘이 하지다. 한 해 가운데 해가 가장 길다. \"하지 감자\" — 봄에 묻은 감자를 캘 때다. 늦으면 장마에 썩는다.", "info")

    def hji_view(self, p):
        """[하지 캘 때인가, 봄감자 밭 [[id, x, y, 다 자랐나]…]] — 봄감자 밭이 있을 때만."""
        if p.bot:
            return None
        fs = self._hji_fields(p)
        if not fs:
            return None
        return [int(self.hji_window()), [[s.id, round(s.x, 1), round(s.y, 1), int(s.inv.get("자람", 0) >= 100)] for s in fs]]
