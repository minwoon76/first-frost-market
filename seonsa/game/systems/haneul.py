"""하늘다람쥐 (육백서른다섯째 장 "하늘다람쥐").

- 숲 나무 열한 그루 중 하나쯤(is_hds, js_hash(id, 107))엔 줄기에 동그란 구멍이 있다. 하늘다람쥐가 산다 (그림).
- 해 질 녘(낮 끝 B["hds.from"] ~ 밤 들어 B["hds.to"]초), 비가 안 오면 구멍에서 나와 다른 나무로 활강한다.
  구멍 나무 곁(B["hds.r"]m)에서 B["hds.wait"]초 가만히(2초에 B["hds.move"]m 안) 기다려야 나온다 (_step_haneul).
  움직이면 처음부터. 나오면 큰 눈을 끔벅이다 B["hds.min"]~B["hds.max"]m 떨어진 나무로 보자기처럼 펼쳐 활강 (p.hds_glide, 그림).
- 하루 한 번: 기쁨 B["hds.joy"]초, 외로움 −B["hds.ease"]. 처음이면 연대기. 곁(B["hds.r"]m) 아는 이웃은 "쉿!" 하고 같이 본다 (정 +1).
- 기록: hds_seen.
"""
from ..config import B
from ..terrain import DAY_LEN, CYCLE, dist
from .solbang import js_hash


def is_hds(r):
    return r.kind == "tree" and int(js_hash(r.id, 107) * 11) == 4


class HaneulSystem:
    COMMANDS = {}

    def hds_time(self):
        tod = self.t % CYCLE
        return DAY_LEN - B["hds.from"] <= tod <= DAY_LEN + B["hds.to"] and self.weather not in ("rain", "storm", "snow")

    def _hds_tree(self, p, r=None):
        best = None
        for d, t in self.res_near(p.x, p.y, B["hds.r"] if r is None else r, "tree", need_amt=False):
            if is_hds(t) and (best is None or d < best[0]):
                best = (d, t)
        return best[1] if best else None

    def _step_haneul(self, dt):
        self._hds_acc = getattr(self, "_hds_acc", 0.0) + dt
        if self._hds_acc < 2.0:
            return
        step, self._hds_acc = self._hds_acc, 0.0
        on = self.hds_time()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            last = getattr(p, "_hds_last", None)
            p._hds_last = (p.x, p.y)
            if not on or getattr(p, "hds_day", None) == self.day_no:
                p.hds_still = 0.0
                continue
            t = self._hds_tree(p)
            if not t or last is None or dist(last[0], last[1], p.x, p.y) > B["hds.move"]:
                p.hds_still = 0.0
                continue
            p.hds_still = getattr(p, "hds_still", 0.0) + step
            if p.hds_still < B["hds.wait"]:
                continue
            p.hds_day = self.day_no
            p.hds_still = 0.0
            goal = None
            for d, o in self.res_near(t.x, t.y, B["hds.max"], "tree", need_amt=False):
                if o is not t and d >= B["hds.min"] and (goal is None or d < goal[0]):
                    goal = (d, o)
            gx, gy = (goal[1].x, goal[1].y) if goal else (t.x + B["hds.min"], t.y)
            p.hds_glide = [round(t.x, 1), round(t.y, 1), round(gx, 1), round(gy, 1), self.t]
            p.hds_seen = getattr(p, "hds_seen", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["hds.joy"])
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(p, B["hds.ease"])
            p.say("구멍에서 동그란 눈이 빼꼼... 하늘다람쥐다! 앞발 뒷발을 쫙 펴더니 보자기처럼 휘익 — 저쪽 나무로 날아갔다!", "good")
            if p.hds_seen == 1:
                self.chr_add(f"{p.name}이(가) 해 질 녘 하늘다람쥐가 나는 것을 보았다")
            for o in self.people.values():
                if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                    continue
                if dist(o.x, o.y, p.x, p.y) <= B["hds.r"]:
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                    o.say("쉿... 봤어? 날았어! 진짜 날았어!")
                    break

    def hds_view(self, p):
        """[구멍 나무 x, y, 가만히 기다린 초, 필요한 초, 활강 [x0,y0,x1,y1,지난 초] 또는 null, 오늘 봤나] — 해 질 녘 구멍 나무 곁 B["hds.show"]m."""
        if p.bot:
            return None
        g = getattr(p, "hds_glide", None)
        glide = [g[0], g[1], g[2], g[3], round(self.t - g[4], 1)] if g and self.t - g[4] < 8 else None
        if not self.hds_time() and not glide:
            return None
        t = self._hds_tree(p, B["hds.show"])
        if not t and not glide:
            return None
        tx, ty = (t.x, t.y) if t else (g[0], g[1])
        return [round(tx, 1), round(ty, 1), round(getattr(p, "hds_still", 0.0), 1), B["hds.wait"], glide,
                1 if getattr(p, "hds_day", None) == self.day_no else 0]
