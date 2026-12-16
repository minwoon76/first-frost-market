"""쑥부쟁이 (칠백넷째 장 "쑥부쟁이").

- 밭둑 풀밭 한 곳(sbj_spot)에 쑥부쟁이가 무리 지어 난다. 옛이야기: 쑥 캐던 불쟁이(대장장이) 딸이 기다리다 핀 꽃.
- 봄 1~3일째: 어린 순을 뜯는다 (sbj_pick, 하루 한 번) → "쑥부쟁이 순" (데치지 않아도 탈 없는 나물).
- 가을: 연보라 들국화가 핀다. 꽃 꺾기 (sbj_pick, 하루 한 번) → "쑥부쟁이꽃" B["sbj.flowers"].
- 꽃점 (sbj_fortune{id}): 꽃 한 송이를 들고 곁(B["sbj.r"]m) 사람 하나를 떠올리며 꽃잎을 하나씩 뗀다 — "좋아한다, 안 좋아한다…"
  주민이면 그 마음(helped)이 B["sbj.like"] 넘으면 "좋아한다"로, 아니면 "안 좋아한다"로 끝난다 (꽃잎 수가 맞춰진다 — 꽃은 거짓말을 안 한다).
  사람이면 그날그날 다르다. 끝이 "좋아한다"면 기쁨. 같은 사람은 하루 한 번.
- 기록: sbj_picks, sbj_fortunes, sbj_liked.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, WRECK, dist, in_wreck, river_w, river_x

SHOOT, FLOWER = "쑥부쟁이 순", "쑥부쟁이꽃"


class SsukbujaengiSystem:
    COMMANDS = {"sbj_pick": ("_cmd_sbj_pick", True), "sbj_fortune": ("_cmd_sbj_fortune", True)}

    def sbj_spot(self):
        c = getattr(self, "_sbj_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("wcr_spot", "cnr_spot", "gjc_spot", "ekg_spot", "hlm_spot", "kwr_spot", "kmj_spot", "ckk_spot", "omj_spot", "chs_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        best, best_n = None, -1
        for k in range(240):
            h = zlib.crc32(f"sbj:{k}".encode())
            a = math.radians(h % 360)
            r = B["sbj.near"] + (h >> 9) % 50
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or dist(x, y, WRECK[0], WRECK[1]) < 30 or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            if (x - river_x(y)) * side <= river_w(y) / 2 + 5:
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._sbj_cache = best or (round(CAMP[0] - B["sbj.near"], 1), round(CAMP[1] - 10, 1))
        return self._sbj_cache

    def sbj_stage(self):
        """0 없음, 1 봄 어린 순(1~3일), 2 가을 꽃."""
        if self.season == "봄" and (self.day_no - 1) % 6 < 3:
            return 1
        return 2 if self.season == "가을" else 0

    def _cmd_sbj_pick(self, p, msg):
        st = self.sbj_stage()
        if st == 0:
            return p.say("쑥부쟁이는 이른 봄엔 순을, 가을엔 꽃을 본다.") or True
        x, y = self.sbj_spot()
        if dist(x, y, p.x, p.y) > B["sbj.pick_r"]:
            return p.say("쑥부쟁이 무리 곁으로 가자.") or True
        if getattr(p, "sbj_pick_day", None) == self.day_no:
            return p.say("오늘은 넉넉히 뜯었다.") or True
        item, n = (SHOOT, int(B["sbj.shoots"])) if st == 1 else (FLOWER, int(B["sbj.flowers"]))
        got = p.add(item, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.sbj_pick_day = self.day_no
        p.sbj_picks = getattr(p, "sbj_picks", 0) + 1
        if st == 1:
            p.say(f"보드라운 쑥부쟁이 어린 순을 {got}줌 뜯었다. 쑥 향 비슷한 풋내가 난다.", "good")
        else:
            tale = " 옛날 쑥 캐던 불쟁이 딸이 떠난 사람을 기다리다 쓰러진 자리에 이 꽃이 피었다지." if p.sbj_picks <= 2 else ""
            p.say(f"연보라 쑥부쟁이꽃을 {got}송이 꺾었다.{tale} 꽃잎을 떼며 꽃점을 쳐 볼까.", "good")
        return True

    def _sbj_target(self, p, oid):
        if oid is not None:
            o = self.people.get(oid)
            return o if o is not None and o is not p and o.alive and dist(o.x, o.y, p.x, p.y) <= B["sbj.r"] else None
        best = None
        for o in self.people.values():
            if o is p or not o.alive or not getattr(o, "active", True):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["sbj.r"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def sbj_likes(self, p, o):
        """꽃점의 끝: 주민은 마음 그대로, 사람은 그날그날."""
        if o.bot:
            return o.bot.helped.get(p.id, 0) >= B["sbj.like"]
        return zlib.crc32(f"sbjf:{min(p.id, o.id)}:{max(p.id, o.id)}:{self.day_no}".encode()) % 2 == 0

    def _cmd_sbj_fortune(self, p, msg):
        if not p.inv.get(FLOWER):
            return p.say("꽃점 칠 쑥부쟁이꽃이 없다.") or True
        o = self._sbj_target(p, msg.get("id"))
        if o is None:
            return p.say("마음속에 떠올릴 사람이 곁에 있어야 한다.") or True
        done = getattr(p, "sbj_asked", None) or {}
        if done.get(str(o.id)) == self.day_no:
            return p.say(f"{self.label_for(p, o)} 꽃점은 오늘 벌써 쳤다. 꽃은 하루에 한 번만 대답한다.") or True
        p.take(FLOWER)
        done = {k: v for k, v in done.items() if v == self.day_no}
        done[str(o.id)] = self.day_no
        p.sbj_asked = done
        like = self.sbj_likes(p, o)
        h = zlib.crc32(f"sbjn:{p.id}:{o.id}:{self.day_no}".encode())
        petals = 13 + (h % 8)
        if (petals % 2 == 1) != like:   # 홀수면 "좋아한다"로 끝난다
            petals += 1
        p.sbj_fortunes = getattr(p, "sbj_fortunes", 0) + 1
        who = self.label_for(p, o)
        chant = "좋아한다, 안 좋아한다, 좋아한다…"
        if like:
            p.sbj_liked = getattr(p, "sbj_liked", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["sbj.joy"])
            p.say(f"{who}을(를) 떠올리며 꽃잎을 하나씩 뗐다. {chant} 마지막 {petals}번째 꽃잎 — \"좋아한다!\" 괜히 얼굴이 붉어진다.", "good")
        else:
            p.say(f"{who}을(를) 떠올리며 꽃잎을 하나씩 뗐다. {chant} 마지막 {petals}번째 꽃잎 — \"안 좋아한다.\" …아직은 아닌가 보다. 더 잘해 주자.", "info")
        return True

    def sbj_view(self, p):
        """[x, y, 단계, 오늘 뜯었나] — B["sbj.show"]m 안."""
        if p.bot:
            return None
        st = self.sbj_stage()
        if st == 0:
            return None
        x, y = self.sbj_spot()
        if dist(x, y, p.x, p.y) > B["sbj.show"]:
            return None
        return [x, y, st, 1 if getattr(p, "sbj_pick_day", None) == self.day_no else 0]

    def sbj_near(self, p):
        """HUD: 꽃점 칠 수 있는 곁 사람 id (오늘 안 친 사람)."""
        if p.bot or not p.inv.get(FLOWER):
            return None
        o = self._sbj_target(p, None)
        if o is None or (getattr(p, "sbj_asked", None) or {}).get(str(o.id)) == self.day_no:
            return None
        return o.id
