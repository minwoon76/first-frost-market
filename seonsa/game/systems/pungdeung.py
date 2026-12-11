"""풍등 (사백열여덟째 장 "풍등").

- 풍등(레시피, 한지 2 + 대나무 1 + 밀랍 1): 대나무 살로 둥근 틀을 엮고 한지를 바른 뒤 밑에 밀랍 덩이를 단다.
  축제 밤하늘에 띄우던 그 종이 등.
- 쓰면(items._use) 소원을 빌며 띄운다. 어두울 때(dark > B["pd.dark"])만 뜬다.
  · B["pd.secs"]초 동안 바람 따라 B["pd.drift"]m/초로 흘러가며 하늘에서 빛난다 (w.pd_lanterns, view pdLanterns).
  · 보는 사람(B["pd.see"]m 안)마다 기쁨 B["pd.joy"]초, 주민은 고개를 들고 다가와 함께 본다(listen_to, pd_until).
    보름달 밤이나 대보름엔 기쁨이 두 배로 오래 간다.
  · 다 타면 떨어진다. 산불 나기 쉬운 마른 날(wildfire_dry)엔 B["pd.fire_p"] 확률로 떨어진 곳 나무에 불이 붙는다.
    비·눈 오는 날, 겨울엔 걱정 없다.
- 기록: pd_made, pd_flown, pd_watchers, pd_fires, pd_wishes.
"""
import math

from ..config import B
from ..terrain import dist

LANTERN = "풍등"


class PungdeungSystem:
    COMMANDS = {}

    def pd_made(self, p, name):
        if name == LANTERN:
            p.pd_made_n = getattr(p, "pd_made_n", 0) + 1

    def _pd_list(self):
        l = getattr(self, "pd_lanterns", None)
        if l is None:
            l = self.pd_lanterns = []
        return l

    def _pd_festive(self):
        try:
            return bool(self.full_moon() or self.bureom_day())
        except Exception:
            return False

    def pd_fly(self, p):
        """items._use "풍등": 소원을 빌며 띄운다."""
        if self.dark < B["pd.dark"]:
            return p.say("풍등은 어두워야 곱게 뜬다. 해가 지면 띄우자.")
        if getattr(self, "weather", "clear") in ("rain", "storm"):
            return p.say("비바람에 한지가 젖는다. 갠 밤에 띄우자.")
        if not p.take(LANTERN):
            return
        ang = self.rng.random() * math.tau
        self._pd_list().append({"x": p.x, "y": p.y, "vx": math.cos(ang) * B["pd.drift"], "vy": math.sin(ang) * B["pd.drift"],
                                "t0": self.t, "until": self.t + B["pd.secs"], "by": p.id, "seen": [p.id]})
        p.pd_flown = getattr(p, "pd_flown", 0) + 1
        p.pd_until = self.t + B["pd.crowd"]
        festive = self._pd_festive()
        p.joy = max(getattr(p, "joy", 0.0), B["pd.joy"] * (2 if festive else 1))
        for o in self.people.values():
            if o.bot and o.active and o is not p and o.bot.role != "thief" and dist(o.x, o.y, p.x, p.y) <= B["pd.call"]:
                o.bot.listen_to = p.id
        p.say("밀랍에 불을 붙이자 한지 등이 부풀어 손을 떠난다. 두 손 모아 소원을 빌었다. 노란 불빛이 천천히 밤하늘로 오른다."
              + (" 오늘같이 둥근 달밤엔 소원이 꼭 이뤄질 것 같다." if festive else ""), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 밤하늘에 풍등을 띄웠다.", p.x, p.y)
        return True

    def _pd_land(self, l):
        p = self.people.get(l["by"])
        if not self.wildfire_dry() or self.season not in ("여름", "가을", "봄") or self.rng.random() >= B["pd.fire_p"]:
            return
        trees = [r for _, r in self.res_near(l["x"], l["y"], B["pd.land_r"]) if r.kind in ("tree", "grass")]
        if not trees:
            return
        r = trees[0]
        if self.wildfire_ignite(r, p) and p is not None:
            p.pd_fires = getattr(p, "pd_fires", 0) + 1
            p.out.append({"k": "warn", "m": "떨어진 풍등 불씨가 마른 숲에 옮겨붙었다! 산불이 번지기 전에 물을 끼얹자.", "x": r.x, "y": r.y})

    def _step_pungdeung(self, dt):
        l = getattr(self, "pd_lanterns", None)
        if not l:
            return
        for x in l:
            x["x"] += x["vx"] * dt
            x["y"] += x["vy"] * dt
        self._pd_acc = getattr(self, "_pd_acc", 0.0) + dt
        if self._pd_acc >= 1.0:
            self._pd_acc = 0.0
            festive = self._pd_festive()
            for x in l:
                by = self.people.get(x["by"])
                for o in self.people.values():
                    if not o.alive or not o.present or o.id in x["seen"] or dist(o.x, o.y, x["x"], x["y"]) > B["pd.see"]:
                        continue
                    x["seen"].append(o.id)
                    o.joy = max(getattr(o, "joy", 0.0), B["pd.joy"] * (2 if festive else 1))
                    if by is not None and o is not by:
                        by.pd_watchers = getattr(by, "pd_watchers", 0) + 1
                        if o.bot:
                            o.bot.helped[by.id] = o.bot.helped.get(by.id, 0) + 1
                        else:
                            o.pd_wishes = getattr(o, "pd_wishes", 0) + 1
                            o.out.append({"k": "good", "m": "밤하늘에 노란 풍등 하나가 천천히 흘러간다. 저도 모르게 두 손을 모았다."})
        done = [x for x in l if x["until"] <= self.t]
        if done:
            self.pd_lanterns = [x for x in l if x["until"] > self.t]
            for x in done:
                self._pd_land(x)

    def pd_view(self, viewer):
        out = []
        for x in getattr(self, "pd_lanterns", None) or []:
            if dist(x["x"], x["y"], viewer.x, viewer.y) <= B["pd.see"] * 1.5:
                out.append([round(x["x"], 1), round(x["y"], 1), round(self.t - x["t0"], 1), round(x["until"] - x["t0"])])
        return out
