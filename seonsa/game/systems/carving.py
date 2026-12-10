"""바위에 새긴 그림 (스물다섯째 장 "바위에 새긴 그림").

- 바위 언덕(ROCK 땅)의 너른 바위를 돌날로 다듬어 **새김 바위**(Struct "새김 바위", place "carving")를 만든다.
- 아는 발명(invent 레시피)을 그림으로 새긴다 (명령 carve {id, r}). 새김 바위 짐 inv: 발명 이름 = 1. 한 바위에 B["carve.cap"]가지까지.
  새긴 사람이 죽어도 바위는 남는다: 하드코어 세상에서 앎을 다음 사람에게 남기는 길.
- 누구든 새김 바위 앞에서 그림을 읽으면(명령 carve_read) 아직 모르는 새김을 모두 알게 된다 (말로 배운 것처럼 손에 익히는 건 따로).
  남이 내 바위를 읽으면 carve_taught 가 는다. 주민도 낮에 가끔 찾아와 읽는다 (bots.carve_maybe, B["carve.bot_chance"]/분).
"""
from ..config import B, RECIPES
from ..terrain import ROCK

CARVING = "새김 바위"


def is_invent(name):
    return bool((RECIPES.get(name) or {}).get("invent"))


class CarvingSystem:
    COMMANDS = {
        "carve": ("_cmd_carve", True),
        "carve_read": ("_cmd_carve_read", True),
    }

    def carving_check_place(self, p):
        if self.cell(p.x, p.y) != ROCK:
            return "새김 바위는 바위 언덕(회색 땅)의 너른 바위에 다듬는다."
        return None

    @staticmethod
    def carved(s):
        return [k for k in s.inv if is_invent(k)]

    def _cmd_carve(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != CARVING:
            return p.say("새김 바위 앞에서 새길 수 있다.")
        name = str(msg.get("r", ""))
        if not is_invent(name) or name not in p.knows:
            return p.say("내가 아는 발명만 새길 수 있다.")
        if name in s.inv:
            return p.say(f"'{name}'은(는) 이미 새겨져 있다.")
        if len(self.carved(s)) >= int(B["carve.cap"]):
            return p.say("바위에 더 새길 자리가 없다. 다른 바위를 다듬자.")
        if not p.has("돌날") and not p.has("청동 검"):
            return p.say("새길 돌날이 있어야 한다.")
        s.inv[name] = 1
        self.structs_changed = True
        p.carvings = getattr(p, "carvings", 0) + 1
        p.say(f"바위에 '{name}' 만드는 그림을 쪼아 새겼다. 내가 없어도 누군가 보고 알 것이다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 바위에 그림을 새긴다.", p.x, p.y)
        self.broadcast("", "sound", s.x, s.y, 20, snd="pick_stone")
        return True

    def _cmd_carve_read(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != CARVING:
            return p.say("새김 바위 앞에서 읽을 수 있다.")
        new = [n for n in self.carved(s) if n not in p.knows]
        if not new:
            return p.say("바위의 그림은 다 아는 것이다.")
        for n in new:
            p.knows.add(n)
        p.rock_reads = getattr(p, "rock_reads", 0) + len(new)
        p.out.append({"k": "good", "item": new[0], "m": f"바위 그림을 한참 들여다보았다. {', '.join(new)} 만드는 법을 알 것 같다!"})
        if s.owner and s.owner != p.id:
            o = self.people.get(s.owner)
            if o:
                o.carve_taught = getattr(o, "carve_taught", 0) + len(new)
                if o.active:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 내 새김 바위를 보고 {', '.join(new)}을(를) 배웠다!", "who": p.id})
        return True
