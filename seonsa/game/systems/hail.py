"""우박 (백열다섯째 장 "우박").

- 봄·여름·가을에 폭우(storm)가 몰려오면 B["hail.chance"] 확률로 **우박**이 B["hail.secs"]초 쏟아진다 (hail_until).
- 우박이 오는 동안 B["hail.every"]초마다:
  - 집·움막 밖(열차 칸 밖)에 선 사람은 체력 B["hail.dmg"]을 잃는다. **삿갓**을 쓰면 B["hail.hat"]배만 아프다.
  - 덮개 없는 밭(자람 B["hail.min_grow"] 넘은 것)은 자람을 B["hail.grow_loss"] 잃고, B["hail.kill"] 확률로 포기 하나가 꺾인다 (밭 임자가 온 지 B["hail.grace_days"]일 안 됐으면 안 꺾임).
- **거적**(마른풀 4, 밧줄 1)을 만들어 내 밭에 덮는다(hail_cover{id}): 밭 inv "덮개". 덮은 밭은 우박을 막지만
  볕을 덜 받아 자람이 B["hail.cover_grow"]배로 더디다 (farming). 걷으면(hail_uncover{id}) 거적을 돌려받는다.
- 우박이 녹으면 밭마다 물기 B["hail.water"]가 늘어난다.
- 기록: hail_covers(밭을 덮은 횟수), hail_saved(덮개 덕에 지킨 밭 횟수), hail_hits(맞은 횟수), hail_seen.
"""
from ..config import B
from ..core import CYCLE
from ..terrain import in_wreck
from .farming import planted

GEOJEOK = "거적"


class HailSystem:
    COMMANDS = {
        "hail_cover": ("_cmd_hail_cover", True),
        "hail_uncover": ("_cmd_hail_uncover", True),
    }

    def init_hail(self):
        self.hail_until = 0.0
        self._hail_storm = False
        self._hail_acc = 0.0

    def hailing(self):
        return self.t < getattr(self, "hail_until", 0.0)

    def hail_cover_grow(self, s):
        return B["hail.cover_grow"] if s.inv.get("덮개") else 1.0

    def hail_start(self):
        self.hail_until = self.t + B["hail.secs"]
        self._hail_acc = 0.0
        for p in self.people.values():
            if p.alive and p.present and not p.bot:
                p.say("후드득 탁탁! 콩알만 한 얼음이 쏟아진다. 우박이다! 지붕 밑으로, 삿갓을 쓰자. 밭은 거적으로 덮어야 산다.", "danger")
                p.hail_seen = getattr(p, "hail_seen", 0) + 1

    def _step_hail(self, dt):
        storm = self.weather == "storm"
        if storm and not self._hail_storm and self.season != "겨울" and self.rng.random() < B["hail.chance"]:
            self.hail_start()
        self._hail_storm = storm
        if not self.hailing():
            return
        self._hail_acc += dt
        if self._hail_acc < B["hail.every"]:
            return
        self._hail_acc = 0.0
        for p in self.people.values():
            if not p.alive or not p.present or getattr(p, "downed", False) or self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y):
                continue
            dmg = B["hail.dmg"] * (B["hail.hat"] if p.has("삿갓") else 1.0)
            if dmg > 0:
                dmg *= self.helm_hit(p, "우박")   # 안전모 (anjeonmo.py)
            if dmg <= 0:
                continue
            p.hp -= dmg
            p.cause = "우박"
            p.hail_hits = getattr(p, "hail_hits", 0) + 1
            if not p.bot and p.hail_hits % 3 == 1:
                p.say("아얏! 우박이 머리를 때린다" + ("" if p.has("삿갓") else ". 삿갓이라도 쓰자!"), "danger")
            if p.hp <= 0:
                self._down(p, "우박")
        for s in self.fields():
            crop, n = planted(s)
            if not crop or s.inv.get("자람", 0) < B["hail.min_grow"] or s.inv.get("자람", 0) >= 100:
                continue
            o = self.people.get(s.owner)
            if self.onsil_hail(s):   # 유리 온실이 막는다 (가끔 깨진다)
                continue
            if s.inv.get("덮개"):
                if o:
                    o.hail_saved = getattr(o, "hail_saved", 0) + 1
                continue
            s.inv["자람"] = round(max(0.0, s.inv["자람"] - B["hail.grow_loss"]), 1)
            self.structs_changed = True
            if self.rng.random() < B["hail.kill"] and not (o and self.t - o.born < B["hail.grace_days"] * CYCLE):   # 재미 시험: 새로 온 사람 첫 밭이 우박 두 번에 다 꺾였다 (r34 스물여섯째) → 온 지 며칠은 멍들기만
                s.inv[crop] = n - 1
                if n - 1 <= 0:
                    self._clear_field(s)
                if o and o.active:
                    o.out.append({"k": "warn", "m": f"우박에 밭의 포기가 꺾였다 (남은 포기 {max(0, n - 1)}). 거적으로 덮어 두자!"})
        if self.t + B["hail.every"] >= self.hail_until:   # 마지막 매: 녹은 얼음이 밭을 적신다
            for s in self.fields():
                s.inv["물"] = round(min(100.0, s.inv.get("물", B["farm.start_water"]) + B["hail.water"]), 1)
            self.structs_changed = True

    def _hail_field(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind not in ("밭", "논"):
            p.say("덮을 밭 곁에 서야 한다.")
            return None
        if s.owner != p.id:
            p.say("남의 밭이다.")
            return None
        return s

    def _cmd_hail_cover(self, p, msg):
        s = self._hail_field(p, msg)
        if not s:
            return
        if s.inv.get("덮개"):
            p.say("이미 거적을 덮어 두었다.")
            return
        if not p.has(GEOJEOK):
            p.say("거적이 있어야 한다 (마른풀 4, 밧줄 1).")
            return
        p.take(GEOJEOK, 1)
        s.inv["덮개"] = 1
        self.structs_changed = True
        p.hail_covers = getattr(p, "hail_covers", 0) + 1
        self.ggot_covered(p, s)   # 꽃샘추위 (ggotsaem.py)
        self.seori_covered(p, s)   # 첫서리 (seori.py)
        p.say("말뚝을 박고 거적을 팽팽히 씌웠다. 우박이 와도 싹이 꺾이지 않는다. 볕은 조금 덜 든다.", "good")

    def _cmd_hail_uncover(self, p, msg):
        s = self._hail_field(p, msg)
        if not s or not s.inv.get("덮개"):
            return
        s.inv.pop("덮개", None)
        self.structs_changed = True
        p.add(GEOJEOK, 1)
        p.say("거적을 걷었다. 볕이 고스란히 든다.")
