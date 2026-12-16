"""말벌집 (이백넷째 장 "말벌집").

- 가을이면 나무 아홉 그루 중 하나(그림과 같은 해시: is_wasp)에 회색 종이 같은 **말벌집**이 매달린다.
- 낮에 그 나무에서 나무를 하면 B["wasp.gather"] 확률로, 곁(B["wasp.near"]m)을 서성이면 3초마다 B["wasp.pass"] 확률로 쏘인다 (한 번 쏘이면 B["wasp.cool"]초는 쉰다)
  (체력 B["wasp.dmg"], 기록 wasp_stings). 피해 다니거나 없애야 한다.
- 없애기(wasp_burn{id}): **불 붙인 횃불**을 들고 나무 곁에서 연기로 집을 그슬린다. 횃불이 없으면 벌 떼가 달려든다 (체력 B["wasp.swarm"]).
  낮엔 한 방 쏘이고(B["wasp.dmg"]), 해 질 녘(어둠 ≥ B["wasp.dusk"])엔 벌이 다 들어와 굼떠 안 쏘인다. 태우면 그해엔 다시 안 달린다.
  말벌집(약재·값이 큼, 장날에 팔린다)과 벌 애벌레 B["wasp.larva"]를 얻는다.
- 벌 애벌레(food "larva"): 볶으면 고소한 주전부리 (볶은 애벌레, 기운).
- 기록: wasp_stings, wasp_burned.
"""
from ..config import B
from ..terrain import dist
from .solbang import js_hash, is_pine
from .chik import is_chik
from .daenamu import is_daesup

NEST = "말벌집"
LARVA = "벌 애벌레"


def is_wasp(r):
    return r.kind == "tree" and int(js_hash(r.id, 37) * 9) == 4 and not is_pine(r) and not is_chik(r) and not is_daesup(r)


class MalbeolSystem:
    COMMANDS = {
        "wasp_burn": ("_cmd_wasp_burn", True),
    }

    def _wasp_gone(self):
        g = getattr(self, "_wasp_gone_map", None)
        if g is None:
            g = self._wasp_gone_map = {}
        return g

    def wasp_active(self, r):
        return self.season == "가을" and is_wasp(r) and self._wasp_gone().get(r.id) != self.seol_year()

    def wasp_gone_ids(self):
        y = self.seol_year()
        return [rid for rid, yy in self._wasp_gone().items() if yy == y]

    def _wasp_trees(self):
        t = getattr(self, "_wasp_tree_list", None)
        if t is None:
            t = self._wasp_tree_list = [r for rs in self.buckets.values() for r in rs if is_wasp(r)]
        return t

    def _sting(self, p, dmg, msg):
        p.hp -= dmg
        p.wasp_stings = getattr(p, "wasp_stings", 0) + 1
        p.cause = "말벌"
        if not p.bot:
            p.say(msg, "danger")
        if p.hp <= 0:
            self._down(p, "말벌")

    def wasp_gather(self, p, r):
        """gathering 이 나무를 한 뒤 부른다."""
        if not self.wasp_active(r) or self.dark >= B["wasp.dusk"] or self.rng.random() >= B["wasp.gather"]:
            return False
        self._sting(p, B["wasp.dmg"], "따끔! 나무를 흔들자 말벌이 쏟아져 나와 쏘았다. 저 나무엔 말벌집이 있다. 해 질 녘 횃불로 그슬리자.")
        return True

    def _step_malbeol(self, dt):
        self._wasp_acc = getattr(self, "_wasp_acc", 0.0) + dt
        if self._wasp_acc < 3.0:
            return
        self._wasp_acc = 0.0
        if self.season != "가을" or self.dark >= B["wasp.dusk"]:
            return
        near = B["wasp.near"]
        trees = [r for r in self._wasp_trees() if self.wasp_active(r)]
        if not trees:
            return
        for p in self.people.values():
            if not p.alive or not p.present or getattr(p, "downed", False):
                continue
            for r in trees:
                if abs(r.x - p.x) <= near and abs(r.y - p.y) <= near and dist(r.x, r.y, p.x, p.y) <= near:
                    if self.t - getattr(p, "_wasp_last", -1e9) >= B["wasp.cool"] and self.rng.random() < B["wasp.pass"]:
                        p._wasp_last = self.t
                        self._sting(p, B["wasp.dmg"], "윙윙- 말벌집 곁이다! 목덜미를 쏘였다. 얼른 물러나자.")
                    break

    def _cmd_wasp_burn(self, p, msg):
        rid = msg.get("id")
        r = next((t for t in self._wasp_trees() if t.id == rid), None)
        if not r or dist(r.x, r.y, p.x, p.y) > B["wasp.reach"]:
            return p.say("말벌집이 달린 나무 곁에 서야 한다.")
        if not self.wasp_active(r):
            return p.say("이 나무엔 말벌집이 없다.")
        if p.torch <= 0 or self.flash_lit(p):
            self._sting(p, B["wasp.swarm"], "벌집을 건드리자 말벌 떼가 새까맣게 달려들었다! 불 붙인 횃불 연기로 벌을 쫓으며 하자.")
            return False
        if self.dark < B["wasp.dusk"]:   # 낮: 연기에 흩어지지만 한 방은 쏘인다. 해 질 녘이면 벌이 다 들어와 굼떠 안 쏘인다
            self._sting(p, B["wasp.dmg"], "횃불 연기에 말벌이 흩어지는데, 한 놈이 팔뚝을 쏘았다. 해 질 녘이면 안 쏘였을 텐데.")
        self._wasp_gone()[r.id] = self.seol_year()
        p.wasp_burned = getattr(p, "wasp_burned", 0) + 1
        got = []
        if p.add(NEST, 1) > 0:
            got.append(NEST)
        n = p.add(LARVA, int(B["wasp.larva"]))
        if n > 0:
            got.append(f"{LARVA} {n}")
        for g in got:
            p.out.append({"k": "got", "m": "+" + g, "item": g.split(" ")[0] if g.startswith(NEST) else LARVA})
        p.say("횃불 연기로 말벌집을 그슬렸다. 벌들이 굼뜨게 흩어진다. 회색 집을 떼어 냈다. 약재로 귀하고 애벌레는 볶아 먹는다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 횃불로 말벌집을 떼어 냈다. 이제 그 나무 곁을 지나도 된다.", r.x, r.y)
        return True

    def larva_eat(self, p):
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["wasp.stamina"])
