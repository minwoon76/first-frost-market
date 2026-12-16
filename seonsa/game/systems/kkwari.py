"""꽈리 (육백쉰일곱째 장 "꽈리").

- 마을 가 풀밭 한 곳(kwr_spot, 앞 장 풀밭들과 25m 떨어진 곳)에 꽈리 덤불이 있다.
  여름엔 초록 등불 같은 꽃받침이 달리고, 가을엔 빨갛게 익는다.
- 따기 (kwr_pick): 가을 덤불 B["kwr.r"]m 안, 하루 한 번 "꽈리" B["kwr.n"]개.
- 속 빼기: 꽈리를 손으로 살살 주무르면(kwr_knead) 속이 물러진다. 꽈리마다 물러지는 데 드는 주무름 수가 다르고
  (B["kwr.need"]~+2, 숨김), 손끝 느낌으로만 안다: "아직 단단하다" → "조금 말랑해졌다" → "말랑말랑, 속이 물렀다".
  물렀을 때 씨 빼기(kwr_seed) 하면 "빈 꽈리"가 된다. 덜 물렀을 때 빼거나, 물렀는데 또 주무르면(need+1 넘게) 터진다.
- 불기 (kwr_blow): 빈 꽈리를 입에 물고 혀로 누르면 "꽈르륵 꽉꽉". 기쁨 B["kwr.joy"]초, 외로움 −B["kwr.ease"].
  곁(B["kwr.pair"]m) 아는 봇은 웃으며 정이 든다(하루 한 번). B["kwr.blows"]번 불면 빈 꽈리가 해진다.
- 기록: kwr_picks, kwr_made, kwr_torn, kwr_blows.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, MEADOW, dist

BERRY, EMPTY = "꽈리", "빈 꽈리"


class KkwariSystem:
    COMMANDS = {
        "kwr_pick": ("_cmd_kwr_pick", True),
        "kwr_knead": ("_cmd_kwr_knead", True),
        "kwr_seed": ("_cmd_kwr_seed", True),
        "kwr_blow": ("_cmd_kwr_blow", True),
    }

    def kwr_spot(self):
        c = getattr(self, "_kwr_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot"):
            try:
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
            except Exception:
                pass
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"kwr:{k}".encode())
            a = math.radians(h % 360)
            r = B["kwr.near"] + (h >> 9) % max(1, int(B["kwr.far"] - B["kwr.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            n = sum(1 for dx in (-3, 0, 3) for dy in (-3, 0, 3) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._kwr_cache = best or (round(CAMP[0] - B["kwr.near"], 1), round(CAMP[1], 1))
        return self._kwr_cache

    def kwr_stage(self):
        """0 없음, 1 초록(여름), 2 빨강(가을)."""
        return {"여름": 1, "가을": 2}.get(self.season, 0)

    def _kwr_near(self, p):
        x, y = self.kwr_spot()
        return dist(x, y, p.x, p.y) <= B["kwr.r"]

    def _cmd_kwr_pick(self, p, msg):
        st = self.kwr_stage()
        if st == 1:
            return p.say("꽈리가 아직 초록 등불이다. 가을에 빨갛게 익으면 따자.") or True
        if st != 2:
            return p.say("꽈리는 가을에 빨갛게 익는다.") or True
        if not self._kwr_near(p):
            return p.say("꽈리 덤불 곁으로 가자.") or True
        if getattr(p, "kwr_day", None) == self.day_no:
            return p.say("오늘은 딸 만큼 땄다. 내일 또 따자.") or True
        n = int(B["kwr.n"])
        if p.add(BERRY, n) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.kwr_day = self.day_no
        p.kwr_picks = getattr(p, "kwr_picks", 0) + 1
        p.say(f"빨간 등불 같은 꽈리 {n}개를 땄다. 껍질을 벗기면 동그란 빨간 열매. 살살 주물러 속을 빼면 불 수 있다.", "good")
        if p.kwr_picks == 1:
            self.chr_add(f"{p.name}이(가) 마을 가에서 빨간 꽈리를 땄다")
        return True

    def _kwr_cur(self, p):
        """지금 주무르는 꽈리 [주무른 수, 물러지는 수]. 꽈리가 없으면 None."""
        if p.inv.get(BERRY, 0) <= 0:
            p.kwr = None
            return None
        if not getattr(p, "kwr", None):
            k = getattr(p, "kwr_made", 0) + getattr(p, "kwr_torn", 0)
            need = int(B["kwr.need"]) + zlib.crc32(f"kwr:{p.id}:{k}".encode()) % 3
            p.kwr = [0, need]
        return p.kwr

    def _kwr_tear(self, p, why):
        p.inv[BERRY] -= 1
        if p.inv[BERRY] <= 0:
            p.inv.pop(BERRY, None)
        p.kwr = None
        p.kwr_torn = getattr(p, "kwr_torn", 0) + 1
        p.say(f"{why} 톡, 꽈리가 터져 빨간 물이 손에 묻었다. 아깝다! 다음 건 손끝 느낌을 잘 듣자.", "warn")
        return True

    def kwr_feel(self, s, need):
        if s >= need:
            return 2
        return 1 if s == need - 1 else 0

    def _cmd_kwr_knead(self, p, msg):
        cur = self._kwr_cur(p)
        if not cur:
            return p.say("주무를 꽈리가 없다. 가을 마을 가 덤불에서 따자.") or True
        cur[0] += 1
        if cur[0] > cur[1] + 1:
            return self._kwr_tear(p, "너무 주물렀다.")
        f = self.kwr_feel(cur[0], cur[1])
        p.say(["꽈리를 엄지와 검지로 살살 굴린다. 아직 단단하다.",
               "꽈리를 살살 굴린다. 조금 말랑해졌다. 조금만 더.",
               "말랑말랑, 속이 물렀다! 이제 꼭지 구멍으로 씨를 살살 빼자. 더 주무르면 터진다."][f])
        return True

    def _cmd_kwr_seed(self, p, msg):
        cur = self._kwr_cur(p)
        if not cur:
            return p.say("속 뺄 꽈리가 없다.") or True
        if cur[0] < cur[1]:
            return self._kwr_tear(p, "덜 물렀는데 씨를 빼려 했다.")
        p.inv[BERRY] -= 1
        if p.inv[BERRY] <= 0:
            p.inv.pop(BERRY, None)
        p.kwr = None
        p.add(EMPTY, 1)
        p.kwr_made = getattr(p, "kwr_made", 0) + 1
        p.say("꼭지 구멍으로 씨와 속살을 살살 짜냈다. 얇은 빨간 껍질만 동그랗게 남았다. 빈 꽈리 완성! 입에 물고 혀로 눌러 보자.", "good")
        return True

    def _kwr_mate(self, p):
        best = None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["kwr.pair"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _cmd_kwr_blow(self, p, msg):
        if p.inv.get(EMPTY, 0) <= 0:
            return p.say("빈 꽈리가 없다. 꽈리를 살살 주물러 속을 빼자.") or True
        p.kwr_blows = getattr(p, "kwr_blows", 0) + 1
        p.kwr_used = getattr(p, "kwr_used", 0) + 1
        p.kwr_blow_t = self.t
        p.joy = max(getattr(p, "joy", 0.0), B["kwr.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["kwr.ease"])
        p.say("빈 꽈리를 입에 물고 혀로 꾹. 꽈르륵 꽉꽉! 개구리 우는 소리 같다. 저절로 웃음이 난다.", "good")
        o = self._kwr_mate(p)
        if o and getattr(o, "kwr_with", None) != (p.id, self.day_no):
            o.kwr_with = (p.id, self.day_no)
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(o, B["kwr.ease"])
            o.say("푸하하, 그 소리 오랜만이다! 우리 누나가 꽈리를 참 잘 불었는데.")
        if p.kwr_used >= int(B["kwr.blows"]):
            p.kwr_used = 0
            p.inv[EMPTY] -= 1
            if p.inv[EMPTY] <= 0:
                p.inv.pop(EMPTY, None)
            p.say("너무 불었더니 꽈리 껍질이 해져 바람이 샌다. 또 만들자.")
        if p.kwr_blows == 1:
            self.chr_add(f"{p.name}이(가) 빈 꽈리를 꽈르륵 불었다")
        return True

    def kwr_view(self, p):
        """[덤불 x, y, 철(1 초록·2 빨강), 곁인가, 오늘 땄나, 주무른 수(없으면 -1), 느낌(0~2, 없으면 -1), 막 불었나(4초)]."""
        if p.bot:
            return None
        st = self.kwr_stage()
        x, y = self.kwr_spot()
        cur = getattr(p, "kwr", None) if p.inv.get(BERRY, 0) > 0 else None
        if not st and not cur and not p.inv.get(EMPTY):
            return None
        if dist(x, y, p.x, p.y) > B["kwr.show"] and not cur and not p.inv.get(EMPTY) and not p.inv.get(BERRY):
            return None
        return [x, y, st, 1 if self._kwr_near(p) else 0, 1 if getattr(p, "kwr_day", None) == self.day_no else 0,
                cur[0] if cur else -1, self.kwr_feel(cur[0], cur[1]) if cur else -1,
                1 if self.t - getattr(p, "kwr_blow_t", -99.0) < 4.0 else 0]
