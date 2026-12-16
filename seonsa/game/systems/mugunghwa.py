"""무궁화 꽃이 피었습니다 (오백둘째 장 "무궁화").

- 낮에 아는 주민이 곁(B["mgh.gather"]m)에 있으면 판을 연다 (mgh_open). 주민 하나가 술래로 B["mgh.dist"]m 앞에 돌아서고,
  다른 주민들은 나와 나란히 선다. 하루 B["mgh.daily"]판.
- 술래가 "무·궁·화·꽃·이·피·었·습·니·다"를 외치는 동안 걸어서 다가간다 (그냥 걷기). 글자마다 빠르기가 들쭉날쭉하다.
  - 다 외치면 술래가 돌아본다 (B["mgh.look"]초). 그때 B["mgh.move"]m 넘게 움직이면 잡힌다 (진다).
  - 술래가 외치는 동안 B["mgh.touch"]m 안에 닿으면 술래 등을 친다: 이긴다!
- 주민 달리기꾼도 함께 다가간다. 돌아볼 때 B["mgh.slip"] 확률로 움찔해 잡히고, 먼저 닿으면 그 판은 주민이 이긴다.
- 이기면 기쁨·조가비 B["mgh.prize"], 주민과 조금 가까워진다. B["mgh.time"]초가 지나면 흐지부지 끝난다.
- 기록: w.mgh(지금 판, 저장 안 함), mgh_day[날, 판 수], mgh_plays, mgh_wins.
"""
import math

from ..config import B
from ..terrain import dist

SYL = "무궁화꽃이피었습니다"


class MugunghwaSystem:
    COMMANDS = {"mgh_open": ("_cmd_mgh_open", True)}

    def _mgh_bots(self, p):
        return [o for o in self.people.values() if o.bot and o.alive and o.active and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["mgh.gather"]]

    def mgh_can(self, p):
        if getattr(self, "mgh", None) or self.dark > 0.4:
            return 0
        d0 = getattr(p, "mgh_day", None)
        if d0 and d0[0] == self.day_no and d0[1] >= B["mgh.daily"]:
            return 0
        return len(self._mgh_bots(p))

    def mgh_view(self, p):
        g = getattr(self, "mgh", None)
        if not g or g["host"] != p.id:
            return None
        it = self.people.get(g["it"])
        return [g["phase"], g["syl"], it.x if it else 0, it.y if it else 0, it.name if it else "",
                round(dist(p.x, p.y, it.x, it.y), 1) if it else 0]

    def _cmd_mgh_open(self, p, msg):
        if getattr(self, "mgh", None):
            return p.say("벌써 하고 있다.")
        if self.dark > 0.4:
            return p.say("어두워서 술래가 안 보인다.")
        d0 = getattr(p, "mgh_day", None)
        n = d0[1] if d0 and d0[0] == self.day_no else 0
        if n >= B["mgh.daily"]:
            return p.say("오늘은 다리가 후들거린다. 내일 하자.")
        bots = self._mgh_bots(p)
        if not bots:
            return p.say("같이 놀 이웃이 곁에 없다.")
        p.mgh_day = [self.day_no, n + 1]
        it = bots[int(self.rng.random() * len(bots)) % len(bots)]
        ang = self._mgh_dir(p)   # 집·울타리가 가로막지 않는 쪽으로
        ux, uy = math.cos(ang), math.sin(ang)
        it.x, it.y = p.x + ux * B["mgh.dist"], p.y + uy * B["mgh.dist"]
        runners = [o for o in bots if o is not it][:3]
        for k, o in enumerate(runners):
            s = (k // 2 + 1) * 1.6 * (1 if k % 2 == 0 else -1)
            o.x, o.y = p.x - uy * s, p.y + ux * s
        self.mgh = {"host": p.id, "it": it.id, "runners": [o.id for o in runners], "out": [], "pin": {str(o.id): [o.x, o.y] for o in [it] + runners}, "phase": "chant", "syl": 0,
                    "next": self.t + self._mgh_gap(), "look_until": 0.0, "snap": [p.x, p.y], "end": self.t + B["mgh.time"]}
        p.mgh_plays = getattr(p, "mgh_plays", 0) + 1
        p.say(f"{it.name}이(가) 저만치 나무에 얼굴을 묻는다. \"무궁화 꽃이…\" 살금살금 다가가자. 돌아볼 땐 꼼짝 말기!", "good")
        return True

    def _mgh_dir(self, p):
        D = B["mgh.dist"]
        near = [s for s in self.structs.values() if dist(s.x, s.y, p.x, p.y) <= D + 4]
        best, bs = -math.pi / 2, -1.0
        for k in range(8):
            a = -math.pi / 2 + k * math.pi / 4
            ux, uy = math.cos(a), math.sin(a)
            m = 99.0
            for s in near:
                t = max(0.0, min(D, (s.x - p.x) * ux + (s.y - p.y) * uy))
                m = min(m, dist(s.x, s.y, p.x + ux * t, p.y + uy * t))
            if m > bs + 0.5:
                best, bs = a, m
        return best

    def _mgh_gap(self):
        lo, hi = B["mgh.fast"], B["mgh.slow"]
        return lo + (hi - lo) * self.rng.random()

    def _mgh_end(self, g, who, line):
        self.mgh = None
        p = self.people.get(g["host"])
        if not p:
            return
        for pid in [g["it"]] + g["runners"]:
            o = self.people.get(pid)
            if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict) and who != "none":
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        if who == "me":
            p.mgh_wins = getattr(p, "mgh_wins", 0) + 1
            n = int(B["mgh.prize"])
            if n > 0:
                p.inv["조가비"] = p.inv.get("조가비", 0) + n
            p.joy = max(getattr(p, "joy", 0.0), B["mgh.joy"])
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(p, B["mgh.lonely"])
            p.say(f"{line} (조가비 {n})", "good")
        else:
            p.say(line, "info")

    def _step_mugunghwa(self, dt):
        g = getattr(self, "mgh", None)
        if not g:
            return
        p = self.people.get(g["host"])
        it = self.people.get(g["it"])
        if not p or not p.alive or not p.active or not it or not it.alive:
            return self._mgh_end(g, "none", "판이 흐지부지 끝났다.")
        if self.t >= g["end"] or self.dark > 0.5 or dist(p.x, p.y, it.x, it.y) > B["mgh.dist"] + 12:
            return self._mgh_end(g, "none", "다들 지쳐서 판을 접었다.")
        for k, xy in g["pin"].items():   # 술래·달리기꾼은 판 위 자리에 (주민 걸음에 휩쓸리지 않게)
            o = self.people.get(int(k))
            if o:
                o.x, o.y = xy
        if g["phase"] == "chant":
            if dist(p.x, p.y, it.x, it.y) <= B["mgh.touch"]:
                return self._mgh_end(g, "me", f"\"…피었습—\" 탁! {it.name}의 등을 쳤다! 다들 와 하고 흩어진다. 이겼다!")
            for rid in g["runners"]:
                o = self.people.get(rid)
                if not o or rid in g["out"]:
                    continue
                d = dist(o.x, o.y, it.x, it.y)
                if d <= B["mgh.touch"]:
                    return self._mgh_end(g, "bot", f"{o.name}이(가) 먼저 {it.name}의 등을 쳤다! 아깝다.")
                step = min(d, B["mgh.bot_speed"] * dt)
                o.x += (it.x - o.x) / d * step
                o.y += (it.y - o.y) / d * step
                g["pin"][str(rid)] = [o.x, o.y]
            if self.t >= g["next"]:
                g["syl"] += 1
                if g["syl"] >= len(SYL):
                    g["phase"] = "look"
                    g["look_until"] = self.t + B["mgh.look"]
                    g["snap"] = [p.x, p.y]
                    for rid in g["runners"]:
                        o = self.people.get(rid)
                        if o and rid not in g["out"] and self.rng.random() < B["mgh.slip"]:
                            g["out"].append(rid)
                            p.say(f"{it.name}: \"{o.name}, 움직였어!\" {o.name}이(가) 혀를 내밀며 나간다.", "info")
                else:
                    g["next"] = self.t + self._mgh_gap()
            return
        # look
        if dist(p.x, p.y, g["snap"][0], g["snap"][1]) > B["mgh.move"]:
            return self._mgh_end(g, "bot", f"{it.name}: \"{p.name}, 움직였지!\" 들켰다. 하하, 다음 판에!")
        if self.t >= g["look_until"]:
            g["phase"], g["syl"] = "chant", 0
            g["next"] = self.t + self._mgh_gap()
