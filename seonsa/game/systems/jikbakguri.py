"""직박구리 (칠백쉰셋째 장 "직박구리").

- 가을·겨울 낮, 덕장에 감(곶감이 되는 중)이나 다 마른 곶감이 걸려 있으면 "삐이익- 삐이익-" 시끄러운 직박구리 떼가 날아든다.
  곁(B["jbg.guard"]m)에 사람이 없고, 허수아비도 없고, 발도 안 쳤으면 B["jbg.come"]/분 확률 (덕장 짐 "직박" = 온 때).
- 앉아 있는 동안 B["jbg.bite"]초마다 감(또는 곶감)을 하나씩 쪼아 먹어 버린다. B["jbg.stay"]초 뒤엔 배불러 날아간다.
  덕장 임자가 B["jbg.hear"]m 안이면 "덕장 쪽에서 직박구리 소리"를 듣는다.
- 쫓기 (jbg_shoo): 덕장 B["jbg.shoo"]m 안에서 손뼉 치고 소리치면 푸드덕 달아난다. 사람이 B["jbg.guard"]m 안으로 오면 저절로 달아난다.
- 새막이 발 (레시피: 대나무 3 + 끈 2): 덕장에 둘러치면(jbg_blind{id}, B["jbg.reach"]m) 직박구리가 못 들어온다 (덕장 짐 "발" = 1).
- 기록: jbg_shoos, jbg_blinds, jbg_lost(쪼아 먹힌 감).
"""
from ..config import B
from ..terrain import dist

RACK = "덕장"
BIRD = "직박"
BLIND = "발"
ITEM = "새막이 발"
FRUITS = ("감", "곶감")


class JikbakguriSystem:
    COMMANDS = {"jbg_shoo": ("_cmd_jbg_shoo", True), "jbg_blind": ("_cmd_jbg_blind", True)}

    def _jbg_fruit(self, s):
        for k in FRUITS:
            if s.inv.get(k, 0) > 0:
                return k
        return None

    def _jbg_guarded(self, s):
        if s.inv.get(BLIND):
            return True
        if self.scarecrow_near(s.x, s.y):
            return True
        return any(o.alive and o.present and dist(o.x, o.y, s.x, s.y) <= B["jbg.guard"] for o in self.people.values())

    def _jbg_season(self):
        return self.season in ("가을", "겨울") and not self.is_night

    def _step_jikbakguri(self, dt):
        acc = getattr(self, "_jbg_acc", 0.0) + dt
        if acc < 5.0:
            self._jbg_acc = acc
            return
        step, self._jbg_acc = acc, 0.0
        for s in self.structs.values():
            if s.kind != RACK:
                continue
            came = s.inv.get(BIRD)
            if came is not None:
                fruit = self._jbg_fruit(s)
                if fruit is None or self.t - came >= B["jbg.stay"] or not self._jbg_season():
                    s.inv.pop(BIRD, None)
                    s.inv.pop("직박쪼기", None)
                    self.structs_changed = True
                    continue
                if any(o.alive and o.present and dist(o.x, o.y, s.x, s.y) <= B["jbg.guard"] for o in self.people.values()) or s.inv.get(BLIND):
                    self._jbg_fly(s, None)
                    continue
                pecked = s.inv.get("직박쪼기", 0.0) + step
                if pecked >= B["jbg.bite"]:
                    pecked = 0.0
                    s.inv[fruit] -= 1
                    if s.inv[fruit] <= 0:
                        s.inv.pop(fruit, None)
                        if not self.rack_raw(s):
                            s.inv.pop("말림", None)
                    o = self.people.get(s.owner)
                    if o:
                        o.jbg_lost = getattr(o, "jbg_lost", 0) + 1
                        if o.active and not o.bot and dist(o.x, o.y, s.x, s.y) <= B["jbg.hear"]:
                            o.say(f"덕장 쪽에서 삐이익- 삐이익-! 직박구리가 {fruit}을(를) 쪼아 먹는다. 얼른 가서 쫓자!", "warn")
                s.inv["직박쪼기"] = round(pecked, 1)
                continue
            if not self._jbg_season() or self._jbg_fruit(s) is None or self._jbg_guarded(s):
                continue
            if self.rng.random() < B["jbg.come"] * step / 60.0:
                s.inv[BIRD] = round(self.t, 1)
                s.inv["직박쪼기"] = 0.0
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and not o.bot and dist(o.x, o.y, s.x, s.y) <= B["jbg.hear"]:
                    o.say("멀리 덕장 쪽에서 삐이익- 삐이익- 시끄러운 새소리. 직박구리 떼가 감을 노리고 내려앉았다!", "warn")

    def _jbg_fly(self, s, p):
        s.inv.pop(BIRD, None)
        s.inv.pop("직박쪼기", None)
        self.structs_changed = True
        if p is not None:
            p.jbg_shoos = getattr(p, "jbg_shoos", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["jbg.joy"])
            p.say("훠이- 훠이-! 손뼉을 짝짝 치자 직박구리 떼가 삐이익 투덜대며 푸드덕 날아갔다. 덕장에 발을 둘러치면 아예 못 온다.", "good")

    def _cmd_jbg_shoo(self, p, msg):
        hit = [s for s in self.structs.values() if s.kind == RACK and s.inv.get(BIRD) is not None and dist(s.x, s.y, p.x, p.y) <= B["jbg.shoo"]]
        if not hit:
            return p.say("쫓을 새가 없다.") or True
        for s in hit:
            self._jbg_fly(s, p)
        return True

    def _cmd_jbg_blind(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["jbg.reach"])
        if not s or s.kind != RACK:
            return p.say("덕장 곁에서 둘러친다.") or True
        if s.inv.get(BLIND):
            return p.say("벌써 발을 둘러쳤다.") or True
        if not p.has(ITEM):
            return p.say("새막이 발이 없다. 대나무와 끈으로 엮자.") or True
        p.take(ITEM)
        s.inv[BLIND] = 1
        if s.inv.get(BIRD) is not None:
            self._jbg_fly(s, None)
        self.structs_changed = True
        p.jbg_blinds = getattr(p, "jbg_blinds", 0) + 1
        p.say("덕장 둘레에 성긴 대발을 둘러쳤다. 바람은 숭숭 통하고 새는 못 들어온다. 이제 곶감이 마음 놓고 마른다.", "good")
        return True

    def jbg_view(self, p):
        """[[덕장 id, x, y, 직박구리 1/0, 발 1/0]…(60m 안, 감·곶감이 걸린 것)], 발 칠 덕장 id 또는 0] 또는 None."""
        if p.bot:
            return None
        racks = [s for s in self.structs.values() if s.kind == RACK and dist(s.x, s.y, p.x, p.y) <= 60
                 and (self._jbg_fruit(s) or s.inv.get(BIRD) is not None or s.inv.get(BLIND))]
        if not racks:
            return None
        near = 0
        if p.has(ITEM):
            for s in racks:
                if not s.inv.get(BLIND) and dist(s.x, s.y, p.x, p.y) <= B["jbg.reach"]:
                    near = s.id
                    break
        return [[[s.id, s.x, s.y, 1 if s.inv.get(BIRD) is not None else 0, 1 if s.inv.get(BLIND) else 0] for s in racks], near]
