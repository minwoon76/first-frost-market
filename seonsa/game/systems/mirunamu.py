"""미루나무 (칠백하나째 장 "미루나무").

- 마을 어귀 길섶에 키 큰 미루나무 B["mru.n"]그루가 줄지어 서 있다 (mru_trees). 멀리서도 보이는 마을의 표지.
- 안개: 미루나무 B["mru.fog"]m 안이면 우듬지가 안개 위로 보여 길을 잃지 않는다 (angae.fog_lost → mru_guide). 기록 mru_fog.
- 여름 볕: 미루나무 B["mru.shade_r"]m 안 그늘은 더위가 B["mru.shade"]배로 쌓인다 (heat → mru_shade).
- 구름 보기 (mru_gaze, 맑은 낮, 나무 곁 B["mru.r"]m, 하루 한 번): "미루나무 꼭대기에 조각구름 걸려 있네" —
  우듬지에 걸린 구름이 날마다 다른 모양을 닮았다 (SHAPES 중 하나, crc32). 기쁨, 외로움 조금 덜기.
  모양을 다 모으면 (mru_shapes) 별명. 고향 것(지하철·엄마 얼굴)을 닮은 날은 고향 생각이 난다 (그리움 조금 늘고 기쁨은 크게).
- 봄 4~6일엔 솜털이 눈처럼 날린다 (그림만).
- 기록: mru_gazes, mru_shapes, mru_fog.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, GRAVEL, MEADOW, CYCLE, DAY_LEN, dist, in_wreck, river_w, river_x

SHAPES = ("토끼", "고래", "호랑이", "강아지", "양 떼", "거북이", "지하철", "엄마 얼굴")
HOME = ("지하철", "엄마 얼굴")


class MirunamuSystem:
    COMMANDS = {"mru_gaze": ("_cmd_mru_gaze", True)}

    def mru_trees(self):
        c = getattr(self, "_mru_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        out = []
        for k in range(300):
            h = zlib.crc32(f"mru:{k}".encode())
            a = math.radians(h % 360)
            r = B["mru.near"] + (h >> 9) % 30
            x0, y0 = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            dx, dy = -math.sin(a), math.cos(a)   # 길을 따라 (마을 둘레 방향으로) 줄지어
            pts = [(x0 + dx * B["mru.gap"] * i, y0 + dy * B["mru.gap"] * i) for i in range(int(B["mru.n"]))]
            if all(self.cell(x, y) in (MEADOW, GRAVEL) and not in_wreck(x, y) and not self.in_shelter(x, y)
                   and (x - river_x(y)) * side > river_w(y) / 2 + 6 for x, y in pts):
                out = [(round(x, 1), round(y, 1)) for x, y in pts]
                break
        if not out:
            out = [(round(CAMP[0] + B["mru.near"], 1), round(CAMP[1] + i * B["mru.gap"], 1)) for i in range(int(B["mru.n"]))]
        self._mru_cache = out
        return out

    def _mru_dist(self, p):
        return min(dist(x, y, p.x, p.y) for x, y in self.mru_trees())

    def mru_guide(self, p):
        """angae.fog_lost: 미루나무가 보이면 길을 안 잃는다."""
        if self._mru_dist(p) > B["mru.fog"]:
            return False
        if not p.bot and getattr(p, "mru_fog_day", None) != self.day_no:
            p.mru_fog_day = self.day_no
            p.mru_fog = getattr(p, "mru_fog", 0) + 1
            p.out.append({"k": "info", "m": "안개 위로 미루나무 우듬지가 희미하게 솟아 있다. 저기가 마을 어귀다."})
        return True

    def mru_shade(self, p):
        """heat: 미루나무 그늘."""
        return B["mru.shade"] if self._mru_dist(p) <= B["mru.shade_r"] else 1.0

    def mru_cloud(self):
        """오늘 우듬지에 걸린 구름 모양 (맑은 낮만)."""
        if self.weather != "clear" or self.foggy() or self.dark > 0.3 or self.t % CYCLE > DAY_LEN:
            return None
        return zlib.crc32(f"mruc:{self.day_no}".encode()) % len(SHAPES)

    def _cmd_mru_gaze(self, p, msg):
        if self._mru_dist(p) > B["mru.r"]:
            return p.say("미루나무 아래로 가자.") or True
        k = self.mru_cloud()
        if k is None:
            return p.say("하늘이 흐리다. 맑은 날 와서 구름을 보자.") or True
        if getattr(p, "mru_gaze_day", None) == self.day_no:
            return p.say("오늘 구름은 실컷 봤다.") or True
        p.mru_gaze_day = self.day_no
        p.mru_gazes = getattr(p, "mru_gazes", 0) + 1
        seen = list(getattr(p, "mru_shapes", None) or [])
        new = k not in seen
        if new:
            seen.append(k)
            p.mru_shapes = seen
        shape = SHAPES[k]
        p.joy = max(getattr(p, "joy", 0.0), B["mru.joy"] * (1.5 if shape in HOME else 1.0))
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["mru.ease"])
        if shape in HOME:
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, B["mru.home"])
            tail = " …돌아갈 수 있을까. 그래도 마음 한켠이 따뜻하다."
        else:
            tail = ""
        cnt = f" (본 구름 {len(seen)}/{len(SHAPES)})" if new else ""
        p.say(f"미루나무 아래 드러누웠다. 잎이 짤랑짤랑, 꼭대기에 조각구름이 걸려 있다 — {shape}을(를) 꼭 닮았다.{tail}{cnt}", "good")
        if new and len(seen) == len(SHAPES):
            p.mru_all = 1
            self.chr_add(f"{p.name}이(가) 미루나무 꼭대기 구름 여덟 모양을 다 보았다")
        return True

    def mru_view(self, p):
        """[[x, y] 나무들, 오늘 구름 번호 또는 None, 오늘 봤나, 본 모양 수] — B["mru.show"]m 안."""
        if p.bot:
            return None
        trees = self.mru_trees()
        if min(dist(x, y, p.x, p.y) for x, y in trees) > B["mru.show"]:
            return None
        return [[list(t) for t in trees], self.mru_cloud(), 1 if getattr(p, "mru_gaze_day", None) == self.day_no else 0,
                len(getattr(p, "mru_shapes", None) or [])]
