"""수렁 (오백마흔아홉째 장 "수렁").

- 강둑 군데군데(강을 따라 B["srg.gap"]m 마다, 열차 칸·처음 불 자리에서 B["srg.safe"]m 밖) 진흙 수렁이 숨어 있다 (_srg_bogs,
  땅 모양으로 늘 같은 자리, 반지름 3~5m). 겉보기엔 그냥 젖은 땅이다.
- 수렁에 들어서면 발이 빠진다: 깊이 p.srg(0~100)가 초마다 B["srg.sink"] (허우적대며 움직이면 +B["srg.thrash"]) 오른다.
  비 온 지 하루 안이면 B["srg.wet"]배. 깊을수록 걸음이 느리고(1 - 깊이/100), 100이면 꼼짝 못 한다.
- 빠져나오는 법:
  · 몸 눕혀 기기 (srg_lie): 허우적대지 않고 몸을 넓게 펴면 깊이가 초마다 B["srg.lie_rise"]씩 줄고 B["srg.crawl"]배로 기어 나갈 수 있다.
  · 곁(B["srg.help_r"]m)의 주민은 깊이 B["srg.help_at"] 넘게 빠진 걸 보면 B["srg.bot_secs"]초 뒤 장대를 내밀어 끌어낸다 (srg_saved).
  · 아무도 없으면 꼼짝 못 한 채 B["srg.self_secs"]초를 버둥대다 기진맥진해 겨우 빠져나온다 (기운 0, 고단함 +B["srg.tired"]).
- 한 번 빠진 수렁은 기억한다 (srg_known): 땅에 "수렁" 말뚝이 보인다. 모르는 수렁은 희미한 젖은 땅으로만 보인다.
- 기록: srg(깊이), srg_n, srg_known, srg_out(스스로), srg_saved(주민 도움), srg_stuck(꼼짝 못 한 번).
"""
import math
import zlib

from ..config import B
from ..core import CYCLE
from ..terrain import CAMP, CLIFF, WATER, WRECK, H, dist, river_w, river_x


class SurungSystem:
    COMMANDS = {"srg_lie": ("_cmd_srg_lie", True)}

    def _srg_bogs(self):
        bogs = getattr(self, "_srg_cache", None)
        if bogs is not None:
            return bogs
        bogs = []
        gap = max(30.0, B["srg.gap"])
        y = gap * 0.5
        while y < H:
            h = zlib.crc32(f"srg{int(y)}".encode())
            side = 1 if h & 1 else -1
            off = river_w(y) / 2 + 5 + (h >> 3) % 6
            x = river_x(y) + side * off
            r = 3.0 + ((h >> 9) % 5) * 0.5
            if (dist(x, y, WRECK[0], WRECK[1]) > B["srg.safe"] and dist(x, y, CAMP[0], CAMP[1]) > B["srg.safe"]
                    and self.cell(x, y) not in (WATER, CLIFF)):
                bogs.append((round(x, 1), round(y, 1), r))
            y += gap
        self._srg_cache = bogs
        return bogs

    def _srg_in(self, p):
        for i, (x, y, r) in enumerate(self._srg_bogs()):
            if dist(x, y, p.x, p.y) <= r:
                return i
        return None

    def srg_speed(self, p):
        d = getattr(p, "srg", 0.0)
        if p.bot or d <= 0:
            return 1.0
        if getattr(p, "srg_lie", 0):
            return B["srg.crawl"]
        return 0.0 if d >= 100 else max(0.08, 1.0 - d / 100.0)

    def _srg_wet(self):
        return B["srg.wet"] if self.weather in ("rain", "storm") or self.t - getattr(self, "last_rain", -1e9) < CYCLE else 1.0

    def _srg_pull_out(self, p, i):
        x, y, r = self._srg_bogs()[i]
        a = math.atan2(p.y - y, p.x - x) if (p.x, p.y) != (x, y) else 0.0
        p.x, p.y = x + math.cos(a) * (r + 1.0), y + math.sin(a) * (r + 1.0)
        p.srg, p.srg_lie, p.srg_wait, p.srg_stuck_t = 0.0, 0, 0.0, 0.0

    def _step_surung(self, dt):
        self._srg_t = getattr(self, "_srg_t", 0.0) + dt
        if self._srg_t < 0.5:
            return
        step, self._srg_t = self._srg_t, 0.0
        for p in self.people.values():
            if p.bot or not p.alive or p.downed:
                continue
            last = getattr(p, "_srg_last", None)
            moved = last is not None and dist(last[0], last[1], p.x, p.y) > 0.05
            p._srg_last = (p.x, p.y)
            i = self._srg_in(p)
            d = getattr(p, "srg", 0.0)
            if i is None:
                if d > 0:
                    p.srg = 0.0
                    p.srg_lie = 0
                    p.srg_out = getattr(p, "srg_out", 0) + 1
                    p.say("철퍽… 겨우 단단한 땅을 밟았다. 온몸이 진흙투성이다.", "good")
                continue
            if d <= 0:
                p.srg_n = getattr(p, "srg_n", 0) + 1
                known = list(getattr(p, "srg_known", None) or [])
                if i not in known:
                    known.append(i)
                    p.srg_known = known
                p.srg_wait = 0.0
                p.srg_stuck_t = 0.0
                p.say("발이 푹! 진흙 수렁이다. 허우적대면 더 빠진다. 몸을 눕혀 기어 나가자!", "warn")
            if getattr(p, "srg_lie", 0):
                p.srg = max(0.5, d - B["srg.lie_rise"] * step)
            else:
                p.srg = min(100.0, d + (B["srg.sink"] + (B["srg.thrash"] if moved else 0.0)) * self._srg_wet() * step)
            if p.srg >= 100.0:
                if getattr(p, "srg_stuck_t", 0.0) == 0.0:
                    p.srg_stuck = getattr(p, "srg_stuck", 0) + 1
                    p.say("허리까지 빠져 꼼짝도 못 한다! 사람 살려! (몸을 눕혀야 한다)", "warn")
                p.srg_stuck_t = getattr(p, "srg_stuck_t", 0.0) + step
                if p.srg_stuck_t >= B["srg.self_secs"]:
                    self._srg_pull_out(p, i)
                    p.stamina = 0.0
                    if hasattr(self, "_mom_set"):
                        self._mom_set(p, getattr(p, "fatigue", 0.0) + B["srg.tired"])
                    p.srg_out = getattr(p, "srg_out", 0) + 1
                    p.say("한참을 버둥대다 풀뿌리를 붙잡고 겨우 기어 나왔다. 기운이 하나도 없다…", "warn")
                    continue
            if p.srg >= B["srg.help_at"]:
                bots = [o for o in self.people.values() if o.bot and o.alive and o.active and not o.downed
                        and dist(o.x, o.y, p.x, p.y) <= B["srg.help_r"]]
                if bots:
                    p.srg_wait = getattr(p, "srg_wait", 0.0) + step
                    if p.srg_wait >= B["srg.bot_secs"]:
                        o = min(bots, key=lambda o: dist(o.x, o.y, p.x, p.y))
                        self._srg_pull_out(p, i)
                        p.srg_saved = getattr(p, "srg_saved", 0) + 1
                        p.say(f"{o.name}이(가) 긴 장대를 내밀었다. \"잡아! 하나, 둘, 셋!\" 쑥 뽑혀 나왔다. 살았다…", "good")

    def _cmd_srg_lie(self, p, msg):
        if getattr(p, "srg", 0.0) <= 0:
            return p.say("빠진 데가 없다.") or True
        p.srg_lie = 0 if getattr(p, "srg_lie", 0) else 1
        p.say("허우적대지 않고 몸을 넓게 눕혔다. 천천히, 천천히 기어 나가자." if p.srg_lie else "다시 일어섰다. (발이 빠진다)", "info")
        return True

    def srg_view(self, p):
        if p.bot:
            return None
        known = set(getattr(p, "srg_known", None) or [])
        near = [[i, x, y, r, 1 if i in known else 0] for i, (x, y, r) in enumerate(self._srg_bogs()) if dist(x, y, p.x, p.y) <= 90]
        d = getattr(p, "srg", 0.0)
        return {"bogs": near, "d": round(d), "lie": 1 if getattr(p, "srg_lie", 0) else 0, "wet": 1 if self._srg_wet() > 1 else 0}
