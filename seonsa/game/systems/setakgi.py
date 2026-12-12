"""세탁기 (사백서른셋째 장 "세탁기").

- 발명(invent): 세탁기(쇠 2 + 구리 1 + 장작 4 + 토기 2, 돌도끼; Struct "세탁기", place "washer"):
  나무 통에 쇠 날개를 달고 구리 축을 전동기 대신 굴린다. 자취방 베란다에서 덜컹대던 그 통돌이.
- 물 붓기(wash_fill{id}): 물 토기 하나를 부어 통에 물 1 (토기는 돌려받는다, B["wash.water"]까지).
- 돌리기(wash_run{id}): 물 B["wash.water"]이 차 있고, 발전기·전기 든 전봇대 곁(grid_near)이거나 전지 하나를 쓰면
  B["wash.secs"]초 덜컹덜컹 돈다 (짐 inv "돎"). 잿물이 있으면 하나 넣어 때가 쏙 빠진다.
- 다 돌면 돌린 사람과 곁(B["wash.r"]m)의 사람 모두 옷이 뽀송하다 (빨래터와 같은 p.fresh_until, B["pr.fresh"]초, 잿물이면 ×B["pr.lye"]).
  강이 얼어 빨래터를 못 쓰는 겨울에도, 비 오는 날에도 된다. 물은 다 쓴다.
- 기록: wash_built, wash_runs, wash_shared(곁 사람에게 뽀송함을 나눈 번).
"""
from ..config import B
from ..terrain import dist

WASHER = "세탁기"
LYE = "잿물"


class SetakgiSystem:
    COMMANDS = {
        "wash_fill": ("_cmd_wash_fill", True),
        "wash_run": ("_cmd_wash_run", True),
    }

    def wash_built(self, p, name):
        if name != WASHER:
            return
        p.wash_built = getattr(p, "wash_built", 0) + 1
        if p.wash_built <= 1 and not p.bot:
            p.say("나무 통에 쇠 날개를 달고 구리 축을 끼웠다. 세탁기다! 물을 붓고 전기만 이으면 겨울에도 빨래가 된다.", "good")

    def _washer(self, p, sid):
        s = self.structs.get(sid)
        if not s or s.kind != WASHER or dist(s.x, s.y, p.x, p.y) > B["wash.reach"]:
            p.say("세탁기 곁에서 한다.")
            return None
        return s

    def _cmd_wash_fill(self, p, msg):
        s = self._washer(p, msg.get("id"))
        if not s:
            return
        if s.inv.get("돎"):
            return p.say("돌아가는 중이다.")
        if s.inv.get("물", 0) >= B["wash.water"]:
            return p.say("통에 물이 넉넉하다.")
        if not p.inv.get("물 토기"):
            return p.say("물 토기가 있어야 물을 붓는다.", "warn")
        p.take("물 토기", 1)
        p.add("토기", 1)
        s.inv["물"] = s.inv.get("물", 0) + 1
        self.structs_changed = True
        p.say(f"세탁기 통에 물을 부었다. ({s.inv['물']}/{int(B['wash.water'])})")
        return True

    def _cmd_wash_run(self, p, msg):
        s = self._washer(p, msg.get("id"))
        if not s:
            return
        if s.inv.get("돎"):
            return p.say("벌써 덜컹덜컹 돌아간다.")
        if s.inv.get("물", 0) < B["wash.water"]:
            return p.say(f"통에 물이 모자란다. 물 토기로 {int(B['wash.water'])}번 붓자.", "warn")
        wired = self.grid_near(s.x, s.y)
        if not wired and not p.inv.get("전지"):
            return p.say("전기가 없다. 전봇대 곁에 두거나 전지를 잇자.", "warn")
        if not wired:
            p.take("전지", 1)
        lye = bool(p.inv.get(LYE))
        if lye:
            p.take(LYE, 1)
        s.inv["물"] = 0
        del s.inv["물"]
        s.inv["돎"] = float(B["wash.secs"])
        s.wash_by, s.wash_lye = p.id, lye
        self.structs_changed = True
        p.say("덜컹덜컹 우웅- 세탁기가 돈다. 다 돌 때까지 곁에 있자." + (" 잿물도 넣었다." if lye else ""), "good")
        return True

    def _step_setakgi(self, dt):
        self._wash_acc = getattr(self, "_wash_acc", 0.0) + dt
        if self._wash_acc < 1.0:
            return
        step, self._wash_acc = self._wash_acc, 0.0
        for s in list(self.structs.values()):
            if s.kind != WASHER or not s.inv.get("돎"):
                continue
            s.inv["돎"] = max(0.0, s.inv["돎"] - step)
            if int(s.inv["돎"]) % 5 == 0:
                self.structs_changed = True
            if s.inv["돎"] > 0:
                continue
            del s.inv["돎"]
            self.structs_changed = True
            self._wash_done(s)

    def _wash_done(self, s):
        by = self.people.get(getattr(s, "wash_by", None))
        k = B["pr.lye"] if getattr(s, "wash_lye", False) else 1.0
        got = [o for o in self.people.values() if o.alive and o.present and dist(o.x, o.y, s.x, s.y) <= B["wash.r"]]
        if by is not None and by not in got and by.alive:
            got.append(by)
        for o in got:
            o.fresh_until = max(getattr(o, "fresh_until", 0.0), self.t + B["pr.fresh"] * k)
            if not o.bot:
                o.say("세탁기가 멈췄다. 빨래를 꺼내 터니 옷이 뽀송하다!", "good")
        if by is not None:
            by.wash_runs = getattr(by, "wash_runs", 0) + 1
            others = sum(1 for o in got if o is not by)
            if others:
                by.wash_shared = getattr(by, "wash_shared", 0) + others
        self.broadcast("덜컹... 세탁기가 멈췄다.", "sound", s.x, s.y, 20)
