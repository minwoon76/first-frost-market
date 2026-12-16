"""늑대 떼와 가축 (여든여덟째 장 "늑대 울음").

- 겨울·늦가을, 해 질 녘(어둠 > 0.3) 멀리서 늑대 울음이 들린다: 가축(닭장의 닭, 토끼 우리의 토끼)을 치는 사람마다
  B["wolf.chance"] 확률로 오늘 밤 늑대 떼가 그 우리 하나를 노린다 (주인에게 알림, me.wolfWarn).
- 밤이 깊으면(어둠 > 0.6) B["wolf.delay_min"]~B["wolf.delay_max"]초 뒤 늑대 떼가 우리로 내려온다.
  그때 우리가 **지켜지면** 물러간다: 울타리 안, 타는 횃대·모닥불 불빛(+2m) 안, 길든 개가 B["wolf.dog"]m 안,
  횃불 든 사람이 B["wolf.guard"]m 안. 아니면 가축 한 마리를 물어 간다.
- 기록: wolf_wards(지켜 낸 밤), wolf_losses.
"""
from ..config import B
from ..terrain import dist

PENS = {"닭장": "닭", "토끼 우리": "토끼"}


class WolfSystem:
    def init_wolf(self):
        self._wolf_acc = 0.0
        self._wolf_warn_day = -1
        self._wolf_night_day = -1
        self.wolf_raids = {}   # 우리 id → {"x","y","owner","at"(None이면 아직 밤이 덜 깊음),"res"(0 오는 중, 1 물러감, 2 물어 감),"end"}

    def wolf_season(self):
        return self.season == "겨울" or (self.season == "가을" and self.day_no % 6 in (5, 0))

    def wolf_guarded(self, s):
        if self.in_fence(s.x, s.y):
            return "울타리"
        if self.torchpost_at(s.x, s.y, 2.0):
            return "횃대 불빛"
        if any(f.lit and f.fuel > 0 and dist(f.x, f.y, s.x, s.y) < f.radius + 2 for f in self.fires.values()):
            return "모닥불 빛"
        if self.alarm_ring(s.x, s.y, "늑대 떼"):   # 경보기 (gyeongbo.py)
            return "경보기"
        if self.snowman_guard(s):   # 눈사람을 사람으로 본다 (nunsaram.py)
            return "눈사람"
        for d in self.dogs.values():
            if d.owner is not None and dist(d.x, d.y, s.x, s.y) < B["wolf.dog"]:
                return "개"
        for p in self.people.values():
            if p.active and p.torch > 0 and dist(p.x, p.y, s.x, s.y) < B["wolf.guard"]:
                return "횃불"
        return None

    def wolf_view(self):
        return [[sid, round(r["x"], 1), round(r["y"], 1), round(r["at"] - self.t, 1), r["res"]]
                for sid, r in self.wolf_raids.items() if r["at"] is not None and -12 < self.t - r["at"] < 12]

    def wolf_warn(self, p):
        return [[sid, round(r["x"], 1), round(r["y"], 1), None if r["at"] is None else max(0, round(r["at"] - self.t))]
                for sid, r in self.wolf_raids.items() if r["owner"] == p.id and r["res"] == 0]

    def _step_wolf(self, dt):
        self._wolf_acc += dt
        if self._wolf_acc < 1.0:
            return
        self._wolf_acc = 0.0
        for sid in [k for k, r in self.wolf_raids.items() if r["res"] and self.t > r["end"]]:
            del self.wolf_raids[sid]
        dark = self.dark
        if dark < 0.2 and self.wolf_raids:   # 날이 새면 오지 않은 늑대는 돌아간다
            self.wolf_raids = {k: r for k, r in self.wolf_raids.items() if r["res"]}
        if not self.wolf_season():
            return
        if dark > 0.3 and self._wolf_warn_day != self.day_no and not self.wolf_raids:
            self._wolf_warn_day = self.day_no
            owners = {}
            for s in self.structs.values():
                a = PENS.get(s.kind)
                if a and s.inv.get(a, 0) > 0 and s.owner is not None:
                    o = self.people.get(s.owner)
                    if o and not o.bot:
                        owners.setdefault(o.id, []).append(s)
            for oid, pens in owners.items():
                if self.rng.random() >= B["wolf.chance"]:
                    continue
                s = self.rng.choice(pens)
                o = self.people[oid]
                self.wolf_raids[s.id] = {"x": s.x, "y": s.y, "owner": oid, "at": None, "res": 0, "end": 0}
                if o.active:
                    o.out.append({"k": "warn", "m": f"아우우우... 산 너머에서 늑대 울음이 들린다. 오늘 밤 {s.kind} 쪽으로 내려올 것 같다. 횃대·모닥불을 밝히거나 울타리·개로 지키자."})
        if dark > 0.6:
            for sid, r in self.wolf_raids.items():
                if r["at"] is None:
                    r["at"] = self.t + self.rng.uniform(B["wolf.delay_min"], B["wolf.delay_max"])
        for sid, r in list(self.wolf_raids.items()):
            if r["res"] or r["at"] is None or self.t < r["at"]:
                continue
            s = self.structs.get(sid)
            o = self.people.get(r["owner"])
            r["end"] = self.t + 10
            if not s:
                r["res"] = 1
                continue
            why = self.wolf_guarded(s)
            if why:
                r["res"] = 1
                if o:
                    o.wolf_wards = getattr(o, "wolf_wards", 0) + 1
                    if o.active:
                        o.out.append({"k": "good", "m": f"늑대 떼가 {s.kind} 앞까지 왔다가 {why}에 눈을 번뜩이며 물러갔다."})
                continue
            a = PENS[s.kind]
            r["res"] = 2
            if s.inv.get(a, 0) > 0:
                s.inv[a] -= 1
                if s.inv[a] <= 0:
                    del s.inv[a]
                self.structs_changed = True
                if o:
                    o.wolf_losses = getattr(o, "wolf_losses", 0) + 1
                    if o.active:
                        o.out.append({"k": "warn", "m": f"캥! 늑대 떼가 {s.kind}을(를) 덮쳐 {a} 한 마리를 물어 갔다... 우리 곁에 불을 밝혀 두자."})
