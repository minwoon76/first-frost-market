"""도깨비불 (백스물다섯째 장 "도깨비불").

- 깊은 밤(어둠 B["dk.dark"] 넘게) 불가·집에서 B["dk.far"]m 넘게 떨어진 들판·숲에 홀로 있으면, B["dk.every"]초마다 B["dk.chance"] 확률로
  푸른 **도깨비불**이 B["dk.spawn"]m 앞에 깜빡인다 (한 사람에 하나, self.wisps).
- 도깨비불(저장됨)은 B["dk.lead"]m 떨어진 어딘가로 사람을 이끈다: 사람이 B["dk.follow"]m 안에 있으면 앞서 가고, 너무 멀어지면 사라진다.
  - 끝에 닿으면 B["dk.trick"] 확률로 "히히히!" 웃으며 사라지고(헛걸음, 몸이 식는다 B["dk.chill"]),
    아니면 땅에 푸른 빛이 스민 **도깨비 자리**가 남는다 (self.dk_spots, 저장).
- 도깨비 자리에서 돌괭이로 파기(dk_dig{i}): 귀한 것(DK_LOOT 가운데 하나)이 나온다.
- 새벽이 오면 도깨비불은 모두 사라진다.
- 기록: dk_seen, dk_tricked, dk_treasures.
"""
import math

from ..config import B
from ..terrain import dist, in_wreck, W, H, WATER

DK_LOOT = (("옥돌", 1), ("구리돌", 3), ("자철석", 1), ("산삼", 1), ("주석돌", 2), ("조가비", 8), ("청동", 1))


class DokkaebiSystem:
    COMMANDS = {
        "dk_dig": ("_cmd_dk_dig", True),
    }

    def init_dokkaebi(self):
        self.wisps = {}
        self.dk_spots = getattr(self, "dk_spots", []) or []
        self._dk_acc = 0.0

    def dk_view(self, vx, vy):
        w = [[pid, round(x["x"], 1), round(x["y"], 1)] for pid, x in self.wisps.items() if abs(x["x"] - vx) < 80 and abs(x["y"] - vy) < 80]
        s = [[i, sp[0], sp[1]] for i, sp in enumerate(self.dk_spots) if abs(sp[0] - vx) < 60 and abs(sp[1] - vy) < 60]
        return [w, s]

    def _dk_lonely(self, p):
        if self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y):
            return False
        return not any(f.lit and dist(f.x, f.y, p.x, p.y) < B["dk.far"] for f in self.fires.values())

    def dk_spawn(self, p):
        a = self.rng.random() * math.tau
        x, y = p.x + math.cos(a) * B["dk.spawn"], p.y + math.sin(a) * B["dk.spawn"]
        for _ in range(12):   # 이끄는 끝: 물이 아닌 뭍
            b = a + (self.rng.random() - 0.5) * 1.2
            ex, ey = p.x + math.cos(b) * B["dk.lead"], p.y + math.sin(b) * B["dk.lead"]
            if 20 < ex < W - 20 and 20 < ey < H - 20 and self.cell(ex, ey) != WATER:
                break
        self.wisps[p.id] = {"x": x, "y": y, "ex": ex, "ey": ey, "trick": self.rng.random() < B["dk.trick"] and not self.patjuk_on(p) and not self.bongsua_ward(p) and not self.pg_ward(p) and not self.gaeam_ward(p) and not self.pch_ward(p)}
        p.dk_seen = getattr(p, "dk_seen", 0) + 1
        if not p.bot:
            p.say("저 멀리 푸른 불빛이 깜빡인다... 도깨비불이다! 따라가 볼까? 무언가 숨겨 둔 자리로 이끈다지만, 홀리기도 한다.", "info")

    def _step_dokkaebi(self, dt):
        self._dk_acc += dt
        if self._dk_acc < 0.5:
            return
        step, self._dk_acc = self._dk_acc, 0.0
        if self.dark < B["dk.dark"]:
            if self.wisps:
                self.wisps.clear()
            return
        for pid in list(self.wisps):
            wsp, p = self.wisps[pid], self.people.get(pid)
            if not p or not p.alive or not p.present:
                del self.wisps[pid]
                continue
            d = dist(p.x, p.y, wsp["x"], wsp["y"])
            if d > B["dk.follow"] * 2:
                del self.wisps[pid]
                if not p.bot:
                    p.say("도깨비불이 스르르 사라졌다.", "info")
                continue
            de = dist(wsp["x"], wsp["y"], wsp["ex"], wsp["ey"])
            if de < 1.0:
                if d < 5.0:
                    del self.wisps[pid]
                    if wsp["trick"]:
                        p.dk_tricked = getattr(p, "dk_tricked", 0) + 1
                        p.warmth = max(0.0, p.warmth - B["dk.chill"])
                        p.say("히히히히! 도깨비불이 웃음소리만 남기고 사라졌다. 홀렸다... 등골이 서늘하다.", "warn")
                    else:
                        self.dk_spots.append([round(wsp["ex"], 1), round(wsp["ey"], 1)])
                        p.say("도깨비불이 땅속으로 스며들었다. 흙에 푸른 빛이 남았다. 여기를 파 보자!", "good")
                continue
            if d < B["dk.follow"]:   # 사람이 따라오면 앞서 간다
                mv = min(de, B["dk.speed"] * step)
                wsp["x"] += (wsp["ex"] - wsp["x"]) / de * mv
                wsp["y"] += (wsp["ey"] - wsp["y"]) / de * mv
        if self.rng.random() > step / max(0.1, B["dk.every"]):
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or p.downed or p.id in self.wisps or not self._dk_lonely(p):
                continue
            if self.rng.random() < B["dk.chance"]:
                self.dk_spawn(p)

    def _cmd_dk_dig(self, p, msg):
        i = msg.get("i")
        if not isinstance(i, int) or not (0 <= i < len(self.dk_spots)) or dist(p.x, p.y, *self.dk_spots[i]) > B["dk.reach"]:
            return p.say("도깨비 자리 곁에서 판다.")
        if not p.has("돌괭이"):
            return p.say("돌괭이가 있어야 판다.")
        item, n = self.rng.choice(DK_LOOT)
        if max(0, p.add(item, n)) <= 0:
            return p.say("가방이 꽉 찼다. 비우고 다시 파자.")
        self.dk_spots.pop(i)
        p.dk_treasures = getattr(p, "dk_treasures", 0) + 1
        p.say(f"흙을 헤치니 {item} {n}이(가) 나왔다! 도깨비가 감춰 둔 것인가 보다.", "good")
