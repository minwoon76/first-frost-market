"""칠판 (삼백일흔아홉째 장 "칠판").

- 발명(invent): 칠판(장작 3 + 숯 2 + 진흙 2 + 조가비 1, 돌도끼; Struct "칠판", place "board"):
  널빤지에 숯검정을 개어 바르고, 조가비를 빻아 굳힌 분필. 초등학교 교실 앞 그 초록 칠판.
- 수업(class_teach{id[, r]}, 칠판 곁 3.5m): 내가 손에 익힌(발명한) 것 하나를 칠판 B["board.reach"]m 안
  모르는 사람 모두에게 한꺼번에 가르친다 (r를 안 주면 가장 많은 사람이 모르는 것). B["board.time"]초 (FINISH "class").
  곁에 배울 사람이 없으면 B["board.call"]m 안 주민을 부른다 (bots listen_to, p.class_until).
- 기록: board_built, class_count, class_students, class_best.
"""
from ..config import B, RECIPES
from ..terrain import dist

BOARD = "칠판"


class ChilpanSystem:
    COMMANDS = {"class_teach": ("_cmd_class_teach", True)}

    def board_built(self, p, name):
        if name != BOARD:
            return
        p.board_built = getattr(p, "board_built", 0) + 1
        if p.board_built <= 1 and not p.bot:
            p.say("널빤지에 숯검정을 개어 바르고 조가비 가루로 분필을 굳혔다. 끼익- 첫 줄을 그었다. 교실 앞 그 칠판.", "good")

    def _board_students(self, s, r=None):
        return [o for o in self.people.values() if o.active and not o.downed and dist(o.x, o.y, s.x, s.y) <= B["board.reach"]
                and (r is None or r not in o.knows)]

    def _cmd_class_teach(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != BOARD or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("칠판 곁에서 가르친다.")
        mine = [r for r in getattr(p, "mastered", set()) if r in RECIPES]
        if not mine:
            return p.say("손에 익힌(내가 발명한) 것이 있어야 가르칠 수 있다.")
        near = [o for o in self._board_students(s) if o is not p]
        r = msg.get("r")
        if r is None or r not in mine:
            r = max(sorted(mine), key=lambda k: sum(1 for o in near if k not in o.knows))
        studs = [o for o in near if r not in o.knows]
        if not studs:
            came = 0
            for o in self.people.values():
                if o is p or not o.active or not o.bot or o.action or o.downed or o.bot.role == "thief":
                    continue
                if dist(o.x, o.y, s.x, s.y) <= B["board.call"]:
                    o.bot.listen_to = p.id
                    came += 1
            p.class_until = self.t + B["board.call_secs"]
            if came:
                return p.say(f"딱딱딱! 칠판을 두드려 \"수업이에요!\" 하고 불렀다. 이웃 {came}명이 모여든다. 모이면 다시 가르치자.", "good")
            return p.say("곁에 배울 사람이 없다. 이웃이 모일 때 가르치자.")
        p.class_until = self.t + B["board.time"] + 5
        self._set_action(p, "class", B["board.time"], {"id": s.id, "r": r})
        p.say(f"끼익- 칠판에 {r} 만드는 법을 그리며 가르친다. ({len(studs)}명이 듣는다)")
        return True

    def _finish_class(self, p, a):
        s = self.structs.get(a.get("id"))
        r = a.get("r")
        if not s or not r:
            return
        learned = []
        for o in self.people.values():
            if o is p or not o.active or o.downed or r in o.knows or dist(o.x, o.y, s.x, s.y) > B["board.reach"] + 2:
                continue
            o.knows.add(r)
            learned.append(o)
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 칠판에 그려 가며 {r} 만드는 법을 가르쳐 줬다. 이제 나도 안다!"})
            if o.bot:
                o.bot.on_gift(p, r)
        p.class_until = 0.0
        if not learned:
            return p.say("다들 흩어져 버렸다. 수업은 다음에.")
        p.class_count = getattr(p, "class_count", 0) + 1
        p.class_students = getattr(p, "class_students", 0) + len(learned)
        p.class_best = max(getattr(p, "class_best", 0), len(learned))
        p.say(f"수업을 마쳤다. {len(learned)}명이 {r} 만드는 법을 익혔다. 분필 가루가 손에 하얗게 묻었다.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) 칠판 앞에서 {len(learned)}명에게 {r} 만드는 법을 가르쳤다.", p.x, p.y)
