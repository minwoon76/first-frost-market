"""물수제비 (백예순넷째 장 "물수제비").

- 강물 곁(멱감기와 같은 B["muk.reach"]m)에서 돌을 물낯에 비스듬히 던져 튕긴다 (skip_stone, B["mulsu.time"]초). 돌 하나를 쓴다.
  해 있을 때만, 강이 언 겨울엔 못 하고, 물이 불어 물살이 거칠면(flood ≥ B["muk.flood"]) 튀지 않고 빠진다.
- 튄 횟수: 평균 B["mulsu.base"] + 솜씨×B["mulsu.per_skill"] (솜씨는 던질 때마다 1, 많아야 B["mulsu.skill_cap"]),
  흔들림 B["mulsu.spread"]. 비 오면 물낯이 거칠어 B["mulsu.rain"]배.
- 제 기록(mulsu_best)을 넘으면 기쁨이 크다. B["mulsu.cheer"]번 넘게 튀면 곁(B["mulsu.reach"]m) 이웃이 감탄한다.
- B["mulsu.far"]번 넘게 튀면 돌이 건너편 둑까지 간다 (mulsu_far).
- 그림: 스냅샷 "ms" = [[x, y, dx, dy, n, 지난 초]] (던진 사람 곁 물낯에 하나씩 퍼지는 물결).
- 기록: mulsu_throws, mulsu_best, mulsu_skill, mulsu_cheers, mulsu_far.
"""
import math

from ..config import B
from ..terrain import WATER, dist

STONE = "돌"


class MulsuSystem:
    COMMANDS = {
        "skip_stone": ("_cmd_skip_stone", True),
    }

    def init_mulsu(self):
        self._skips = []   # [x, y, dx, dy, n, t]

    def _mulsu_dir(self, p):
        best = None
        for k in range(16):
            a = k * math.pi / 8
            for r in (1.5, 3.0, 4.5):
                if self.cell(p.x + math.cos(a) * r, p.y + math.sin(a) * r) == WATER:
                    if best is None or r < best[0]:
                        best = (r, math.cos(a), math.sin(a))
                    break
        return best

    def _cmd_skip_stone(self, p, msg):
        if not self.muk_water(p):
            return p.say("물수제비를 뜰 강물 곁으로 가자.")
        if self.season == "겨울":
            return p.say("강이 꽁꽁 얼어 돌이 얼음 위로 미끄러질 뿐이다.")
        if self.dark > 0.6:
            return p.say("어두워서 물낯이 안 보인다. 해 뜨면 던지자.")
        if not p.has(STONE):
            return p.say("납작한 돌이 없다. 돌무더기에서 하나 줍자.")
        self._set_action(p, "mulsu", B["mulsu.time"], {})

    def _finish_mulsu(self, p, a):
        if not p.take(STONE, 1):
            return
        d = self._mulsu_dir(p) or (2.0, 1.0, 0.0)
        skill = min(int(B["mulsu.skill_cap"]), getattr(p, "mulsu_skill", 0))
        p.mulsu_skill = min(int(B["mulsu.skill_cap"]), skill + 1)
        p.mulsu_throws = getattr(p, "mulsu_throws", 0) + 1
        best = getattr(p, "mulsu_best", 0)
        if self.flood >= B["muk.flood"]:
            n = 0
            msg = "퐁당. 불어난 물살에 돌이 그대로 삼켜졌다. 물이 잔잔할 때 던지자."
        else:
            mean = (B["mulsu.base"] + skill * B["mulsu.per_skill"]) * (B["mulsu.rain"] if self.weather in ("rain", "storm") else 1.0)
            n = max(0, int(round(self.rng.gauss(mean, B["mulsu.spread"]))))
            if n == 0:
                msg = "퐁당! 돌이 너무 곧게 들어가 바로 가라앉았다. 몸을 낮추고 옆으로 던지자."
            elif n > best and best > 0:
                msg = f"통, 통, 통… {n}번 튀었다! 내 기록({best}번)을 넘었다."
            else:
                msg = f"돌이 물낯을 {n}번 차고 나갔다." + (" 손목이 아직 굳다." if n < 4 else " 물결이 동그랗게 줄지어 번진다.")
        self._skips.append([round(p.x + d[1] * d[0], 1), round(p.y + d[2] * d[0], 1), round(d[1], 2), round(d[2], 2), n, self.t])
        p.joy = max(getattr(p, "joy", 0.0), B["mulsu.joy"] * (1.5 if n > best else 1.0) * (0.4 if n < 2 else 1.0))
        if n > best:
            p.mulsu_best = n
        if n >= B["mulsu.far"]:
            p.mulsu_far = getattr(p, "mulsu_far", 0) + 1
            msg += " 돌이 건너편 둑까지 튀어 올라갔다!"
        cheer = []
        if n >= B["mulsu.cheer"]:
            cheer = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                     and dist(o.x, o.y, p.x, p.y) <= B["mulsu.reach"]]
            for o in cheer:
                o.joy = max(getattr(o, "joy", 0.0), B["mulsu.joy"])
                if o.active:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}의 물수제비가 {n}번이나 튀었다! 우와, 하고 소리가 절로 났다."})
            if cheer:
                p.mulsu_cheers = getattr(p, "mulsu_cheers", 0) + 1
                msg += " 곁의 이웃들이 우와! 하고 감탄했다."
        p.say(msg, "good" if n >= 3 else "info")

    def _step_mulsu(self, dt):
        if self._skips and self.t - self._skips[0][5] > 6.0:
            self._skips = [s for s in self._skips if self.t - s[5] <= 6.0]

    def mulsu_view(self, vx, vy):
        return [s[:5] + [round(self.t - s[5], 2)] for s in self._skips
                if vx is None or (abs(s[0] - vx) < 90 and abs(s[1] - vy) < 90)]
