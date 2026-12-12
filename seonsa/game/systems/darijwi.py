"""다리에 쥐 (오백마흔째 장 "쥐").

- 물에 들어가 헤엄치면 (강물 칸, 다리·언 강·배 빼고) 초마다 B["jwr.base"] 확률로 다리에 쥐가 난다.
  오래 헤엄칠수록(B["jwr.long"]초 넘으면 곱절), 기력이 B["jwr.tired"] 아래면 곱절, 봄·가을 찬물이면 B["jwr.cold"]배.
  물에 들기 전에 준비 운동을 하면 (jwr_warm, 뭍에서) B["jwr.warm_secs"]초 동안 B["jwr.warm"]배로 준다.
- 쥐가 나면 B["jwr.secs"]초 동안 다리가 굳어 거의 못 움직이고 (걸음 × B["jwr.slow"]), 물속이면 초마다 체력 B["jwr.hurt"]이 빠진다.
  · 엄지발가락 당기기 (jwr_stretch): B["jwr.stretch"] 확률로 풀린다 (못 풀리면 다시).
  · 곁(B["jwr.r"]m)의 이웃이 끌어내 준다: 사람은 jwr_help{id}, 주민은 곁에 있으면 B["jwr.bot_secs"]초 뒤 뛰어들어 건져 준다.
- 기록: jwr_n, jwr_fixed, jwr_saved, jwr_warms, jwr_helped(남을 건진 번).
"""
from ..config import B
from ..terrain import WATER, dist


class DarijwiSystem:
    COMMANDS = {"jwr_stretch": ("_cmd_jwr_stretch", True), "jwr_warm": ("_cmd_jwr_warm", True), "jwr_help": ("_cmd_jwr_help", True)}

    def jwr_on(self, p):
        return self.t < getattr(p, "jwr_until", 0.0)

    def jwr_speed(self, p):
        return B["jwr.slow"] if self.jwr_on(p) else 1.0

    def jwr_swimming(self, p):
        if self.cell(p.x, p.y) != WATER or self.on_bridge(p.x, p.y) or self.season == "겨울":
            return False
        return not (p.has("통나무배") or p.has("떼배"))

    def _jwr_end(self, p, line):
        p.jwr_until = 0.0
        p.say(line, "good")

    def _step_darijwi(self, dt):
        self._jwr_acc = getattr(self, "_jwr_acc", 0.0) + dt
        if self._jwr_acc < 1.0:
            return
        step, self._jwr_acc = self._jwr_acc, 0.0
        for p in self.people.values():
            if p.bot or not p.alive or p.downed:
                continue
            swim = self.jwr_swimming(p)
            if self.jwr_on(p):
                if swim:
                    p.hp = max(0.0, p.hp - B["jwr.hurt"] * step)
                    if p.hp <= 0:
                        p.cause = "물에 빠짐 (다리에 쥐)"
                for o in self.people.values():
                    if o.bot and o.alive and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["jwr.r"]:
                        if self.t - getattr(p, "_jwr_start", self.t) >= B["jwr.bot_secs"]:
                            p.jwr_saved = getattr(p, "jwr_saved", 0) + 1
                            self._jwr_end(p, f"{o.name}이(가) 첨벙 뛰어들어 겨드랑이를 끼고 끌어냈다! 다리를 주물러 주니 쥐가 풀렸다.")
                        break
                continue
            if not swim:
                p._jwr_swim = 0.0
                continue
            p._jwr_swim = getattr(p, "_jwr_swim", 0.0) + step
            k = B["jwr.base"] * step
            if p._jwr_swim > B["jwr.long"]:
                k *= 2
            if p.stamina < B["jwr.tired"]:
                k *= 2
            if self.season in ("봄", "가을"):
                k *= B["jwr.cold"]
            if self.t < getattr(p, "jwr_warm_until", 0.0):
                k *= B["jwr.warm"]
            if self.rng.random() < k:
                p.jwr_until = self.t + B["jwr.secs"]
                p._jwr_start = self.t
                p.jwr_n = getattr(p, "jwr_n", 0) + 1
                p.say("윽! 종아리가 돌처럼 굳는다. 다리에 쥐가 났다! 물을 먹는다… 엄지발가락을 당기거나 소리쳐 도움을 청하자!", "danger")

    def _cmd_jwr_stretch(self, p, msg):
        if not self.jwr_on(p):
            return p.say("다리는 멀쩡하다.", "info") or True
        if self.rng.random() < B["jwr.stretch"]:
            p.jwr_fixed = getattr(p, "jwr_fixed", 0) + 1
            self._jwr_end(p, "엄지발가락을 몸 쪽으로 꾹 당겼다. 찌르르… 쥐가 풀렸다. 살았다!")
        else:
            p.say("엄지발가락을 당겼지만 아직 굳어 있다. 다시!", "warn")
        return True

    def _cmd_jwr_warm(self, p, msg):
        if self.cell(p.x, p.y) == WATER:
            return p.say("준비 운동은 물에 들기 전에 뭍에서.", "info") or True
        p.jwr_warm_until = self.t + B["jwr.warm_secs"]
        p.jwr_warms = getattr(p, "jwr_warms", 0) + 1
        p.stamina = max(0.0, p.stamina - 2)
        p.say("하나 둘, 셋 넷! 팔다리를 쭉쭉 펴고 무릎을 돌렸다. 학교 수영장에서 하던 그 준비 운동.", "good")
        return True

    def _cmd_jwr_help(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or o is p or not self.jwr_on(o) or dist(o.x, o.y, p.x, p.y) > B["jwr.r"]:
            return p.say("곁에 쥐 난 사람이 없다.", "info") or True
        p.jwr_helped = getattr(p, "jwr_helped", 0) + 1
        o.jwr_saved = getattr(o, "jwr_saved", 0) + 1
        self._jwr_end(o, f"{p.name}이(가) 뛰어들어 끌어내 주었다. 다리를 주무르니 쥐가 풀렸다.")
        p.say(f"{o.name}을(를) 물에서 끌어냈다!", "good")
        return True

    def jwr_view(self, p):
        if p.bot:
            return None
        return [1 if self.jwr_on(p) else 0, 1 if self.t < getattr(p, "jwr_warm_until", 0.0) else 0,
                [o.id for o in self.people.values() if o is not p and self.jwr_on(o) and dist(o.x, o.y, p.x, p.y) <= B["jwr.r"]]]
