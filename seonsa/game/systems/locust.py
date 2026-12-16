"""메뚜기 떼 (아흔아홉째 장 "메뚜기 떼").

- B["locust.from_day"]일째부터 여름·가을 아침마다 B["locust.chance"] 확률로, 심은 밭 하나를 노리는 **메뚜기 떼**가
  B["locust.far"]m 밖에서 일어나 B["locust.speed"]m/초로 날아온다 (self.locusts, 저장됨. 하루 지나거나 비가 오면 흩어진다).
- 밭 곁(3m)에 내려앉으면 분마다 B["locust.eat"] 포기를 갉아먹는다.
- 막기: 밭 B["locust.smoke"]m 안에 타는 불(모깃불 연기)이 있으면 떼가 못 내려앉고 크기(n)가 줄며 물러난다.
  닭장(B["locust.hen_range"]m 안)의 닭은 분마다 마리당 B["locust.hen"]만큼 메뚜기를 쪼아 먹는다.
  사람이 떼 곁(4m)에서 잡으면(locust_catch, 3초) 메뚜기 B["locust.catch"]마리를 얻고 떼가 B["locust.catch_cut"] 준다.
- 메뚜기는 불에 볶으면 **메뚜기 볶음** (고소한 먹을거리).
- 기록: locust_catches(잡은 마리), locust_saves(연기·닭이 지킨 번), locust_losses(먹힌 포기), locust_seen.
"""
import math

from ..config import B
from ..terrain import dist
from .farming import planted


class LocustSystem:
    COMMANDS = {
        "locust_catch": ("_cmd_locust_catch", True),
    }

    def init_locust(self):
        self.locusts = {}
        self._locust_acc = 0.0
        self._locust_day = -1

    def locust_view(self):
        return [[lid, round(l["x"], 1), round(l["y"], 1), round(l["n"]), 1 if l.get("land") else 0] for lid, l in self.locusts.items()]

    def locust_near(self, p, rng=4.0):
        best, bd = None, rng
        for lid, l in self.locusts.items():
            d = dist(l["x"], l["y"], p.x, p.y)
            if d <= bd:
                best, bd = lid, d
        return best

    def _locust_spawn(self, force=None):
        fields = [s for s in self.structs.values() if s.kind in ("밭", "논") and planted(s)[0]]
        owned = [s for s in fields if (o := self.people.get(s.owner)) is not None and o.active]
        pool = owned or fields
        if force is not None:
            pool = [force]
        if not pool:
            return None
        f = self.rng.choice(pool)
        a = self.rng.random() * math.tau
        lid = self.nid()
        far = B["locust.far"]
        self.locusts[lid] = {"x": f.x + math.cos(a) * far, "y": f.y + math.sin(a) * far, "n": 100.0, "field": f.id, "until": self.t + B["locust.life"], "land": False}
        o = self.people.get(f.owner)
        if o and o.active:
            o.locust_seen = getattr(o, "locust_seen", 0) + 1
            o.out.append({"k": "warn", "m": "하늘 한쪽이 누렇게 일렁인다. 메뚜기 떼가 밭 쪽으로 온다! 불을 피워 연기를 내거나 잡자.", "x": f.x, "y": f.y})
        return lid

    def _locust_guard(self, f):
        smoke = any(fi.lit and dist(fi.x, fi.y, f.x, f.y) <= B["locust.smoke"] for fi in self.fires.values())
        hens = 0
        for s in self.structs.values():
            if s.kind == "닭장" and dist(s.x, s.y, f.x, f.y) <= B["locust.hen_range"]:
                hens += int(s.inv.get("닭", 0))
        return smoke, hens

    def _step_locust(self, dt):
        self._locust_acc += dt
        if self._locust_acc < 2.0:
            return
        step, self._locust_acc = self._locust_acc, 0.0
        if self._locust_day != self.day_no and self.dark < 0.3:
            self._locust_day = self.day_no
            if self.day_no >= B["locust.from_day"] and self.season in ("여름", "가을") and self.rng.random() < B["locust.chance"]:
                self._locust_spawn()
        if not self.locusts:
            return
        wet = self.weather in ("rain", "storm")
        mins = step / 60.0
        for lid in list(self.locusts):
            l = self.locusts[lid]
            f = self.structs.get(l["field"])
            if wet or self.t > l["until"] or l["n"] <= 0 or not f or not planted(f)[0] or self.season == "겨울":
                del self.locusts[lid]
                continue
            o = self.people.get(f.owner)
            smoke, hens = self._locust_guard(f)
            if hens:
                l["n"] -= B["locust.hen"] * hens * mins
            hog = self.gsd_locust(f) * mins   # 고슴도치 (gosum.py)
            egr = self.egr_locust(f) * mins   # 백로 (baengno.py)
            if egr:
                l["n"] -= egr
            if hog:
                l["n"] -= hog
                if o:
                    o.gsd_eaten = getattr(o, "gsd_eaten", 0) + hog
            d = dist(l["x"], l["y"], f.x, f.y)
            if smoke and d < B["locust.smoke"] + 6:   # 연기에 막혀 맴돌다 흩어진다
                l["land"] = False
                l["n"] -= B["locust.smoke_cut"] * mins
                l["x"] += (l["x"] - f.x) / max(d, 0.1) * 0.5
                l["y"] += (l["y"] - f.y) / max(d, 0.1) * 0.5
                if not l.get("told") and o:
                    l["told"] = True
                    o.locust_saves = getattr(o, "locust_saves", 0) + 1
                    if o.active:
                        o.out.append({"k": "good", "m": "메뚜기 떼가 매운 연기에 막혀 밭에 못 내려앉고 맴돈다."})
                continue
            if d > 3.0:
                k = min(1.0, B["locust.speed"] * step / d)
                l["x"] += (f.x - l["x"]) * k
                l["y"] += (f.y - l["y"]) * k
                l["land"] = False
                continue
            l["land"] = True
            crop, n = planted(f)
            l["bite"] = l.get("bite", 0.0) + B["locust.eat"] * mins * min(1.0, l["n"] / 60.0) * self.tbg_locust(f) * self.smg_locust(f)
            if l["bite"] >= 1.0:
                l["bite"] -= 1.0
                f.inv[crop] = n - 1
                self.structs_changed = True
                if o:
                    o.locust_losses = getattr(o, "locust_losses", 0) + 1
                if n - 1 <= 0:
                    self._clear_field(f)
                    if o and o.active:
                        o.out.append({"k": "warn", "m": "메뚜기 떼가 밭을 휩쓸고 지나갔다..."})
                elif o and o.active and self.t - getattr(o, "locust_told", -1e9) > 60:
                    o.locust_told = self.t
                    o.out.append({"k": "warn", "m": f"메뚜기 떼가 밭을 갉아먹는다! (남은 포기 {n - 1}) 곁에 불을 피우거나 잡자."})

    def _cmd_locust_catch(self, p, msg):
        lid = self.locust_near(p)
        if lid is None:
            return p.say("메뚜기 떼 곁에서 잡는다.")
        self._set_action(p, "locust", B["locust.catch_time"], {"lid": lid})
        return True

    def _finish_locust(self, p, a):
        l = self.locusts.get(a.get("lid"))
        if not l or dist(l["x"], l["y"], p.x, p.y) > 5.0:
            return p.say("메뚜기 떼가 저만치 날아갔다.")
        n = int(B["locust.catch"])
        got = max(0, p.add("메뚜기", n))
        l["n"] -= B["locust.catch_cut"]
        p.locust_catches = getattr(p, "locust_catches", 0) + got
        if got:
            p.out.append({"k": "got", "m": f"+메뚜기 {got}", "item": "메뚜기"})
        left = " 떼가 흩어졌다!" if l["n"] <= 0 else ""
        p.say(f"두 손으로 덮쳐 메뚜기 {got}마리를 잡았다.{left} 볶으면 고소하다.", "good")
        return True
