"""돌림병 (여든셋째 장 "돌림병").

- 여름이 아닌 철, 날마다 B["plague.chance"] 확률로 어느 주민이 **돌림병**에 걸려 온다 (고뿔처럼 식고 기운이 없다, B["plague.time"]초).
- 돌림병 앓는 사람 곁(B["plague.range"]m)에 있으면 분마다 B["plague.spread"] 확률로 옮는다 (sickness.fall_ill).
- **쑥 다발**(약초 2, 마른풀 2)을 타는 불에 얹으면(smudge{fid}) B["plague.smudge"]초 동안 쑥 연기가 피어오른다:
  그 불빛 안에선 돌림병이 옮지 않고, 앓는 사람은 B["plague.smudge_heal"]배 빨리 낫는다.
- 약탕으로 낫는다. 남의 돌림병을 고쳐 주면 plague_cures.
- 기록: smudges, plague_cures, plague_caught.
"""
from ..config import B
from ..terrain import dist

PLAGUE = "돌림병"
BUNDLE = "쑥 다발"


class PlagueSystem:
    COMMANDS = {
        "smudge": ("_cmd_smudge", True),
    }

    def init_plague(self):
        self._plague_acc = 0.0
        self._plague_day = -1

    def smudge_at(self, x, y):
        for f in self.fires.values():
            if f.lit and f.fuel > 0 and getattr(f, "smudge_until", 0) > self.t and dist(f.x, f.y, x, y) < max(4.0, f.radius):
                return f
        return None

    def smudged_fires(self):
        return [f.id for f in self.fires.values() if f.lit and getattr(f, "smudge_until", 0) > self.t]

    def plague_cured(self, p, by):
        """sickness.cure 에서: 남의 돌림병을 고쳐 줬다"""
        if by is not None and by is not p:
            by.plague_cures = getattr(by, "plague_cures", 0) + 1

    def _cmd_smudge(self, p, msg):
        f = self._fire_near(p, msg.get("id"))
        if not f or not f.lit or f.fuel <= 0:
            return p.say("타는 불 곁에서 쑥을 얹을 수 있다.")
        if not p.has(BUNDLE):
            return p.say("쑥 다발이 없다. 약초와 마른풀을 묶자.")
        p.take(BUNDLE)
        f.smudge_until = max(getattr(f, "smudge_until", 0), self.t) + B["plague.smudge"]
        p.smudges = getattr(p, "smudges", 0) + 1
        p.say(f"불에 쑥 다발을 얹었다. 매캐하고 향긋한 연기가 퍼진다. {round((f.smudge_until - self.t) / 60)}분은 갈 것 같다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 불에 쑥을 얹어 연기를 피운다.", f.x, f.y)
        for o in self.people.values():
            if o.bot and o is not p and dist(o.x, o.y, f.x, f.y) < 12:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        return True

    def _step_plague(self, dt):
        self._plague_acc += dt
        if self._plague_acc < 2.0:
            return
        step, self._plague_acc = self._plague_acc, 0.0
        mins = step / 60.0
        if self.day_no != self._plague_day and self.dark < 0.4:   # 하루 한 번: 돌림병이 들어올지
            self._plague_day = self.day_no
            if self.season != "여름" and self.rng.random() < B["plague.chance"]:
                bots = [o for o in self.people.values() if o.bot and o.active and not getattr(o, "ill", "")]
                if bots:
                    o = self.rng.choice(bots)
                    self.fall_ill(o, PLAGUE, B["plague.time"])
                    self.broadcast(f"콜록콜록... {o.name}이(가) 돌림병을 앓는다. 곁에 오래 있으면 옮는다. 쑥 연기와 약탕이 약이다.", "warn", x=o.x, y=o.y)
        sick = [p for p in self.people.values() if getattr(p, "ill", "") == PLAGUE and p.alive and p.present]
        if not sick:
            return
        for s in sick:
            if self.smudge_at(s.x, s.y):
                s.ill_t = getattr(s, "ill_t", 0.0) - step * (B["plague.smudge_heal"] - 1)
                continue
            for o in self.people.values():
                if o is s or not o.active or o.downed or getattr(o, "ill", ""):
                    continue
                if dist(o.x, o.y, s.x, s.y) > B["plague.range"] or self.smudge_at(o.x, o.y):
                    continue
                if self.rng.random() < B["plague.spread"] * mins * self.hoe_guard(o) * self.soap_plague(o) * self.germ_plague(o) * self.geumjul_guard(o) * self.dg_guard(o) * self.mask_guard(o) * self.umn_guard(o) * self.shn_guard(o):
                    self.fall_ill(o, PLAGUE, B["plague.time"])
                    o.plague_caught = getattr(o, "plague_caught", 0) + 1
