"""돌탑 (서른일곱째 장 "돌탑에 비는 마음").

- **돌탑**(Struct "돌탑", place "cairn"): 돌 5로 밑단을 놓는다 (inv "돌"=쌓인 돌 수).
- cairn_add: 가방의 돌 하나를 얹고 소원을 빈다. 하루에 한 번은 마음이 놓여 기분이 좋아진다
  (B["cairn.joy"], cairn_wishes). 남의 돌탑에 얹으면 주인의 cairn_helpers 가 는다.
- 지나가던 이웃도 낮에 가끔 돌을 하나씩 얹는다 (bots.cairn_maybe, B["cairn.bot_chance"]).
- 돌이 B["cairn.tall"] 개 넘게 쌓이면 마을의 자랑: 곁(B["cairn.range"])을 지나는 사람의 기분이 좋아지고,
  밤의 무서움이 덜하다 (mood 에서 is_safe 처럼 쓰지는 않고, 기분만).
- 기록: cairn_stones(내가 얹은 돌), cairn_wishes, cairn_helpers(남이 내 탑에 얹은 돌).
"""
from ..config import B
from ..terrain import dist

CAIRN = "돌탑"


class CairnSystem:
    COMMANDS = {
        "cairn_add": ("_cmd_cairn_add", True),
    }

    def init_cairn(self):
        self._cairn_acc = 0.0

    def _cmd_cairn_add(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != CAIRN:
            return p.say("돌탑 곁에서 돌을 얹을 수 있다.")
        if not p.has("돌"):
            return p.say("얹을 돌이 없다. 둥글고 납작한 돌을 주워 오자.")
        if s.inv.get("돌", 0) >= B["cairn.cap"]:
            return p.say("더 얹으면 무너지겠다. 이만하면 충분히 높다.")
        p.take("돌")
        s.inv["돌"] = s.inv.get("돌", 0) + 1
        self.structs_changed = True
        p.cairn_stones = getattr(p, "cairn_stones", 0) + 1
        o = self.people.get(s.owner)
        if o and o is not p:
            o.cairn_helpers = getattr(o, "cairn_helpers", 0) + 1
            if o.active and not p.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 내 돌탑에 돌을 하나 얹었다."})
        wish = getattr(p, "cairn_wish_day", 0) != self.day_no
        if wish:
            p.cairn_wish_day = self.day_no
            p.cairn_wishes = getattr(p, "cairn_wishes", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["cairn.joy"])
        n = s.inv["돌"]
        if not p.bot:
            if wish:
                p.say(f"돌을 하나 얹고 두 손을 모았다. 다들 무사히 겨울을 나게 해 주세요... 마음이 한결 놓인다. (돌 {n}개)", "good")
            else:
                p.say(f"돌을 하나 더 얹었다. (돌 {n}개)", "good")
            if n == int(B["cairn.tall"]):
                p.say("돌탑이 사람 키보다 높아졌다! 지나는 사람마다 걸음을 멈추고 올려다본다.", "good")
        return True

    def cairn_tall(self, s):
        return s.inv.get("돌", 0) >= B["cairn.tall"]

    def _step_cairn(self, dt):
        self._cairn_acc += dt
        if self._cairn_acc < 5.0:
            return
        self._cairn_acc = 0.0
        tall = [s for s in self.structs.values() if s.kind == CAIRN and self.cairn_tall(s)]
        if not tall:
            return
        for p in self.people.values():
            if not p.alive or p.downed:
                continue
            if any(dist(s.x, s.y, p.x, p.y) < B["cairn.range"] for s in tall):
                p.joy = max(getattr(p, "joy", 0.0), B["cairn.pass_joy"])
