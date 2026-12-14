"""업구렁이 (칠백스물일곱째 장 "업구렁이").

"업이 나가면 집안이 기운다."
- 여름·가을, 곡식 든 내 창고 밑 돌 틈에 날마다 B["gry.chance"] 확률로 누런 구렁이가 똬리를 튼다
  (창고 inv "업구렁이" = 온 날). 독 없는 순한 뱀이지만 처음 보면 기겁한다.
- 그냥 두면 B["gry.stay"]일 뒤 제 갈 데로 간다. 그동안 쥐가 B["gry.mice"]배로 준다 (grainjar → gry_mice).
- 모시기 (gry_offer): 창고 곁(B["gry.r"]m)에서 알 1이나 막걸리 1을 돌 틈에 놓아 바치면 "업"으로 눌러앉는다
  (inv "업모심" = 1). 겨울엔 겨울잠을 자고 이듬해 여름 다시 나온다. 모신 업이 있는 창고는 쥐가 B["gry.mice_eop"]배.
- 잡기 (gry_kill): 돌창·돌도끼로 잡으면 뱀 1을 얻지만 업이 나간다 — B["gry.span"]일 동안
  그 창고는 쥐가 B["gry.mice_bad"]배로 들끓고, 구렁이도 다시 안 온다 (inv "업나감" = 그날).
- 기록: gry_seen(창고에 든 구렁이 본 수), gry_offers, gry_kills, gry_saves(업 덕에 쥐 피한 수).
"""
import zlib

from ..config import B
from ..terrain import dist

KEY, KEPT, GONE = "업구렁이", "업모심", "업나감"
OFFER = ("알", "막걸리")
WEAPON = ("돌창", "돌도끼", "구리 도끼")


class EopgureongiSystem:
    COMMANDS = {"gry_offer": ("_cmd_gry_offer", True), "gry_kill": ("_cmd_gry_kill", True)}

    def _gry_stores(self):
        return [s for s in self.structs.values() if s.kind == "창고" and s.owner is not None]

    def _gry_gone(self, s):
        d = s.inv.get(GONE)
        return d is not None and 0 <= self.day_no - int(d) < int(B["gry.span"])

    def _gry_awake(self, s):
        return s.inv.get(KEY) is not None and self.season != "겨울"

    def gry_mice(self, s):
        """grainjar 쥐 확률 배율."""
        if self._gry_gone(s):
            return B["gry.mice_bad"]
        if not self._gry_awake(s):
            return 1.0
        o = self.people.get(s.owner)
        if o is not None:
            o.gry_saves = getattr(o, "gry_saves", 0) + 1
        return B["gry.mice_eop"] if s.inv.get(KEPT) else B["gry.mice"]

    def _step_eopgureongi(self, dt):
        if getattr(self, "_gry_day", None) == self.day_no:
            return
        self._gry_day = self.day_no
        warm = self.season in ("여름", "가을")
        for s in self._gry_stores():
            d = s.inv.get(KEY)
            if d is not None:
                if not s.inv.get(KEPT) and self.day_no - int(d) >= int(B["gry.stay"]):
                    s.inv.pop(KEY, None)
                    self.structs_changed = True
                continue
            if not warm or self._gry_gone(s) or sum(int(v) for k, v in s.inv.items() if k in ("조", "콩", "쌀", "도토리", "가루")) <= 0:
                continue
            if zlib.crc32(f"gry:{s.id}:{self.day_no}".encode()) % 1000 / 1000.0 < B["gry.chance"]:
                s.inv[KEY] = self.day_no
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o is not None and o.alive and not o.bot:
                    o.gry_seen = getattr(o, "gry_seen", 0) + 1
                    o.say("으악! 창고 밑 돌 틈에 팔뚝만 한 누런 구렁이가 똬리를 틀었다! 독은 없는 순한 놈이다. "
                          "옛말에 창고에 든 구렁이는 집을 지키는 업이라는데... 알을 바쳐 모실까, 잡을까?", "warn")

    def _gry_store(self, p, r=None):
        r = B["gry.r"] if r is None else r
        best = None
        for s in self._gry_stores():
            if s.owner != p.id or s.inv.get(KEY) is None:
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def _cmd_gry_offer(self, p, msg):
        s = self._gry_store(p)
        if s is None:
            return p.say("구렁이가 든 내 창고 곁으로 가자.") or True
        if s.inv.get(KEPT):
            return p.say("이미 모신 업이다. 창고 곡식을 지켜 준다.") or True
        if not self._gry_awake(s):
            return p.say("업은 겨울잠을 잔다. 봄볕이 들면 나오겠지.") or True
        it = next((k for k in OFFER if p.inv.get(k)), None)
        if it is None:
            return p.say("알이나 막걸리를 바쳐야 한다.") or True
        p.take(it)
        s.inv[KEPT] = 1
        self.structs_changed = True
        p.gry_offers = getattr(p, "gry_offers", 0) + 1
        p.say(f"돌 틈 앞에 {it}을(를) 살며시 놓고 두 손 모아 빌었다. \"업님, 우리 창고 지켜 주소.\" 구렁이가 혀를 날름하더니 "
              "똬리를 풀고 돌 틈 깊이 들어가 눌러앉았다. 이제 쥐가 창고 근처에 얼씬 못 하겠다.", "good")
        return True

    def _cmd_gry_kill(self, p, msg):
        s = self._gry_store(p)
        if s is None:
            return p.say("구렁이가 든 내 창고 곁으로 가자.") or True
        if not any(p.inv.get(k) for k in WEAPON):
            return p.say("맨손으로는 못 잡는다. 돌창이나 도끼가 있어야 한다.") or True
        if not self._gry_awake(s):
            return p.say("돌 틈 깊이 겨울잠을 자는지 보이지 않는다.") or True
        s.inv.pop(KEY, None)
        s.inv.pop(KEPT, None)
        s.inv[GONE] = self.day_no
        self.structs_changed = True
        p.add("뱀")
        p.gry_kills = getattr(p, "gry_kills", 0) + 1
        p.say("돌창으로 구렁이를 잡았다. 뱀 한 마리를 얻었다... 그런데 어쩐지 창고가 휑하다. "
              f"업이 나가면 집안이 기운다던데. 한동안 쥐가 들끓겠다 ({int(B['gry.span'])}일).", "warn")
        return True

    def gry_view(self, p):
        """구렁이 든 내 창고 [x, y, 모셨나] (B["gry.r"]×15 m 안, 깨어 있을 때)."""
        if p.bot:
            return None
        s = self._gry_store(p, B["gry.r"] * 15)
        if s is None or not self._gry_awake(s):
            return None
        return [round(s.x, 1), round(s.y, 1), 1 if s.inv.get(KEPT) else 0]
