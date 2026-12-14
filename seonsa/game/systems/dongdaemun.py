"""동대문 놀이 (육백여든셋째 장 "동대문 놀이").

- 곁(B["dmn.gather"]m)에 아는 이웃(봇)이 B["dmn.need"]명 넘게 모이면 낮에 동대문 놀이를 한다 (dmn_start, 하루 B["dmn.max"]판).
  내 앞 3m 에 두 아이가 마주 서서 두 손을 높이 맞잡아 "문"을 만든다 (그림으로만 있는 아이).
- 노래: "동동 동대문을 열어라" → "남남 남대문을 열어라" → "열두 시가 되면은" (한 줄 B["dmn.line"]초) →
  잠깐 뜸(B["dmn.hold_min"]~B["dmn.hold_max"]초, 그때그때 다름) → "문을 닫는다!" 하고 팔이 툭 내려온다.
- 문 밑을 걸어서 빠져나갈 때마다 한 번 (뛰어서 빠지면 반칙이라 안 센다). "열두 시가 되면은" 뒤 아슬아슬할 때 빠져나가면 두 번으로 친다.
- 문이 닫힐 때 문 안(앞뒤 B["dmn.half"]m·옆 B["dmn.wide"]m)에 있으면 갇힌다 → 진다 (이제 내가 문지기).
  B["dmn.goal"]번 빠져나가면 이긴다. B["dmn.len"]초가 지나면 그냥 끝(비김).
- p.dmn 은 저장하지 않는다. 기록: dmn_games, dmn_wins, dmn_caught, dmn_best(한 판 가장 많이 빠진 수).
"""
import math

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist

LINES = ("동동 동대문을 열어라", "남남 남대문을 열어라", "열두 시가 되면은", "문을 닫는다!")


class DongdaemunSystem:
    COMMANDS = {"dmn_start": ("_cmd_dmn_start", True)}

    def _dmn_mates(self, p):
        return [o for o in self.people.values() if o is not p and o.bot and o.alive and o.active and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["dmn.gather"]]

    def _dmn_left(self, p):
        return int(B["dmn.max"]) - (getattr(p, "dmn_today", 0) if getattr(p, "dmn_day", None) == self.day_no else 0)

    def _dmn_round(self, g, t0):
        g["t0"] = t0
        g["close"] = t0 + 3 * B["dmn.line"] + B["dmn.hold_min"] + self.rng.random() * max(0.0, B["dmn.hold_max"] - B["dmn.hold_min"])

    def _dmn_phase(self, g):
        """0~2 노래 줄, 3 "열두 시" 뒤 뜸(위험), 4 닫힌 뒤 쉼."""
        if self.t < g["t0"]:
            return 4
        if self.t >= g["close"]:
            return 4
        return min(3, int((self.t - g["t0"]) / B["dmn.line"]))

    def _dmn_inside(self, g, p):
        return abs(p.y - g["gy"]) < B["dmn.half"] and abs(p.x - g["gx"]) < B["dmn.wide"]

    def _cmd_dmn_start(self, p, msg):
        if getattr(p, "dmn", None):
            return p.say("벌써 하고 있다! 문 밑으로 빠져나가자.") or True
        if self.t % CYCLE >= DAY_LEN:
            return p.say("밤엔 못 논다. 낮에 하자.") or True
        if self._dmn_left(p) <= 0:
            return p.say("오늘은 실컷 놀았다. 목이 다 쉬었다.") or True
        mates = self._dmn_mates(p)
        if len(mates) < int(B["dmn.need"]):
            return p.say(f"동대문 놀이는 문 만들 아이가 있어야 한다. 아는 이웃 {int(B['dmn.need'])}명은 곁에 있어야지.") or True
        if getattr(p, "dmn_day", None) != self.day_no:
            p.dmn_day, p.dmn_today = self.day_no, 0
        p.dmn_today += 1
        p.dmn_games = getattr(p, "dmn_games", 0) + 1
        gx, gy = p.x, p.y + 3.0
        fires = [(f.x, f.y) for f in getattr(self, "fires", {}).values()]
        for k in range(16):   # 집·불가와 겹치지 않는 빈터에 문을 세운다
            a = 1.571 + k * 0.785 + (k // 8) * 0.39
            r = 4.0 + (k // 8) * 3.0
            cx, cy = p.x + math.cos(a) * r, p.y + math.sin(a) * r
            if all(dist(s.x, s.y, cx, cy) > B["dmn.clear"] for s in self.structs.values()) and all(dist(fx, fy, cx, cy) > B["dmn.clear"] for fx, fy in fires):
                gx, gy = cx, cy
                break
        g = {"gx": gx, "gy": gy, "side": 1 if p.y > gy else -1, "passes": 0, "until": self.t + B["dmn.len"], "mates": [o.id for o in mates[:4]], "rounds": 0}
        self._dmn_round(g, self.t + 1.0)
        p.dmn = g
        p.say(f"\"동대문 놀이 하자!\" 두 아이가 손을 높이 맞잡아 문을 만들었다. 노래가 끝나면 문이 닫힌다 — 갇히지 말고 {int(B['dmn.goal'])}번 빠져나가자!", "good")
        return True

    def _dmn_end(self, p, res, why):
        g = p.dmn
        p.dmn = None
        p.dmn_result = (res, self.t, round(g["gx"], 2), round(g["gy"], 2), g["passes"])
        p.dmn_best = max(getattr(p, "dmn_best", 0), g["passes"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["dmn.ease"] * (1.0 if res == 1 else 0.5))
        if res == 1:
            p.dmn_wins = getattr(p, "dmn_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["dmn.joy"])
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["dmn.hyang"])
            if p.dmn_wins == 1:
                self.chr_add(f"{p.name}이(가) 이웃 아이들과 동대문 놀이를 하며 한 번도 안 갇혔다")
        elif res == 0:
            p.dmn_caught = getattr(p, "dmn_caught", 0) + 1
        p.say(why, "good" if res == 1 else "")
        for oid in g["mates"]:
            o = self.people.get(oid)
            if o and o.alive and o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (1 if res == 1 else 0)
        o = self.people.get(g["mates"][0]) if g["mates"] else None
        if o and o.alive:
            o.say("아이 참, 또 빠져나갔네! 한 판 더!" if res == 1 else "잡았다! 이제 네가 문 해!" if res == 0 else "아이고 목 아파. 다음에 또 하자.")

    def _step_dongdaemun(self, dt):
        for p in self.people.values():
            g = getattr(p, "dmn", None)
            if not g:
                continue
            if not p.alive or not p.active or self.t % CYCLE >= DAY_LEN:
                p.dmn = None
                continue
            ph = self._dmn_phase(g)
            dx = p.y - g["gy"]   # 문 길은 위아래(남북)
            side = g["side"]
            if self._dmn_inside(g, p) and p.run and abs(p.mx) + abs(p.my) > 0:
                g["ran"] = True
            if abs(dx) > B["dmn.half"]:
                side = 1 if dx > 0 else -1
            if side != g["side"]:
                if g.get("ran"):
                    p.say("\"뛰면 반칙!\" 문지기 아이들이 깔깔댄다. 걸어서 빠져나가야 센다.", "warn")
                elif abs(p.x - g["gx"]) < B["dmn.wide"] and ph != 4:
                    k = 2 if ph == 3 else 1
                    g["passes"] += k
                    p.say("휙, 문 밑으로 빠져나갔다!" + (" 아슬아슬 — 두 번 쳐 준다!" if k == 2 else "") + f" ({g['passes']}/{int(B['dmn.goal'])})", "good" if k == 2 else "info")
                g["side"] = side
                g["ran"] = False
            if g["passes"] >= B["dmn.goal"]:
                self._dmn_end(p, 1, f"\"{int(B['dmn.goal'])}번이다!\" 문지기들이 팔이 아프다고 깔깔댄다. 한 번도 안 갇히고 이겼다! 어릴 적 운동장 같다.")
                continue
            if ph == 4 and self.t >= g["close"] and g["t0"] <= g["close"]:   # 막 닫혔다
                g["rounds"] += 1
                if self._dmn_inside(g, p):
                    self._dmn_end(p, 0, "\"문을 닫는다!\" 팔이 툭 내려와 꼭 갇혔다. 이제 내가 문지기다. 그래도 웃음이 난다.")
                    continue
                p.say("\"문을 닫는다!\" — 쿵. 휴, 밖이다. 노래가 다시 시작된다.", "info")
                self._dmn_round(g, self.t + B["dmn.rest"])
            if self.t >= g["until"]:
                self._dmn_end(p, -1, f"해가 기울도록 놀았다. {g['passes']}번 빠져나갔다. 다음엔 {int(B['dmn.goal'])}번 채우자.")

    def dmn_view(self, p):
        """[단계(-2 할 수 있음, 1 하는 중, 3 끝), 문 x, y, 노래 단계(0~3, 4 닫힘), 빠진 수, 목표, 남은 초, 결과(1 이김 0 갇힘 -1 비김), 이웃 수, 오늘 남은 판, 내 쪽(-1/1), 갇힌 자리면 1]."""
        if p.bot:
            return None
        left = self._dmn_left(p)
        g = getattr(p, "dmn", None)
        if g:
            return [1, round(g["gx"], 2), round(g["gy"], 2), self._dmn_phase(g), g["passes"], int(B["dmn.goal"]),
                    round(g["until"] - self.t, 1), None, len(g["mates"]), left, g["side"], 1 if self._dmn_inside(g, p) else 0]
        res = getattr(p, "dmn_result", None)
        if res and self.t - res[1] < 4.0:
            return [3, res[2], res[3], 4, res[4], int(B["dmn.goal"]), 0, res[0], 0, left, 0, 0]
        if self.t % CYCLE >= DAY_LEN or left <= 0:
            return None
        n = sum(1 for o in self.people.values() if o is not p and o.bot and o.alive and o.active and o.id in p.known
                and abs(o.x - p.x) <= B["dmn.gather"] and abs(o.y - p.y) <= B["dmn.gather"])
        if n < int(B["dmn.need"]):
            return None
        return [-2, None, None, 0, 0, int(B["dmn.goal"]), 0, None, n, left, 0, 0]
