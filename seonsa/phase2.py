"""선사시대 2단계 "첫 마을": 저장, 사냥, 발명, 움막·창고·마을, 싸움, 계절·날씨·홍수, 기록.

World 클래스에 섞어 쓰는 기능 모음(Mixin). 규칙 판정은 모두 서버에서 한다.
"""
import json
import math
import os
import random
from pathlib import Path

from world_base import (W, H, CYCLE, DAY_LEN, CLIFF, WATER, GRAVEL, MEADOW, FOREST, ROCK, INV_LIMIT,
                        CAMP, WRECK, JOBS, ITEM_INFO, RECIPES, Fire, Grave, Person, Res, GATHER,
                        dist, clamp, river_x, river_w, in_wreck)

# ── 새 물건 ────────────────────────────────────────────────
ITEM_INFO.update({
    "진흙": "강가 진흙. 빚어서 불에 구우면 단단해진다.",
    "생고기": "날고기. 그냥 먹으면 배탈이 날 수 있다. 불 곁에서 굽자.",
    "구운 고기": "고소하다. 배가 든든해진다.",
    "가죽": "짐승 가죽. 옷이나 깃발을 만든다.",
    "토기": "흙을 빚어 구운 그릇. 불 곁에서 국을 끓일 수 있다.",
    "고기 국": "뜨끈한 국. 배와 몸이 함께 따뜻해진다.",
    "활": "멀리 있는 짐승을 쏠 수 있다 (R). 화살이 필요하다.",
    "화살": "활로 쏜다.",
    "가죽옷": "가지고 있으면 입은 것으로 친다. 추위를 훨씬 덜 탄다.",
    "떼배": "가지고 있으면 강을 빠르게, 젖지 않고 건넌다. 홍수에도 떠 있다.",
})
GATHER["clay"] = ("진흙", 1.2, 3, 200.0)

# 발명: 기억이 있거나, 배웠거나, 만드는 걸 본 사람만 만들 수 있다. 처음엔 자주 실패한다.
INVENTIONS = {
    "토기": {"need": {"진흙": 3}, "time": 6.0, "fire": True, "stage": 2,
           "hint": "흙을 빚어 불에 구우면 그릇이 됐다. 엄마가 뚝배기를 쓰던 것처럼.",
           "fail": "불 속에서 쩍 갈라졌다. 흙을 더 곱게 빚어야겠다."},
    "활": {"need": {"나뭇가지": 2, "끈": 2}, "time": 5.0, "stage": 2,
          "hint": "휘는 나무에 줄을 팽팽하게 매면... 체육 시간 양궁 수업이 떠오른다.",
          "fail": "줄을 당기자 나무가 부러졌다. 덜 마른 가지를 써야 하나."},
    "가죽옷": {"need": {"가죽": 3, "끈": 1}, "tools": ["돌날"], "time": 6.0, "stage": 2,
            "hint": "가죽을 잘라 꿰매면 옷이 된다. 실습 때 봉합하던 손놀림으로.",
            "fail": "바늘구멍이 찢어져 가죽 한 장을 버렸다."},
    "떼배": {"need": {"장작": 3, "끈": 3}, "time": 8.0, "stage": 2,
           "hint": "통나무를 나란히 묶으면 뜬다. 회사 래프팅 워크숍에서 뗏목을 탔었지.",
           "fail": "물에 띄우자마자 끈이 풀려 흩어졌다."},
    "움막": {"need": {"나뭇가지": 8, "마른풀": 6, "끈": 2}, "time": 10.0, "stage": 2, "place": True,
           "hint": "가지를 원뿔로 세우고 풀로 덮으면 바람이 막힌다. 캠핑 때 친 텐트처럼.",
           "fail": "다 세웠는데 한쪽이 무너졌다."},
    "창고": {"need": {"나뭇가지": 6, "돌": 4, "끈": 2}, "time": 8.0, "stage": 2, "place": True,
           "hint": "물건을 땅에서 띄워 쌓아 두는 곳. 물류센터 선반을 떠올려 보자.",
           "fail": "돌 받침이 기울어 다시 쌓아야 한다."},
}
JOB_MEMORIES = {
    "회사원": ["떼배", "창고"],
    "간호사": ["가죽옷", "움막"],
    "요리사": ["토기", "창고"],
    "체육교사": ["활", "움막"],
    "공대생": ["활", "토기"],
}
for _name, _inv in INVENTIONS.items():
    RECIPES[_name] = dict(_inv, invent=True)
RECIPES.update({
    "화살": {"need": {"나뭇가지": 1, "돌날": 1}, "time": 3.0, "yield": 3, "after": "활",
           "hint": "곧은 가지 끝에 날을 단다. 한 번에 세 개."},
    "구운 고기": {"need": {"생고기": 1}, "time": 3.0, "fire": True, "hint": "불 곁에서 고기를 굽는다."},
    "고기 국": {"need": {"생고기": 1, "열매": 1}, "tools": ["토기"], "time": 5.0, "fire": True, "after": "토기",
             "hint": "토기에 고기와 열매를 넣고 끓인다."},
    "마을 깃발": {"need": {"나뭇가지": 3, "끈": 1, "가죽": 1}, "time": 4.0, "place": True,
              "hint": "여기가 우리 땅이라는 표시. 꽂는 사람이 마을을 세운다."},
})

ANIMALS = {"rabbit": {"hp": 1, "speed": 7.0, "notice_walk": 3.5, "notice_run": 12, "meat": 1, "hide": 1, "pop": 30,
                      "name": "토끼"},
           "deer": {"hp": 2, "speed": 8.0, "notice_walk": 6.0, "notice_run": 20, "meat": 3, "hide": 2, "pop": 12,
                    "name": "사슴"}}
SEASONS = ["봄", "여름", "가을", "겨울"]
SEASON_DAYS = int(os.environ.get("SEONSA_SEASON_DAYS", "6"))
VILLAGE_R = 60.0
SHELTER_R = 2.6
SAVE_EVERY = 30.0


class Animal:
    def __init__(self, id, kind, x, y):
        self.id, self.kind, self.x, self.y = id, kind, x, y
        self.hp = ANIMALS[kind]["hp"]
        self.facing = 0.0
        self.flee_until = 0.0
        self.flee_dir = 0.0
        self.wander = None
        self.rest_until = 0.0


class Struct:
    def __init__(self, id, kind, x, y, owner):
        self.id, self.kind, self.x, self.y, self.owner = id, kind, x, y, owner
        self.inv = {}
        self.village = None
        self.name = None


class Phase2Mixin:
    # ── 초기화 ──
    def _p2_init(self):
        self.animals = {}
        self.structs = {}
        self.villages = {}
        self.inventions = []       # 이 땅의 발명 기록
        self.lives = []            # 죽은 사람들의 기록
        self.weather = "clear"
        self.weather_until = self.t + 600
        self.flood = 0.0
        self.season_idx = -1
        self.structs_changed = True
        self._animal_acc = 0.0
        self._weather_acc = 0.0
        self._save_acc = 0.0
        self.save_path = None
        rng = random.Random(self.seed + 7)
        # 강가 진흙
        for _ in range(140):
            y = rng.uniform(60, H - 60)
            side = rng.choice((-1, 1))
            x = river_x(y) + side * (river_w(y) / 2 + rng.uniform(0.5, 4))
            if self.cell(x, y) in (GRAVEL, MEADOW, FOREST) and not in_wreck(x, y):
                self._add_res("clay", x, y)
        for kind, a in ANIMALS.items():
            for _ in range(a["pop"]):
                self._spawn_animal(kind, rng)

    @property
    def season(self):
        return SEASONS[((self.day_no - 1) // SEASON_DAYS + 1) % 4]   # 여름에 시작

    def memories_for(self, p):
        return JOB_MEMORIES.get(p.job, [])

    def learn_memories(self, p):
        p.knows = set(JOB_MEMORIES.get(p.job, []))
        p.mastered = set()
        p.fails = {}
        p.village = None

    # 홍수 때 물에 잠기는가
    def flooded(self, x, y):
        return self.flood > 0 and abs(x - river_x(y)) < river_w(y) / 2 + self.flood

    # ── 동물 ──
    def _spawn_animal(self, kind, rng=None, far_from_people=False):
        rng = rng or self.rng
        for _ in range(60):
            x, y = rng.uniform(60, W - 60), rng.uniform(60, H - 60)
            c = self.cell(x, y)
            if kind == "rabbit" and c != MEADOW:
                continue
            if kind == "deer" and c not in (MEADOW, FOREST):
                continue
            if far_from_people and any(dist(x, y, p.x, p.y) < 80 for p in self.people.values() if p.present):
                continue
            a = Animal(self.nid(), kind, x, y)
            self.animals[a.id] = a
            return a
        return None

    def _step_animals(self, dt):
        t = self.t
        for a in list(self.animals.values()):
            spec = ANIMALS[a.kind]
            threat = None
            for p in self.people.values():
                if not p.active:
                    continue
                d = dist(p.x, p.y, a.x, a.y)
                running = p.run and abs(p.mx) + abs(p.my) > 0
                r = spec["notice_run"] if running else spec["notice_walk"]
                if d < r:
                    threat = p
                    break
            if threat is None:
                for tg in self.tigers.values():
                    if dist(tg.x, tg.y, a.x, a.y) < 25:
                        threat = tg
                        break
            if threat is not None:
                a.flee_until = t + 3.0
                a.flee_dir = math.atan2(a.y - threat.y, a.x - threat.x) + self.rng.uniform(-0.5, 0.5)
            if t < a.flee_until:
                speed = spec["speed"]
                ang = a.flee_dir
            else:
                if t < a.rest_until:
                    continue
                if not a.wander or dist(a.x, a.y, *a.wander) < 1.5:
                    a.wander = (clamp(a.x + self.rng.uniform(-30, 30), 40, W - 40),
                                clamp(a.y + self.rng.uniform(-30, 30), 40, H - 40))
                    a.rest_until = t + self.rng.uniform(2, 8)
                    continue
                ang = math.atan2(a.wander[1] - a.y, a.wander[0] - a.x)
                speed = 1.3
            nx, ny = a.x + math.cos(ang) * speed * dt, a.y + math.sin(ang) * speed * dt
            if self.cell(nx, ny) in (CLIFF, WATER):
                a.flee_dir += 1.2
                a.wander = None
                continue
            a.x, a.y, a.facing = nx, ny, ang
        self._animal_acc += dt
        if self._animal_acc > 30:
            self._animal_acc = 0
            for kind, spec in ANIMALS.items():
                n = sum(1 for a in self.animals.values() if a.kind == kind)
                if n < spec["pop"]:
                    self._spawn_animal(kind, far_from_people=True)

    def _hit_animal(self, p, a, dmg):
        a.hp -= dmg
        a.flee_until = self.t + 4
        a.flee_dir = math.atan2(a.y - p.y, a.x - p.x)
        if a.hp > 0:
            p.say(f"{ANIMALS[a.kind]['name']}이(가) 다쳐서 달아난다!", "warn")
            return
        spec = ANIMALS[a.kind]
        del self.animals[a.id]
        g = Grave.__new__(Grave)
        g.id, g.x, g.y = self.nid(), a.x, a.y
        g.name, g.job, g.lived, g.cause = None, None, 0, "drop"
        g.inv = {"생고기": spec["meat"], "가죽": spec["hide"]}
        self.graves[g.id] = g
        self.graves_changed = True
        p.say(f"{spec['name']}을(를) 잡았다! 고기와 가죽을 챙기자.", "good")
        p.hunts = getattr(p, "hunts", 0) + 1
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {spec['name']}을(를) 잡았다.", p.x, p.y)

    def _shoot(self, p):
        if not p.has("활"):
            return p.say("활이 없다.")
        if not p.has("화살"):
            return p.say("화살이 없다.")
        if p.action:
            return
        best, bd = None, 20.0
        for a in self.animals.values():
            d = dist(a.x, a.y, p.x, p.y)
            if d < bd:
                best, bd = a, d
        for tg in self.tigers.values():
            d = dist(tg.x, tg.y, p.x, p.y)
            if d < bd:
                best, bd = tg, d
        p.take("화살")
        p.action = {"kind": "swing", "end": self.t + 0.8, "dur": 0.8, "x": p.x, "y": p.y}
        if best is None:
            return p.say("쏠 만한 게 보이지 않는다. 화살 하나를 잃었다.")
        p.facing = math.atan2(best.y - p.y, best.x - p.x)
        self.broadcast("", "fx", p.x, p.y, 60, fx="arrow", x=p.x, y=p.y, x3=best.x, y3=best.y)
        chance = 0.85 - bd / 40
        if self.rng.random() > chance:
            if isinstance(best, Animal):
                best.flee_until = self.t + 3
                best.flee_dir = math.atan2(best.y - p.y, best.x - p.x)
            return p.say("빗나갔다!", "warn")
        if isinstance(best, Animal):
            self._hit_animal(p, best, 2)
        else:
            best.hp -= 1.5
            if best.hp <= 0:
                self._kill_tiger(p, best)
            else:
                self._tiger_flee(best, p, 8)
                p.say("화살이 호랑이에게 꽂혔다!", "good")

    def _kill_tiger(self, p, tg):
        self.tigers.pop(tg.id, None)
        p.kills += 1
        p.add("호랑이 가죽")
        self.broadcast(f"{p.name}이(가) 호랑이를 쓰러뜨렸다!", "legend")
        for o in self.people.values():
            o.known.add(p.id)

    # ── 싸움 ──
    def _attack_person(self, p, weapon, reach):
        best, bd = None, reach
        for o in self.people.values():
            if o is p or not o.active:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        if not best:
            return False
        dmg = {"돌창": 22.0, "돌도끼": 18.0}.get(weapon, 6.0)
        p.stamina = max(0.0, p.stamina - 15)
        best.hp -= dmg
        best.action = None
        best.out.append({"k": "alarm", "m": f"{self.label_for(best, p)}이(가) 당신을 {'때렸다' if not weapon else weapon + '(으)로 쳤다'}!",
                         "who": p.id, "snd": "hit"})
        p.say(f"{self.label_for(p, best)}을(를) {'때렸다' if not weapon else '쳤다'}.", "warn")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {self.label_for(o, best)}을(를) {'때렸다' if not weapon else weapon + '(으)로 쳤다'}!",
                     p.x, p.y, exclude=(best.id,))
        if best.bot:
            best.bot.on_attacked(p)
        for o in self.people.values():
            if o.bot and o is not best and o is not p and dist(o.x, o.y, p.x, p.y) < 15:
                o.bot.on_saw_attack(p, best)
        if best.hp <= 0:
            self._down(best, f"{p.name}의 공격")
        return True

    # ── 발명 ──
    def knows(self, p, name):
        rec = RECIPES.get(name)
        if not rec:
            return False
        if rec.get("invent"):
            return name in p.knows
        if rec.get("after"):
            return rec["after"] in p.knows or p.has(rec["after"])
        return True

    def invent_roll(self, p, name):
        """시제품: 아직 손에 익지 않았으면 실패할 수 있다. True=성공"""
        if name in p.mastered:
            return True
        fails = p.fails.get(name, 0)
        chance = min(1.0, 0.4 + 0.2 * fails + (0.15 if name in JOB_MEMORIES.get(p.job, []) else 0))
        if self.rng.random() < chance:
            p.mastered.add(name)
            return True
        p.fails[name] = fails + 1
        return False

    def record_invention(self, p, name):
        if any(i["name"] == name for i in self.inventions):
            return
        season = self.season
        self.inventions.append({"name": name, "by": p.name, "job": p.job, "day": self.day_no, "season": season,
                                "t": self.t})
        self.broadcast(f"{p.name}({p.job})이(가) 이 땅에서 처음으로 {name}을(를) 만들었다! "
                       f"\"{name}, {self.day_no}일째 {season}, {p.name} 발명\"", "legend")

    def _teach(self, p, pid, name):
        o = self._person_near(p, pid, 3.5)
        if not o or name not in getattr(p, "mastered", set()):
            return p.say("내가 손에 익힌 것만 가르칠 수 있다.")
        if name in o.knows:
            return p.say("이미 아는 사람이다.")
        self._set_action(p, "teach", 4.0, {"id": pid, "r": name})

    def _finish_teach(self, p, a):
        o = self._person_near(p, a["id"], 4.0)
        if not o:
            return
        o.knows.add(a["r"])
        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) {a['r']} 만드는 법을 가르쳐 줬다."})
        p.say(f"{a['r']} 만드는 법을 가르쳤다.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}에게 {a['r']} 만드는 법을 가르쳤다.",
                     p.x, p.y, exclude=(o.id,))
        if o.bot:
            o.bot.on_gift(p, a["r"])

    def _witness_craft(self, p, name):
        """만드는 걸 본 사람은 방법을 익힌다"""
        for o in self.people.values():
            if o is p or not o.active or name in o.knows:
                continue
            if dist(o.x, o.y, p.x, p.y) < 8 and self.lit_by(p.x, p.y):
                o.knows.add(name)
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) {name} 만드는 걸 지켜봤다. 어떻게 하는지 알 것 같다."})

    # ── 건물·마을 ──
    def _place_struct(self, p, kind, name=None):
        ang = p.facing
        x, y = p.x + math.cos(ang) * 2.0, p.y + math.sin(ang) * 2.0
        s = Struct(self.nid(), kind, x, y, p.id)
        s.village = self.village_at(x, y)
        if kind == "마을 깃발":
            v = {"id": s.id, "name": (name or f"{p.name}네 마을")[:12], "founder": p.id, "founder_name": p.name,
                 "members": {p.id}, "banned": set(), "x": x, "y": y, "day": self.day_no}
            self.villages[s.id] = v
            s.village = s.id
            s.name = v["name"]
            p.village = s.id
            self.broadcast(f"{p.name}이(가) 깃발을 꽂고 '{v['name']}'을(를) 세웠다.", "legend")
        self.structs[s.id] = s
        self.structs_changed = True
        return s

    def village_at(self, x, y):
        for v in self.villages.values():
            if dist(x, y, v["x"], v["y"]) < VILLAGE_R:
                return v["id"]
        return None

    def check_place(self, p, name):
        c = self.cell(p.x, p.y)
        if c in (WATER, CLIFF) or self.flooded(p.x, p.y):
            return "물가나 절벽에는 지을 수 없다."
        if in_wreck(p.x, p.y):
            return "열차 칸 안에는 지을 수 없다."
        for s in self.structs.values():
            if dist(s.x, s.y, p.x, p.y) < 4:
                return "가까이에 이미 지은 것이 있다."
        if name == "마을 깃발":
            for v in self.villages.values():
                if dist(v["x"], v["y"], p.x, p.y) < 120:
                    return f"가까이에 이미 '{v['name']}'이(가) 있다. 그 마을에 들어가거나 더 멀리 가자."
            if getattr(p, "village", None):
                return "이미 마을 사람이다."
        return None

    def in_shelter(self, x, y):
        for s in self.structs.values():
            if s.kind == "움막" and dist(x, y, s.x, s.y) < SHELTER_R:
                return s
        return None

    def may_use(self, p, s):
        if s.owner == p.id:
            return True
        v = self.villages.get(s.village) if s.village else None
        if v:
            if p.id in v["banned"]:
                return False
            return p.id in v["members"]
        return s.kind != "창고"

    def _struct_near(self, p, sid, rng=3.2):
        s = self.structs.get(sid)
        if not s or dist(p.x, p.y, s.x, s.y) > rng:
            return None
        return s

    def _store_put(self, p, sid, item, n):
        s = self._struct_near(p, sid)
        if not s or s.kind != "창고" or not p.has(item):
            return
        if not self.may_use(p, s):
            return p.say("잠겨 있다. 이 마을 사람만 열 수 있다.", "warn")
        n = max(1, min(n, p.inv.get(item, 0), 60 - sum(s.inv.values())))
        if n <= 0:
            return p.say("창고가 가득 찼다.")
        p.take(item, n)
        s.inv[item] = s.inv.get(item, 0) + n
        self.structs_changed = True
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 창고에 {item} {n}개를 넣었다.", s.x, s.y)

    def _store_take(self, p, sid, item, n):
        s = self._struct_near(p, sid)
        if not s or s.kind != "창고" or s.inv.get(item, 0) <= 0:
            return
        if not self.may_use(p, s):
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 잠긴 창고를 열려고 했다.", s.x, s.y)
            if p.bot:
                p.bot.on_locked()
            return p.say("잠겨 있다. 이 마을 사람만 열 수 있다.", "warn")
        n = max(1, min(n, s.inv[item], INV_LIMIT - p.count()))
        if n <= 0:
            return p.say("더 들 수 없다.")
        s.inv[item] -= n
        if s.inv[item] <= 0:
            del s.inv[item]
        p.add(item, n)
        self.structs_changed = True
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 창고에서 {item} {n}개를 꺼냈다.", s.x, s.y)

    def _village_invite(self, p, pid):
        v = self.villages.get(getattr(p, "village", None))
        o = self._person_near(p, pid, 4.0)
        if not v or not o:
            return p.say("마을 사람만 다른 사람을 받아들일 수 있다.")
        if o.id in v["banned"] and p.id != v["founder"]:
            return p.say("쫓겨난 사람은 마을을 세운 사람만 다시 받아들일 수 있다.")
        if getattr(o, "village", None) == v["id"]:
            return p.say("이미 우리 마을 사람이다.")
        v["banned"].discard(o.id)
        v["members"].add(o.id)
        o.village = v["id"]
        o.known.add(p.id)
        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 당신을 '{v['name']}' 사람으로 받아들였다. 마을 창고를 쓸 수 있다."})
        p.say(f"{self.label_for(p, o)}을(를) 마을 사람으로 받아들였다.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}을(를) '{v['name']}'에 받아들였다.",
                     p.x, p.y, exclude=(o.id,))
        self.structs_changed = True
        if o.bot:
            o.bot.on_gift(p, "마을")

    def _village_kick(self, p, pid):
        v = self.villages.get(getattr(p, "village", None))
        o = self.people.get(pid)
        if not v or not o or p.id != v["founder"]:
            return p.say("마을을 세운 사람만 쫓아낼 수 있다.")
        if o.id == p.id:
            return
        v["members"].discard(o.id)
        v["banned"].add(o.id)
        if getattr(o, "village", None) == v["id"]:
            o.village = None
        o.out.append({"k": "alarm", "m": f"'{v['name']}'에서 쫓겨났다. 마을 창고와 움막을 쓸 수 없다."})
        self.broadcast(f"{o.name}이(가) '{v['name']}'에서 쫓겨났다.", "world", v["x"], v["y"], 150)
        self.structs_changed = True
        if o.bot:
            o.bot.on_kicked(p)

    # ── 날씨·계절 ──
    def _step_weather(self, dt):
        s = self.season
        if s != getattr(self, "_last_season", None):
            if getattr(self, "_last_season", None) is not None:
                self.broadcast(f"계절이 바뀌었다: {s}.", "season", snd="dawn")
            self._last_season = s
        if self.t >= self.weather_until:
            w = self.weather
            if w == "clear":
                if self.rng.random() < 0.45:
                    self.weather, self.weather_until = "cloudy", self.t + self.rng.uniform(300, 600)
                    self.broadcast("하늘이 낮게 깔리고 바람 냄새가 바뀌었다. 곧 " + ("눈이" if s == "겨울" else "비가") + " 올 것 같다.",
                                   "weather")
                else:
                    self.weather_until = self.t + self.rng.uniform(600, 1500)
            elif w == "cloudy":
                storm = s != "겨울" and self.rng.random() < 0.35
                self.weather = "storm" if storm else "rain"
                self.weather_until = self.t + self.rng.uniform(360, 720)
                if s == "겨울":
                    self.broadcast("눈이 내리기 시작했다. 몸이 빨리 식는다.", "weather")
                elif storm:
                    self.broadcast("폭우가 쏟아진다! 강물이 불어나기 시작했다. 강가에서 멀어져라!", "danger", snd="roar")
                else:
                    self.broadcast("비가 내리기 시작했다. 지붕 없는 불은 빨리 꺼진다.", "weather")
            else:
                self.weather, self.weather_until = "clear", self.t + self.rng.uniform(900, 2400)
                self.broadcast("비가 그쳤다.", "weather")
        target = 11.0 if self.weather == "storm" else 0.0
        if self.flood < target:
            self.flood = min(target, self.flood + 0.05 * dt)
        elif self.flood > target:
            self.flood = max(0.0, self.flood - 0.03 * dt)
        if self.flood > 0.5:
            self._flood_damage()

    def _flood_damage(self):
        for f in list(self.fires.values()):
            if self.flooded(f.x, f.y):
                del self.fires[f.id]
                self.broadcast("불어난 강물이 모닥불을 쓸어 갔다!", "danger", f.x, f.y, 120)
        for s in list(self.structs.values()):
            if self.flooded(s.x, s.y):
                del self.structs[s.id]
                if s.kind == "마을 깃발":
                    v = self.villages.pop(s.id, None)
                    if v:
                        for p in self.people.values():
                            if getattr(p, "village", None) == v["id"]:
                                p.village = None
                self.structs_changed = True
                self.broadcast(f"강물이 {s.kind}을(를) 쓸어 갔다!", "danger", s.x, s.y, 150)
        for g in list(self.graves.values()):
            if self.flooded(g.x, g.y) and g.cause == "drop":
                del self.graves[g.id]
                self.graves_changed = True

    def weather_cold(self, p):
        """날씨·계절·옷·움막에 따른 추위 배율"""
        k = 1.0
        s = self.season
        if s == "겨울":
            k *= 1.8
        elif s == "여름":
            k *= 0.7
        wet = self.weather in ("rain", "storm") and not self.in_shelter(p.x, p.y) and not in_wreck(p.x, p.y)
        if wet:
            k *= 1.6
        if p.has("가죽옷"):
            k *= 0.45
        if self.in_shelter(p.x, p.y):
            k *= 0.35
        return k

    def fire_burn_rate(self, f):
        k = 1.3 if self.is_night else 1.0
        if self.weather == "rain" and not self.in_shelter(f.x, f.y):
            k *= 1.6
        elif self.weather == "storm" and not self.in_shelter(f.x, f.y):
            k *= 2.5
        return k

    # ── 기록 ──
    def record_life(self, p, cause):
        self.lives.append({"name": p.name, "job": p.job, "lived": round(self.t - p.born), "cause": cause,
                           "nights": p.nights, "day": self.day_no, "bot": p.bot is not None})
        self.lives.sort(key=lambda e: -e["lived"])
        del self.lives[30:]

    def records(self):
        alive = sorted(([p.name, p.job, round(self.t - p.born), p.nights, p.bot is not None]
                        for p in self.people.values() if p.alive and not p.waiting_train),
                       key=lambda e: -e[2])
        return {"alive": alive[:10], "dead": self.lives[:10], "inventions": self.inventions,
                "villages": [[v["name"], v["founder_name"], len(v["members"]), v["day"]] for v in self.villages.values()]}

    # ── 명령 ──
    P2_COMMANDS = {"shoot", "teach", "store_put", "store_take", "invite", "kick", "records"}

    def _p2_command(self, p, msg):
        t = msg.get("t")
        if t == "records":
            p.out.append({"k": "records", "data": self.records()})
            return
        if not p.active:
            return
        if t == "shoot":
            return self._shoot(p)
        if t == "teach":
            return self._teach(p, msg.get("id"), msg.get("r"))
        if t == "store_put":
            return self._store_put(p, msg.get("id"), msg.get("item"), int(msg.get("n", 1) or 1))
        if t == "store_take":
            return self._store_take(p, msg.get("id"), msg.get("item"), int(msg.get("n", 1) or 1))
        if t == "invite":
            return self._village_invite(p, msg.get("id"))
        if t == "kick":
            return self._village_kick(p, msg.get("id"))

    def _p2_step(self, dt):
        self._step_animals(dt)
        self._step_weather(dt)
        # 홍수 물살
        if self.flood > 0.5:
            for p in self.people.values():
                if p.active and self.flooded(p.x, p.y) and not p.has("떼배"):
                    p.y = clamp(p.y + 1.6 * dt, 40, H - 40)
                    p.hp -= 0.6 * dt
                    p.cause = "홍수"
                    if self.rng.random() < dt * 0.3:
                        p.say("물살에 휩쓸리고 있다! 강에서 멀리 벗어나라!", "danger")
        self._save_acc += dt
        if self.save_path and self._save_acc >= SAVE_EVERY:
            self._save_acc = 0.0
            self.save()

    # ── 저장 ──
    PERSON_FIELDS = ("id", "name", "job", "token", "clothes", "color", "x", "y", "facing", "hp", "hunger", "warmth",
                     "stamina", "inv", "torch", "phone_batt", "lighter", "whistle", "alive", "downed", "downed_left",
                     "born", "nights", "kills", "cause", "waiting_train", "lives", "hunts", "village")

    def to_dict(self):
        people = []
        for p in self.people.values():
            d = {k: getattr(p, k, None) for k in self.PERSON_FIELDS}
            d["known"] = sorted(p.known)
            d["knows"] = sorted(getattr(p, "knows", ()))
            d["mastered"] = sorted(getattr(p, "mastered", ()))
            d["fails"] = getattr(p, "fails", {})
            d["bot_role"] = p.bot.role if p.bot else None
            people.append(d)
        return {
            "version": 2, "seed": self.seed, "t": self.t, "next_id": self.next_id,
            "next_train": self.next_train, "train_count": self.train_count, "night_index": self.night_index,
            "was_night": self.was_night, "used_names": sorted(self.used_names),
            "res": {str(r.id): [r.amt, r.regrow_at] for r in self.res.values() if r.amt != r.max or r.regrow_at},
            "fires": [[f.id, f.x, f.y, f.fuel, f.lit, f.pile, f.builder] for f in self.fires.values()],
            "graves": [[g.id, g.x, g.y, g.name, g.job, g.lived, g.cause, g.inv] for g in self.graves.values()],
            "people": people,
            "animals": [[a.id, a.kind, a.x, a.y, a.hp] for a in self.animals.values()],
            "structs": [[s.id, s.kind, s.x, s.y, s.owner, s.inv, s.village, s.name] for s in self.structs.values()],
            "villages": [dict(v, members=sorted(v["members"]), banned=sorted(v["banned"])) for v in self.villages.values()],
            "inventions": self.inventions, "lives": self.lives,
            "weather": self.weather, "weather_until": self.weather_until, "flood": self.flood,
        }

    def save(self, path=None):
        path = Path(path or self.save_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.to_dict(), ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)

    def load(self, path):
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        if d.get("seed") != self.seed:
            raise ValueError("다른 지형의 저장 파일")
        self.t, self.next_id = d["t"], d["next_id"]
        self.next_train, self.train_count = d["next_train"], d["train_count"]
        self.night_index, self.was_night = d["night_index"], d["was_night"]
        self.used_names = set(d["used_names"])
        for rid, (amt, at) in d["res"].items():
            r = self.res.get(int(rid))
            if r:
                r.amt, r.regrow_at = amt, at
        self.fires = {}
        for fid, x, y, fuel, lit, pile, builder in d["fires"]:
            f = Fire(fid, x, y, builder)
            f.fuel, f.lit, f.pile = fuel, lit, pile
            self.fires[fid] = f
        self.graves = {}
        for gid, x, y, name, job, lived, cause, inv in d["graves"]:
            g = Grave.__new__(Grave)
            g.id, g.x, g.y, g.name, g.job, g.lived, g.cause, g.inv = gid, x, y, name, job, lived, cause, inv
            self.graves[gid] = g
        self.people = {}
        for pd in d["people"]:
            p = Person(pd["id"], pd["name"], pd["job"], pd["born"], pd["token"])
            for k in self.PERSON_FIELDS:
                if pd.get(k) is not None:
                    setattr(p, k, pd[k])
            p.known = set(pd["known"])
            p.knows, p.mastered, p.fails = set(pd["knows"]), set(pd["mastered"]), pd["fails"]
            p.bot_role = pd.get("bot_role")
            p.connected = False
            p.action = None
            p.mx = p.my = 0.0
            p.phone_on = False
            self.people[p.id] = p
        self.animals = {}
        for aid, kind, x, y, hp in d["animals"]:
            a = Animal(aid, kind, x, y)
            a.hp = hp
            self.animals[aid] = a
        self.structs = {}
        for sid, kind, x, y, owner, inv, village, name in d["structs"]:
            s = Struct(sid, kind, x, y, owner)
            s.inv, s.village, s.name = inv, village, name
            self.structs[sid] = s
        self.villages = {}
        for v in d["villages"]:
            v["members"], v["banned"] = set(v["members"]), set(v["banned"])
            self.villages[v["id"]] = v
        self.inventions, self.lives = d["inventions"], d["lives"]
        self.weather, self.weather_until, self.flood = d["weather"], d["weather_until"], d["flood"]
        self.tigers = {}
        if self.is_night:   # 밤 도중에 켜면 호랑이도 다시 깬다
            self.was_night = False
        self.graves_changed = self.structs_changed = True

    # ── 화면 ──
    def p2_snapshot(self, viewer, s):
        vx, vy = (viewer.x, viewer.y) if viewer is not None else (None, None)
        s["an"] = [[a.id, a.kind, round(a.x, 2), round(a.y, 2), round(a.facing, 2)] for a in self.animals.values()
                   if vx is None or (abs(a.x - vx) < 90 and abs(a.y - vy) < 90)]
        s["wx"] = {"w": self.weather, "flood": round(self.flood, 2), "season": self.season}
        if viewer is not None and "me" in s:
            s["me"]["knows"] = sorted(getattr(viewer, "knows", ()))
            s["me"]["mastered"] = sorted(getattr(viewer, "mastered", ()))
            s["me"]["village"] = getattr(viewer, "village", None)
            s["me"]["shelter"] = bool(self.in_shelter(viewer.x, viewer.y))

    def structs_list(self):
        return [[s.id, s.kind, round(s.x, 1), round(s.y, 1), s.owner, s.inv, s.village, s.name]
                for s in self.structs.values()]

    def villages_list(self):
        return [[v["id"], v["name"], round(v["x"], 1), round(v["y"], 1), v["founder"], sorted(v["members"]),
                 sorted(v["banned"]), v["founder_name"]] for v in self.villages.values()]
