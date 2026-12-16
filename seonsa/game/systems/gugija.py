"""구기자 (칠백예순다섯째 장 "구기자").

- 마을 둘레 풀밭 한 곳(ggj_spot)에 가시 돋친 구기자 덤불이 있다. 가을이면 길쭉한 빨간 열매가 조롱조롱.
- 열매 따기 (ggj_pick): 가을 낮, 덤불 곁(B["ggj.reach"]m)에서 구기자 B["ggj.n"]알. 한 사람 하루 한 번. 가시에 찔리지 않게 살살.
- 구기자차 (레시피: 구기자 2 + 토기, 불): 달큰하고 구수한 붉은 차. 예부터 "눈이 밝아진다"는 차.
  마시면(items._eat → ggj_ate) B["ggj.secs"]초 동안 밤눈이 밝다: 어둠 속에서도 내 둘레가 훨씬 넓게 보인다 (view "ggjEye" → render drawDark 밝은 둘레).
  해 질 녘·밤에 마시면 그 밤이 다 가도록. 기록 ggj_cups, ggj_nights(밤에 마신 잔).
- 기록: ggj_picks, ggj_cups, ggj_nights.
"""
import math
import zlib

from ..config import B
from ..terrain import dist, river_x, river_w, in_wreck, CAMP, MEADOW, GRAVEL, CYCLE

BERRY = "구기자"
TEA = "구기자차"


class GugijaSystem:
    COMMANDS = {"ggj_pick": ("_cmd_ggj_pick", True)}

    def ggj_spot(self):
        c = getattr(self, "_ggj_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        avoid = [self.ipb_tree(), self.dmj_spot(), self.uey_spot(), self.ayk_spot(), self.gnr_spot(), self.dbk_spot(), self.bkt_spot()] + list(self.mru_trees())
        out = None
        for k in range(400):
            h = zlib.crc32(f"ggj:{k}".encode())
            a = math.radians(h % 360)
            r = B["ggj.near"] + (h >> 9) % 15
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
            out = (round(CAMP[0] - B["ggj.near"], 1), round(CAMP[1] + 14, 1))
        self._ggj_cache = out
        return out

    def ggj_can_pick(self, p):
        x, y = self.ggj_spot()
        return (self.season == "가을" and not self.is_night and getattr(p, "ggj_day", None) != self.day_no
                and dist(x, y, p.x, p.y) <= B["ggj.reach"])

    def _cmd_ggj_pick(self, p, msg):
        x, y = self.ggj_spot()
        if dist(x, y, p.x, p.y) > B["ggj.reach"]:
            return p.say("구기자 덤불 곁으로 가자.") or True
        if self.season != "가을":
            return p.say("구기자 열매는 가을에 빨갛게 익는다.") or True
        if self.is_night:
            return p.say("어두워서 가시가 안 보인다. 날 밝으면 따자.") or True
        if getattr(p, "ggj_day", None) == self.day_no:
            return p.say("오늘 익은 건 다 땄다. 내일 또 붉어진다.") or True
        got = max(0, p.add(BERRY, int(B["ggj.n"])))
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.ggj_day = self.day_no
        p.ggj_picks = getattr(p, "ggj_picks", 0) + 1
        p.out.append({"k": "got", "m": f"+구기자 {got}", "item": BERRY})
        p.say(f"가시 사이로 손을 넣어 길쭉한 빨간 구기자 {got}알을 똑똑 땄다. 토기에 달이면 눈이 밝아진다는 구기자차가 된다.", "good")
        if p.ggj_picks == 1:
            self.chr_add(f"{p.name}이(가) 가을 구기자를 땄다")
        return True

    def ggj_ate(self, p, item):
        if item != TEA or p.bot:
            return
        p.ggj_cups = getattr(p, "ggj_cups", 0) + 1
        night = self.is_night or self.dark > 0.3
        secs = B["ggj.secs"]
        if night:
            secs = max(secs, (CYCLE - self.tod) + 60)   # 그 밤이 다 가도록
            p.ggj_nights = getattr(p, "ggj_nights", 0) + 1
        p.ggj_until = self.t + secs
        if night:
            p.say("구수한 구기자차 한 잔. 눈이 맑아지더니 어둠 속 풀잎 결까지 또렷하다. 오늘 밤은 밤눈이 밝겠다.", "good")
        else:
            p.say("달큰한 구기자차 한 잔. 눈이 시원해진다. 해 지고 나서 마셨으면 밤눈이 훨씬 밝았겠다.", "info")

    def ggj_eye(self, p):
        return getattr(p, "ggj_until", 0.0) > self.t

    def ggj_view(self, p):
        """[덤불 x, y, 딸 수 있나] 또는 None (가을 아니거나 80m 밖)."""
        if p.bot or self.season != "가을":
            return None
        x, y = self.ggj_spot()
        if dist(x, y, p.x, p.y) > 80:
            return None
        return [x, y, 1 if self.ggj_can_pick(p) else 0]
