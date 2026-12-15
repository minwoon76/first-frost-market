"""개 (열한째 장 "곁을 지키는 개").

- 봄·여름·가을 숲에는 어미를 잃은 늑대 강아지가 돌아다닌다 (겨울엔 굴에 숨어 새로 나오지 않는다).
  겁이 많아 뛰어오는 사람은 피하지만, 먹이를 들고 천천히 다가가면 킁킁대며 온다.
- 먹이를 건넬 때마다 믿음이 오른다. 한 번 먹은 강아지는 한동안 배가 불러 받지 않는다 (dog.feed_gap).
  믿음이 가득 차면 그 사람의 개가 되어 따라다닌다. 한 사람에 개 한 마리.
- 개도 배가 고프다. 하루(dog.hungry_secs)가 지나도록 굶기면 낑낑대고 제구실을 못 하며,
  그 두 배를 넘기면 숲으로 떠난다.
- 배부른 개는:
  · 밤에 호랑이가 가까이 오면 짖어 주인에게 알린다 (주인이 잠들었으면 깨운다).
  · 주인을 노리는 호랑이에게 사납게 짖으며 달려들어 물러나게 할 때가 있다 (dog.scare_rate).
  · 낮에 주인 곁에서 토끼를 보면 쫓아가 물어 온다 (dog.hunt_chance).
- "기다려"라고 하면 그 자리를 지킨다 (집 곁에 두면 집을 지킨다). "따라와"로 다시 따라온다.
개는 self.dogs 에 Dog 로 둔다 (짐승 사냥감 목록과 섞이지 않게).
"""
import math

from ..config import B, ANIMALS
from ..entities import Grave
from ..terrain import W, H, WATER, CLIFF, FOREST, MEADOW, dist, clamp, in_wreck

DOG_FOOD = {"뼈": 14, "생고기": 22, "물고기": 22, "구운 고기": 30, "구운 물고기": 30, "육포": 20}


class Dog:
    def __init__(self, id, x, y):
        self.id, self.x, self.y = id, x, y
        self.owner = None
        self.trust = 0.0
        self.fed_at = 0.0          # 마지막으로 먹은 때 (길든 개의 배고픔)
        self.full_until = 0.0      # 이때까지는 배가 불러 먹이를 안 받는다
        self.facing = 0.0
        self.stay = None           # (x, y): 기다려 자리
        self.wander = None
        self.rest_until = 0.0
        self.flee_until = 0.0
        self.flee_dir = 0.0
        self.chase = None          # 쫓는 토끼 id
        self.chase_until = 0.0
        self.bark_until = 0.0      # 짖는 모습 (화면)
        self.bark_cool = 0.0
        self.name = None

    def to_list(self):
        return [self.id, self.x, self.y, self.owner, round(self.trust, 1), self.fed_at, self.full_until,
                list(self.stay) if self.stay else None, self.name]

    @classmethod
    def from_list(cls, d):
        g = cls(d[0], d[1], d[2])
        g.owner, g.trust, g.fed_at, g.full_until = d[3], d[4], d[5], d[6]
        g.stay = tuple(d[7]) if d[7] else None
        g.name = d[8] if len(d) > 8 else None
        return g


class DogSystem:
    COMMANDS = {
        "dog_feed": ("_cmd_dog_feed", True),
        "dog_stay": ("_cmd_dog_stay", True),
    }

    def init_dogs(self):
        self.dogs = {}
        self._dog_acc = 0.0
        self._dog_spawn_acc = 0.0
        for _ in range(int(B["dog.wild_pop"])):
            self._spawn_pup()

    # ── 찾기 ──
    def dog_of(self, p):
        return next((g for g in self.dogs.values() if g.owner == p.id), None)

    def dog_hungry(self, g):
        return g.owner is not None and self.t - g.fed_at > B["dog.hungry_secs"]

    def _spawn_pup(self):
        for _ in range(80):
            x, y = self.rng.uniform(80, W - 80), self.rng.uniform(80, H - 80)
            if self.cell(x, y) != FOREST or in_wreck(x, y):
                continue
            if any(dist(x, y, p.x, p.y) < 60 for p in self.people.values() if p.present):
                continue
            g = Dog(self.nid(), x, y)
            self.dogs[g.id] = g
            return g
        return None

    # ── 먹이 주기: 믿음이 쌓이면 내 개가 된다 ──
    def _cmd_dog_feed(self, p, msg):
        g = self.dogs.get(msg.get("id"))
        item = msg.get("item")
        if not g or dist(p.x, p.y, g.x, g.y) > 3.2:
            return p.say("너무 멀다. 천천히 다가가자.")
        if g.owner not in (None, p.id):
            return p.say("남의 개다. 주인이 아닌 사람에게선 먹이를 받지 않는다.")
        if item not in DOG_FOOD or not p.has(item):
            return p.say("개가 먹을 만한 것(뼈, 고기, 물고기)이 없다.")
        if self.t < g.full_until:
            return p.say("배가 부른지 고개를 돌린다. 조금 있다가 다시 주자.")
        p.take(item)
        g.full_until = self.t + B["dog.feed_gap"]
        g.flee_until = 0
        if g.owner == p.id:
            g.fed_at = self.t
            p.dog_feeds = getattr(p, "dog_feeds", 0) + 1
            p.say(f"{self.dog_label(g)}이(가) {item}을(를) 허겁지겁 먹고 꼬리를 흔든다.", "good")
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 개에게 먹이를 주었다.", p.x, p.y)
            return True
        g.trust = min(100.0, g.trust + DOG_FOOD[item] * B["dog.trust_mult"])
        g.haunt = (p.x, p.y)   # 재미 시험 14: 믿음 84%까지 쌓은 강아지가 밤새 떠돌다 사라져 처음부터 → 먹여 준 곳 곁을 맴돈다
        if g.trust < 100:
            step = "킁킁 냄새를 맡더니 받아먹는다" if g.trust < 40 else "손을 핥는다" if g.trust < 75 else "꼬리를 흔들며 곁을 맴돈다"
            p.say(f"늑대 강아지가 {step}. (믿음 {int(g.trust)}%)", "good")
            return True
        if self.dog_of(p):
            g.trust = 99.0
            return p.say("강아지가 따르려 하지만, 이미 내 개가 있다.", "warn")
        g.owner, g.fed_at, g.stay = p.id, self.t, None
        g.name = g.name or self.rng.choice(B_NAMES)
        p.say(f"강아지가 내 곁에 바짝 붙어 앉았다. 이제 내 개다! 이름을 '{g.name}'(이)라 지어 주었다.", "good")
        self.broadcast(f"{p.name}이(가) 늑대 강아지를 길들였다.", "info", p.x, p.y, 60)
        return True

    def dog_label(self, g):
        return g.name or "개"

    def _cmd_dog_stay(self, p, msg):
        g = self.dog_of(p)
        if not g or dist(p.x, p.y, g.x, g.y) > 8:
            return p.say("내 개가 곁에 없다.")
        if msg.get("stay"):
            g.stay = (g.x, g.y)
            p.say(f"\"기다려.\" {self.dog_label(g)}이(가) 그 자리에 엎드린다. 이곳을 지킬 것이다.")
        else:
            g.stay = None
            p.say(f"\"따라와!\" {self.dog_label(g)}이(가) 꼬리를 흔들며 따라온다.")
        return True

    # ── 매 틱 ──
    def _step_dogs(self, dt):
        for g in list(self.dogs.values()):
            o = self.people.get(g.owner) if g.owner is not None else None
            if g.owner is not None and (o is None or not o.alive):
                g.owner, g.trust, g.stay = None, 50.0, None     # 주인을 잃은 개는 다시 들개가 된다
                o = None
            if o is not None:
                self._step_tame(g, o, dt)
            else:
                self._step_wild(g, dt)
        self._dog_acc += dt
        if self._dog_acc >= 1.0:
            step, self._dog_acc = self._dog_acc, 0.0
            self._dog_senses(step)
        self._dog_spawn_acc += dt
        if self._dog_spawn_acc > B["dog.respawn_every"]:
            self._dog_spawn_acc = 0.0
            wild = sum(1 for g in self.dogs.values() if g.owner is None)
            if self.season != "겨울" and wild < B["dog.wild_pop"]:
                self._spawn_pup()

    def _dog_move(self, g, tx, ty, speed, dt):
        dx, dy = tx - g.x, ty - g.y
        d = math.hypot(dx, dy)
        if d < 0.05:
            return d
        step = min(d, speed * dt)
        nx, ny = g.x + dx / d * step, g.y + dy / d * step
        c = self.cell(nx, ny)
        if c == CLIFF or (c == WATER and self.season != "겨울" and g.owner is None):
            g.wander = None
            g.flee_dir += 1.3
            return d
        g.x, g.y = clamp(nx, 5, W - 5), clamp(ny, 5, H - 5)
        g.facing = math.atan2(dy, dx)
        return d

    def _step_wild(self, g, dt):
        t = self.t
        lure = None
        for p in self.people.values():
            if not p.active:
                continue
            d = dist(p.x, p.y, g.x, g.y)
            if d > 14:
                continue
            running = p.run and abs(p.mx) + abs(p.my) > 0
            food = any(p.has(k) for k in DOG_FOOD)
            if running or (d < 4 and not food) or (p.action and p.action.get("kind") in ("gather",) and d < 3):
                g.flee_until = t + 3.0
                g.flee_dir = math.atan2(g.y - p.y, g.x - p.x) + self.rng.uniform(-0.4, 0.4)
                break
            if food and t >= g.full_until and math.hypot(p.mx, p.my) <= 0.7:
                lure = p
        if t < g.flee_until:
            self._dog_move(g, g.x + math.cos(g.flee_dir) * 10, g.y + math.sin(g.flee_dir) * 10, B["dog.run_speed"], dt)
            return
        if lure is not None:   # 먹이 냄새: 천천히 다가와 두 걸음 앞에서 멈춘다
            if dist(lure.x, lure.y, g.x, g.y) > 2.0:
                self._dog_move(g, lure.x, lure.y, 1.6, dt)
            return
        if t < g.rest_until:
            return
        if not g.wander or dist(g.x, g.y, *g.wander) < 1.2:
            hx, hy = getattr(g, "haunt", None) or (g.x, g.y)
            if getattr(g, "haunt", None) and g.trust >= B["dog.haunt_trust"]:
                r = B["dog.haunt_r"]
                g.wander = (clamp(hx + self.rng.uniform(-r, r), 40, W - 40), clamp(hy + self.rng.uniform(-r, r), 40, H - 40))
            else:
                g.wander = (clamp(g.x + self.rng.uniform(-18, 18), 40, W - 40), clamp(g.y + self.rng.uniform(-18, 18), 40, H - 40))
            g.rest_until = t + self.rng.uniform(3, 10)
            return
        self._dog_move(g, *g.wander, 1.4, dt)

    def _step_tame(self, g, o, dt):
        t = self.t
        if self.t - g.fed_at > B["dog.hungry_secs"] * 2:   # 너무 오래 굶었다: 숲으로 떠난다
            g.owner, g.trust, g.stay = None, 40.0, None
            if o.active:
                o.say(f"{self.dog_label(g)}이(가) 배고픔을 못 견디고 숲으로 떠났다... 개도 먹어야 산다.", "warn")
            return
        if g.chase is not None:
            a = self.animals.get(g.chase)
            if a is None or t > g.chase_until:
                g.chase = None
            else:
                if self._dog_move(g, a.x, a.y, B["dog.run_speed"] * 1.3, dt) < 1.0:
                    self._dog_catch(g, o, a)
                return
        if not o.active:
            return
        if g.stay:
            if dist(g.x, g.y, *g.stay) > 1.0:
                self._dog_move(g, *g.stay, B["dog.run_speed"], dt)
            return
        d = dist(g.x, g.y, o.x, o.y)
        if d > 60:   # 너무 멀어졌다 (열차·잠): 주인 곁으로 따라붙는다
            g.x, g.y = o.x - 1.5, o.y + 1.0
            return
        if d > 2.6:
            ang = math.atan2(g.y - o.y, g.x - o.x)
            self._dog_move(g, o.x + math.cos(ang) * 1.8, o.y + math.sin(ang) * 1.8,
                           B["dog.run_speed"] if d > 6 else B["person.walk_speed"] * 1.1, dt)

    def _dog_catch(self, g, o, a):
        spec = ANIMALS.get(a.kind, {})
        self.animals.pop(a.id, None)
        loot = {"생고기": spec.get("meat", 1), "가죽": spec.get("hide", 1)}
        if spec.get("bone"):
            loot["뼈"] = spec["bone"]
        gr = Grave.bundle(self.nid(), g.x, g.y, loot)
        self.graves[gr.id] = gr
        self.graves_changed = True
        g.chase = None
        o.dog_catches = getattr(o, "dog_catches", 0) + 1
        if o.active:
            o.say(f"{self.dog_label(g)}이(가) {spec.get('name', '짐승')}을(를) 물어 왔다! 꼬리가 바쁘다.", "good")

    # ── 개의 감각: 호랑이를 맡고 짖는다, 토끼를 보면 쫓는다 ──
    def _dog_senses(self, step):
        night = self.is_night
        for g in self.dogs.values():
            if g.owner is None:
                continue
            o = self.people.get(g.owner)
            if o is not None and night and o.alive:     # 개와 함께 난 밤을 센다 (해가 뜨면 하나)
                g.saw_night = True
            elif o is not None and getattr(g, "saw_night", False):
                g.saw_night = False
                o.dog_nights = getattr(o, "dog_nights", 0) + 1
            if o is None or self.dog_hungry(g):
                has_food = o is not None and any(o.inv.get(k) for k in DOG_FOOD)
                if o is not None and o.active and self.t >= getattr(o, "dog_whined", -1e9) + B["dog.say_gap"] * (3 if has_food else 10):   # 낑낑 알림은 3분에 한 번 (안내가 먹이를 주라고 한다). 줄 것이 없으면 10분에 한 번 (재미 시험 118: 5분에 13번)
                    o.dog_whined = self.t
                    o.say(f"{self.dog_label(g)}이(가) 낑낑댄다. 배가 고픈가 보다." + ("" if has_food else " 뼈·고기·물고기를 구해 주자."), "warn")
                continue
            tg = min(self.tigers.values(), key=lambda tg: dist(tg.x, tg.y, g.x, g.y), default=None)
            if tg is not None and tg.state not in ("home", "waking") and dist(tg.x, tg.y, g.x, g.y) < B["dog.bark_range"]:
                if self.t >= g.bark_cool:
                    g.bark_cool = self.t + 8
                    g.bark_until = self.t + 2.5
                    o.dog_barks = getattr(o, "dog_barks", 0) + 1
                    hunted = tg.target == o.id and tg.state not in ("prowl",)
                    # 재미 시험: r34 171일째 밤, 호랑이가 집 둘레를 맴도는 내내 8초마다 짖어 주인이 깼다 눕기를 밤새 되풀이 (알림 도배)
                    # → 깨우기는 dog.wake_gap 에 한 번, 호랑이가 주인을 노려 다가오면 언제든
                    wake = hunted or self.t >= getattr(o, "dog_woke", -1e9) + B["dog.wake_gap"]
                    if o.action and o.action.get("kind") == "sleep" and dist(o.x, o.y, g.x, g.y) < 30 and wake:
                        o.action = None
                        o.dog_woke = self.t
                        o.out.append({"k": "danger", "m": f"멍! 멍멍! {self.dog_label(g)}이(가) 어둠을 향해 짖는 소리에 잠이 깼다. 호랑이다!", "snd": "bark", "x": g.x, "y": g.y})
                    elif o.active and not (o.action and o.action.get("kind") == "sleep") and self.t >= getattr(o, "dog_warned", -1e9) + B["dog.say_gap"]:
                        o.dog_warned = self.t
                        o.out.append({"k": "warn", "m": f"{self.dog_label(g)}이(가) 털을 세우고 어둠을 향해 짖는다. 뭔가 온다!", "snd": "bark", "x": g.x, "y": g.y})
                    if self.t >= getattr(g, "bark_said", -1e9) + B["dog.say_gap"]:   # 곁 사람들에게 "개가 짖는다"도 dog.say_gap 에 한 번 (소리는 위 알림이 낸다)
                        g.bark_said = self.t
                        for q in self.people.values():   # 재미 시험: r34 431일째 밤새 1분마다 "어디선가 개가 사납게 짖는다" 13번 (주인·자는 사람에게도) → 깨어 있는 남에게, 사람마다 dog.hear_gap
                            if q is o or not q.alive or q.waiting_train or q.bot or dist(q.x, q.y, g.x, g.y) > 45 or (q.action and q.action.get("kind") == "sleep"):
                                continue
                            if self.t >= getattr(q, "_dog_heard", -1e9) + B["dog.hear_gap"]:
                                q._dog_heard = self.t
                                q.out.append({"k": "bark", "m": "어디선가 개가 사납게 짖는다.", "snd": "bark"})
                continue
            if night or g.stay or g.chase is not None or not o.active or dist(g.x, g.y, o.x, o.y) > 20:
                continue
            rb = min((a for a in self.animals.values() if a.kind == "rabbit"), key=lambda a: dist(a.x, a.y, g.x, g.y), default=None)
            if rb is not None and dist(rb.x, rb.y, g.x, g.y) < 12 and self.rng.random() < step * B["dog.hunt_chance"] * self.fle_k(g):
                g.chase, g.chase_until = rb.id, self.t + 8
                o.say(f"{self.dog_label(g)}이(가) 토끼를 보고 쏜살같이 달려간다!")

    def dog_scares_tiger(self, tg, target, dt):
        """호랑이가 노리는 사람 곁의 배부른 개가 달려들어 물러나게 할 때가 있다."""
        g = self.dog_of(target)
        if not g or self.dog_hungry(g) or dist(g.x, g.y, target.x, target.y) > 8:
            return False
        if self.rng.random() >= dt * B["dog.scare_rate"] * self.fle_k(g):   # 벼룩 (byeoruk.py)
            return False
        g.bark_until = self.t + 3
        self._tiger_flee(tg, target, 10)
        target.out.append({"k": "good", "m": f"{self.dog_label(g)}이(가) 이빨을 드러내고 호랑이에게 달려든다! 호랑이가 주춤하며 물러난다.", "snd": "bark"})
        self.broadcast("개가 호랑이를 향해 사납게 짖는다!", "bark", g.x, g.y, 45, snd="bark")
        target.dog_saves = getattr(target, "dog_saves", 0) + 1
        return True


B_NAMES = ("바둑이", "누렁이", "흰둥이", "복실이", "검둥이", "점박이", "해피", "초코", "콩이", "보리")
