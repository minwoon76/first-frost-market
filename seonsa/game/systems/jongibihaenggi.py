"""종이비행기 (팔백마흔여덟째 장 "종이비행기").

- 종이비행기(레시피: 한지 1 → 2): 한지를 반 접고 날개를 접어 끝을 뾰족하게. 사무실 창가에서 날리던 그것.
- 날리기(jpl_throw): 바라보는 쪽으로 슝— (w.jpl {id: {...}}, 저장 안 함). 처음 빠르기 B["jpl.speed"]m/초,
  B["jpl.air"]초쯤 날며 솜씨(p.jpl_skill 0~1)가 붙을수록 멀리·오래 난다. 바람 한 줄기(모듈 난수)에 따라 휘고 더 가거나 덜 간다.
  · 강물에 떨어지면 젖어서 못 쓴다.
  · 땅에 떨어지면 그 자리에 놓인다 (B["jpl.stay"]초). 곁(B["jpl.reach"]m)에서 줍기(jpl_pick{id}) → 다시 가방에.
  · 떨어진 곳 곁(B["jpl.bot_r"]m) 주민은 주워다 돌려주며 웃는다 (B["jpl.bot_p"] 확률).
- 날린 거리를 잰다: 가장 멀리 난 거리(jpl_best). 새 기록이면 기쁘다. 한 번 날릴 때마다 솜씨 +B["jpl.learn"].
- 기록: jpl_throws, jpl_best, jpl_skill, jpl_lost, jpl_returned.
"""
import math
import random

from ..config import B
from ..terrain import dist, WATER

PLANE = "종이비행기"


class JongibihaenggiSystem:
    COMMANDS = {"jpl_throw": ("_cmd_jpl_throw", True), "jpl_pick": ("_cmd_jpl_pick", True)}

    def _jpl_rng(self):
        r = getattr(self, "_jpl_r", None)
        if r is None:
            r = self._jpl_r = random.Random(848)
        return r

    def _jpl(self):
        d = getattr(self, "jpl", None)
        if d is None:
            d = self.jpl = {}
        return d

    def _cmd_jpl_throw(self, p, msg):
        if not p.inv.get(PLANE):
            return p.say("종이비행기가 없다. 한지를 접자.") or True
        mine = [k for k, v in self._jpl().items() if v["by"] == p.id and not v["landed"]]
        if mine:
            return p.say("아직 날고 있다. 어디 떨어지나 보자.") or True
        p.take(PLANE, 1)
        rng = self._jpl_rng()
        sk = getattr(p, "jpl_skill", 0.0)
        a = float(msg.get("a", getattr(p, "facing", 0.0)) or 0.0)
        gust = 0.6 + rng.random() * 0.8
        v = B["jpl.speed"] * (0.8 + 0.4 * sk) * gust
        air = B["jpl.air"] * (0.7 + 0.6 * sk) * (0.8 + rng.random() * 0.4)
        pid = self.nid()
        self._jpl()[pid] = {"x": p.x, "y": p.y, "x0": p.x, "y0": p.y, "vx": math.cos(a) * v, "vy": math.sin(a) * v,
                            "turn": (rng.random() - 0.5) * 0.5, "t0": self.t, "air": air, "by": p.id, "landed": False, "until": 0.0}
        p.jpl_throws = getattr(p, "jpl_throws", 0) + 1
        p.jpl_skill = min(1.0, sk + B["jpl.learn"])
        p.say("종이비행기 꽁무니를 쥐고 휙— 슝 날아간다!", "info")
        return True

    def _cmd_jpl_pick(self, p, msg):
        g = self._jpl().get(msg.get("id"))
        if not g or not g["landed"] or dist(g["x"], g["y"], p.x, p.y) > B["jpl.reach"]:
            return p.say("떨어진 종이비행기 곁에서 줍자.") or True
        if not p.add(PLANE, 1):
            return p.say("가방이 꽉 찼다.") or True
        self._jpl().pop(msg.get("id"), None)
        p.say("떨어진 종이비행기를 주워 구겨진 날개를 폈다. 한 번 더!", "info")
        return True

    def _jpl_land(self, k, g):
        owner = self.people.get(g["by"])
        d = dist(g["x"], g["y"], g["x0"], g["y0"])
        if self.cell(g["x"], g["y"]) == WATER:
            self._jpl().pop(k, None)
            if owner:
                owner.jpl_lost = getattr(owner, "jpl_lost", 0) + 1
                owner.say(f"{d:.1f}m 날아가 강물에 풍덩. 젖어 버렸다. 아깝다!", "info")
            return
        g["landed"] = True
        g["until"] = self.t + B["jpl.stay"]
        if not owner:
            return
        best = getattr(owner, "jpl_best", 0.0)
        if d > best:
            owner.jpl_best = round(d, 1)
            owner.joy = max(getattr(owner, "joy", 0.0), B["jpl.joy"])
            owner.say(f"{d:.1f}m! 가장 멀리 날았다! " + ("(전에는 %.1fm)" % best if best else ""), "good")
        else:
            owner.say(f"{d:.1f}m 날아가 사뿐히 내려앉았다. (가장 멀리 {best:.1f}m)", "info")
        for o in self.people.values():
            if o.bot and o.alive and not o.downed and dist(o.x, o.y, g["x"], g["y"]) <= B["jpl.bot_r"]:
                if self._jpl_rng().random() < B["jpl.bot_p"] and owner.add(PLANE, 1):
                    self._jpl().pop(k, None)
                    owner.jpl_returned = getattr(owner, "jpl_returned", 0) + 1
                    o.joy = max(getattr(o, "joy", 0.0), B["jpl.joy"] * 0.5)
                    owner.say(f"{self.label_for(owner, o)}이(가) 발치에 떨어진 종이비행기를 주워 \"이거 누구 거요? 잘 나네!\" 하며 돌려준다.", "good")
                break

    def _step_jongibihaenggi(self, dt):
        d = getattr(self, "jpl", None)
        if not d:
            return
        for k, g in list(d.items()):
            if g["landed"]:
                if self.t >= g["until"]:
                    d.pop(k, None)
                continue
            g["vx"], g["vy"] = (g["vx"] * math.cos(g["turn"] * dt) - g["vy"] * math.sin(g["turn"] * dt),
                                g["vx"] * math.sin(g["turn"] * dt) + g["vy"] * math.cos(g["turn"] * dt))
            slow = max(0.0, 1.0 - 0.12 * dt)
            g["vx"] *= slow
            g["vy"] *= slow
            g["x"] += g["vx"] * dt
            g["y"] += g["vy"] * dt
            if self.t - g["t0"] >= g["air"]:
                self._jpl_land(k, g)

    def jpl_view(self, p):
        """[가진 수, 가장 멀리, 솜씨 %, 줍기 곁 id 또는 None]"""
        if p is None or p.bot:
            return None
        near = None
        for k, g in (getattr(self, "jpl", None) or {}).items():
            if g["landed"] and dist(g["x"], g["y"], p.x, p.y) <= B["jpl.reach"]:
                near = k
                break
        n = p.inv.get(PLANE, 0)
        if not n and near is None and not getattr(p, "jpl_throws", 0):
            return None
        return [n, getattr(p, "jpl_best", 0.0), int(getattr(p, "jpl_skill", 0.0) * 100), near]

    def jpl_all(self, p):
        """그림: 곁 80m 종이비행기 [[id, x, y, 높이 0~1, 방향, 떨어졌나, 내 것]]"""
        if p is None:
            return []
        out = []
        for k, g in (getattr(self, "jpl", None) or {}).items():
            if dist(g["x"], g["y"], p.x, p.y) > 80:
                continue
            h = 0.0 if g["landed"] else max(0.0, 1.0 - (self.t - g["t0"]) / max(0.1, g["air"]))
            out.append([k, round(g["x"], 2), round(g["y"], 2), round(h, 2), round(math.atan2(g["vy"], g["vx"]), 2), 1 if g["landed"] else 0, 1 if g["by"] == p.id else 0])
        return out
