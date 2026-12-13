"""여우 (백마흔둘째 장 "여우와 올무").

- 봄·여름·가을 밤, 해 질 녘에 사람이 친 닭장(닭이나 알이 있는 곳)마다 B["fox.chance"]로 여우가 노린다.
  주인은 닭장 곁 풀숲에 여우 발자국을 본다 (알림, me.foxWarn). 여우는 꾀가 많아 불빛·울타리로는 못 막는다.
- 밤이 깊으면(어둠 > 0.6) B["fox.delay_min"]~B["fox.delay_max"]초 뒤 여우가 닭장에 숨어든다:
  길든 개가 B["fox.dog"]m 안이면 짖어 쫓는다 (fox_wards). 닭장에 **올무**(끈 2, fox_snare{id})를 놓았으면
  여우가 걸린다 (닭장 inv "여우", 올무는 닳아 없어짐, fox_caught). 아니면 알을, 알이 없으면 닭 한 마리를 물어 간다 (fox_losses).
- 걸린 여우는 닭장에서 거둔다 (fox_take{id}): 여우 가죽 1. **여우 목도리**(여우 가죽 1, 뼈바늘)를 두르면
  추위가 B["fox.scarf"]배 (weather_cold).
- 저장: 닭장 inv "올무"/"여우". 습격 계획(fox_raids)은 저장 안 함.
"""
from ..config import B
from ..terrain import dist

COOP = "닭장"
SNARE = "올무"
FOX = "여우"
PELT = "여우 가죽"
SCARF = "여우 목도리"


class YeouSystem:
    COMMANDS = {
        "fox_snare": ("_cmd_fox_snare", True),
        "fox_take": ("_cmd_fox_take", True),
    }

    def init_yeou(self):
        self._fox_acc = 0.0
        self._fox_warn_day = -1
        self.fox_raids = {}   # 닭장 id → {"x","y","owner","at","res"(0 오는 중, 1 쫓김, 2 물어 감, 3 올무에 걸림),"end"}

    def fox_season(self):
        return self.season != "겨울"

    def fox_scarf(self, p):
        return B["fox.scarf"] if (p.has(SCARF) or p.has("털목도리")) else 1.0   # 털목도리 (sanyang.py)

    def fox_warn(self, p):
        return [[sid, round(r["x"], 1), round(r["y"], 1)] for sid, r in self.fox_raids.items() if r["owner"] == p.id and r["res"] == 0]

    def fox_view(self):
        return [[sid, round(r["x"], 1), round(r["y"], 1), round(r["at"] - self.t, 1), r["res"]]
                for sid, r in self.fox_raids.items() if r["at"] is not None and -10 < self.t - r["at"] < 14]

    def fox_dogged(self, s):
        return any(d.owner is not None and dist(d.x, d.y, s.x, s.y) < B["fox.dog"] for d in self.dogs.values())

    def _coop_near(self, p, sid):
        s = self.structs.get(sid)
        if not s or s.kind != COOP or dist(s.x, s.y, p.x, p.y) > B["fox.reach"]:
            return None
        return s

    def _cmd_fox_snare(self, p, msg):
        s = self._coop_near(p, msg.get("id"))
        if not s:
            return p.say("닭장 곁에서 올무를 놓는다.")
        if s.inv.get(SNARE) or s.inv.get(FOX):
            return p.say("올무가 이미 놓여 있다.")
        if p.inv.get("끈", 0) < B["fox.cord"]:
            return p.say(f"올무를 꼬려면 끈 {B['fox.cord']}가닥이 있어야 한다.")
        p.take("끈", B["fox.cord"])
        s.inv[SNARE] = 1
        self.structs_changed = True
        p.fox_snares = getattr(p, "fox_snares", 0) + 1
        p.say("닭장 개구멍 앞에 끈으로 올무를 매어 두었다. 여우가 머리를 들이밀면 조여든다.", "good")

    def _cmd_fox_take(self, p, msg):
        s = self._coop_near(p, msg.get("id"))
        if not s or not s.inv.get(FOX):
            return p.say("올무에 걸린 것이 없다.")
        if p.add(PELT) == 0:
            return p.say("가방이 꽉 찼다.")
        del s.inv[FOX]
        self.structs_changed = True
        p.fox_pelts = getattr(p, "fox_pelts", 0) + 1
        p.say("올무에 걸린 여우를 거뒀다. 붉은 털이 윤기 난다. 여우 가죽 하나.", "good")

    def _step_yeou(self, dt):
        self._fox_acc += dt
        if self._fox_acc < 1.0:
            return
        self._fox_acc = 0.0
        for sid in [k for k, r in self.fox_raids.items() if r["res"] and self.t > r["end"]]:
            del self.fox_raids[sid]
        dark = self.dark
        if dark < 0.2 and self.fox_raids:
            self.fox_raids = {k: r for k, r in self.fox_raids.items() if r["res"]}
        if not self.fox_season():
            return
        if dark > 0.3 and self._fox_warn_day != self.day_no:
            self._fox_warn_day = self.day_no
            for s in self.structs.values():
                if s.kind != COOP or s.owner is None or s.id in self.fox_raids or not (s.inv.get("닭", 0) or s.inv.get("알", 0)):
                    continue
                o = self.people.get(s.owner)
                if not o or o.bot or self.rng.random() >= B["fox.chance"]:
                    continue
                self.fox_raids[s.id] = {"x": s.x, "y": s.y, "owner": o.id, "at": None, "res": 0, "end": 0}
                if o.active:
                    o.fox_seen = getattr(o, "fox_seen", 0) + 1
                    o.out.append({"k": "warn", "m": "닭장 곁 풀숲에 작은 발자국이 찍혀 있다. 여우다. 오늘 밤 닭장을 노릴 것 같다. 불빛으론 못 막는다. 개를 두거나 끈으로 올무를 놓자."})
        if dark > 0.6:
            for r in self.fox_raids.values():
                if r["at"] is None:
                    r["at"] = self.t + self.rng.uniform(B["fox.delay_min"], B["fox.delay_max"])
        for sid, r in list(self.fox_raids.items()):
            if r["res"] or r["at"] is None or self.t < r["at"]:
                continue
            s = self.structs.get(sid)
            o = self.people.get(r["owner"])
            r["end"] = self.t + 12
            if not s:
                r["res"] = 1
                continue
            tell = (lambda m, k="info": o.out.append({"k": k, "m": m})) if o and o.active else (lambda m, k="info": None)
            if self.goo_honk(s, o, "여우"):   # 거위 (geowi.py)
                r["res"] = 1
                continue
            if self.fox_dogged(s):
                r["res"] = 1
                if o:
                    o.fox_wards = getattr(o, "fox_wards", 0) + 1
                tell("컹컹! 개가 짖자 닭장에 숨어들던 여우가 꼬리를 감추고 달아났다.", "good")
                continue
            if s.inv.get(SNARE):
                r["res"] = 3
                del s.inv[SNARE]
                s.inv[FOX] = 1
                self.structs_changed = True
                if o:
                    o.fox_caught = getattr(o, "fox_caught", 0) + 1
                tell("깨갱! 닭장 쪽에서 소리가 났다. 여우가 올무에 걸렸다! 아침에 거두자.", "good")
                continue
            r["res"] = 2
            a = "알" if s.inv.get("알", 0) > 0 else "닭"
            if s.inv.get(a, 0) > 0:
                s.inv[a] -= 1
                if s.inv[a] <= 0:
                    del s.inv[a]
                self.structs_changed = True
                if o:
                    o.fox_losses = getattr(o, "fox_losses", 0) + 1
                tell(f"꼬꼬댁! 여우가 닭장에 숨어들어 {a} 하나를 물고 달아났다... 올무를 놓거나 개를 두자.", "warn")
