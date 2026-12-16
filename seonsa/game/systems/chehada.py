"""체했다 (오백스물일곱째 장 "체했다").

- 배가 찼는데(B["che.full"] 넘게) 또 먹거나, B["che.window"]초 안에 B["che.rush"]번 넘게 허겁지겁 먹으면
  (배가 B["che.rush_min"] 넘었을 때만) B["che.chance"] 확률로 체한다 (che_ate). 체하면 B["che.time"]초 동안:
  · 아무것도 넘어가지 않는다 (먹기 막힘, che_block), · 속이 답답해 기운이 초마다 B["che.drain"]씩 빠진다.
- 내리는 법:
  · 걷기: B["che.walk"]m를 걸으면 쑥 내려간다.
  · 손 따기 (che_prick): 바늘(뼈바늘·침)로 엄지 끝을 따면 검은 피가 나며 바로 내려간다 (체력 B["che.prick_hp"]).
  · 등 두드리기 (che_pat{id}): 곁(B["che.r"]m)의 이웃이 등을 두드려 주면 B["che.pat"] 확률로 내려가고, 아니면 남은 시간이 반.
- 기록: che_until, che_n, che_cured, che_pats.
"""
from ..config import B
from ..terrain import dist

NEEDLES = ("뼈바늘", "침")


class ChehadaSystem:
    COMMANDS = {"che_prick": ("_cmd_che_prick", True), "che_pat": ("_cmd_che_pat", True)}

    def che_on(self, p):
        return self.t < getattr(p, "che_until", 0.0)

    def che_block(self, p, item):
        if p.bot or not self.che_on(p) or item in ("머위", "수정과", "매실청"):   # 쓴 머위는 막힌 속을 뚫는다 (meowi.py)
            return False
        p.say(f"{item}을(를) 입에 넣어 봐도 넘어가지 않는다. 명치가 꽉 막혔다. (체한 걸 먼저 내리자)", "warn")
        return True

    def che_ate(self, p, hunger_before):
        if p.bot or self.che_on(p) or self.sjg_guarded(p):   # 수정과 마신 날은 안 체한다 (sujeonggwa.py)
            return
        eats = [t for t in (getattr(p, "_che_eats", None) or []) if self.t - t < B["che.window"]]
        eats.append(self.t)
        p._che_eats = eats
        rush = len(eats) > B["che.rush"] and hunger_before >= B["che.rush_min"]   # 굶주린 이는 허겁지겁 먹어도 안 체한다
        if (hunger_before >= B["che.full"] or rush) and self.rng.random() < B["che.chance"]:
            p.che_until = self.t + B["che.time"]
            p.che_walk = 0.0
            p._che_xy = (p.x, p.y)
            p.che_n = getattr(p, "che_n", 0) + 1
            p.say("윽… 명치가 꽉 막혔다. 체했다! 속이 답답하고 식은땀이 난다. (걷거나, 손을 따거나, 등을 두드려 달라고 하자)", "warn")

    def _che_end(self, p, line):
        p.che_until = 0.0
        p.che_cured = getattr(p, "che_cured", 0) + 1
        p.say(line, "good")

    def _step_chehada(self, dt):
        self._che_t = getattr(self, "_che_t", 0.0) + dt
        if self._che_t < 1.0:
            return
        span, self._che_t = self._che_t, 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not self.che_on(p):
                continue
            p.stamina = max(0.0, p.stamina - B["che.drain"] * span)
            x0, y0 = getattr(p, "_che_xy", (p.x, p.y))
            step = dist(x0, y0, p.x, p.y)
            p._che_xy = (p.x, p.y)
            if step < 20:   # 순간이동(열차·부활) 은 셈 안 함
                p.che_walk = getattr(p, "che_walk", 0.0) + step
            if p.che_walk >= B["che.walk"]:
                self._che_end(p, "한참 걷다 보니 꺼억— 트림이 나오며 속이 쑥 내려갔다. 살 것 같다.")

    def che_view(self, p):
        if not self.che_on(p):
            return None
        return [int(getattr(p, "che_until", 0.0) - self.t), int(getattr(p, "che_walk", 0.0)), int(B["che.walk"]),
                1 if any(p.inv.get(n) for n in NEEDLES) else 0]

    def che_pat_to(self, p):
        if p.bot or not self.che_on(p):
            return None
        best, bd = None, 30.0
        for o in self.people.values():
            if o is p or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_che_prick(self, p, msg):
        if not self.che_on(p):
            return p.say("체한 데가 없다.")
        n = next((n for n in NEEDLES if p.inv.get(n)), None)
        if not n:
            return p.say("딸 바늘이 없다. (뼈바늘이나 침)")
        p.hp = max(1.0, p.hp - B["che.prick_hp"])
        self._che_end(p, f"{n}로 엄지손톱 밑을 콕 땄다. 검은 피가 똑 떨어지자… 꺼억, 속이 뻥 뚫렸다!")
        return True

    def _cmd_che_pat(self, p, msg):
        if not self.che_on(p):
            return p.say("체한 데가 없다.")
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["che.r"]:
            return p.say("등을 두드려 줄 이웃이 곁에 없다.")
        if self.t - getattr(p, "_che_pat_t", -1e9) < 20:
            return p.say(f"{o.name}이(가) 방금 두드려 줬다. 조금 기다려 보자.")
        p._che_pat_t = self.t
        p.che_pats = getattr(p, "che_pats", 0) + 1
        if self.rng.random() < B["che.pat"]:
            self._che_end(p, f"{o.name}이(가) 등을 탁탁 두드리고 쓸어내려 준다. …꺼억! 내려갔다. \"거봐요, 천천히 먹으랬죠.\"")
        else:
            p.che_until = self.t + (p.che_until - self.t) / 2
            p.say(f"{o.name}이(가) 등을 탁탁 두드려 준다. 조금 낫다. 아직 덜 내려갔다.", "info")
        return True
