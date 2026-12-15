"""우수 (칠백아흔여덟째 장 "우수").

- 겨울 끝 B["usu.days"]날은 우수 무렵: "우수 경칩에 대동강 물이 풀린다". 첫날 아침 마을에 알림 한 번.
- 우수 거름 내기: 우수 무렵, 아직 아무것도 심지 않은 내 밭·논에 거름을 뿌리면(compost.manure) 언 땅이 풀리며
  거름이 속까지 스민다: 땅심이 B["usu.soil"] 더 오르고, 밭에 "우수거름" 표시가 남는다.
- 그 밭에서 다음에 거둘 때 B["usu.bonus"]배 (usu_yield) — "거름은 우수에 내야 제값을 한다".
- 기록: usu_spreads, usu_harvests.
"""
from ..config import B

MARK = "우수거름"


class UsuSystem:
    COMMANDS = {}

    def usu_on(self):
        sd = int(B["time.season_days"])
        return self.season == "겨울" and self.season_day()[0] > sd - int(B["usu.days"])

    def usu_manure(self, p, s, crop):
        """compost.manure 뒤: (덤 땅심, 덧붙일 말)."""
        if not self.usu_on() or crop or s.inv.get(MARK):
            return 0.0, ""
        s.inv[MARK] = 1
        p.usu_spreads = getattr(p, "usu_spreads", 0) + 1
        return B["usu.soil"], " 우수 무렵이라 풀린 땅에 거름이 속까지 스며든다. 올 농사는 걱정 없겠다."

    def usu_yield(self, p, s, n):
        if not s.inv.pop(MARK, None) or n <= 0:
            return n, ""
        p.usu_harvests = getattr(p, "usu_harvests", 0) + 1
        return max(n + 1, int(round(n * B["usu.bonus"]))), " 우수에 낸 거름 덕에 알이 굵다!"

    def _step_usu(self, dt):
        if not self.usu_on() or getattr(self, "_usu_told", None) == self.day_no or self.dark > 0.5:
            return
        sd = int(B["time.season_days"])
        if self.season_day()[0] != sd - int(B["usu.days"]) + 1:
            return
        self._usu_told = self.day_no
        self.broadcast("우수다. \"우수 경칩에 대동강 물이 풀린다.\" 언 땅이 풀리기 시작한다. 빈 밭에 거름을 내자.")

    def usu_view(self, p):
        return 1 if self.usu_on() else 0
