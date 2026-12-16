"""쎄쎄쎄 (육백여든일곱째 장 "쎄쎄쎄").

- 곁(B["sss.reach"]m)에 아는 이웃(봇)이 있으면 낮에 마주 앉아 손뼉치기 (sss_start, 하루 B["sss.max"]판).
  "쎄쎄쎄 — 아침 바람 찬 바람에 울고 가는 저 기러기…"
- 이웃이 먼저 손뼉 장단을 보여 준다 (한 박 B["sss.beat"]초): 0 내 손 짝 · 1 마주 짝 · 2 무릎 탁.
  다 보여 주면 내 차례 — 같은 차례로 친다 (sss_hit{k}). 한 박이라도 틀리거나 B["sss.wait"]초 머뭇대면 진다 (꿀밤 한 대).
- 맞히면 장단이 한 박 늘어 다시 보여 준다. 처음 B["sss.start"]박, B["sss.goal"]박까지 맞히면 이긴다.
- 이기면 기쁨·정·외로움 덜기. 기록: sss_games, sss_wins, sss_best(가장 길게 맞힌 박).
"""
from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist

LYRIC = ("아침", "바람", "찬바람에", "울고", "가는", "저기러기", "우리", "선생", "계실", "적에", "엽서", "한장")


class SsessesseSystem:
    COMMANDS = {"sss_start": ("_cmd_sss_start", True), "sss_hit": ("_cmd_sss_hit", True)}

    def _sss_mate(self, p):
        best = None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["sss.reach"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _sss_left(self, p):
        return int(B["sss.max"]) - (getattr(p, "sss_today", 0) if getattr(p, "sss_day", None) == self.day_no else 0)

    def _sss_show(self, g):
        g["phase"], g["t0"], g["i"] = 0, self.t + B["sss.gap"], 0

    def _cmd_sss_start(self, p, msg):
        if getattr(p, "sss", None):
            return True
        if self.t % CYCLE >= DAY_LEN:
            return p.say("밤엔 손이 안 보인다. 낮에 하자.") or True
        if self._sss_left(p) <= 0:
            return p.say("손바닥이 얼얼하다. 오늘은 그만.") or True
        o = self._sss_mate(p)
        if not o:
            return p.say("쎄쎄쎄는 마주 앉을 아는 이웃이 곁에 있어야 한다.") or True
        if getattr(p, "sss_day", None) != self.day_no:
            p.sss_day, p.sss_today = self.day_no, 0
        p.sss_today += 1
        p.sss_games = getattr(p, "sss_games", 0) + 1
        seq = [self.rng.randrange(3) for _ in range(int(B["sss.start"]))]
        g = {"seq": seq, "mate": o.id, "name": o.name, "ox": p.x + 1.7, "oy": p.y, "last": -1, "lt": 0.0}
        self._sss_show(g)
        p.sss = g
        p.say(f"{o.name}와(과) 마주 앉아 두 손을 맞잡고 흔든다. \"쎄쎄쎄—!\" 장단을 잘 보고 똑같이 치자.", "good")
        return True

    def _cmd_sss_hit(self, p, msg):
        g = getattr(p, "sss", None)
        if not g or g["phase"] != 1:
            return True
        try:
            k = int(msg.get("k", -1))
        except (TypeError, ValueError):
            return True
        g["last"], g["lt"] = k, self.t
        if k != g["seq"][g["i"]]:
            self._sss_end(p, False, f"엇, 틀렸다! {g['name']}이(가) 깔깔대며 이마에 꿀밤을 콩. ({len(g['seq']) - 1}박까지 맞힘)")
            return True
        g["i"] += 1
        g["tl"] = self.t
        if g["i"] < len(g["seq"]):
            return True
        n = len(g["seq"])
        p.sss_best = max(getattr(p, "sss_best", 0), n)
        if n >= B["sss.goal"]:
            self._sss_end(p, True, f"{n}박을 한 번도 안 틀리고 짝짝짝! \"엽서 한 장 써 주세요—\" 끝까지 불렀다. 손바닥이 빨갛다.")
            return True
        g["seq"].append(self.rng.randrange(3))
        self._sss_show(g)
        p.say(f"맞았다! 한 박 늘려 간다 ({n + 1}박).", "info")
        return True

    def _sss_end(self, p, won, why):
        g = p.sss
        p.sss = None
        p.sss_result = (1 if won else 0, self.t, round(g["ox"], 2), round(g["oy"], 2), len(g["seq"]))
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["sss.ease"] * (1.0 if won else 0.5))
        o = self.people.get(g["mate"])
        if o and o.alive and o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (1 if won else 0)
        if won:
            p.sss_wins = getattr(p, "sss_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["sss.joy"])
            if p.sss_wins == 1:
                self.chr_add(f"{p.name}이(가) 이웃과 마주 앉아 쎄쎄쎄를 끝까지 불렀다")
        p.say(why, "good" if won else "")
        if o and o.alive:
            o.say("와아, 손이 척척 맞네!" if won else "히히, 내가 이겼다! 또 해!")

    def _step_ssessesse(self, dt):
        for p in self.people.values():
            g = getattr(p, "sss", None)
            if not g:
                continue
            if not p.alive or not p.active or dist(p.x, p.y, g["ox"], g["oy"]) > B["sss.away"]:
                p.sss = None
                continue
            if g["phase"] == 0:
                if self.t >= g["t0"] + len(g["seq"]) * B["sss.beat"]:
                    g["phase"], g["tl"] = 1, self.t
            elif self.t - g.get("tl", self.t) > B["sss.wait"]:
                self._sss_end(p, False, f"머뭇머뭇하다 박자를 놓쳤다. {g['name']}이(가) \"땡!\" 하고 이마에 꿀밤을 콩.")

    def sss_view(self, p):
        """[단계(-2 할 수 있음, 1 하는 중, 3 끝), 이웃 x, y, 차례(0 보여 줌, 1 내 차례), 지금 보여 주는 장단(-1 없음), 박 수, 내가 친 수,
        결과(1/0), 오늘 남은 판, 내가 마지막 친 것, 친 지 초, 노랫말 자리, 다음 칠 것(내 차례일 때)]."""
        if p.bot:
            return None
        left = self._sss_left(p)
        g = getattr(p, "sss", None)
        if g:
            cur, word = -1, -1
            if g["phase"] == 0 and self.t >= g["t0"]:
                k = int((self.t - g["t0"]) / B["sss.beat"])
                if 0 <= k < len(g["seq"]) and (self.t - g["t0"]) - k * B["sss.beat"] < B["sss.beat"] * 0.7:
                    cur, word = g["seq"][k], k % len(LYRIC)
            elif g["phase"] == 1:
                word = g["i"] % len(LYRIC)
            nxt = g["seq"][g["i"]] if g["phase"] == 1 and g["i"] < len(g["seq"]) else -1
            return [1, round(g["ox"], 2), round(g["oy"], 2), g["phase"], cur, len(g["seq"]), g["i"], None, left,
                    g["last"], round(self.t - g["lt"], 2), word, nxt]
        res = getattr(p, "sss_result", None)
        if res and self.t - res[1] < 4.0:
            return [3, res[2], res[3], 0, -1, res[4], 0, res[0], left, -1, 9, -1, -1]
        if self.t % CYCLE >= DAY_LEN or left <= 0 or not self._sss_mate(p):
            return None
        return [-2, None, None, 0, -1, 0, 0, None, left, -1, 9, -1, -1]
