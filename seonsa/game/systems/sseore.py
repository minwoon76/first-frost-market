"""써레질 (칠백마흔여섯째 장 "써레").

- 장작 3·끈 2·돌도끼로 "써레"를 짠다 (빗살처럼 이빨 박은 나무틀).
- 써레질 (srr_harrow{id}): 봄·초여름(여름 B["srr.early"]일째까지), 물 찬 논(물기 ≥ B["farm.paddy_wet"]) 곁(B["srr.reach"]m)에서
  B["srr.time"]초 동안 써레를 끌어 흙덩이를 부수고 논바닥을 판판하게 고른다 (기운 B["srr.stamina"]).
  말을 데리고 있으면(탄 말) 한결 수월하다 (기운 반).
  → 논 짐 "써레질" = 그날. B["srr.days"]일 동안:
  · 물이 고루 퍼져 벼가 B["srr.grow"]배 잘 자란다 (farming → srr_grow).
  · 흙탕물이 가라앉으며 김 씨를 덮어 김이 B["srr.kim"]배로 덜 돋는다 (kimmae → srr_kim).
- 남의 논도 써레질해 줄 수 있다 (주인에게 알림, 품앗이처럼 정 +1).
- 기록: srr_harrows, srr_helped.
"""
from ..config import B
from ..terrain import dist

KEY = "써레질"


class SseoreSystem:
    COMMANDS = {"srr_harrow": ("_cmd_srr_harrow", True)}

    def srr_season(self):
        return self.season == "봄" or (self.season == "여름" and self.season_day()[0] <= int(B["srr.early"]))

    def _srr_live(self, s):
        d = s.inv.get(KEY)
        return s.kind == "논" and d is not None and 0 <= self.day_no - int(d) <= int(B["srr.days"])

    def srr_grow(self, s):
        return B["srr.grow"] if self._srr_live(s) else 1.0

    def srr_kim(self, s):
        return B["srr.kim"] if self._srr_live(s) else 1.0

    def _srr_paddy(self, p, sid=None):
        best = None
        for s in self.structs.values():
            if s.kind != "논" or (sid is not None and s.id != sid):
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["srr.reach"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _srr_cost(self, p):
        return B["srr.stamina"] * (0.5 if self.riding(p) else 1.0)

    def _cmd_srr_harrow(self, p, msg):
        s = self._srr_paddy(p, msg.get("id"))
        if s is None:
            return p.say("논 곁으로 가야 써레질을 한다.") or True
        if not p.has("써레"):
            return p.say("써레가 없다. 장작에 이빨을 박아 짜자.") or True
        if not self.srr_season():
            return p.say("써레질은 모내기 앞뒤, 봄이나 초여름에 한다.") or True
        if s.inv.get("물", 0) < B["farm.paddy_wet"]:
            return p.say("논에 물이 차야 써레질을 한다. 물꼬부터 트자.") or True
        if self._srr_live(s) and int(s.inv.get(KEY)) == self.day_no:
            return p.say("오늘 벌써 판판하게 골랐다.") or True
        if p.stamina < self._srr_cost(p):
            return p.say("기운이 없어 써레를 못 끌겠다. 쉬었다 하자.") or True
        self._set_action(p, "srr", B["srr.time"], {"sid": s.id})
        return True

    def _finish_srr(self, p, a):
        s = self.structs.get(a.get("sid"))
        if not s or s.kind != "논":
            return p.say("논이 없어졌다.")
        p.stamina = max(0.0, p.stamina - self._srr_cost(p))
        s.inv[KEY] = self.day_no
        self.structs_changed = True
        p.srr_harrows = getattr(p, "srr_harrows", 0) + 1
        how = "말에 써레를 매어 끄니 흙덩이가 금세 부서진다." if self.riding(p) else "써레를 어깨에 걸고 진흙탕을 이리저리 끌었다."
        msg = f"{how} 흙덩이가 풀리고 논바닥이 거울처럼 판판해졌다. 물이 고루 퍼져 벼가 잘 자라고, 가라앉는 흙탕이 김 씨를 덮는다."
        o = self.people.get(s.owner)
        if o and o is not p:
            p.srr_helped = getattr(p, "srr_helped", 0) + 1
            if o.active:
                o.out.append({"k": "good", "m": f"{p.name}이(가) 내 논을 써레질해 주었다. 논바닥이 판판하다."})
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            msg += " 이웃 논을 골라 주니 마음이 뿌듯하다."
        p.say(msg, "good")
        if p.srr_harrows == 1:
            self.chr_add(f"{p.name}이(가) 써레를 짜 논을 판판하게 골랐다")

    def srr_view(self, p):
        """[곁 논 id(써레질 할 수 있으면), [[써레질한 논 x, y]…(40m 안)]] — 써레질 철에 써레가 있거나 써레질한 논이 곁에 있으면."""
        if p.bot:
            return None
        done = [[round(s.x, 1), round(s.y, 1)] for s in self.structs.values()
                if self._srr_live(s) and dist(s.x, s.y, p.x, p.y) <= 40]
        can = 0
        if p.has("써레") and self.srr_season():
            s = self._srr_paddy(p)
            if s is not None and s.inv.get("물", 0) >= B["farm.paddy_wet"] and not (self._srr_live(s) and int(s.inv.get(KEY)) == self.day_no):
                can = s.id
        if not can and not done and not (self.srr_season() and p.has("써레")):
            return None
        return [can, done]
