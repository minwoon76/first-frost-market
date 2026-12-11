"""돗자리 소풍 (사백쉰셋째 장 "돗자리").

- 마른풀 4, 끈 1로 엮은 돗자리. 맑은 낮(겨울 빼고) 트인 땅에서 쓰면(items._use) 편다 (w.mats{pid: {x, y, until}}).
- 편 돗자리 B["mat.r"]m 안에 앉아 있으면(움직이지 않으면) 기력이 빨리 차고(B["mat.rest"]/초) 마음이 놓인다.
- 둘 이상 모이면 **소풍**: 모두 기쁘고 서로 알게 된다 (mat_picnics, 돗자리마다 한 번). 주민도 지나다 앉는다.
- 돗자리 위에서 먹으면 배가 B["mat.food"]배로 찬다 (items._eat 에서 mat_food_mult).
- B["mat.secs"]초가 지나거나 해가 지거나 비가 오면 개어서 주인 가방으로 돌아간다.
- 회사 야유회, 한강 둔치에 펴던 그 돗자리.
- 기록: mat_made, mat_spreads, mat_picnics, mat_rest.
"""
from ..config import B
from ..terrain import dist, WATER

MAT = "돗자리"


class DotjariSystem:
    def mat_made(self, p, name):
        if name == MAT:
            p.mat_made = getattr(p, "mat_made", 0) + 1

    def _mats(self):
        m = getattr(self, "mats", None)
        if m is None:
            m = self.mats = {}
        return m

    def mat_here(self, p):
        for k, v in self._mats().items():
            if dist(v["x"], v["y"], p.x, p.y) <= B["mat.r"]:
                return v
        return None

    def mat_food_mult(self, p):
        return B["mat.food"] if self.mat_here(p) is not None else 1.0

    def mat_view(self):
        return [[int(k), round(v["x"], 1), round(v["y"], 1), int(v.get("n", 1))] for k, v in self._mats().items()]

    def mat_spread(self, p):
        """items._use: 돗자리를 편다."""
        if not p.has(MAT):
            return
        if self.season == "겨울":
            return p.say("언 땅에 돗자리라니. 봄이 오면 펴자.")
        if self.weather in ("rain", "storm") or self.dark > 0.3:
            return p.say("돗자리는 맑은 낮에 편다.")
        if self.cell(p.x, p.y) == WATER:
            return p.say("물 위엔 못 편다.")
        if str(p.id) in self._mats():
            return p.say("벌써 펴 둔 돗자리가 있다.")
        p.take(MAT)
        self._mats()[str(p.id)] = {"x": round(p.x, 1), "y": round(p.y, 1), "until": self.t + B["mat.secs"], "n": 1, "picnic": False}
        p.mat_spreads = getattr(p, "mat_spreads", 0) + 1
        p.gather_until, p.gather_at = self.t + B["mat.secs"], (p.x, p.y)   # 곁 주민 하나가 와서 앉는다 (bots.listen_maybe)
        for o in sorted(self.people.values(), key=lambda o: dist(o.x, o.y, p.x, p.y)):
            if o is p or not o.bot or not o.active or o.downed or o.action or dist(o.x, o.y, p.x, p.y) > B["mat.call"] or o.bot.role == "thief":
                continue
            o.bot.listen_to = p.id
            break
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 풀밭에 돗자리를 폈다. 와서 앉으라고 손짓한다.", p.x, p.y)
        p.say("탁탁 털어 돗자리를 폈다. 신발 벗고 앉으니 회사 야유회 날 한강 둔치 같다. 곁에 와 앉으면 같이 쉰다.", "good")
        return True

    def _mat_fold(self, k, why):
        v = self._mats().pop(k, None)
        o = self.people.get(int(k))
        if v is None or o is None:
            return
        if getattr(o, "gather_at", None) == (v["x"], v["y"]):
            o.gather_until = self.t
        o.inv[MAT] = o.inv.get(MAT, 0) + 1
        if o.active and not o.bot:
            o.out.append({"k": "info", "m": f"{why} 돗자리를 개어 챙겼다."})

    def _step_dotjari(self, dt):
        m = self._mats()
        if not m:
            return
        for k in list(m):
            v = m[k]
            if self.t >= v["until"]:
                self._mat_fold(k, "한참 쉬었다.")
            elif self.weather in ("rain", "storm"):
                self._mat_fold(k, "빗방울이 듣는다.")
            elif self.dark > 0.45:
                self._mat_fold(k, "해가 진다.")
        for k, v in m.items():
            sit = []
            for o in self.people.values():
                if not o.alive or not o.present or o.downed or dist(o.x, o.y, v["x"], v["y"]) > B["mat.r"]:
                    continue
                if o.action and o.action.get("kind") not in (None, "eat"):
                    continue
                sit.append(o)
            v["n"] = len(sit)
            for o in sit:
                o.stamina = min(100.0, getattr(o, "stamina", 100.0) + B["mat.rest"] * dt)
                if not o.bot:
                    o.mat_rest = getattr(o, "mat_rest", 0.0) + dt
            if len(sit) >= 2 and not v.get("picnic"):
                v["picnic"] = True
                for o in sit:
                    o.joy = max(getattr(o, "joy", 0.0), B["mat.joy"])
                    for q in sit:
                        if q is not o:
                            o.known.add(q.id)
                    if not o.bot:
                        o.mat_picnics = getattr(o, "mat_picnics", 0) + 1
                        o.say(f"돗자리에 {len(sit)}명이 둘러앉았다. 소풍이다! 하늘 보고 누워 수다를 떤다.", "good")
                    elif hasattr(o.bot, "chat_maybe"):
                        o.bot.chat_maybe("picnic", 30)
