"""페니실린 (삼백예순일곱째 장 "페니실린").

- 레시피(after 현미경): 페니실린(빵 1 + 소주 1 + 유리 1 → 2): 오래 둔 빵에 핀 푸른곰팡이를 소주에 우려 유리병에 거른다.
  현미경으로 곰팡이 둘레엔 세균이 없는 걸 보았다. 학교에서 배운 플레밍 이야기가 떠오른다.
- 쓰기(items._use "페니실린"): 내가 앓으면 내가, 아니면 B["pen.reach"]m 안 앓는 사람에게 놓는다.
  어떤 병이든 낫고 (sickness.cure), 체력 +B["pen.heal"], B["pen.ward"]초 동안 새 병에 안 걸린다 (sickness.fall_ill → pen_ward).
  남을 고치면 그 사람이 은혜를 기억한다 (cure by).
- 기록: pen_used, pen_others, pen_wards.
"""
from ..config import B
from ..terrain import dist

PEN = "페니실린"


class PenicillinSystem:
    COMMANDS = {}

    def pen_ward(self, p, kind):
        """sickness.fall_ill: 페니실린을 맞은 뒤 한동안은 안 걸린다."""
        if self.t < getattr(p, "pen_until", 0.0):
            p.pen_wards = getattr(p, "pen_wards", 0) + 1
            return True
        return False

    def pen_use(self, p):
        """items._use "페니실린\""""
        o = p if getattr(p, "ill", "") else None
        if o is None:
            best, bd = None, B["pen.reach"]
            for q in self.people.values():
                if q is p or not q.active or not getattr(q, "ill", ""):
                    continue
                d = dist(q.x, q.y, p.x, p.y)
                if d <= bd:
                    best, bd = q, d
            o = best
        if o is None:
            return p.say("앓는 사람이 없다. 귀한 약이니 아껴 두자.")
        if not p.take(PEN):
            return None
        kind = o.ill
        self.cure(o, by=p)
        o.hp = min(100.0, o.hp + B["pen.heal"])
        o.pen_until = self.t + B["pen.ward"]
        p.pen_used = getattr(p, "pen_used", 0) + 1
        if o is p:
            return p.say(f"유리병의 누런 약을 삼켰다. 한나절 만에 {kind} 기운이 씻은 듯 빠진다. 곰팡이가 사람을 살리다니.", "good")
        p.pen_others = getattr(p, "pen_others", 0) + 1
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 앓는 {self.label_for(w, o)}에게 유리병 약을 먹였다.", p.x, p.y, exclude=(o.id,))
        return p.say(f"{self.label_for(p, o)}에게 페니실린을 먹였다. {kind}이(가) 낫는다.", "good")
