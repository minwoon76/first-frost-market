"""달고나 (팔백마흔아홉째 장 "달고나").

- 타는 불 곁(B["dgn.fire_r"]m)에서 꿀 한 숟갈을 토기 뚜껑에 녹여 끓이고(dgn_make), 재(나뭇재)를 한 꼬집 넣으면
  부글부글 부풀어 오른다 (재가 있으면 씀 → 부푼 달고나는 덜 부서진다 ×B["dgn.puff"]).
  납작하게 눌러 모양 틀을 찍는다: 동그라미·세모·별·우산 (모듈 난수). 어려운 모양일수록 잘 부서진다.
- 바늘로 모양 둘레를 살살 긁는다(dgn_pick): 한 번에 B["dgn.step"]%씩. 서두르면(앞 긁기에서 B["dgn.hurry"]초 안) 두 배로 잘 부서진다.
  바늘 끝에 침을 묻히면(dgn_lick) 녹아서 B["dgn.lick"]번 동안 덜 부서진다 (×B["dgn.lick_mul"]).
  · 다 떼어 내면 모양 그대로 "달고나"가 손에 남는다. 곁(B["dgn.clap_r"]m) 이웃이 손뼉을 친다. 처음 떼어 낸 모양이면 기쁨.
  · 쩍 부서지면 조각을 입에 털어 넣는다 (달다, 그래도 아깝다).
- 기록: dgn_made, dgn_wins, dgn_cracks, dgn_shapes(떼어 낸 모양 목록).
"""
import random

from ..config import B
from ..terrain import dist

SHAPES = (("동그라미", 0.03), ("세모", 0.06), ("별", 0.10), ("우산", 0.15))


class DalgonaSystem:
    COMMANDS = {"dgn_make": ("_cmd_dgn_make", True), "dgn_pick": ("_cmd_dgn_pick", True), "dgn_lick": ("_cmd_dgn_lick", True)}

    def _dgn_rng(self):
        r = getattr(self, "_dgn_r", None)
        if r is None:
            r = self._dgn_r = random.Random(849)
        return r

    def _dgn_fire(self, p):
        r = B["dgn.fire_r"]
        return any(f.lit and dist(f.x, f.y, p.x, p.y) <= r for f in self.fires.values())

    def _cmd_dgn_make(self, p, msg):
        if getattr(p, "dgn", None):
            return p.say("손에 든 달고나부터 떼어 내자.") or True
        if not p.inv.get("꿀"):
            return p.say("꿀이 있어야 달고나를 녹인다.") or True
        if not self._dgn_fire(p):
            return p.say("타는 불 곁에서 녹이자.") or True
        p.take("꿀", 1)
        puff = 0
        if p.inv.get("재"):
            p.take("재", 1)
            puff = 1
        k = self._dgn_rng().randrange(len(SHAPES))
        p.dgn = [k, 0, 0, puff, -1e9]
        p.dgn_made = getattr(p, "dgn_made", 0) + 1
        nm = SHAPES[k][0]
        if puff:
            p.say(f"꿀을 녹여 보글보글 끓이다 재를 한 꼬집 톡— 부우욱 부풀어 오른다! 납작하게 눌러 {nm} 틀을 꾹 찍었다. 바늘로 살살 떼어 내자.", "good")
        else:
            p.say(f"꿀을 녹여 끓여 납작하게 눌렀다. 재가 없어 딱딱하다. {nm} 틀을 꾹 찍었다. 바늘로 살살 떼어 내자.", "info")
        return True

    def _cmd_dgn_lick(self, p, msg):
        g = getattr(p, "dgn", None)
        if not g:
            return p.say("떼어 낼 달고나가 없다.") or True
        g[2] = int(B["dgn.lick"])
        p.say("바늘 끝에 침을 살짝 묻혔다. 홈이 녹아 부드럽게 긁힌다. (반칙 아님!)", "info")
        return True

    def _cmd_dgn_pick(self, p, msg):
        g = getattr(p, "dgn", None)
        if not g:
            return p.say("떼어 낼 달고나가 없다. 불가에서 꿀을 녹이자.") or True
        nm, risk = SHAPES[g[0]]
        hurry = self.t - g[4] < B["dgn.hurry"]
        if hurry:
            risk *= 2.0
        if g[2] > 0:
            risk *= B["dgn.lick_mul"]
            g[2] -= 1
        if g[3]:
            risk *= B["dgn.puff"]
        g[4] = self.t
        if self._dgn_rng().random() < risk:
            p.dgn = None
            p.dgn_cracks = getattr(p, "dgn_cracks", 0) + 1
            p.hunger = min(100.0, p.hunger + 3)
            p.say(("너무 서둘렀다! " if hurry else "") + f"쩍— {nm} 귀퉁이가 부러졌다. 아이고… 조각을 입에 털어 넣는다. 달다. 그래도 아깝다.", "info")
            return True
        g[1] = min(100, g[1] + int(B["dgn.step"]))
        if g[1] < 100:
            p.say(f"사각사각… {nm} 둘레를 살살 긁는다. ({g[1]}%)", "info")
            return True
        p.dgn = None
        p.dgn_wins = getattr(p, "dgn_wins", 0) + 1
        shapes = list(getattr(p, "dgn_shapes", []) or [])
        first = nm not in shapes
        if first:
            shapes.append(nm)
            p.dgn_shapes = shapes
            p.joy = max(getattr(p, "joy", 0.0), B["dgn.joy"])
        p.add("달고나", 1)
        clap = None
        for o in self.people.values():
            if o is not p and o.alive and not o.downed and not getattr(o, "waiting_train", False) and dist(o.x, o.y, p.x, p.y) <= B["dgn.clap_r"]:
                clap = o
                o.joy = max(getattr(o, "joy", 0.0), B["dgn.joy"] * 0.4)
                break
        tail = f" {self.label_for(p, clap)}이(가) 손뼉을 짝짝 친다. \"와, 하나도 안 깨졌네!\"" if clap else ""
        p.say(f"똑— {nm}이(가) 고스란히 떨어졌다! 해냈다!" + (" 처음 떼어 낸 모양이다." if first else "") + tail, "good")
        return True

    def dgn_view(self, p):
        """[모양 이름 또는 None, 떼어 낸 %, 침 남은 수, 부풀었나, 불 곁인가]"""
        if p is None or p.bot:
            return None
        g = getattr(p, "dgn", None)
        if g:
            return [SHAPES[g[0]][0], g[1], g[2], g[3], 1]
        if p.inv.get("꿀") and self._dgn_fire(p):
            return [None, 0, 0, 1 if p.inv.get("재") else 0, 1]
        return None
