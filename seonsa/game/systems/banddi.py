"""반딧불이 (백마흔째 장 "반딧불이").

- 맑은 여름밤(어둠 B["fly.dark"] 넘게, 비·폭우 아님) 강에서 B["fly.river"]m 안에 있는 사람 곁에
  반딧불이 떼가 난다 (사람과 강 사이 풀숲, 사람마다 곁 30m 안 B["fly.per"]떼까지, 모두 B["fly.max"]떼). 저장 안 함.
- **반딧불 주머니**(한지 1, 실 대신 밧줄 1)가 있으면 곁 B["fly.reach"]m 떼를 잡아 담는다 (fly_catch{i}, B["fly.time"]초).
  주머니엔 B["fly.cap"]마리까지. B["fly.glow"]마리 넘으면 주머니가 등불처럼 빛난다:
  어둠 속 B["fly.light"]m가 보이고(lit_by), 책꽂이 책을 밤에 읽으면 B["fly.read_k"]배로 빨리 읽는다 (형설지공, fly_reads).
  불이 아니라서 호랑이는 쫓지 못한다.
- 날이 밝거나 여름이 지나면 주머니의 반딧불이를 풀어 준다.
- 기록: fly_caught, fly_reads, flies(지금 주머니).
"""
import math

from ..config import B
from ..terrain import dist, river_x, river_w

POUCH = "반딧불 주머니"


class BanddiSystem:
    COMMANDS = {
        "fly_catch": ("_cmd_fly_catch", True),
    }

    def init_banddi(self):
        self.fly_swarms = {}   # id -> [x, y, n]
        self._fly_acc = 0.0
        self._fly_next = 1

    def fly_night(self):
        return self.season == "여름" and self.dark >= B["fly.dark"] and self.weather not in ("rain", "storm")

    def fly_glowing(self, p):
        return getattr(p, "flies", 0) >= B["fly.glow"] and self.dark > 0.3

    def fly_lit(self, x, y):
        return any(p.active and p.alive and self.fly_glowing(p) and dist(x, y, p.x, p.y) < B["fly.light"] for p in self.people.values())

    def _fly_gap(self, p):
        """강가(물 가장자리)까지 거리와 그쪽 방향 (+1 동쪽, -1 서쪽)"""
        rx, rw = river_x(p.y), river_w(p.y)
        return abs(p.x - rx) - rw / 2, (1 if rx > p.x else -1)

    def _step_banddi(self, dt):
        self._fly_acc += dt
        if self._fly_acc < 2.0:
            return
        self._fly_acc = 0.0
        if not self.fly_night():
            self.fly_swarms.clear()
            if self.dark < 0.3 or self.season != "여름":
                for p in self.people.values():
                    if getattr(p, "flies", 0) > 0:
                        p.flies = 0
                        if not p.bot:
                            p.out.append({"k": "info", "m": "날이 밝았다. 주머니를 열어 반딧불이를 풀숲에 놓아 주었다."})
            return
        humans = [p for p in self.people.values() if p.alive and p.present and not p.bot and not p.downed]
        for sid, s in list(self.fly_swarms.items()):
            if not any(dist(p.x, p.y, s[0], s[1]) < 70 for p in humans):
                del self.fly_swarms[sid]
        for p in humans:
            gap, side = self._fly_gap(p)
            if gap > B["fly.river"] or gap < -0.5:
                continue
            if len(self.fly_swarms) >= B["fly.max"]:
                break
            near = sum(1 for s in self.fly_swarms.values() if dist(p.x, p.y, s[0], s[1]) < 30)
            if near >= B["fly.per"]:
                continue
            k = min(max(gap - 1.5, 3.0), 14.0) * self.rng.uniform(0.5, 1.0)
            a = self.rng.uniform(-0.9, 0.9)
            x, y = p.x + side * math.cos(a) * k, p.y + math.sin(a) * k
            sid = self._fly_next
            self._fly_next += 1
            self.fly_swarms[sid] = [x, y, self.rng.randint(B["fly.min_n"], B["fly.max_n"])]
            if getattr(p, "fly_told", -1) != self.night_index:
                p.fly_told = self.night_index
                p.out.append({"k": "good", "m": "강가 풀숲에 작은 불빛이 깜박깜박 떠다닌다. 반딧불이다!" + ("" if p.inv.get(POUCH) else " 한지 주머니가 있으면 담을 수 있겠다.")})

    def fly_view(self, vx, vy):
        sw = [[sid, round(s[0], 1), round(s[1], 1), s[2]] for sid, s in self.fly_swarms.items()
              if vx is None or (abs(s[0] - vx) < 90 and abs(s[1] - vy) < 90)]
        gl = [p.id for p in self.people.values() if p.active and self.fly_glowing(p) and (vx is None or (abs(p.x - vx) < 90 and abs(p.y - vy) < 90))]
        return [sw, gl]

    def _cmd_fly_catch(self, p, msg):
        if not p.inv.get(POUCH):
            return p.say("반딧불이를 담을 한지 주머니가 없다.")
        try:
            sid = int(msg.get("i"))
        except (TypeError, ValueError):
            return
        s = self.fly_swarms.get(sid)
        if not s or dist(s[0], s[1], p.x, p.y) > B["fly.reach"]:
            return p.say("반딧불이 곁으로 다가가 손을 오므리자.")
        if getattr(p, "flies", 0) >= B["fly.cap"]:
            return p.say("주머니가 가득 찼다. 더 넣으면 숨이 막히겠다.")
        self._set_action(p, "flycatch", B["fly.time"], {"i": sid})

    def _finish_flycatch(self, p, a):
        s = self.fly_swarms.pop(a.get("i"), None)
        if not s:
            return p.say("손을 오므렸지만 반딧불이가 흩어져 날아갔다.")
        before = getattr(p, "flies", 0)
        n = min(s[2], B["fly.cap"] - before)
        p.flies = before + n
        p.fly_caught = getattr(p, "fly_caught", 0) + n
        if before < B["fly.glow"] <= p.flies:
            p.say(f"반딧불이 {n}마리를 한지 주머니에 담았다. 주머니가 초롱처럼 환하다! 이 빛이면 밤에도 책을 읽겠다 ({p.flies}마리).", "good")
        else:
            p.say(f"반딧불이 {n}마리를 주머니에 담았다 ({p.flies}/{B['fly.glow']}마리면 환해진다).", "good")

    def fly_read_k(self, p):
        return B["fly.read_k"] if self.fly_glowing(p) and self.dark > 0.5 else 1.0

    def fly_read_note(self, p, a):
        if a.get("fly"):
            p.fly_reads = getattr(p, "fly_reads", 0) + 1
            p.say("반딧불 빛에 비춰 한 자 한 자 읽었다. 형설지공이 이런 거였구나.", "good")
