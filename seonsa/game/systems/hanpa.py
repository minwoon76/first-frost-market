"""한파 (사백서른한째 장 "한파").

- 겨울 날마다 B["hanpa.chance"] 확률로 그날이 한파다 (omen_roll "hanpa": 첨성대에서 전날 밤 읽을 수 있다).
- 전날 해 질 녘(어둠 ≥ B["hanpa.warn_dark"])이면 누구나 하늘을 보고 안다: "하늘이 쨍하게 맑고 북풍이 칼 같다. 내일은 한파다".
  (hanpa_warned: 장작을 넉넉히 쌓을 틈이 하룻밤 있다.)
- 한파 날(동틀 때부터 다음 날 동틀 때까지, hanpa_until 저장):
  · 바깥 추위가 B["hanpa.cold"]배 (weather_cold), 불이 B["hanpa.burn"]배 빨리 탄다 (fire.fire_burn_rate).
- 한파가 지나면 살아남은 사람은 hanpa_survived +1.
- 기록: hanpa_warned, hanpa_seen, hanpa_survived.
"""
from ..config import B
from ..terrain import CYCLE


class HanpaSystem:
    COMMANDS = {}

    def init_hanpa(self):
        self.hanpa_until = getattr(self, "hanpa_until", 0.0)
        self._hanpa_day = None
        self._hanpa_warn_day = None
        self._hanpa_on = self.t < self.hanpa_until

    def hanpa(self):
        return self.t < getattr(self, "hanpa_until", 0.0)

    def hanpa_tomorrow(self):
        tomorrow = self.day_no + 1
        return self._season_of(tomorrow) == "겨울" and self.omen_roll("hanpa", B["hanpa.chance"], tomorrow)

    def hanpa_cold(self, p):
        return B["hanpa.cold"] if self.hanpa() else 1.0

    def hanpa_burn(self, f):
        return B["hanpa.burn"] if self.hanpa() else 1.0

    def hanpa_wx(self):
        """0 없음, 1 내일 한파(해 질 녘에 알았다), 2 한파 중."""
        if self.hanpa():
            return 2
        return 1 if getattr(self, "_hanpa_warn_day", None) == self.day_no else 0

    def hanpa_start(self):
        self.hanpa_until = (self.day_no) * CYCLE   # 다음 날 0시(동틀 때)까지
        if self.hanpa_until <= self.t:
            self.hanpa_until = self.t + CYCLE
        self._hanpa_on = True
        for p in self.people.values():
            if p.alive and p.present and not p.bot:
                p.hanpa_seen = getattr(p, "hanpa_seen", 0) + 1
                p.say("숨을 쉬면 코털이 얼어붙는다. 한파다! 오늘은 불 곁을 떠나지 말고 장작을 아끼지 말자.", "danger")

    def _step_hanpa(self, dt):
        if self.hanpa():
            self._hanpa_on = True   # 저장에서 불러온 한파도
        elif self._hanpa_on:
            self._hanpa_on = False
            for p in self.people.values():
                if p.alive and p.present and not p.bot:
                    p.hanpa_survived = getattr(p, "hanpa_survived", 0) + 1
                    p.say("매섭던 북풍이 잦아들었다. 한파를 버텼다!", "good")
        if self._hanpa_day is None and self.t > 3600:   # 서버를 다시 켠 날(배포마다)은 굴리지 않는다 — 한낮에 새로 시작하거나 끝난 것이 다시 오지 않게 (angae 와 같음)
            self._hanpa_day = self.day_no
        if self._hanpa_day != self.day_no:
            self._hanpa_day = self.day_no
            if self.season == "겨울" and not self.hanpa() and self.omen_roll("hanpa", B["hanpa.chance"]):
                self.hanpa_start()
        if self._hanpa_warn_day != self.day_no and self.dark >= B["hanpa.warn_dark"] and not self.is_night and self.hanpa_tomorrow():
            self._hanpa_warn_day = self.day_no
            for p in self.people.values():
                if p.alive and p.present and not p.bot:
                    p.hanpa_warned = getattr(p, "hanpa_warned", 0) + 1
                    p.say("해 질 녘 하늘이 쨍하게 맑고 북풍이 칼 같다. 내일은 한파다! 장작을 넉넉히 쌓아 두자.", "warn")
