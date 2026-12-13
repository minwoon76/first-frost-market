"""종다리 (육백서른일곱째 장 "종다리").

- 봄 맑은 낮(낮의 B["jdr.from"]~B["jdr.to"] 몫), 마을 둘레 풀밭(jdr_field)에 종다리가 산다.
- B["jdr.cycle"]초마다 한 바퀴:
  · 지저귐(0~B["jdr.sing"]초): 풀밭 한 곳(A) 위 하늘 높이 떠서 지지배배 운다.
  · 걸어감(~+B["jdr.walk"]초): A 에 툭 내려앉아 풀 속을 걸어 둥지(B, A 에서 B["jdr.run_min"]~B["jdr.run_max"]m)로 간다.
    종다리는 둥지 곁에 바로 내리지 않는다 — 흔들리는 풀끝만 보인다.
  · 둥지: 나머지 시간은 둥지에 숨어 있다.
- 지켜보기 (_step_jongdari 1초): 걸어가는 동안 B["jdr.see"]m 안에서 흔들림을 반 넘게 지켜보면 둥지 자리를 안다 (jdr_saw).
  흔들림 B["jdr.shy"]m 안으로 다가가 움직이면 놀라 날아가 버린다 (그 바퀴는 끝).
- 둥지 찾기 (jdr_find): 둥지 B["jdr.r"]m 안, 자리를 알 때 하루 한 번. 알 넷 보고 손대지 않고 물러난다.
  외로움 −B["jdr.ease"], 기쁨 B["jdr.joy"]초. 곁 아는 이웃 정 +1. 처음이면 연대기.
  내려앉은 자리(A)만 뒤지면 "여기 둥지는 없다".
- 기록: jdr_finds, jdr_flushed.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, DAY_LEN, CYCLE, MEADOW, dist


class JongdariSystem:
    COMMANDS = {"jdr_find": ("_cmd_jdr_find", True)}

    def jdr_field(self):
        c = getattr(self, "_jdr_cache", None)
        if c is not None:
            return c
        avoid = []
        if hasattr(self, "hlm_spot"):
            avoid.append(self.hlm_spot())
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"jdr:{k}".encode())
            a = math.radians(h % 360)
            r = B["jdr.near"] + (h >> 9) % max(1, int(B["jdr.far"] - B["jdr.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            n = sum(1 for dx in (-8, 0, 8) for dy in (-8, 0, 8) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._jdr_cache = best or (round(CAMP[0] + B["jdr.near"], 1), round(CAMP[1], 1))
        return self._jdr_cache

    def jdr_on(self):
        if self.season != "봄" or self.weather not in ("clear",):
            return False
        tod = self.t % CYCLE
        return DAY_LEN * B["jdr.from"] <= tod <= DAY_LEN * B["jdr.to"]

    def jdr_now(self):
        """(바퀴 열쇠, 단계 0 지저귐·1 걸어감·2 둥지, 단계 진행 0~1, A, B) — 안 나오면 None."""
        if not self.jdr_on():
            return None
        cyc = max(10.0, B["jdr.cycle"])
        tod = self.t % CYCLE
        c = int(tod // cyc)
        el = tod - c * cyc
        key = f"{self.day_no}:{c}"
        fx, fy = self.jdr_field()
        a_pt = None
        for j in range(8):
            h = zlib.crc32(f"jdra:{key}:{j}".encode())
            ang = math.radians(h % 360)
            r = (h >> 9) % max(1, int(B["jdr.spread"]))
            x, y = fx + math.cos(ang) * r, fy + math.sin(ang) * r
            if self.cell(x, y) == MEADOW:
                a_pt = (round(x, 1), round(y, 1))
                break
        a_pt = a_pt or (fx, fy)
        b_pt = None
        for j in range(8):
            h = zlib.crc32(f"jdrb:{key}:{j}".encode())
            ang = math.radians(h % 360)
            r = B["jdr.run_min"] + ((h >> 9) % 100) / 100.0 * max(0.0, B["jdr.run_max"] - B["jdr.run_min"])
            x, y = a_pt[0] + math.cos(ang) * r, a_pt[1] + math.sin(ang) * r
            if self.cell(x, y) == MEADOW:
                b_pt = (round(x, 1), round(y, 1))
                break
        b_pt = b_pt or (round(a_pt[0] + B["jdr.run_min"], 1), a_pt[1])
        sing, walk = B["jdr.sing"], B["jdr.walk"]
        if el < sing:
            return key, 0, el / max(1e-6, sing), a_pt, b_pt
        if el < sing + walk:
            return key, 1, (el - sing) / max(1e-6, walk), a_pt, b_pt
        return key, 2, 1.0, a_pt, b_pt

    def _jdr_rustle(self, a_pt, b_pt, k):
        # 풀 속 걸음은 곧장 가지 않고 갈지자로
        x = a_pt[0] + (b_pt[0] - a_pt[0]) * k
        y = a_pt[1] + (b_pt[1] - a_pt[1]) * k
        dx, dy = b_pt[0] - a_pt[0], b_pt[1] - a_pt[1]
        L = math.hypot(dx, dy) or 1.0
        wob = math.sin(k * math.pi * 3) * 1.2 * (1 - k)
        return round(x - dy / L * wob, 1), round(y + dx / L * wob, 1)

    def _step_jongdari(self, dt):
        self._jdr_acc = getattr(self, "_jdr_acc", 0.0) + dt
        if self._jdr_acc < 1.0:
            return
        step, self._jdr_acc = self._jdr_acc, 0.0
        now = self.jdr_now()
        if not now:
            return
        key, ph, k, a_pt, b_pt = now
        if getattr(self, "jdr_gone", None) == key:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            last = getattr(p, "_jdr_last", None)
            p._jdr_last = (p.x, p.y)
            if ph != 1:
                continue
            moved = last is not None and dist(last[0], last[1], p.x, p.y) > 0.3
            rx, ry = self._jdr_rustle(a_pt, b_pt, k)
            d = dist(rx, ry, p.x, p.y)
            if d <= B["jdr.shy"] and moved:
                self.jdr_gone = key
                p.jdr_flushed = getattr(p, "jdr_flushed", 0) + 1
                p.say("푸드득! 풀 속을 걷던 종다리가 놀라 날아가 버렸다. 너무 다가갔다. 다음엔 멀찍이서 풀끝만 보자.", "warn")
                return
            if d <= B["jdr.see"]:
                if getattr(p, "_jdr_wkey", None) != key:
                    p._jdr_wkey, p._jdr_wt = key, 0.0
                p._jdr_wt += step
                if p._jdr_wt >= B["jdr.walk"] * 0.5 and getattr(p, "jdr_saw", None) != key:
                    p.jdr_saw = key
                    p.say("내려앉은 자리에서 풀끝이 살랑살랑… 저쪽으로 걸어간다. 흔들림이 멈춘 곳, 거기가 둥지다!", "good")

    def _cmd_jdr_find(self, p, msg):
        now = self.jdr_now()
        if not now:
            return p.say("종다리는 봄 맑은 낮에 풀밭에서 운다.")
        if getattr(p, "jdr_day", None) == self.day_no:
            return p.say("오늘은 둥지를 봤다. 자꾸 가면 어미가 둥지를 버린다.")
        key, ph, k, a_pt, b_pt = now
        if ph != 2 or getattr(self, "jdr_gone", None) == key:
            return p.say("종다리가 아직 하늘에 있다. 내려앉아 걸어가는 풀끝을 멀찍이서 지켜보자.")
        if dist(b_pt[0], b_pt[1], p.x, p.y) > B["jdr.r"]:
            if dist(a_pt[0], a_pt[1], p.x, p.y) <= B["jdr.r"] + 1:
                return p.say("내려앉은 자리를 뒤졌는데 둥지가 없다. 종다리는 둥지 곁에 바로 안 내리고 풀 속을 걸어서 간다.", "warn")
            return p.say("이 언저리는 아니다. 흔들림이 멈춘 곳을 찾자.")
        if getattr(p, "jdr_saw", None) != key:
            return p.say("어디가 어딘지 모르겠다. 종다리가 내려앉아 걷는 걸 지켜봐야 안다.")
        p.jdr_day = self.day_no
        p.jdr_finds = getattr(p, "jdr_finds", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["jdr.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["jdr.ease"])
        p.say("풀포기 밑 오목한 둥지에 갈색 점박이 알이 넷. 어미가 하늘로 솟구쳐 지지배배 운다. 손대지 않고 살며시 물러났다.", "good")
        if p.jdr_finds == 1:
            self.chr_add(f"{p.name}이(가) 풀밭에서 종다리 둥지를 찾았다")
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= 10:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say("쉿, 알 만지면 안 돼. 어미가 다신 안 온대.")
                break

    def jdr_view(self, p):
        """[ax, ay, 단계, 진행, 흔들림 x, y, 둥지 x, y(알 때만), 오늘 찾았나, 날아갔나] — B["jdr.show"]m 안."""
        if p.bot:
            return None
        now = self.jdr_now()
        if not now:
            return None
        key, ph, k, a_pt, b_pt = now
        if dist(a_pt[0], a_pt[1], p.x, p.y) > B["jdr.show"]:
            return None
        rx, ry = self._jdr_rustle(a_pt, b_pt, k) if ph == 1 else (None, None)
        saw = getattr(p, "jdr_saw", None) == key
        return [a_pt[0], a_pt[1], ph, round(k, 2), rx, ry, b_pt[0] if saw else None, b_pt[1] if saw else None,
                1 if getattr(p, "jdr_day", None) == self.day_no else 0, 1 if getattr(self, "jdr_gone", None) == key else 0]
