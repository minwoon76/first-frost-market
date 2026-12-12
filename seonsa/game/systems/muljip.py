"""물집과 굳은살 (오백셋째 장 "물집").

- 손을 쓰는 일(채집·만들기·나르기·절구·떡메·김매기·모내기·눈 쓸기…)을 하면 손바닥이 쓸린다: p.blis 가 초마다 B["blis.work"]씩.
  털장갑을 끼면 B["blis.glove"]배, 굳은살(p.callus 0~1)이 박였을수록 (1 - callus × B["blis.callus_k"])배.
- B["blis.form"]을 넘으면 물집이 잡힌다 (blis_on): 일이 B["blis.slow"]배 느려진다 (blis_slow).
- 낫게 하기:
  - 쉬면 초마다 B["blis.heal"]씩 가라앉는다 (자면 B["blis.sleep_k"]배).
  - 쑥을 찧어 감싸면 (blis_wrap, 쑥 1) B["blis.wrap_secs"]초 동안 B["blis.wrap_k"]배 빨리 낫는다.
  - 터뜨리면 (blis_pop) 바로 일할 수 있지만, 깨끗이 씻은 손이 아니면 B["blis.infect"] 확률로 덧나서
    B["blis.sore_secs"]초 동안 일이 B["blis.sore"]배 느려진다.
- 물집이 다 나으면 굳은살이 박인다 (callus + B["blis.callus"], 1까지). 회사에서 마우스만 잡던 손이 일하는 손이 된다.
- 기록: blis, blis_on, callus, blis_n(잡힌 수), blis_wraps, blis_pops, blis_sore_until, blis_wrap_until.
"""
from ..config import B

HARD = ("gather", "craft", "haul", "jeolgu", "ttok", "kim", "mo", "uchi", "snowsweep", "bori", "yongdure")


class MuljipSystem:
    COMMANDS = {"blis_wrap": ("_cmd_blis_wrap", True), "blis_pop": ("_cmd_blis_pop", True)}

    def blis_slow(self, p):
        k = 1.0
        if getattr(p, "blis_on", False):
            k *= B["blis.slow"]
        if getattr(p, "blis_sore_until", 0.0) > self.t:
            k *= B["blis.sore"]
        return k

    def _cmd_blis_wrap(self, p, msg):
        if not getattr(p, "blis_on", False):
            return p.say("손에 물집이 없다.")
        if not p.inv.get("쑥"):
            return p.say("감쌀 쑥이 없다. 봄 풀숲에서 뜯자.")
        p.inv["쑥"] -= 1
        if p.inv["쑥"] <= 0:
            del p.inv["쑥"]
        p.blis_wrap_until = self.t + B["blis.wrap_secs"]
        p.blis_wraps = getattr(p, "blis_wraps", 0) + 1
        p.say("쑥을 돌로 찧어 물집에 대고 천으로 감쌌다. 화끈거리던 손이 시원하다.", "good")
        return True

    def _cmd_blis_pop(self, p, msg):
        if not getattr(p, "blis_on", False):
            return p.say("손에 물집이 없다.")
        p.blis_on = False
        p.blis = B["blis.form"] * 0.5
        p.blis_pops = getattr(p, "blis_pops", 0) + 1
        clean = getattr(p, "clean_until", 0.0) > self.t
        if not clean and self.rng.random() < B["blis.infect"]:
            p.blis_sore_until = self.t + B["blis.sore_secs"]
            p.say("가시로 물집을 톡 터뜨렸는데… 더러운 손이라 덧났다. 욱신거린다. 씻고 할 걸.", "warn")
        else:
            p.say("물집을 톡 터뜨려 물을 뺐다. 따끔하지만 일은 할 만하다.", "info")
        return True

    def _step_muljip(self, dt):
        self._blis_acc = getattr(self, "_blis_acc", 0.0) + dt
        if self._blis_acc < 1.0:
            return
        step, self._blis_acc = self._blis_acc, 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            kind = p.action.get("kind") if p.action else None
            v = getattr(p, "blis", 0.0)
            if kind in HARD:
                k = B["blis.work"] * (1 - getattr(p, "callus", 0.0) * B["blis.callus_k"])
                if p.has("털장갑"):
                    k *= B["blis.glove"]
                v += k * step
                if v >= B["blis.form"] and not getattr(p, "blis_on", False):
                    p.blis_on = True
                    p.blis_n = getattr(p, "blis_n", 0) + 1
                    p.say("손바닥이 화끈거린다. 물집이 잡혔다! 일이 굼떠진다. 쉬거나, 쑥으로 감싸거나, 터뜨리자.", "warn")
            else:
                h = B["blis.heal"] * (B["blis.sleep_k"] if kind == "sleep" else 1.0)
                if getattr(p, "blis_wrap_until", 0.0) > self.t:
                    h *= B["blis.wrap_k"]
                v -= h * step
            v = max(0.0, min(100.0, v))
            p.blis = v
            if getattr(p, "blis_on", False) and v <= B["blis.heal_to"]:
                p.blis_on = False
                c0 = getattr(p, "callus", 0.0)
                p.callus = min(1.0, c0 + B["blis.callus"])
                p.say(f"물집이 아물었다. 그 자리에 굳은살이 박였다. (굳은살 {int(p.callus * 100)}%) 마우스만 잡던 손이 일하는 손이 되어 간다.", "good")
