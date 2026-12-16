"""스무고개 (오백마흔넷째 장 "스무고개").

- 곁의 아는 주민(B["sgg.reach"]m)에게 스무고개를 청한다 (sgg_open{id}, 주민마다 하루 B["sgg.daily"]판).
  주민이 THINGS 가운데 하나를 속으로 정한다.
- 묻기 (sgg_ask{q}): QUESTIONS 의 예/아니오 물음. 한 번 물을 때마다 고개 하나.
- 맞히기 (sgg_guess{name}): 맞으면 이긴다. 틀리면 고개 하나를 쓴 셈.
- 스무 고개를 넘기면 진다 ("에이, 그것도 몰라? ○○였지!").
- 이기면 정 +1, B["sgg.fast"]고개 안에 맞히면 정 +2 와 조가비 B["sgg.prize"].
  주민이 많이 알수록(이긴 판이 쌓일수록) 이웃이 감탄한다: sgg_wins, sgg_best(가장 적은 고개).
- 판은 저장하지 않는다 (p.sgg). 주민이 멀어지면(B["sgg.reach"]×4) 판이 깨진다.
"""
from ..config import B
from ..terrain import dist

# 물음: (id, 말)
QUESTIONS = (
    ("alive", "살아 있는 거야?"), ("eat", "먹을 수 있어?"), ("big", "사람보다 커?"), ("water", "물에서 나?"),
    ("metal", "쇠붙이야?"), ("burn", "불에 타?"), ("tool", "연장이야?"), ("fly", "날 수 있어?"), ("green", "풀빛이야?"),
)
# 것: 가진 성질
THINGS = {
    "호랑이": {"alive", "big"}, "멧돼지": {"alive", "big"}, "토끼": {"alive", "eat"}, "꿩": {"alive", "eat", "fly"},
    "참새": {"alive", "fly"}, "물고기": {"alive", "eat", "water"}, "개구리": {"alive", "water", "green"},
    "가재": {"alive", "eat", "water"}, "잠자리": {"alive", "fly"}, "메뚜기": {"alive", "eat", "fly", "green"},
    "소나무": {"alive", "big", "burn", "green"}, "쑥": {"alive", "eat", "burn", "green"}, "도토리": {"eat", "burn"},
    "감자": {"eat"}, "미역": {"eat", "water", "green"}, "조가비": {"water"}, "돌도끼": {"tool"},
    "괭이": {"tool", "metal"}, "청동검": {"metal"}, "솥": {"metal", "big"}, "장작": {"burn"},
    "바구니": {"burn"}, "연": {"burn", "fly"}, "뗏목": {"water", "burn", "big"}, "열차": {"metal", "big"},
    "구름": {"big", "fly", "water"}, "돌": set(),
}
NAMES = sorted(THINGS)


class SeumugogaeSystem:
    COMMANDS = {"sgg_open": ("_cmd_sgg_open", True), "sgg_ask": ("_cmd_sgg_ask", True), "sgg_guess": ("_cmd_sgg_guess", True)}

    def _sgg_cands(self, g):
        out = []
        for n in NAMES:
            if n in g["wrong"]:
                continue
            if all((q in THINGS[n]) == yes for q, yes in g["ans"]):
                out.append(n)
        return out

    def sgg_can(self, p):
        if p.bot or getattr(p, "sgg", None):
            return None
        days = getattr(p, "sgg_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d0 = days.get(str(o.id))
            if d0 and d0[0] == self.day_no and d0[1] >= B["sgg.daily"]:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_sgg_open(self, p, msg):
        if getattr(p, "sgg", None):
            return p.say("벌써 스무고개 중이다.") or True
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["sgg.reach"]:
            return p.say("같이 할 이웃이 곁에 없다.") or True
        days = dict(getattr(p, "sgg_day", None) or {})
        d0 = days.get(str(o.id))
        n = d0[1] if d0 and d0[0] == self.day_no else 0
        if n >= B["sgg.daily"]:
            return p.say(f"{o.name}: \"머리 아파. 내일 또 하자.\"", "info") or True
        days[str(o.id)] = [self.day_no, n + 1]
        p.sgg_day = days
        p.sgg = {"bot": o.id, "bname": o.name, "thing": self.rng.choice(NAMES), "ans": [], "wrong": [], "n": 0}
        p.sgg_plays = getattr(p, "sgg_plays", 0) + 1
        p.say(f"{o.name}: \"좋아, 하나 생각했어. 스무 고개 안에 맞혀 봐!\" (예/아니오로 물어보자)", "info")
        return True

    def _sgg_end(self, p, won):
        g = p.sgg
        p.sgg = None
        o = self.people.get(g["bot"])
        if not won:
            p.say(f"{g['bname']}: \"스무 고개 넘었다! 정답은 {g['thing']}! 헤헤.\"", "info")
            return
        p.sgg_wins = getattr(p, "sgg_wins", 0) + 1
        best = getattr(p, "sgg_best", 0)
        if not best or g["n"] < best:
            p.sgg_best = g["n"]
        fast = g["n"] <= B["sgg.fast"]
        if o and o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (2 if fast else 1)
        p.joy = max(getattr(p, "joy", 0.0), B["sgg.joy"])
        line = f"{g['bname']}: \"맞았어, {g['thing']}! {g['n']}고개 만에?\""
        if fast:
            got = p.add("조가비", int(B["sgg.prize"]))
            if got:
                p.out.append({"k": "got", "m": f"+조가비 {got}", "item": "조가비"})
            line += " 혀를 내두르며 조가비를 건넨다."
        p.say(line, "good")

    def _sgg_live(self, p):
        g = getattr(p, "sgg", None)
        if not g:
            return None
        o = self.people.get(g["bot"])
        if not o or not o.alive or not o.active or dist(o.x, o.y, p.x, p.y) > B["sgg.reach"] * 4:
            p.sgg = None
            p.say("이웃이 가 버려서 스무고개가 흐지부지됐다.", "info")
            return None
        return g

    def _cmd_sgg_ask(self, p, msg):
        g = self._sgg_live(p)
        if not g:
            return p.say("스무고개 중이 아니다.") or True
        q = msg.get("q")
        text = dict(QUESTIONS).get(q)
        if not text or any(a[0] == q for a in g["ans"]):
            return p.say("그건 물어볼 수 없다.") or True
        yes = q in THINGS[g["thing"]]
        g["ans"].append([q, yes])
        g["n"] += 1
        p.say(f"\"{text}\" — {g['bname']}: \"{'응!' if yes else '아니.'}\" ({g['n']}고개)", "info")
        if g["n"] >= B["sgg.max"]:
            self._sgg_end(p, False)
        return True

    def _cmd_sgg_guess(self, p, msg):
        g = self._sgg_live(p)
        if not g:
            return p.say("스무고개 중이 아니다.") or True
        name = msg.get("name")
        if name not in THINGS:
            return p.say("그런 건 없다.") or True
        g["n"] += 1
        if name == g["thing"]:
            self._sgg_end(p, True)
            return True
        g["wrong"].append(name)
        p.say(f"\"{name}?\" — {g['bname']}: \"땡! 아니야.\" ({g['n']}고개)", "info")
        if g["n"] >= B["sgg.max"]:
            self._sgg_end(p, False)
        return True

    def sgg_view(self, p):
        g = getattr(p, "sgg", None)
        if not g:
            return None
        cands = self._sgg_cands(g)
        asked = {a[0] for a in g["ans"]}
        qs = [[q, t, sum(1 for n in cands if q in THINGS[n])] for q, t in QUESTIONS if q not in asked]
        return [g["bot"], g["bname"], g["n"], int(B["sgg.max"]), [[dict(QUESTIONS)[q], 1 if y else 0] for q, y in g["ans"]], cands, qs]
