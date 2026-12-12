"""사다리 (사백열두째 장 "사다리").

- 사다리(레시피, 장작 4 + 끈 2, 돌도끼; 손물건): 긴 장대 둘 사이에 가로대를 끈으로 묶는다.
  이삿날 사다리차 대신 아파트 베란다에 걸쳐 놓던 접이식 사다리.
- 나무 위로 피하기(ldr_climb): 곁(B["ldr.reach"]m)에 나무가 있으면 사다리를 걸고 가지 위로 올라가 사다리를 끌어올린다.
  B["ldr.secs"]초 동안 맹수가 못 닿는다 (core.is_safe → "tree"). 걸음을 옮기면 내려온다 (action "climb").
  밑에서 기다리던 호랑이는 B["ldr.bored"]초쯤 올려다보다 흥미를 잃는다 (_tiger_flee 짧게).
- 손이 닿는 데가 늘어난다:
  · 가을 덤불에서 감을 딸 확률 × B["ldr.gam"] (gotgam.gam_pick).
  · 지붕 눈 쓸기가 빨라진다: 걸리는 시간 × B["ldr.sweep"] (snowload).
- 기록: ldr_made, ldr_climbs, ldr_saves(호랑이 곁에서 올라간 수).
"""
from types import SimpleNamespace

from ..config import B
from ..terrain import dist

LADDER = "사다리"


class SadariSystem:
    COMMANDS = {"ldr_climb": ("_cmd_ldr_climb", True)}

    def ldr_made(self, p, name):
        if name != LADDER:
            return
        p.ldr_made = getattr(p, "ldr_made", 0) + 1
        if p.ldr_made <= 1 and not p.bot:
            p.say("긴 장대 둘 사이에 가로대를 끈으로 묶었다. 이삿날 베란다에 걸쳐 놓던 사다리다. 나무에 걸면 맹수를 피해 올라갈 수 있다.", "good")

    def ldr_tree(self, p):
        for _, r in self.res_near(p.x, p.y, B["ldr.reach"], kind="tree", need_amt=False):
            return r
        return None

    def _cmd_ldr_climb(self, p, msg):
        if not p.has(LADDER):
            return p.say("사다리가 있어야 나무에 오른다.")
        r = self.ldr_tree(p)
        if r is None:
            return p.say("곁에 사다리를 걸 나무가 없다.")
        near = [tg for tg in self.tigers.values() if tg.state != "trapped" and dist(tg.x, tg.y, p.x, p.y) < 40]
        p.x, p.y = r.x, r.y + 0.4
        self._set_action(p, "climb", B["ldr.secs"], {"rid": r.id})
        p.ldr_climbs = getattr(p, "ldr_climbs", 0) + 1
        if near:
            p.ldr_saves = getattr(p, "ldr_saves", 0) + 1
            src = SimpleNamespace(x=p.x, y=p.y)
            for tg in near:
                self._tiger_flee(tg, src, B["ldr.bored"])
            p.say("사다리를 걸고 허겁지겁 가지 위로 올라 사다리를 끌어올렸다! 호랑이가 밑에서 으르렁대다 어슬렁어슬렁 물러난다.", "good")
            return True
        p.say("사다리를 걸고 나뭇가지 위로 올라갔다. 사방이 훤히 내려다보인다. 걸음을 옮기면 내려간다.", "good")
        return True

    def _finish_climb(self, p, a):
        if not p.bot:
            p.say("다리가 저려 사다리를 내려 땅으로 내려왔다.")

    def ldr_up(self, p):
        a = p.action
        return bool(a and a.get("kind") == "climb" and self.t < a["end"])

    def ldr_gam(self, p):
        return B["ldr.gam"] if p.has(LADDER) else 1.0

    def ldr_sweep(self, p):
        return B["ldr.sweep"] if p.has(LADDER) else 1.0
