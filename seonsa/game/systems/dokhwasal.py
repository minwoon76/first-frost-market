"""투구꽃 독화살 (백쉰아홉째 장 "독화살").

- 가을 산기슭 약초 자리에서 약초를 캐면 B["dok.find"] 확률로 보랏빛 **투구꽃**(바꽃)이 함께 나온다. 뿌리에 센 독이 있다.
- **바꽃 독**(투구꽃 2, 토기, 불 곁에서 달인다) → **독화살**(화살 3, 바꽃 독 1 → 3개).
- 활을 쏠 때 맞힐 것이 호랑이·곰·멧돼지면 독화살부터 쓴다 (dok_shaft). 맞으면 독이 돈다:
  B["dok.secs"]초 동안 초당 B["dok.dps"]씩 체력이 깎이고, 호랑이는 B["dok.slow"]배로 느려진다. 독으로 쓰러지면 쏜 사람이 잡은 것.
- 기록: dok_found(투구꽃), dok_hits(독화살 맞힘), dok_kills(독이 퍼져 쓰러뜨림).
"""
from ..config import B
from ..entities import Animal

FLOWER = "투구꽃"
SHAFT = "독화살"
BIG = ("bear", "boar")


class DokhwasalSystem:
    COMMANDS = {}

    def init_dokhwasal(self):
        self._dok_acc = 0.0

    def dok_find(self, p, r):
        if p.bot or r.kind != "herb" or self.season != "가을":
            return False
        if self.rng.random() >= B["dok.find"] or not p.add(FLOWER):
            return False
        p.dok_found = getattr(p, "dok_found", 0) + 1
        p.out.append({"k": "got", "m": "+투구꽃", "item": FLOWER})
        if p.dok_found == 1:
            p.say("약초 사이에 고깔 모양 보랏빛 꽃이 있다. 투구꽃이다. 뿌리에 센 독이 있다더라. 달이면 화살촉에 바를 독이 된다.", "warn")
        return True

    def dok_shaft(self, p, target, shaft):
        """맞힐 것이 호랑이·곰·멧돼지면 독화살부터."""
        if not p.has(SHAFT):
            return shaft
        if target is not None and (not isinstance(target, Animal) or target.kind in BIG):
            return SHAFT
        return shaft if p.has(shaft) else SHAFT

    def dok_hit(self, p, target, shaft):
        if shaft != SHAFT or target is None:
            return
        target.dok_until = self.t + B["dok.secs"]
        target.dok_by = p.id
        p.dok_hits = getattr(p, "dok_hits", 0) + 1
        p.say("독화살이 박혔다! 투구꽃 독이 핏줄을 타고 돈다. 곧 비틀거릴 것이다.", "good")

    def dok_slow(self, tg):
        return B["dok.slow"] if self.t < getattr(tg, "dok_until", 0.0) else 1.0

    def _step_dokhwasal(self, dt):
        self._dok_acc += dt
        if self._dok_acc < 1.0:
            return
        step, self._dok_acc = self._dok_acc, 0.0
        for tg in list(self.tigers.values()):
            if self.t >= getattr(tg, "dok_until", 0.0):
                continue
            tg.hp -= B["dok.dps"] * step
            if tg.hp <= 0 and tg.id in self.tigers:
                p = self.people.get(getattr(tg, "dok_by", None))
                if p and p.alive:
                    p.dok_kills = getattr(p, "dok_kills", 0) + 1
                    p.say("독이 온몸에 퍼진 호랑이가 끝내 쓰러졌다!", "good")
                    self._kill_tiger(p, tg)
                else:
                    self.tigers.pop(tg.id, None)
        for a in list(self.animals.values()):
            if self.t >= getattr(a, "dok_until", 0.0):
                continue
            a.hp -= B["dok.dps"] * step
            if a.hp <= 0 and a.id in self.animals:
                p = self.people.get(getattr(a, "dok_by", None))
                if p and p.alive:
                    p.dok_kills = getattr(p, "dok_kills", 0) + 1
                    a.hp = 0.001
                    self._hit_animal(p, a, 1.0)
                else:
                    self.animals.pop(a.id, None)
