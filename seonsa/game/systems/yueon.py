"""유언장 (삼백여든넷째 장 "유언장").

- 발명(invent): 유언장(한지 1 + 숯 1 + 끈 1): 접어서 끈으로 묶은 한지. 죽으면 끝인 땅에서 남는 사람을 위한 몇 줄.
- 쓰기(will_write{to}): 이름을 아는 사람 한 명을 적는다 (다시 쓰면 바꾼다). 유언장이 가방에 있어야 한다.
- 유언장을 지닌 채 죽으면 무덤의 짐은 적힌 사람 몫이 된다: B["will.days"]날 동안 그 사람만 챙길 수 있고
  (다른 사람은 손대지 못한다), 적힌 사람에게는 어디에 있든 무덤 자리를 알리는 소식이 간다.
  적힌 사람이 무덤에서 짐을 챙기면 고인이 손에 익힌(발명한) 것 하나를 함께 물려받는다 (모르던 것이면).
- 기록: will_made, will_to, will_left(유언장을 남기고 간 수), will_got(물려받은 수), will_learned.
"""
from ..config import B, RECIPES
from ..terrain import CYCLE

WILL = "유언장"


class YueonSystem:
    COMMANDS = {"will_write": ("_cmd_will_write", True)}

    def will_made(self, p, name):
        if name != WILL:
            return
        p.will_made = getattr(p, "will_made", 0) + 1
        if p.will_made <= 1 and not p.bot:
            p.say("한지를 펴고 숯을 갈았다. 첫 줄이 잘 안 써진다. 여기선 내일이 없을 수도 있다. 남길 사람의 이름을 적자.", "info")

    def _cmd_will_write(self, p, msg):
        if not p.has(WILL):
            return p.say("유언장이 없다. 한지와 숯, 끈으로 만들자.")
        o = self.people.get(msg.get("to"))
        if not o or o is p or not o.alive or o.id not in p.known:
            return p.say("이름을 아는 사람만 적을 수 있다.")
        p.will_to = o.id
        p.say(f"유언장에 {o.name}의 이름을 꾹꾹 눌러 적고 끈으로 묶었다. 혹시 내가 먼저 가면, 내 짐은 {o.name}에게.", "good")
        return True

    def will_heir(self, g):
        """이 무덤 짐을 챙길 수 있는 사람 id (봉해진 동안), 없으면 0."""
        h = getattr(g, "heir", 0)
        if h and self.t < getattr(g, "heir_until", 0.0):
            o = self.people.get(h)
            if o and o.alive:
                return h
        return 0

    def will_on_death(self, p, g):
        """survival._die: 무덤을 만든 뒤."""
        if not g.inv.get(WILL):
            return
        g.inv.pop(WILL, None)
        o = self.people.get(getattr(p, "will_to", 0))
        if not o or not o.alive:
            return
        g.heir = o.id
        g.heir_until = self.t + B["will.days"] * CYCLE
        g.will_notes = sorted(r for r in getattr(p, "mastered", ()) if r in RECIPES)
        p.will_left = getattr(p, "will_left", 0) + 1
        if not o.bot:
            o.out.append({"k": "warn", "m": f"{p.name}이(가) 숨을 거두며 유언장에 내 이름을 남겼다. 무덤({int(g.x)}, {int(g.y)})의 짐은 내 몫이다."})

    def will_loot_ok(self, p, g):
        """gathering._loot: 봉한 무덤이면 적힌 사람만."""
        h = self.will_heir(g)
        if not h or h == p.id:
            return True
        o = self.people.get(h)
        p.say(f"무덤 곁에 끈으로 묶은 한지가 놓여 있다. \"내 짐은 {o.name if o else '그 사람'}에게.\" 손대지 말자.", "warn")
        return False

    def will_looted(self, p, g, took):
        """gathering._loot 끝: 적힌 사람이 챙겼으면 물려받기."""
        if not took or getattr(g, "heir", 0) != p.id or getattr(g, "heir_done", False):
            return
        g.heir_done = True
        p.will_got = getattr(p, "will_got", 0) + 1
        new = [r for r in getattr(g, "will_notes", []) if r not in p.knows]
        if new:
            r = new[0]
            p.knows.add(r)
            p.will_learned = getattr(p, "will_learned", 0) + 1
            p.say(f"{g.name}의 짐 속 한지에 {r} 만드는 법이 적혀 있었다. 그 손길을 물려받았다.", "good")
        else:
            p.say(f"{g.name}이(가) 남긴 짐을 챙겼다. 고맙다는 말을 무덤에 남겼다.", "good")
