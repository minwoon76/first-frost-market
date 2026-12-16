"""무지개 (백쉰셋째 장 "무지개").

- 겨울이 아닌 낮에 비가 그치면 B["rain.bow_chance"] 확률로 무지개가 뜬다 (저장 안 함, B["rain.bow_secs"]초).
  무지개 한쪽 끝은 밖에 있는 사람 하나에게서 B["rain.bow_near"]~B["rain.bow_far"]m 떨어진 땅에 닿는다.
- 무지개 끝(B["rain.bow_reach"]m 안)을 처음 파는 사람(bow_dig)이 보물을 얻는다: 조가비 B["rain.bow_shells"], 가끔 수정·산삼.
  무지개는 사라지고 소문이 퍼진다. 옛이야기처럼 무지개 끝엔 보물이 있다.
- 기록: bow_seen, bow_found, bow_chased(무지개 끝까지 걸은 m은 안 셈. 찾은 보물 수).
"""
import math

from ..config import B
from ..terrain import dist, river_w, river_x


class MujigaeSystem:
    COMMANDS = {
        "bow_dig": ("_cmd_bow_dig", True),
    }

    def init_mujigae(self):
        self.rainbow = None   # [x, y, 사라질 때, 뜬 쪽 기울기]
        self._bow_prev = getattr(self, "weather", "clear")

    def rainbow_start(self, p=None):
        outs = [o for o in self.people.values() if o.alive and o.present and not o.bot and not self.in_shelter(o.x, o.y)] if p is None else [p]
        if not outs:
            return False
        p = self.rng.choice(outs)
        for _ in range(12):
            a, d = self.rng.uniform(0, math.tau), self.rng.uniform(B["rain.bow_near"], B["rain.bow_far"])
            x, y = p.x + math.cos(a) * d, p.y + math.sin(a) * d
            if abs(x - river_x(y)) > river_w(y) / 2 + 3:
                break
        self.rainbow = [round(x, 1), round(y, 1), self.t + B["rain.bow_secs"], round(self.rng.uniform(-0.4, 0.4), 2)]
        for o in self.people.values():
            if o.alive and o.present and not o.bot:
                o.bow_seen = getattr(o, "bow_seen", 0) + 1
                o.say("비 갠 하늘에 일곱 빛깔 무지개가 떴다! 옛말에 무지개 끝엔 보물이 묻혀 있다던데...", "good")
        return True

    def _step_mujigae(self, dt):
        w = getattr(self, "weather", "clear")
        if self._bow_prev in ("rain", "storm") and w not in ("rain", "storm") and self.season != "겨울" \
                and self.dark < 0.3 and self.rainbow is None and self.rng.random() < B["rain.bow_chance"] * self.sonagi_bow():
            self.rainbow_start()
        self._bow_prev = w
        if self.rainbow and (self.t >= self.rainbow[2] or self.dark > 0.5):
            self.rainbow = None

    def _cmd_bow_dig(self, p, msg):
        rb = self.rainbow
        if not rb or dist(p.x, p.y, rb[0], rb[1]) > B["rain.bow_reach"]:
            return p.say("무지개 끝은 저 멀리 있다. 사라지기 전에 가 보자.")
        self.rainbow = None
        r = self.rng.random()
        if r < B["rain.bow_rare"] / 2:
            item, n = "산삼", 1
        elif r < B["rain.bow_rare"]:
            item, n = "수정", 1
        else:
            item, n = "조가비", int(B["rain.bow_shells"])
        got = sum(1 for _ in range(n) if p.add(item))
        p.bow_found = getattr(p, "bow_found", 0) + 1
        if got:
            p.out.append({"k": "got", "m": f"+{item} {got}", "item": item})
        p.say(f"무지개 끝 땅을 파 보니 정말로 {item}{'이' if item != '조가비' else '가'} 나왔다! 무지개가 스르르 걷힌다.", "good")
        for o in self.people.values():
            if o is not p and o.alive and o.present and not o.bot:
                o.out.append({"k": "info", "m": f"{self.label_for(o, p)}이(가) 무지개 끝에서 보물을 찾았다는 소문이 돈다."})

    def rainbow_view(self):
        return list(self.rainbow) if self.rainbow else None
