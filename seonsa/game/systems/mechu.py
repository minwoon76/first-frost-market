"""메추라기 (오백여든일곱째 장 "메추라기").

- 여름·가을 집에서 먼(B["mch.away"]m 안에 집·건물이 없는) 풀숲을 뜯다 보면 하루 한 번쯤
  (풀숲마다 B["mch.find"] × 들판 인심, crc32 로 정함 — 세계 난수 안 씀) 발밑에서 메추라기가 푸드득 날아오르고
  풀숲 속 둥지에 얼룩덜룩한 알이 B["mch.lo"]~B["mch.hi"]개 있다 (p.mch_nest, 저장 안 함, 그날·B["mch.keep"]m 안에서만).
- 둥지 알 줍기 (mch_take{leave}):
  · 다 줍기 (leave 0): 알을 다 가져간다. 들판 인심 -1 (메추라기가 이 들을 꺼린다).
  · 둘은 두고 줍기 (leave 1): B["mch.leave"]개는 어미에게 남긴다. 들판 인심 +1 (많아야 B["mch.kind_max"]) —
    인심마다 찾을 확률 ×(1 + B["mch.kind_k"]). "씨를 남겨야 내년에도 거둔다."
- 메추리알(items.json, 먹을 것): 작지만 고소하다.
- 기록: mch_day, mch_found, mch_kind, mch_takes, mch_left.
"""
import zlib

from ..config import B
from ..terrain import dist

EGG = "메추리알"


class MechuSystem:
    COMMANDS = {"mch_take": ("_cmd_mch_take", True)}

    def mch_find(self, p, r):
        """gathering 이 풀숲을 뒤진 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season not in ("여름", "가을") or getattr(p, "mch_day", None) == self.day_no:
            return False
        kind = int(getattr(p, "mch_kind", 0))
        chance = B["mch.find"] * (1 + B["mch.kind_k"] * kind)
        h = zlib.crc32(f"mch:{p.id}:{r.id}:{self.day_no}".encode())
        if h % 1000 >= chance * 1000:
            return False
        if any(dist(st.x, st.y, r.x, r.y) < B["mch.away"] for st in self.structs.values()):
            return False
        p.mch_day = self.day_no
        p.mch_found = getattr(p, "mch_found", 0) + 1
        n = int(B["mch.lo"]) + (h >> 10) % max(1, int(B["mch.hi"] - B["mch.lo"]) + 1)
        p.mch_nest = {"x": r.x, "y": r.y, "n": n, "day": self.day_no}
        p.say(f"푸드득! 발밑 풀숲에서 메추라기가 날아올랐다. 풀을 헤쳐 보니 오목한 둥지에 얼룩덜룩한 알이 {n}개 있다.", "good")
        return True

    def _mch_nest(self, p):
        s = getattr(p, "mch_nest", None)
        if not s:
            return None
        if s["day"] != self.day_no or dist(s["x"], s["y"], p.x, p.y) > B["mch.keep"]:
            p.mch_nest = None
            return None
        return s

    def _cmd_mch_take(self, p, msg):
        s = self._mch_nest(p)
        if not s:
            return p.say("메추라기 둥지가 곁에 없다.") or True
        leave = bool(msg.get("leave")) and s["n"] > int(B["mch.leave"])
        take = s["n"] - (int(B["mch.leave"]) if leave else 0)
        got = p.add(EGG, take)
        if got <= 0:
            return p.say("가방이 꽉 차서 알을 넣을 데가 없다.") or True
        p.mch_nest = None
        p.mch_takes = getattr(p, "mch_takes", 0) + 1
        p.out.append({"k": "got", "m": f"+{EGG} {got}", "item": EGG})
        if leave:
            p.mch_left = getattr(p, "mch_left", 0) + 1
            p.mch_kind = min(int(B["mch.kind_max"]), int(getattr(p, "mch_kind", 0)) + 1)
            p.say(f"알 {got}개만 조심조심 줍고 {int(B['mch.leave'])}개는 어미 몫으로 두었다. 멀리서 메추라기가 '삐삐쭈' 운다. 이 들에 또 깃들겠지.", "good")
        else:
            p.mch_kind = max(0, int(getattr(p, "mch_kind", 0)) - 1)
            p.say(f"알을 {got}개 다 주웠다. 빈 둥지 곁을 메추라기가 한참 맴돈다... 조금 미안하다.", "info")
        return True

    def mch_view(self, p):
        """[둥지 x, y, 알 수, 두고 갈 수 있나]."""
        s = None if p.bot else self._mch_nest(p)
        if not s:
            return None
        return [round(s["x"], 1), round(s["y"], 1), s["n"], 1 if s["n"] > int(B["mch.leave"]) else 0]
