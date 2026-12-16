"""고추잠자리 (백여든넷째 장 "고추잠자리").

- 가을 낮(어둠 0.3 아래)이면 사람 곁 풀밭에 고추잠자리 떼가 맴돈다 (사람마다 30m 안 B["jamjari.per"]떼, 저장 안 함, 스냅샷 "jj").
- 잠자리 떼는 하늘 높이 날다가, 날이 흐려 비가 오려 하면 낮게 난다 (low = 흐림·비). 그림도 높이가 바뀐다.
- 잠자리 보기(jamjari_watch, 떼 B["jamjari.watch_r"]m 안): 낮게 날면 "곧 비가 온다", 높으면 "당분간 맑다"고 날씨를 읽는다
  (B["jamjari.watch_gap"]초에 한 번). 기록 jj_reads, jj_rain(비를 맞힌 번).
- 매미채(180장)로 잡기(jamjari_catch{i}, B["jamjari.reach"]m, B["jamjari.catch"] 확률): **잠자리** 한 마리. 잠자리도 물고기 미끼가 된다 (maemi.py).
- 기록: jj_caught, jj_reads, jj_rain.
"""
import math

from ..config import B
from ..terrain import dist

NET, BUG = "매미채", "잠자리"


class JamjariSystem:
    COMMANDS = {
        "jamjari_catch": ("_cmd_jamjari_catch", True),
        "jamjari_watch": ("_cmd_jamjari_watch", True),
    }

    def init_jamjari(self):
        self.jj_swarms = {}   # id -> [x, y, n]
        self._jj_acc = 0.0
        self._jj_next = 1

    def jj_day(self):
        return self.season == "가을" and self.dark < 0.3 and self.weather != "storm"

    def jj_low(self):
        return self.weather in ("cloudy", "rain")

    def _step_jamjari(self, dt):
        if not hasattr(self, "jj_swarms"):
            self.init_jamjari()
        self._jj_acc += dt
        if self._jj_acc < 2.0:
            return
        self._jj_acc = 0.0
        if not self.jj_day():
            self.jj_swarms.clear()
            return
        humans = [p for p in self.people.values() if p.alive and p.present and not p.bot and not p.downed]
        for sid, s in list(self.jj_swarms.items()):
            if not any(dist(p.x, p.y, s[0], s[1]) < 60 for p in humans):
                del self.jj_swarms[sid]
            else:   # 맴돈다
                s[0] += self.rng.uniform(-0.6, 0.6)
                s[1] += self.rng.uniform(-0.6, 0.6)
        for p in humans:
            if len(self.jj_swarms) >= B["jamjari.max"]:
                break
            if self.in_shelter(p.x, p.y):
                continue
            near = sum(1 for s in self.jj_swarms.values() if dist(p.x, p.y, s[0], s[1]) < 30)
            if near >= B["jamjari.per"]:
                continue
            a, k = self.rng.uniform(0, math.tau), self.rng.uniform(5.0, 14.0)
            x, y = p.x + math.cos(a) * k, p.y + math.sin(a) * k
            if self.cell(x, y) != self.cell(p.x, p.y):
                continue
            sid = self._jj_next
            self._jj_next += 1
            self.jj_swarms[sid] = [x, y, self.rng.randint(3, 6)]
            if getattr(p, "jj_told", -1) != self.day_no:
                p.jj_told = self.day_no
                p.out.append({"k": "good", "m": "빨간 고추잠자리 떼가 풀밭 위를 맴돈다. 가을이 깊었다." + (" 낮게 나는 걸 보니 비가 오려나." if self.jj_low() else "")})

    def jj_view(self, vx, vy):
        low = self.jj_low()
        return [[sid, round(s[0], 1), round(s[1], 1), s[2], low] for sid, s in self.jj_swarms.items()
                if vx is None or (abs(s[0] - vx) < 90 and abs(s[1] - vy) < 90)]

    def _jj_near(self, p, r, sid=None):
        if not hasattr(self, "jj_swarms"):
            return None
        if sid is not None:
            s = self.jj_swarms.get(sid)
            return (sid, s) if s and dist(s[0], s[1], p.x, p.y) <= r else None
        best = min(((k, s) for k, s in self.jj_swarms.items()), key=lambda e: dist(e[1][0], e[1][1], p.x, p.y), default=None)
        return best if best and dist(best[1][0], best[1][1], p.x, p.y) <= r else None

    def _cmd_jamjari_watch(self, p, msg):
        if not self._jj_near(p, B["jamjari.watch_r"]):
            return p.say("잠자리 떼 곁에서 어떻게 나는지 살펴보자.")
        if self.t < getattr(p, "jj_watch_at", -1e9) + B["jamjari.watch_gap"]:
            return p.say("방금 살폈다. 조금 있다가 다시 보자.")
        p.jj_watch_at = self.t
        p.jj_reads = getattr(p, "jj_reads", 0) + 1
        if self.jj_low():
            p.jj_rain = getattr(p, "jj_rain", 0) + 1
            p.say("잠자리가 땅에 닿을 듯 낮게 난다. 날개가 눅눅해졌다는 뜻, 곧 비가 온다. 널어 둔 것을 걷고 밭을 덮자.", "warn")
        else:
            p.say("잠자리가 하늘 높이 맴돈다. 당분간 비는 없겠다. 빨래도 곡식도 내다 널자.", "good")
        return True

    def _cmd_jamjari_catch(self, p, msg):
        if not p.has(NET):
            return p.say("잠자리채가 없다. 매미채로도 잡을 수 있다.")
        try:
            sid = int(msg.get("i"))
        except (TypeError, ValueError):
            sid = None
        hit = self._jj_near(p, B["jamjari.reach"], sid)
        if not hit:
            return p.say("잠자리 떼 곁으로 살금살금 다가가자.")
        sid, s = hit
        if self.rng.random() >= B["jamjari.catch"]:
            p.say("휙! 잠자리가 쌩 하고 비켜 갔다. 눈이 커서 다 보나 보다.")
            return True
        if p.add(BUG) <= 0:
            return p.say("가방이 꽉 찼다.")
        s[2] -= 1
        if s[2] <= 0:
            self.jj_swarms.pop(sid, None)
        p.jj_caught = getattr(p, "jj_caught", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), 70.0)
        p.out.append({"k": "got", "m": "+잠자리", "item": BUG})
        p.say("잡았다! 빨간 고추잠자리가 날개를 파르르 떤다. 어릴 적 생각이 난다. 물고기 미끼로도 쓴다.", "good")
        return True
