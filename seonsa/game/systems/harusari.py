"""하루살이 (육백쉰다섯째 장 "하루살이").

- 여름 맑은 날 가운데 며칠(crc32("hrs:날") % B["hrs.every"] == 0), 해 지기 B["hrs.before"]초 전부터 해 진 뒤 B["hrs.after"]초까지
  강 위로 하루살이 떼가 날아올라 춤을 춘다.
- 그때 강가(B["hrs.river"]m 안)에선 물고기가 하루살이를 받아먹으러 튀어 오른다: 낚시 입질 B["hrs.bite"]배 (fishing, hrs_bite).
- 바라보기 (hrs_watch): 하루 한 번. 하루만 산다는 하루살이 떼를 보며 마음을 내려놓는다.
  기쁨 B["hrs.joy"]초, 고향 그리움 −B["hrs.hyang"]. 처음 본 사람은 연대기에 남는다.
- 기록: hrs_watches, hrs_fish.
"""
import zlib

from ..config import B
from ..terrain import CYCLE, DAY_LEN, river_x, river_w


class HarusariSystem:
    COMMANDS = {"hrs_watch": ("_cmd_hrs_watch", True)}

    def hrs_day(self):
        return (self.season == "여름" and self.weather not in ("rain", "storm")
                and zlib.crc32(f"hrs:{self.day_no}".encode()) % max(1, int(B["hrs.every"])) == 0)

    def hrs_on(self):
        tod = self.t % CYCLE
        return self.hrs_day() and DAY_LEN - B["hrs.before"] <= tod <= DAY_LEN + B["hrs.after"]

    def hrs_near(self, p):
        return abs(p.x - river_x(p.y)) <= river_w(p.y) / 2 + B["hrs.river"]

    def hrs_bite(self, p):
        return B["hrs.bite"] if self.hrs_on() and self.hrs_near(p) else 1.0

    def hrs_caught(self, p):
        if self.hrs_on() and self.hrs_near(p):
            p.hrs_fish = getattr(p, "hrs_fish", 0) + 1

    def _cmd_hrs_watch(self, p, msg):
        if not self.hrs_on():
            return p.say("여름 해 질 녘, 하루살이 떼가 날아오르는 날이 있다.") or True
        if not self.hrs_near(p):
            return p.say("강가로 가야 하루살이 떼가 보인다.") or True
        if getattr(p, "hrs_day_seen", None) == self.day_no:
            return p.say("오늘은 실컷 봤다.") or True
        p.hrs_day_seen = self.day_no
        p.hrs_watches = getattr(p, "hrs_watches", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["hrs.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["hrs.hyang"])
        p.say("노을 진 강 위로 하루살이 떼가 오르락내리락 춤을 춘다. 하루만 산다는데 저리 신이 났다. "
              "회사에서 하루하루 버티기만 했던 나는… 오늘 하루는 잘 살았나.", "good")
        if p.hrs_watches == 1:
            self.chr_add(f"{p.name}이(가) 해 질 녘 강가에서 하루살이 떼를 바라보았다")
        return True

    def hrs_view(self, p):
        """[떼 있나(강가에서), 강가인가, 오늘 봤나, 해 질 때까지 남은 초] — 하루살이 날의 해 질 녘에만."""
        if p.bot or not self.hrs_on():
            return None
        return [1, 1 if self.hrs_near(p) else 0, 1 if getattr(p, "hrs_day_seen", None) == self.day_no else 0,
                int(DAY_LEN - self.t % CYCLE)]
