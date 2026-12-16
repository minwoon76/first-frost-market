"""백신 (삼백예순아홉째 장 "백신").

- 레시피(after 페니실린): 백신(약초 1 + 소주 1 + 유리 1, 현미경 → 3): 돌림병을 앓고 난 사람의 피에서 거른 맑은 물을
  소주로 약하게 만들어 유리병에 담는다. 현미경으로 세균이 힘을 잃은 걸 확인한다. 회사 단체 독감 주사 그 줄.
- 놓기(items._use "백신"): 곁 B["vax.reach"]m 안 아직 안 맞은 사람이 있으면 그 사람에게, 없으면 나에게.
  맞은 사람은 평생 돌림병에 안 걸린다 (sickness.fall_ill → vax_ward). 따끔! 하루쯤 기운이 없다 (스태미나 상한).
- 맞은 사람이 B["vax.herd"]명을 넘으면 땅 전체에 "돌림병이 붙지 못한다"는 전설이 퍼진다 (한 번).
- 기록: vaxed, vax_given, vax_wards.
"""
from ..config import B
from ..terrain import dist

VAX, PLAGUE = "백신", "돌림병"


class BaeksinSystem:
    COMMANDS = {}

    def vax_ward(self, p, kind):
        if kind == PLAGUE and getattr(p, "vaxed", False):
            p.vax_wards = getattr(p, "vax_wards", 0) + 1
            return True
        return False

    def vax_use(self, p):
        """items._use "백신\""""
        o, bd = None, B["vax.reach"]
        for q in self.people.values():
            if q is p or not q.active or q.downed or getattr(q, "vaxed", False):
                continue
            d = dist(q.x, q.y, p.x, p.y)
            if d <= bd:
                o, bd = q, d
        if o is None:
            if getattr(p, "vaxed", False):
                return p.say("곁에 아직 안 맞은 사람이 없다. 나는 벌써 맞았다.")
            o = p
        if not p.take(VAX):
            return None
        o.vaxed = True
        o.stamina = min(o.stamina, 60.0)
        if o is p:
            p.say("팔뚝에 따끔! 백신을 놓았다. 이제 돌림병은 겁나지 않는다. 오늘은 좀 나른하겠다.", "good")
        else:
            p.vax_given = getattr(p, "vax_given", 0) + 1
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 2
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 팔뚝에 백신을 놓아 주었다. 따끔! 이제 돌림병에 안 걸린다."})
            self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}의 팔뚝에 유리 대롱으로 약을 놓는다.", p.x, p.y, exclude=(o.id,))
            p.say(f"{self.label_for(p, o)}에게 백신을 놓았다. \"따끔해요!\" 이제 돌림병에 안 걸린다.", "good")
        n = sum(1 for q in self.people.values() if q.alive and getattr(q, "vaxed", False))
        if n >= B["vax.herd"] and not getattr(self, "vax_herd_done", False):
            self.vax_herd_done = True
            self.broadcast(f"백신을 맞은 사람이 {n}명이 되었다. 이 땅에 돌림병이 더는 붙지 못한다. {p.name}의 손에서 시작된 일이다.", "legend")
        return True
