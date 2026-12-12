"""뻥튀기 (사백열일곱째 장 "뻥튀기").

- 발명(invent): 뻥튀기 기계(쇠 2 + 장작 2 + 돌 4, 돌도끼; Struct "뻥튀기 기계", place "popper"):
  쇠를 두드려 만든 둥근 통을 돌 아궁이 위에 눕히고 손잡이로 돌린다. 장날 시장 귀퉁이 뻥튀기 아저씨의 그 기계.
- 낟알 넣기(pop_load{id}): 곁(B["pop.reach"]m)에서 낟알(쌀·옥수수·콩·보리·조 가운데 하나) 1과 장작 1을 넣으면
  B["pop.secs"]초 동안 달군다 (짐 inv "돎" = 남은 초).
- 다 달궈지면 "뻥이요-!" 하고 펑:
  · 넣은 사람에게 뻥튀기 B["pop.n"]개 (멀리 가 있으면 기계 짐에 쌓이고, 다음에 낟알을 넣을 때 챙긴다).
  · B["pop.scare"]m 안 호랑이·짐승이 놀라 달아난다.
  · B["pop.call"]m 안 주민이 무슨 소린가 하고 몰려와 B["pop.crowd"]초 곁에 머문다 (bots.listen_maybe 에 pop_until).
    B["pop.share"]m 안 주민은 한 줌씩 얻어먹고 고마워한다.
  · 너무 가까이(B["pop.near"]m) 있던 사람은 귀가 멍하다 (기쁨은 그대로).
- 기록: pop_built, pop_loads, pop_bangs, pop_got, pop_crowd, pop_scares.
"""
from ..config import B, ITEMS
from ..terrain import dist

POPPER = "뻥튀기 기계"
SNACK = "뻥튀기"
GRAINS = ("쌀", "옥수수", "콩", "보리", "조")


class PpeongSystem:
    COMMANDS = {"pop_load": ("_cmd_pop_load", True)}

    def pop_built(self, p, name):
        if name != POPPER:
            return
        p.pop_built = getattr(p, "pop_built", 0) + 1
        if p.pop_built <= 1 and not p.bot:
            p.say("쇠로 둥근 통을 두드려 만들어 돌 아궁이 위에 눕혔다. 손잡이를 돌리면 통이 빙글빙글. 장날 시장 귀퉁이의 그 기계다!", "good")

    def _pop_grain(self, p):
        for g in GRAINS:
            if g in ITEMS and p.inv.get(g, 0) > 0:
                return g
        return None

    def _cmd_pop_load(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != POPPER or dist(s.x, s.y, p.x, p.y) > B["pop.reach"]:
            return p.say("뻥튀기 기계 곁에서 낟알을 넣는다.")
        left = int(s.inv.get(SNACK, 0))
        if left > 0:   # 지난번 튀긴 것부터 챙긴다
            got = p.add(SNACK, left)
            if got:
                s.inv[SNACK] = left - got
                if s.inv[SNACK] <= 0:
                    s.inv.pop(SNACK, None)
                p.pop_got = getattr(p, "pop_got", 0) + got
                self.structs_changed = True
                p.say(f"기계 곁 자루에 담긴 뻥튀기 {got}개를 챙겼다.", "good")
        if s.inv.get("돎", 0) > 0:
            return p.say("통이 아직 달궈지는 중이다. 곧 터진다!")
        g = self._pop_grain(p)
        if not g:
            return p.say("넣을 낟알이 없다. 쌀·옥수수·콩·보리·조 가운데 하나.")
        if not p.has("장작"):
            return p.say("아궁이에 땔 장작이 하나 있어야 한다.")
        p.take(g)
        p.take("장작")
        s.inv["돎"] = float(B["pop.secs"])
        s.pop_by = p.id
        self.structs_changed = True
        p.pop_loads = getattr(p, "pop_loads", 0) + 1
        p.say(f"통에 {g}을(를) 한 줌 넣고 뚜껑을 꽉 조였다. 아궁이에 장작을 넣고 손잡이를 빙글빙글. 곧 터진다!", "good")
        return True

    def _pop_bang(self, s):
        p = self.people.get(getattr(s, "pop_by", None)) or self.people.get(s.owner)
        n = int(B["pop.n"])
        self.broadcast("\"뻥이요-!\" 펑-! 하얀 김과 함께 고소한 냄새가 확 퍼진다.", "sound", s.x, s.y, B["pop.call"], snd="thunder")
        if p is not None and p.alive and dist(p.x, p.y, s.x, s.y) <= B["pop.reach"] + 2:
            got = p.add(SNACK, n)
            p.pop_got = getattr(p, "pop_got", 0) + got
            if got < n:
                s.inv[SNACK] = s.inv.get(SNACK, 0) + (n - got)
        else:
            s.inv[SNACK] = s.inv.get(SNACK, 0) + n
        if p is not None:
            p.pop_bangs = getattr(p, "pop_bangs", 0) + 1
            p.pop_until = self.t + B["pop.crowd"]
            p.pop_at = (s.x, s.y)
        for tg in list(self.tigers.values()):
            if tg.state not in ("trapped", "flee") and dist(tg.x, tg.y, s.x, s.y) <= B["pop.scare"]:
                self._tiger_flee(tg, s, B["pop.flee"])
                if p is not None:
                    p.pop_scares = getattr(p, "pop_scares", 0) + 1
        for q in self.people.values():
            if not q.alive or not q.present or q is p:
                continue
            d = dist(q.x, q.y, s.x, s.y)
            if d <= B["pop.near"] and not q.bot:
                q.out.append({"k": "warn", "m": "펑-! 바로 곁에서 터졌다. 귀가 멍멍하다. 뻥튀기 기계 앞에선 귀를 막자."})
            if q.bot and q.active and d <= B["pop.call"] and p is not None and q.bot.role != "thief":
                q.bot.listen_to = p.id
                if p is not None:
                    p.pop_crowd = getattr(p, "pop_crowd", 0) + 1
            if d <= B["pop.share"]:
                q.hunger = min(100.0, q.hunger + B["pop.share_hunger"])
                q.joy = max(getattr(q, "joy", 0.0), B["pop.joy"])
                if q.bot and p is not None:
                    q.bot.helped[p.id] = q.bot.helped.get(p.id, 0) + 1
        if p is not None and not p.bot:
            p.say(f"펑-! 통을 여니 하얗게 부푼 뻥튀기가 쏟아진다. 뻥튀기 {n}개! 소리에 이웃들이 몰려온다.", "good")
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 뻥튀기를 튀겼다. 펑!", s.x, s.y)

    def _step_ppeong(self, dt):
        self._pop_acc = getattr(self, "_pop_acc", 0.0) + dt
        if self._pop_acc < 0.5:
            return
        step, self._pop_acc = self._pop_acc, 0.0
        for s in list(self.structs.values()):
            if s.kind != POPPER or s.inv.get("돎", 0) <= 0:
                continue
            s.inv["돎"] = max(0.0, s.inv["돎"] - step)
            if s.inv["돎"] <= 0:
                s.inv.pop("돎", None)
                self.structs_changed = True
                self._pop_bang(s)
