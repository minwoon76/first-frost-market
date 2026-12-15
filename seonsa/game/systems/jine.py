"""지네 (팔백열두째 장 "지네").

- 여름·가을에 돌을 들추면(gathering, stone) B["jne.chance"] 확률로 돌 밑에서 시뻘건 왕지네가 꿈틀 나온다 (jne_find, 사람만).
  p.jne_on = [때, x, y]. 비 오는 날·비 갠 날(습함)엔 ×B["jne.wet"].
- B["jne.window"]초 안에 고를 수 있다:
  · 지네 잡기(jne_catch): 나뭇가지 두 개를 젓가락처럼 쓰면 B["jne.catch"] 확률로 잡는다 (지네 1). 놓치면 물린다.
    맨손이면 B["jne.bare"] 확률로 물리고, 안 물리면 잡는다.
  · 물러서기: 자리에서 B["jne.safe"]m 넘게 떨어지면 지네는 돌 틈으로 사라진다.
  · 그대로 서 있으면 B["jne.bite"] 확률로 발등을 문다 (_step_jine, 2초마다).
- 물리면 체력 -B["jne.hurt"], 퉁퉁 붓는다 (p.jne_swell_until, B["jne.swell"]초). 된장 바르기(jne_cure): 된장 1 → 붓기가 가라앉고 체력 +B["jne.heal"].
- 잡은 지네는 말려 약재로 쓴다: 보부상이 사 간다 (bobusang BUY, 값 items.json).
- 기록: jne_seen, jne_caught, jne_bit, jne_cured.
"""
from ..config import B
from ..terrain import dist

BUG = "지네"
STICK = "나뭇가지"
PASTE = "된장"


class JineSystem:
    COMMANDS = {"jne_catch": ("_cmd_jne_catch", True), "jne_cure": ("_cmd_jne_cure", True)}

    def jne_find(self, p, r):
        """gathering: 돌을 들춘 뒤."""
        if p.bot or r.kind != "stone" or self.season not in ("여름", "가을") or getattr(p, "jne_on", None):
            return
        ch = B["jne.chance"] * (B["jne.wet"] if self.weather in ("rain", "storm", "drizzle") else 1.0)
        if self.rng.random() >= ch:
            return
        p.jne_on = [self.t, round(r.x, 1), round(r.y, 1)]
        p.jne_seen = getattr(p, "jne_seen", 0) + 1
        p.out.append({"k": "danger", "m": "돌을 들추자 시뻘건 왕지네가 다리를 우글우글 꿈틀! 나뭇가지로 집어 잡든지, 얼른 물러서자.",
                      "x": round(r.x, 1), "y": round(r.y, 1)})

    def _jne_bite(self, p):
        p.jne_on = None
        p.hp -= B["jne.hurt"]
        p.jne_bit = getattr(p, "jne_bit", 0) + 1
        p.jne_swell_until = self.t + B["jne.swell"]
        p.cause = "지네"
        p.say("아얏! 지네가 손등을 콱 물었다. 불에 덴 듯 화끈하더니 퉁퉁 붓는다. 된장을 바르면 가라앉는다.", "warn")
        if p.hp <= 0:
            self._down(p, "지네")

    def _cmd_jne_catch(self, p, msg):
        on = getattr(p, "jne_on", None)
        if not on or self.t - on[0] > B["jne.window"]:
            p.jne_on = None
            return p.say("지네는 벌써 돌 틈으로 사라졌다.") or True
        if p.has(STICK, 2):
            if self.rng.random() >= B["jne.catch"]:
                return self._jne_bite(p) or True
        elif self.rng.random() < B["jne.bare"]:
            return self._jne_bite(p) or True
        p.jne_on = None
        if p.add(BUG) == 0:
            return p.say("지네를 집었지만 가방이 꽉 차 놓아주었다.") or True
        p.jne_caught = getattr(p, "jne_caught", 0) + 1
        how = "나뭇가지 젓가락으로 대가리를 꾹 집어" if p.has(STICK, 2) else "맨손으로 날쌔게 꼬리를 잡아"
        p.say(f"{how} 왕지네를 잡았다! 말려 두면 약재로 비싸게 팔린다.", "good")
        return True

    def _cmd_jne_cure(self, p, msg):
        if getattr(p, "jne_swell_until", 0) <= self.t:
            return p.say("부은 데가 없다.") or True
        if not p.take(PASTE, 1):
            return p.say("된장이 없다. 지네 물린 데엔 된장을 바르면 가라앉는다.") or True
        p.jne_swell_until = 0
        p.hp = min(100.0, p.hp + B["jne.heal"])
        p.jne_cured = getattr(p, "jne_cured", 0) + 1
        p.say("물린 데에 된장을 듬뿍 발랐다. 화끈거림이 가시고 붓기가 가라앉는다.", "good")
        return True

    def _step_jine(self, dt):
        acc = getattr(self, "_jne_acc", 0.0) + dt
        if acc < 2.0:
            self._jne_acc = acc
            return
        self._jne_acc = 0.0
        for p in self.people.values():
            on = getattr(p, "jne_on", None)
            if not on:
                continue
            if not p.alive or dist(p.x, p.y, on[1], on[2]) > B["jne.safe"]:
                p.jne_on = None
                if p.alive and p.active:
                    p.say("한 발 물러서자 지네는 돌 틈으로 스르르 사라졌다.", "info")
                continue
            if self.t - on[0] > B["jne.window"]:
                p.jne_on = None
                if self.rng.random() < B["jne.bite"]:
                    self._jne_bite(p)
                else:
                    p.say("지네가 발치를 스치고 돌 틈으로 사라졌다. 휴.", "info")

    def jne_view(self, p):
        on = getattr(p, "jne_on", None)
        return [1 if on and self.t - on[0] <= B["jne.window"] else 0, on[1] if on else 0, on[2] if on else 0,
                1 if getattr(p, "jne_swell_until", 0) > self.t else 0, getattr(p, "jne_caught", 0), getattr(p, "jne_bit", 0)]
