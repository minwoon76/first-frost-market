"""막걸리 (쉰일곱째 장 "막걸리 빚기").

- 쌀 둘을 물 토기에 불려 띄운 **누룩**을 만든다 (레시피).
- **술독**(Struct "술독", place "brew")에 쌀밥 2·누룩 1·물 토기 1을 넣으면 (brew_put) 술이 괴기 시작한다.
  inv: "밥" = 넣은 쌀밥 수, "익음" 0~100. B["sul.time"] 초면 다 익어 **막걸리** B["sul.yield"] 사발 (brew_take).
- 막걸리를 마시면 몸이 데워지고 기분이 좋다 (items.json food). 한 사발은 **얼큰**(B["sul.tipsy"] 초).
  얼큰한 채로 B["sul.limit"] 사발을 넘게 마시면 **취한다**: 걸음이 느려지고(B["sul.drunk_speed"]) 비틀거린다.
- 이웃에게 건네면(social._give → sul_gift) 몹시 반가워한다. 기록: brews, sul_cups, sul_gifts, sul_drunk.
"""
from ..config import B

JAR = "술독"
SUL = "막걸리"


class BrewSystem:
    COMMANDS = {
        "brew_put": ("_cmd_brew_put", True),
        "brew_take": ("_cmd_brew_take", True),
    }

    def init_brew(self):
        self._brew_acc = 0.0

    def tipsy(self, p):
        return getattr(p, "tipsy_until", 0) > self.t

    def drunk(self, p):
        return self.tipsy(p) and getattr(p, "sul_round", 0) > B["sul.limit"]

    def sul_speed(self, p):
        return B["sul.drunk_speed"] if self.drunk(p) else 1.0

    def _cmd_brew_put(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != JAR:
            return p.say("술독 곁에서 술을 빚는다.")
        if s.inv.get(SUL, 0) > 0:
            return p.say("다 익은 막걸리부터 떠 담자.")
        if s.inv.get("익음", 0) > 0:
            return p.say("술이 괴는 중이다. 뽀글뽀글 소리가 난다.")
        lack = [k for k, n in (("쌀밥", 2), ("누룩", 1), ("물 토기", 1)) if p.inv.get(k, 0) < n]
        if lack:
            return p.say(f"술을 빚으려면 쌀밥 둘, 누룩 하나, 물 토기 하나가 있어야 한다. ({', '.join(lack)} 모자람)")
        p.take("쌀밥", 2)
        p.take("누룩", 1)
        p.take("물 토기", 1)
        p.add("토기", 1)
        s.inv["밥"] = 2
        s.inv["익음"] = 0.5
        s.brewer = p.id
        self.structs_changed = True
        p.brews = getattr(p, "brews", 0) + 1
        p.say("고두밥에 누룩을 버무려 술독에 안치고 물을 부었다. 이제 기다리면 된다.", "good")
        return True

    def _cmd_brew_take(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != JAR or s.inv.get(SUL, 0) < 1:
            return p.say("술독에 다 익은 막걸리가 없다.")
        n = s.inv.pop(SUL)
        got = max(0, p.add(SUL, n))
        if got < n:
            s.inv[SUL] = n - got
        self.structs_changed = True
        if got:
            p.say(f"용수를 박아 막걸리 {got}사발을 떴다! 시큼달큼한 냄새.", "good")
        else:
            p.say("가방이 꽉 찼다.", "warn")
        return got > 0

    def sul_drink(self, p):
        """_eat 이 막걸리를 마실 때 부른다."""
        if not self.tipsy(p):
            p.sul_round = 0
        p.sul_round = getattr(p, "sul_round", 0) + 1
        p.tipsy_until = max(self.t, getattr(p, "tipsy_until", 0)) + B["sul.tipsy"]
        p.sul_cups = getattr(p, "sul_cups", 0) + 1
        if p.sul_round == int(B["sul.limit"]) + 1:
            p.sul_drunk = getattr(p, "sul_drunk", 0) + 1
            if not p.bot:
                p.say("어이쿠, 땅이 빙빙 돈다... 취했다. 한동안 걸음이 갈지자다.", "warn")
            self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 얼굴이 벌게져 비틀거린다.", p.x, p.y)

    def sul_gift(self, p, o, item):
        if item != SUL:
            return
        p.sul_gifts = getattr(p, "sul_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 3
            o.bot.line("sul")

    def _step_brew(self, dt):
        self._brew_acc += dt
        if self._brew_acc < 2.0:
            return
        step, self._brew_acc = self._brew_acc, 0.0
        rate = 100.0 / max(1.0, B["sul.time"]) * (B["sul.winter"] if self.season == "겨울" else 1.0)
        for s in self.structs.values():
            if s.kind != JAR or s.inv.get("익음", 0) <= 0:
                continue
            old = s.inv["익음"]
            s.inv["익음"] = min(100.0, old + rate * step)
            if s.inv["익음"] >= 100:
                s.inv.pop("익음", None)
                s.inv.pop("밥", None)
                s.inv[SUL] = int(B["sul.yield"])
                self.structs_changed = True
                who = self.people.get(getattr(s, "brewer", None) or s.owner)
                if who and who.active:
                    who.out.append({"k": "good", "m": "술독에서 시큼달큼한 냄새가 난다. 막걸리가 다 익었다!", "x": s.x, "y": s.y})
            elif int(old // 5) != int(s.inv["익음"] // 5):
                self.structs_changed = True
