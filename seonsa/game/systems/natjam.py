"""하품과 낮잠 (오백열넷째 장 "낮잠").

- 기운이 B["nap.yawn_stam"] 아래로 떨어지면 하품이 난다 (B["nap.yawn_gap"]초에 한 번쯤). 하품은 옮는다:
  곁(B["nap.r"]m)의 사람·이웃이 B["nap.catch"] 확률로 따라 하품한다 (nap_spread 기록).
- 해 있을 때, 기운이 B["nap.need"] 아래면 그늘(집 안·나무 곁 B["nap.tree"]m·평상·원두막)에서 낮잠을 잔다 (nap_start).
  B["nap.secs"]초 동안 기운이 초마다 B["nap.rate"]씩 차고 더위가 식는다. 움직이면 깬다 (B["nap.move"]m).
  다 자면 개운하다 (기쁨). 하루 한 번만 푹 잘 수 있다.
- 낮잠 자는 사이 곁의 이웃이 풀잎으로 코를 간질이는 장난을 칠 때가 있다 (B["nap.prank"]) — 재채기하며 깨지만 웃음이 난다.
- 기록: nap_count, nap_yawns, nap_spread, nap_pranked, nap_until·nap_at·nap_day·nap_yawn_t(일부 저장 안 함).
"""
from ..config import B
from ..terrain import dist


class NatjamSystem:
    COMMANDS = {"nap_start": ("_cmd_nap_start", True)}

    def nap_on(self, p):
        return getattr(p, "nap_until", 0.0) > self.t

    def _nap_shade(self, p):
        if self.in_shelter(p.x, p.y):
            return True
        for s in self.structs.values():
            if s.kind in ("평상", "원두막") and dist(s.x, s.y, p.x, p.y) < 3.5:
                return True
        return bool(self.res_near(p.x, p.y, B["nap.tree"], "tree", need_amt=False))

    def nap_can(self, p):
        if p.bot or not p.alive or p.downed or self.nap_on(p) or self.dark > 0.3:
            return False
        if getattr(p, "nap_day", 0) == self.day_no or p.stamina >= B["nap.need"]:
            return False
        return self._nap_shade(p)

    def _cmd_nap_start(self, p, msg):
        if not self.nap_can(p):
            return p.say("지금은 낮잠을 잘 데가 마땅치 않다." if p.stamina < B["nap.need"] else "아직 눈이 말똥말똥하다.")
        p.nap_until = self.t + B["nap.secs"]
        p.nap_at = (p.x, p.y)
        p.nap_day = self.day_no
        p.nap_pranked_now = False
        p.say("그늘에 팔베개를 하고 누웠다. 매미 소리, 바람 소리… 스르르 눈이 감긴다.", "info")
        return True

    def _nap_yawn(self, p):
        p.nap_yawn_t = self.t
        if not p.bot:
            p.nap_yawns = getattr(p, "nap_yawns", 0) + 1
            p.say("하~아암. 하품이 쏟아진다. 그늘에서 잠깐 눈을 붙이면 좋겠다.", "info")
        n = 0
        for o in self.people.values():
            if o is p or not o.alive or not o.active or o.downed or dist(o.x, o.y, p.x, p.y) > B["nap.r"]:
                continue
            if self.t - getattr(o, "nap_yawn_t", -1e9) < 20 or self.rng.random() >= B["nap.catch"]:
                continue
            o.nap_yawn_t = self.t
            n += 1
            if o.bot:
                self.broadcast(f"{o.name}: \"하~암… 아, 너 때문에 나도 하품 나잖아.\"", "info", o.x, o.y, 12)
            else:
                o.say(f"{p.name}의 하품을 보니 나도 하~암. 하품은 옮는다더니.", "info")
        if n and not p.bot:
            p.nap_spread = getattr(p, "nap_spread", 0) + n

    def _step_natjam(self, dt):
        self._nap_acc = getattr(self, "_nap_acc", 0.0) + dt
        if self._nap_acc < 2.0:
            return
        step, self._nap_acc = self._nap_acc, 0.0
        for p in list(self.people.values()):
            if p.bot or not p.alive or not p.present:
                continue
            if self.nap_on(p):
                at = getattr(p, "nap_at", None) or (p.x, p.y)
                if dist(at[0], at[1], p.x, p.y) > B["nap.move"] or p.downed:
                    p.nap_until = 0.0
                    p.say("부스스 일어났다. 낮잠이 깼다.", "info")
                    continue
                p.stamina = min(100.0, p.stamina + B["nap.rate"] * step)
                if getattr(p, "heat", 0.0) > 0:
                    p.heat = max(0.0, p.heat - B["nap.cool"] * step)
                if not getattr(p, "nap_pranked_now", False) and self.rng.random() < B["nap.prank"] * step / B["nap.secs"]:
                    o = next((o for o in self.people.values() if o.bot and o.alive and o.id in p.known and dist(o.x, o.y, p.x, p.y) < 10), None)
                    if o:
                        p.nap_pranked_now = True
                        p.nap_pranked = getattr(p, "nap_pranked", 0) + 1
                        p.nap_until = 0.0
                        p.joy = max(getattr(p, "joy", 0.0), B["nap.joy"])
                        p.say(f"코끝이 간질간질… 에, 에, 에취! 눈을 뜨니 {o.name}이(가) 강아지풀을 들고 킥킥댄다. 덕분에 잠은 깼지만 웃음이 난다.", "good")
                        continue
                if self.t >= p.nap_until - step:
                    p.nap_until = 0.0
                    p.nap_count = getattr(p, "nap_count", 0) + 1
                    p.joy = max(getattr(p, "joy", 0.0), B["nap.joy"])
                    p.say("기지개를 쭉— 켜고 일어났다. 개운하다! 몸이 가볍다.", "good")
                continue
            if p.stamina < B["nap.yawn_stam"] and self.t - getattr(p, "nap_yawn_t", -1e9) > B["nap.yawn_gap"] and self.rng.random() < 0.3:
                self._nap_yawn(p)
