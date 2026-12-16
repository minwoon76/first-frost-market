"""철봉 (팔백쉰넷째 장 "철봉").

- 철봉(레시피, 장작 2 + 쇠 1, 돌도끼, 세우기): 기둥 둘 사이에 쇠막대를 가로질렀다. 학교 운동장 구석의 그것.
- 턱걸이(cbg_pull{id}, 곁 B["cbg.reach"]m): 한 번에 기운 B["cbg.stam"] × (1 + B["cbg.tire"] × 이번 판에 한 수). 매달린 채(p.cbg = [철봉 id, 개수, 마지막 때])
  B["cbg.rest"]초 안에 또 당기면 이어진다. 기운이 모자라면 부들부들 — 더는 못 올라가고 내려온다.
  · 내려오면(cbg_drop, 또는 B["cbg.rest"]초 지나면) 그 판이 끝난다: 가장 많이 한 수(cbg_best) 새 기록이면 기쁨.
  · 하루 첫 판에 B["cbg.min"]개 넘게 하면 힘이 붙는다 (p.cbg_power +1, 많아야 B["cbg.max"]).
    사흘(B["cbg.decay"]일) 넘게 안 하면 하나씩 빠진다.
- 붙은 힘: 팔씨름 힘 ×(1 + B["cbg.arm"]×힘) (palssireum), 돌·나무 일 시간 ×(1 − B["cbg.work"]×힘) (gathering).
- 곁(B["cbg.cheer_r"]m) 주민은 "하나! 둘!" 하고 세어 준다 (판마다 한 번).
- 기록: cbg_power, cbg_best, cbg_day, cbg_total, cbg_sets.
"""
from ..config import B
from ..terrain import dist

BAR = "철봉"


class CheolbongSystem:
    COMMANDS = {"cbg_pull": ("_cmd_cbg_pull", True), "cbg_drop": ("_cmd_cbg_drop", True)}

    def cbg_power(self, p):
        return int(getattr(p, "cbg_power", 0) or 0)

    def cbg_arm(self, p):
        return 1.0 + B["cbg.arm"] * self.cbg_power(p)

    def cbg_work(self, p, kind):
        if kind not in ("tree", "stone", "rock", "copper"):
            return 1.0
        return max(0.5, 1.0 - B["cbg.work"] * self.cbg_power(p))

    def _cbg_end(self, p):
        g = getattr(p, "cbg", None)
        if not g:
            return
        p.cbg = None
        n = g[1]
        if n <= 0:
            return
        p.cbg_sets = getattr(p, "cbg_sets", 0) + 1
        p.cbg_total = getattr(p, "cbg_total", 0) + n
        best = getattr(p, "cbg_best", 0)
        msg = f"턱걸이 {n}개 하고 내려왔다."
        if n > best:
            p.cbg_best = n
            p.joy = max(getattr(p, "joy", 0.0), B["cbg.joy"])
            msg += f" 새 기록이다! (전에는 {best}개)" if best else " 첫 기록!"
        if getattr(p, "cbg_day", -1) != self.day_no:
            p.cbg_day = self.day_no
            if n >= B["cbg.min"] and self.cbg_power(p) < B["cbg.max"]:
                p.cbg_power = self.cbg_power(p) + 1
                msg += f" 팔에 힘이 붙었다 (힘 {p.cbg_power}). 나무하고 돌 캐기가 한결 수월하겠다."
            elif n < B["cbg.min"]:
                msg += f" 오늘은 {int(B['cbg.min'])}개를 못 채웠다. 기운 있을 때 다시."
        p.say(msg, "good" if n > best else "info")

    def _cmd_cbg_pull(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != BAR or dist(s.x, s.y, p.x, p.y) > B["cbg.reach"]:
            return p.say("철봉 곁에서 매달리자.") or True
        g = getattr(p, "cbg", None)
        if g and (g[0] != s.id or self.t - g[2] > B["cbg.rest"]):
            self._cbg_end(p)
            g = None
        cost = B["cbg.stam"] * (1.0 + B["cbg.tire"] * (g[1] if g else 0))   # 매달린 채 거듭할수록 팔이 빠진다
        if p.stamina < cost:
            if g:
                p.say("부들부들… 더는 턱이 안 넘어간다. 손을 놓고 내려왔다.", "info")
                self._cbg_end(p)
            else:
                p.say("기운이 없어 매달리기도 힘들다. 쉬었다 하자.", "info")
            return True
        p.stamina = max(0.0, p.stamina - cost)
        if not g:
            g = p.cbg = [s.id, 0, self.t, 0]
        g[1] += 1
        g[2] = self.t
        p.say(f"으읏— 턱걸이 {g[1]}!", "info")
        if not g[3]:
            for o in self.people.values():
                if o is not p and o.bot and o.alive and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["cbg.cheer_r"]:
                    g[3] = 1
                    p.say(f"{self.label_for(p, o)}이(가) 곁에서 세어 준다. \"하나! 둘! 힘내! 턱이 넘어가야 쳐 준다!\"", "info")
                    break
        return True

    def _cmd_cbg_drop(self, p, msg):
        if not getattr(p, "cbg", None):
            return p.say("매달려 있지 않다.") or True
        self._cbg_end(p)
        return True

    def _step_cheolbong(self, dt):
        self._cbg_acc = getattr(self, "_cbg_acc", 0.0) + dt
        if self._cbg_acc < 2.0:
            return
        self._cbg_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            g = getattr(p, "cbg", None)
            if g and self.t - g[2] > B["cbg.rest"]:
                self._cbg_end(p)
            pw = self.cbg_power(p)
            if pw > 0 and self.day_no - getattr(p, "cbg_day", self.day_no) > B["cbg.decay"]:
                p.cbg_power = pw - 1
                p.cbg_day = self.day_no - 1   # 하루 지나 또 빠지지 않게, 다음 날부터 다시 셈
                if p.active:
                    p.say("철봉에 안 매달린 지 오래다. 팔 힘이 좀 빠진 것 같다.", "info")

    def cbg_view(self, p):
        """[곁 철봉 id, 지금 개수(매달렸으면), 힘, 가장 많이, 오늘 했나]"""
        if p is None or p.bot:
            return None
        near = None
        for s in self.structs.values():
            if s.kind == BAR and dist(s.x, s.y, p.x, p.y) <= B["cbg.reach"]:
                near = s.id
                break
        g = getattr(p, "cbg", None)
        if near is None and not g and not self.cbg_power(p):
            return None
        return [near, g[1] if g else None, self.cbg_power(p), getattr(p, "cbg_best", 0), 1 if getattr(p, "cbg_day", -1) == self.day_no else 0]
