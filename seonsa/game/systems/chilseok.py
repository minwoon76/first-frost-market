"""칠석 (백여든셋째 장 "칠석").

- 가을 B["chilseok.day"]째 날이 칠석 (is_chilseok, wx.chilseok). 견우와 직녀가 한 해에 한 번 오작교에서 만나는 날.
- 칠석 아침, 맑으면 B["chilseok.rain"] 확률로 비가 온다 (만나서 흘리는 눈물비). 한 해에 한 번만 굴린다.
- 칠석 밤이 맑으면 하늘에 은하수와 까막까치가 놓은 **오작교**가 걸린다 (wx.ojak → drawOjakgyo).
- **걸교**(geolgyo): 칠석 밤, 지붕 밖에서 뼈바늘을 들고 직녀에게 바느질·길쌈 솜씨를 빈다 (한 해에 한 번).
  B["chilseok.days"]일 동안 만들기가 B["chilseok.craft"]배로 빨라진다 (crafting, geolgyo_speed).
- 짝(혼례, wedding.py)과 칠석 밤 곁(B["wed.near"])에 함께 있으면 둘 다 크게 기쁘다 (한 해에 한 번, chilseok_couple).
- 기록: geolgyo_count, geolgyo_year, geolgyo_until, chilseok_couple, chilseok_couple_year.
"""
from ..config import B
from ..terrain import CYCLE

NEEDLE = "뼈바늘"


class ChilseokSystem:
    COMMANDS = {
        "geolgyo": ("_cmd_geolgyo", True),
    }

    def is_chilseok(self):
        return self.season == "가을" and self.season_day()[0] == int(B["chilseok.day"])

    def ojak_on(self):
        return self.is_chilseok() and self.dark >= 0.6 and self.weather not in ("rain", "storm", "cloudy")

    def _step_chilseok(self, dt):
        if not self.is_chilseok():
            return
        if getattr(self, "_chil_day", None) != self.day_no:
            self._chil_day = self.day_no
            self._chil_acc = 0.0
            if self.weather == "clear" and self.rng.random() < B["chilseok.rain"]:
                self.weather, self.weather_until = "rain", self.t + self.rng.uniform(300, 600)
                self.broadcast("칠석날 부슬부슬 비가 내린다. 견우와 직녀가 오작교에서 만나 흘리는 눈물이라 한다.", "weather")
            else:
                self.broadcast("오늘은 칠석. 밤하늘이 맑으면 은하수에 까막까치가 다리를 놓는다.", "season")
        if self.dark < 0.6:
            return
        self._chil_acc = getattr(self, "_chil_acc", 0.0) + dt
        if self._chil_acc < 5.0:
            return
        self._chil_acc = 0.0
        yr = self.seol_year()
        for p in self.people.values():
            if not p.alive or not p.present or getattr(p, "chilseok_couple_year", None) == yr or not self.spouse_near(p):
                continue
            o = self.spouse_of(p)
            for q in (p, o):
                q.chilseok_couple_year = yr
                q.chilseok_couple = getattr(q, "chilseok_couple", 0) + 1
                q.joy = max(getattr(q, "joy", 0.0), 120.0)
                if not q.bot:
                    q.say("칠석 밤, 짝과 나란히 은하수를 본다. 견우와 직녀는 한 해에 한 번인데, 우리는 날마다 본다.", "good")

    def _cmd_geolgyo(self, p, msg):
        if not self.is_chilseok():
            return p.say("걸교는 칠석 밤에 빈다. 가을 첫날을 기다리자.")
        if self.dark < 0.6:
            return p.say("직녀성이 뜨는 밤에 빌자.")
        if self.weather in ("rain", "storm", "cloudy"):
            return p.say("구름이 별을 가렸다. 걷히길 기다리자.")
        if self.in_shelter(p.x, p.y):
            return p.say("지붕 밑에선 별이 안 보인다. 마당으로 나가자.")
        if getattr(p, "geolgyo_year", None) == self.seol_year():
            return p.say("올해 걸교는 이미 빌었다.")
        if not p.has(NEEDLE):
            return p.say("뼈바늘을 들고 빌어야 직녀가 솜씨를 나눠 준다. 뼈를 깎아 바늘을 만들자.")
        p.geolgyo_year = self.seol_year()
        p.geolgyo_count = getattr(p, "geolgyo_count", 0) + 1
        p.geolgyo_until = self.t + B["chilseok.days"] * CYCLE
        p.joy = max(getattr(p, "joy", 0.0), 90.0)
        p.say("은하수 건너 직녀성을 보며 바늘을 들고 빌었다. 손끝이 야무져지는 것 같다. 한동안 무엇을 만들든 손이 빠르겠다.", "good")
        return True

    def geolgyo_speed(self, p):
        return B["chilseok.craft"] if self.t < getattr(p, "geolgyo_until", 0.0) else 1.0
