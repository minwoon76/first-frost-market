"""독사 (백서른넷째 장 "독사").

- 봄·여름 낮에 풀·약초·덤불을 뜯다 보면 B["snake.chance"] 확률로 풀숲에서 **독사**가 스르륵 나온다 (gathering → snake_rustle).
  **지팡이**를 지니고 있으면 풀을 미리 두드려 뱀이 B["snake.stick"]배로만 나온다.
- 뱀은 B["snake.life"]초 동안 그 자리에 똬리를 튼다. 나온 뒤 B["snake.grace"]초가 지나서도 곁(B["snake.reach"]m)에 머물면 초마다 B["snake.strike"] 확률로 문다.
  물러서면(뒤로 몇 걸음) 물리지 않는다.
- 물리면 B["snake.hurt"]만큼 다치고 **뱀독**을 앓는다 (sickness.fall_ill, B["snake.venom"]초).
  뱀독은 체력이 초마다 B["snake.drain"]씩 빠지고(B["snake.hp_floor"] 아래로는 안 빠진다) 걸음이 B["snake.slow"]배.
  약탕을 마시거나 침을 맞으면 낫는다 (sickness.cure).
- 지팡이가 있으면 뱀 잡기(snake_catch{i}, B["snake.catch"]m 안): 갈래 끝으로 머리를 눌러 잡는다 → **뱀** (불에 구워 먹는다).
- 기록: snake_seen, snake_bites, snakes_caught, snake_dodged.
"""
import itertools
import math

from ..config import B
from ..terrain import dist

VENOM = "뱀독"
STICK = "지팡이"
GATHER_KINDS = ("grass", "herb", "bush", "hemp", "indigo")


class SnakeSystem:
    COMMANDS = {
        "snake_catch": ("_cmd_snake_catch", True),
    }

    def init_snake(self):
        self.snakes = {}   # id -> [x, y, until, pid]
        self._snake_born = {}   # id -> 나온 때 (저장 안 함)
        self._snake_ids = itertools.count(1)
        self._snake_acc = 0.0

    def snake_rustle(self, p, r):
        if p.bot or r.kind not in GATHER_KINDS or self.season not in ("봄", "여름") or self.dark > 0.5 or getattr(p, "ill", "") == VENOM:
            return
        ch = B["snake.chance"] * (B["snake.stick"] if p.inv.get(STICK) else 1.0)
        if self.rng.random() >= ch:
            return
        if any(s[3] == p.id for s in self.snakes.values()):
            return
        if self.kkachi_snake(p):   # 단골 까치가 먼저 쫓는다 (kkachi.py)
            return
        a = self.rng.random() * math.tau
        x, y = r.x + math.cos(a) * 0.8, r.y + math.sin(a) * 0.8
        sid = next(self._snake_ids)
        self.snakes[sid] = [x, y, self.t + B["snake.life"], p.id]
        self._snake_born[sid] = self.t   # 재미 시험: 발밑에 나오자마자 물려 "뒤로 물러서자"를 읽을 틈도 없었다 (r34 스물여섯째 봄·여름 두 번) → 고개를 쳐든 뒤 snake.grace 초는 안 문다
        p.snake_seen = getattr(p, "snake_seen", 0) + 1
        p.out.append({"k": "warn", "m": "스르륵… 발밑 풀숲에서 독사가 고개를 쳐들었다! 뒤로 물러서자." + ("" if p.inv.get(STICK) else " (지팡이로 풀을 두드리며 다니면 덜 나온다)")})

    def snake_slow(self, p):
        return 1.0 - (1.0 - B["snake.slow"]) * self.dap_snake(p) if getattr(p, "ill", "") == VENOM else 1.0   # 다리밟기 한 해는 덜 붓는다 (dapgyo.py)

    def snake_view(self, vx, vy):
        return [[i, round(s[0], 2), round(s[1], 2)] for i, s in self.snakes.items() if vx is None or (abs(s[0] - vx) < 60 and abs(s[1] - vy) < 60)]

    def _step_snake(self, dt):
        self._snake_acc += dt
        if self._snake_acc < 0.5:
            return
        step, self._snake_acc = self._snake_acc, 0.0
        for p in self.people.values():   # 뱀독: 체력이 빠진다
            if getattr(p, "ill", "") == VENOM and p.alive and not p.downed and p.hp > B["snake.hp_floor"]:
                p.hp = max(B["snake.hp_floor"], p.hp - B["snake.drain"] * step)
        for i, s in list(self.snakes.items()):
            if self.t >= s[2]:
                o = self.people.get(s[3])
                if o is not None and dist(o.x, o.y, s[0], s[1]) > B["snake.reach"]:
                    o.snake_dodged = getattr(o, "snake_dodged", 0) + 1
                del self.snakes[i]
                self._snake_born.pop(i, None)
                continue
            if self.t - self._snake_born.get(i, -1e9) < B["snake.grace"]:
                continue
            for p in self.people.values():
                if p.bot or not p.active or p.downed or self.riding(p) or dist(p.x, p.y, s[0], s[1]) > B["snake.reach"]:
                    continue
                if self.boot_roll(p, B["snake.strike"] * step, "snake"):   # 가죽 장화 (janghwa.py)
                    self._snake_bite(p)
                    del self.snakes[i]
                    break

    def _snake_bite(self, p):
        p.hp = max(1.0, p.hp - B["snake.hurt"])
        p.snake_bites = getattr(p, "snake_bites", 0) + 1
        if getattr(p, "ill", "") and p.ill != VENOM:
            p.ill = ""   # 뱀독이 더 급하다
        self.fall_ill(p, VENOM, B["snake.venom"])
        p.out.append({"k": "danger", "m": "따끔! 독사에게 발목을 물렸다. 다리가 퉁퉁 붓는다. 약탕을 달여 마시거나 침을 맞자."})

    def _cmd_snake_catch(self, p, msg):
        if not p.inv.get(STICK):
            return p.say("맨손으로는 못 잡는다. 끝이 갈라진 지팡이가 있어야 한다.")
        i = msg.get("i")
        s = self.snakes.get(i) if i is not None else None
        if s is None:
            best = min(self.snakes.items(), key=lambda kv: dist(p.x, p.y, kv[1][0], kv[1][1]), default=None)
            i, s = best if best else (None, None)
        if s is None or dist(p.x, p.y, s[0], s[1]) > B["snake.catch"]:
            return p.say("뱀이 곁에 없다.")
        del self.snakes[i]
        if p.add("뱀", 1) <= 0:
            return p.say("가방이 꽉 차서 놓쳤다. 뱀이 풀숲으로 사라졌다.")
        p.snakes_caught = getattr(p, "snakes_caught", 0) + 1
        p.out.append({"k": "got", "m": "+뱀", "item": "뱀"})
        p.say("지팡이 갈래로 머리를 꾹 눌러 잡았다! 불에 구우면 기운 나는 먹을거리다.", "good")
