"""산사태 (백서른아홉째 장 "산사태").

- 비·폭우가 오래 오면 땅이 물을 머금는다 (slide_rain: 비 1초=1, 폭우=2, 맑으면 천천히 마름. 저장).
- B["slide.rain"]에 닿으면 30초마다 B["slide.chance"] 확률로, 밖에 있는 사람 곁(B["slide.near"]m) 벼랑에서
  흙과 돌이 굴러 내리기 시작한다 (경고, B["slide.warn"]초 뒤 무너짐). 곁 60m 사람에게 알린다.
- 무너지면 벼랑에서 사람 쪽으로 B["slide.reach"]m 앞, 반지름 B["slide.r"]m가 흙더미에 묻힌다:
  그 안 사람은 B["slide.hurt"] 다치고, 집 지붕은 B["slide.roof"] 깎이고, 밭은 자람이 0이 된다.
  **축대**(돌로 쌓은 담)가 B["slide.wall"]m 안에 있는 건물은 멀쩡하다.
  흙더미엔 돌 B["slide.stones"]개가 굴러 와 있다 (짐 꾸러미).
- 경고 뒤 묻힐 자리 밖으로 피한 사람은 slide_dodged +1.
- 기록: slide_seen, slide_hits, slide_dodged, chukdae_saves.
"""
import math

from ..config import B
from ..entities import Grave
from ..terrain import CLIFF, dist, in_wreck
from .village import struct_role


class SansataeSystem:
    COMMANDS = {}

    def init_sansatae(self):
        self.slide_rain = getattr(self, "slide_rain", 0.0)
        self.slides = []   # {"x","y" 묻힐 가운데, "cx","cy" 벼랑, "at", "warned": [pid], "done"}
        self._slide_acc = 0.0
        self._slide_try = 0.0

    def cliff_near(self, x, y, r):
        best, bd = None, r
        step = 2.0
        n = int(r / step)
        for i in range(-n, n + 1):
            for j in range(-n, n + 1):
                cx, cy = x + i * step, y + j * step
                d = math.hypot(cx - x, cy - y)
                if d < bd and self.cell(cx, cy) == CLIFF:
                    best, bd = (cx, cy), d
        return best

    def slide_start(self, p, warn=None, snow=False):
        """p 곁 벼랑에서 산사태 경고를 띄운다. 벼랑이 없으면 None"""
        c = self.cliff_near(p.x, p.y, B["ava.near"] if snow else B["slide.near"])
        if c is None:
            return None
        d = max(0.01, dist(c[0], c[1], p.x, p.y))
        k = min(B["slide.reach"], d)
        x, y = c[0] + (p.x - c[0]) / d * k, c[1] + (p.y - c[1]) / d * k
        sl = {"x": x, "y": y, "cx": c[0], "cy": c[1], "at": self.t + (B["slide.warn"] if warn is None else warn), "warned": [], "done": None, "snow": snow}
        self.slides.append(sl)
        for o in self.people.values():
            if o.alive and o.present and dist(o.x, o.y, x, y) < 60:
                sl["warned"].append(o.id)
                if not o.bot:
                    if snow:   # 눈사태 (nunsatae.py)
                        o.ava_seen = getattr(o, "ava_seen", 0) + 1
                        o.out.append({"k": "danger", "m": "쩌억— 산비탈 눈 더미가 갈라진다! 눈사태다. 벼랑 밑에서 얼른 물러서자!"})
                        continue
                    o.slide_seen = getattr(o, "slide_seen", 0) + 1
                    o.out.append({"k": "danger", "m": "우르르… 산비탈에서 흙과 돌이 후두둑 굴러 내린다! 산사태다. 벼랑 밑에서 얼른 물러서자!"})
        return sl

    def slide_view(self, vx, vy):
        return [[round(s["x"], 1), round(s["y"], 1), B["slide.r"], 1 if s["done"] else 0, round(max(0.0, s["at"] - self.t)), round(s["cx"], 1), round(s["cy"], 1), 1 if s.get("snow") else 0]
                for s in self.slides if vx is None or (abs(s["x"] - vx) < 90 and abs(s["y"] - vy) < 90)]

    def _slide_walled(self, s):
        return any(o.kind == "축대" and dist(o.x, o.y, s.x, s.y) <= B["slide.wall"] for o in self.structs.values()) or self.sik_roots(s)

    def _slide_fall(self, sl):
        if sl.get("snow"):
            return self.ava_fall(sl)   # 눈사태 (nunsatae.py)
        sl["done"] = self.t
        r = B["slide.r"]
        for o in self.people.values():
            if not o.alive or not o.present or o.downed:
                continue
            if dist(o.x, o.y, sl["x"], sl["y"]) <= r and not in_wreck(o.x, o.y):
                o.hp -= B["slide.hurt"] * self.helm_hit(o, "돌덩이")   # 안전모 (anjeonmo.py)
                o.cause = "산사태"
                if not o.bot:
                    o.slide_hits = getattr(o, "slide_hits", 0) + 1
                    o.out.append({"k": "danger", "m": "흙더미가 덮쳤다! 돌에 맞아 온몸이 욱신거린다."})
                if o.hp <= 0:
                    self._down(o, "산사태")
            elif o.id in sl["warned"] and not o.bot:
                o.slide_dodged = getattr(o, "slide_dodged", 0) + 1
                o.out.append({"k": "good", "m": "쿠르릉! 뒤에서 흙더미가 쏟아져 내렸다. 피하길 잘했다."})
        for s in list(self.structs.values()):
            if dist(s.x, s.y, sl["x"], sl["y"]) > r + 1.0:
                continue
            if self._slide_walled(s):
                ow = self.people.get(s.owner)
                if ow is not None:
                    ow.chukdae_saves = getattr(ow, "chukdae_saves", 0) + 1
                continue
            role = struct_role(s.kind)
            if role == "shelter":
                s.inv["지붕"] = round(max(0.0, s.inv.get("지붕", 100.0) - B["slide.roof"]), 1)
            elif s.kind in ("밭", "논") and s.inv.get("자람") is not None:
                s.inv["자람"] = 0
        self.structs_changed = True
        g = Grave.bundle(self.nid(), sl["x"], sl["y"], {"돌": int(B["slide.stones"])})
        self.graves[g.id] = g
        self.graves_changed = True

    def _step_sansatae(self, dt):
        w = getattr(self, "weather", "clear")
        if w == "storm":
            self.slide_rain += 2 * dt
        elif w == "rain":
            self.slide_rain += dt
        else:
            self.slide_rain = max(0.0, self.slide_rain - dt * B["slide.dry"])
        for sl in list(self.slides):
            if sl["done"] is None and self.t >= sl["at"]:
                self._slide_fall(sl)
            elif sl["done"] is not None and self.t - sl["done"] > 120:
                self.slides.remove(sl)
        self._slide_try += dt
        if self._slide_try < 30.0:
            return
        self._slide_try = 0.0
        if self.slide_rain < B["slide.rain"] or any(s["done"] is None for s in self.slides):
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y):
                continue
            if self.rng.random() < B["slide.chance"] and self.slide_start(p):
                self.slide_rain *= 0.5
                break
