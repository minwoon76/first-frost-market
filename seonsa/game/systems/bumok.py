"""부목 (사백스물여섯째 장 "부목").

- 뼈가 부러질 수 있다(골절, p.bone_until):
  · 빙판에 꽈당 넘어질 때 B["bone.slip"] 확률 (binpan.binpan_walked).
  · 짐승에게 크게(B["bone.hit"] 넘게) 받힐 때 B["bone.beast"] 확률 (armor.beast_hit).
- 부러진 동안 다리를 절어 걸음이 B["bone.slow"]배. B["bone.secs"]초 지나면 붙는다.
- 부목(레시피, 나뭇가지 2 + 끈 1): 곧은 가지 두 개를 다리 양쪽에 대고 끈으로 칭칭 감는다.
  대기(use "부목"): 부러졌을 때 쓰면 걸음이 B["bone.splint_slow"]배로 덜 절고, 남은 시간이 B["bone.splint"]배로 준다.
  곁(3m)에 다친 사람이 있으면 그 사람에게 대 준다 (주민이면 고마워한다).
- 기록: bone_breaks, bone_splints, bone_helped.
"""
from ..config import B
from ..terrain import dist

SPLINT = "부목"


class BumokSystem:
    COMMANDS = {}

    def bone_broken(self, p):
        return self.t < getattr(p, "bone_until", 0.0)

    def bone_speed(self, p):
        """survival._speed."""
        if not self.bone_broken(p):
            return 1.0
        return B["bone.splint_slow"] if getattr(p, "bone_splinted", False) else B["bone.slow"]

    def bone_break(self, p, chance, how):
        if p.bot or self.bone_broken(p) or self.rng.random() >= chance:
            return False
        p.bone_until = self.t + B["bone.secs"]
        p.bone_splinted = False
        p.bone_breaks = getattr(p, "bone_breaks", 0) + 1
        p.say(f"뚝! {how} 다리가 퉁퉁 붓고 디딜 때마다 찌릿하다. 뼈가 부러졌다. 곧은 가지 둘과 끈으로 부목을 대자.", "warn")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 다리를 절뚝인다. 뼈가 부러졌나 보다.", p.x, p.y)
        return True

    def bone_slip(self, p):
        """binpan: 빙판에 넘어졌다."""
        return self.bone_break(p, B["bone.slip"], "빙판에 넘어지며")

    def bone_hit(self, p, dmg):
        """armor.beast_hit: 크게 받혔다."""
        if dmg >= B["bone.hit"]:
            self.bone_break(p, B["bone.beast"], "짐승에게 받히며")

    def bone_splint_use(self, p):
        """items._use "부목"."""
        target = p if self.bone_broken(p) and not getattr(p, "bone_splinted", False) else None
        if target is None:
            for q in self.people.values():
                if q is not p and q.alive and q.present and self.bone_broken(q) and not getattr(q, "bone_splinted", False) and dist(q.x, q.y, p.x, p.y) <= 3.0:
                    target = q
                    break
        if target is None:
            return p.say("부목은 뼈가 부러졌을 때 댄다. 지금은 아무도 다치지 않았다.")
        p.take(SPLINT)
        target.bone_splinted = True
        left = target.bone_until - self.t
        target.bone_until = self.t + left * B["bone.splint"]
        p.bone_splints = getattr(p, "bone_splints", 0) + 1
        if target is p:
            return p.say("곧은 가지 둘을 다리 양쪽에 대고 끈으로 칭칭 감았다. 한결 디딜 만하다. 뼈도 더 빨리 붙겠다.", "good")
        p.bone_helped = getattr(p, "bone_helped", 0) + 1
        if target.bot:
            target.bot.helped[p.id] = target.bot.helped.get(p.id, 0) + 2
        else:
            target.say(f"{self.label_for(target, p)}이(가) 부러진 다리에 부목을 대 주었다. 한결 디딜 만하다.", "good")
        return p.say(f"{self.label_for(p, target)}의 부러진 다리에 부목을 대 주었다.", "good")

    def _step_bumok(self, dt):
        self._bone_acc = getattr(self, "_bone_acc", 0.0) + dt
        if self._bone_acc < 2.0:
            return
        self._bone_acc = 0.0
        for p in self.people.values():
            if getattr(p, "bone_until", 0.0) and not self.bone_broken(p):
                p.bone_until = 0.0
                p.bone_splinted = False
                if p.alive and not p.bot:
                    p.say("부러졌던 뼈가 붙었다. 다리를 디뎌도 아프지 않다.", "good")
