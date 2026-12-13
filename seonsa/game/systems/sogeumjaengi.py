"""소금쟁이 (육백마흔일곱째 장 "소금쟁이").

- 여름 낮, 비가 오지 않으면 고인 물 위에 소금쟁이가 미끄러진다.
  강가 웅덩이 하나(CAMP 에서 강을 따라 B["sgj.y"]m, 서쪽 둑 안쪽)와 둠벙·연못이 소금쟁이 물이다.
- 물 톡톡 (sgj_tap): 웅덩이 B["sgj.r"]m 안에서 풀줄기로 물낯을 톡톡 친다. 하루 B["sgj.taps"]번.
  물결을 먹잇감으로 알고 소금쟁이들이 쪼르르 몰려온다 (몇 마리 오나는 굴림).
  기쁨, 외로움 −B["sgj.ease"]. 곁(B["sgj.pair"]m) 아는 이웃이 있으면 같이 웃고 정 +1 (하루 한 번).
- 처음 본 사람은 소금쟁이 사는 물을 안다 (sgj_seen, 저장): 여름에 그 물 B["sgj.zone"]m 안이면
  소금쟁이가 물낯에 떨어진 장구벌레·날벌레를 잡아먹어 모기가 B["sgj.mosq"]배로만 문다 (mosquito, sgj_mosq).
- 비가 오면 소금쟁이는 풀숲으로 숨는다.
- 기록: sgj_seen, sgj_taps, sgj_most.
"""
import zlib

from ..config import B
from ..terrain import CAMP, CYCLE, DAY_LEN, WATER, dist, river_x, river_w

POOLS = ("둠벙", "연못")


class SogeumjaengiSystem:
    COMMANDS = {"sgj_tap": ("_cmd_sgj_tap", True)}

    def sgj_pool(self):
        """(웅덩이 x, y, 설 x, y) — 강 서쪽 둑 안쪽 고인 물."""
        c = getattr(self, "_sgj_pool_c", None)
        if c and c[0] == B["sgj.y"]:
            return c[1]
        y = CAMP[1] + B["sgj.y"]
        edge = river_x(y) - river_w(y) / 2
        px, sx = edge + 1.6, edge - 2.4
        for _ in range(8):
            if self.cell(sx, y) != WATER:
                break
            sx -= 1.0
        r = (round(px, 1), round(float(y), 1), round(sx, 1), round(float(y), 1))
        self._sgj_pool_c = (B["sgj.y"], r)
        return r

    def sgj_here(self):
        return (self.season == "여름" and (self.t % CYCLE) < DAY_LEN and self.dark < 0.4
                and self.weather not in ("rain", "storm"))

    def _sgj_pools(self):
        """[(물 x, y, 설 x, y)] — 강가 웅덩이 + 둠벙·연못."""
        out = [self.sgj_pool()]
        for s in self.structs.values():
            if s.kind in POOLS:
                out.append((s.x, s.y, s.x, s.y + 2.2))
        return out

    def _sgj_near(self, p, r):
        best = None
        for q in self._sgj_pools():
            d = min(dist(q[0], q[1], p.x, p.y), dist(q[2], q[3], p.x, p.y))
            if d <= r and (best is None or d < best[0]):
                best = (d, q)
        return best

    def _sgj_mate(self, p):
        best = None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["sgj.pair"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _sgj_left(self, p):
        if getattr(p, "sgj_day", None) != self.day_no:
            return int(B["sgj.taps"])
        return max(0, int(B["sgj.taps"]) - getattr(p, "sgj_n", 0))

    def _cmd_sgj_tap(self, p, msg):
        if self.season != "여름":
            return p.say("소금쟁이는 여름 고인 물에 산다.") or True
        if self.weather in ("rain", "storm"):
            return p.say("빗방울에 물낯이 어지럽다. 소금쟁이들은 풀숲에 숨었다.") or True
        if not self.sgj_here():
            return p.say("소금쟁이는 해 있을 때 물 위를 미끄러진다.") or True
        near = self._sgj_near(p, B["sgj.r"])
        if not near:
            return p.say("고인 물가(강가 웅덩이·둠벙·연못)로 가자.") or True
        if self._sgj_left(p) <= 0:
            return p.say("소금쟁이들이 이제 속지 않는다. 내일 또 하자.") or True
        if getattr(p, "sgj_day", None) != self.day_no:
            p.sgj_day, p.sgj_n = self.day_no, 0
        p.sgj_n += 1
        p.sgj_tap_t = self.t
        n = 2 + zlib.crc32(f"sgj:{p.id}:{self.day_no}:{p.sgj_n}".encode()) % 5
        p.sgj_taps = getattr(p, "sgj_taps", 0) + 1
        p.sgj_most = max(getattr(p, "sgj_most", 0), n)
        p.joy = max(getattr(p, "joy", 0.0), B["sgj.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["sgj.ease"])
        first = not getattr(p, "sgj_seen", 0)
        p.sgj_seen = 1
        p.say(f"풀줄기로 물낯을 톡톡. 동그란 물결이 번지자 소금쟁이 {n}마리가 쪼르르 미끄러져 온다. 발이 물에 안 빠진다!", "good")
        o = self._sgj_mate(p)
        if o and getattr(o, "sgj_with", None) != (p.id, self.day_no):
            o.sgj_with = (p.id, self.day_no)
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(o, B["sgj.ease"])
            o.say("하하, 속았다 속았어! 먹이인 줄 알고 몰려오네.")
        if first:
            p.say("소금쟁이가 사는 물엔 물낯에 떨어진 장구벌레·날벌레가 남아나지 않는다. 이 물가는 모기가 덜하겠다.")
            self.chr_add(f"{p.name}이(가) 웅덩이에서 소금쟁이를 불러 모았다")
        return True

    def sgj_mosq(self, p):
        if self.season != "여름" or not getattr(p, "sgj_seen", 0):
            return 1.0
        return B["sgj.mosq"] if self._sgj_near(p, B["sgj.zone"]) else 1.0

    def sgj_view(self, p):
        """[물 x, y, 설 x, y, 소금쟁이 있나, 오늘 남은 톡톡, 곁인가, 막 쳤나(6초)] — B["sgj.show"]m 안 가장 가까운 물."""
        if p.bot or self.season != "여름":
            return None
        near = self._sgj_near(p, B["sgj.show"])
        if not near:
            return None
        q = near[1]
        tap = 1 if self.t - getattr(p, "sgj_tap_t", -99.0) < 6.0 else 0
        return [q[0], q[1], q[2], q[3], 1 if self.sgj_here() else 0, self._sgj_left(p),
                1 if near[0] <= B["sgj.r"] else 0, tap]
