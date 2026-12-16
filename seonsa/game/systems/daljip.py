"""달집태우기 (백아흔둘째 장 "달집태우기").

- **달집**(장작 4, 나뭇가지 6, 마른풀 4, place): 봄에만 세운다. 생솔가지와 짚을 원뿔로 쌓아 새끼로 동이고 달 모양 한지를 단다.
- 정월 대보름(봄 보름날, bureom_day) 밤(어둠 > B["daljip.dark"])에 횃불·라이터·곁의 불로 달집에 불을 놓는다
  (daljip_light{id}). 달집은 B["daljip.burn"]초 동안 활활 탄다 (struct inv "탐" = 다 타는 때).
- 타는 동안 B["daljip.r"]m 안 사람은 몸이 데워지고(분마다 B["daljip.warm"]) 기쁘다. 다 타서 무너지면 곁에 있던 사람 모두
  한 해(B["daljip.days"]일) 액막이: 호랑이가 노리다가도 초마다 B["daljip.guard_rate"] 확률로 물러난다 (daljip_scares_tiger).
  타고 남은 재 B["daljip.ash"]가 땅에 남는다 (두엄·밭 거름).
- 기록: daljip_built, daljip_lit, daljip_count(액막이 받은 번), daljip_saves(호랑이를 물린 번), daljip_until.
"""
from ..config import B
from ..entities import Grave
from ..terrain import CYCLE, dist

DALJIP = "달집"


class DaljipSystem:
    COMMANDS = {
        "daljip_light": ("_cmd_daljip_light", True),
    }

    def daljip_check(self, p, name):
        if name == DALJIP and self.season != "봄":
            return "달집은 정월 대보름을 앞둔 봄에 세운다."
        return None

    def daljip_built(self, p, name):
        if name == DALJIP:
            p.daljip_built = getattr(p, "daljip_built", 0) + 1
            p.say("생가지와 짚을 원뿔로 높이 쌓고 새끼로 칭칭 동였다. 꼭대기에 달 모양 한지를 달았다. 대보름 달이 뜨면 불을 놓자.", "good")

    def daljip_at(self, x, y):
        """타는 달집 불빛 안: 맹수가 못 덮친다."""
        r = B["daljip.r"]
        for s in self.structs.values():
            if s.kind == DALJIP and s.inv.get("탐", 0) > self.t and dist(x, y, s.x, s.y) <= r:
                return s
        return None

    def daljip_burning(self, s):
        return s.kind == DALJIP and s.inv.get("탐", 0) > self.t

    def _cmd_daljip_light(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != DALJIP or dist(p.x, p.y, s.x, s.y) > B["daljip.reach"]:
            return p.say("달집 곁에 서야 한다.")
        if s.inv.get("탐"):
            return p.say("달집이 벌써 활활 타오른다.")
        if not self.bureom_day():
            return p.say("달집은 정월 대보름 밤, 달이 떠오를 때 태운다.")
        if self.dark < B["daljip.dark"]:
            return p.say("아직 해가 있다. 대보름 달이 떠오르면 불을 놓자.")
        if self.weather in ("rain", "storm"):
            return p.say("비에 젖어 불이 붙지 않는다.")
        if getattr(p, "torch", 0) <= 0 and getattr(p, "lighter", 0) <= 0 and not self.fire_at(p.x, p.y, 2.0):
            return p.say("불씨가 있어야 한다. 횃불을 들거나 곁의 불에서 불을 옮기자.")
        s.inv["탐"] = round(self.t + B["daljip.burn"], 1)
        self.structs_changed = True
        self.__dict__.setdefault("_daljip_seen", {})[s.id] = {p.id}
        p.daljip_lit = getattr(p, "daljip_lit", 0) + 1
        p.say("달집에 불을 댕겼다! 생솔가지가 타닥타닥 터지며 불길이 달을 향해 치솟는다.", "good")
        self.broadcast("대보름 달 아래 달집이 활활 타오른다! 불가로 모여 한 해 액운을 태우자.", "info", s.x, s.y, B["daljip.call"], snd="drum")

    def daljip_scares_tiger(self, tg, target, dt):
        if self.t >= getattr(target, "daljip_until", 0.0) or self.rng.random() >= dt * B["daljip.guard_rate"]:
            return False
        self._tiger_flee(tg, target, 10)
        target.daljip_saves = getattr(target, "daljip_saves", 0) + 1
        target.out.append({"k": "good", "m": "호랑이가 코를 킁킁대더니 머뭇머뭇 물러난다. 달집 연기 냄새가 아직 몸에 배어 있나 보다."})
        return True

    def _step_daljip(self, dt):
        self._dj_acc = getattr(self, "_dj_acc", 0.0) + dt
        if self._dj_acc < 1.0:
            return
        step, self._dj_acc = self._dj_acc, 0.0
        seen = self.__dict__.setdefault("_daljip_seen", {})
        for s in [s for s in self.structs.values() if s.kind == DALJIP and s.inv.get("탐")]:
            crowd = seen.setdefault(s.id, set())
            for p in self.people.values():
                if p.alive and p.active and not p.downed and dist(p.x, p.y, s.x, s.y) <= B["daljip.r"]:
                    if p.id not in crowd:
                        crowd.add(p.id)
                        if not p.bot:
                            p.say("달집 불길에 얼굴이 화끈하다. 불티가 별처럼 날아오른다. 소원을 빌자.", "good")
                    p.warmth = min(100.0, p.warmth + B["daljip.warm"] * step / 60.0)
                    p.joy = max(getattr(p, "joy", 0.0), 60.0)
            if self.t < s.inv["탐"]:
                continue
            self._remove_struct(s)
            self.structs_changed = True
            ash = int(B["daljip.ash"])
            if ash > 0:
                g = Grave.bundle(self.nid(), s.x, s.y, {"재": ash})
                self.graves[g.id] = g
                self.graves_changed = True
            ids = seen.pop(s.id, set())
            for pid in ids:
                p = self.people.get(pid)
                if not p or not p.alive:
                    continue
                p.daljip_until = self.t + B["daljip.days"] * CYCLE
                p.daljip_count = getattr(p, "daljip_count", 0) + 1
                p.say(f"달집이 우르르 무너지며 불티가 달까지 솟는다. 한 해 액운이 다 탔다! 함께 지켜본 사람 {len(ids)}명. (한 해 동안 호랑이가 덜 노린다)", "good")
