"""과로와 몸살 (사백일흔넷째 장 "몸살").

- 몸을 쓰는 일(채집·만들기·나르기·김매기·모내기·절구·떡메·눈 쓸기 등)을 하는 동안 고단함(p.fatigue 0~100)이
  초마다 B["mom.work"]씩 쌓인다. 뛰면 B["mom.run"], 한밤에 자지 않고 버티면 B["mom.night"]씩 더 쌓인다.
- 잠을 자면 초마다 B["mom.sleep"] × 잠자리 좋음(rest)만큼 풀린다. 온천·전기 목욕(onsen·ebath)과 달군 찜질방 안이면 B["mom.bath"],
  가만히 쉬면(할 일 없이 서 있거나 앉아 있으면) B["mom.idle"]씩(집 안·불가면 두 배) 풀린다.
  따끈한 먹을 것(warmth 있는 음식)은 B["mom.warm_food"], 꿀은 B["mom.honey"]만큼 단번에 풀어 준다.
- 고단함이 B["mom.warn"]을 넘으면 "어깨가 뻐근하다" 한 번 알려 준다.
  B["mom.sick"]을 넘으면 몸살이 난다: 걸음 ×B["mom.slow_walk"], 채집·만들기 시간 ÷B["mom.slow_work"] (gwaro_slow).
  고단함이 B["mom.ok"] 아래로 풀려야 몸살이 낫는다.
- 회사에서 몸살 나도 출근하던 사람이, 여기선 몸이 먼저 멈춘다. 쉬는 것도 일이다.
- 기록: mom_sick(몸살 난 수), mom_healed(나은 수).
"""
from ..config import B
from ..terrain import dist

WORK = ("gather", "craft", "haul", "kim", "mo", "jeolgu", "ttok", "yongdure", "snowsweep", "oil", "bori", "light", "uchi")
BATH = ("onsen", "ebath")


class GwaroSystem:
    COMMANDS = {}

    def fatigue_of(self, p):
        return getattr(p, "fatigue", 0.0)

    def mom_sick_now(self, p):
        return bool(getattr(p, "mom_on", False))

    def gwaro_slow(self, p):
        """채집·만들기 시간 배 (몸살이면 길다)."""
        return 1.0 / B["mom.slow_work"] if (not p.bot and self.mom_sick_now(p)) else 1.0

    def gwaro_walk(self, p):
        return B["mom.slow_walk"] if (not p.bot and self.mom_sick_now(p)) else 1.0

    def gwaro_sleep(self, p, rest, dt):
        """sleep: 자는 동안 풀린다."""
        if p.bot:
            return
        self._mom_set(p, self.fatigue_of(p) - B["mom.sleep"] * rest * dt)

    def gwaro_eat(self, p, item, food):
        if p.bot:
            return
        ease = (B["mom.warm_food"] if food.get("warmth") else 0.0) + (B["mom.honey"] if item == "꿀" else 0.0)
        if ease > 0 and self.fatigue_of(p) > 0:
            self._mom_set(p, self.fatigue_of(p) - ease)
            if self.fatigue_of(p) >= B["mom.warn"]:
                return
            p.say("뜨끈한 게 들어가니 뭉친 몸이 좀 풀린다.", "info")

    def _mom_set(self, p, v):
        p.fatigue = max(0.0, min(100.0, v))
        if p.fatigue >= B["mom.sick"] and not self.mom_sick_now(p):
            p.mom_on = True
            p.mom_sick = getattr(p, "mom_sick", 0) + 1
            p.say("온몸이 쑤시고 으슬으슬하다. 몸살이 났다. 걸음도 손도 굼뜨다. 푹 자고 따끈한 걸 먹으며 쉬자.", "danger")
        elif p.fatigue >= B["mom.warn"] and not getattr(p, "_mom_warned", False) and not self.mom_sick_now(p):
            p._mom_warned = True
            p.say("어깨가 뻐근하고 허리가 결린다. 너무 무리하는 것 같다. 쉬엄쉬엄 하자.", "warn")
        if p.fatigue < B["mom.ok"]:
            if self.mom_sick_now(p):
                p.mom_on = False
                p.mom_healed = getattr(p, "mom_healed", 0) + 1
                p.say("푹 쉬었더니 몸이 가뿐하다. 몸살이 다 나았다.", "good")
            p._mom_warned = False

    def _mom_sauna(self, p):
        for s in self.structs.values():
            if s.kind == "찜질방" and s.inv.get("열", 0) > 0 and dist(p.x, p.y, s.x, s.y) <= B["sauna.r"]:
                return True
        return False

    def _step_gwaro(self, dt):
        self._mom_acc = getattr(self, "_mom_acc", 0.0) + dt
        if self._mom_acc < 1.0:
            return
        step, self._mom_acc = self._mom_acc, 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or getattr(p, "waiting_train", False):
                continue
            kind = p.action.get("kind") if p.action else None
            if kind == "sleep":
                continue   # sleep.py 가 푼다 (gwaro_sleep)
            f = self.fatigue_of(p)
            if kind in BATH or self._mom_sauna(p):
                f -= B["mom.bath"] * step
            elif kind in WORK:
                f += B["mom.work"] * step * self.chj_fat_k(p)   # 아침 체조로 몸이 가벼우면 덜 (achimchejo.py)
            elif not kind and not p.run:
                f -= B["mom.idle"] * step * (2.0 if self.is_safe(p) in ("fire", "shelter") else 1.0)   # 집이나 불가에서 쉬면 더 잘 풀린다
            if p.run and p.stamina > 1:
                f += B["mom.run"] * step
            if self.dark >= 0.8 and kind != "sleep":
                f += B["mom.night"] * step
            self._mom_set(p, f)
