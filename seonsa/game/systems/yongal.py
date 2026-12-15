"""용알 뜨기 (칠백일흔두째 장 "용알 뜨기").

- 정월 대보름(bureom_day) 이른 아침(tod < B["yal.until"]), 우물 물에 하늘에서 내려온 용이 알을 낳아 둔다고들 했다.
  그날 그 우물에서 **가장 먼저** 물을 뜨는 사람(yal_scoop{id}, 우물 B["yal.reach"]m)이 용알을 뜬다 → 용알 물 1.
  먼저 뜬 사람은 지푸라기를 띄워 표시한다 (우물 inv "용알날" = 그날, "용알임자" = 뜬 사람).
  늦게 온 사람은 떠 있는 지푸라기를 보고 안다: "누가 먼저 떴구나" (yal_late).
- 용알 뜬 우물은 그해(설까지) 물이 덜 흐려진다: uchigi uchi_dirty 문턱 × B["yal.clear"] (yal_clear).
- 용알 물 마시기 (items._use → yal_drink): 한 해 운수 대통 — 기쁨 B["yal.joy"]초, 고단함 -B["yal.ease"].
- 기록: yal_scoops, yal_late, yal_drinks.
"""
from ..config import B
from ..terrain import dist

WELL = "우물"
EGG = "용알 물"


class YongalSystem:
    COMMANDS = {"yal_scoop": ("_cmd_yal_scoop", True)}

    def yal_morning(self):
        return self.bureom_day() and self.tod < B["yal.until"]

    def _yal_taken(self, s):
        return s.inv.get("용알날") == self.day_no

    def yal_clear(self, s):
        """uchi_dirty 문턱 배: 올해 용알 뜬 우물이면 B["yal.clear"]."""
        y = s.inv.get("용알해")
        return B["yal.clear"] if (y is not None and y == self.seol_year()) else 1.0

    def _yal_well_near(self, p, r):
        best = None
        for s in self.structs.values():
            if s.kind == WELL:
                d = dist(s.x, s.y, p.x, p.y)
                if d <= r and (best is None or d < best[0]):
                    best = (d, s)
        return best[1] if best else None

    def _cmd_yal_scoop(self, p, msg):
        s = self.structs.get(msg.get("id")) if msg.get("id") is not None else None
        if s is None or s.kind != WELL or dist(s.x, s.y, p.x, p.y) > B["yal.reach"]:
            s = self._yal_well_near(p, B["yal.reach"])
        if s is None:
            return p.say("우물 곁으로 가자.") or True
        if not self.yal_morning():
            return p.say("용알은 정월 대보름 이른 아침에만 뜬다.") or True
        if self._yal_taken(s):
            if s.inv.get("용알임자") != p.id:
                p.yal_late = getattr(p, "yal_late", 0) + 1
                o = self.people.get(s.inv.get("용알임자"))
                who = self.label_for(p, o) if o else "누군가"
                return p.say(f"우물에 지푸라기가 동동 떠 있다. {who}이(가) 먼저 용알을 떠 갔다. 내년엔 닭 울기 전에 나오자.", "info") or True
            return p.say("올해 용알은 내가 떴다.") or True
        if p.add(EGG, 1) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        s.inv["용알날"] = self.day_no
        s.inv["용알해"] = self.seol_year()
        s.inv["용알임자"] = p.id
        self.structs_changed = True
        p.yal_scoops = getattr(p, "yal_scoops", 0) + 1
        p.out.append({"k": "got", "m": "+용알 물", "item": EGG})
        p.say("동트기 무섭게 두레박을 내렸다. 맑은 첫물에 달빛이 알처럼 동그랗게 떠 있다 — 용알이다! 지푸라기를 띄워 먼저 떴다고 표시했다. 올해 이 우물 물은 오래 맑겠다.", "good")
        self.chr_add(f"{p.name}이(가) 대보름 아침 용알을 떴다")
        return True

    def yal_drink(self, p):
        if not p.take(EGG):
            return
        p.yal_drinks = getattr(p, "yal_drinks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["yal.joy"])
        if not p.bot:
            self._mom_set(p, self.fatigue_of(p) - B["yal.ease"])
        p.say("용알 물을 한 모금씩 아껴 마셨다. 차고 단 물이 목을 타고 내려가며 몸이 개운하다. 올 한 해 운수 대통이다!", "good")

    def yal_view(self, p):
        """대보름 아침일 때 가까운 우물(300m) [x, y, id, 먼저 떴나(누가) 1/0, 내가 떴나 1/0, 떠갈 수 있나 1/0] 또는 None."""
        if p.bot or not self.yal_morning():
            return None
        best = self._yal_well_near(p, 300.0)
        if best is None:
            return None
        taken = self._yal_taken(best)
        mine = taken and best.inv.get("용알임자") == p.id
        can = (not taken) and dist(best.x, best.y, p.x, p.y) <= B["yal.reach"]
        return [round(best.x, 1), round(best.y, 1), best.id, 1 if taken else 0, 1 if mine else 0, 1 if can else 0]
