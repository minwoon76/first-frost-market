"""기차놀이 (육백아흔두째 장 "기차놀이").

- 곁(B["gcn.gather"]m)에 아는 이웃(봇)이 B["gcn.need"]명 넘게 있으면 낮에 기차놀이를 한다 (gcn_start, 하루 B["gcn.max"]판).
  내가 기관차, 이웃 아이들이 앞사람 어깨를 잡고 줄줄이 객차가 된다 (그림으로만 있는 아이들).
  객차는 내가 지나온 길을 그대로 따라온다: 앞 칸과 B["gcn.gap"]m 사이.
- 빈터 둘레에 역 셋 (솔밭역·냇가역·바위역)이 생긴다. 차례로 들렀다가 종점 (우리 마을역: 처음 자리, 불가·집 곁이면 곁 빈터)에 오면 이긴다 (B["gcn.len"]초 안에).
  역에 설 때마다 (B["gcn.reach"]m 안) 아이 하나가 더 올라탄다 → 기차가 길어진다.
- 내 기차 꼬리에 부딪히면 (B["gcn.hit"]m, 앞 두 칸 빼고) "꽝!" 엉켜서 진다. 길게 휘돌아 가야 한다.
- 뛰면 기차가 너무 빨라 맨 끝 아이 손이 떨어진다 (B["gcn.run_drop"]초 뛸 때마다 한 칸). 다 떨어지면 진다.
- 판에서 B["gcn.away"]m 넘게 벗어나도 끝. p.gcn 은 저장하지 않는다. 기록: gcn_games, gcn_wins, gcn_crash, gcn_best(가장 긴 기차).
"""
import math
import zlib

from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist

STATIONS = ("솔밭역", "냇가역", "바위역")
HOME = "우리 마을역"


class GichanoriSystem:
    COMMANDS = {"gcn_start": ("_cmd_gcn_start", True)}

    def _gcn_mates(self, p):
        return [o for o in self.people.values() if o is not p and o.bot and o.alive and o.active and o.id in p.known
                and dist(o.x, o.y, p.x, p.y) <= B["gcn.gather"]]

    def _gcn_left(self, p):
        return int(B["gcn.max"]) - (getattr(p, "gcn_today", 0) if getattr(p, "gcn_day", None) == self.day_no else 0)

    def _cmd_gcn_start(self, p, msg):
        if getattr(p, "gcn", None):
            return p.say("벌써 기차가 달리고 있다! 칙칙폭폭.") or True
        if getattr(p, "kdg", None):
            return p.say("꼭두각시 놀음판을 벌이는 중이다. 끝나고 하자.") or True
        if self.t % CYCLE >= DAY_LEN:
            return p.say("밤엔 못 논다. 낮에 하자.") or True
        if self._gcn_left(p) <= 0:
            return p.say("오늘은 기차를 실컷 몰았다. 내일 또 하자.") or True
        mates = self._gcn_mates(p)
        if len(mates) < int(B["gcn.need"]):
            return p.say(f"기차놀이는 여럿이 해야 한다. 아는 이웃 {int(B['gcn.need'])}명은 곁에 있어야지.") or True
        a0 = (zlib.crc32(f"gcn:{p.id}:{getattr(p, 'gcn_games', 0) + 1}".encode()) % 628) / 100.0
        fires = [(f.x, f.y) for f in getattr(self, "fires", {}).values()]

        def clear(x, y):
            return (all(dist(o.x, o.y, x, y) > B["gcn.clear"] for o in self.structs.values())
                    and all(dist(fx, fy, x, y) > B["gcn.clear"] for fx, fy in fires) and self.cell(x, y) not in ("w", "c"))
        st = None
        for j in range(24):   # 역 셋이 설 빈터 (집·불가·물에서 떨어진 곳)
            r = B["gcn.ring"] + (j // 8) * 2.0
            a = a0 + (j % 8) * 0.785
            cand = [[round(p.x + math.cos(a + k * 2.094) * r, 2), round(p.y + math.sin(a + k * 2.094) * r, 2)] for k in range(3)]
            home = (p.x, p.y) if clear(p.x, p.y) else (p.x + math.cos(a - 1.047) * r * 0.55, p.y + math.sin(a - 1.047) * r * 0.55)   # 종점: 선 자리가 불가·집 곁이면 바위역과 솔밭역 사이 빈터
            if all(clear(x, y) for x, y in cand) and clear(*home):
                st = cand
                break
        if st is None:
            return p.say("기차가 달릴 빈터가 없다. 집이며 불가에서 좀 떨어진 너른 데로 가서 하자.") or True
        if getattr(p, "gcn_day", None) != self.day_no:
            p.gcn_day, p.gcn_today = self.day_no, 0
        p.gcn_today += 1
        p.gcn_games = getattr(p, "gcn_games", 0) + 1
        cars = min(len(mates), int(B["gcn.cars"]))
        p.gcn = {"hx": home[0], "hy": home[1], "st": st, "next": 0, "cars": cars, "trail": [[p.x, p.y]],
                 "until": self.t + B["gcn.len"], "run": 0.0, "mates": [o.id for o in mates[:cars]], "best": cars}
        p.say(f"\"기차 놀이 하자! 내가 기관차!\" 아이들이 줄줄이 어깨를 잡았다 ({cars}칸). 솔밭역·냇가역·바위역 들렀다 우리 마을역으로! 칙칙폭폭~ 꼬리에 부딪히지 말자.", "good")
        return True

    def _gcn_cars(self, g, real=False):
        """지나온 길을 따라 칸마다 B["gcn.gap"]m 뒤 자리 (real 이면 길 위에 놓인 칸만)."""
        out, need, acc = [], B["gcn.gap"], 0.0
        tr = g["trail"]
        i = len(tr) - 1
        want = need
        while i > 0 and len(out) < g["cars"]:
            x1, y1 = tr[i]
            x0, y0 = tr[i - 1]
            seg = math.hypot(x1 - x0, y1 - y0)
            if acc + seg >= want:
                k = (want - acc) / seg if seg > 0 else 0.0
                out.append([x1 + (x0 - x1) * k, y1 + (y0 - y1) * k])
                want += need
                continue
            acc += seg
            i -= 1
        if real:
            return out
        while len(out) < g["cars"]:   # 아직 길이 짧으면 맨 끝에 모여 선다
            out.append(list(tr[0]))
        return out

    def _gcn_end(self, p, won, why):
        g = p.gcn
        p.gcn = None
        p.gcn_result = (1 if won else 0, self.t, round(g["hx"], 1), round(g["hy"], 1))
        p.gcn_best = max(getattr(p, "gcn_best", 0), g["best"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["gcn.ease"] if won else B["gcn.ease"] * 0.4)
        if won:
            p.gcn_wins = getattr(p, "gcn_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["gcn.joy"])
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["gcn.hyang"])
            if p.gcn_wins == 1:
                self.chr_add(f"{p.name}이(가) 이웃 아이들을 줄줄이 태우고 기차놀이로 마을을 한 바퀴 돌았다")
        p.say(why, "good" if won else "")
        for oid in g["mates"]:
            o = self.people.get(oid)
            if o and o.alive and o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (1 if won else 0)
        o = self.people.get(g["mates"][0]) if g["mates"] else None
        if o and o.alive:
            o.say("칙칙폭폭! 또 하자!" if won else "깔깔, 기차가 엉켰다!")

    def _step_gichanori(self, dt):
        for p in self.people.values():
            g = getattr(p, "gcn", None)
            if not g:
                continue
            if not p.alive or not p.active or self.t % CYCLE >= DAY_LEN:
                p.gcn = None
                continue
            if dist(p.x, p.y, g["hx"], g["hy"]) > B["gcn.away"]:
                self._gcn_end(p, False, "너무 멀리 왔다. 아이들이 \"어디까지 가!\" 하고 손을 놓았다. 기차놀이 끝.")
                continue
            if self.t >= g["until"]:
                self._gcn_end(p, False, "해가 기울도록 역을 다 못 돌았다. 아이들이 지쳐 주저앉았다. 다음엔 더 빨리!")
                continue
            tr = g["trail"]
            if dist(tr[-1][0], tr[-1][1], p.x, p.y) >= 0.25:
                tr.append([p.x, p.y])
                keep = int((g["cars"] + 2) * B["gcn.gap"] / 0.25) + 8
                if len(tr) > keep:
                    del tr[:len(tr) - keep]
            cars = self._gcn_cars(g, True)
            if any(dist(cx, cy, p.x, p.y) <= B["gcn.hit"] for cx, cy in cars[2:]):
                p.gcn_crash = getattr(p, "gcn_crash", 0) + 1
                self._gcn_end(p, False, "꽝! 기관차가 제 꼬리를 들이받았다. 기차가 뒤엉켜 다 같이 넘어졌다. 깔깔… 크게 휘돌아 가야지.")
                continue
            if getattr(p, "run", False) and math.hypot(getattr(p, "mx", 0.0), getattr(p, "my", 0.0)) > 0.01:
                g["run"] += dt
                if g["run"] >= B["gcn.run_drop"]:
                    g["run"] = 0.0
                    g["cars"] -= 1
                    if g["cars"] <= 0:
                        self._gcn_end(p, False, "너무 빨리 달렸다! 아이들 손이 다 떨어졌다. 기관차 혼자 남았다.")
                        continue
                    p.say("너무 빠르다! 맨 끝 아이 손이 떨어졌다. 천천히, 칙칙폭폭.", "warn")
            n = g["next"]
            tx, ty = (g["st"][n] if n < 3 else (g["hx"], g["hy"]))
            if dist(tx, ty, p.x, p.y) <= B["gcn.reach"] and (n < 3 or len(tr) > 10):
                if n < 3:
                    g["next"] += 1
                    g["cars"] = min(g["cars"] + 1, int(B["gcn.cars"]) + 3)
                    g["best"] = max(g["best"], g["cars"])
                    nxt = STATIONS[n + 1] if n < 2 else HOME
                    p.say(f"\"{STATIONS[n]}! {STATIONS[n]}입니다~\" 아이 하나가 더 올라탔다 ({g['cars']}칸). 다음은 {nxt}!", "info")
                else:
                    self._gcn_end(p, True, f"\"{HOME}! 종점입니다~\" 칙칙폭폭, 다 돌았다! 아이들이 깔깔 웃으며 손뼉을 친다. 지하철 타던 아침이 아득하다.")

    def gcn_view(self, p):
        """[단계(-2 할 수 있음, 1 하는 중, 3 끝), 객차 [[x, y]], 역 [[x, y, 지났나]], 다음 역 차례(3 이면 처음 자리로),
        처음 자리 [x, y], 남은 초, 결과, 오늘 남은 판, 곁 이웃 수, 다음 목표 [x, y]]."""
        if p.bot:
            return None
        left = self._gcn_left(p)
        g = getattr(p, "gcn", None)
        if g:
            n = g["next"]
            tgt = g["st"][n] if n < 3 else [round(g["hx"], 2), round(g["hy"], 2)]
            return [1, [[round(x, 2), round(y, 2)] for x, y in self._gcn_cars(g)], [[s[0], s[1], 1 if i < n else 0] for i, s in enumerate(g["st"])], n,
                    [round(g["hx"], 2), round(g["hy"], 2)], round(max(0.0, g["until"] - self.t)), None, left, 0, tgt]
        res = getattr(p, "gcn_result", None)
        if res and self.t - res[1] < 4.0:
            return [3, [], [], 0, [res[2], res[3]], 0, res[0], left, 0, None]
        if self.t % CYCLE >= DAY_LEN or left <= 0 or getattr(p, "kdg", None):
            return None
        n = len(self._gcn_mates(p))
        if n < int(B["gcn.need"]):
            return None
        return [-2, [], [], 0, None, 0, None, left, n, None]
