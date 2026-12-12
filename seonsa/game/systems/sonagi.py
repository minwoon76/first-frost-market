"""소나기와 토란잎 (백아흔한째 장 "소나기").

- 여름 맑은 날 오후(하루의 B["sonagi.from"]~B["sonagi.to"] 사이)엔 하루 한 번 B["sonagi.chance"] 확률로
  마른하늘에 소나기가 쏟아진다 (B["sonagi.min"]~B["sonagi.max"]초, 장마 땐 없다). wx.sonagi.
  소나기가 그치면 무지개가 B["sonagi.bow"]배 잘 뜬다 (mujigae.py).
- 비를 긋는 법: 큰 나무 밑(B["sonagi.tree_r"]m 안)에 서면 젖는 몫이 B["sonagi.tree"]배, 토란잎을 쓰면 B["sonagi.leaf"]배
  (weather.py 젖음 × straw_wet × sonagi_wet). 소나기든 그냥 비든 같다. 다만 폭우 땐 나무 밑이 벼락을 부른다.
  토란잎은 비를 맞을 때 분마다 B["sonagi.tear"] 확률로 찢어진다.
- 토란: 여름엔 물가(강둑에서 B["sonagi.bank"]m 안) 풀숲·삼밭을 뜯다가 B["sonagi.leaf_find"] 확률로 커다란 **토란잎**을,
  가을엔 B["sonagi.root_find"] 확률로 **토란** 2를 캔다. 토란 2를 토기에 끓이면 토란국 2.
- 기록: sonagi_seen, sonagi_dry(소나기 속에서 비를 그은 초), toran_leaves, toran_roots.
"""
from ..config import B
from ..terrain import CYCLE, in_wreck, river_w, river_x

LEAF = "토란잎"
ROOT = "토란"


class SonagiSystem:
    def sonagi_on(self):
        return self.t < getattr(self, "sonagi_until", 0.0)

    def sonagi_bow(self):
        end = getattr(self, "sonagi_until", 0.0)
        return B["sonagi.bow"] if end and 0 <= self.t - end < 120 else 1.0

    def sonagi_under_tree(self, p):
        return bool(self.res_near(p.x, p.y, B["sonagi.tree_r"], "tree", need_amt=False))

    def sonagi_wet(self, p):
        """젖는 몫에 곱하는 배율: 나무 밑·토란잎"""
        k = 1.0
        if p.has(LEAF):
            k *= B["sonagi.leaf"]
        if self.sonagi_under_tree(p):
            k *= B["sonagi.tree"]
        return k

    def toran_find(self, p, r):
        if p.bot or r.kind not in ("grass", "hemp") or abs(r.x - river_x(r.y)) - river_w(r.y) / 2 > B["sonagi.bank"]:
            return False
        if self.season == "여름":
            item, n, ch = LEAF, 1, B["sonagi.leaf_find"]
        elif self.season == "가을":
            item, n, ch = ROOT, 2, B["sonagi.root_find"]
        else:
            return False
        if self.rng.random() >= ch or p.add(item, n) <= 0:
            return False
        p.out.append({"k": "got", "m": f"+{item} {n}", "item": item})
        if item == LEAF:
            p.toran_leaves = getattr(p, "toran_leaves", 0) + 1
            if p.toran_leaves <= 2:
                p.say("물가에 우산만 한 토란잎이 펼쳐져 있다. 물방울이 또르르 구른다. 하나 꺾었다. 소나기 올 때 쓰자.", "good")
        else:
            p.toran_roots = getattr(p, "toran_roots", 0) + 1
            if p.toran_roots <= 2:
                p.say("토란 줄기 밑을 파니 털북숭이 알토란이 줄줄이 나온다. 날로 먹으면 입이 아리니 끓여 먹자.", "good")
        return True

    def _sonagi_start(self):
        self.weather = "rain"
        dur = self.rng.uniform(B["sonagi.min"], B["sonagi.max"])
        self.weather_until = self.t + dur
        self.sonagi_until = self.t + dur
        for p in self.people.values():
            if p.alive and p.active:
                p.sonagi_seen = getattr(p, "sonagi_seen", 0) + 1
        self.broadcast("후드득! 마른하늘에 소나기가 쏟아진다. 큰 나무 밑이나 토란잎 아래로! 금방 그칠 거다.", "weather")

    def _step_sonagi(self, dt):
        self._sonagi_acc = getattr(self, "_sonagi_acc", 0.0) + dt
        if self._sonagi_acc < 2.0:
            return
        step, self._sonagi_acc = self._sonagi_acc, 0.0
        if self.weather in ("rain", "storm"):
            self._sonagi_rain(step)
            return
        if self.season != "여름" or self.weather != "clear" or self.jangma_on():
            return
        tod = self.tod / CYCLE
        if not (B["sonagi.from"] <= tod < B["sonagi.to"]) or getattr(self, "_sonagi_day", -1) == self.day_no:
            return
        self._sonagi_day = self.day_no
        if self.rng.random() < B["sonagi.chance"]:
            self._sonagi_start()

    def _sonagi_rain(self, step):
        mins = step / 60.0
        sonagi = self.sonagi_on()
        for p in self.people.values():
            if not p.alive or not p.active or self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y):
                continue
            leaf = p.has(LEAF)
            if sonagi and (leaf or self.sonagi_under_tree(p)):
                before = getattr(p, "sonagi_dry", 0.0)
                p.sonagi_dry = before + step
                if before < 20 <= p.sonagi_dry and not p.bot:
                    p.say("토란잎을 머리에 쓰니 빗방울이 또르르 굴러떨어진다. 보송하다." if leaf
                          else "큰 나무 밑에 쪼그려 앉아 소나기를 긋는다. 잎사귀 사이로 빗줄기가 하얗다.", "good")
            if leaf and self.rng.random() < B["sonagi.tear"] * mins:
                p.take(LEAF, 1)
                if not p.bot:
                    p.say("빗줄기에 토란잎이 찢어졌다.", "warn")
