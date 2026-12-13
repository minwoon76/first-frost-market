"""산불 (여든한째 장 "산불").

- 비가 B["wildfire.dry"]초 넘게 오지 않은 여름·가을 맑은 날, 지키는 사람 없는(8m 안에 아무도 없는) 모닥불 곁(4m) 나무에
  불똥이 튈 수 있다 (B["wildfire.ignite"]/초).
- 타는 나무(self.wildfires)는 B["wildfire.spread"]/초 확률로 B["wildfire.reach"] 안의 다른 나무로 번지고,
  B["wildfire.burn"]초 뒤 다 타서 그루터기가 된다 (amt 0, 두 배 늦게 다시 자람). 한꺼번에 B["wildfire.max"]그루까지.
- 타는 나무 곁 B["wildfire.heat"] 안 사람은 데고(B["wildfire.dmg"]/초), 나무·풀로 지은 건물은 그을린다
  (짐 inv "그을림" += B["wildfire.scorch"]/초, 100이면 타서 무너진다). 돌·흙·청동이 든 건물은 타지 않는다.
- 물 토기를 끼얹으면(douse{id}) 그 나무의 불이 꺼진다. 비가 오면 산불이 모두 잦아든다.
- 기록: douses(끈 불), wildfire_saves(남의 건물·나무 곁 불을 끈 것), wildfire_burns(데인 횟수).
"""
from ..config import B, RECIPES
from ..terrain import dist

NONBURN = ("돌", "진흙", "청동", "구리", "숯", "흙")


def burnable(kind):
    need = (RECIPES.get(kind) or {}).get("need") or {}
    if not need or any(k in need for k in NONBURN):
        return False
    return any(k in need for k in ("나뭇가지", "장작", "마른풀", "끈", "가죽", "삼베 자루", "밧줄"))


class WildfireSystem:
    COMMANDS = {
        "douse": ("_cmd_douse", True),
    }

    def init_wildfire(self):
        self.wildfires = {}
        self.last_rain = self.t
        self._wf_acc = 0.0
        self._wf_id = 0

    def wildfire_dry(self):
        return (self.season in ("여름", "가을") and getattr(self, "weather", None) == "clear"
                and self.t - self.last_rain > B["wildfire.dry"])

    def wildfire_ignite(self, r, by=None):
        if r.id in {w["rid"] for w in self.wildfires.values()} or len(self.wildfires) >= B["wildfire.max"]:
            return None
        self._wf_id += 1
        wf = self.wildfires[self._wf_id] = {"id": self._wf_id, "rid": r.id, "x": r.x, "y": r.y, "left": B["wildfire.burn"]}
        return wf

    def wildfire_near(self, x, y, rng):
        return [w for w in self.wildfires.values() if dist(w["x"], w["y"], x, y) < rng]

    def _step_wildfire(self, dt):
        self._wf_acc += dt
        if self._wf_acc < 1.0:
            return
        step, self._wf_acc = self._wf_acc, 0.0
        if getattr(self, "weather", None) in ("rain", "storm"):
            self.last_rain = self.t
            if self.wildfires:
                self.wildfires.clear()
                self.broadcast("빗줄기가 산불을 잠재웠다. 검게 탄 숲에서 김이 오른다.", "weather")
            return
        if self.wildfire_dry() and len(self.wildfires) < B["wildfire.max"]:   # 지키는 사람 없는 모닥불에서 불똥이 튄다
            for f in self.fires.values():
                if not (f.lit and f.fuel > 0) or self.rng.random() >= B["wildfire.ignite"] * step:
                    continue
                if any(p.active and dist(p.x, p.y, f.x, f.y) < 8 for p in self.people.values()):
                    continue
                trees = [r for _, r in self.res_near(f.x, f.y, 4, "tree")]
                if trees:
                    wf = self.wildfire_ignite(trees[0])
                    if wf:
                        self.broadcast("어디선가 탄내가 난다! 지키는 이 없는 모닥불에서 불똥이 숲으로 튀었다.", "danger", snd="fire")
                        o = self.people.get(f.builder)
                        if o and o.active:
                            o.out.append({"k": "warn", "m": "내가 피운 불 곁 나무에 불이 붙었다! 물 토기로 끄자.", "x": wf["x"], "y": wf["y"]})
        if not self.wildfires:
            return
        burning = {w["rid"] for w in self.wildfires.values()}
        for wf in list(self.wildfires.values()):
            wf["left"] -= step
            if self.rng.random() < B["wildfire.spread"] * step and len(self.wildfires) < B["wildfire.max"]:
                cand = [r for _, r in self.res_near(wf["x"], wf["y"], B["wildfire.reach"], "tree") if r.id not in burning]
                if cand:
                    r = self.rng.choice(cand)
                    if self.wildfire_ignite(r):
                        burning.add(r.id)
            if wf["left"] <= 0:
                r = self.res.get(wf["rid"])
                if r:
                    r.amt = 0
                    r.regrow_at = self.t + self.regrow_secs(r.kind) * 2
                    self.res_changed.add(r.id)
                self.wildfires.pop(wf["id"], None)
        heat = B["wildfire.heat"]
        for p in self.people.values():
            if not p.active or p.downed:
                continue
            if any(dist(w["x"], w["y"], p.x, p.y) < heat for w in self.wildfires.values()):
                p.hp -= B["wildfire.dmg"] * step * self.mask_smoke(p, step)   # 방독면 (bangdok.py)
                p.cause = "산불"
                if getattr(p, "wf_warn_at", -1e9) < self.t - 8:
                    p.wf_warn_at = self.t
                    p.wildfire_burns = getattr(p, "wildfire_burns", 0) + 1
                    p.say("뜨겁다! 불길에 데었다. 물러서거나 물을 끼얹자.", "danger")
                    self.brn_burn(p, "wild")   # 화상 (hwasang.py)
                if p.hp <= 0:
                    self._down(p, "산불")
        for s in list(self.structs.values()):
            if not burnable(s.kind) or not any(dist(w["x"], w["y"], s.x, s.y) < heat + 1.0 for w in self.wildfires.values()):
                continue
            s.inv["그을림"] = s.inv.get("그을림", 0) + B["wildfire.scorch"] * step
            self.structs_changed = True
            if s.inv["그을림"] >= 100:
                self.structs.pop(s.id, None)
                o = self.people.get(s.owner)
                if o and o.active:
                    o.out.append({"k": "danger", "m": f"내 {s.kind}이(가) 산불에 타 버렸다!", "x": s.x, "y": s.y})

    def _cmd_douse(self, p, msg):
        wf = self.wildfires.get(msg.get("id"))
        if not wf or dist(wf["x"], wf["y"], p.x, p.y) > B["wildfire.heat"] + 1.5:
            return p.say("타는 나무 곁에서 물을 끼얹을 수 있다.")
        if not p.has("물 토기"):
            return p.say("물 토기가 없다. 강가에서 물을 길어 오자.")
        p.take("물 토기")
        p.add("토기")
        self.wildfires.pop(wf["id"], None)
        p.douses = getattr(p, "douses", 0) + 1
        self.fbell_douse(p)   # 불종 (buljong.py)
        saved = any(s.owner != p.id and burnable(s.kind) and dist(s.x, s.y, wf["x"], wf["y"]) < 12 for s in self.structs.values())
        if saved:
            p.wildfire_saves = getattr(p, "wildfire_saves", 0) + 1
        left = len(self.wildfire_near(p.x, p.y, 30))
        p.say("치익- 물을 끼얹자 불길이 하얀 김으로 사그라들었다." + (f" 곁에 아직 {left}그루가 탄다!" if left else " 이 근처 불은 다 껐다."), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 산불에 물을 끼얹었다.", wf["x"], wf["y"])
        for o in self.people.values():
            if o.bot and o is not p and dist(o.x, o.y, p.x, p.y) < 20:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        return True
