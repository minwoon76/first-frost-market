"""아욱 (칠백예순째 장 "아욱").

- 마을 둘레 풀밭 한 곳(ayk_spot)에 아욱 무더기가 있다. 둥근 부채꼴 잎, 잎겨드랑이에 연분홍 잔꽃.
- 아욱 베기 (ayk_cut): 봄·여름·가을 낮, 무더기 곁(B["ayk.reach"]m)에서 잎줄기를 똑똑 끊는다 → 아욱 B["ayk.n"]개.
  벤 자리에서 또 돋는다: B["ayk.regrow"]일 뒤에 다시 벨 수 있다 (세계 키 "ayk_cut_day", 모두 함께 쓰는 무더기).
- 아욱국 (레시피: 아욱 3 + 된장 1, 토기·불): 풋내를 바락바락 주물러 빼고 된장 풀어 끓인 국.
  가을에 먹으면 배가 B["ayk.fall"] 더 찬다 (items._eat → ayk_side).
  "가을 아욱국은 사립 닫고 먹는다": 가을에 먹을 때 B["ayk.smell"]m 안 주민이 있으면 냄새를 맡고 한마디 한다 (ayk_smelled).
  가을에 아욱국을 이웃에게 건네면 정 +B["ayk.bond"] (ayk_gifts).
- 기록: ayk_cuts, ayk_soups(아욱국 먹은 그릇), ayk_smelled, ayk_gifts.
"""
import math
import zlib

from ..config import B
from ..terrain import dist, river_x, river_w, in_wreck, CAMP, MEADOW, GRAVEL

LEAF = "아욱"
SOUP = "아욱국"
SEASONS = ("봄", "여름", "가을")


class AukSystem:
    COMMANDS = {"ayk_cut": ("_cmd_ayk_cut", True)}

    def ayk_spot(self):
        c = getattr(self, "_ayk_cache", None)
        if c is not None:
            return c
        side = 1 if CAMP[0] >= river_x(CAMP[1]) else -1
        avoid = [self.ipb_tree(), self.dmj_spot(), self.uey_spot()] + list(self.mru_trees())
        out = None
        for k in range(400):
            h = zlib.crc32(f"ayk:{k}".encode())
            a = math.radians(h % 360)
            r = B["ayk.near"] + (h >> 9) % 15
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
            out = (round(CAMP[0] - B["ayk.near"], 1), round(CAMP[1] + 10, 1))
        self._ayk_cache = out
        return out

    def _ayk_near(self, p, r):
        x, y = self.ayk_spot()
        return dist(x, y, p.x, p.y) <= r

    def ayk_ready(self):
        """무더기가 다시 돋았나 (벤 지 B["ayk.regrow"]일 지났나)."""
        last = getattr(self, "ayk_cut_day", None)
        return last is None or self.day_no - last >= int(B["ayk.regrow"])

    def ayk_can_cut(self, p):
        return self.season in SEASONS and not self.is_night and self.ayk_ready() and self._ayk_near(p, B["ayk.reach"])

    def _cmd_ayk_cut(self, p, msg):
        if not self._ayk_near(p, B["ayk.reach"]):
            return p.say("아욱 무더기 곁으로 가자.") or True
        if self.season not in SEASONS:
            return p.say("겨울엔 아욱이 땅에 납작 엎드려 있다. 봄이 오면 다시 돋는다.") or True
        if self.is_night:
            return p.say("어두워서 잎이 안 보인다. 날 밝으면 베자.") or True
        if not self.ayk_ready():
            return p.say("벤 자리에서 새순이 막 올라오는 중이다. 며칠 기다리면 또 벨 수 있다.") or True
        got = max(0, p.add(LEAF, int(B["ayk.n"])))
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        self.ayk_cut_day = self.day_no
        p.ayk_cuts = getattr(p, "ayk_cuts", 0) + 1
        p.out.append({"k": "got", "m": f"+아욱 {got}", "item": LEAF})
        p.say(f"부채 같은 아욱 잎줄기를 똑똑 끊었다. 아욱 {got}줌! 벤 자리에서 {int(B['ayk.regrow'])}일이면 또 돋는다. 된장 풀어 국 끓이자.", "good")
        if p.ayk_cuts == 1:
            self.chr_add(f"{p.name}이(가) 풀밭에서 아욱을 벴다")
        return True

    def ayk_side(self, p, item):
        """가을 아욱국은 배가 더 찬다 (items._eat gain)."""
        if item == SOUP and self.season == "가을":
            return B["ayk.fall"]
        return 0

    def ayk_ate(self, p, item):
        if item != SOUP or p.bot:
            return
        p.ayk_soups = getattr(p, "ayk_soups", 0) + 1
        if self.season != "가을":
            if p.ayk_soups == 1:
                p.say("구수한 된장 국물에 아욱이 보들보들하다. 가을 아욱국은 이보다 훨씬 맛있다던데.", "info")
            return
        near = [o for o in self.people.values() if o.bot and o.alive and dist(o.x, o.y, p.x, p.y) <= B["ayk.smell"]]
        if near:
            o = min(near, key=lambda q: dist(q.x, q.y, p.x, p.y))
            p.ayk_smelled = getattr(p, "ayk_smelled", 0) + 1
            who = self.label_for(p, o)
            p.out.append({"k": "chat", "who": o.id, "name": who, "m": "킁킁, 이 냄새 가을 아욱국이로구나! '가을 아욱국은 사립 닫고 먹는다'더니, 혼자 먹기 있기 없기?"})
            p.say(f"{who}이(가) 냄새를 맡고 기웃거린다. 가을 아욱국 한 그릇 건네면 무척 좋아하겠다.", "info")
        else:
            p.say("가을 아욱국 한 그릇. 사립문 닫고 먹는다더니, 과연 남 주기 아까운 맛이다!", "good")

    def ayk_gift(self, p, o, item):
        if item != SOUP or self.season != "가을":
            return
        p.ayk_gifts = getattr(p, "ayk_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["ayk.bond"])

    def ayk_view(self, p):
        """[무더기 x, y, 여기서 벨 수 있나 1/0, 다시 돋았나 1/0] 또는 None (무더기 40m 밖, 겨울)."""
        if p.bot or self.season not in SEASONS:
            return None
        x, y = self.ayk_spot()
        if dist(x, y, p.x, p.y) > 40:
            return None
        return [x, y, 1 if self.ayk_can_cut(p) else 0, 1 if self.ayk_ready() and not self.is_night else 0]
