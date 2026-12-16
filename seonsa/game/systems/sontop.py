"""손톱 (팔백서른아홉째 장 "손톱").

- 손톱은 하루에 B["snt.grow"]씩 자란다 (p.snt, 처음 온 사람은 0). B["snt.long"] 넘게 길면 손끝이 걸려
  채집이 ×B["snt.slow"] 느리다 (gathering snt_slow). B["snt.break"] 넘게 길면 돌·나무를 다루다
  B["snt.break_p"] 확률로 손톱이 부러진다: 체력 -B["snt.break_hp"], 손톱은 1로.
- 손톱 깎기(snt_cut, 돌날): 손톱이 0으로, **깎은 손톱** 1이 손에 남는다.
  봉숭아물이 든 손톱(bongsua_until)을 깎으면 붉은 끝이 B["snt.bong"]일만큼 잘려 나간다 — 첫눈까지 남기려면 아껴 깎자.
  돌날이 없으면 이로 물어뜯기(snt_bite): 반만 짧아지고 손끝이 너덜너덜하다.
- 옛말: "밤에 손톱 깎으면 쥐가 먹고 사람으로 둔갑한다." 밤(어두울 때) 깎은 손톱을 아침까지 지니고(버리지 않고) 있으면
  아침에 손톱이 없어지고 이웃이 "어젯밤 너 닮은 사람을 봤다"며 수군댄다 (snt_rat).
  불 곁(B["snt.fire_r"]m)에서 손톱 태우기(snt_burn): 깎은 손톱을 모두 불에 넣는다. 타닥, 쥐 걱정 끝.
- 기록: snt_cuts, snt_bites, snt_broke, snt_burns, snt_rat.
"""
import random

from ..config import B
from ..terrain import dist

CLIP = "깎은 손톱"
BLADE = "돌날"


class SontopSystem:
    COMMANDS = {"snt_cut": ("_cmd_snt_cut", True), "snt_bite": ("_cmd_snt_bite", True), "snt_burn": ("_cmd_snt_burn", True)}

    def _snt_rng(self):
        r = getattr(self, "_snt_r", None)
        if r is None:
            r = self._snt_r = random.Random(839)
        return r

    def snt_len(self, p):
        return float(getattr(p, "snt", 0.0) or 0.0)

    def snt_slow(self, p, kind=None):
        """gathering: 손톱이 길면 느리고, 아주 길면 돌·나무에 부러진다."""
        if p.bot:
            return 1.0
        n = self.snt_len(p)
        if n >= B["snt.break"] and kind in ("stone", "tree") and self._snt_rng().random() < B["snt.break_p"]:
            p.snt = 1.0
            p.hp = max(1.0, p.hp - B["snt.break_hp"])
            p.snt_broke = getattr(p, "snt_broke", 0) + 1
            p.say("뚝! 길게 자란 손톱이 " + ("돌" if kind == "stone" else "나뭇결") + "에 걸려 부러졌다. 아야야… 피가 맺힌다. 진작 깎을걸.", "bad")
            n = 1.0
        return B["snt.slow"] if n >= B["snt.long"] else 1.0

    def _snt_fire(self, p):
        r = B["snt.fire_r"]
        for f in self.fires.values():
            if f.lit and dist(f.x, f.y, p.x, p.y) <= r:
                return f
        return None

    def _cmd_snt_cut(self, p, msg):
        n = self.snt_len(p)
        if n < 1.0:
            p.say("손톱이 아직 짧다. 깎을 게 없다.")
            return True
        if not p.inv.get(BLADE):
            p.say("손톱 깎을 날붙이가 없다. 돌날을 만들든지, 아쉬우면 이로 물어뜯자.")
            return True
        night = self.dark > 0.5
        if not p.add(CLIP, 1):
            p.say("가방이 꽉 차 깎은 손톱 둘 데가 없다. 짐부터 덜자.")
            return True
        p.snt = 0.0
        p.snt_cuts = getattr(p, "snt_cuts", 0) + 1
        bong = getattr(p, "bongsua_until", 0.0) > self.t
        if bong:
            p.bongsua_until = max(self.t, p.bongsua_until - B["snt.bong"] * 3600.0)
        if night:
            p.snt_nc = getattr(p, "snt_nc", 0) + 1
        msg = "또각또각, 돌날로 손톱을 바투 깎았다. 손끝이 가뿐하다."
        if bong:
            msg += " 봉숭아물 든 붉은 끝도 같이 잘려 나갔다. 아까워라."
        if night:
            msg += " …그런데 밤에 손톱을 깎으면 쥐가 주워 먹고 사람으로 둔갑한다던데. 아침 전에 불에 태워 버리자."
        else:
            msg += " 깎은 손톱은 불에 태워 버리자."
        p.say(msg, "good")
        return True

    def _cmd_snt_bite(self, p, msg):
        n = self.snt_len(p)
        if n < 1.0:
            p.say("물어뜯을 손톱도 없다.")
            return True
        p.snt = n / 2.0
        p.snt_bites = getattr(p, "snt_bites", 0) + 1
        p.say("잘근잘근 손톱을 물어뜯었다. 좀 짧아졌지만 끝이 들쭉날쭉 너덜너덜하다. 날붙이로 깎는 게 낫겠다.", "info")
        return True

    def _cmd_snt_burn(self, p, msg):
        k = p.inv.get(CLIP, 0)
        if not k:
            p.say("태울 손톱이 없다.")
            return True
        if not self._snt_fire(p):
            p.say("타는 불 곁에서 태우자.")
            return True
        p.take(CLIP, k)
        p.snt_nc = 0
        p.snt_burns = getattr(p, "snt_burns", 0) + 1
        p.say("깎은 손톱을 불에 던졌다. 타닥, 노린내가 확 난다. 이제 쥐가 둔갑할 걱정은 없다.", "good")
        return True

    def _snt_morning(self, p):
        nc = getattr(p, "snt_nc", 0)
        if not nc:
            return
        p.snt_nc = 0
        k = min(nc, p.inv.get(CLIP, 0))
        if not k:
            return
        p.take(CLIP, k)
        p.snt_rat = getattr(p, "snt_rat", 0) + 1
        bots = [o for o in self.people.values() if o.bot and o.alive and not o.downed and dist(o.x, o.y, p.x, p.y) <= 200]
        who = self.label_for(p, self._snt_rng().choice(bots)) if bots else "누군가"
        p.say(f"아침에 보니 밤에 깎아 둔 손톱이 없어졌다! 쥐구멍 쪽에 부스러기가… {who}이(가) 수군댄다: \"어젯밤 우물가에서 너랑 똑같이 생긴 사람을 봤는데, 말을 걸었더니 찍찍거리며 달아나더라!\" 오싹하다.", "bad")

    def _step_sontop(self, dt):
        self._snt_acc = getattr(self, "_snt_acc", 0.0) + dt
        if self._snt_acc < 10.0:
            return
        step, self._snt_acc = self._snt_acc, 0.0
        grow = B["snt.grow"] * step / 3600.0
        morning = self.dark < 0.3 and self.tod < 1200.0
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            p.snt = min(B["snt.max"], self.snt_len(p) + grow)
            if morning and getattr(p, "snt_day", -1) != self.day_no:
                p.snt_day = self.day_no
                self._snt_morning(p)

    def snt_view(self, p):
        """[길이, 길다, 돌날 있나, 깎은 손톱 수, 곁에 불, 밤에 깎은 것]"""
        if p is None or p.bot:
            return None
        n = self.snt_len(p)
        clips = p.inv.get(CLIP, 0)
        if n < B["snt.long"] and not clips:
            return None
        return [round(n, 1), 1 if n >= B["snt.long"] else 0, 1 if p.inv.get(BLADE) else 0, clips,
                1 if clips and self._snt_fire(p) else 0, getattr(p, "snt_nc", 0)]
