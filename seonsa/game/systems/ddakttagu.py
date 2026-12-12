"""딱따구리 (이백아흔아홉째 장 "딱따구리").

- 숲엔 서서 말라 죽은 나무(고사목, is_dead: 소나무·밤나무 아닌 나무 가운데 해시 B["dd.dead"])가 있다. 잎이 없고 껍질이 벗겨졌다.
- 낮에 고사목 곁(B["dd.hear"]m)에 가면 딱따구리가 "또르르륵" 마른 나무를 쪼는 소리가 들린다 (하루 한 나무 한 번, dd_heard).
  화면엔 줄기에 붙은 딱따구리 (view ddTree).
- 고사목은 바싹 말라 도끼로 패면(장작 패기) B["dd.fast"]배 빨리 쪼개지고 한 번에 장작이 B["dd.extra"]개 더 나온다 (dd_logs).
  겨울 땔감 채비를 빨리 한다 (run34: 밤새 불이 꺼져 얼거나 호랑이).
- 기록: dd_heard, dd_logs(고사목에서 팬 번).
"""
import math

from ..config import B
from ..terrain import dist
from .solbang import js_hash

DIRS = ("동", "남동", "남", "남서", "서", "북서", "북", "북동")


def is_dead(r):
    if r.kind != "tree":
        return False
    v = int(js_hash(r.id, 3) * 4)
    return v in (0, 2) and js_hash(r.id, 11) < B["dd.dead"]


class DdakttaguSystem:
    COMMANDS = {}

    def dd_fast(self, r, mode):
        return B["dd.fast"] if mode == "log" and is_dead(r) else 1.0

    def dd_log(self, p, r, item):
        """gathering._finish_gather: 고사목 장작."""
        if item != "장작" or not is_dead(r):
            return
        n = p.add("장작", int(B["dd.extra"]))
        p.dd_logs = getattr(p, "dd_logs", 0) + 1
        if n:
            p.out.append({"k": "got", "m": f"+장작 {n}", "item": "장작"})
        if p.dd_logs == 1 and not p.bot:
            p.say("바싹 마른 고사목이라 도끼가 닿자마자 쩍쩍 갈라진다. 장작이 넉넉히 나왔다. 딱따구리가 쪼던 나무다.", "good")

    def dd_view(self, p):
        t = getattr(p, "_dd_tree", None)
        if not t or self.t - t[1] > 90:
            return None
        r = self.res.get(t[0])
        return [r.id, round(r.x, 1), round(r.y, 1)] if r else None

    def _step_ddakttagu(self, dt):
        acc = getattr(self, "_dd_acc", 0.0) + dt
        if acc < 4.0:
            self._dd_acc = acc
            return
        self._dd_acc = 0.0
        if self.dark > 0.5:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            heard = getattr(p, "dd_day", None)
            if not heard or heard.get("_d") != self.day_no:
                heard = p.dd_day = {"_d": self.day_no}
            for d, r in self.res_near(p.x, p.y, B["dd.hear"], "tree", need_amt=False):
                if not is_dead(r) or r.id in heard:
                    continue
                heard[r.id] = 1
                p._dd_tree = (r.id, self.t)
                p.dd_heard = getattr(p, "dd_heard", 0) + 1
                a = math.degrees(math.atan2(r.y - p.y, r.x - p.x))
                side = DIRS[int(((a + 22.5) % 360) // 45)]
                if self.t - getattr(p, "dd_said", -1e9) >= B["dd.say_gap"]:   # 재미 시험 14: 고사목마다 같은 알림이 몇 초 간격으로 여섯 번
                    p.dd_said = self.t
                    long = "서서 말라 죽은 고사목이다. 도끼로 패면 장작이 잘 쪼개진다." if p.dd_heard <= 1 else "고사목이다."
                    p.out.append({"k": "info", "m": f"또르르르륵… {side}쪽 {round(d):.0f}m 마른 나무에서 딱따구리가 쫀다. {long}", "x": r.x, "y": r.y})
                break
