"""우엉 (칠백쉰둘째 장 "우엉").

- 마을 둘레 풀밭 한 곳(uey_spot)에 우엉 덤불이 있다. 넓은 하트꼴 잎, 가을이면 보랏빛 꽃 끝에 동글동글한 열매가 달린다.
- 우엉 캐기 (uey_dig): 가을, 덤불 곁(B["uey.reach"]m)에서 돌괭이로 깊이 판다 (B["uey.time"]초, 뿌리가 팔뚝만큼 길다).
  우엉 B["uey.roots"]개, 기운 B["uey.cost"]. 한 사람 하루 한 번.
- 우엉조림 (레시피: 우엉 2 + 소금 1, 토기·불): 짭조름하고 쫄깃한 밥반찬.
- 우엉차 (레시피: 우엉 1, 토기·불): 얇게 썰어 볶아 우린 구수한 차. 몸이 따뜻해진다.
- 기록: uey_digs.
"""
import math
import zlib

from ..config import B
from ..terrain import dist, river_x, river_w, in_wreck, CAMP, MEADOW, GRAVEL

ROOT = "우엉"


class UeongSystem:
    COMMANDS = {"uey_dig": ("_cmd_uey_dig", True)}

    def uey_spot(self):
        c = getattr(self, "_uey_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        avoid = [self.ipb_tree(), self.dmj_spot()] + list(self.mru_trees())
        out = None
        for k in range(400):
            h = zlib.crc32(f"uey:{k}".encode())
            a = math.radians(h % 360)
            r = B["uey.near"] + (h >> 9) % 15
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if (all(self.cell(x + dx, y + dy) in (MEADOW, GRAVEL) for dx in (-2, 0, 2) for dy in (-2, 0, 2))
                    and not in_wreck(x, y) and not self.in_shelter(x, y)
                    and all(dist(x, y, q[0], q[1]) >= 12 for q in avoid)
                    and not any(dist(x, y, s.x, s.y) < 8 for s in self.structs.values())
                    and not any(dist(x, y, r.x, r.y) < 4 for r in self.res.values() if getattr(r, "kind", "") in ("tree", "bush"))
                    and (x - river_x(y)) * side > river_w(y) / 2 + 6):
                out = (round(x, 1), round(y, 1))
                break
        if out is None:
            out = (round(CAMP[0] + B["uey.near"], 1), round(CAMP[1] - 10, 1))
        self._uey_cache = out
        return out

    def _uey_near(self, p, r):
        x, y = self.uey_spot()
        return dist(x, y, p.x, p.y) <= r

    def uey_can_dig(self, p):
        return self.season == "가을" and getattr(p, "uey_dig_day", None) != self.day_no and self._uey_near(p, B["uey.reach"])

    def _cmd_uey_dig(self, p, msg):
        if not self._uey_near(p, B["uey.reach"]):
            return p.say("우엉 덤불 곁으로 가자.") or True
        if self.season != "가을":
            return p.say("우엉 뿌리는 가을에 굵어진다. 잎이 시들 무렵 캐자.") or True
        if getattr(p, "uey_dig_day", None) == self.day_no:
            return p.say("오늘은 한 뿌리 캤다. 다 캐면 내년에 안 난다. 내일 또 오자.") or True
        if not p.has("돌괭이"):
            return p.say("우엉 뿌리는 팔뚝만큼 깊이 박혀 있다. 맨손으론 못 뽑는다. 돌괭이로 파자.") or True
        self._set_action(p, "uey", B["uey.time"], {})
        return True

    def _finish_uey(self, p, a):
        if not self._uey_near(p, B["uey.reach"] + 1.0) or getattr(p, "uey_dig_day", None) == self.day_no:
            return
        p.uey_dig_day = self.day_no
        got = p.add(ROOT, int(B["uey.roots"]))
        p.uey_digs = getattr(p, "uey_digs", 0) + 1
        p.stamina = max(0.0, p.stamina - B["uey.cost"])
        p.say(f"흙을 깊이깊이 파 내려가 팔뚝만 한 우엉 뿌리 {got}개를 뽑았다! 흙냄새가 구수하다. 소금 넣고 졸이면 우엉조림, 썰어 볶아 우리면 구수한 우엉차가 된다.", "good")
        if p.uey_digs == 1:
            self.chr_add(f"{p.name}이(가) 가을 풀밭에서 우엉을 캤다")

    def uey_view(self, p):
        """[덤불 x, y, 캘 수 있나 1/0] 또는 None (덤불 40m 밖)."""
        if p.bot:
            return None
        x, y = self.uey_spot()
        if dist(x, y, p.x, p.y) > 40:
            return None
        return [x, y, 1 if self.uey_can_dig(p) else 0]
