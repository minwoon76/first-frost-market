"""사마귀 (육백여든여덟째 장 "사마귀").

- 늦여름(여름 B["smg.from"]일째부터)·가을 낮, 풀밭(MEADOW)을 걷다 보면 B["smg.chance"] 확률로 사마귀가 눈에 띈다 (p.smg, 저장 안 함).
  풀줄기에 앉아 앞다리를 모으고 있다. B["smg.life"]초 지나면 풀숲으로 사라진다.
- 사마귀는 움직이는 것을 본다: B["smg.see"]m 안에서 내가 성큼성큼 걸으면 세모난 머리를 B["smg.turn"]rad/초로 내 쪽으로 돌린다.
  가만히 있거나 살금살금(hunt.sneak_input) 움직이면 못 알아챈다. 그러니 살금살금 등 뒤로 돌아 들어가야 한다.
- 잡기 (smg_grab): B["smg.reach"]m 안, 사마귀 등 뒤(얼굴 방향에서 B["smg.back"]도 넘게 벗어난 쪽)에서 날개를 살짝 쥔다 → "사마귀".
  앞에서 손을 뻗으면 낫 같은 앞다리로 콱 — 따끔(체력 −B["smg.hurt"]), 날아가 버린다.
- 밭 지킴이 (smg_put{id}): 내 밭·논 곁에서 풀어 주면 B["smg.days"]일 동안 메뚜기를 잡아먹는다 (locust 갉아먹기 × B["smg.locust"]).
- 기록: smg_seen, smg_caught, smg_stung, smg_put.
"""
import math

from ..config import B
from ..terrain import CYCLE, DAY_LEN, MEADOW, dist

BUG, FIELDS, MARK = "사마귀", ("밭", "논"), "사마귀"


class SamagwiSystem:
    COMMANDS = {"smg_grab": ("_cmd_smg_grab", True), "smg_put": ("_cmd_smg_put", True)}

    def smg_on(self):
        if self.t % CYCLE >= DAY_LEN:
            return False
        if self.season == "가을":
            return True
        return self.season == "여름" and self.season_day()[0] >= B["smg.from"]

    def _step_samagwi(self, dt):
        self._smg_acc = getattr(self, "_smg_acc", 0.0) + dt
        if self._smg_acc < 0.5:
            return
        step, self._smg_acc = self._smg_acc, 0.0
        on = self.smg_on()
        self._smg_roll = getattr(self, "_smg_roll", 0.0) + step
        roll = self._smg_roll >= 10.0
        if roll:
            self._smg_roll = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            m = getattr(p, "smg", None)
            if m:
                if not on or self.t >= m[3] or dist(m[0], m[1], p.x, p.y) > B["smg.lose"]:
                    p.smg = None
                    continue
                mv = math.hypot(getattr(p, "mx", 0.0), getattr(p, "my", 0.0))
                moving = mv > 0.01 and (getattr(p, "run", False) or mv > B["hunt.sneak_input"])
                if moving and dist(m[0], m[1], p.x, p.y) <= B["smg.see"]:
                    want = math.atan2(p.y - m[1], p.x - m[0])
                    dif = math.atan2(math.sin(want - m[2]), math.cos(want - m[2]))
                    turn = B["smg.turn"] * step
                    m[2] += max(-turn, min(turn, dif))
                continue
            if not on or not roll or self.cell(p.x, p.y) != MEADOW or self.rng.random() >= B["smg.chance"]:
                continue
            a = self.rng.random() * 6.283
            r = B["smg.spawn"]
            x, y = p.x + math.cos(a) * r, p.y + math.sin(a) * r
            if self.cell(x, y) != MEADOW:
                continue
            face = math.atan2(p.y - y, p.x - x) + (self.rng.random() - 0.5) * 2.0   # 대충 내 쪽을 보고 있다
            p.smg = [x, y, face, self.t + B["smg.life"]]
            p.smg_seen = getattr(p, "smg_seen", 0) + 1
            # 재미 시험: 풀 뜯는 동안 사마귀가 나올 때마다 같은 긴 글 (r34 스물한째 한 시간에 23번) → smg.say_gap 에 한 번
            if self.t - getattr(p, "_smg_said", -1e9) < B["smg.say_gap"]:
                continue
            p._smg_said = self.t
            p.say("풀줄기 끝에 초록 사마귀가 앉아 앞다리를 모으고 있다. 세모난 머리가 이쪽을 본다… 뒤로 돌아가 잡아 볼까?", "info")

    def _smg_behind(self, m, p):
        to_p = math.atan2(p.y - m[1], p.x - m[0])
        off = abs(math.atan2(math.sin(to_p - m[2]), math.cos(to_p - m[2])))
        return off >= math.radians(B["smg.back"])

    def _cmd_smg_grab(self, p, msg):
        m = getattr(p, "smg", None)
        if not m:
            return p.say("사마귀가 안 보인다. 늦여름·가을 풀밭에서 찾자.") or True
        if dist(m[0], m[1], p.x, p.y) > B["smg.reach"]:
            return p.say("조금 더 다가가자. 살금살금, 등 뒤로.") or True
        p.smg = None
        if not self._smg_behind(m, p):
            p.hp = max(1.0, p.hp - B["smg.hurt"])
            p.smg_stung = getattr(p, "smg_stung", 0) + 1
            p.say("손을 뻗자 사마귀가 낫 같은 앞다리로 손가락을 콱! 따끔하다. 그러곤 날개를 펴고 푸르르 날아갔다. 앞에서 잡으면 안 되는구나.", "warn")
            return True
        if p.add(BUG, 1) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.smg_caught = getattr(p, "smg_caught", 0) + 1
        p.say("등 뒤에서 날개 죽지를 살짝 쥐었다. 앞다리를 허우적대지만 닿지 않는다. 잡았다! 밭에 풀어 주면 메뚜기를 잡아먹는다.", "good")
        if p.smg_caught == 1:
            self.chr_add(f"{p.name}이(가) 풀밭에서 사마귀를 등 뒤로 돌아 잡았다")
        return True

    def _smg_field(self, p, r=None):
        best = None
        r = B["smg.field"] if r is None else r
        for s in self.structs.values():
            if s.kind in FIELDS and s.owner == p.id:
                d = dist(s.x, s.y, p.x, p.y)
                if d <= r and (best is None or d < best[0]):
                    best = (d, s)
        return best[1] if best else None

    def _cmd_smg_put(self, p, msg):
        if not p.has(BUG):
            return True
        s = self._smg_field(p)
        if not s:
            return p.say("내 밭이나 논 곁에서 풀어 주자.") or True
        p.take(BUG, 1)
        s.inv[MARK] = self.day_no + int(B["smg.days"])
        self.structs_changed = True
        p.smg_put = getattr(p, "smg_put", 0) + 1
        p.say(f"밭둑 풀포기에 사마귀를 놓아주었다. 고개를 갸웃하더니 작물 사이로 스르르. {int(B['smg.days'])}일은 메뚜기 걱정이 덜하겠다.", "good")
        return True

    def smg_locust(self, f):
        """locust.py: 사마귀를 풀어 준 밭은 메뚜기가 덜 갉아먹는다."""
        return B["smg.locust"] if f.inv.get(MARK, -1) >= self.day_no else 1.0

    def smg_view(self, p):
        """[사마귀 [x, y, 얼굴 방향, 등 뒤인가, 남은 초] 또는 None, 가진 사마귀, 풀어 줄 밭(B["smg.show"]m 안) [id, x, y] 또는 None]."""
        if p.bot:
            return None
        m = getattr(p, "smg", None)
        n = p.inv.get(BUG, 0)
        if not m and not n:
            return None
        mv = [round(m[0], 2), round(m[1], 2), round(m[2], 2), 1 if self._smg_behind(m, p) else 0, round(m[3] - self.t)] if m else None
        f = self._smg_field(p, B["smg.show"]) if n else None
        return [mv, n, [f.id, round(f.x, 1), round(f.y, 1)] if f else None]
