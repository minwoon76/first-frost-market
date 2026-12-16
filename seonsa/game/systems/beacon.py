"""봉화 (스물넷째 장 "봉화를 올리다").

- 바위 언덕(ROCK 땅)에 **봉화대**(Struct "봉화대", place "beacon")를 쌓는다. 봉화대끼리는 B["beacon.gap"] 떨어져야 한다.
- 장작 B["beacon.wood"]와 마른풀 1을 넣고 불을 붙이면(명령 beacon_light) B["beacon.time"] 초 동안 탄다
  (봉화대 짐 inv: "타는" = 남은 초, lighter = 붙인 사람). 낮엔 흰 연기, 밤엔 불꽃이 멀리서 보인다.
- 붙이는 순간 B["beacon.range"] 안의 모든 사람에게 알림과 지도 표시("beacon" 이벤트)가 간다.
  같은 마을 주민·도움받은 주민은 늘, 다른 주민은 B["beacon.bot_come"] 확률로 봉화대로 모인다 (밤엔 오지 않는다).
  봉화대 B["beacon.gather"] 안에 다다른 사람마다 붙인 사람의 beacon_answers 가 는다 (불 한 번에 한 사람 한 번).
- 타는 봉화대 곁 B["beacon.light"] 안은 불빛처럼 호랑이가 덮치지 못한다 (is_safe 가 본다).
"""
from ..config import B
from ..terrain import dist, ROCK

BEACON = "봉화대"


class BeaconSystem:
    COMMANDS = {
        "beacon_light": ("_cmd_beacon_light", True),
    }

    def init_beacon(self):
        self._beacon_acc = 0.0

    def beacon_check_place(self, p):
        if self.cell(p.x, p.y) != ROCK:
            return "봉화대는 멀리서 보이는 바위 언덕(회색 땅)에 쌓는다."
        for s in self.structs.values():
            if s.kind == BEACON and dist(s.x, s.y, p.x, p.y) < B["beacon.gap"]:
                return "가까이에 이미 봉화대가 있다."
        return None

    def beacon_lit(self, s):
        return s.kind == BEACON and s.inv.get("타는", 0) > 0

    def _cmd_beacon_light(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != BEACON:
            return p.say("봉화대 곁에서 불을 올릴 수 있다.")
        if self.beacon_lit(s):
            return p.say("봉화가 이미 타오르고 있다.")
        wood = int(B["beacon.wood"])
        if p.inv.get("장작", 0) < wood or p.inv.get("마른풀", 0) < 1:
            return p.say(f"장작 {wood}개와 마른풀 1개가 있어야 봉화를 올린다.")
        if not (p.has("라이터") or p.has("부싯돌") or p.has("횃불") or any(f.lit and dist(f.x, f.y, p.x, p.y) < 6 for f in self.fires.values())):
            return p.say("불씨가 없다. 부싯돌이나 횃불을 챙기자.")
        p.take("장작", wood)
        p.take("마른풀", 1)
        owner = self.people.get(s.owner)
        if s.owner != p.id and (not owner or not owner.alive):   # 주인 잃은 봉화대는 올린 사람이 물려받는다 (mill 과 같은 틀)
            s.owner = p.id
        s.inv["타는"] = B["beacon.time"]
        s.lighter = p.id
        s.answered = []
        self.structs_changed = True
        p.beacon_lights = getattr(p, "beacon_lights", 0) + 1
        night = self.dark > 0.45
        p.say("봉화대에 불을 올렸다! " + ("붉은 불꽃이 밤하늘로 치솟는다." if night else "흰 연기 기둥이 하늘로 곧게 오른다."), "good")
        for o in self.people.values():
            if not o.active or o is p:
                continue
            d = dist(o.x, o.y, s.x, s.y)
            if d > B["beacon.range"]:
                continue
            o.out.append({"k": "warn", "m": f"{'불꽃' if night else '연기'}이 오른다! {self.label_for(o, p)}이(가) 봉화를 올렸다 ({int(d)}m).",
                          "x": s.x, "y": s.y})
            if o.bot and not night and o.bot.role != "thief":
                kin = getattr(o, "village", None) and o.village == getattr(p, "village", None)
                if kin or o.bot.helped.get(p.id) or self.rng.random() < B["beacon.bot_come"]:
                    o.bot.beacon_at = s.id
        self.broadcast("", "sound", s.x, s.y, 60, snd="fire")
        return True

    def _step_beacon(self, dt):
        self._beacon_acc += dt
        if self._beacon_acc < 1.0:
            return
        step, self._beacon_acc = self._beacon_acc, 0.0
        for s in self.structs.values():
            if not self.beacon_lit(s):
                continue
            left = s.inv["타는"] = max(0.0, s.inv["타는"] - step)
            who = self.people.get(getattr(s, "lighter", None))
            ans = getattr(s, "answered", None)
            if ans is None:
                ans = s.answered = []
            for o in self.people.values():
                if o is who or not o.active or o.id in ans or dist(o.x, o.y, s.x, s.y) > B["beacon.gather"]:
                    continue
                ans.append(o.id)
                if who:
                    who.beacon_answers = getattr(who, "beacon_answers", 0) + 1
                    if who.active:
                        who.out.append({"k": "good", "m": f"{self.label_for(who, o)}이(가) 봉화를 보고 달려왔다!", "who": o.id})
            if left <= 0:
                s.inv.pop("타는", None)
                self.structs_changed = True
                if who and who.active:
                    who.out.append({"k": "", "m": "봉화가 사그라들었다.", "x": s.x, "y": s.y})

    def beacon_safe(self, x, y):
        """타는 봉화대 곁은 불빛처럼 안전하다"""
        for s in self.structs.values():
            if self.beacon_lit(s) and dist(s.x, s.y, x, y) < B["beacon.light"]:
                return True
        return False
