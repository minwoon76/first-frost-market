"""절구 (삼백열째 장 "절구").

- 절구(돌 3 + 장작 1, 돌도끼): 통나무 확에 돌 공이. 가방에 넣고 다닌다.
- 물레방아·연자방아가 없어도 곡식을 찧는다 (명령 jeolgu, 행동 B["jeolgu.time"]초):
  쌀이나 조 B["jeolgu.grain"]되 → 가루 1 (방아보다 곡식이 더 든다: 겨가 많이 날아간다).
- 맞방아: 곁(B["jeolgu.r"]m)에서 이웃도 절구질하고 있으면 장단을 맞춰 B["jeolgu.pair"]배 시간에 끝나고, 둘 다 기쁘다.
- 기록: jeolgu_flour (찧은 가루), jeolgu_pairs (맞방아 찧은 번).
"""
from ..config import B
from ..terrain import dist

JEOLGU = "절구"
GRAINS = ("쌀", "조")


class JeolguSystem:
    COMMANDS = {"jeolgu": ("_cmd_jeolgu", True)}

    def _jeolgu_grain(self, p):
        need = int(B["jeolgu.grain"])
        return next((g for g in GRAINS if p.inv.get(g, 0) >= need), None)

    def _jeolgu_mate(self, p):
        for q in self.people.values():
            if q is p or not q.present or not q.alive:
                continue
            a = q.action
            if a and a.get("kind") == "jeolgu" and self.t < a["end"] and dist(q.x, q.y, p.x, p.y) < B["jeolgu.r"]:
                return q
        return None

    def _cmd_jeolgu(self, p, msg):
        if not p.has(JEOLGU):
            return p.say("절구가 있어야 찧는다. 돌 3, 장작 1로 만들자 (돌도끼).")
        g = self._jeolgu_grain(p)
        if not g:
            return p.say(f"찧을 곡식이 모자란다. 쌀이나 조 {int(B['jeolgu.grain'])}되가 있어야 가루 한 줌이 나온다.")
        dur = B["jeolgu.time"]
        mate = self._jeolgu_mate(p)
        if mate:
            dur *= B["jeolgu.pair"]
        self._set_action(p, "jeolgu", dur, {"grain": g, "mate": mate.id if mate else None})
        if mate:
            p.say(f"{self.label_for(p, mate)}와(과) 쿵덕쿵 맞방아를 찧는다. 장단이 맞으니 손이 빨라진다.", "info")
        return True

    def _finish_jeolgu(self, p, a):
        g = a.get("grain")
        need = int(B["jeolgu.grain"])
        if not p.has(JEOLGU) or not g or p.inv.get(g, 0) < need:
            return False
        p.inv[g] -= need
        if p.inv[g] <= 0:
            del p.inv[g]
        p.inv["가루"] = p.inv.get("가루", 0) + 1
        p.jeolgu_flour = getattr(p, "jeolgu_flour", 0) + 1
        mate = self.people.get(a.get("mate")) if a.get("mate") is not None else None
        if mate and mate.alive:
            p.jeolgu_pairs = getattr(p, "jeolgu_pairs", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["jeolgu.joy"])
            mate.joy = max(getattr(mate, "joy", 0.0), B["jeolgu.joy"])
            p.known.add(mate.id)
            mate.known.add(p.id)
            return p.say(f"쿵덕! 쿵덕! 맞방아로 {g}을(를) 다 찧었다. 가루 한 줌. 둘이 하니 금방이다.", "good")
        if p.jeolgu_flour <= 1 and not p.bot:
            return p.say(f"쿵, 쿵… {g}이(가) 고운 가루가 됐다. 방앗간 없이도 떡을 찔 수 있겠다. 팔이 뻐근하다.", "good")
        return p.say(f"{g}을(를) 찧어 가루 한 줌.", "good")
