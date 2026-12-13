"""기러기 (백일흔넷째 장 "기러기").

- 가을 낮이면 기러기 떼가 ㅅ자로 하늘을 가로질러 남쪽으로 간다 (self._geese, 저장 안 함, 사람 곁에 초당 B["gireogi.rate"]).
  떼: [id, x, y, 마리, 난 때]. 북쪽 B["gireogi.span"]m 에서 나타나 B["gireogi.speed"]m/s 로 남쪽으로 날아간다.
- 기러기 보기(gireogi_watch): 떼가 B["gireogi.reach"]m 안 하늘에 있을 때. 떼마다 한 번.
  겨울이 며칠 남았는지 알게 되고, B["gireogi.secs"]초 동안 땔감(나무·장작) 하는 손이 B["gireogi.hurry"]배로 빨라진다 (겨울 채비 서두름).
- 목기러기(레시피, 장작 1 + 돌날): 혼례 때 지니고 있으면 둘이 짝 기러기를 나눈다. 짝이 된 뒤에도 곁의 짝에게 건넬 수 있다 (gireogi_give).
  둘 다 gireogi_wed: 짝이 곁에 있을 때 덜 추운 배율(wed.warm)에 B["gireogi.wed_warm"]를 더 곱한다. 기러기는 평생 한 짝.
- 기록: gireogi_seen, gireogi_wed.
"""
from ..config import B
from ..terrain import dist

GOOSE = "목기러기"


class GireogiSystem:
    COMMANDS = {
        "gireogi_watch": ("_cmd_gireogi_watch", True),
        "gireogi_give": ("_cmd_gireogi_give", True),
    }

    def init_gireogi(self):
        self._geese = []
        self._gr_acc = 0.0

    def _step_gireogi(self, dt):
        geese = getattr(self, "_geese", None)
        if geese is None:
            self.init_gireogi()
            geese = self._geese
        sp = B["gireogi.speed"]
        span = B["gireogi.span"]
        for f in geese:
            f[2] += sp * dt
        self._geese = [f for f in geese if self.t - f[4] < 2 * span / max(0.1, sp)]
        self._gr_acc += dt
        if self._gr_acc < 1.0:
            return
        n, self._gr_acc = int(self._gr_acc), self._gr_acc - int(self._gr_acc)
        if self.season != "가을" or self.dark > 0.4 or len(self._geese) >= 3:
            return
        ppl = [p for p in self.people.values() if p.alive and p.active and not p.bot and not getattr(p, "waiting_train", False)]
        for _ in range(n):
            if ppl and self.rng.random() < B["gireogi.rate"]:
                p = self.rng.choice(ppl)
                self._geese.append([self.nid(), p.x + self.rng.uniform(-25, 25), p.y - span, self.rng.randint(5, 11), self.t])
                break

    def gireogi_view(self, vx, vy):
        return [[f[0], round(f[1], 1), round(f[2], 1), f[3]] for f in getattr(self, "_geese", [])
                if vx is None or (abs(f[1] - vx) < 110 and abs(f[2] - vy) < 110)]

    def gireogi_near(self, p):
        for f in getattr(self, "_geese", []):
            if dist(f[1], f[2], p.x, p.y) < B["gireogi.reach"] and f[0] not in getattr(p, "_gr_watched", ()):
                return f
        return None

    def gireogi_unseen(self, p):
        """아직 올려다보지 않은 기러기 떼가 곁에 있나 (본 떼는 단추를 감춘다: 재미 시험 115, E 마다 같은 떼를 또 봄)"""
        f = self.gireogi_near(p)
        return f if f and f[0] not in getattr(p, "_gr_watched", ()) else None

    def _cmd_gireogi_watch(self, p, msg):
        f = self.gireogi_near(p)
        if not f:
            return p.say("하늘에 기러기가 안 보인다.", "info")
        if not hasattr(p, "_gr_watched"):
            p._gr_watched = set()
        p._gr_watched.add(f[0])
        p.gireogi_seen = getattr(p, "gireogi_seen", 0) + 1
        p.gireogi_until = self.t + B["gireogi.secs"]
        left = self.season_day()[1]
        p.joy = max(getattr(p, "joy", 0.0), 60.0)
        p.say(f"끼룩끼룩, 기러기 {f[3]}마리가 ㅅ자로 남쪽으로 날아간다. 겨울이 {left}일 남았다. 땔감을 서두르자!", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 하늘의 기러기 떼를 올려다본다.", p.x, p.y)

    def gireogi_hurry(self, p, kind):
        if kind == "tree" and self.t < getattr(p, "gireogi_until", 0.0):
            return B["gireogi.hurry"]
        return 1.0

    def gireogi_wedding(self, p, o):
        """_wed 에서 부른다: 둘 중 하나가 목기러기를 지녔으면 짝 기러기."""
        for a in (p, o):
            if a.has(GOOSE):
                a.take(GOOSE, 1)
                p.gireogi_wed = o.gireogi_wed = True
                self.broadcast(f"{a.name}이(가) 목기러기를 올렸다. 기러기는 평생 한 짝만 둔다.", "good", x=p.x, y=p.y)
                return True
        return False

    def _cmd_gireogi_give(self, p, msg):
        o = self.spouse_of(p)
        if not o or not self.spouse_near(p, 6):
            return p.say("곁에 짝이 없다.", "info")
        if not p.has(GOOSE):
            return p.say("목기러기가 없다. 장작을 돌날로 깎아 만들자.", "info")
        if getattr(p, "gireogi_wed", False):
            return p.say("이미 짝과 목기러기를 나눴다.", "info")
        p.take(GOOSE, 1)
        p.gireogi_wed = o.gireogi_wed = True
        p.joy = max(getattr(p, "joy", 0.0), 120.0)
        o.joy = max(getattr(o, "joy", 0.0), 120.0)
        p.say(f"{o.name}에게 목기러기 한 쌍을 건넸다. 기러기처럼 평생 한 짝. {o.name}이(가) 웃는다.", "good")

    def gireogi_warm(self, p):
        return B["gireogi.wed_warm"] if getattr(p, "gireogi_wed", False) else 1.0
