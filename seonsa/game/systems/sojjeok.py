"""소쩍새 (이백스물넷째 장 "소쩍새").

- 봄밤(어둠 B["sj.dark"] 넘게)이면 숲 나무에서 소쩍새가 운다. B["sj.near"]m 안에 나무가 있으면 들린다 (view me.sjTree).
- 소리 듣기(명령 sj_listen): 해마다 한 번. 그해 소쩍새 울음으로 농사를 점친다 (옛말).
  "솥적다, 솥적다" — 솥이 작을 만큼 풍년 (해마다 B["sj.good"] 확률, 해 번호로 정해져 모두에게 같다).
  "소탱, 소탱" — 솥이 텅 빈다, 흉년.
- 풍년 해에 울음을 들은 사람은 거둘 때 B["sj.good_mult"]배 (큰 솥을 미리 마련한 셈).
  흉년 해엔 울음을 못 들은 사람만 B["sj.bad_mult"]배로 줄고, 들은 사람은 미리 거름을 더 내어 비켜 간다.
- 기록: sj_heard(들은 해 수), sj_good(풍년 울음 들은 수), sj_saved(흉년을 비켜 간 거두기 수), sj_year, sj_omen.
"""
from ..config import B


class SojjeokSystem:
    COMMANDS = {"sj_listen": ("_cmd_sj_listen", True)}

    def sj_year_no(self):
        return (self.day_no - 1) // (int(B["time.season_days"]) * 4)

    def sj_good_year(self, year=None):
        y = self.sj_year_no() if year is None else year
        return ((y * 7919 + 101) % 100) < B["sj.good"] * 100

    def sj_active(self):
        return self.season == "봄" and self.dark >= B["sj.dark"]

    def sj_tree(self, x, y):
        if not self.sj_active():
            return None
        near = self.res_near(x, y, B["sj.near"], "tree")
        return near[0][1] if near else None

    def sj_view(self, p):
        t = self.sj_tree(p.x, p.y)
        if t is None:
            return None
        return [round(t.x, 1), round(t.y, 1), 1 if self.sj_good_year() else 0]

    def _cmd_sj_listen(self, p, msg):
        if not self.sj_active():
            return p.say("소쩍새는 봄밤에 운다. 해가 지면 귀를 기울여 보자.")
        if getattr(p, "sj_year", None) == self.sj_year_no():
            return p.say("올해 소쩍새 울음은 이미 들었다.")
        if self.sj_tree(p.x, p.y) is None:
            return p.say("가까이 나무가 없어 소쩍새 소리가 안 들린다. 숲 곁으로 가 보자.")
        good = self.sj_good_year()
        p.sj_year = self.sj_year_no()
        p.sj_omen = 1 if good else 0
        p.sj_heard = getattr(p, "sj_heard", 0) + 1
        if good:
            p.sj_good = getattr(p, "sj_good", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["sj.joy"])
            p.say("어둠 속에서 \"솥적다, 솥적다\" 운다. 솥이 작을 만큼 풍년이 든다는 소리다! 올가을 거두기가 넉넉하겠다.", "good")
        else:
            p.say("\"소탱, 소탱\"… 솥이 텅 빈다는 울음이다. 올해는 흉년이 들려나 보다. 미리 거름을 더 내고 곡식을 아껴 두자.", "warn")

    def sj_yield(self, p, s, n):
        """harvest 가 부른다."""
        year = self.sj_year_no()
        heard = getattr(p, "sj_year", None) == year
        if self.sj_good_year(year):
            if heard:
                return max(n + 1, round(n * B["sj.good_mult"])), " 소쩍새가 솥적다 울더니 정말 풍년이다!"
            return n, ""
        if heard:
            p.sj_saved = getattr(p, "sj_saved", 0) + 1
            return n, " 소쩍새 울음을 듣고 미리 거름을 더 낸 덕에 흉년을 비켜 갔다."
        return max(1, round(n * B["sj.bad_mult"])), " 흉년이라 이삭이 가볍다."
