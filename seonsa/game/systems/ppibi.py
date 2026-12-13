"""삐비 (육백쉰한째 장 "삐비").

- 마을 둘레 풀밭 한 곳(ppb_spot, 할미꽃·종다리·구절초·엉겅퀴 풀밭과 25m 떨어진 곳)이 띠밭이다.
  봄이 오면 띠 새순 속에 말랑한 이삭, 삐비가 밴다. 봄 B["ppb.late"]일째부터는 쇠어 하얀 띠꽃이 피어 못 먹는다.
- 삐비 뽑기 (ppb_pull): 봄 낮 띠밭 B["ppb.r"]m 안, 하루 한 번. 쏙쏙 뽑아 "삐비" 2~5개 (굴림).
  곁(B["ppb.pair"]m) 아는 이웃에게 하나씩 나눠 준다 (정 +1, 외로움 −B["ppb.ease"]).
- 삐비를 씹으면 (items food) 달큰하고, 그 봄 처음 씹은 사람은 어릴 적 둑길이 떠올라 고향 그리움이 B["ppb.hyang"] 준다 (ppb_ate).
- 기록: ppb_pulls, ppb_shared, ppb_years.
"""
import math
import zlib

from ..config import B
from ..terrain import CAMP, CYCLE, DAY_LEN, MEADOW, dist

ITEM = "삐비"


class PpibiSystem:
    COMMANDS = {"ppb_pull": ("_cmd_ppb_pull", True)}

    def ppb_spot(self):
        c = getattr(self, "_ppb_cache", None)
        if c is not None:
            return c
        avoid = []
        for f in ("hlm_spot", "jdr_field", "gjc_spot", "ekg_spot"):
            if hasattr(self, f):
                v = getattr(self, f)()
                avoid.append((v[0], v[1]))
        best, best_n = None, -1
        for k in range(200):
            h = zlib.crc32(f"ppb:{k}".encode())
            a = math.radians(h % 360)
            r = B["ppb.near"] + (h >> 9) % max(1, int(B["ppb.far"] - B["ppb.near"]))
            x, y = CAMP[0] + math.cos(a) * r, CAMP[1] + math.sin(a) * r
            if self.cell(x, y) != MEADOW or any(dist(x, y, ax, ay) < 25 for ax, ay in avoid):
                continue
            n = sum(1 for dx in (-4, 0, 4) for dy in (-4, 0, 4) if self.cell(x + dx, y + dy) == MEADOW)
            if n > best_n:
                best, best_n = (round(x, 1), round(y, 1)), n
                if n == 9:
                    break
        self._ppb_cache = best or (round(CAMP[0], 1), round(CAMP[1] - B["ppb.near"], 1))
        return self._ppb_cache

    def ppb_stage(self):
        """0 없음, 1 삐비(봄 이른 날), 2 띠꽃(쇰)."""
        if self.season != "봄":
            return 0
        return 1 if self.season_day()[0] < B["ppb.late"] else 2

    def _ppb_year(self):
        return (self.day_no - 1) // 24

    def _cmd_ppb_pull(self, p, msg):
        st = self.ppb_stage()
        if not st:
            return p.say("삐비는 봄에 띠밭에서 밴다.") or True
        x, y = self.ppb_spot()
        if dist(x, y, p.x, p.y) > B["ppb.r"]:
            return p.say("띠밭으로 가자.") or True
        if (self.t % CYCLE) >= DAY_LEN:
            return p.say("어두워서 삐비가 안 보인다.") or True
        if st == 2:
            return p.say("삐비가 쇠어 하얀 띠꽃이 됐다. 질겨서 못 먹는다. 내년 봄 일찍 오자.") or True
        if getattr(p, "ppb_day", None) == self.day_no:
            return p.say("오늘은 실컷 뽑았다. 남은 건 내일 뽑자.") or True
        p.ppb_day = self.day_no
        n = 2 + zlib.crc32(f"ppb:{p.id}:{self.day_no}".encode()) % 4
        p.add(ITEM, n)
        p.ppb_pulls = getattr(p, "ppb_pulls", 0) + 1
        p.say(f"띠 새순 속 볼록한 데를 쏙 뽑았다. 삐비 {n}개! 껍질을 까면 하얀 솜 같은 속살이 나온다.", "good")
        given = []
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) > B["ppb.pair"] or not p.take(ITEM, 1):
                continue
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(o, B["ppb.ease"])
            given.append(o.name)
            o.say("삐비네! 질겅질겅… 달다. 어릴 때 생각난다.")
        if given:
            p.ppb_shared = getattr(p, "ppb_shared", 0) + len(given)
            p.say(f"{', '.join(given)}에게 하나씩 나눠 줬다. 다 같이 질겅질겅.", "good")
        if p.ppb_pulls == 1:
            self.chr_add(f"{p.name}이(가) 봄 띠밭에서 삐비를 뽑았다")
        return True

    def ppb_ate(self, p, item):
        if item != ITEM:
            return
        year = self._ppb_year()
        if getattr(p, "ppb_year", None) == year:
            return
        p.ppb_year = year
        p.ppb_years = getattr(p, "ppb_years", 0) + 1
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["ppb.hyang"])
        p.say("질겅질겅… 달큰한 풀물. 어릴 적 할머니 댁 둑길에서 뽑아 먹던 그 맛이다. 마음이 조금 놓인다.", "good")

    def ppb_view(self, p):
        """[x, y, 철(1 삐비·2 띠꽃), 곁, 오늘 뽑았나] — B["ppb.show"]m 안."""
        st = self.ppb_stage()
        if p.bot or not st:
            return None
        x, y = self.ppb_spot()
        d = dist(x, y, p.x, p.y)
        if d > B["ppb.show"]:
            return None
        return [x, y, st, 1 if d <= B["ppb.r"] else 0, 1 if getattr(p, "ppb_day", None) == self.day_no else 0]
