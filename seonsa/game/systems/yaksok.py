"""약속 (사백여든여섯째 장 "약속").

- 낮에 아는 주민 곁(B["yak.near"]m)에 있으면 하루 한 번 B["yak.chance"] 확률로 주민이 약속을 청한다:
  "내일 한낮에 ○○에서 만나자" (곁의 이름 붙은 땅이 있으면 그곳, 없으면 지금 이 자리).
  - 받아들이거나(yak_ok) 다음으로 미룬다(yak_no). 받지 않은 약속은 그날이 지나면 사라진다.
- 약속한 날 한낮(B["yak.start"]~B["yak.end"], 낮 길이에 대한 비율)에 주민은 그 자리로 간다.
  - 둘 다 그 자리(B["yak.r"]m)에 있으면 약속을 지킨 것: 주민이 조가비 B["yak.gift"]를 주고 기뻐한다 (yak_kept).
  - 때를 넘기면 주민은 기다리다 돌아간다. 서운해한다 (yak_broken) — 별명(485장)이 붙을 수도 있다.
- 기록: yak(지금 약속), yak_day(청한 날), yak_made, yak_kept, yak_broken.
"""
from ..config import B
from ..terrain import DAY_LEN, dist


class YaksokSystem:
    COMMANDS = {"yak_ok": ("_cmd_yak_ok", True), "yak_no": ("_cmd_yak_no", True)}

    def _yak_window(self):
        return B["yak.start"] * DAY_LEN, B["yak.end"] * DAY_LEN

    def yak_view(self, p):
        y = getattr(p, "yak", None)
        if not y:
            return None
        s, e = self._yak_window()
        go = 1 if (y.get("ok") and self.day_no == y["day"] and self.tod < e) else 0
        return [y["bot"], y["bname"], y["x"], y["y"], y["where"], y["day"], 1 if y.get("ok") else 0, go]

    def _yak_bot(self, y):
        o = self.people.get(y["bot"])
        return o if o and o.alive and o.bot else None

    def _yak_clear(self, p):
        p.yak = None
        if getattr(p, "_yak_gather", False):
            p.gather_until = 0.0
            p._yak_gather = False

    def _step_yaksok(self, dt):
        self._yak_acc = getattr(self, "_yak_acc", 0.0) + dt
        if self._yak_acc < 3.0:
            return
        self._yak_acc = 0.0
        s, e = self._yak_window()
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            y = getattr(p, "yak", None)
            if y:
                o = self._yak_bot(y)
                if not o:
                    self._yak_clear(p)
                    continue
                if not y.get("ok"):
                    if self.day_no >= y["day"]:
                        self._yak_clear(p)   # 받지 않은 약속은 그냥 사라진다
                    continue
                if self.day_no > y["day"] or (self.day_no == y["day"] and self.tod >= e):
                    p.yak_broken = getattr(p, "yak_broken", 0) + 1
                    if o.bot and isinstance(getattr(o.bot, "helped", None), dict):
                        o.bot.helped[p.id] = max(0, o.bot.helped.get(p.id, 0) - 2)
                    p.say(f"{o.name}이(가) '{y['where']}'에서 한참 기다리다 돌아갔다. 약속을 어겼다... 서운해할 것이다.", "bad")
                    self._yak_clear(p)
                    continue
                if self.day_no == y["day"] and self.tod >= s:
                    if o.bot and getattr(o.bot, "listen_to", None) is None:
                        o.bot.listen_to = p.id
                    p.gather_until = self.t + 30.0
                    p.gather_at = (y["x"], y["y"])
                    p._yak_gather = True
                    if dist(p.x, p.y, y["x"], y["y"]) <= B["yak.r"] and dist(o.x, o.y, y["x"], y["y"]) <= B["yak.r"] + 1.5:
                        p.yak_kept = getattr(p, "yak_kept", 0) + 1
                        n = int(B["yak.gift"])
                        if n > 0:
                            p.inv["조가비"] = p.inv.get("조가비", 0) + n
                        p.joy = max(getattr(p, "joy", 0.0), B["yak.joy"])
                        if o.bot and isinstance(getattr(o.bot, "helped", None), dict):
                            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 3
                        p.say(f"{o.name}: \"정말 왔구나! 약속 지키는 사람은 귀하지.\" — 조가비 {n}개를 건네준다.", "good")
                        self._yak_clear(p)
                continue
            # 새 약속: 낮, 아는 주민 곁, 하루 한 번
            if self.dark > 0.3 or getattr(p, "yak_day", None) == self.day_no or self.tod > e:
                continue
            o = None
            for q in self.people.values():
                if q.bot and q.alive and q.active and not q.downed and dist(q.x, q.y, p.x, p.y) <= B["yak.near"] \
                        and not (q.action and q.action.get("kind") == "sleep"):
                    o = q
                    break
            if not o:
                continue
            p.yak_day = self.day_no
            if self.rng.random() >= B["yak.chance"]:
                continue
            near = self.plc_near(p.x, p.y, B["yak.place"]) if hasattr(self, "plc_near") else None
            if near:
                x, yy, where = near[1]["x"], near[1]["y"], near[1]["name"]
            else:
                x, yy, where = round(p.x, 1), round(p.y, 1), "바로 이 자리"
            p.yak = {"bot": o.id, "bname": o.name, "x": x, "y": yy, "where": where, "day": self.day_no + 1, "ok": False}
            p.say(f"{o.name}: \"내일 한낮에 '{where}'에서 만나지 않겠어? 줄 게 있어.\"", "info")

    def _cmd_yak_ok(self, p, msg):
        y = getattr(p, "yak", None)
        if not y or y.get("ok"):
            return p.say("받아들일 약속이 없다.")
        y["ok"] = True
        p.yak_made = getattr(p, "yak_made", 0) + 1
        p.say(f"{y['bname']}와(과) 약속했다: 내일 한낮, '{y['where']}'. 잊지 말자.", "good")
        return True

    def _cmd_yak_no(self, p, msg):
        y = getattr(p, "yak", None)
        if not y or y.get("ok"):
            return p.say("거절할 약속이 없다.")
        self._yak_clear(p)
        p.say(f"{y['bname']}에게 다음에 보자고 했다. 괜찮다며 웃는다.", "info")
        return True
