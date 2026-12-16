"""굴뚝새 (육백마흔여섯째 장 "굴뚝새").

- 겨울이면 손가락만 한 굴뚝새가 따뜻한 처마 밑을 찾는다.
- 모이 주기 (gts_feed): 겨울, 내 집(쉼터) 안에서 열매 하나를 처마에 얹는다. 하루 한 번.
  처음 주면 굴뚝새가 그 집 처마에 깃든다 (집 짐 inv "굴뚝새" = 해 번호, "굴뚝새밥" = 준 날).
  굴뚝(gulttuk.py)이 있는 집은 따뜻해 첫날부터 깃든다; 없으면 B["gts.settle"]번 줘야 깃든다.
- B["gts.hungry"]일 넘게 모이를 안 주면 떠난다.
- 깃든 동안 아침(낮의 B["gts.morn"] 몫 안)마다 집에 있는 집주인에게 처마 밑에서 노래한다 (_step_gulttuksae 10초):
  외로움 −B["gts.ease"], 기쁨 B["gts.joy"]초 (gts_songs).
- 이듬해 겨울 첫 모이에 "작년 그 굴뚝새가 돌아왔다" (gts_back).
- 기록(사람): gts_feeds, gts_songs, gts_back.
"""
from ..config import B
from ..terrain import CYCLE, DAY_LEN

BIRD, FED, CNT = "굴뚝새", "굴뚝새밥", "굴뚝새정"


class GulttuksaeSystem:
    COMMANDS = {"gts_feed": ("_cmd_gts_feed", True)}

    def _gts_year(self):
        return (self.day_no - 1) // 24

    def _gts_home(self, p):
        s = self.in_shelter(p.x, p.y)
        return s if s and s.owner == p.id else None

    def _cmd_gts_feed(self, p, msg):
        if self.season != "겨울":
            return p.say("굴뚝새는 겨울에 처마 밑을 찾아온다.") or True
        s = self._gts_home(p)
        if not s:
            return p.say("내 집 처마 밑에 모이를 얹어 두자. 집 안으로 들어가자.") or True
        if s.inv.get(FED, -1) == self.day_no:
            return p.say("오늘 모이는 벌써 얹었다.") or True
        if not p.take("열매", 1):
            return p.say("모이로 줄 열매가 없다.") or True
        year = self._gts_year()
        was = s.inv.get(BIRD)
        s.inv[FED] = self.day_no
        s.inv[CNT] = s.inv.get(CNT, 0) + 1
        p.gts_feeds = getattr(p, "gts_feeds", 0) + 1
        self.structs_changed = True
        if was == year:
            p.say("처마 밑에 열매를 얹었다. 굴뚝새가 쪼르르 내려와 콕콕 쪼아 먹는다.", "good")
            return True
        warm = bool(s.inv.get("굴뚝"))
        if was is not None and was == year - 1:
            s.inv[BIRD] = year
            p.gts_back = getattr(p, "gts_back", 0) + 1
            p.say("치르르르! 작년 그 굴뚝새다. 꼬리를 바짝 세우고 처마 밑 제 자리로 쏙 들어간다. 돌아왔구나.", "good")
            self.chr_add(f"{p.name}의 집 처마에 작년 굴뚝새가 다시 돌아왔다")
            return True
        if warm or s.inv[CNT] >= B["gts.settle"]:
            s.inv[BIRD] = year
            p.say("꼬리를 쫑긋 세운 손가락만 한 갈색 새가 처마 밑에 깃들었다. 굴뚝새다. 겨우내 같이 살자.", "good")
            if p.gts_feeds == 1 or not getattr(p, "_gts_told", 0):
                p._gts_told = 1
                self.chr_add(f"{p.name}의 집 처마 밑에 굴뚝새가 깃들었다")
        else:
            p.say(f"처마에 열매를 얹었다. 작은 새가 기웃거리다 날아간다. 몇 번 더 주면 깃들겠다 ({s.inv[CNT]}/{int(B['gts.settle'])}). 굴뚝이 있으면 더 좋아할 텐데.", "good")
        return True

    def _step_gulttuksae(self, dt):
        self._gts_acc = getattr(self, "_gts_acc", 0.0) + dt
        if self._gts_acc < 10.0:
            return
        self._gts_acc = 0.0
        if self.season != "겨울":
            return
        year = self._gts_year()
        morning = (self.t % CYCLE) < DAY_LEN * B["gts.morn"]
        for s in list(self.structs.values()):
            if s.inv.get(BIRD) != year:
                continue
            if self.day_no - s.inv.get(FED, self.day_no) > B["gts.hungry"]:
                s.inv[BIRD] = year - 2   # 떠났다 (내년에 안 돌아온다)
                s.inv[CNT] = 0
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and not o.bot and o.active:
                    o.say("며칠 모이를 안 줬더니 처마 밑 굴뚝새가 떠났다.", "warn")
                continue
            if not morning or s.inv.get("굴뚝새노래") == self.day_no:
                continue
            o = self.people.get(s.owner)
            if not o or o.bot or not o.alive or not o.active or self.in_shelter(o.x, o.y) is not s:
                continue
            s.inv["굴뚝새노래"] = self.day_no
            o.gts_songs = getattr(o, "gts_songs", 0) + 1
            o.joy = max(getattr(o, "joy", 0.0), B["gts.joy"])
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(o, B["gts.ease"])
            o.say("치르르르 찌르르… 처마 밑 굴뚝새가 아침 노래를 한다. 몸집보다 목청이 크다.", "good")

    def gts_view(self, p):
        """[집 x, y, 새 있나, 오늘 모이 줬나, 집 안인가, 굴뚝 있나] — 겨울, 내 집이 B["gts.show"]m 안."""
        if p.bot or self.season != "겨울":
            return None
        best = None
        for s in self.structs.values():
            if s.owner != p.id or self.in_shelter(s.x, s.y) is not s:
                continue
            d = (s.x - p.x) ** 2 + (s.y - p.y) ** 2
            if d <= B["gts.show"] ** 2 and (best is None or d < best[0]):
                best = (d, s)
        if not best:
            return None
        s = best[1]
        return [s.x, s.y, 1 if s.inv.get(BIRD) == self._gts_year() else 0, 1 if s.inv.get(FED, -1) == self.day_no else 0,
                1 if self.in_shelter(p.x, p.y) is s else 0, 1 if s.inv.get("굴뚝") else 0]
