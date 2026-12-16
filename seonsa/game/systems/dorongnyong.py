"""도롱뇽 (육백둘째 장 "도롱뇽").

- 마을 위쪽 강 동쪽 둑에 찬 샘물이 고이는 작은 웅덩이가 있다 (drn_spot, 불에서 60m 넘게 위쪽).
  도롱뇽은 아주 맑은 물에만 알을 낳는다 — 알이 있으면 이 물이 깨끗하다는 표시다.
- 봄 낮, 웅덩이 곁(B["drn.r"]m)에서 돌을 살그머니 들추면(drn_look, 하루 한 번)
  돌 밑에 투명한 순대 같은 알 주머니가 붙어 있다. 올해 알 주머니 수 = B["drn.base"] + crc32(해)%3 − 가져간 수.
  해마다 처음 보면 고향 생각이 B["drn.hyang"] 덜어진다 (어릴 적 개울에서 보던 그것).
  곁(B["drn.with"]m)에 아는 이웃이 있으면 하루 한 번 정 +1.
- 알 가져가기(drn_take, 봄, 하루 한 번): "도롱뇽 알" 하나 (옛날 보약, 먹으면 체력 +B["drn.heal"]).
  곁 이웃이 "다 가져가면 내년엔 없다"고 한마디. 마지막 하나까지 가져가면 마을 이야기에 남는다.
- 그냥 두면 여름에 아가미 달린 새끼 도롱뇽이 웅덩이를 헤엄친다. 여름에 들여다보면(drn_look, 하루 한 번)
  남은 알 주머니마다 새끼가 깨어 있다 — 해마다 처음이면 기쁨, 새끼 수만큼 drn_babies (별명 "도롱뇽 지킴이").
- 기록: drn_day, drn_year(봄에 처음 본 해), drn_syear(여름에 처음 본 해), drn_looks, drn_takes, drn_babies, drn_cheer_day, drn_take_day.
  올해 가져간 수(w.drn_taken)는 저장하지 않는다.
"""
import zlib

from ..config import B
from ..terrain import CAMP, CLIFF, ROCK, WATER, dist, river_w, river_x

EGG = "도롱뇽 알"


class DorongnyongSystem:
    COMMANDS = {"drn_look": ("_cmd_drn_look", True), "drn_take": ("_cmd_drn_take", True)}

    def drn_spot(self):
        s = getattr(self, "_drn_cache", None)
        if s:
            return s
        bad = (WATER, CLIFF, ROCK)
        first = None
        for k in range(60):
            y = CAMP[1] - 60 - 2 * k
            x = river_x(y) + river_w(y) / 2 + 4
            first = first or (x, y)
            if self.cell(x, y) not in bad and self.cell(x + 2, y) not in bad and self.cell(x, y - 2) not in bad:
                first = (x, y)
                break
        self._drn_cache = (round(first[0], 1), round(float(first[1]), 1))
        return self._drn_cache

    def _drn_year(self):
        """봄에 바뀌는 해 번호 (봄 알과 그 여름 새끼가 같은 해)."""
        return ((self.day_no - 1) // max(1, int(B["time.season_days"])) + 1) // 4

    def drn_eggs(self):
        y = self._drn_year()
        n = int(B["drn.base"]) + zlib.crc32(f"drn:{y}".encode()) % 3
        return max(0, n - getattr(self, "drn_taken", {}).get(y, 0))

    def _drn_d(self, p):
        x, y = self.drn_spot()
        return dist(x, y, p.x, p.y)

    def _drn_ok(self):
        return self.season in ("봄", "여름") and self.dark < 0.5

    def _drn_cheer(self, p, line):
        if getattr(p, "drn_cheer_day", None) == self.day_no:
            return None
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["drn.with"]:
                p.drn_cheer_day = self.day_no
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                o.say(line)
                return o
        return None

    def _cmd_drn_look(self, p, msg):
        if self._drn_d(p) > B["drn.r"]:
            return p.say("샘물 웅덩이 곁으로 가자.") or True
        if not self._drn_ok():
            return p.say("물이 차고 조용하다. 도롱뇽은 봄에 알을 낳는다.") or True
        if getattr(p, "drn_day", None) == self.day_no:
            return p.say("오늘은 이미 웅덩이를 들여다봤다. 너무 자주 들추면 알이 떨어진다.") or True
        p.drn_day = self.day_no
        p.drn_looks = getattr(p, "drn_looks", 0) + 1
        yr, n = self._drn_year(), self.drn_eggs()
        x, y = self.drn_spot()
        p.out.append({"k": "fx", "fx": "bubble", "x": x, "y": y, "n": 5})
        if self.season == "봄":
            if n <= 0:
                return p.say("돌을 들췄다... 텅 비었다. 올해 알은 다 가져가 버렸다. 물만 맑다.", "warn") or True
            first = getattr(p, "drn_year", None) != yr
            p.drn_year = yr
            if first:
                self._hyang_add(p, -B["drn.hyang"])
            self._drn_cheer(p, "쉿, 살살. 이 물 진짜 맑구나. 도롱뇽은 더러운 물엔 안 낳는대.")
            p.say(f"돌을 살그머니 들췄다. 돌 밑에 투명한 순대 같은 알 주머니가 {n}개 붙어 있다! 까만 점이 콕콕."
                  + (" 어릴 적 개울에서 보던 그거다. 이 물은 깨끗하다." if first else ""), "good")
            if p.drn_looks == 1:
                self.chr_add(f"{p.name}이(가) 샘물 웅덩이에서 도롱뇽 알을 찾았다")
            return True
        # 여름: 깨어난 새끼
        if n <= 0:
            return p.say("웅덩이가 조용하다. 봄에 알을 다 가져가서 새끼가 없다.", "warn") or True
        babies = n * int(B["drn.per"])
        if getattr(p, "drn_syear", None) != yr:
            p.drn_syear = yr
            p.drn_babies = getattr(p, "drn_babies", 0) + babies
            p.joy = max(getattr(p, "joy", 0.0), B["drn.joy"])
            self._drn_cheer(p, "봐 봐, 아가미가 깃털 같아! 봄에 알을 두길 잘했다.")
            p.say(f"웅덩이에 아가미가 깃털처럼 하늘거리는 새끼 도롱뇽이 {babies}마리쯤 헤엄친다. 알을 두길 잘했다!", "good")
            if p.drn_babies >= B["drn.babies_story"] and p.drn_babies - babies < B["drn.babies_story"]:
                self.chr_add(f"{p.name}이(가) 지킨 샘물 웅덩이에 새끼 도롱뇽이 가득하다")
        else:
            p.say(f"새끼 도롱뇽들이 꼬물꼬물. 벌써 다리가 돋았다.")
        return True

    def _cmd_drn_take(self, p, msg):
        if self._drn_d(p) > B["drn.r"]:
            return p.say("샘물 웅덩이 곁으로 가자.") or True
        if self.season != "봄" or self.dark >= 0.5:
            return p.say("도롱뇽 알은 봄 낮에만 찾을 수 있다.") or True
        if getattr(p, "drn_take_day", None) == self.day_no:
            return p.say("오늘은 하나 가져왔다. 더 가져가면 남는 게 없다.") or True
        if self.drn_eggs() <= 0:
            return p.say("알이 하나도 없다.") or True
        if not p.add(EGG):
            return p.say("가방이 꽉 찼다.", "warn") or True
        p.drn_take_day = self.day_no
        yr = self._drn_year()
        if not hasattr(self, "drn_taken"):
            self.drn_taken = {}
        self.drn_taken[yr] = self.drn_taken.get(yr, 0) + 1
        p.drn_takes = getattr(p, "drn_takes", 0) + 1
        p.out.append({"k": "got", "m": "+" + EGG, "item": EGG})
        left = self.drn_eggs()
        for o in self.people.values():
            if o is not p and o.bot and o.alive and o.active and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["drn.with"]:
                o.say("하나만이다? 다 가져가면 내년엔 도롱뇽이 없어.")
                break
        p.say("미끈미끈한 알 주머니 하나를 떼어 왔다. 옛날엔 봄 보약이라고 후루룩 삼켰다던데..."
              + (f" 남은 알 {left}개." if left else " 마지막 하나였다. 웅덩이가 텅 비었다."), "warn" if not left else "")
        if not left:
            self.chr_add(f"{p.name}이(가) 샘물 웅덩이의 도롱뇽 알을 마지막 하나까지 가져갔다")
        return True

    def drn_ate(self, p, item):
        """items._eat 뒤: 도롱뇽 알은 봄 보약."""
        if item != EGG:
            return
        p.hp = min(100.0, p.hp + B["drn.heal"])

    def drn_view(self, p):
        """[x, y, 철(0 봄·1 여름), 알 수, 곁, 오늘 봄, 오늘 가져감] — 봄·여름 낮 B["drn.show"]m 안."""
        if p.bot or not self._drn_ok():
            return None
        d = self._drn_d(p)
        if d > B["drn.show"]:
            return None
        x, y = self.drn_spot()
        return [x, y, 0 if self.season == "봄" else 1, self.drn_eggs(), 1 if d <= B["drn.r"] else 0,
                1 if getattr(p, "drn_day", None) == self.day_no else 0,
                1 if getattr(p, "drn_take_day", None) == self.day_no else 0]
