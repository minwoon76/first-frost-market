"""보리 커피 (사백쉰다섯째 장 "보리 커피").

- 보리 2를 불에 까맣게 볶아 물 토기에 우린다 → 보리 커피 (토기는 돌려받는다). 출근길 편의점 아메리카노 대신.
- 마시면(items._use) 기력 +B["cof.stamina"], 기분 좋고, 따뜻한 한 잔이라 겨울엔 몸도 데운다 (+B["cof.warm"]).
  B["cof.awake"]초 동안 눈이 말똥말똥: 잠이 오지 않는다 (sleep._cmd_sleep 에서 cof_awake). 밤샘 불침번엔 좋다.
- **카페인 금단**: B["cof.habit"]일 넘게 날마다 마시다 하루 거르면, 다음 날 아침 머리가 지끈 (cof_ache_until):
  B["cof.ache"]초 동안 기력이 조금씩 빠진다. 한 잔 마시면 바로 낫는다 ("결국 또 한 잔").
- 기록: cof_made, cof_cups, cof_streak, cof_aches.
"""
from ..config import B

COF = "보리 커피"


class KeopiSystem:
    def cof_made(self, p, name):
        if name == COF:
            p.cof_made = getattr(p, "cof_made", 0) + 1

    def cof_awake(self, p):
        return self.t < getattr(p, "cof_awake_until", 0.0)

    def cof_aching(self, p):
        return self.t < getattr(p, "cof_ache_until", 0.0)

    def cof_drink(self, p):
        """items._use: 보리 커피."""
        if not p.has(COF):
            return
        p.take(COF)
        p.cof_cups = getattr(p, "cof_cups", 0) + 1
        last = getattr(p, "cof_day", None)
        if last != self.day_no:
            p.cof_streak = (getattr(p, "cof_streak", 0) + 1) if last == self.day_no - 1 else 1
            p.cof_day = self.day_no
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["cof.stamina"])
        p.joy = max(getattr(p, "joy", 0.0), B["cof.joy"])
        if self.season == "겨울":
            p.warmth = min(100.0, p.warmth + B["cof.warm"])
        p.cof_awake_until = self.t + B["cof.awake"]
        ached = self.cof_aching(p)
        p.cof_ache_until = 0.0
        if ached:
            p.say("결국 또 한 잔. 쌉싸름한 보리 커피가 들어가자 지끈거리던 머리가 거짓말처럼 맑아진다.", "good")
        else:
            p.say("후루룩. 구수하고 쌉싸름한 보리 커피. 출근길 아메리카노는 아니지만, 이 맛이다. 눈이 번쩍 뜨인다.", "good")
        return True

    def _step_keopi(self, dt):
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            if self.cof_aching(p):
                p.stamina = max(0.0, getattr(p, "stamina", 100.0) - B["cof.drain"] * dt)
        if self.was_night or self.dark > 0.5 or getattr(self, "_cof_day", None) == self.day_no:
            return
        self._cof_day = self.day_no
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            last = getattr(p, "cof_day", None)
            if last is not None and last == self.day_no - 2 and getattr(p, "cof_streak", 0) >= B["cof.habit"]:
                p.cof_streak = 0
                p.cof_ache_until = self.t + B["cof.ache"]
                p.cof_aches = getattr(p, "cof_aches", 0) + 1
                if p.present:
                    p.say("어제 커피를 걸렀더니 아침부터 머리가 지끈지끈... 카페인 금단이다. 보리 커피 한 잔이면 나을 텐데.", "warn")
