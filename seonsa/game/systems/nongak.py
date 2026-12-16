"""농악 (삼백일곱째 장 "농악").

- 꽹과리(레시피, 청동 1 + 끈 1): 놋쇠 접시 같은 작은 징. "깽깽 깨갱깽" 두레 일꾼을 이끄는 소리.
- 꽹과리 치기(명령 nong_play, 다시 누르면 그친다): B["nong.time"]초 동안 친다 (p.nong_until, gear "kkwaeng").
- 치는 소리 곁(B["nong.r"]m)에서 하는 김매기·모내기·보리밟기·짐 나르기·메뚜기 쫓기는 장단에 맞춰
  B["nong.speed"]배 시간에 끝난다 (survival._set_action). 치는 사람 말고 일한 이웃이 있으면 치는 사람 기록 nong_helped.
- 곁 사람은 흥이 난다 (B["nong.joy"]). 주민은 "얼씨구!" 추임새를 넣는다.
- 기록: nong_plays, nong_helped, nong_made.
"""
from ..config import B
from ..terrain import dist

GONG = "꽹과리"
WORK = ("kim", "mo", "bori", "haul", "locust")


class NongakSystem:
    COMMANDS = {"nong_play": ("_cmd_nong_play", True)}

    def nong_on(self, p):
        return self.t < getattr(p, "nong_until", 0.0) and p.alive and p.has(GONG)

    def nong_made(self, p, name):
        if name != GONG:
            return
        p.nong_made = getattr(p, "nong_made", 0) + 1
        if p.nong_made <= 1:
            p.say("청동을 두드려 펴 꽹과리를 만들었다. 깽깽 깨갱깽! 곁에서 김매고 모를 내는 손이 장단에 맞춰 빨라진다.", "good")

    def _cmd_nong_play(self, p, msg):
        if not p.has(GONG):
            return p.say("꽹과리가 없다. 청동 1, 끈 1로 만들자.")
        if self.nong_on(p):
            p.nong_until = 0.0
            return p.say("꽹과리를 멈췄다.")
        if p.action and p.action.get("kind") == "sleep":
            return p.say("자다가 꽹과리를 칠 순 없다.")
        p.nong_until = self.t + B["nong.time"]
        p.nong_plays = getattr(p, "nong_plays", 0) + 1
        p.say("깽깽 깨갱깽! 꽹과리를 친다. 곁에서 일하는 손이 장단에 맞춰 빨라진다. 얼씨구!", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 꽹과리를 치며 흥을 돋운다.", p.x, p.y)
        return True

    def nong_work(self, p, kind):
        """survival._set_action: 농악 장단 곁 들일은 빨라진다."""
        if kind not in WORK:
            return 1.0
        for o in self.people.values():
            if self.nong_on(o) and dist(o.x, o.y, p.x, p.y) <= B["nong.r"]:
                if o is not p:
                    o.nong_helped = getattr(o, "nong_helped", 0) + 1
                p.nong_worked = getattr(p, "nong_worked", 0) + 1
                return B["nong.speed"]
        return 1.0

    def _step_nongak(self, dt):
        acc = getattr(self, "_nong_acc", 0.0) + dt
        if acc < 2.0:
            self._nong_acc = acc
            return
        self._nong_acc = 0.0
        players = [o for o in self.people.values() if getattr(o, "nong_until", 0.0) > 0 and self.nong_on(o)]
        for o in self.people.values():   # 그친 사람
            if getattr(o, "nong_until", 0.0) and not self.nong_on(o) and o not in players:
                o.nong_until = 0.0
        for pl in players:
            for q in self.people.values():
                if not q.alive or not q.present or dist(q.x, q.y, pl.x, pl.y) > B["nong.r"]:
                    continue
                q.joy = max(getattr(q, "joy", 0.0), B["nong.joy"])
                if q.bot and q is not pl and self.rng.random() < 0.08:
                    q.bot.chat_maybe("nongak", 30)
