"""토정비결 (칠백일흔여덟째 장 "토정비결").

- 설날부터 정월 대보름까지(tjb_window) 한 해 신수를 본다 (tjb_ask): 주민 곁(B["tjb.reach"]m)에서 물어보거나,
  책꽂이(place library) 곁에서 토정비결 책을 펼쳐 본다. 한 해(seol_year) 한 번.
- 괘(tjb_fate) 다섯 가지, 그해 설까지 정말 그렇게 된다:
  0 풍년수(대길): 거두기 B["tjb.yield"]배 (farming → tjb_yield)
  1 손복(길): 손일 시간 B["tjb.craft"]배 (crafting → tjb_speed)
  2 건강수(길): 눈병이 비껴간다 (nunbyeong _nbg_catch → tjb_healthy)
  3 불조심(흉): 내 불 장작이 B["tjb.fire"]배로 헤프게 탄다 (fire_burn_rate → tjb_fire)
  4 물조심(흉): 멱 감다 눈병 얻을 확률 B["tjb.water"]배 (nunbyeong nbg_muk → tjb_water)
- 흉한 괘는 대보름 달집 불에 액을 태우면(daljip_until) 걷힌다 (tjb_warded, 그때 한 번 알림).
- 기록: tjb_year, tjb_fate, tjb_asks, tjb_warded_year.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

FATES = [
    ("풍년수", "대길", "\"오곡이 들판에 그득하니 곳간 문이 닫히지 않는다.\" 올해는 땀 흘린 만큼 넉넉히 거두리라."),
    ("손복", "길", "\"손끝에 복이 붙으니 하는 일마다 술술 풀린다.\" 올해는 무엇을 만들든 손이 빠르리라."),
    ("건강수", "길", "\"몸에 병이 붙을 틈이 없다.\" 올해는 여름 눈병도 비껴가리라."),
    ("불조심", "흉", "\"아궁이에 화기가 드세니 불을 조심하라.\" 올해는 장작이 헤프게 타리라. 대보름 달집 불에 액을 태우면 막는다던데…"),
    ("물조심", "흉", "\"물가에 액이 있으니 물을 조심하라.\" 올해는 멱 감다 눈병을 얻기 쉬우리라. 대보름 달집 불에 액을 태우면 막는다던데…"),
]


class TojeongSystem:
    COMMANDS = {"tjb_ask": ("_cmd_tjb_ask", True)}

    def tjb_window(self):
        if self.season != "봄":
            return False
        d0 = self.day_no - self.season_day()[0] + 1
        sd = int(B["time.season_days"])
        full = next((k for k in range(d0, d0 + sd) if self.full_moon(k)), d0 + sd - 1)
        return self.day_no <= full

    def tjb_fate(self, p):
        """올해 괘 번호, 없으면 None."""
        if p.bot or getattr(p, "tjb_year", None) != self.seol_year():
            return None
        return getattr(p, "tjb_fate", None)

    def tjb_warded(self, p):
        return self.t < getattr(p, "daljip_until", 0.0)

    def _tjb_bad(self, p, k):
        return self.tjb_fate(p) == k and not self.tjb_warded(p)

    def tjb_yield(self, p, n):
        if n <= 0 or self.tjb_fate(p) != 0:
            return n, ""
        return max(n + 1, int(round(n * B["tjb.yield"]))), " 토정비결 풍년수가 맞았다!"

    def tjb_speed(self, p):
        return B["tjb.craft"] if self.tjb_fate(p) == 1 else 1.0

    def tjb_healthy(self, p):
        return self.tjb_fate(p) == 2

    def tjb_fire(self, f):
        o = self.people.get(f.builder)
        return B["tjb.fire"] if (o is not None and self._tjb_bad(o, 3)) else 1.0

    def tjb_water(self, p):
        return B["tjb.water"] if self._tjb_bad(p, 4) else 1.0

    def _tjb_teller(self, p):
        """[(거리, x, y, 이름)] 가운데 가장 가까운 것: 주민 또는 책꽂이."""
        best = None
        for o in self.people.values():
            if o.bot and o.alive and o.present:
                d = dist(o.x, o.y, p.x, p.y)
                if best is None or d < best[0]:
                    best = (d, o.x, o.y, o)
        for s in self.structs.values():
            if struct_role(s.kind) == "library":
                d = dist(s.x, s.y, p.x, p.y)
                if best is None or d < best[0]:
                    best = (d, s.x, s.y, None)
        return best

    def tjb_can(self, p):
        t = self._tjb_teller(p)
        return bool(self.tjb_window() and getattr(p, "tjb_year", None) != self.seol_year() and t and t[0] <= B["tjb.reach"])

    def _cmd_tjb_ask(self, p, msg):
        if not self.tjb_window():
            return p.say("토정비결은 설날부터 정월 대보름 사이에 본다.") or True
        if getattr(p, "tjb_year", None) == self.seol_year():
            name, kind, _ = FATES[p.tjb_fate]
            return p.say(f"올해 신수는 벌써 봤다. {name}({kind}).") or True
        t = self._tjb_teller(p)
        if not t or t[0] > B["tjb.reach"]:
            return p.say("마을 어른(주민) 곁이나 책꽂이 곁에서 토정비결을 보자.") or True
        k = self.rng.randrange(len(FATES))
        p.tjb_year, p.tjb_fate = self.seol_year(), k
        p.tjb_asks = getattr(p, "tjb_asks", 0) + 1
        name, kind, text = FATES[k]
        who = f"{self.label_for(p, t[3])}이(가) 손가락을 꼽아 괘를 짚더니" if t[3] is not None else "책꽂이의 토정비결 책장을 넘겨 생년월일로 괘를 짚으니"
        if kind == "흉":
            p.say(f"{who} 혀를 찬다. 올해 신수는 {name}({kind}). {text}", "warn")
        else:
            p.joy = max(getattr(p, "joy", 0.0), B["tjb.joy"])
            p.say(f"{who} 무릎을 친다. 올해 신수는 {name}({kind})! {text}", "good")
        return True

    def _step_tojeong(self, dt):
        if self.season != "봄":
            return
        yr = self.seol_year()
        for p in self.people.values():
            if p.bot or getattr(p, "tjb_year", None) != yr or getattr(p, "tjb_warded_year", None) == yr:
                continue
            if FATES[p.tjb_fate][1] == "흉" and self.tjb_warded(p):
                p.tjb_warded_year = yr
                if p.active:
                    p.say(f"달집 불길에 올해 액을 훨훨 태웠다. 토정비결 {FATES[p.tjb_fate][0]} 흉한 괘가 걷혔다!", "good")

    def tjb_view(self, p):
        """[물을 수 있나, 물을 곳 x, y, 올해 괘(-1 없음), 액막이 했나, 볼 때인가] 또는 None."""
        if p.bot:
            return None
        k = self.tjb_fate(p)
        win = self.tjb_window()
        if not win and k is None:
            return None
        t = self._tjb_teller(p) if (win and k is None) else None
        return [1 if self.tjb_can(p) else 0, round(t[1], 1) if t else None, round(t[2], 1) if t else None,
                -1 if k is None else k, 1 if self.tjb_warded(p) else 0, 1 if win else 0]
