"""재판 (사백스물아홉째 장 "마을 재판").

- 마을 이장(seongeo, 이장이 아직 없으면 마을을 세운 사람)이 포승줄에 묶인 사람(rope.bound) 곁(B["trial.reach"]m)에서
  재판을 연다(trial_open{pid}). 마을 사람 앞에서 "이 사람이 남의 것을 훔쳤소?" 하고 묻는다.
- B["trial.secs"]초 동안 곁(B["trial.r"]m)의 마을 사람이 유죄·무죄를 고른다(trial_vote{pid, guilty}). 재판관은 고르지 않는다.
  주민(bot)은 저절로 고른다: 그 사람에게 당한 적(memory_bad)이 있거나 수배 중이면 유죄, 아니면 B["trial.bot_guilty"] 확률로.
- 끝나면:
  · 유죄(유죄 표가 더 많을 때): 벌금 조가비 B["trial.fine"]개(있는 만큼)를 재판관이 마을 살림으로 받는다. 수배가 풀리고 포승줄도 풀린다.
    붙잡힌 것(rope_caught)이 B["trial.exile_n"]번 넘으면 마을에서 내쫓는다 (마을 사람이면 쫓겨나고, 아니면 들이지 않는다: banned).
  · 무죄(표가 같거나 무죄가 많을 때): 포승줄을 풀고 수배도 지운다. 억울함이 풀려 마음이 놓인다 (joy).
- 기록: trial_held(재판관), trial_votes, trial_guilty(받은 판결), trial_freed, trial_fines(받은 벌금).
"""
from ..config import B
from ..terrain import dist

MONEY = "조가비"


class JaepanSystem:
    COMMANDS = {
        "trial_open": ("_cmd_trial_open", True),
        "trial_vote": ("_cmd_trial_vote", True),
    }

    def trial_judge_ok(self, p):
        v = self.villages.get(getattr(p, "village", None))
        if not v:
            return False
        c = v.get("chief")
        return c == p.id or (not c and v.get("founder") == p.id)

    def _trials(self):
        t = getattr(self, "trials", None)
        if t is None:
            t = self.trials = {}
        return t

    def _cmd_trial_open(self, p, msg):
        if not self.trial_judge_ok(p):
            return p.say("재판은 마을 이장(이장이 없으면 마을을 세운 사람)이 연다.")
        o = self.people.get(msg.get("pid"))
        if not o or o is p or not o.alive or not self.bound(o) or dist(o.x, o.y, p.x, p.y) > B["trial.reach"]:
            return p.say("포승줄에 묶인 사람 곁에서 재판을 연다.")
        tr = self._trials()
        if o.id in tr:
            return p.say("벌써 재판이 열렸다.")
        tr[o.id] = {"judge": p.id, "vid": p.village, "until": self.t + B["trial.secs"], "votes": {}, "x": o.x, "y": o.y}
        o.bound_until = max(getattr(o, "bound_until", 0.0), self.t + B["trial.secs"] + 2)
        p.trial_held = getattr(p, "trial_held", 0) + 1
        self.broadcast(f"\"모두 모이시오! {o.name}의 재판을 엽니다. 이 사람이 남의 것을 훔쳤소?\"", "sound", o.x, o.y, B["trial.r"] + 15, snd="bell")
        for q in self.people.values():
            if q.bot and q.alive and q.present and q is not o and q is not p and getattr(q, "village", None) == p.village and dist(q.x, q.y, o.x, o.y) <= B["trial.r"]:
                bad = q.bot.memory_bad.get(o.id, 0) > 0 or self.wanted(o)
                tr[o.id]["votes"][q.id] = bool(bad or self.rng.random() < B["trial.bot_guilty"])
        p.say(f"{o.name}의 재판을 열었다. 곁의 마을 사람들이 유죄·무죄를 고른다. ({int(B['trial.secs'])}초)", "good")
        if not o.bot:
            o.out.append({"k": "alarm", "m": "마을 재판이 열렸다! 마을 사람들이 내 죄를 가린다."})
        return True

    def _cmd_trial_vote(self, p, msg):
        tr = self._trials().get(msg.get("pid"))
        if not tr or p.id == tr["judge"] or p.id == msg.get("pid"):
            return
        if getattr(p, "village", None) != tr["vid"] or dist(p.x, p.y, tr["x"], tr["y"]) > B["trial.r"]:
            return p.say("그 마을 사람만, 재판 자리 곁에서 고른다.")
        first = p.id not in tr["votes"]
        tr["votes"][p.id] = bool(msg.get("guilty"))
        if first:
            p.trial_votes = getattr(p, "trial_votes", 0) + 1
        p.say("유죄 쪽에 돌을 놓았다." if tr["votes"][p.id] else "무죄 쪽에 돌을 놓았다.")
        return True

    def _step_jaepan(self, dt):
        tr = getattr(self, "trials", None)
        if not tr:
            return
        for pid in [k for k, v in tr.items() if v["until"] <= self.t]:
            self._trial_end(pid, tr.pop(pid))

    def _trial_end(self, pid, tr):
        o, judge = self.people.get(pid), self.people.get(tr["judge"])
        if not o:
            return
        g = sum(1 for v in tr["votes"].values() if v)
        n = len(tr["votes"]) - g
        o.bound_until = self.t
        o.wanted_until = 0.0
        if g > n:
            o.trial_guilty = getattr(o, "trial_guilty", 0) + 1
            fine = min(int(B["trial.fine"]), int(o.inv.get(MONEY, 0)))
            if fine and judge is not None:
                o.take(MONEY, fine)
                judge.add(MONEY, fine)
                judge.trial_fines = getattr(judge, "trial_fines", 0) + fine
            msg = f"재판 끝: 유죄 {g} · 무죄 {n}. {o.name}은(는) 벌금 조가비 {fine}개를 마을에 낸다."
            v = self.villages.get(tr["vid"])
            if v is not None and getattr(o, "rope_caught", 0) >= B["trial.exile_n"]:
                v["members"].discard(o.id)
                v["banned"].add(o.id)
                if getattr(o, "village", None) == v["id"]:
                    o.village = None
                msg += f" 붙잡힌 게 {o.rope_caught}번째라 '{v['name']}'에서 내쫓는다."
                if o.bot and judge is not None:
                    o.bot.on_kicked(judge)
                self.structs_changed = True
            if not o.bot:
                o.out.append({"k": "alarm", "m": msg})
        else:
            o.trial_freed = getattr(o, "trial_freed", 0) + 1
            o.joy = max(getattr(o, "joy", 0.0), B["yut.joy"])
            msg = f"재판 끝: 유죄 {g} · 무죄 {n}. {o.name}은(는) 무죄! 포승줄을 풀어 준다."
            if not o.bot:
                o.out.append({"k": "good", "m": msg})
        self.broadcast(msg, "world", tr["x"], tr["y"], B["trial.r"] + 15)
        if judge is not None and not judge.bot:
            judge.say(msg, "good")

    def trial_view(self, viewer):
        """곁에서 열린 재판: [pid, 이름, 남은 초, 유죄, 무죄, x, y, 내 표(1 유죄, 0 무죄, -1 아직)]"""
        out = []
        for pid, tr in (getattr(self, "trials", None) or {}).items():
            if dist(tr["x"], tr["y"], viewer.x, viewer.y) > B["trial.r"] + 10:
                continue
            o = self.people.get(pid)
            g = sum(1 for v in tr["votes"].values() if v)
            mv = tr["votes"].get(viewer.id)
            out.append([pid, o.name if o else "?", max(0, int(tr["until"] - self.t)), g, len(tr["votes"]) - g,
                        round(tr["x"], 1), round(tr["y"], 1), -1 if mv is None else int(mv), tr["judge"] == viewer.id])
        return out
