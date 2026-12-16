"""이장 선거 (사백스물넷째 장 "이장 선거").

- 투표함(레시피, 장작 2 + 한지 2 + 먹 1, 돌도끼; Struct "투표함", place "ballot"): 나무 궤짝 뚜껑에 좁은 틈을 내고
  한지에 먹으로 "투표함"이라 써 붙였다. 출근 전 동네 초등학교 강당에서 줄 서던 그 투표함.
  마을 깃발 둘레(village.radius)에 놓아야 그 마을 투표함이 된다.
- 선거 열기(vote_open{id}): 마을 사람이 투표함 곁에서 연다. 한 철에 한 번(B["vote.gap"]일). B["vote.secs"]초 동안 열린다
  (짐 inv "투표" = 남은 초). 마을 사람 모두에게 알린다.
- 표 던지기(vote_cast{id, pid}): 마을 사람(사람)이 투표함 곁에서 마을 사람 하나를 고른다 (자기도 된다). 한 사람 한 표, 바꿀 수 있다.
  주민 마을 사람은 끝날 때 저마다 가장 믿는 마을 사람(bot.helped 가 가장 큰, 자기 말고)에게 표를 던진다. 믿는 이가 없으면 기권.
- 끝나면 가장 표가 많은 사람이 이장(v["chief"])이 된다. 표가 같으면 지금 이장, 아니면 먼저 표를 얻은 사람.
  · 이장은 마을을 세운 사람처럼 사람을 쫓아낼 수 있다 (village._village_kick).
  · 날이 밝을 때마다 주민 마을 사람이 이장에게 수고비 조가비 B["vote.fee"]개씩 건넨다 (한 마을 하루 최대 B["vote.fee_max"]).
  · 뽑힌 이장에게 마을 주민의 믿음이 한 번 더 붙는다.
- 기록: vote_built, vote_opened, vote_cast_n, chief_won, chief_fees.
"""
from ..config import B
from ..terrain import dist

BALLOT = "투표함"


class SeongeoSystem:
    COMMANDS = {"vote_open": ("_cmd_vote_open", True), "vote_cast": ("_cmd_vote_cast", True)}

    def vote_built(self, p, name):
        if name != BALLOT:
            return
        p.vote_built = getattr(p, "vote_built", 0) + 1
        if p.vote_built <= 1 and not p.bot:
            p.say("나무 궤짝 뚜껑에 좁은 틈을 내고 한지에 먹으로 \"투표함\"이라 써 붙였다. 동네 초등학교 강당에서 줄 서던 그 투표함이다.", "good")

    def chief_of(self, vid):
        v = self.villages.get(vid)
        return v.get("chief") if v else None

    def is_chief(self, p):
        return self.chief_of(getattr(p, "village", None)) == p.id

    def _ballot(self, p, sid):
        s = self.structs.get(sid)
        if not s or s.kind != BALLOT or dist(s.x, s.y, p.x, p.y) > B["vote.reach"]:
            return None, None
        v = self.villages.get(s.village) if getattr(s, "village", None) else None
        return s, v

    def _cmd_vote_open(self, p, msg):
        s, v = self._ballot(p, msg.get("id"))
        if not s:
            return p.say("투표함 곁에서 선거를 연다.")
        if not v:
            return p.say("마을 깃발 둘레에 놓인 투표함이어야 한다.")
        if p.id not in v["members"]:
            return p.say("이 마을 사람만 선거를 열 수 있다.")
        if s.inv.get("투표", 0) > 0:
            return p.say("이미 선거가 열렸다. 표를 던지자.")
        last = v.get("vote_day")
        if last is not None and self.day_no - last < B["vote.gap"]:
            return p.say(f"선거는 한 철에 한 번. {int(B['vote.gap'] - (self.day_no - last))}일 뒤에 다시 열 수 있다.")
        s.inv["투표"] = float(B["vote.secs"])
        s.votes = {}
        s.vote_order = []
        v["vote_day"] = self.day_no
        self.structs_changed = True
        p.vote_opened = getattr(p, "vote_opened", 0) + 1
        for q in self.people.values():
            if q.id in v["members"] and q.alive and q.present and not q.bot:
                q.out.append({"k": "good", "m": f"'{v['name']}' 이장 선거가 열렸다! 투표함 곁에서 한 표를 던지자."})
        self.broadcast(f"'{v['name']}' 이장 선거가 열렸다.", "world", s.x, s.y, 200)
        return True

    def _cmd_vote_cast(self, p, msg):
        s, v = self._ballot(p, msg.get("id"))
        if not s or not v or s.inv.get("투표", 0) <= 0:
            return p.say("열린 투표함 곁에서 표를 던진다.")
        if p.id not in v["members"]:
            return p.say("이 마을 사람만 표를 던질 수 있다.")
        try:
            pid = int(msg.get("pid"))
        except (TypeError, ValueError):
            return p.say("누구를 뽑을지 골라야 한다.")
        if pid not in v["members"] or pid not in self.people:
            return p.say("이 마을 사람만 이장이 될 수 있다.")
        votes = getattr(s, "votes", None)
        if votes is None:
            votes = s.votes = {}
            s.vote_order = []
        votes[p.id] = pid
        if pid not in s.vote_order:
            s.vote_order.append(pid)
        p.vote_cast_n = getattr(p, "vote_cast_n", 0) + 1
        o = self.people[pid]
        p.say("꾹 눌러 찍은 한지를 접어 투표함 틈에 넣었다. " + ("나를 뽑았다." if o is p else f"{self.label_for(p, o)}을(를) 뽑았다."), "good")
        return True

    def _vote_end(self, s, v):
        votes = dict(getattr(s, "votes", None) or {})
        order = list(getattr(s, "vote_order", None) or [])
        for mid in v["members"]:
            q = self.people.get(mid)
            if q is None or not q.alive or not q.bot or mid in votes:
                continue
            best, bn = None, 0
            for cid, n in q.bot.helped.items():
                if cid != mid and cid in v["members"] and cid in self.people and self.people[cid].alive and n > bn:
                    best, bn = cid, n
            if best is not None:
                votes[mid] = best
                if best not in order:
                    order.append(best)
        tally = {}
        for cid in votes.values():
            tally[cid] = tally.get(cid, 0) + 1
        s.votes, s.vote_order = {}, []
        if not tally:
            self.broadcast(f"'{v['name']}' 선거에 표가 하나도 없었다.", "world", s.x, s.y, 200)
            return None
        top = max(tally.values())
        tied = [c for c in order if tally.get(c) == top]
        cur = v.get("chief")
        win = cur if cur in tied else tied[0]
        w = self.people[win]
        v["chief"], v["chief_name"], v["chief_since"] = win, w.name, self.day_no
        w.chief_won = getattr(w, "chief_won", 0) + 1
        total = sum(tally.values())
        for mid in v["members"]:
            q = self.people.get(mid)
            if q is None or not q.alive:
                continue
            if q.bot and mid != win:
                q.bot.helped[win] = q.bot.helped.get(win, 0) + 1
            if not q.bot and q.present:
                q.out.append({"k": "good" if mid == win else "info", "m": (f"표를 세어 보니 {top}/{total}표! 당신이 '{v['name']}' 이장이 되었다. 주민들이 날마다 수고비를 건넨다." if mid == win
                                                                         else f"'{v['name']}' 이장으로 {self.label_for(q, w)}이(가) 뽑혔다 ({top}/{total}표).")})
        self.broadcast(f"'{v['name']}' 새 이장: {w.name}", "legend", s.x, s.y, 300)
        return win

    def _step_seongeo(self, dt):
        self._vote_acc = getattr(self, "_vote_acc", 0.0) + dt
        if self._vote_acc >= 1.0:
            step, self._vote_acc = self._vote_acc, 0.0
            for s in list(self.structs.values()):
                if s.kind != BALLOT or s.inv.get("투표", 0) <= 0:
                    continue
                before = s.inv["투표"]
                s.inv["투표"] = max(0.0, before - step)
                if int(before // 10) != int(s.inv["투표"] // 10):
                    self.structs_changed = True
                if s.inv["투표"] <= 0:
                    s.inv.pop("투표", None)
                    self.structs_changed = True
                    v = self.villages.get(getattr(s, "village", None))
                    if v:
                        self._vote_end(s, v)
        day = self.day_no
        if getattr(self, "_vote_day", None) == day:
            return
        first = getattr(self, "_vote_day", None) is None
        self._vote_day = day
        if first:
            return
        for v in self.villages.values():   # 새 날: 주민 마을 사람이 이장에게 수고비
            c = self.people.get(v.get("chief"))
            if c is None or not c.alive or c.id not in v["members"]:
                continue
            got = 0
            for mid in v["members"]:
                q = self.people.get(mid)
                if q is None or q is c or not q.alive or not q.bot or got >= B["vote.fee_max"]:
                    continue
                n = int(B["vote.fee"])
                if n <= 0:
                    continue
                got += c.add("조가비", n)
            if got:
                c.chief_fees = getattr(c, "chief_fees", 0) + got
                if not c.bot and c.present:
                    c.say(f"마을 사람들이 이장 수고비로 조가비 {got}개를 건넸다.", "good")
