"""꽃밭 (사백일흔일곱째 장 "꽃밭").

- **꽃밭**(Struct, place "flowerbed": 돌 4 + 진흙 2, 돌괭이): 집 앞에 돌을 둘러 흙을 고른 작은 밭.
- 꽃 심기(fb_plant{id}): 곁(B["fb.reach"]m)에서 진달래·봉숭아꽃·국화를 한 송이씩 옮겨 심는다 (꽃밭 하나에 B["fb.max"]송이).
  철마다 피는 꽃이 달라 여러 가지를 심을수록 오래 피어 있다.
- 겨울이 아니면 꽃밭이 핀다:
  - 주인이 하루 처음 꽃밭 곁(B["fb.r"]m)에 오면 기쁨 B["fb.joy"]초 ("꽃 보는 낙"). 꽃 가짓수만큼 더 오래.
  - B["fb.bee_r"]m 안 벌통은 꿀이 B["fb.bee"]배 빨리 고인다 (꽃이 B["fb.bee_n"]송이 넘으면, beebox → fbed_bee).
  - 지나가던 주민이 하루 한 번 걸음을 멈추고 감탄한다: 주인을 고마워한다 (helped, 하루 B["fb.admire"]명까지).
- 여름 맑은 날 물(fb_water{id}, 물 토기 1 → 토기)을 안 주면 한낮에 B["fb.wilt"] 확률로 한 송이가 시든다. 비 오는 날은 저절로 물을 먹는다.
- 회색 사무실 창가 대신, 내 손으로 가꾼 꽃밭.
- 기록: fb_built, fb_planted, fb_admired, fb_lost, fb_views.
"""
from ..config import B
from ..terrain import DAY_LEN, dist

BED = "꽃밭"
FLOWERS = ("진달래", "봉숭아꽃", "국화")
WATER = "물 토기"


class KkotbatSystem:
    COMMANDS = {"fb_plant": ("_cmd_fb_plant", True), "fb_water": ("_cmd_fb_water", True)}

    def fb_built(self, p, name):
        if name != BED:
            return
        p.fb_built = getattr(p, "fb_built", 0) + 1
        if p.fb_built <= 1 and not p.bot:
            p.say("돌을 둘러 꽃밭을 일궜다. 진달래·봉숭아꽃·국화를 캐다 심자. 꽃이 피면 벌도, 이웃도 모여든다.", "good")

    def fb_count(self, s):
        return sum(s.inv.get(f, 0) for f in FLOWERS)

    def fb_kinds(self, s):
        return sum(1 for f in FLOWERS if s.inv.get(f, 0) > 0)

    def _fb_bed(self, p, sid):
        s = self.structs.get(sid) if sid is not None else None
        if s is None:
            cands = [s for s in self.structs.values() if s.kind == BED and dist(s.x, s.y, p.x, p.y) <= B["fb.reach"]]
            s = min(cands, key=lambda s: dist(s.x, s.y, p.x, p.y)) if cands else None
        if not s or s.kind != BED or dist(s.x, s.y, p.x, p.y) > B["fb.reach"]:
            return None
        return s

    def _cmd_fb_plant(self, p, msg):
        s = self._fb_bed(p, msg.get("id"))
        if not s:
            return p.say("꽃밭 곁에서 심자.")
        if self.fb_count(s) >= B["fb.max"]:
            return p.say("꽃밭이 꽉 찼다.")
        want = msg.get("item")
        f = want if want in FLOWERS and p.inv.get(want) else next((f for f in FLOWERS if p.inv.get(f)), None)
        if not f:
            return p.say("심을 꽃(진달래·봉숭아꽃·국화)이 없다.")
        p.take(f)
        s.inv[f] = s.inv.get(f, 0) + 1
        self.structs_changed = True
        p.fb_planted = getattr(p, "fb_planted", 0) + 1
        p.say(f"꽃밭에 {f}을(를) 옮겨 심고 흙을 꼭꼭 눌렀다 ({self.fb_count(s)}/{int(B['fb.max'])}).", "good")
        return True

    def _cmd_fb_water(self, p, msg):
        s = self._fb_bed(p, msg.get("id"))
        if not s or not self.fb_count(s):
            return p.say("물 줄 꽃밭이 곁에 없다.")
        if s.inv.get("물준날") == self.day_no:
            return p.say("오늘은 벌써 물을 줬다.")
        if not p.inv.get(WATER):
            return p.say("물 토기가 있어야 물을 준다.", "warn")
        p.take(WATER)
        p.add("토기", 1)
        s.inv["물준날"] = self.day_no
        self.structs_changed = True
        p.say("꽃밭에 물을 듬뿍 줬다. 꽃잎에 물방울이 반짝인다.", "info")
        return True

    def fbed_bee(self, box):
        """beebox: 곁 꽃밭이 꽃으로 가득하면 꿀이 빨리 고인다."""
        if self.season == "겨울":
            return 1.0
        for s in self.structs.values():
            if s.kind == BED and self.fb_count(s) >= B["fb.bee_n"] and dist(s.x, s.y, box.x, box.y) <= B["fb.bee_r"]:
                return B["fb.bee"]
        return 1.0

    def fb_view(self):
        """꽃밭마다 [id, 진달래, 봉숭아꽃, 국화, 핌(겨울 아님)] (그림)."""
        bloom = 0 if self.season == "겨울" else 1
        return [[s.id] + [s.inv.get(f, 0) for f in FLOWERS] + [bloom] for s in self.structs.values() if s.kind == BED and self.fb_count(s)]

    def _step_kkotbat(self, dt):
        self._fb_acc = getattr(self, "_fb_acc", 0.0) + dt
        if self._fb_acc < 2.0:
            return
        self._fb_acc = 0.0
        if self.season == "겨울":
            return
        beds = [s for s in self.structs.values() if s.kind == BED and self.fb_count(s)]
        if not beds:
            return
        day = self.day_no
        for s in beds:
            # 여름 한낮 가뭄: 물을 안 주면 시든다
            if self.season == "여름" and self.weather == "clear" and DAY_LEN * 0.45 <= self.tod <= DAY_LEN * 0.6 \
                    and s.inv.get("물준날") != day and s.inv.get("시든날") != day:
                s.inv["시든날"] = day
                if self.rng.random() < B["fb.wilt"]:
                    f = next((f for f in FLOWERS if s.inv.get(f)), None)
                    if f:
                        s.inv[f] -= 1
                        if not s.inv[f]:
                            del s.inv[f]
                        self.structs_changed = True
                        o = self.people.get(s.owner)
                        if o:
                            o.fb_lost = getattr(o, "fb_lost", 0) + 1
                            if o.active and not o.bot:
                                o.say(f"뙤약볕에 꽃밭의 {f} 한 송이가 시들어 버렸다. 여름엔 물을 주자.", "warn")
            if self.weather in ("rain", "storm") and s.inv.get("물준날") != day:
                s.inv["물준날"] = day
            o = self.people.get(s.owner)
            for q in self.people.values():
                if not q.alive or not q.present or dist(q.x, q.y, s.x, s.y) > B["fb.r"]:
                    continue
                if q is o and not q.bot:
                    if getattr(q, "_fb_view_day", None) != day:
                        q._fb_view_day = day
                        q.fb_views = getattr(q, "fb_views", 0) + 1
                        q.joy = max(getattr(q, "joy", 0.0), B["fb.joy"] * (1 + 0.5 * (self.fb_kinds(s) - 1)))
                        q.say("꽃밭에 꽃이 한창이다. 나비가 팔랑, 벌이 윙윙. 보기만 해도 마음이 놓인다.", "good")
                elif q.bot and o and q is not o:
                    key = f"{s.id}:{day}"
                    if getattr(q, "_fb_seen", None) == key:
                        continue
                    if sum(1 for b in self.people.values() if b.bot and getattr(b, "_fb_seen", None) == key) >= B["fb.admire"]:
                        continue
                    q._fb_seen = key
                    q.bot.helped[o.id] = q.bot.helped.get(o.id, 0) + 1
                    o.fb_admired = getattr(o, "fb_admired", 0) + 1
                    if o.active and not o.bot and dist(o.x, o.y, s.x, s.y) <= 30:
                        o.say(f"{q.name}이(가) 꽃밭 앞에서 걸음을 멈춘다. \"어머, 꽃 좀 봐. 누가 이렇게 곱게 가꿨대요?\"", "info")
