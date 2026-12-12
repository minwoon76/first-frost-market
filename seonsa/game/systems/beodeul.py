"""버들피리 (이백예순다섯째 장 "버들피리").

- 봄 물가(강가 B["bd.river"]m 안) 소나무 아닌 나무는 버드나무다. 봄에 물오른 버들가지를 꺾다 보면 B["bd.find"] 확률로
  껍질이 잘 비틀려 빠지는 **버들가지**를 얻는다 (bd_find).
- **버들피리**(레시피, 버들가지 1·돌날): 껍질을 통째로 비틀어 빼 끝을 얇게 깎은 피리 (bd_made).
- 버들피리 불기(명령 bd_play): 삐리리- 소리가 퍼져 곁 B["bd.range"]m 사람들이 B["bd.joy"]초 기쁘다.
  봄 낮에 불면 B["bd.cuckoo"] 확률로 멀리서 뻐꾸기가 화답한다 (bd_cuckoo, 부는 사람 기쁨 두 배).
  처음 듣는 사람(곁 B["bd.near"]m)과는 이름을 알게 된다. 한 번 불면 B["bd.rest"]초 쉰다.
- 버들피리는 마르면 금이 간다: 불 때마다 B["bd.crack"] 확률(봄이 아니면 두 배)로 갈라져 없어진다.
- 기록: bd_found, bd_made, bd_plays, bd_heard, bd_cuckoo, bd_cracked, bd_until.
"""
from ..config import B
from ..terrain import DAY_LEN, dist, river_w, river_x
from .solbang import is_pine

TWIG, PIPE = "버들가지", "버들피리"


class BeodeulSystem:
    COMMANDS = {"bd_play": ("_cmd_bd_play", True)}

    def bd_willow(self, r):
        return r.kind == "tree" and not is_pine(r) and abs(r.x - river_x(r.y)) - river_w(r.y) / 2 <= B["bd.river"]

    def bd_find(self, p, r):
        """gathering 이 나무에서 가지를 꺾은 뒤 부른다."""
        if p.bot or self.season != "봄" or not self.bd_willow(r):
            return False
        if self.rng.random() >= B["bd.find"]:
            return False
        if p.add(TWIG) <= 0:
            return False
        p.bd_found = getattr(p, "bd_found", 0) + 1
        p.out.append({"k": "got", "m": "+버들가지", "item": TWIG})
        if p.bd_found <= 2:
            p.say("물오른 버들가지다. 껍질을 살살 비틀면 통째로 쏙 빠진다. 끝을 깎으면 버들피리가 된다!", "good")
        return True

    def bd_made(self, p, name):
        if name == PIPE:
            p.bd_made = getattr(p, "bd_made", 0) + 1

    def _cmd_bd_play(self, p, msg):
        if not p.has(PIPE):
            return p.say("버들피리가 없다. 봄 물가 버들가지로 깎자.")
        if self.t < getattr(p, "bd_until", 0.0):
            return p.say("숨을 고르자. 조금 있다 다시 불자.")
        p.bd_until = self.t + B["bd.rest"]
        p.bd_plays = getattr(p, "bd_plays", 0) + 1
        spring = self.season == "봄"
        self.broadcast("", "sound", p.x, p.y, B["bd.range"] * 2, snd="flute", seed=int(self.t * 7) % 9973)
        heard = 0
        for o in self.people.values():
            if o is p or not o.active or dist(o.x, o.y, p.x, p.y) > B["bd.range"]:
                continue
            heard += 1
            o.joy = max(getattr(o, "joy", 0.0), B["bd.joy"])
            if dist(o.x, o.y, p.x, p.y) <= B["bd.near"]:
                p.known.add(o.id)
                o.known.add(p.id)
            if not o.bot:
                o.out.append({"k": "info", "m": f"{self.label_for(o, p)}이(가) 버들피리를 분다. 삐리리- 봄 소리다.", "who": p.id})
        p.bd_heard = getattr(p, "bd_heard", 0) + heard
        cuckoo = spring and self.tod < DAY_LEN and self.rng.random() < B["bd.cuckoo"]
        if cuckoo:
            p.bd_cuckoo = getattr(p, "bd_cuckoo", 0) + 1
            p.say("삐리리- 버들피리를 불자 먼 산에서 뻐꾹- 뻐꾹- 화답한다. 봄이 왔다!", "good")
            p.joy = max(getattr(p, "joy", 0.0), B["bd.joy"] * 2)
        else:
            p.say("삐리리- 삘릴리- 버들피리 소리가 물가에 퍼진다." + (f" {heard}명이 귀를 기울인다." if heard else ""), "good")
            p.joy = max(getattr(p, "joy", 0.0), B["bd.joy"])
        if self.rng.random() < B["bd.crack"] * (1.0 if spring else 2.0):
            p.take(PIPE)
            p.bd_cracked = getattr(p, "bd_cracked", 0) + 1
            p.say("삑- 껍질이 말라 갈라졌다. 버들피리는 봄 한철이다. 새 가지로 또 깎자.", "info")
        return True
