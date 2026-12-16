"""증기 기관차 (사백째 장 "기차").

지하철 사고로 이 땅에 떨어진 사람들이, 이번엔 제 손으로 기차를 놓는다.

- 발명(invent): 정거장(쇠 6 + 장작 6 + 돌 6 + 구리 2, 돌도끼; Struct "정거장", place "station"):
  돌 승강장에 쇠 철길 한 마디와 작은 증기 기관차. 정거장 둘이 B["rail.max"]m 안에 있으면 철길로 이어진다 (누가 지었든).
- 기차 타기(rail_go{id, to}): 정거장 곁(B["rail.board"]m)에서 이어진 다른 정거장으로 간다.
  땔감: 석탄 하나에 B["rail.coal_m"]m, 없으면 장작 하나에 B["rail.wood_m"]m (가방에서).
  초속 B["rail.speed"]m로 달린다 (action "rail", FINISH "_finish_rail"). 타는 동안은 맹수가 못 닿는다 (core.is_safe "sky").
  곁에 서 있던 사람(일이 없는 사람)도 함께 탄다.
- 기록: rail_built, rail_rides, rail_dist, rail_best, rail_guests(함께 태운 사람).
"""
import math

from ..config import B
from ..terrain import dist, WATER

STATION = "정거장"
DIRS = ["동", "남동", "남", "남서", "서", "북서", "북", "북동"]


def _dir(dx, dy):
    a = math.atan2(dy, dx)
    return DIRS[int(round(a / (math.pi / 4))) % 8]


class GichaSystem:
    COMMANDS = {"rail_go": ("_cmd_rail_go", True)}

    def rail_built(self, p, name):
        if name != STATION:
            return
        p.rail_built = getattr(p, "rail_built", 0) + 1
        if p.rail_built <= 1 and not p.bot:
            p.say("돌을 쌓아 승강장을 만들고 쇠 철길 한 마디를 깔았다. 작은 기관차가 김을 내뿜는다. 다른 곳에 정거장을 하나 더 지으면 철길이 이어진다!", "good")
        elif self.rail_links(self._rail_newest(p)) and not p.bot:
            p.say("새 정거장이 철길로 이어졌다! 정거장 곁에서 기차를 타자.", "good")

    def _rail_newest(self, p):
        mine = [s for s in self.structs.values() if s.kind == STATION and s.owner == p.id]
        return max(mine, key=lambda s: s.id) if mine else None

    def rail_riding(self, p):
        a = p.action
        return bool(a and a.get("kind") == "rail")

    def rail_links(self, s):
        """s 에서 철길로 이어진 정거장들 (가까운 순)"""
        if s is None:
            return []
        out = [o for o in self.structs.values() if o.kind == STATION and o is not s and dist(o.x, o.y, s.x, s.y) <= B["rail.max"]]
        out.sort(key=lambda o: dist(o.x, o.y, s.x, s.y))
        return out

    def rail_near(self, p):
        """이어진 정거장 가운데 가장 가까운 것 [x, y] (B["rail.near"]m 안), 없으면 None"""
        best, bd = None, B["rail.near"]
        for s in self.structs.values():
            if s.kind != STATION:
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d < bd and self.rail_links(s):
                best, bd = s, d
        return [round(best.x, 1), round(best.y, 1)] if best else None

    def rail_lines(self, p):
        """그릴 철길: 한쪽 끝이 B["rail.near"]m 안인 이어진 정거장 쌍 [[x1, y1, x2, y2], ...]"""
        sts = [s for s in self.structs.values() if s.kind == STATION]
        out, r = [], B["rail.near"]
        for i, a in enumerate(sts):
            for b in sts[i + 1:]:
                if dist(a.x, a.y, b.x, b.y) > B["rail.max"]:
                    continue
                if dist(a.x, a.y, p.x, p.y) > r and dist(b.x, b.y, p.x, p.y) > r:
                    continue
                out.append([round(a.x, 1), round(a.y - 0.25, 1), round(b.x, 1), round(b.y - 0.25, 1)])
        return out[:12]

    def rail_cost(self, d):
        return math.ceil(d / B["rail.coal_m"]), math.ceil(d / B["rail.wood_m"])

    def rail_view(self, p):
        """정거장 곁이면 [[정거장 id, 갈 곳 id, 방향, 거리, 석탄, 장작], ...]"""
        here = next((s for s in self.structs.values() if s.kind == STATION and dist(s.x, s.y, p.x, p.y) <= B["rail.board"]), None)
        if here is None:
            return []
        out = []
        for o in self.rail_links(here)[:4]:
            d = dist(o.x, o.y, here.x, here.y)
            c, w = self.rail_cost(d)
            out.append([here.id, o.id, _dir(o.x - here.x, o.y - here.y), int(d), c, w])
        return out

    def _cmd_rail_go(self, p, msg):
        s = self.structs.get(msg.get("id"))
        to = self.structs.get(msg.get("to"))
        if not s or s.kind != STATION or dist(s.x, s.y, p.x, p.y) > B["rail.board"]:
            return p.say("정거장 곁에서 탄다.")
        if self.rail_riding(p) or self.bal_flying(p) or self.gl_flying(p):
            return
        if not to or to.kind != STATION or to is s or dist(to.x, to.y, s.x, s.y) > B["rail.max"]:
            return p.say("거기까진 철길이 없다.")
        d = dist(to.x, to.y, s.x, s.y)
        coal, wood = self.rail_cost(d)
        if p.inv.get("석탄", 0) >= coal:
            p.take("석탄", coal)
            fuel = f"석탄 {coal}"
        elif p.inv.get("장작", 0) >= wood:
            p.take("장작", wood)
            fuel = f"장작 {wood}"
        else:
            return p.say(f"화실에 넣을 땔감이 모자란다. 석탄 {coal} 또는 장작 {wood}.")
        ang = math.atan2(to.y - s.y, to.x - s.x)
        tx, ty = to.x - math.cos(ang) * 2.0, to.y - math.sin(ang) * 2.0
        if self.cell(tx, ty) == WATER:
            tx, ty = to.x, to.y
        dur = max(3.0, d / B["rail.speed"])
        riders = [p]
        for q in self.people.values():
            if q is p or q.bot or not q.active or q.action or q.downed or dist(q.x, q.y, s.x, s.y) > B["rail.board"]:
                continue
            riders.append(q)
        for q in riders:
            q.mx = q.my = 0.0
            q.stop_at = None
            self._set_action(q, "rail", dur, {"x0": q.x, "y0": q.y, "x1": tx + (q.x - p.x) * 0.3, "y1": ty + (q.y - p.y) * 0.3, "to": to.id, "by": p.id})
        guests = len(riders) - 1
        p.rail_guests = getattr(p, "rail_guests", 0) + guests
        self.broadcast("", "sound", s.x, s.y, 120, snd="steam")
        p.say(f"화실에 {fuel}을(를) 넣었다. 뿌우- 기적이 울리고 바퀴가 철길을 탄다! {_dir(to.x - s.x, to.y - s.y)}쪽 {int(d)}m." + (f" {guests}명이 함께 탔다." if guests else ""), "good")
        for q in riders[1:]:
            q.say(f"{self.label_for(q, p)}이(가) 모는 기차에 올라탔다. 덜컹덜컹!", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 김을 뿜는 쇠 수레를 타고 철길을 달려간다!", s.x, s.y)
        return True

    def _step_gicha(self, dt):
        for p in self.people.values():
            a = p.action
            if not a or a.get("kind") != "rail" or not p.active:
                continue
            p.mx = p.my = 0.0
            k = 1.0 - max(0.0, a["end"] - self.t) / max(a["dur"], 0.1)
            p.x = a["x0"] + (a["x1"] - a["x0"]) * k
            p.y = a["y0"] + (a["y1"] - a["y0"]) * k

    def _finish_rail(self, p, a):
        p.x, p.y = a["x1"], a["y1"]
        d = dist(a["x0"], a["y0"], a["x1"], a["y1"])
        p.rail_rides = getattr(p, "rail_rides", 0) + 1
        p.rail_dist = getattr(p, "rail_dist", 0.0) + d
        p.rail_best = max(getattr(p, "rail_best", 0.0), d)
        if p.rail_rides == 1 and not p.bot:
            p.say(f"끼이익- 기차가 정거장에 섰다. {int(d)}m를 앉아서 왔다. 지하철에서 졸던 출근길이 떠오른다. 이번엔 내가 놓은 철길이다.", "good")
        else:
            p.say(f"기차가 정거장에 섰다. {int(d)}m.", "good")
