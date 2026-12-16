"""눈 위 발자국 (백쉰일곱째 장 "발자국").

- 겨울엔 땅에 눈이 덮여, 짐승·호랑이·사람이 B["balja.step"]m 걸을 때마다 발자국이 찍힌다 (self.prints, 저장 안 함).
  발자국은 B["balja.life"]초 뒤 사라지고, 눈이 내리면(겨울 비) B["balja.snow"]배 빨리 덮인다. 많아야 B["balja.cap"]개.
- 발자국 살피기(balja_read): 곁(B["balja.reach"]m) 발자국을 보고 무슨 짐승이, 어느 쪽으로, 얼마나 전에 지나갔는지 안다.
  호랑이 발자국이 B["balja.fresh"]초 안이면 바짝 경계한다 (지금 호랑이가 있는 쪽과 거리를 어림한다).
- 집 곁(B["balja.home"]m)에 호랑이 발자국이 찍히면 집주인에게 하루 한 번 알린다 (balja_warned).
- 기록: balja_reads, balja_tiger(호랑이 발자국 읽은 번), balja_warned.
"""
import math

from ..config import B
from ..terrain import dist
from .tower import direction
from .village import struct_role

NAMES = {"tiger": "호랑이", "rabbit": "토끼", "deer": "사슴", "boar": "멧돼지", "pheasant": "꿩", "bear": "곰", "horse": "들말", "person": "사람"}


class BaljaSystem:
    COMMANDS = {
        "balja_read": ("_cmd_balja_read", True),
    }

    def init_balja(self):
        self.prints = []          # [x, y, kind, 방향(라디안), 찍힌 때, 누구 id]
        self._bj_last = {}        # "a12" → (x, y)
        self._bj_acc = 0.0

    def _balja_walkers(self):
        for a in self.animals.values():
            yield "a%d" % a.id, a.kind, a.x, a.y, a.id
        for tg in self.tigers.values():
            yield "t%d" % tg.id, "tiger", tg.x, tg.y, tg.id
        for p in self.people.values():
            if p.alive and p.present and not p.waiting_train and not self.in_shelter(p.x, p.y):
                yield "p%d" % p.id, "person", p.x, p.y, p.id

    def _step_balja(self, dt):
        self._bj_acc += dt
        if self._bj_acc < 1.0:
            return
        step, self._bj_acc = self._bj_acc, 0.0
        if self.season != "겨울":
            if self.prints:
                self.prints = []
            self._bj_last.clear()
            return
        life = B["balja.life"] / (B["balja.snow"] if getattr(self, "weather", None) in ("rain", "storm") else 1.0)
        if self.prints and self.t - self.prints[0][4] > life:
            self.prints = [q for q in self.prints if self.t - q[4] <= life]
        seen = set()
        gap = B["balja.step"]
        for key, kind, x, y, wid in self._balja_walkers():
            seen.add(key)
            last = self._bj_last.get(key)
            if last is None:
                self._bj_last[key] = (x, y)
                continue
            d = dist(x, y, last[0], last[1])
            if d < gap:
                continue
            self._bj_last[key] = (x, y)
            if d > gap * 30:   # 뛰어넘음(열차·되살아남): 이어 찍지 않는다
                continue
            self.prints.append([round(x, 1), round(y, 1), kind, round(math.atan2(y - last[1], x - last[0]), 2), self.t, wid])
            if kind == "tiger":
                self._balja_home_warn(x, y)
        for k in [k for k in self._bj_last if k not in seen]:
            del self._bj_last[k]
        cap = int(B["balja.cap"])
        if len(self.prints) > cap:
            self.prints = self.prints[-cap:]

    def _balja_home_warn(self, x, y):
        for s in self.structs.values():
            if s.owner is None or dist(x, y, s.x, s.y) > B["balja.home"]:
                continue
            o = self.people.get(s.owner)
            if not o or o.bot or not o.active or getattr(o, "balja_warn_day", None) == self.day_no:
                continue
            if struct_role(s.kind) != "shelter":
                continue
            o.balja_warn_day = self.day_no
            o.balja_warned = getattr(o, "balja_warned", 0) + 1
            o.out.append({"k": "warn", "m": f"{s.kind} 곁 눈밭에 커다란 호랑이 발자국이 찍혔다! 밤엔 불을 꺼뜨리지 말자."})

    def balja_view(self, vx, vy, vid=None):
        """[x, y, 종류, 방향, 나이 0~1, 내 발자국이면 1] — 살피기는 내 발자국을 안 친다 (단추 헛손질 막기)."""
        if not self.prints or vx is None:
            return []
        life = B["balja.life"]
        return [[q[0], q[1], q[2], q[3], round(min(1.0, (self.t - q[4]) / life), 2), 1 if (q[2] == "person" and vid is not None and q[5] == vid) else 0]
                for q in self.prints if abs(q[0] - vx) < 60 and abs(q[1] - vy) < 60]

    def _cmd_balja_read(self, p, msg):
        near = [q for q in self.prints if dist(q[0], q[1], p.x, p.y) <= B["balja.reach"] and not (q[2] == "person" and q[5] == p.id)]
        if not near:
            return p.say("곁 눈밭에 살펴볼 발자국이 없다.")
        q = max(near, key=lambda q: (q[2] == "tiger", q[4]))   # 호랑이부터, 그다음 새것
        age = self.t - q[4]
        name = NAMES.get(q[2], "짐승")
        way = direction(math.cos(q[3]), math.sin(q[3]))
        when = "방금" if age < 60 else "조금 전" if age < B["balja.fresh"] else "한참 전"
        p.balja_reads = getattr(p, "balja_reads", 0) + 1
        if q[2] == "tiger":
            p.balja_tiger = getattr(p, "balja_tiger", 0) + 1
            tg = self.tigers.get(q[5])
            if tg and age < B["balja.fresh"]:
                d = dist(tg.x, tg.y, p.x, p.y)
                return p.say(f"솥뚜껑만 한 호랑이 발자국! {when} {way}쪽으로 지나갔다. 눈이 아직 바스러지지 않았다. 녀석은 {direction(tg.x - p.x, tg.y - p.y)}쪽 {int(d)}m 남짓에 있을 것 같다. 불가로 돌아가자.", "danger")
            return p.say(f"호랑이 발자국이다. {when} {way}쪽으로 지나갔다. 가장자리가 무너진 걸 보니 멀리 갔겠다.", "warn")
        if q[2] == "person":
            o = self.people.get(q[5])
            who = self.label_for(p, o) if o else "누군가"
            return p.say(f"사람 발자국. {who}이(가) {when} {way}쪽으로 걸어갔다.")
        hunt = " 따라가면 잡을 수 있겠다." if q[2] in ("rabbit", "deer", "pheasant") and age < B["balja.fresh"] else ""
        p.say(f"{name} 발자국. {when} {way}쪽으로 갔다.{hunt}", "good" if hunt else "info")
