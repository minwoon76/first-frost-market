"""해시계와 절기 (아흔넷째 장 "해시계").

- 집 곁 **해시계**(Struct "해시계", place "sundial": 돌 3, 나뭇가지 1, 돌도끼)의 막대 그림자를 낮에 읽으면(sundial_read)
  철의 몇째 날인지, 다음 철까지 며칠 남았는지 안다 (p.calendar = True, view me.seasonDay).
- 달력을 아는 사람이 봄·여름 첫 B["sundial.window"]일 안에 씨를 뿌리면 **때맞춰 심은** 밭 (밭 짐 "때맞춤")이 되어
  거둘 때 B["sundial.bonus"]개 더 거둔다 (farming sow → sundial_sow, harvest → sundial_yield).
- 기록: sundial_reads, timely_sows, timely_harvests.
"""
from ..config import B

DIAL = "해시계"


class SundialSystem:
    COMMANDS = {
        "sundial_read": ("_cmd_sundial_read", True),
    }

    def season_day(self):
        n = int(B["time.season_days"])
        k = (self.day_no - 1) % n + 1
        return k, n - k + 1

    def _cmd_sundial_read(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != DIAL:
            return p.say("해시계 곁에서 그림자를 읽는다.")
        if self.dark > 0.3:
            return p.say("해가 있어야 그림자가 진다.")
        k, left = self.season_day()
        nxt = {"여름": "가을", "가을": "겨울", "겨울": "봄", "봄": "여름"}[self.season]
        first = not getattr(p, "calendar", False)
        p.calendar = True
        p.sundial_reads = getattr(p, "sundial_reads", 0) + 1
        tip = " 봄·여름 첫 이틀에 씨를 뿌리면 더 거둔다." if self.season in ("봄", "여름") or nxt in ("봄", "여름") else ""
        p.say(f"막대 그림자가 금을 가리킨다. 지금은 {self.season} {k}일째, {nxt}까지 {left}일 남았다.{tip}" + (" 이제 날을 세며 살 수 있다." if first else ""), "good")
        return True

    def sundial_sow(self, p, s):
        if not getattr(p, "calendar", False) or self.season not in ("봄", "여름"):
            return ""
        if self.season_day()[0] > B["sundial.window"]:
            return ""
        s.inv["때맞춤"] = 1
        p.timely_sows = getattr(p, "timely_sows", 0) + 1
        return " 철 첫머리에 때맞춰 심었다."

    def sundial_yield(self, p, s, n):
        if not s.inv.get("때맞춤"):
            return n, ""
        p.timely_harvests = getattr(p, "timely_harvests", 0) + 1
        return n + int(B["sundial.bonus"]), " 때맞춰 심어 알이 굵다."
