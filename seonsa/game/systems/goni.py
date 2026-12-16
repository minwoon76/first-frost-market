"""고니 (육백예순넷째 장 "고니").

- 늦가을(가을 4일째부터)에 북쪽에서 하얀 고니 떼가 날아와 겨울을 난다. 강이 얼어도 물살 센 여울목
  (마을에서 강 따라 B["gni.y"]m, gni_spot)은 얼지 않아 그곳에 모여 떠 있다.
- 모이 주기 (gni_feed): 여울목 강가 B["gni.r"]m 안에서 곡식(조·씨앗·볍씨·보리) 한 줌을 던진다. 하루 한 번.
  뛰면서 던지면 놀라 멀어진다(던진 곡식만 버린다). 날마다 주면 정(gni_trust)이 쌓이고,
  B["gni.trust"]번째부터는 고니가 손 가까이 와서 받아먹는다. 기쁨 B["gni.joy"]초, 고향 그리움 −B["gni.hyang"].
- 봄 첫날 낮, 고니 떼는 북쪽으로 돌아간다. 정이 든 사람 머리 위를 한 바퀴 돌고 간다 (gni_bye, 한 해 한 번):
  기쁨, 고향 그리움 −B["gni.bye"]. 연대기에 남는다.
- 기록: gni_feeds, gni_trust, gni_byes.
"""
from ..config import B
from ..terrain import CAMP, CYCLE, DAY_LEN, dist, river_w, river_x

GRAINS = ("조", "씨앗", "볍씨", "보리")


class GoniSystem:
    COMMANDS = {"gni_feed": ("_cmd_gni_feed", True)}

    def gni_spot(self):
        """(고니 떼 x, y, 강가 선 자리 x)."""
        y = CAMP[1] + B["gni.y"]
        rx, rw = river_x(y), river_w(y)
        return (round(rx, 1), round(y, 1), round(rx + rw / 2 + 2.0, 1))

    def gni_here(self):
        d = (self.day_no - 1) % 6
        return (self.season == "가을" and d >= 3) or self.season == "겨울"

    def gni_year(self):
        return (self.day_no - 1) // 24

    def _gni_near(self, p):
        x, y, bx = self.gni_spot()
        return dist(bx, y, p.x, p.y) <= B["gni.r"]

    def _cmd_gni_feed(self, p, msg):
        if not self.gni_here():
            return p.say("고니는 늦가을에 와서 겨울을 나고 봄에 돌아간다.") or True
        if not self._gni_near(p):
            return p.say("얼지 않는 여울목 강가로 가자. 하얀 고니들이 떠 있다.") or True
        if getattr(p, "gni_day", None) == self.day_no:
            return p.say("오늘은 모이를 줬다. 내일 또 오자.") or True
        g = next((k for k in GRAINS if p.inv.get(k)), None)
        if not g:
            return p.say("던져 줄 곡식(조·씨앗·볍씨·보리) 한 줌이 있어야 한다.") or True
        p.take(g, 1)
        if getattr(p, "run", False) and abs(getattr(p, "mx", 0.0)) + abs(getattr(p, "my", 0.0)) > 0.01:
            p.gni_spooked = getattr(p, "gni_spooked", 0) + 1
            return p.say(f"{g}을(를) 던지며 뛰어들자 고니들이 푸드덕 물을 차고 멀어졌다. 천천히 다가가 던져야겠다.", "warn") or True
        p.gni_day = self.day_no
        p.gni_feeds = getattr(p, "gni_feeds", 0) + 1
        p.gni_trust = getattr(p, "gni_trust", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["gni.joy"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["gni.hyang"])
        if p.gni_trust >= int(B["gni.trust"]):
            p.say(f"{g}을(를) 한 줌 내밀자 고니 한 마리가 긴 목을 뻗어 손바닥에서 콕콕 쪼아 먹는다. 깃털이 눈보다 하얗다. 이 녀석들, 나를 알아본다.", "good")
        else:
            p.say(f"가만히 서서 {g}을(를) 물 위로 흩뿌렸다. 하얀 고니들이 꾸욱꾸욱 울며 천천히 미끄러져 와 받아먹는다. 내일도 오면 더 가까이 오겠지.", "good")
        if p.gni_feeds == 1:
            self.chr_add(f"{p.name}이(가) 여울목 고니에게 모이를 주었다")
        return True

    def _step_goni(self, dt):
        self._gni_acc = getattr(self, "_gni_acc", 0.0) + dt
        if self._gni_acc < 2.0:
            return
        self._gni_acc = 0.0
        if self.season != "봄" or (self.day_no - 1) % 6 != 0 or self.t % CYCLE >= DAY_LEN:
            return
        yr = self.gni_year()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "gni_trust", 0) < int(B["gni.trust"]):
                continue
            if getattr(p, "gni_bye_year", None) == yr:
                continue
            p.gni_bye_year = yr
            p.gni_byes = getattr(p, "gni_byes", 0) + 1
            p.gni_bye_t = self.t
            p.gni_trust = 0   # 내년엔 새로 정을 쌓는다
            p.joy = max(getattr(p, "joy", 0.0), B["gni.joy"] * 2)
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["gni.bye"])
            p.say("꾸욱— 꾸욱— 머리 위로 하얀 고니 떼가 낮게 한 바퀴 돈다. 겨우내 모이를 준 그 녀석들이다. "
                  "날개를 크게 저으며 북쪽 하늘로 멀어진다. 잘 가라. 늦가을에 또 오너라.", "good")
            self.chr_add(f"{p.name}의 머리 위를 고니 떼가 한 바퀴 돌고 북쪽으로 떠났다")

    def gni_view(self, p):
        """[떼 x, y, 강가 x, 곁인가, 오늘 줬나, 정, 작별 중(20초)] — 고니 있는 철 B["gni.show"]m 안, 또는 작별 중."""
        if p.bot:
            return None
        x, y, bx = self.gni_spot()
        bye = 1 if self.t - getattr(p, "gni_bye_t", -1e9) < 20.0 else 0
        if not bye and (not self.gni_here() or dist(bx, y, p.x, p.y) > B["gni.show"]):
            return None
        return [x, y, bx, 1 if self._gni_near(p) else 0, 1 if getattr(p, "gni_day", None) == self.day_no else 0,
                getattr(p, "gni_trust", 0), bye]
