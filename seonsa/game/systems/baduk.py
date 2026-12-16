"""바둑 (사백스물두째 장 "바둑").

- 바둑판(레시피, 장작 2 + 돌 5 + 조가비 10 + 숯 1, 돌도끼; Struct "바둑판", place "goban"):
  통나무를 반듯하게 켜서 숯으로 줄을 열아홉 줄씩 긋고, 흑돌은 숯을 먹인 조약돌, 백돌은 조가비.
  공원 정자 밑에서 할아버지들이 두던 그 바둑.
- 한 판 두기(go_play{id}): 판 곁(B["go.reach"]m)에서 누르면 B["go.near"]m 안의 다른 사람과 마주 앉는다.
  곁에 아무도 없으면 B["go.call"]m 안 주민 한 사람을 "한 판 둡시다" 하고 불러온다 (bots.listen_maybe 에 go_until).
- 한 판은 B["go.secs"]초. 둘 다 판 곁(B["go.near"] + 2m)에 있어야 이어진다. 누가 자리를 뜨면 판이 깨진다.
- 끝나면 수(go_skill, 0~1)를 견줘 이긴 쪽을 가린다 (이길 확률 0.5 + (내 수 - 상대 수) × B["go.edge"], 0.1~0.9).
  · 이긴 사람 기쁨 B["go.joy_win"], 진 사람 B["go.joy_lose"]. 둘 다 수가 B["go.learn"]씩 늘고, 진 사람은 1.5배 배운다.
  · 주민과 두면 이기든 지든 그 주민이 한 번 더 믿는다 (bot.helped +1).
  · 곁(B["go.watch"]m)에서 훈수 두며 구경한 사람도 조금 기쁘다.
  · "신선놀음에 도낏자루 썩는 줄 모른다": 한 판 두는 사이 배가 B["go.hunger"] 더 꺼진다.
- 기록: go_built, go_games, go_wins, go_skill, go_watchers.
"""
from ..config import B
from ..terrain import dist

GOBAN = "바둑판"


class BadukSystem:
    COMMANDS = {"go_play": ("_cmd_go_play", True)}

    def go_built(self, p, name):
        if name != GOBAN:
            return
        p.go_built = getattr(p, "go_built", 0) + 1
        if p.go_built <= 1 and not p.bot:
            p.say("통나무를 반듯하게 켜서 숯으로 열아홉 줄을 그었다. 흑돌은 숯 먹인 조약돌, 백돌은 조가비. 공원 정자 밑 할아버지들의 그 바둑판이다.", "good")

    def go_skill(self, p):
        if not hasattr(p, "go_skill_"):
            p.go_skill_ = (0.25 + (hash(p.id) % 40) / 100.0) if p.bot else 0.2   # 주민은 저마다 솜씨가 다르다
        return p.go_skill_

    def _go_ok(self, q, p=None):
        return q is not None and q.alive and q.present and q is not p and not self.bound(q) and not (q.bot and q.bot.role == "thief")

    def _cmd_go_play(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != GOBAN or dist(s.x, s.y, p.x, p.y) > B["go.reach"]:
            return p.say("바둑판 곁에서 둔다.")
        if s.inv.get("대국", 0) > 0:
            return p.say("판이 벌어지고 있다. 곁에서 구경하자 (훈수는 조금만).")
        opp = None
        for q in self.people.values():
            if self._go_ok(q, p) and dist(q.x, q.y, s.x, s.y) <= B["go.near"]:
                if opp is None or dist(q.x, q.y, s.x, s.y) < dist(opp.x, opp.y, s.x, s.y):
                    opp = q
        if opp is None:
            call = None
            for q in self.people.values():
                if self._go_ok(q, p) and q.bot and q.active and dist(q.x, q.y, s.x, s.y) <= B["go.call"]:
                    if call is None or dist(q.x, q.y, s.x, s.y) < dist(call.x, call.y, s.x, s.y):
                        call = q
            if call is None:
                return p.say("마주 앉을 사람이 없다. 이웃 곁에 판을 두거나 누구를 데려오자.")
            call.bot.listen_to = p.id
            p.go_until = self.t + B["go.wait"]
            return p.say(f"\"한 판 둡시다!\" {self.label_for(p, call)}을(를) 불렀다. 오면 다시 판 앞에 앉자.", "good")
        s.inv["대국"] = float(B["go.secs"])
        s.go_a, s.go_b = p.id, opp.id
        self.structs_changed = True
        p.go_until = self.t + B["go.secs"] + 5
        if opp.bot:
            opp.bot.listen_to = p.id
        p.say(f"{self.label_for(p, opp)}와(과) 바둑판 앞에 마주 앉았다. 딱- 첫 돌을 화점에 놓는다.", "good")
        if not opp.bot:
            opp.say(f"{self.label_for(opp, p)}와(과) 바둑을 둔다. 딱- 딱-", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 바둑판 앞에 앉았다. 딱- 딱- 돌 놓는 소리.", s.x, s.y)
        return True

    def _go_end(self, s, a, b):
        sa, sb = self.go_skill(a), self.go_skill(b)
        pa = min(0.9, max(0.1, 0.5 + (sa - sb) * B["go.edge"]))
        win, lose = (a, b) if self.rng.random() < pa else (b, a)
        win.joy = max(getattr(win, "joy", 0.0), B["go.joy_win"])
        lose.joy = max(getattr(lose, "joy", 0.0), B["go.joy_lose"])
        for q, k in ((win, 1.0), (lose, 1.5)):
            q.go_skill_ = min(1.0, self.go_skill(q) + B["go.learn"] * k)
            q.go_games = getattr(q, "go_games", 0) + 1
            q.hunger = max(0.0, q.hunger - B["go.hunger"])
        win.go_wins = getattr(win, "go_wins", 0) + 1
        for x, y in ((a, b), (b, a)):
            if y.bot:
                y.bot.helped[x.id] = y.bot.helped.get(x.id, 0) + 1
        watchers = 0
        for q in self.people.values():
            if q in (a, b) or not q.alive or not q.present or dist(q.x, q.y, s.x, s.y) > B["go.watch"]:
                continue
            q.joy = max(getattr(q, "joy", 0.0), B["go.joy_watch"])
            watchers += 1
        a.go_watchers = getattr(a, "go_watchers", 0) + watchers
        for q in (a, b):
            if q.bot:
                continue
            mine = q is win
            other = b if q is a else a
            extra = f" 구경꾼 {watchers}명이 훈수를 두며 웃었다." if watchers else ""
            q.say((f"마지막 끝내기까지 세어 보니 몇 집 이겼다! {self.label_for(q, other)}이(가) \"한 수 배웠습니다\" 하고 고개를 숙인다." if mine
                   else f"아깝게 몇 집 졌다. \"한 판 더!\" 다음엔 이긴다.") + extra + " 해가 저만큼 기울었다. 신선놀음에 도낏자루 썩는 줄 몰랐다.", "good")

    def _step_baduk(self, dt):
        self._go_acc = getattr(self, "_go_acc", 0.0) + dt
        if self._go_acc < 1.0:
            return
        step, self._go_acc = self._go_acc, 0.0
        for s in list(self.structs.values()):
            if s.kind != GOBAN or s.inv.get("대국", 0) <= 0:
                continue
            a, b = self.people.get(getattr(s, "go_a", None)), self.people.get(getattr(s, "go_b", None))
            far = B["go.near"] + 2
            if not self._go_ok(a) or not self._go_ok(b) or dist(a.x, a.y, s.x, s.y) > far or dist(b.x, b.y, s.x, s.y) > far:
                s.inv.pop("대국", None)
                self.structs_changed = True
                for q in (a, b):
                    if q is not None and not q.bot and q.alive:
                        q.say("한 사람이 자리를 떠 판이 깨졌다. 바둑돌을 통에 쓸어 담았다.")
                continue
            before = s.inv["대국"]
            s.inv["대국"] = max(0.0, before - step)
            if int(before // 5) != int(s.inv["대국"] // 5):   # 판 위 돌이 늘어난 것을 5초마다 보낸다
                self.structs_changed = True
            if s.inv["대국"] <= 0:
                s.inv.pop("대국", None)
                self.structs_changed = True
                self._go_end(s, a, b)
