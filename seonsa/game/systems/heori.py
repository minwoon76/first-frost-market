"""허리 삐끗 (팔백마흔일곱째 장 "허리").

- 가방이 B["yot.bag"] 넘게 찼는데 돌·나무·진흙·구리를 캐고 들면 B["yot.p"] 확률로 허리를 삐끗한다 (gathering → yot_lift).
  고단하면(fatigue ≥ B["yot.tired"]) 두 배, 지게를 지면 반, 오늘 아침 체조를 했으면(achimchejo chj_key) 반.
- 삐끗하면 B["yot.secs"]초 동안(p.yot_until): 걸음 ×B["yot.walk"] (yot_walk), 뛸 수 없고, 채집이 ×B["yot.slow"] 느리다 (yot_slow).
- 낫게 하기:
  · 찜질(yot_warm): 타는 불 곁(B["yot.fire_r"]m)에서 돌을 달궈 헝겊 대신 마른풀에 싸서 허리에 댄다 (돌 1, 마른풀 1 씀).
    남은 아픔이 B["yot.warm"]초 줄어든다. B["yot.warm_gap"]초에 한 번.
  · 이웃 주무르기: 곁(B["yot.rub_r"]m)에 이웃이 있을 때 찜질하면 주물러 줘서 B["yot.rub"]초 더.
  · 잠: 자는 동안 더 빨리 낫고, 데운 구들 위면 B["yot.ondol"]배 더 (sleep → yot_sleep).
- 기록: yot_n, yot_warms, yot_cured.
"""
import random

from ..config import B
from ..terrain import dist

HEAVY = ("stone", "tree", "clay", "copper")


class HeoriSystem:
    COMMANDS = {"yot_warm": ("_cmd_yot_warm", True)}

    def _yot_rng(self):
        r = getattr(self, "_yot_r", None)
        if r is None:
            r = self._yot_r = random.Random(847)
        return r

    def yot_on(self, p):
        return not p.bot and getattr(p, "yot_until", 0.0) > self.t

    def yot_walk(self, p):
        return B["yot.walk"] if self.yot_on(p) else 1.0

    def yot_slow(self, p):
        return B["yot.slow"] if self.yot_on(p) else 1.0

    def yot_lift(self, p, r):
        """gathering 이 자원을 딴 뒤: 무거운 걸 꽉 찬 가방에 넣다 삐끗."""
        if p.bot or r.kind not in HEAVY or self.yot_on(p):
            return False
        if p.count() < p.inv_cap() * B["yot.bag"]:
            return False
        chance = B["yot.p"]
        if getattr(p, "fatigue", 0.0) >= B["yot.tired"]:
            chance *= 2.0
        if p.inv.get("지게"):
            chance *= 0.5
        if getattr(p, "chj_key", None) == self._chj_key():
            chance *= 0.5
        if self._yot_rng().random() >= chance:
            return False
        p.yot_until = self.t + B["yot.secs"]
        p.yot_n = getattr(p, "yot_n", 0) + 1
        p.run = False
        p.say("으윽! 무거운 걸 든 채 허리를 틀다 뚝 소리가 났다. 허리를 삐끗했다. 펴지지가 않는다… "
              "회사 다닐 때 택배 상자 들다 삐끗한 그 느낌이다. 달군 돌로 찜질하고 푹 자자.", "bad")
        return True

    def yot_sleep(self, p, rest, dt):
        """sleep: 자는 동안 더 빨리 낫는다."""
        if not self.yot_on(p):
            return
        k = rest * (B["yot.ondol"] if self.ondol_warm(p.x, p.y) else 1.0)
        p.yot_until -= dt * k
        if p.yot_until <= self.t:
            self._yot_cure(p)

    def _yot_cure(self, p):
        p.yot_until = 0.0
        p.yot_cured = getattr(p, "yot_cured", 0) + 1
        p.say("허리가 쭉 펴진다. 다 나았다! 이제 무거운 건 지게에 지고, 무릎을 굽혀 들자.", "good")

    def _yot_fire(self, p):
        r = B["yot.fire_r"]
        return any(f.lit and dist(f.x, f.y, p.x, p.y) <= r for f in self.fires.values())

    def _yot_helper(self, p):
        r = B["yot.rub_r"]
        for o in self.people.values():
            if o is not p and o.alive and not o.downed and not getattr(o, "waiting_train", False) and dist(o.x, o.y, p.x, p.y) <= r:
                return o
        return None

    def _cmd_yot_warm(self, p, msg):
        if not self.yot_on(p):
            return p.say("허리는 멀쩡하다.") or True
        if self.t - getattr(p, "yot_warm_t", -1e9) < B["yot.warm_gap"]:
            return p.say("방금 찜질했다. 돌이 식으면 또 하자.") or True
        if not self._yot_fire(p):
            return p.say("돌을 달굴 타는 불 곁으로 가자.") or True
        if not p.inv.get("돌") or not p.inv.get("마른풀"):
            return p.say("달굴 돌 하나와 쌀 마른풀 하나가 있어야 한다.") or True
        p.take("돌", 1)
        p.take("마른풀", 1)
        p.yot_warm_t = self.t
        p.yot_warms = getattr(p, "yot_warms", 0) + 1
        cut = B["yot.warm"]
        mate = self._yot_helper(p)
        if mate:
            cut += B["yot.rub"]
        p.yot_until -= cut
        msg = "불에 달군 돌을 마른풀에 싸서 허리에 댔다. 뜨끈한 기운이 뭉친 데로 스며든다. 아이고 시원하다."
        if mate:
            msg += f" {self.label_for(p, mate)}이(가) 꾹꾹 주물러 준다."
        if p.yot_until <= self.t:
            p.say(msg, "good")
            self._yot_cure(p)
        else:
            left = int((p.yot_until - self.t) // 60)
            p.say(msg + f" (아직 {left}분쯤 더 쑤시겠다)", "good")
        return True

    def _step_heori(self, dt):
        self._yot_acc = getattr(self, "_yot_acc", 0.0) + dt
        if self._yot_acc < 1.0:
            return
        self._yot_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            u = getattr(p, "yot_until", 0.0)
            if not u:
                continue
            if u <= self.t:
                self._yot_cure(p)
            elif p.run:
                p.run = False
                if self.t - getattr(p, "_yot_run_said", -1e9) > 30:
                    p._yot_run_said = self.t
                    p.say("뛰려니 허리가 찌릿하다. 살살 걷자.", "warn")

    def yot_view(self, p):
        """[남은 초, 찜질 할 수 있나(불·돌·마른풀), 주물러 줄 이웃, 찜질 쉴 남은 초]"""
        if p is None or not self.yot_on(p):
            return None
        gap = max(0, int(B["yot.warm_gap"] - (self.t - getattr(p, "yot_warm_t", -1e9))))
        ok = 1 if self._yot_fire(p) and p.inv.get("돌") and p.inv.get("마른풀") else 0
        return [int(p.yot_until - self.t), ok, 1 if self._yot_helper(p) else 0, gap]
