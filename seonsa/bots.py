"""AI 주민 4명. 사람과 똑같은 명령만 쓴다 (규칙을 어기지 않는다).

- keeper  불지기: 불을 피우고 밤새 지키며, 쓰러진 사람을 구한다.
- thief   밤도둑: 친절한 척하지만 장작더미와 주머니를 노린다.
- explorer 탐험가: 멀리 돌아다니며 발견한 걸 알려 준다. 밤에도 겁 없이 나간다.
- timid   겁쟁이: 열차 칸 근처를 떠나지 못하고, 밤엔 숨는다. 도와주면 고마워한다.
"""
import math
import random

from world import (CAMP, WRECK, CYCLE, DAY_LEN, W, H, WATER, CLIFF, dist, in_wreck, clamp, river_x)

LINES = {
    "keeper": {
        "arrive": ["여기가... 어디죠? 다들 괜찮으세요?", "정신 차려요! 해 지기 전에 불부터 피워야 해요."],
        "greet": ["반가워요. 저는 {name}, 식당 했었어요. 불은 제가 맡을게요.",
                  "{name}이에요. 밤에는 무조건 불 옆에 있어요, 알았죠?"],
        "work": ["가지 좀 모아다 주실 분!", "돌 세 개만 있으면 불자리 만들어요.", "해 떨어지면 끝이에요. 서둘러요."],
        "lit": ["불 붙었다! 다들 이리 와요!", "됐다... 이제 좀 살 것 같네."],
        "night": ["불 꺼지면 안 돼요. 가지 있으면 장작더미에 놔 주세요.", "다들 불 가까이 앉아요.",
                  "저 숲 쪽에서 소리 들리지 않았어요?"],
        "thanks": ["고마워요! 이걸로 한참 버텨요.", "{who} 덕분에 오늘 밤 살겠네요."],
        "thief": ["{who}, 아까 장작더미에서 가져가는 거 봤어요. 다 같이 쓰는 거예요.",
                  "누가 자꾸 장작을 빼 가네... {who} 맞죠?"],
        "rescue": ["버텨요! 지금 가요!", "누가 쓰러졌어요!"],
        "revived": ["살았다... 고마워요, {who}."],
        "share": ["배고프죠? 이거 먹어요.", "열매 남는 거 있어요. 받아요."],
        "tiger": ["불 안으로 들어와요! 빨리!", "호랑이다! 불빛 밖으로 나가지 마요!"],
        "dawn": ["해 뜬다... 우리 해냈어요.", "첫날 밤을 버텼네요. 다들 수고했어요."],
        "dead": ["불... 꺼지면 안 되는데..."],
    },
    "thief": {
        "arrive": ["아이고 허리야... 이게 무슨 일이야.", "다들 진정해요. 나만 믿어요, 하하."],
        "greet": ["아, 네~ {name}입니다. 영업팀이었어요. 우리 잘 지내 봐요!",
                  "{name}이요. 필요한 거 있으면 저한테 말해요. 다 구해 드리지."],
        "work": ["이거 다 제 거예요. 아니 그러니까, 일단 제가 맡아 두는 거죠.", "열매 좋네... 이건 나중에 먹어야지."],
        "night": ["춥네요. 장작 좀 더 넣어야 하지 않아요? 아, 저는 지금 손이 좀...",
                  "다들 졸리면 주무세요. 제가 망 볼게요.", "불 좋다~"],
        "caught": ["에이, 오해예요. 떨어진 거 주운 거라니까요?", "아 이거요? 돌려 드리려고 했죠~",
                   "증거 있어요? 증거?"],
        "return": ["...알았어요, 여기요. 됐죠?"],
        "thanks": ["오, 감사합니다~ 역시 사람이 좋아."],
        "tiger": ["으악! 나 말고 저 사람 먹어!", "살려줘!"],
        "dawn": ["밤새 망 본다고 힘들었네~"],
        "dead": ["아... 내 열매..."],
    },
    "explorer": {
        "arrive": ["와... 진짜 선사시대야? 미쳤다.", "저 산 너머엔 뭐가 있을까요?"],
        "greet": ["{name}! 체육 가르쳤어요. 저 위쪽 상류 가 볼 건데 같이 갈래요?",
                  "{name}이에요. 지도 없는 세상이라니, 설레지 않아요?"],
        "work": ["상류 쪽 자갈밭에 부싯돌이 꽤 있어요!", "서쪽 숲은 진짜 깊어요. 뭔가 큰 발자국도 봤어요.",
                 "강 건너는 물살이 세요. 느려지니까 조심해요."],
        "found": ["부싯돌 찾았다! 상류 자갈밭이에요.", "여기 열매 덤불 많아요!"],
        "night": ["밤 숲은 어떨까... 잠깐만 보고 올게요.", "횃불만 있으면 괜찮지 않을까요?"],
        "tiger": ["봤어요! 진짜 호랑이예요! 크다...", "창 줘요! 아니 창 있다! 덤벼!"],
        "dawn": ["밤새 별 진짜 많더라. 오늘은 남쪽 가 볼래요."],
        "dead": ["조금만... 더 가 보고 싶었는데..."],
    },
    "timid": {
        "arrive": ["흐윽... 집에 가고 싶어요.", "여기 무서워요... 아무도 가지 마요..."],
        "greet": ["저, 저는 {name}이에요... 공대 다녔어요. 저 혼자 두지 마세요...",
                  "{name}... 이에요. 혹시 밤에 같이 있어 주실 수 있어요?"],
        "work": ["저는 여기 열차 근처에만 있을게요...", "풀 모으는 건 할 수 있어요."],
        "night": ["떨려요... 저 소리 뭐예요?", "불 옆에 있어도 돼요...?", "열차 안이 차라리 나을까..."],
        "hide": ["열차 안에 숨을래요...!"],
        "thanks": ["고, 고마워요... 이거 받으세요. 제가 가진 거예요.", "{who} 씨... 좋은 사람이에요."],
        "tiger": ["으아아! 호랑이!", "싫어 싫어 싫어..."],
        "hint": ["저, 사실 나무 비벼서 불 피우는 법 알아요... 활비비라고..."],
        "dawn": ["살았다... 정말 살았어요..."],
        "dead": ["엄마..."],
    },
}

JOB_OF = {"keeper": "요리사", "thief": "회사원", "explorer": "체육교사", "timid": "공대생"}


class Bot:
    def __init__(self, world, role):
        self.w = world
        self.role = role
        self.rng = random.Random(hash(role) & 0xFFFF)
        self.person = world.create_person(None, JOB_OF[role])
        self.person.bot = self
        self.reset()

    def reset(self):
        self.next_think = 0.0
        self.goal = None
        self.next_chat = 0.0
        self.memory_bad = {}     # 나쁜 짓을 본 사람 id -> 횟수
        self.helped = {}         # 도와준 사람 id -> 횟수
        self.arrived_said = False
        self.night_plan = None
        self.flee_until = 0.0
        self.last_share = 0.0
        self.last_steal = 0.0
        self.stealing_from = None
        self.waypoint = None
        self.watch = {}
        self.thanked = set()
        self.greeted = set()
        self.hint_given = False
        self.last_fuel = 0.0
        self.pending = []        # (시간, 함수)

    # ── 공통 도구 ──
    @property
    def p(self):
        return self.person

    def line(self, key, **kw):
        arr = LINES[self.role].get(key)
        if not arr:
            return
        txt = self.rng.choice(arr).format(name=self.p.name, **kw)
        self.w.command(self.p, {"t": "chat", "m": txt})

    def chat_maybe(self, key, gap=40.0, **kw):
        if self.w.t >= self.next_chat:
            self.next_chat = self.w.t + gap + self.rng.random() * gap
            self.line(key, **kw)

    def later(self, delay, fn):
        self.pending.append((self.w.t + delay, fn))

    def cmd(self, **m):
        self.w.command(self.p, m)

    def go(self, x, y, run=False, near=1.2):
        d = dist(self.p.x, self.p.y, x, y)
        if d <= near:
            self.cmd(t="input", x=0, y=0)
            return True
        self.cmd(t="input", x=(x - self.p.x) / d, y=(y - self.p.y) / d, run=run and self.p.stamina > 20)
        return False

    def stop(self):
        self.cmd(t="input", x=0, y=0)

    def busy(self):
        return self.p.action is not None

    def label(self, other):
        return self.w.label_for(self.p, other)

    def gather(self, kind, radius=160, mode=None, around=None):
        """가장 가까운 자원으로 가서 채집. 진행 중이면 True"""
        if self.busy():
            return True
        cx, cy = around or (self.p.x, self.p.y)
        found = self.w.res_near(cx, cy, radius, kind)
        if mode == "log":
            found = [(d, r) for d, r in found if r.amt >= 2]
        found = [(d, r) for d, r in found if self.w.cell(r.x, r.y) != CLIFF]
        if not found:
            return False
        if around:
            found.sort(key=lambda e: dist(self.p.x, self.p.y, e[1].x, e[1].y))
        r = found[0][1]
        if self.go(r.x, r.y, near=1.8):
            self.cmd(t="gather", id=r.id, mode=mode)
        return True

    def my_fire(self, radius=60):
        best, bd = None, radius
        for f in self.w.fires.values():
            d = dist(f.x, f.y, *CAMP)
            if d < bd:
                best, bd = f, d
        return best

    def nearest_lit(self, radius=400):
        best, bd = None, radius
        for f in self.w.light_fires():
            d = dist(f.x, f.y, self.p.x, self.p.y)
            if d < bd:
                best, bd = f, d
        return best

    def humans_near(self, r):
        return [o for o in self.w.people.values() if o is not self.p and o.active and dist(o.x, o.y, self.p.x, self.p.y) < r]

    def threat(self):
        """나를 노리는 호랑이"""
        for tg in self.w.tigers.values():
            if tg.target == self.p.id and tg.state in ("stalk", "charge", "approach"):
                return tg
            if tg.state not in ("home", "waking") and dist(tg.x, tg.y, self.p.x, self.p.y) < 14:
                return tg
        return None

    def run_to_safety(self):
        f = self.nearest_lit(300)
        if f:
            if dist(self.p.x, self.p.y, f.x, f.y) > f.radius * 0.6:
                self.go(f.x, f.y, run=True)
            else:
                self.stop()
            return True
        self.go(WRECK[0], WRECK[1], run=True, near=1.0)
        return True

    def stay_in_light(self, f, spot=None):
        """불빛 안쪽의 내 자리에 있는다"""
        if spot is None:
            spot = self.watch.get("spot")
            if not spot or self.w.t > self.watch.get("until", 0):
                a = self.rng.random() * math.tau
                r = 1.8 + self.rng.random() * max(0.5, min(f.radius * 0.5, 4))
                spot = (f.x + math.cos(a) * r, f.y + math.sin(a) * r)
                self.watch = {"spot": spot, "until": self.w.t + 20 + self.rng.random() * 20}
        self.go(*spot, near=0.8)

    def eat_if_hungry(self):
        if self.p.hunger < 45 and not self.busy():
            for item in ("열매", "초코바"):
                if self.p.has(item):
                    self.cmd(t="use", item=item)
                    return True
        return False

    def dusk_soon(self, secs=180):
        return self.w.until_dusk() < secs or self.w.is_night

    # ── 사건 콜백 ──
    def on_chat(self, who, text):
        if who.bot:
            return
        t = text.replace(" ", "")
        role = self.role
        if any(k in t for k in ("안녕", "반가", "이름", "누구")) and who.id not in self.greeted:
            self.later(1.2, lambda: self._greet_back(who))
            return
        if role == "thief" and any(k in t for k in ("도둑", "훔", "내놔", "돌려")):
            self.later(1.0, lambda: self._thief_accused(who))
            return
        if role == "keeper" and ("불" in t or "어디" in t):
            f = self.my_fire()
            self.later(1.0, lambda: self.w.command(self.p, {"t": "chat", "m": (
                "불은 열차 칸 동쪽 평지에 있어요. 밝은 데로 오면 돼요." if f else
                "아직 불이 없어요! 가지 넷이랑 돌 셋 모아서 열차 옆으로 와요.")}))
            return
        if any(k in t for k in ("호랑이", "살려", "도와")):
            if role == "keeper":
                self.later(0.8, lambda: self.line("tiger"))
            elif role == "timid":
                self.later(0.8, lambda: self.line("tiger"))
            elif role == "explorer":
                self.later(0.8, lambda: self.w.command(self.p, {"t": "chat", "m": "어디요? 제가 갈게요!"}))
            return
        if role == "timid" and ("불" in t or "피우" in t) and not self.hint_given:
            self.hint_given = True
            self.later(1.5, lambda: self.line("hint"))
            return
        if role == "explorer" and ("같이" in t or "가요" in t):
            self.later(1.0, lambda: self.w.command(self.p, {"t": "chat", "m": "좋아요! 상류 자갈밭으로 가요. 따라와요!"}))
            self.follow_me = who.id

    def _greet_back(self, who):
        if not who.active or not self.p.active:
            return
        self.greeted.add(who.id)
        self.w.introduce(self.p, who, self.rng.choice(LINES[self.role]["greet"]).format(name=self.p.name))

    def on_greet(self, who, first):
        if who.bot:
            if self.p.id not in who.known:
                self.later(1.0 + self.rng.random(), lambda: self.w.introduce(self.p, who, f"{self.p.name}입니다."))
            return
        if who.id in self.greeted:
            return
        self.later(1.0, lambda: self._greet_back(who))
        if self.role == "timid" and who.id not in self.thanked:
            self.thanked.add(who.id)
            self.later(3.0, lambda: self._give_gift(who))

    def _give_gift(self, who):
        for item in ("열매", "마른풀", "끈"):
            if self.p.has(item):
                self.cmd(t="give", id=who.id, item=item)
                self.line("thanks", who=self.label(who))
                return

    def on_gift(self, who, item):
        self.helped[who.id] = self.helped.get(who.id, 0) + 1
        if self.role == "timid" and not self.hint_given:
            self.hint_given = True
            self.later(2.0, lambda: self.line("hint"))
        else:
            self.later(0.8, lambda: self.line("thanks", who=self.label(who)))

    def on_helped_fire(self, who, big=False):
        self.helped[who.id] = self.helped.get(who.id, 0) + 1
        if self.role == "keeper" and not who.bot and (big or self.rng.random() < 0.5):
            self.chat_maybe("thanks", 15, who=self.label(who))

    def on_witness(self, actor, text):
        if "훔쳤" in text or ("장작더미에서" in text and "가져갔" in text):
            self.memory_bad[actor.id] = self.memory_bad.get(actor.id, 0) + 1
            if self.role == "keeper" and actor is not self.p and self.memory_bad[actor.id] in (1, 3):
                if "장작더미에서" in text and self.w.is_night is False and self.memory_bad[actor.id] == 1 and actor.bot is None:
                    return  # 낮에 가져다 쓰는 건 봐준다
                self.later(1.5, lambda: self.line("thief", who=self.label(actor)))

    def on_stolen(self, thief, item, caught):
        if caught and self.role != "thief":
            self.memory_bad[thief.id] = self.memory_bad.get(thief.id, 0) + 2
            self.later(0.8, lambda: self.w.command(self.p, {"t": "chat", "m": f"야! 내 {item} 돌려줘요!"}))

    def on_revived(self, who):
        self.helped[who.id] = self.helped.get(who.id, 0) + 3
        self.later(1.0, lambda: self.line("revived", who=self.label(who)) if self.role == "keeper"
                   else self.line("thanks", who=self.label(who)))
        self.p.known.add(who.id)

    def on_downed(self, victim):
        if self.role == "keeper":
            self.later(0.5, lambda: self.line("rescue"))

    def on_tiger(self, tg):
        self.flee_until = self.w.t + 8
        self.chat_maybe("tiger", 10)

    def on_dead(self):
        pass

    def _thief_accused(self, who):
        self.line("caught")
        if self.rng.random() < 0.5:
            for item in ("나뭇가지", "열매", "장작", "마른풀"):
                if self.p.has(item):
                    self.later(2.5, lambda item=item: (self.cmd(t="give", id=who.id, item=item), self.line("return")))
                    break

    # ── 매 틱 ──
    def think(self):
        w, p = self.w, self.p
        if self.pending:
            now = [f for t, f in self.pending if t <= w.t]
            self.pending = [(t, f) for t, f in self.pending if t > w.t]
            for f in now:
                try:
                    f()
                except Exception:
                    pass
        if not p.alive or p.waiting_train or p.downed:
            return
        if w.t < self.next_think:
            return
        self.next_think = w.t + 0.25
        if not self.arrived_said and w.t - p.born > 3:
            self.arrived_said = True
            self.later(self.rng.random() * 4, lambda: self.line("arrive"))
        if p.torch <= 0 and w.dark > 0.5 and p.has("횃불"):
            f = self.nearest_lit(30)
            if f and dist(p.x, p.y, f.x, f.y) < 3:
                self.cmd(t="torch", id=f.id)
        # 위험하면 먼저 산다
        tg = self.threat()
        if tg and not w.is_safe(p):
            if self.role == "explorer" and (p.has("돌창") or p.has("돌도끼")) and dist(tg.x, tg.y, p.x, p.y) < 3:
                self.cmd(t="attack")
                return
            if p.whistle > 0 and dist(tg.x, tg.y, p.x, p.y) < 15 and tg.state == "charge":
                self.cmd(t="use", item="호루라기")
            self.run_to_safety()
            return
        # 호랑이가 다른 사람을 물고 있을 때 탐험가는 창을 들고 덤빈다
        if self.role == "explorer" and (p.has("돌창")):
            for tg in w.tigers.values():
                if tg.state == "charge" and dist(tg.x, tg.y, p.x, p.y) < 25 and tg.target != p.id:
                    if self.go(tg.x, tg.y, run=True, near=2.2):
                        self.cmd(t="attack")
                    self.chat_maybe("tiger", 8)
                    return
        if self.eat_if_hungry():
            return
        getattr(self, "think_" + self.role)()

    # ── 불지기 ──
    def think_keeper(self):
        w, p = self.w, self.p
        # 쓰러진 사람 구하기
        for o in w.people.values():
            if o.downed and o.alive and dist(o.x, o.y, p.x, p.y) < 60:
                danger = any(dist(tg.x, tg.y, o.x, o.y) < 8 and tg.state not in ("fed", "flee") for tg in w.tigers.values())
                if not danger:
                    if self.go(o.x, o.y, run=True, near=1.6) and not self.busy():
                        self.cmd(t="revive", id=o.id)
                    return
        f = self.my_fire()
        if not f:
            if p.has("나뭇가지", 4) and p.has("돌", 3):
                if self.go(*CAMP, near=1.0) and not self.busy():
                    self.cmd(t="craft", r="모닥불 자리")
                return
            if not p.has("돌", 3):
                if self.gather("stone", 120, around=CAMP):
                    return
            if self.gather("tree", 140, around=CAMP):
                return
            self.chat_maybe("work", 60)
            return
        near_fire = dist(p.x, p.y, f.x, f.y)
        # 불씨 관리
        if not f.lit:
            if f.fuel < 60:
                if p.has("나뭇가지"):
                    if self.go(f.x, f.y, near=2.0):
                        self.cmd(t="fuel", id=f.id, item="나뭇가지")
                    return
                if f.pile.get("나뭇가지"):
                    if self.go(f.x, f.y, near=2.0):
                        self.cmd(t="pile_take", id=f.id, item="나뭇가지", n=2)
                    return
            if self.dusk_soon(420) or w.is_night:
                if not p.has("마른풀") and p.lighter <= 0:
                    if self.gather("grass", 80, around=(f.x, f.y)):
                        return
                if self.go(f.x, f.y, near=2.0) and not self.busy():
                    self.cmd(t="light", id=f.id)
                return
        else:
            if f.fuel < 200:
                for item in ("장작", "나뭇가지"):
                    if p.has(item):
                        if self.go(f.x, f.y, near=2.0):
                            self.cmd(t="fuel", id=f.id, item=item)
                        return
                for item in ("장작", "나뭇가지"):
                    if f.pile.get(item):
                        if self.go(f.x, f.y, near=2.0):
                            self.cmd(t="pile_take", id=f.id, item=item, n=1)
                        return
        # 나눔
        if w.t - self.last_share > 40 and p.has("열매"):
            for o in self.humans_near(6):
                if o.hunger < 35 and self.memory_bad.get(o.id, 0) < 2:
                    self.last_share = w.t
                    self.cmd(t="give", id=o.id, item="열매")
                    self.line("share")
                    return
        pile_n = sum(f.pile.values())
        if w.is_night or self.dusk_soon(90):
            if w.is_night:
                self.chat_maybe("night", 70)
            # 장작이 바닥나면 근처 나무까지 뛰어간다
            if f.lit and f.fuel < 150 and pile_n == 0 and not p.has("나뭇가지"):
                if self.gather("tree", f.radius + 22, around=(f.x, f.y)):
                    return
            if near_fire > f.radius * 0.6 + 1 and not self.busy():
                self.go(f.x, f.y, near=f.radius * 0.5)
                return
            if not self.busy():
                self.stay_in_light(f)
            return
        # 낮: 장작더미 쌓기
        carry = p.inv.get("나뭇가지", 0)
        if carry >= 6 or (carry > 0 and self.dusk_soon(200)):
            if self.go(f.x, f.y, near=2.0):
                keep = 2 if not f.lit else 0
                if carry - keep > 0:
                    self.cmd(t="pile_put", id=f.id, item="나뭇가지", n=carry - keep)
                if keep and f.fuel < 200:
                    self.cmd(t="fuel", id=f.id, item="나뭇가지")
            return
        if pile_n < 24:
            if self.gather("tree", 120, around=(f.x, f.y)):
                if self.rng.random() < 0.01:
                    self.chat_maybe("work", 60)
                return
        if p.inv.get("열매", 0) < 4 and self.gather("bush", 100, around=(f.x, f.y)):
            return
        if p.inv.get("마른풀", 0) < 2 and self.gather("grass", 60, around=(f.x, f.y)):
            return
        self.stay_in_light(f)

    # ── 밤도둑 ──
    def think_thief(self):
        w, p = self.w, self.p
        f = self.my_fire()
        if self.stealing_from:
            o = w.people.get(self.stealing_from)
            if not o or not o.active or w.t - self.last_steal > 12:
                self.stealing_from = None
            elif not self.busy():
                if self.go(o.x, o.y, near=1.4):
                    self.cmd(t="steal", id=o.id)
                    self.stealing_from = None
                return
            else:
                return
        if f and (w.is_night or self.dusk_soon(100)):
            keeper = next((b.p for b in getattr(w, "bots", []) if b.role == "keeper" and b.p.active), None)
            # 장작더미 슬쩍
            if f.pile and w.t - self.last_steal > 75:
                watchers = [o for o in w.people.values() if o.active and o is not p and dist(o.x, o.y, f.x, f.y) < 6]
                if not watchers or self.rng.random() < 0.15:
                    if self.go(f.x, f.y, near=2.0):
                        item = "장작" if f.pile.get("장작") else next(iter(f.pile))
                        self.cmd(t="pile_take", id=f.id, item=item, n=min(3, f.pile[item]))
                        self.last_steal = w.t
                    return
            # 가만히 있는 사람 주머니
            if w.t - self.last_steal > 110:
                for o in self.humans_near(14):
                    if o.bot and o.bot.role == "keeper":
                        continue
                    still = w.t - o.last_move > 5 and o.inv
                    if still and self.rng.random() < 0.3:
                        self.stealing_from = o.id
                        self.last_steal = w.t
                        return
            if w.is_night:
                self.chat_maybe("night", 90)
            if not self.busy():
                spot = self.watch.get("spot")
                if not spot or w.t > self.watch.get("until", 0):
                    a = self.rng.random() * math.tau
                    r = max(2.5, f.radius * 0.55)
                    self.watch = {"spot": (f.x + math.cos(a) * r, f.y + math.sin(a) * r), "until": w.t + 25}
                self.go(*self.watch["spot"], near=0.8)
            return
        if w.is_night:
            # 불이 없으면 열차 칸에 숨는다
            self.go(*WRECK, near=1.0)
            return
        # 낮: 자기 몫 챙기기
        if p.inv.get("열매", 0) < 8 and self.gather("bush", 160):
            self.chat_maybe("work", 90)
            return
        if p.inv.get("나뭇가지", 0) < 5 and self.gather("tree", 120):
            return
        if f:
            self.go(f.x + 5, f.y + 3, near=2.0)
        else:
            self.go(CAMP[0] + 6, CAMP[1] + 4, near=2.0)

    # ── 탐험가 ──
    def think_explorer(self):
        w, p = self.w, self.p
        fol = getattr(self, "follow_me", None)
        # 창 만들기
        if not p.has("돌창") and not self.busy():
            for r in ("끈", "돌날", "돌창", "횃불"):
                if r == "횃불" and (p.has("횃불") or p.torch > 0):
                    continue
                if r == "끈" and (p.has("끈") or p.has("넥타이")):
                    continue
                if r == "돌날" and p.has("돌날"):
                    continue
                if w.can_craft(p, r):
                    self.stop()
                    self.cmd(t="craft", r=r)
                    return
        if self.busy():
            return
        f = self.nearest_lit(500) or self.my_fire(200)
        if w.is_night or self.dusk_soon(60):
            if self.night_plan is None:
                self.night_plan = "out" if self.rng.random() < 0.45 else "fire"
                if self.night_plan == "out":
                    self.line("night")
            if self.night_plan == "out" and (p.torch > 0 or p.has("횃불")):
                if p.torch <= 0 and f and f.lit:
                    if self.go(f.x, f.y, near=2.0):
                        self.cmd(t="torch", id=f.id)
                    return
                if p.torch > 25:
                    if not self.waypoint or dist(p.x, p.y, *self.waypoint) < 3:
                        a = self.rng.random() * math.tau
                        base = (f.x, f.y) if f else CAMP
                        self.waypoint = (clamp(base[0] + math.cos(a) * 70, 50, W - 50), clamp(base[1] + math.sin(a) * 70, 50, H - 50))
                    self.go(*self.waypoint)
                    return
            if f and f.lit:
                if dist(p.x, p.y, f.x, f.y) > f.radius * 0.6:
                    self.go(f.x, f.y, run=w.is_night, near=f.radius * 0.5)
                else:
                    if p.has("나뭇가지", 2) and f.fuel < 400:
                        self.cmd(t="fuel", id=f.id, item="나뭇가지")
                    else:
                        self.stay_in_light(f)
                return
            if f:
                self.go(f.x, f.y, near=2)
                return
            self.go(*WRECK, near=1)
            return
        self.night_plan = None
        if p.inv.get("열매", 0) < 3 and w.res_near(p.x, p.y, 25, "bush") and self.gather("bush", 25):
            return
        if not p.has("횃불") and p.inv.get("마른풀", 0) < 2 and self.rng.random() < 0.3:
            if self.gather("grass", 40):
                return
        if not p.has("돌", 2) and not p.has("돌날") and not p.has("돌창"):
            if self.gather("stone", 60):
                return
        if not p.has("나뭇가지", 3) and not p.has("돌창") and self.gather("tree", 60):
            return
        # 가는 길에 보이는 부싯돌은 줍는다
        fl = w.res_near(p.x, p.y, 15, "flint")
        if fl and p.inv.get("부싯돌", 0) < 3:
            self.gather("flint", 15)
            if self.rng.random() < 0.3:
                self.chat_maybe("found", 30)
            return
        if not self.waypoint or dist(p.x, p.y, *self.waypoint) < 4:
            for _ in range(20):
                x, y = self.rng.uniform(80, W - 80), self.rng.uniform(80, H - 80)
                if dist(x, y, *CAMP) < 450 and w.cell(x, y) not in (WATER, CLIFF):
                    self.waypoint = (x, y)
                    break
            if self.rng.random() < 0.3:
                self.chat_maybe("work", 50)
        # 해 지기 전에 돌아올 수 있을 만큼만 간다
        home = (f.x, f.y) if f else CAMP
        if dist(p.x, p.y, *home) / 3.6 > w.until_dusk() - 40:
            self.go(*home, run=True)
            return
        self.go(*self.waypoint)

    # ── 겁쟁이 ──
    def think_timid(self):
        w, p = self.w, self.p
        f = self.nearest_lit(120)
        if w.is_night or self.dusk_soon(120):
            if f:
                if dist(p.x, p.y, f.x, f.y) > max(1.5, f.radius * 0.4):
                    self.go(f.x, f.y, run=w.is_night, near=max(1.2, f.radius * 0.35))
                    return
                if w.is_night:
                    self.chat_maybe("night", 80)
                if not self.busy():
                    self.stay_in_light(f)
                return
            # 불이 없으면 열차 칸에 숨는다
            if not in_wreck(p.x, p.y):
                if self.night_plan != "hide":
                    self.night_plan = "hide"
                    self.line("hide")
                self.go(*WRECK, run=w.is_night, near=0.8)
            else:
                self.stop()
                if w.is_night:
                    self.chat_maybe("night", 100)
            return
        self.night_plan = None
        if self.busy():
            return
        home = WRECK
        if p.inv.get("마른풀", 0) < 6 and self.gather("grass", 50, around=home):
            return
        if p.inv.get("열매", 0) < 3 and self.gather("bush", 55, around=home):
            return
        if w.can_craft(p, "끈") and not p.has("끈"):
            self.cmd(t="craft", r="끈")
            return
        if p.has("끈") and w.can_craft(p, "활비비") and not p.has("활비비"):
            self.cmd(t="craft", r="활비비")
            return
        # 사람 곁에 붙어 있는다
        close = [o for o in self.humans_near(30)]
        if close:
            o = min(close, key=lambda o: dist(o.x, o.y, p.x, p.y))
            if dist(o.x, o.y, *home) < 70:
                self.go(o.x, o.y, near=4)
                return
        self.go(home[0] + 6, home[1] + 6, near=3)
        self.chat_maybe("work", 120)


def spawn_bots(world):
    bots = [Bot(world, r) for r in ("keeper", "thief", "explorer", "timid")]
    world.bots = bots
    # 첫 열차 전에 미리 탄 승객들
    return bots
