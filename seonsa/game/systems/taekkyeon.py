"""택견 (육백여든다섯째 장 "택견").

- 곁(B["tkg.gather"]m)에 아는 이웃(봇)이 있으면 낮에 택견 한판 (tkg_start, 하루 B["tkg.max"]판). 이웃이 맞서서 품을 밟는다.
- 상대는 B["tkg.idle_min"]~B["tkg.idle_max"]초 품을 밟다 "이크!" 하고 발을 든다 — 높은 발(얼굴) 또는 낮은 발(발목 걸기).
  B["tkg.wind"]초 뒤 발이 날아온다. 그 사이에 높은 발이면 숙이기(tkg_duck), 낮은 발이면 발 들기(tkg_lift).
  가끔(B["tkg.feint"]) 속임 발: 반쯤 들다 높낮이를 바꾼다 — 너무 일찍 움직이면 속는다 (발이 닿을 때 마지막으로 고른 것으로 친다).
- 잘 피하면 B["tkg.window"]초 동안 빈틈 — 곁치기(tkg_strike)로 한 점. 빈틈 아닐 때 치면 헛발질이라 상대가 한 점.
  맞으면 상대가 한 점. 점수가 오를수록 발이 빨라진다. B["tkg.points"]점 먼저 내면 이긴다.
- 이기면 기쁨·정. B["tkg.master"]번 이기면 택견꾼: 몸이 기억해서 짐승이 덮칠 때 B["tkg.dodge"] 확률로 품밟기로 몸을 틀어 피한다
  (armor.beast_hit 이 tkg_dodge 를 부른다).
- p.tkg 는 저장하지 않는다. 기록: tkg_games, tkg_wins, tkg_dodges.
"""
import math

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist


class TaekkyeonSystem:
    COMMANDS = {"tkg_start": ("_cmd_tkg_start", True), "tkg_duck": ("_cmd_tkg_duck", True),
                "tkg_lift": ("_cmd_tkg_lift", True), "tkg_strike": ("_cmd_tkg_strike", True)}

    def _tkg_mates(self, p):
        return [o for o in self.people.values() if o is not p and o.bot and o.alive and o.active and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["tkg.gather"]]

    def _tkg_left(self, p):
        return int(B["tkg.max"]) - (getattr(p, "tkg_today", 0) if getattr(p, "tkg_day", None) == self.day_no else 0)

    def _tkg_wind(self, g):
        return B["tkg.wind"] * max(0.55, 1.0 - B["tkg.faster"] * (g["me"] + g["op"]))

    def _tkg_next(self, g):
        g["atk"] = None
        g["next"] = self.t + B["tkg.idle_min"] + self.rng.random() * max(0.0, B["tkg.idle_max"] - B["tkg.idle_min"])

    def _cmd_tkg_start(self, p, msg):
        if getattr(p, "tkg", None):
            return p.say("벌써 맞서 있다! 상대 발을 봐라.") or True
        if self.t % CYCLE >= DAY_LEN:
            return p.say("밤엔 발이 안 보인다. 낮에 하자.") or True
        if self._tkg_left(p) <= 0:
            return p.say("오늘은 다리가 후들거린다. 내일 하자.") or True
        mates = self._tkg_mates(p)
        if not mates:
            return p.say("택견은 맞설 이웃이 있어야 한다. 아는 이웃 곁에서 하자.") or True
        if getattr(p, "tkg_day", None) != self.day_no:
            p.tkg_day, p.tkg_today = self.day_no, 0
        p.tkg_today += 1
        p.tkg_games = getattr(p, "tkg_games", 0) + 1
        o = mates[0]
        g = {"ox": p.x + 2.2, "oy": p.y, "me": 0, "op": 0, "atk": None, "next": 0.0, "win": 0.0, "mate": o.id, "name": o.name}
        self._tkg_next(g)
        g["next"] = self.t + 2.0
        p.tkg = g
        p.say(f"{o.name}와(과) 마주 서서 품을 밟는다. 으쓱으쓱… \"이크!\" 하면 발이 온다 — 높은 발은 숙이고, 낮은 발은 발을 들자. 피하면 곁치기! {int(B['tkg.points'])}점 먼저.", "good")
        return True

    def _tkg_pick(self, p, h):
        g = getattr(p, "tkg", None)
        if not g or not g["atk"]:
            return True
        g["atk"]["pick"] = h
        return True

    def _cmd_tkg_duck(self, p, msg):
        return self._tkg_pick(p, 0)

    def _cmd_tkg_lift(self, p, msg):
        return self._tkg_pick(p, 1)

    def _cmd_tkg_strike(self, p, msg):
        g = getattr(p, "tkg", None)
        if not g:
            return True
        if self.t < g["win"]:
            g["win"] = 0.0
            g["me"] += 1
            p.say(f"곁치기! 빈틈을 파고들어 {g['name']}의 어깨를 툭 밀었다. ({g['me']}:{g['op']})", "good")
            self._tkg_check(p, g)
            return True
        g["op"] += 1
        p.say(f"헛발질! 빈틈도 없는데 발을 뻗다 되레 걸렸다. ({g['me']}:{g['op']})", "warn")
        self._tkg_next(g)
        self._tkg_check(p, g)
        return True

    def _tkg_check(self, p, g):
        if g["me"] >= B["tkg.points"]:
            self._tkg_end(p, True)
        elif g["op"] >= B["tkg.points"]:
            self._tkg_end(p, False)

    def _tkg_end(self, p, won):
        g = p.tkg
        p.tkg = None
        p.tkg_result = (1 if won else 0, self.t, round(g["ox"], 2), round(g["oy"], 2), g["me"], g["op"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["tkg.ease"] * (1.0 if won else 0.5))
        o = self.people.get(g["mate"])
        if o and o.alive and o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (1 if won else 0)
        if not won:
            p.say(f"{g['name']}의 발이 더 빨랐다. {g['me']}:{g['op']}. 숨이 턱에 찬다. 다음엔 발을 끝까지 보자.", "")
            if o and o.alive:
                o.say("허허, 아직 품이 엉성해. 또 해 보세.")
            return
        p.tkg_wins = getattr(p, "tkg_wins", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["tkg.joy"])
        if p.tkg_wins == int(B["tkg.master"]):
            p.say(f"이겼다! {g['me']}:{g['op']}. 이제 품밟기가 몸에 붙었다 — 택견꾼이다. 짐승이 덮쳐도 몸이 먼저 틀어 피할 것 같다.", "good")
            self.chr_add(f"{p.name}이(가) 택견 품밟기를 몸에 익혔다")
        else:
            p.say(f"이겼다! {g['me']}:{g['op']}. 으쓱으쓱 품을 밟다 곁치기 한 방. 몸이 가볍다.", "good")
        if o and o.alive:
            o.say("이크, 졌네! 발이 제법이야.")

    def _step_taekkyeon(self, dt):
        for p in self.people.values():
            g = getattr(p, "tkg", None)
            if not g:
                continue
            if not p.alive or not p.active or self.t % CYCLE >= DAY_LEN or dist(p.x, p.y, g["ox"], g["oy"]) > B["tkg.away"]:
                p.tkg = None
                if p.alive and p.active:
                    p.say("택견판을 떠났다.", "info")
                continue
            a = g["atk"]
            if a is None:
                if self.t >= g["next"] and self.t >= g["win"]:
                    w = self._tkg_wind(g)
                    h = 0 if self.rng.random() < 0.5 else 1
                    feint = self.rng.random() < B["tkg.feint"]
                    g["atk"] = {"h": h, "hit": self.t + w, "flip": self.t + w * 0.5 if feint else None, "pick": -1, "len": w}
                continue
            if a["flip"] is not None and self.t >= a["flip"]:
                a["flip"] = None
                a["h"] = 1 - a["h"]
            if self.t >= a["hit"]:
                if a["pick"] == a["h"]:
                    g["win"] = self.t + B["tkg.window"]
                    p.say("휙! " + ("고개를 숙이자 발이 머리 위로 지나갔다." if a["h"] == 0 else "발을 들자 발이 발목 밑을 쓸고 지나갔다.") + " 빈틈이다 — 곁치기!", "info")
                    self._tkg_next(g)
                    g["next"] = max(g["next"], g["win"] + 0.4)
                else:
                    g["op"] += 1
                    p.say(("\"이크!\" 얼굴 앞에 발이 탁 멈췄다. 한 점 내줬다." if a["h"] == 0 else "\"에크!\" 발목이 걸려 휘청. 한 점 내줬다.") + f" ({g['me']}:{g['op']})", "warn")
                    self._tkg_next(g)
                    self._tkg_check(p, g)

    def tkg_dodge(self, p, dmg):
        """armor.beast_hit 가 부른다: 택견꾼은 짐승이 덮칠 때 가끔 몸을 틀어 피한다."""
        if dmg <= 0 or getattr(p, "tkg_wins", 0) < B["tkg.master"] or p.stamina < B["tkg.stamina"]:
            return dmg
        if self.rng.random() >= B["tkg.dodge"]:
            return dmg
        p.stamina = max(0.0, p.stamina - B["tkg.stamina"])
        p.tkg_dodges = getattr(p, "tkg_dodges", 0) + 1
        p.out.append({"k": "good", "m": "품밟기로 몸을 휙 틀었다 — 짐승이 허공을 물었다! (택견)"})
        return 0.0

    def tkg_view(self, p):
        """[단계(-2 할 수 있음, 1 하는 중, 3 끝), 상대 x, y, 내 점, 상대 점, 발(-1 없음, 0 높은, 1 낮은), 발 닿기까지 초, 내가 고른 것,
        빈틈 남은 초, 결과(1/0), 이긴 수, 오늘 남은 판, 발 드는 전체 초]."""
        if p.bot:
            return None
        left = self._tkg_left(p)
        g = getattr(p, "tkg", None)
        if g:
            a = g["atk"]
            return [1, round(g["ox"], 2), round(g["oy"], 2), g["me"], g["op"], a["h"] if a else -1, round(max(0.0, a["hit"] - self.t), 2) if a else 0,
                    a["pick"] if a else -1, round(max(0.0, g["win"] - self.t), 2), None, getattr(p, "tkg_wins", 0), left, round(a["len"], 2) if a else 0]
        res = getattr(p, "tkg_result", None)
        if res and self.t - res[1] < 4.0:
            return [3, res[2], res[3], res[4], res[5], -1, 0, -1, 0, res[0], getattr(p, "tkg_wins", 0), left, 0]
        if self.t % CYCLE >= DAY_LEN or left <= 0:
            return None
        if not any(o is not p and o.bot and o.alive and o.active and o.id in p.known
                   and abs(o.x - p.x) <= B["tkg.gather"] and abs(o.y - p.y) <= B["tkg.gather"] for o in self.people.values()):
            return None
        return [-2, None, None, 0, 0, -1, 0, -1, 0, None, getattr(p, "tkg_wins", 0), left, 0]
