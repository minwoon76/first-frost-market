"""수건돌리기 (오백한째 장 "수건돌리기").

- 낮에 아는 주민이 둘 넘게 곁(B["sgd.gather"]m)에 있으면 수건돌리기를 연다 (sgd_open). 한 판에 B["sgd.rounds"]바퀴.
  - 내 자리를 둘레의 한 자리로 삼아 동그랗게 앉는다 (주민은 자리로 옮겨 앉는다). 주민 하나가 술래로 바깥을 돈다.
- 술래는 돌다가 누군가의 등 뒤에 몰래 수건을 떨어뜨린다.
  - 내 등 뒤라면 B["sgd.react"]초 안에 "뒤 돌아보기"(sgd_look)를 눌러야 수건을 낚아채 술래를 쫓는다 (+1점).
    늦으면 내가 술래가 된다: 앉은 주민 하나를 골라 몰래 수건을 놓는다 (sgd_drop{id}). 주민이 눈치 못 채면 +1점.
  - 괜히 돌아보면 아무것도 없다. 다들 키득거린다 (B["sgd.false_rest"]초 못 돌아본다).
  - 실마리: 술래가 내 등 뒤 가까이 오면 발소리가 들린다 (sgdNear).
- 주민 등 뒤라면 주민이 B["sgd.notice"] 확률로 눈치채 술래를 쫓는다. 못 채면 그 주민이 술래가 된다.
- 다 돌면 점수를 세고, 모두 웃는다 (기쁨, 주민과 조금 가까워짐). 어둡거나 내가 자리를 뜨면 끝난다.
- 기록: w.sgd(지금 판, 저장 안 함), sgd_plays, sgd_points, sgd_best.
"""
import math

from ..config import B
from ..terrain import dist


class SugeonSystem:
    COMMANDS = {"sgd_open": ("_cmd_sgd_open", True), "sgd_look": ("_cmd_sgd_look", True),
                "sgd_drop": ("_cmd_sgd_drop", True)}

    def _sgd_bots(self, p):
        return [o for o in self.people.values() if o.bot and o.alive and o.active and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["sgd.gather"]]

    def sgd_can(self, p):
        if getattr(self, "sgd", None) or self.dark > 0.4 or getattr(p, "sgd_day", None) == self.day_no:
            return 0
        n = len(self._sgd_bots(p))
        return n if n >= 2 else 0

    def sgd_view(self, p):
        g = getattr(self, "sgd", None)
        if not g or g["host"] != p.id:
            return None
        it = self.people.get(g["it"])
        names = {i: (self.people[i].name if i in self.people else "?") for i in g["ring"]}
        drops = [[i, names[i]] for i in g["ring"] if i != p.id] if g["phase"] == "me_it" else []
        near = 0
        if g["phase"] in ("walk", "drop") and it:
            d = abs((g["ang"] - g["slots"][str(p.id)] + math.pi) % (2 * math.pi) - math.pi)
            near = 1 if d < 0.9 else 0
        return [g["round"], int(B["sgd.rounds"]), g["score"].get(str(p.id), 0), "walk" if g["phase"] == "drop" else g["phase"], it.name if it else "",
                near, drops]

    def _sgd_slot_xy(self, g, ang, r):
        return g["c"][0] + math.cos(ang) * r, g["c"][1] + math.sin(ang) * r

    def _cmd_sgd_open(self, p, msg):
        if getattr(self, "sgd", None):
            return p.say("벌써 수건돌리기 중이다.")
        if self.dark > 0.4:
            return p.say("어두워서 수건이 안 보인다.")
        if getattr(p, "sgd_day", None) == self.day_no:
            return p.say("오늘은 벌써 한 판 했다. 무릎이 아프다.")
        bots = self._sgd_bots(p)[:int(B["sgd.max"])]
        if len(bots) < 2:
            return p.say("수건돌리기는 셋은 모여야 한다.")
        R = B["sgd.r"]
        c = [p.x, p.y - R]
        ring = [p.id] + [o.id for o in bots]
        n = len(ring)
        slots = {}
        for k, pid in enumerate(ring):
            a = math.pi / 2 + 2 * math.pi * k / n
            slots[str(pid)] = a
        g = {"host": p.id, "c": c, "ring": ring, "slots": slots, "it": None, "ang": 0.0, "phase": "walk",
             "until": 0.0, "round": 0, "score": {}, "start": self.t, "next_look": 0.0}
        self.sgd = g
        for o in bots:
            o.x, o.y = self._sgd_slot_xy(g, slots[str(o.id)], R)
        self._sgd_new_it(g, bots[int(self.rng.random() * len(bots)) % len(bots)].id)
        p.sgd_day = self.day_no
        p.sgd_plays = getattr(p, "sgd_plays", 0) + 1
        p.say(f"\"수건돌리기 하자!\" {', '.join(o.name for o in bots)}이(가) 동그랗게 앉았다. 술래는 {self.people[g['it']].name}. 등 뒤를 조심하자!", "good")
        return True

    def _sgd_new_it(self, g, pid):
        g["it"] = pid
        g["ang"] = g["slots"].get(str(pid), 0.0) + 0.6
        g["phase"] = "walk"
        g["since"] = self.t

    def _cmd_sgd_look(self, p, msg):
        g = getattr(self, "sgd", None)
        if not g or g["host"] != p.id:
            return p.say("수건돌리기 중이 아니다.")
        if g["phase"] == "drop":
            g["score"][str(p.id)] = g["score"].get(str(p.id), 0) + 1
            it = self.people.get(g["it"])
            p.say(f"휙 돌아보니 수건이 있다! 낚아채 {it.name if it else '술래'}을(를) 쫓았다. 한 바퀴 돌아 쏙 잡았다! (+1)", "good")
            g["round"] += 1
            self._sgd_new_it(g, g["it"])
            return True
        if g["phase"] != "walk":
            return p.say("지금은 내가 술래다. 수건을 놓을 사람을 고르자.")
        if self.t < g.get("next_look", 0.0):
            return p.say("또 돌아보면 다들 놀린다.")
        g["next_look"] = self.t + B["sgd.false_rest"]
        p.say("휙 돌아봤는데 아무것도 없다. 다들 키득키득 웃는다.", "info")
        return True

    def _cmd_sgd_drop(self, p, msg):
        g = getattr(self, "sgd", None)
        if not g or g["host"] != p.id or g["phase"] != "me_it":
            return p.say("지금은 수건을 놓을 차례가 아니다.")
        o = self.people.get(msg.get("id"))
        if not o or o.id not in g["ring"] or o.id == p.id:
            return p.say("그 사람은 둘레에 없다.")
        g["round"] += 1
        if self.rng.random() < B["sgd.notice"]:
            p.say(f"{o.name}의 등 뒤에 살짝 놓았는데… 들켰다! {o.name}이(가) 벌떡 일어나 쫓아온다. 겨우 빈자리에 쏙 앉았다.", "info")
        else:
            g["score"][str(p.id)] = g["score"].get(str(p.id), 0) + 1
            p.say(f"{o.name}의 등 뒤에 살짝 놓고 한 바퀴를 돌았다. {o.name}은(는) 까맣게 모른다! (+1) 이제 {o.name}이(가) 술래.", "good")
        self._sgd_new_it(g, o.id)
        return True

    def _sgd_end(self, g, why=None):
        self.sgd = None
        p = self.people.get(g["host"])
        if not p:
            return
        pts = g["score"].get(str(p.id), 0)
        p.sgd_points = getattr(p, "sgd_points", 0) + pts
        p.sgd_best = max(getattr(p, "sgd_best", 0), pts)
        if why:
            p.say(why, "info")
            return
        p.joy = max(getattr(p, "joy", 0.0), B["sgd.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["sgd.lonely"])
        for pid in g["ring"]:
            o = self.people.get(pid)
            if o and o.bot and isinstance(getattr(o.bot, "helped", None), dict):
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.say(f"수건돌리기 끝! 내 점수 {pts}점. 다들 무릎을 털고 일어나며 웃는다. 어릴 적 운동장 같다.", "good")

    def _step_sugeon(self, dt):
        g = getattr(self, "sgd", None)
        if not g:
            return
        p = self.people.get(g["host"])
        if not p or not p.alive or not p.active or dist(p.x, p.y, g["c"][0], g["c"][1]) > B["sgd.r"] + 4:
            return self._sgd_end(g, "자리를 뜨자 수건돌리기가 흐지부지 끝났다.")
        if self.dark > 0.5:
            return self._sgd_end(g, "날이 저물어 수건돌리기를 마쳤다.")
        if g["round"] >= B["sgd.rounds"]:
            return self._sgd_end(g)
        R = B["sgd.r"]
        for pid in g["ring"]:   # 앉은 주민은 제자리
            o = self.people.get(pid)
            if o and o.bot and pid != g["it"]:
                o.x, o.y = self._sgd_slot_xy(g, g["slots"][str(pid)], R)
        it = self.people.get(g["it"])
        if g["phase"] == "me_it":
            return
        if not it or not it.alive:
            others = [i for i in g["ring"] if i != p.id and i in self.people]
            if not others:
                return self._sgd_end(g, "같이 놀 사람이 없어졌다.")
            return self._sgd_new_it(g, others[0])
        g["ang"] += B["sgd.speed"] * dt
        it.x, it.y = self._sgd_slot_xy(g, g["ang"], R + 1.2)
        if g["phase"] == "drop":
            if self.t >= g["until"]:
                g["phase"] = "me_it"
                p.say(f"어? 등 뒤에 수건이 있었다! {it.name}이(가) 벌써 내 자리에 앉았다. 내가 술래다. 누구 뒤에 놓을까?", "info")
            return
        if self.t - g.get("since", self.t) < B["sgd.min_walk"] or self.rng.random() >= B["sgd.drop"] * dt:
            return
        # 술래 각도에서 가장 가까운 자리 (자기 자리는 빼고)
        best, bd = None, 9.0
        for pid in g["ring"]:
            if pid == g["it"]:
                continue
            d = abs((g["ang"] - g["slots"][str(pid)] + math.pi) % (2 * math.pi) - math.pi)
            if d < bd:
                best, bd = pid, d
        if best is None or bd > 0.6:
            return
        if best == p.id:
            g["phase"] = "drop"
            g["until"] = self.t + B["sgd.react"]
            return
        o = self.people.get(best)
        g["round"] += 1
        if o and self.rng.random() < B["sgd.notice"]:
            self.broadcast(f"{o.name}이(가) 수건을 눈치채고 벌떡 일어나 {it.name}을(를) 쫓는다! 깔깔깔.", "info", p.x, p.y, 15)
            self._sgd_new_it(g, it.id)
        elif o:
            self.broadcast(f"{o.name}은(는) 등 뒤 수건을 까맣게 몰랐다. 이제 {o.name}이(가) 술래!", "info", p.x, p.y, 15)
            self._sgd_new_it(g, o.id)
