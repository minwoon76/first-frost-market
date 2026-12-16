"""두꺼비 (이백아홉째 장 "두꺼비").

- 여름·가을, 비가 오거나 막 그친(B["toad.after"]초) 저녁·밤이면 B["toad.every"]초마다 B["toad.chance"] 확률로
  내 집(지붕 있는 집, recipes home) 문턱에 두꺼비가 엉금엉금 찾아온다 (집 inv "두꺼비" = 떠날 때).
- 들이기(toad_keep{id}): 집 곁에서 열매 1을 놓아 주면 두꺼비가 집에 눌러앉는다 — **업두꺼비** (집 inv "업", 영영).
  안 들이면 아침에 떠난다. 해치지 않는다.
- 업두꺼비가 있는 집 B["toad.range"]m 안에선 모기가 덜 문다 (mosquito ×B["toad.mosq"]).
  아침마다 집 곁(B["toad.range"]m)에 있으면 B["toad.luck"] 확률로 "복이 든다" — 기쁨과, 가끔 문턱에 열매 B["toad.gift"].
- 두껍아 두껍아(toad_sand): 강가 모래밭(muk_water)에서 손등에 모래를 덮고 두드려 모래집을 짓는다 (B["toad.sand_time"]초, FINISH "toadsand").
  "두껍아 두껍아 헌 집 줄게 새 집 다오" — 기쁨. 곁(B["toad.pair"]m)에 사람이 있으면 함께 부른다.
- 기록: toad_seen, toad_kept, toad_lucks, toad_sand.
"""
from ..config import B, RECIPES
from ..terrain import dist

TOAD = "두꺼비"
UP = "업"


def is_house(s):
    return bool((RECIPES.get(s.kind) or {}).get("home"))


class DukkeobiSystem:
    COMMANDS = {
        "toad_keep": ("_cmd_toad_keep", True),
        "toad_sand": ("_cmd_toad_sand", True),
    }

    def toad_wet(self):
        return self.weather in ("rain", "storm") or self.t - getattr(self, "_toad_rain_t", -1e9) <= B["toad.after"]

    def toad_home(self, p):
        """p 가까이 업두꺼비 든 집."""
        for s in self.structs.values():
            if s.inv.get(UP) and is_house(s) and dist(s.x, s.y, p.x, p.y) <= B["toad.range"]:
                return s
        return None

    def toad_mosq(self, p):
        return B["toad.mosq"] if self.toad_home(p) else 1.0

    def _cmd_toad_keep(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or not is_house(s) or dist(p.x, p.y, s.x, s.y) > B["toad.reach"]:
            return p.say("집 문턱 곁에 서야 한다.")
        if s.owner != p.id:
            return p.say("남의 집 두꺼비다.")
        if s.inv.get(UP):
            return p.say("업두꺼비가 벌써 이 집에 산다.")
        if not s.inv.get(TOAD):
            return p.say("문턱에 두꺼비가 없다. 비 오는 저녁에 찾아온다.")
        if p.inv.get("열매", 0) < 1:
            return p.say("두꺼비 앞에 놓아 줄 열매가 없다.")
        p.take("열매", 1)
        s.inv.pop(TOAD, None)
        s.inv[UP] = 1
        self.structs_changed = True
        p.toad_kept = getattr(p, "toad_kept", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["toad.joy"])
        p.say("문턱의 두꺼비 앞에 열매를 놓아 주었다. 두꺼비가 끔뻑 눈을 감더니 마루 밑으로 엉금엉금 들어간다. 업두꺼비가 들었다! 복이 깃들고 모기도 덜 하겠다.", "good")

    def _cmd_toad_sand(self, p, msg):
        if not self.muk_water(p):
            return p.say("강가 모래밭으로 가야 한다.")
        if self.season == "겨울":
            return p.say("모래가 꽁꽁 얼었다.")
        self._set_action(p, "toadsand", B["toad.sand_time"], {})

    def _finish_toadsand(self, p, a):
        p.toad_sand = getattr(p, "toad_sand", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["toad.sand_joy"])
        mate = next((q for q in self.people.values() if q is not p and q.alive and q.present
                     and dist(q.x, q.y, p.x, p.y) <= B["toad.pair"]), None)
        if mate:
            mate.joy = max(getattr(mate, "joy", 0.0), B["toad.sand_joy"])
            if not mate.bot:
                mate.out.append({"k": "good", "m": f"{self.label_for(mate, p)}와(과) 모래밭에서 두껍아 두껍아를 불렀다."})
        p.say("손등에 젖은 모래를 소복이 덮고 토닥토닥. \"두껍아 두껍아 헌 집 줄게 새 집 다오.\" 손을 살며시 빼니 모래집이 섰다!"
              + (f" {mate.name}와(과) 함께 부르니 더 신난다." if mate else ""), "good")

    def _step_dukkeobi(self, dt):
        if self.weather in ("rain", "storm"):
            self._toad_rain_t = self.t
        self._toad_acc = getattr(self, "_toad_acc", 0.0) + dt
        if self._toad_acc < B["toad.every"]:
            return
        self._toad_acc = 0.0
        morning = self.tod < B["toad.morning"]
        day = self.day_no
        for s in list(self.structs.values()):
            if not is_house(s):
                continue
            o = self.people.get(s.owner)
            if s.inv.get(TOAD) and (morning or self.season not in ("여름", "가을")):   # 아침이면 떠난다
                s.inv.pop(TOAD, None)
                self.structs_changed = True
                continue
            if s.inv.get(UP):
                if morning and o and o.alive and o.present and getattr(o, "toad_luck_day", None) != day and dist(o.x, o.y, s.x, s.y) <= B["toad.range"]:
                    o.toad_luck_day = day
                    if self.rng.random() < B["toad.luck"]:
                        o.toad_lucks = getattr(o, "toad_lucks", 0) + 1
                        o.joy = max(getattr(o, "joy", 0.0), B["toad.joy"])
                        got = o.add("열매", int(B["toad.gift"])) if B["toad.gift"] else 0
                        if not o.bot:
                            o.say("마루 밑 업두꺼비가 끔뻑. 아침부터 일이 술술 풀릴 것 같다." + (f" 문턱에 누가 놓고 간 열매 {got}개가 있다!" if got else ""), "good")
                continue
            if s.inv.get(TOAD) or self.season not in ("여름", "가을") or self.dark < 0.3 or not self.toad_wet():
                continue
            if not o or not o.alive or not o.present or self.rng.random() >= B["toad.chance"]:
                continue
            s.inv[TOAD] = 1
            self.structs_changed = True
            o.toad_seen = getattr(o, "toad_seen", 0) + 1
            if not o.bot:
                o.out.append({"k": "good", "m": "비 그친 저녁, 집 문턱에 커다란 두꺼비가 엉금엉금 찾아왔다. 열매 하나 놓아 주면 업두꺼비로 눌러앉을지도."})

