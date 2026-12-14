"""도마뱀 (육백아흔째 장 "도마뱀").

- 여름·첫가을(가을 B["dmr.until"]일째까지) 맑거나 흐린 낮, 볕 드는 자갈밭·바위·풀밭을 걷다 보면 B["dmr.chance"] 확률로
  돌 위에 납작 엎드려 볕을 쬐는 도마뱀이 눈에 띈다 (p.dmr, 저장 안 함). B["dmr.life"]초 지나면 돌 틈으로 들어간다.
- 도마뱀은 몸이 볕에 데워져야 날쌔다 (dmr_warm: 아침엔 굼뜨고 한낮엔 쏜살같다, 흐리면 덜 데워진다).
  날쌜수록 멀리서 알아챈다: 알아채는 거리 = B["dmr.see0"] + 데워짐 × (B["dmr.see1"] − B["dmr.see0"]) m.
  그 안에서 성큼성큼 걸으면 쪼르르 달아난다. 살금살금(hunt.sneak_input)이면 괜찮다.
- 잡기 (dmr_grab): B["dmr.reach"]m 안에서 손을 덮친다. 잡힐 확률 = 1 − 데워짐 × B["dmr.quick"] (아침 일찍 잡아야 쉽다).
  놓치면 B["dmr.tail"] 확률로 꼬리만 끊고 달아난다 → "도마뱀 꼬리" (한참 꿈틀거린다), 그 자리를 기억한다 (p.dmr_cut, 저장).
  잡으면 손바닥에서 들여다보다 놓아준다 (기쁨).
- 꼬리가 다시 자란다: 꼬리 끊긴 자리 B["dmr.back"]m 안에 B["dmr.regrow"]일 넘어 다시 오면, 그 도마뱀이 짤막한 새 꼬리를 달고 나온다.
  처음 보면 깨달음 (dmr_regrow, 연대기).
- 기록: dmr_seen, dmr_caught, dmr_tails, dmr_fled, dmr_regrow, dmr_cut.
"""
import math

from ..config import B
from ..terrain import CYCLE, DAY_LEN, GRAVEL, MEADOW, ROCK, dist

TAIL = "도마뱀 꼬리"
SUNNY = (GRAVEL, ROCK, MEADOW)


class DomabaemSystem:
    COMMANDS = {"dmr_grab": ("_cmd_dmr_grab", True)}

    def dmr_on(self):
        tt = self.t % CYCLE
        if tt >= DAY_LEN or tt < DAY_LEN * B["dmr.from"] or tt > DAY_LEN * B["dmr.to"]:
            return False
        if self.weather not in ("clear", "cloudy"):
            return False
        if self.season == "여름":
            return True
        return self.season == "가을" and self.season_day()[0] <= B["dmr.until"]

    def dmr_warm(self):
        """0(아침 굼뜸)~1(한낮 날쌤)."""
        tt = (self.t % CYCLE) / DAY_LEN
        w = max(0.0, min(1.0, (tt - B["dmr.from"]) / max(0.01, B["dmr.ramp"])))
        if self.weather == "cloudy":
            w *= B["dmr.cloudy"]
        return w

    def dmr_see(self):
        return B["dmr.see0"] + self.dmr_warm() * (B["dmr.see1"] - B["dmr.see0"])

    def _step_domabaem(self, dt):
        self._dmr_acc = getattr(self, "_dmr_acc", 0.0) + dt
        if self._dmr_acc < 0.5:
            return
        step, self._dmr_acc = self._dmr_acc, 0.0
        on = self.dmr_on()
        self._dmr_roll = getattr(self, "_dmr_roll", 0.0) + step
        roll = self._dmr_roll >= 10.0
        if roll:
            self._dmr_roll = 0.0
        see = self.dmr_see()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            m = getattr(p, "dmr", None)
            if m:
                d = dist(m[0], m[1], p.x, p.y)
                if not on or self.t >= m[2] or d > B["dmr.lose"]:
                    p.dmr = None
                    continue
                mv = math.hypot(getattr(p, "mx", 0.0), getattr(p, "my", 0.0))
                loud = mv > 0.01 and (getattr(p, "run", False) or mv > B["hunt.sneak_input"])
                if loud and d <= see:
                    p.dmr = None
                    p.dmr_fled = getattr(p, "dmr_fled", 0) + 1
                    p.say("쪼르르! 도마뱀이 눈 깜짝할 새 돌 틈으로 숨었다. 볕에 데워진 도마뱀은 날쌔다 — 살금살금 다가가야지.", "warn")
                continue
            if not on or not roll or self.cell(p.x, p.y) not in SUNNY:
                continue
            cut = getattr(p, "dmr_cut", None)
            again = bool(cut and self.day_no - cut[2] >= B["dmr.regrow"] and dist(cut[0], cut[1], p.x, p.y) <= B["dmr.back"])
            if not again and self.rng.random() >= B["dmr.chance"]:
                continue
            if again and self.rng.random() >= B["dmr.again"]:
                continue
            spot = None
            if again:
                spot = (cut[0], cut[1])
            else:
                for _ in range(6):
                    a = self.rng.random() * 6.283
                    x, y = p.x + math.cos(a) * B["dmr.spawn"], p.y + math.sin(a) * B["dmr.spawn"]
                    if self.cell(x, y) in SUNNY:
                        spot = (x, y)
                        break
            if not spot:
                continue
            face = self.rng.random() * 6.283
            p.dmr = [spot[0], spot[1], self.t + B["dmr.life"], 1 if again else 0, face]
            p.dmr_seen = getattr(p, "dmr_seen", 0) + 1
            if again:
                p.dmr_cut = None
                p.dmr_regrow = getattr(p, "dmr_regrow", 0) + 1
                p.joy = max(getattr(p, "joy", 0.0), B["dmr.joy"])
                p.say("어, 그때 꼬리를 끊고 달아난 그 도마뱀이다! 꼬리 끝이 짤막하고 빛깔이 다르다… 꼬리가 다시 자라고 있었구나!", "good")
                if p.dmr_regrow == 1:
                    self.chr_add(f"{p.name}이(가) 꼬리 끊고 달아났던 도마뱀을 다시 만났다 — 꼬리는 다시 자란다")
            else:
                w = self.dmr_warm()
                mood = "아직 몸이 덜 데워져 굼뜨다. 지금이 기회!" if w < 0.35 else "볕을 잔뜩 쬐어 날쌔 보인다. 살금살금…" if w > 0.7 else "살금살금 다가가 덮쳐 볼까?"
                p.say(f"볕 바른 돌 위에 도마뱀이 납작 엎드려 볕을 쬐고 있다. {mood}", "info")

    def _cmd_dmr_grab(self, p, msg):
        m = getattr(p, "dmr", None)
        if not m:
            return p.say("도마뱀이 안 보인다. 여름 볕 바른 돌밭에서 찾자.") or True
        if dist(m[0], m[1], p.x, p.y) > B["dmr.reach"]:
            return p.say("조금 더 다가가자. 살금살금.") or True
        p.dmr = None
        w = self.dmr_warm()
        if self.rng.random() < 1.0 - w * B["dmr.quick"]:
            p.dmr_caught = getattr(p, "dmr_caught", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["dmr.joy"] * 0.6)
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(p, B["dmr.ease"])
            extra = " 꼬리가 짤막하다 — 새로 자라는 꼬리다." if m[3] else ""
            p.say(f"덮쳤다! 손바닥 안에서 도마뱀이 목을 갸웃거린다. 비늘이 까슬까슬, 배는 따뜻하다.{extra} 한참 들여다보다 돌 위에 놓아주었다.", "good")
            if p.dmr_caught == 1:
                self.chr_add(f"{p.name}이(가) 볕 쬐던 도마뱀을 손으로 덮쳐 잡았다가 놓아주었다")
            return True
        if not m[3] and self.rng.random() < B["dmr.tail"]:
            p.dmr_tails = getattr(p, "dmr_tails", 0) + 1
            p.dmr_cut = [round(m[0], 1), round(m[1], 1), self.day_no]
            p.dmr_wig = self.t + B["dmr.wiggle"]
            p.add(TAIL, 1)
            p.say("잡았다 싶었는데… 손에 남은 건 꼬리뿐! 도마뱀은 꼬리를 끊고 달아났다. 끊긴 꼬리가 손바닥에서 혼자 꿈틀꿈틀한다. 저 도마뱀, 괜찮을까?", "warn")
            return True
        p.dmr_fled = getattr(p, "dmr_fled", 0) + 1
        p.say("손이 닿기 전에 쪼르르 달아났다. 한낮의 도마뱀은 너무 날쌔다. 아침 일찍, 몸이 덜 데워졌을 때 해 보자.", "warn")
        return True

    def dmr_view(self, p):
        """[도마뱀 [x, y, 남은 초, 새 꼬리, 얼굴] 또는 None, 데워짐, 알아채는 거리, 꿈틀 남은 초, 꼬리 끊긴 자리 [x, y, 지난 날] 또는 None]."""
        if p.bot:
            return None
        m = getattr(p, "dmr", None)
        wig = max(0.0, getattr(p, "dmr_wig", 0.0) - self.t)
        cut = getattr(p, "dmr_cut", None)
        if not m and wig <= 0 and not cut:
            return None
        mv = [round(m[0], 2), round(m[1], 2), round(m[2] - self.t), m[3], round(m[4], 2)] if m else None
        return [mv, round(self.dmr_warm(), 2), round(self.dmr_see(), 2), round(wig, 1),
                [cut[0], cut[1], self.day_no - cut[2]] if cut else None]
