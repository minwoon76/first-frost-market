"""송사리 (육백아흔셋째 장 "송사리").

- 여름 맑거나 흐린 낮, 강가(물가에서 B["sgs.near"]m 안)를 걸으면 얕은 물가에 송사리 떼가 반짝인다 (p.sgs, 저장 안 함, B["sgs.chance"]).
- 송사리는 그림자에 놀란다. 해는 아침에 동쪽, 한낮엔 남쪽, 저녁엔 서쪽 → 내 그림자는 그 반대쪽으로 진다 (sgs_shadow).
  아침·저녁 그림자는 길고 (B["sgs.long"]m) 한낮엔 짧다 (B["sgs.short"]m).
  내 그림자(나부터 그림자 끝까지)가 떼에서 B["sgs.r"]m 안을 지나거나, 떼 곁 B["sgs.run_r"]m 안에서 뛰면 → 확 흩어진다
  (B["sgs.regather"]초 뒤 B["sgs.flee"]m 떨어진 데서 다시 모인다, B["sgs.scares"]번 흩어지면 깊은 데로 가 버린다).
  해를 마주 보고 다가가야 (떼가 나와 해 사이에 있게) 그림자가 물에 안 진다.
- 뜨기 (sgs_scoop): B["sgs.reach"]m 안. 소쿠리가 있으면 B["sgs.n"]마리 안팎, 맨손이면 B["sgs.hand"] 확률로 한 마리.
- 산 미끼: "송사리"가 가방에 있으면 낚시 입질 × B["sgs.bite"] (sgs_bite), 물고기를 낚으면 한 마리 쓴다 (sgs_bait_used).
  송사리는 B["sgs.live"]초 지나면 죽는다 — 물 담은 토기가 있으면 B["sgs.jar"]배 오래 산다.
- 기록: sgs_seen, sgs_caught, sgs_scared, sgs_baits, sgs_died.
"""
import math

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist, river_w, river_x

FISH = "송사리"


class SongsariSystem:
    COMMANDS = {"sgs_scoop": ("_cmd_sgs_scoop", True)}

    def sgs_on(self):
        return self.season == "여름" and self.t % CYCLE < DAY_LEN and self.weather in ("clear", "cloudy") and not self.river_frozen

    def sgs_shadow(self):
        """내 그림자 [dx, dy] (m). 해는 동(+x)→남(+y)→서(−x)로 돈다, 그림자는 그 반대."""
        f = max(0.0, min(1.0, (self.t % CYCLE) / DAY_LEN))
        a = math.pi * f
        sx, sy = math.cos(a), math.sin(a)   # 해 쪽
        ln = B["sgs.short"] + (B["sgs.long"] - B["sgs.short"]) * (1.0 - math.sin(a))
        if self.weather == "cloudy":
            ln *= B["sgs.cloudy"]
        return [-sx * ln, -sy * ln]

    def _sgs_edge(self, p):
        """p 쪽 물가 얕은 데 (강 가장자리에서 B["sgs.in"]m 들어간 곳) x."""
        rx, hw = river_x(p.y), river_w(p.y) / 2
        side = 1 if p.x >= rx else -1
        return rx + side * (hw - B["sgs.in"])

    def _sgs_hits(self, p, m):
        sh = self.sgs_shadow()
        ax, ay, bx, by = p.x, p.y, p.x + sh[0], p.y + sh[1]
        dx, dy = bx - ax, by - ay
        L2 = dx * dx + dy * dy
        k = 0.0 if L2 <= 0 else max(0.0, min(1.0, ((m[0] - ax) * dx + (m[1] - ay) * dy) / L2))
        return dist(ax + dx * k, ay + dy * k, m[0], m[1]) <= B["sgs.r"]

    def _step_songsari(self, dt):
        self._sgs_acc = getattr(self, "_sgs_acc", 0.0) + dt
        if self._sgs_acc < 0.5:
            return
        step, self._sgs_acc = self._sgs_acc, 0.0
        on = self.sgs_on()
        self._sgs_roll = getattr(self, "_sgs_roll", 0.0) + step
        roll = self._sgs_roll >= 10.0
        if roll:
            self._sgs_roll = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            self._sgs_live(p)
            m = getattr(p, "sgs", None)
            if m:
                if not on or self.t >= m[3] or dist(m[0], m[1], p.x, p.y) > B["sgs.lose"]:
                    p.sgs = None
                    continue
                if self.t < m[2]:   # 흩어져 있다
                    continue
                m[0] += math.sin(self.t * 0.3 + m[5]) * 0.08 * step   # 물살 따라 살랑
                mv = math.hypot(getattr(p, "mx", 0.0), getattr(p, "my", 0.0))
                run = getattr(p, "run", False) and mv > 0.01 and dist(m[0], m[1], p.x, p.y) <= B["sgs.run_r"]
                if run or self._sgs_hits(p, m):
                    m[4] += 1
                    p.sgs_scared = getattr(p, "sgs_scared", 0) + 1
                    if m[4] >= int(B["sgs.scares"]):
                        p.sgs = None
                        p.say("송사리 떼가 번쩍 흩어지더니 깊은 물로 다 들어가 버렸다. 오늘은 글렀다.", "warn")
                        continue
                    m[2] = self.t + B["sgs.regather"]
                    m[1] += B["sgs.flee"] if self.rng.random() < 0.5 else -B["sgs.flee"]
                    m[0] = self._sgs_edge(type("P", (), {"x": m[0], "y": m[1]})())
                    why = "내 그림자가 물에 드리우자" if not run else "첨벙첨벙 뛰어드니"
                    p.say(f"{why} 송사리 떼가 화들짝 흩어졌다! 해를 마주 보고 살금살금 다가가야 그림자가 안 진다.", "warn")
                continue
            if not on or not roll or self.rng.random() >= B["sgs.chance"]:
                continue
            rx, hw = river_x(p.y), river_w(p.y) / 2
            if abs(p.x - rx) - hw > B["sgs.near"] or abs(p.x - rx) < hw - 1.0:
                continue
            y = p.y + (self.rng.random() - 0.5) * 2 * B["sgs.spawn"]
            q = type("P", (), {"x": p.x, "y": y})()
            p.sgs = [self._sgs_edge(q), y, 0.0, self.t + B["sgs.life"], 0, self.rng.random() * 6.0]
            p.sgs_seen = getattr(p, "sgs_seen", 0) + 1
            f = (self.t % CYCLE) / DAY_LEN
            sun = "아침 해가 동쪽에 있다" if f < 0.35 else "해가 남쪽 하늘 높이 있다" if f < 0.65 else "저녁 해가 서쪽으로 기운다"
            p.say(f"얕은 물가에 송사리 떼가 은빛으로 반짝인다. {sun} — 내 그림자가 물에 지지 않게 다가가 떠 보자.", "info")

    def _sgs_live(self, p):
        n = p.inv.get(FISH, 0)
        if not n:
            return
        t0 = getattr(p, "sgs_t", None)
        if t0 is None:
            p.sgs_t = self.t
            return
        life = B["sgs.live"] * (B["sgs.jar"] if p.has("토기") else 1.0)
        if self.t - t0 >= life:
            p.take(FISH, n)
            p.sgs_died = getattr(p, "sgs_died", 0) + n
            p.sgs_t = None
            p.say("가방 속 송사리가 배를 뒤집고 죽었다. 산 미끼는 빨리 써야 한다 (물 담은 토기가 있으면 오래 산다).", "warn")

    def _cmd_sgs_scoop(self, p, msg):
        m = getattr(p, "sgs", None)
        if not m:
            return p.say("송사리 떼가 안 보인다. 여름 강가 얕은 물을 보자.") or True
        if self.t < m[2]:
            return p.say("흩어져서 안 보인다. 조금 기다리면 다시 모인다.") or True
        if dist(m[0], m[1], p.x, p.y) > B["sgs.reach"]:
            return p.say("조금 더 다가가자. 그림자 조심.") or True
        p.sgs = None
        if p.has("소쿠리"):
            n = max(1, int(B["sgs.n"]) + self.rng.choice((-1, 0, 0, 1)))
        else:
            n = 1 if self.rng.random() < B["sgs.hand"] else 0
        if n <= 0:
            return p.say("두 손을 오므려 떴는데… 손가락 사이로 다 빠져나갔다. 소쿠리가 있으면 좋을 텐데.", "warn") or True
        got = p.add(FISH, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        if not getattr(p, "sgs_t", None):
            p.sgs_t = self.t
        p.sgs_caught = getattr(p, "sgs_caught", 0) + got
        tool = "소쿠리로 쓱 떠 올리니" if p.has("소쿠리") else "두 손을 오므려 뜨니"
        p.say(f"{tool} 송사리 {got}마리가 파닥파닥! 낚시 산 미끼로 쓰면 큰 물고기가 잘 문다.", "good")
        if p.sgs_caught == got:
            self.chr_add(f"{p.name}이(가) 강가에서 그림자를 숨기고 송사리 떼를 떠 올렸다")
        return True

    def sgs_bite(self, p):
        """fishing.py: 송사리 산 미끼."""
        if self.river_frozen or not p.has(FISH):
            return 1.0
        return B["sgs.bite"]

    def sgs_bait_used(self, p, used):
        if used > 1.0 and p.take(FISH, 1):
            p.sgs_baits = getattr(p, "sgs_baits", 0) + 1
            if not p.has(FISH):
                p.sgs_t = None
            if p.sgs_baits <= 2:
                p.say("송사리 산 미끼에 큰 놈이 덥석! 송사리 한 마리를 썼다.", "good")

    def sgs_view(self, p):
        """[떼 [x, y, 흩어진 남은 초, 남은 초] 또는 None, 내 그림자 [dx, dy], 가진 송사리, 산 미끼 남은 초 또는 None]."""
        if p.bot:
            return None
        m = getattr(p, "sgs", None)
        n = p.inv.get(FISH, 0)
        if not m and not n:
            return None
        mv = [round(m[0], 2), round(m[1], 2), round(max(0.0, m[2] - self.t), 1), round(m[3] - self.t)] if m else None
        left = None
        if n and getattr(p, "sgs_t", None) is not None:
            left = round(B["sgs.live"] * (B["sgs.jar"] if p.has("토기") else 1.0) - (self.t - p.sgs_t))
        return [mv, [round(v, 2) for v in self.sgs_shadow()], n, left]
