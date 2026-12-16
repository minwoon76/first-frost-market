"""아기 (사백마흔일곱째 장 "아기").

- 혼례를 올린 짝(wedding.py)과 밤을 한집(B["baby.near"]m 안)에서 보내면, 동틀 녘 B["baby.chance"] 확률로 아기가 생긴다.
  B["baby.days"]일 뒤 아침에 "응애!" 아기가 태어난다 (p.baby = {name, born, full}). 짝이 사람이면 둘이 함께 기른다(같은 아기).
- 아기는 집(내 집이나 짝의 집, 없으면 업고 다닌다)에 있다. 배(full)가 초마다 B["baby.hunger"]씩 준다.
  · 먹이기(baby_feed): 집 곁(B["baby.reach"]m, 집이 없으면 어디서나)에서 우유·조 죽·호박죽·쌀밥 중 하나로. 배가 차고 기쁘다 (baby_feeds).
  · 배가 B["baby.cry"] 밑이면 운다: 곁 부모는 기쁨이 사라지고 (joy 0), 잠을 설친다 (기력 덜 참, baby_cries).
- 태어나 B["baby.walk"]일이 되면 첫걸음마 (baby_walked). 한 해(계절 날수 × 4)가 되면 **돌잔치**(baby_dol):
  집 곁에 둘 이상 모이면 돌잡이: 실(오래 산다)·붓(글)·조가비(부자)·활(사냥꾼)·쌀(배곯지 않는다) 중 하나를 잡는다.
  모두 기쁘고 서로 이름을 안다 (baby_dol_done).
- 부모가 죽어도 짝이 있으면 짝이 기른다 (아기는 짝에게 남는다).
- 기록: baby, baby_due, baby_feeds, baby_cries, baby_walked, baby_dol_done, baby_born_n.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

FOODS = ("우유", "조 죽", "호박죽", "쌀밥")
NAMES = ("복순", "튼튼", "보름", "새봄", "하늘", "다솜", "한결", "이슬", "솔", "단비", "나래", "도담")
DOL = (("실", "명주실을 잡았다! 오래오래 산다는구나."), ("붓", "붓을 잡았다! 글 잘하는 사람이 되겠다."),
       ("조가비", "조가비를 잡았다! 부자가 되겠네."), ("활", "활을 잡았다! 호랑이도 잡는 사냥꾼이 되겠다."),
       ("쌀", "쌀을 잡았다! 평생 배곯지 않겠다."))


class AgiSystem:
    COMMANDS = {"baby_feed": ("_cmd_baby_feed", True), "baby_dol": ("_cmd_baby_dol", True)}

    def baby_home(self, p):
        sp = getattr(p, "spouse", None)
        for s in self.structs.values():
            if struct_role(s.kind) == "shelter" and s.owner in (p.id, sp):
                return s
        return None

    def baby_near(self, p):
        """아기 곁인가 (집 곁, 집이 없으면 업고 다닌다)."""
        h = self.baby_home(p)
        return h is None or dist(h.x, h.y, p.x, p.y) <= B["baby.reach"]

    def baby_age(self, p):
        b = getattr(p, "baby", None)
        return self.day_no - b["born"] if b else -1

    def baby_view(self, p):
        b = getattr(p, "baby", None)
        if b:
            return [b["name"], self.baby_age(p), round(b["full"]), None, bool(getattr(p, "baby_dol_done", 0))]
        due = getattr(p, "baby_due", None)
        return [None, -1, 0, due - self.day_no, False] if due is not None else None

    def _baby_share(self, p, b):
        o = self.spouse_of(p) if hasattr(self, "spouse_of") else None
        if o and not o.bot:
            o.baby = b
        return o

    def _cmd_baby_feed(self, p, msg):
        b = getattr(p, "baby", None)
        if not b:
            return p.say("아기가 없다.")
        if not self.baby_near(p):
            return p.say("아기는 집에 있다. 집으로 가서 먹이자.")
        food = next((k for k in FOODS if p.has(k)), None)
        if not food:
            return p.say("아기 먹일 게 없다. 우유나 조 죽, 호박죽, 쌀밥을 마련하자.")
        if b["full"] >= 90:
            return p.say(f"{b['name']}이(가) 배불러서 고개를 돌린다.")
        p.take(food)
        b["full"] = 100.0
        p.baby_feeds = getattr(p, "baby_feeds", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["baby.joy"])
        p.say(f"{food}을(를) 호호 불어 {b['name']}에게 떠먹였다. 오물오물, 방긋 웃는다.", "good")
        return True

    def _cmd_baby_dol(self, p, msg):
        b = getattr(p, "baby", None)
        if not b or getattr(p, "baby_dol_done", 0):
            return p.say("돌잔치를 열 아기가 없다.")
        year = int(B["time.season_days"]) * 4
        if self.baby_age(p) < year:
            return p.say(f"돌까지 {year - self.baby_age(p)}일 남았다.")
        if not self.baby_near(p):
            return p.say("집에서 돌잔치를 열자.")
        guests = [o for o in self.people.values() if o is not p and o.active and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["baby.dol_r"]]
        if len(guests) < 2:
            return p.say(f"돌잔치엔 손님이 둘은 있어야 한다 ({len(guests)}명).")
        item, word = DOL[self.rng.randrange(len(DOL))]
        p.baby_dol_done = 1
        o = self.spouse_of(p) if hasattr(self, "spouse_of") else None
        if o:
            o.baby_dol_done = 1
        b["dol"] = item
        for q in guests + [p]:
            q.joy = max(getattr(q, "joy", 0.0), B["baby.joy"] * 2)
            for r in guests + [p]:
                if r is not q:
                    q.known.add(r.id)
            if q is not p and not q.bot:
                q.say(f"{p.name}네 {b['name']} 돌잔치! 돌잡이에서 {word}", "good")
        self.broadcast(f"♪ {p.name}네 {b['name']} 돌잔치가 열렸다! 수수팥떡 냄새가 난다.", "sound", p.x, p.y, 40)
        p.say(f"{b['name']}의 돌잔치! 손님 {len(guests)}명이 모였다. 돌잡이에서 {word}", "good")
        return True

    def _step_agi(self, dt):
        self._baby_acc = getattr(self, "_baby_acc", 0.0) + dt
        if self._baby_acc < 1.0:
            return
        step, self._baby_acc = self._baby_acc, 0.0
        dawn = getattr(self, "_baby_night", None) != self.night_index and not self.was_night
        if dawn:
            self._baby_night = self.night_index
        for p in self.people.values():
            if p.bot or not p.alive:
                continue
            b = getattr(p, "baby", None)
            if b is None:
                due = getattr(p, "baby_due", None)
                if due is not None and self.day_no >= due and p.present:
                    nm = NAMES[self.rng.randrange(len(NAMES))]
                    b = p.baby = {"name": nm, "born": self.day_no, "full": 100.0}
                    p.baby_due = None
                    p.baby_born_n = getattr(p, "baby_born_n", 0) + 1
                    o = self._baby_share(p, b)
                    if o:
                        o.baby_due = None
                    p.joy = max(getattr(p, "joy", 0.0), B["baby.joy"] * 3)
                    p.say(f"응애- 응애-! 아기가 태어났다! 이름은 {nm}. 꼭 쥔 주먹이 내 엄지만 하다.", "legend")
                    self.broadcast(f"{p.name}네 집에서 아기 울음소리가 들린다. {nm}이(가) 태어났다!", "legend", p.x, p.y, 300)
                    continue
                if dawn and due is None and p.present:
                    o = self.spouse_of(p) if hasattr(self, "spouse_of") else None
                    if o and o.present and dist(o.x, o.y, p.x, p.y) <= B["baby.near"] and getattr(o, "baby", None) is None \
                            and self.rng.random() < B["baby.chance"]:
                        p.baby_due = self.day_no + int(B["baby.days"])
                        if not o.bot:
                            o.baby_due = p.baby_due
                            o.say(f"{p.name}와(과) 사이에 아기가 생겼다! {int(B['baby.days'])}일 뒤면 만난다.", "good")
                        p.say(f"{o.name}와(과) 사이에 아기가 생겼다! {int(B['baby.days'])}일 뒤면 만난다. 이 땅에서 새 식구가 생긴다.", "good")
                continue
            if b.get("_by", p.id) != p.id:   # 짝과 함께 기르는 아기: 한 사람 차례에만 줄인다
                continue
            b["_by"] = p.id
            b["full"] = max(0.0, b["full"] - B["baby.hunger"] * step * self.bkl_hunger_k(b))   # 백일 복 (baegil.py)
            age = self.day_no - b["born"]
            parents = [p] + [o for o in [self.spouse_of(p) if hasattr(self, "spouse_of") else None] if o and not o.bot and getattr(o, "baby", None) is b]
            if age >= B["baby.walk"] and not b.get("walked"):
                b["walked"] = 1
                for q in parents:
                    q.baby_walked = 1
                    q.joy = max(getattr(q, "joy", 0.0), B["baby.joy"] * 2)
                    q.say(f"{b['name']}이(가) 아장아장 첫걸음을 뗐다! 세 걸음 만에 털썩 주저앉아 웃는다.", "good")
            if b["full"] < B["baby.cry"]:
                for q in parents:
                    if q.present and self.baby_near(q):
                        q.joy = 0.0
                        q.stamina = max(0.0, q.stamina - B["baby.tire"] * step)
                if self.t - b.get("_cry", -1e9) > B["baby.cry_gap"]:
                    b["_cry"] = self.t
                    for q in parents:
                        q.baby_cries = getattr(q, "baby_cries", 0) + 1
                        q.say(f"{b['name']}이(가) 배고파 자지러지게 운다! 우유나 죽을 먹이자.", "warn")

    def baby_carry(self, p):
        """그림: 집이 없거나 집 밖에서 아기를 업었나 (포대기)."""
        b = getattr(p, "baby", None)
        return bool(b and self.baby_home(p) is None and self.day_no - b["born"] < B["baby.walk"] * 4)
