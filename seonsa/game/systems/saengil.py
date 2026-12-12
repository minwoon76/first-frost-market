"""생일 (사백서른여덟째 장 "생일").

- 이 땅에 처음 깨어난 날이 해마다(계절 길이 × 4일) 생일이다 (bday_today). 그날 아침 알림, 해마다 bday_age +1.
- 생일에 나를 아는 주민(서로 known)이 곁(B["bday.r"]m)에 오면 한 번씩 "생일 축하해요!" 하며 작은 선물을 준다 (bday_gifts).
- **생일 케이크**(가루 2 + 알 2 + 꿀 1 + 밀초 1, 불 곁): 먹으면(food "bday")
  · 생일이면 밀초를 후 불어 소원을 빈다: 기쁨 B["bday.joy"]초, 체력 B["bday.heal"], 기력 가득 (bday_wishes).
    곁 B["bday.r"]m 사람에게 한 조각씩: 배 B["bday.slice"], 기쁨, 서로 이름을 안다 (bday_shared).
  · 생일이 아니면 그냥 달콤하다 (기쁨 절반).
- 기록: bday_made, bday_age, bday_day, bday_wishes, bday_gifts, bday_shared.
"""
from ..config import B
from ..terrain import CYCLE, dist

CAKE = "생일 케이크"
GIFTS = ("열매", "꿀", "조가비", "끈")


class SaengilSystem:
    COMMANDS = {}

    def bday_made_hook(self, p, name):
        if name != CAKE:
            return
        p.bday_made = getattr(p, "bday_made", 0) + 1
        if p.bday_made <= 1 and not p.bot:
            p.say("폭신하게 부푼 빵에 꿀을 바르고 밀초를 꽂았다. 생일 케이크다! 생일날 먹으며 촛불을 불자.", "good")

    def _born_day(self, p):
        return int(getattr(p, "born", 0.0) // CYCLE) + 1

    def bday_today(self, p):
        year = int(B["time.season_days"]) * 4
        d = self.day_no - self._born_day(p)
        return d > 0 and d % year == 0

    def bday_in(self, p):
        """다음 생일까지 남은 날 (오늘이면 0)"""
        year = int(B["time.season_days"]) * 4
        d = self.day_no - self._born_day(p)
        return 0 if d > 0 and d % year == 0 else year - (d % year)

    def bday_eat(self, p):
        """items._eat 가 부른다 (food "bday")."""
        if not self.bday_today(p):
            p.joy = max(getattr(p, "joy", 0.0), B["bday.joy"] * 0.5)
            p.say("달콤하다. 생일날 먹었으면 촛불도 불었을 텐데.", "info")
            return
        p.bday_wishes = getattr(p, "bday_wishes", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["bday.joy"])
        p.hp = min(100.0, p.hp + B["bday.heal"])
        p.stamina = 100.0
        n = 0
        for o in self.people.values():
            if o is p or not o.active or o.downed or dist(o.x, o.y, p.x, p.y) > B["bday.r"]:
                continue
            o.hunger = min(100.0, o.hunger + B["bday.slice"])
            o.joy = max(getattr(o, "joy", 0.0), B["bday.joy"] * 0.6)
            o.known.add(p.id)
            p.known.add(o.id)
            n += 1
            if not o.bot:
                o.say(f"{p.name}의 생일 케이크를 한 조각 나눠 먹었다. 생일 축하 노래를 불렀다!", "good")
        p.bday_shared = getattr(p, "bday_shared", 0) + n
        self.broadcast(f"♪ 생일 축하합니다~ {p.name}이(가) 밀초를 후 불었다!", "sound", p.x, p.y, 25)
        p.say(f"눈을 감고 소원을 빌며 촛불을 후 불었다. {'곁의 ' + str(n) + '명과 케이크를 나눴다. ' if n else ''}이 땅에서 맞는 {getattr(p, 'bday_age', 1)}번째 생일. 다시 힘이 난다.", "good")

    def _step_saengil(self, dt):
        self._bday_acc = getattr(self, "_bday_acc", 0.0) + dt
        if self._bday_acc < 2.0:
            return
        self._bday_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or not self.bday_today(p):
                continue
            if getattr(p, "bday_day", None) != self.day_no:
                p.bday_day = self.day_no
                p.bday_age = getattr(p, "bday_age", 0) + 1
                p.bday_from = []
                p.say(f"오늘은 이 땅에 처음 깨어난 지 꼭 {p.bday_age}년 되는 날, 생일이다! 생일 케이크(가루·알·꿀·밀초)를 구워 촛불을 불어 볼까.", "good")
            got = getattr(p, "bday_from", None)
            if got is None:
                got = p.bday_from = []
            for o in self.people.values():
                if not o.bot or not o.alive or not o.present or o.downed or o.id in got or p.id not in o.known:
                    continue
                if dist(o.x, o.y, p.x, p.y) > B["bday.r"]:
                    continue
                got.append(o.id)
                g = GIFTS[self.rng.randrange(len(GIFTS))]
                if p.add(g):
                    p.bday_gifts = getattr(p, "bday_gifts", 0) + 1
                o.joy = max(getattr(o, "joy", 0.0), 60.0)
                p.out.append({"k": "chat", "who": o.id, "name": self.label_for(p, o), "m": f"오늘 생일이죠? 축하해요! {g} 하나 받아요."})
