"""저녁연기 (이백여든여섯째 장 "저녁연기").

- 해 질 녘(해 지기 B["jy.before"]초 전 ~ 진 뒤 B["jy.after"]초), 집(recipes home) 곁 B["jy.home_r"]m 안에서
  타는 불은 밥 짓는 저녁연기를 높이 피워 올린다. 비·눈보라엔 연기가 깔려 안 보인다.
- 멀리 나간 사람(곁 B["jy.near"]m 안에 타는 불이 없고 지붕 밖)은 B["jy.sight"]m 안의 가장 가까운 저녁연기를 본다:
  저녁마다 한 번 "저 멀리 ○쪽 ○m에 저녁연기가 오른다" (jy_seen). 화면엔 연기 기둥과 방향 (view jySmoke).
- 그 저녁 안에 연기 난 불 B["jy.arrive"]m 안에 닿으면 연기 따라 집에 온 것 (jy_home, 기쁨 B["jy.joy"]).
- 기록: jy_seen, jy_home.
"""
from ..config import RECIPES, B
from ..terrain import CYCLE, DAY_LEN, dist

DIRS = ("동", "남동", "남", "남서", "서", "북서", "북", "북동")


def _side(fx, fy, tx, ty):
    import math
    a = math.degrees(math.atan2(ty - fy, tx - fx))
    return DIRS[int(((a + 22.5) % 360) // 45)]


class JeonyeokSystem:
    COMMANDS = {}

    def jy_evening(self):
        tod = self.t % CYCLE
        return DAY_LEN - B["jy.before"] <= tod <= DAY_LEN + B["jy.after"] and self.weather not in ("rain", "storm")

    def jy_smokes(self):
        """저녁연기가 오르는 불: [(fire, x, y)] (5초마다 다시 센다)."""
        if not self.jy_evening():
            return []
        c = getattr(self, "_jy_cache", None)
        if c and self.t - c[0] < 5.0:
            return c[1]
        homes = [s for s in self.structs.values() if (RECIPES.get(s.kind) or {}).get("home")]
        out = []
        for f in self.fires.values():
            if f.lit and f.fuel > 0 and any(dist(s.x, s.y, f.x, f.y) <= B["jy.home_r"] for s in homes):
                out.append((f, f.x, f.y))
        self._jy_cache = (self.t, out)
        return out

    def jy_lost(self, p):
        if self.in_shelter(p.x, p.y):
            return False
        return not any(f.lit and f.fuel > 0 and dist(f.x, f.y, p.x, p.y) <= B["jy.near"] for f in self.fires.values())

    def jy_nearest(self, p):
        best, bd = None, B["jy.sight"]
        for f, x, y in self.jy_smokes():
            d = dist(x, y, p.x, p.y)
            if d < bd:
                best, bd = (f, x, y), d
        return best

    def jy_view(self, p):
        """view me.jySmoke: [x, y, 방향, 거리] (멀리 나가 있을 때만)."""
        if p is None or not self.jy_evening() or not self.jy_lost(p):
            return None
        n = self.jy_nearest(p)
        if not n:
            return None
        _, x, y = n
        return [round(x, 1), round(y, 1), _side(p.x, p.y, x, y), int(dist(x, y, p.x, p.y))]

    def jy_view_all(self, vx, vy):
        """wx 저녁연기 기둥 [[x, y], ...] (보는 이 곁 jy.sight 안)."""
        if vx is None:
            return []
        return [[round(x, 1), round(y, 1)] for _, x, y in self.jy_smokes() if dist(x, y, vx, vy) <= B["jy.sight"]][:20]

    def _step_jeonyeok(self, dt):
        acc = getattr(self, "_jy_acc", 0.0) + dt
        if acc < 2.0:
            self._jy_acc = acc
            return
        self._jy_acc = 0.0
        if not self.jy_evening():
            return
        night = int(self.t // CYCLE)
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or p.downed:
                continue
            tgt = getattr(p, "_jy_tgt", None)
            if tgt and tgt[0] == night and not tgt[3]:
                if dist(tgt[1], tgt[2], p.x, p.y) <= B["jy.arrive"]:
                    p._jy_tgt = (night, tgt[1], tgt[2], True)
                    p.jy_home = getattr(p, "jy_home", 0) + 1
                    p.joy = max(getattr(p, "joy", 0.0), B["jy.joy"])
                    p.say("저녁연기를 따라 왔더니 불가에 닿았다. 구수한 밥 냄새, 사람 소리. 살았다!", "good")
                continue
            if tgt and tgt[0] == night:
                continue
            if not self.jy_lost(p):
                continue
            n = self.jy_nearest(p)
            if not n:
                continue
            _, x, y = n
            p._jy_tgt = (night, x, y, False)
            p.jy_seen = getattr(p, "jy_seen", 0) + 1
            p.out.append({"k": "info", "m": f"저 멀리 {_side(p.x, p.y, x, y)}쪽 {round(dist(x, y, p.x, p.y), -1):.0f}m쯤에 저녁연기가 가늘게 오른다. 저기 사람이 산다. 어두워지기 전에 연기를 따라가자.", "x": x, "y": y})
