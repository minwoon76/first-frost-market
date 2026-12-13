"""개미귀신 (육백서른째 장 "개미귀신").

- 여름, 비가 그친 지 B["agw.dry"]일 넘게 마른 날이면 집 처마 밑 마른 흙에 깔때기 모양 구멍이 생긴다.
  집(shelter)마다 처마 밑 세 군데 (agw_pits). 바닥에 개미귀신(명주잠자리 애벌레)이 숨어 있다 (그림: 모래 깔때기, 떨어지는 개미).
- 놀리기(agw_tease{i}): 구멍 곁 B["agw.r"]m, 풀줄기로 구멍 바닥을 살살 간질인다. 구멍마다 하루 한 번.
  crc32 굴림 B["agw.bite"] 확률로 개미귀신이 줄기를 덥석 물고 딸려 나온다 → 기쁨 B["agw.joy"]초, 잡은 수 +1 (놓아 준다).
  못 물면 모래만 튄다. 곁의 아는 이웃은 하루 한 번 같이 웃는다 (helped+1).
  어른도 쭈그려 앉아 이걸 하고 있으면 회사 생각이 안 난다: 고단함 −B["agw.rest"].
- 여름 끝(여름 B["agw.fly"]일째부터)엔 구멍 대신 처마에 명주잠자리가 하늘하늘 (그림만).
- 기록: agw_teases, agw_caught.
"""
import zlib

from ..config import B
from ..core import CYCLE
from ..terrain import dist
from .village import struct_role, home_of


class GaemigwisinSystem:
    COMMANDS = {"agw_tease": ("_cmd_agw_tease", True)}

    def agw_on(self):
        if self.season != "여름" or self.weather in ("rain", "storm"):
            return False
        return self.t - getattr(self, "last_rain", self.t - 1e9) >= B["agw.dry"] * CYCLE

    def agw_fly(self):
        return self.season == "여름" and self.season_day()[0] >= B["agw.fly"]

    def agw_pits(self, near=None, r=None):
        """[(키, x, y)] — 집 처마 밑 구멍."""
        out = []
        for s in self.structs.values():
            if struct_role(s.kind) != "shelter":
                continue
            if near is not None and dist(s.x, s.y, near[0], near[1]) > r:
                continue
            rr = home_of(s.kind)["radius"]
            for k, (dx, dy) in enumerate(((0.75, 0.35), (-0.75, 0.35), (0.85, -0.2))):
                out.append((f"{s.id}:{k}", round(s.x + dx * rr, 1), round(s.y + dy * rr, 1)))
        return out

    def _cmd_agw_tease(self, p, msg):
        if self.agw_fly():
            return p.say("개미귀신은 다 자라 명주잠자리가 되어 날아갔다. 내년 여름에 또 보자.") or True
        if not self.agw_on():
            return p.say("개미귀신 구멍은 마른 여름날 처마 밑에 생긴다.") or True
        key = str(msg.get("i", ""))
        pit = next((q for q in self.agw_pits((p.x, p.y), 30) if q[0] == key), None)
        if not pit or dist(pit[1], pit[2], p.x, p.y) > B["agw.r"]:
            return p.say("처마 밑 깔때기 구멍 곁에 쭈그려 앉자.") or True
        done = getattr(self, "agw_done", None) or {}
        if done.get(key) == self.day_no:
            return p.say("이 구멍 개미귀신은 오늘 놀랐다. 다른 구멍을 찾자.") or True
        done[key] = self.day_no
        self.agw_done = done
        p.agw_teases = getattr(p, "agw_teases", 0) + 1
        if hasattr(self, "_mom_set"):
            self._mom_set(p, self.fatigue_of(p) - B["agw.rest"])
        bite = zlib.crc32(f"agw:{key}:{self.day_no}:{p.id}".encode()) % 1000 / 1000.0 < B["agw.bite"]
        if bite:
            p.agw_caught = getattr(p, "agw_caught", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["agw.joy"])
            p.say("풀줄기로 구멍 바닥을 살살... 덥석! 통통한 개미귀신이 집게를 벌리고 딸려 나왔다. 뒷걸음질로 다시 모래 속에 쏙.", "good")
            if p.agw_caught == 1:
                self.chr_add(f"{p.name}이(가) 처마 밑에서 개미귀신을 낚았다")
        else:
            p.say("풀줄기로 간질였더니 모래만 톡톡 튀어 오른다. 숨어서 안 나온다.", "info")
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["agw.r"] + 4 and getattr(o, "agw_laugh_day", None) != self.day_no:
                o.agw_laugh_day = self.day_no
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say("어릴 때 이거 하루 종일 했는데! 나도 해 보자." if bite else "살살 해야 나와. 숨 참고.")
                break
        return True

    def agw_view(self, p):
        """[[키, x, y, 상태]] — 마른 여름날, 집 B["agw.show"]m 안 구멍. 상태 0 놀릴 수 있음·1 오늘 놀림·2 명주잠자리 철(구멍 없음)."""
        if p.bot or not self.agw_on():
            return None
        fly = self.agw_fly()
        done = getattr(self, "agw_done", None) or {}
        out = [[k, x, y, 2 if fly else (1 if done.get(k) == self.day_no else 0)] for k, x, y in self.agw_pits((p.x, p.y), B["agw.show"])]
        return out or None
