"""머슴날 (칠백서른째 장 "머슴날").

- 봄 1~B["msn.days"]일째(음력 이월 초하루 무렵)는 머슴날: 한 해 농사를 앞두고 일꾼들에게 떡을 먹이고 하루 쉬게 한다.
  그날 아침 한 번 알림.
- **나이떡** (레시피: 가루 2 + 토기 + 불 → 4개): 송편처럼 빚은 떡. "나이만큼 먹어야 한 살 더 먹는다."
- 이웃 먹이기 (msn_feed{id}): 머슴날에 곁(B["msn.reach"]m)의 이웃(주민)에게 나이떡을 건넨다 (이웃마다 한 해 한 번).
  · 이웃 마음 +1, 기쁨.
  · 그 뒤 B["msn.span"]일 동안 그 이웃은 품앗이를 청하면 지난 품을 안 갚았어도 와 주고 (pumasi → msn_willing),
    B["msn.long"]배 오래 일손을 보탠다 (msn_time).
- 기록: msn_fed(먹인 이웃 수), msn_heard.
"""
from ..config import B
from ..terrain import dist

CAKE = "나이떡"


class MeoseumnalSystem:
    COMMANDS = {"msn_feed": ("_cmd_msn_feed", True)}

    def msn_window(self):
        return self.season == "봄" and self.season_day()[0] <= int(B["msn.days"])

    def _msn_fed(self, p):
        d = getattr(p, "msn_feds", None)
        if not isinstance(d, dict):
            d = {}
            p.msn_feds = d
        return d

    def _msn_fresh(self, p, oid):
        d = self._msn_fed(p).get(str(oid))
        return d is not None and 0 <= self.day_no - int(d) < int(B["msn.span"])

    def msn_willing(self, p, o):
        """pumasi: 머슴날 떡 먹인 이웃은 품 빚이 있어도 와 준다."""
        return self._msn_fresh(p, o.id)

    def msn_time(self, p, o):
        """pumasi: 머슴날 떡 먹인 이웃은 오래 일손을 보탠다."""
        return B["msn.long"] if self._msn_fresh(p, o.id) else 1.0

    def _step_meoseumnal(self, dt):
        if not self.msn_window() or self.dark >= 0.15:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "_msn_heard", None) == self.day_no - self.season_day()[0]:
                continue
            p._msn_heard = self.day_no - self.season_day()[0]
            p.msn_heard = getattr(p, "msn_heard", 0) + 1
            p.say("이월 초하루, 머슴날이다. 한 해 농사를 앞두고 일꾼들에게 나이떡을 먹이고 하루 쉬게 하는 날. "
                  "가루로 나이떡을 빚어 이웃들에게 돌리자. 떡 얻어먹은 이웃은 올봄 품앗이에 기꺼이 와 준다.", "info")

    def _msn_near(self, p):
        best = None
        for o in self.people.values():
            if not o.bot or not o.alive or o is p or getattr(o, "waiting_train", False) or o.bot.role == "thief":
                continue
            if self._msn_fresh(p, o.id):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["msn.show"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _cmd_msn_feed(self, p, msg):
        o = self.people.get(msg.get("id")) if msg.get("id") is not None else self._msn_near(p)
        if not self.msn_window():
            return p.say("나이떡은 머슴날(이월 초하루 무렵)에 돌린다.") or True
        if o is None or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > B["msn.reach"]:
            return p.say("곁에 있는 이웃에게 건네자.") or True
        if self._msn_fresh(p, o.id):
            return p.say(f"{o.name}에게는 벌써 나이떡을 주었다.") or True
        if not p.inv.get(CAKE):
            return p.say("나이떡이 없다. 가루로 빚자.") or True
        p.take(CAKE)
        self._msn_fed(p)[str(o.id)] = self.day_no
        p.msn_fed = getattr(p, "msn_fed", 0) + 1
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        o.joy = max(getattr(o, "joy", 0.0), B["msn.joy"])
        nm = self.label_for(p, o) if hasattr(self, "label_for") else o.name
        p.say(f"{nm}에게 나이떡을 건넸다. \"아이고, 머슴날 떡이네! 올봄 일손 모자라면 언제든 부르게.\" 하며 오물오물 먹는다.", "good")
        return True

    def msn_eating(self, p):
        """오늘 나이떡 먹인 이웃 자리 [[x, y]] — 머리 위에 떡 그림."""
        if p.bot or not self.msn_window():
            return None
        out = []
        for k, d in self._msn_fed(p).items():
            o = self.people.get(int(k))
            if o is not None and o.alive and int(d) == self.day_no and dist(o.x, o.y, p.x, p.y) < 40:
                out.append([round(o.x, 1), round(o.y, 1)])
        return out or None

    def msn_view(self, p):
        """머슴날 [곁 이웃 id 또는 -1, x, y, 나이떡 수, 올해 먹인 수]."""
        if p.bot or not self.msn_window():
            return None
        o = self._msn_near(p)
        fed = sum(1 for k in self._msn_fed(p) if self._msn_fresh(p, k))
        if o is None:
            return [-1, 0, 0, int(p.inv.get(CAKE, 0)), fed]
        return [o.id, round(o.x, 1), round(o.y, 1), int(p.inv.get(CAKE, 0)), fed]
