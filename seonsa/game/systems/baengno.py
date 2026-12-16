"""백로 (팔백스물두째 장 "백로").

- 여름·가을 낮, 아침마다 물 댄 **논**마다 B["egr.chance"] 확률로 하얀 백로 B["egr.n"]마리가 내려앉는다
  (self.egrets, 저장 안 함. 해 질 녘·겨울엔 날아간다). 곁(B["egr.scare"]m)에 허수아비가 서 있으면 백로도 겁먹고 안 온다.
- 논에 선 백로는 긴 목으로 메뚜기를 쪼아 먹는다: 메뚜기 떼가 B["egr.r"]m 안 밭을 노리면 분마다 마리당 B["egr.eat"] (egr_locust → locust.py).
- 사람이 뛰어서, 또는 B["egr.flee"]m 안으로 다가가면 후드득 날아올라 그날은 다시 안 온다.
- 멀찍이(B["egr.watch"]m 안, 달아나는 거리 밖) 서서 바라보기(egr_watch{id}, 하루 한 번): 마음이 고요해져 고단함 B["egr.rest"] 풀리고 기쁘다.
  B["egr.feather"] 확률로 논두렁에 떨어진 **백로 깃털**을 줍는다 (보부상이 산다).
- 기록: egr_seen, egr_watched, egr_feathers, egr_scared, egr_saves.
"""
import math

from ..config import B
from ..terrain import dist

FEATHER = "백로 깃털"


class BaengnoSystem:
    COMMANDS = {"egr_watch": ("_cmd_egr_watch", True)}

    def _egrets(self):
        e = getattr(self, "egrets", None)
        if e is None:
            e = self.egrets = {}
        return e

    def egr_locust(self, f):
        """locust.py: 메뚜기 떼가 노리는 밭 곁 논에 백로가 서 있으면 분마다 쪼아 먹는 마리."""
        n = 0
        for e in self._egrets().values():
            if not e["fly"] and dist(e["x"], e["y"], f.x, f.y) <= B["egr.r"]:
                n += 1
        if n:
            o = self.people.get(f.owner)
            if o and not getattr(o, "_egr_save_day", None) == self.day_no:
                o._egr_save_day = self.day_no
                o.egr_saves = getattr(o, "egr_saves", 0) + 1
                if o.active and not o.bot:
                    o.out.append({"k": "good", "m": "논의 백로가 긴 목을 쭉 뻗어 메뚜기를 콕콕 쪼아 먹는다."})
        return B["egr.eat"] * n

    def _egr_spawn(self):
        eg = self._egrets()
        for s in list(self.structs.values()):
            if s.kind != "논" or self.rng.random() >= B["egr.chance"]:
                continue
            if any(o.kind == "허수아비" and dist(o.x, o.y, s.x, s.y) <= B["egr.scare"] for o in self.structs.values()):
                continue
            for i in range(int(B["egr.n"])):
                a = self.rng.random() * math.tau
                eg[self.nid()] = {"x": s.x + math.cos(a) * 1.2, "y": s.y + math.sin(a) * 1.0, "field": s.id, "fly": 0.0, "ph": self.rng.random() * 6.0}

    def _egr_flee(self, e, fx, fy):
        e["fly"] = self.t
        d = max(0.1, dist(e["x"], e["y"], fx, fy))
        e["vx"], e["vy"] = (e["x"] - fx) / d * 6.0, (e["y"] - fy) / d * 6.0 - 3.0

    def _step_baengno(self, dt):
        self._egr_acc = getattr(self, "_egr_acc", 0.0) + dt
        if self._egr_acc < 1.0:
            return
        step, self._egr_acc = self._egr_acc, 0.0
        eg = self._egrets()
        day_ok = self.season in ("여름", "가을") and self.dark < 0.3 and self.weather != "storm"
        if day_ok and getattr(self, "_egr_day", None) != self.day_no:
            self._egr_day = self.day_no
            self._egr_spawn()
        for eid in list(eg):
            e = eg[eid]
            if e["fly"]:
                e["x"] += e.get("vx", 0.0) * step
                e["y"] += e.get("vy", -3.0) * step
                if self.t - e["fly"] > 12.0:
                    del eg[eid]
                continue
            if not day_ok or e["field"] not in self.structs:
                self._egr_flee(e, e["x"] - 1.0, e["y"] + 1.0)
                continue
            for p in self.people.values():
                if not p.present or not p.alive or p.waiting_train:
                    continue
                d = dist(p.x, p.y, e["x"], e["y"])
                if d <= B["egr.flee"] or (p.run and d <= B["egr.flee"] * 2.5):
                    self._egr_flee(e, p.x, p.y)
                    if not p.bot:
                        p.egr_scared = getattr(p, "egr_scared", 0) + 1
                        if p.active and self.t - getattr(p, "_egr_told", -1e9) > 30:
                            p._egr_told = self.t
                            p.out.append({"k": "info", "m": "후드득! 하얀 백로가 긴 다리를 접으며 날아올랐다. 너무 가까이 갔다."})
                    break
                if d <= B["egr.watch"] and not p.bot and getattr(p, "_egr_seen_day", None) != self.day_no:
                    p._egr_seen_day = self.day_no
                    p.egr_seen = getattr(p, "egr_seen", 0) + 1
                    if p.active and p.egr_seen <= 1:
                        p.out.append({"k": "good", "m": "논에 하얀 백로가 내려앉았다. 긴 다리로 성큼성큼, 물속을 콕 쫀다. 다가가면 날아간다. 멀찍이 서서 바라보자."})

    def _cmd_egr_watch(self, p, msg):
        e = self._egrets().get(msg.get("id"))
        if not e or e["fly"]:
            return p.say("바라볼 백로가 없다.") or True
        d = dist(p.x, p.y, e["x"], e["y"])
        if d > B["egr.watch"]:
            return p.say("너무 멀다. 조금 더 다가가자. 너무 가까이 가면 날아간다.") or True
        if getattr(p, "egr_watch_day", None) == self.day_no:
            return p.say("오늘은 백로를 한참 바라봤다.") or True
        p.egr_watch_day = self.day_no
        p.egr_watched = getattr(p, "egr_watched", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["mood.joy_secs"])
        if hasattr(p, "fatigue"):
            p.fatigue = max(0.0, getattr(p, "fatigue", 0.0) - B["egr.rest"])
        msg = "가만히 서서 백로를 바라봤다. 한 발을 들고 꼼짝 않다가, 번개처럼 목을 뻗어 미꾸라지를 낚는다. 마음이 고요해진다."
        if self.rng.random() < B["egr.feather"]:
            got = p.add(FEATHER, 1)
            if got > 0:
                p.egr_feathers = getattr(p, "egr_feathers", 0) + 1
                p.out.append({"k": "got", "m": f"+{FEATHER} 1", "item": FEATHER})
                msg += " 논두렁에 떨어진 새하얀 깃털 하나를 주웠다."
        p.say(msg, "good")
        return True

    def egr_view(self, p):
        """[[id, x, y, 나는 중, 위상], 오늘 바라봤나] — 곁(150m)에 백로가 없으면 None."""
        if p is None:
            return None
        near = [[eid, round(e["x"], 1), round(e["y"], 1), 1 if e["fly"] else 0, round(e["ph"], 1)]
                for eid, e in self._egrets().items() if dist(e["x"], e["y"], p.x, p.y) < 150]
        if not near:
            return None
        return [near, 1 if getattr(p, "egr_watch_day", None) == self.day_no else 0]
