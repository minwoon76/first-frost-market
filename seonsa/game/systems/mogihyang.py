"""모기향 (사백쉰일곱째 장 "모기향").

- **모기향**(레시피: 쑥 2, 송진 1 → 넷): 말린 쑥 가루를 송진으로 반죽해 뱅글뱅글 똬리로 말린 향.
  모깃불(쑥 다발을 얹은 모닥불)을 지필 수 없는 강가 낚시터·논두렁·남의 집 마당에서도 하나 꽂아 두면 된다.
- 쓰면(items._use) 선 자리에 꽂고 불을 붙인다: 불씨(횃불·라이터·부싯돌·성냥, 또는 B["coil.fire"]m 안 모닥불)가 있어야 한다.
  비 오면 못 붙이고, 피워 둔 것도 비에 꺼진다. 한 똬리는 B["coil.secs"]초 탄다 (w.coils 세계 저장).
- 피운 모기향 B["coil.r"]m 안에선 모기가 못 문다 (mosquito.mosq_guarded → "모기향"). 곁에 있는 사람 모두.
- 곁에서 맡는 향이 마음을 가라앉힌다: 여름밤 향 곁에서 자면 B["coil.joy"]초 기쁨, 한 밤 한 번.
- 남의 곁에 피워 주면(곁 B["coil.r"]m 안 다른 사람) 그 사람이 고마워한다: 이름을 알고, 주민이면 helped +1.
- 다 타면 동그란 재 똬리만 남는다 (view coils [id, x, y, 남은 비율]).
- 기록: coil_made, coil_lit, coil_guarded(모기향에 지켜진 밤), coil_shared.
"""
from ..config import B
from ..terrain import dist

COIL = "모기향"


class MogihyangSystem:
    def coil_made(self, p, name):
        if name != COIL:
            return
        p.coil_made = getattr(p, "coil_made", 0) + 1
        if p.coil_made <= 1 and not p.bot:
            p.say("쑥 가루를 송진에 개어 뱅글뱅글 똬리로 말았다. 여름밤 할머니가 마루 밑에 피워 두던 그 냄새.", "good")

    def _coils(self):
        c = getattr(self, "coils", None)
        if c is None:
            c = self.coils = {}
        return c

    def coil_at(self, x, y):
        for v in self._coils().values():
            if v["until"] > self.t and dist(v["x"], v["y"], x, y) <= B["coil.r"]:
                return v
        return None

    def coil_view(self):
        out = []
        for k, v in self._coils().items():
            left = max(0.0, (v["until"] - self.t) / max(1.0, v["secs"]))
            out.append([int(k), round(v["x"], 1), round(v["y"], 1), round(left, 2)])
        return out

    def coil_can_light(self, p):
        if getattr(p, "torch", 0) > 0 or p.has("라이터") or p.has("부싯돌") or p.has("성냥"):
            return True
        return any(f.lit and dist(f.x, f.y, p.x, p.y) <= B["coil.fire"] for f in self.fires.values())

    def coil_light(self, p):
        """items._use: 모기향."""
        if not p.has(COIL) or p.downed:
            return
        if self.weather in ("rain", "storm"):
            return p.say("비가 와서 모기향에 불이 붙지 않는다.")
        if not self.coil_can_light(p):
            return p.say("불씨가 없다. 횃불이나 부싯돌을 가지고 있거나 모닥불 곁이어야 붙인다.")
        if self.coil_at(p.x, p.y):
            return p.say("곁에 벌써 모기향이 타고 있다.")
        p.inv[COIL] -= 1
        if p.inv[COIL] <= 0:
            del p.inv[COIL]
        self._coil_seq = getattr(self, "_coil_seq", 0) + 1
        key = str(int(self.t * 10) % 1000000 * 100 + self._coil_seq % 100)
        self._coils()[key] = {"x": p.x, "y": p.y, "until": self.t + B["coil.secs"], "secs": B["coil.secs"], "by": p.id}
        p.coil_lit = getattr(p, "coil_lit", 0) + 1
        others = [o for o in self.people.values() if o is not p and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["coil.r"]]
        for o in others:
            o.known.add(p.id)
            p.known.add(o.id)
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.bot.chat_maybe("coil", 60)
            else:
                o.say(f"{p.name}이(가) 곁에 모기향을 피워 주었다. 매캐하고 향긋하다.", "good")
        if others:
            p.coil_shared = getattr(p, "coil_shared", 0) + 1
        summer_night = self.season == "여름" and self.dark >= B["mosq.dark"]
        return p.say("모기향 끝에 불을 붙였다. 가느다란 연기가 뱅글뱅글 피어오른다." + (" 앵앵거리던 모기가 물러난다." if summer_night else " 지금은 모기철이 아니지만 향이 좋다."), "good")

    def coil_guard(self, p):
        """mosquito.mosq_guarded: 피운 모기향 곁이면 모기가 못 문다."""
        return self.coil_at(p.x, p.y) is not None

    def _step_mogihyang(self, dt):
        c = getattr(self, "coils", None)
        if not c:
            return
        self._coil_acc = getattr(self, "_coil_acc", 0.0) + dt
        if self._coil_acc < 2.0:
            return
        self._coil_acc = 0.0
        wet = self.weather in ("rain", "storm")
        for k in list(c):
            v = c[k]
            if v["until"] <= self.t or wet:
                if v["until"] > self.t:   # 비에 꺼졌다
                    v["until"] = self.t
                    o = self.people.get(v.get("by"))
                    if o and not o.bot and o.active and dist(o.x, o.y, v["x"], v["y"]) < 30:
                        o.say("빗방울에 모기향이 꺼졌다.", "info")
                if self.t - v["until"] > B["coil.ash"]:   # 재 똬리도 바람에 흩어진다
                    del c[k]
                continue
            if self.season != "여름" or self.dark < B["mosq.dark"]:
                continue
            for o in self.people.values():
                if o.bot or not o.alive or not o.present or o.downed or dist(o.x, o.y, v["x"], v["y"]) > B["coil.r"]:
                    continue
                if o.action and o.action.get("kind") == "sleep" and getattr(o, "_coil_night", None) != self.night_index:
                    o._coil_night = self.night_index
                    o.coil_guarded = getattr(o, "coil_guarded", 0) + 1
                    o.joy = max(getattr(o, "joy", 0.0), B["coil.joy"])
                    o.out.append({"k": "good", "m": "모기향 연기가 가늘게 피어오른다. 앵앵 소리 없이 단잠이 든다."})
