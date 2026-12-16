"""고드름 (백쉰다섯째 장 "고드름").

- 겨울, 지붕에 눈(snowload.py 의 Struct inv "눈")이 남은 집은 낮에 해가 나면 녹은 물이 처마 끝에서 얼어
  고드름(Struct inv "고드름", 많아야 B["godrum.max"]개)이 자란다 (초당 B["godrum.grow"]개).
- 낮엔 고드름이 하나씩 떨어진다 (3초마다 고드름 수 × B["godrum.fall"] 확률). 처마 밑(쉼터 반경 언저리, 안팎 B["godrum.band"]m)에
  선 사람은 체력 B["godrum.hurt"]을 잃는다. 삿갓을 쓰면 B["godrum.hat"]배.
- 처마 고드름 따기(godrum_knock{id}): 집 곁(쉼터 반경 + B["godrum.reach"]m)에서 작대기(나뭇가지·장작·지팡이)로 쳐서 떨어뜨린다
  (B["godrum.time"]초). 고드름 B["godrum.per_ice"]개마다 얼음덩이 하나 (적어도 하나). 남의 집 것도 따 줄 수 있다.
- 겨울이 지나면 다 녹는다.
- 기록: godrum_hits(맞은 번), godrum_knocks, godrum_ice(얻은 얼음덩이), godrum_hat(삿갓 덕에 덜 아픈 번).
"""
from ..config import B
from ..terrain import dist
from .village import struct_role, home_of

ICICLE = "고드름"
STICKS = ("나뭇가지", "장작", "지팡이")


class GodrumSystem:
    COMMANDS = {
        "godrum_knock": ("_cmd_godrum_knock", True),
    }

    def init_godrum(self):
        self._gd_acc = 0.0

    def _step_godrum(self, dt):
        self._gd_acc += dt
        if self._gd_acc < 3.0:
            return
        step, self._gd_acc = self._gd_acc, 0.0
        winter = self.season == "겨울"
        sunny = winter and self.dark < 0.3 and getattr(self, "weather", None) not in ("rain", "storm")
        for s in list(self.structs.values()):
            if struct_role(s.kind) != "shelter":
                continue
            n = s.inv.get(ICICLE, 0.0)
            if not winter:
                if n:
                    s.inv.pop(ICICLE, None)
                    self.structs_changed = True
                continue
            if sunny and s.inv.get("눈", 0) > 0 and n < B["godrum.max"]:
                now = min(float(B["godrum.max"]), n + B["godrum.grow"] * step)
                s.inv[ICICLE] = round(now, 2)
                if int(now) != int(n):
                    self.structs_changed = True
                    if int(now) == 3:
                        o = self.people.get(s.owner)
                        if o and o.active and not o.bot:
                            o.out.append({"k": "warn", "m": f"{s.kind} 처마 끝에 고드름이 주렁주렁 달렸다. 볕에 녹아 떨어지면 아프다. 작대기로 따 내리자."})
                n = now
            if sunny and n >= 1 and self.rng.random() < B["godrum.fall"] * int(n) * step / 3.0:
                self._godrum_fall(s)

    def _godrum_fall(self, s):
        s.inv[ICICLE] = round(s.inv.get(ICICLE, 0.0) - 1, 2)
        if s.inv[ICICLE] < 1:
            s.inv.pop(ICICLE, None)
        self.structs_changed = True
        r = home_of(s.kind)["radius"]
        for p in self.people.values():
            if not p.alive or not p.present or p.downed:
                continue
            d = dist(p.x, p.y, s.x, s.y)
            if abs(d - r) > B["godrum.band"]:
                if d < r + 8 and p.active:
                    p.out.append({"k": "info", "m": "쨍그랑! 처마에서 고드름이 떨어져 산산조각 났다."})
                continue
            hat = p.has("삿갓")
            p.hp -= B["godrum.hurt"] * (B["godrum.hat"] if hat else 1.0) * self.helm_hit(p, "고드름")   # 안전모 (anjeonmo.py)
            p.godrum_hits = getattr(p, "godrum_hits", 0) + 1
            if hat:
                p.godrum_hat = getattr(p, "godrum_hat", 0) + 1
            p.cause = "고드름"
            p.say("아얏! 처마 고드름이 뚝 떨어져 머리를 쳤다!" + (" 삿갓 덕에 덜 아프다." if hat else " 처마 밑을 지날 땐 조심하자. 미리 따 내리자."), "danger")
            if p.hp <= 0:
                self._down(p, "고드름")

    def _cmd_godrum_knock(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or struct_role(s.kind) != "shelter" or dist(p.x, p.y, s.x, s.y) > home_of(s.kind)["radius"] + B["godrum.reach"]:
            return p.say("고드름 달린 처마 곁에 서야 한다.")
        if s.inv.get(ICICLE, 0) < 1:
            return p.say("처마에 딸 고드름이 없다.")
        if not any(p.has(k) for k in STICKS):
            return p.say("고드름을 칠 작대기가 없다. 나뭇가지라도 들자.")
        self._set_action(p, "godrum", B["godrum.time"], {"sid": s.id})

    def _finish_godrum(self, p, a):
        s = self.structs.get(a.get("sid"))
        n = int(s.inv.get(ICICLE, 0)) if s else 0
        if n < 1:
            return p.say("고드름이 벌써 다 떨어졌다.")
        s.inv.pop(ICICLE, None)
        self.structs_changed = True
        ice = max(1, n // max(1, int(B["godrum.per_ice"])))
        got = p.add("얼음덩이", ice)
        p.godrum_knocks = getattr(p, "godrum_knocks", 0) + 1
        p.godrum_ice = getattr(p, "godrum_ice", 0) + got
        msg = f"작대기로 처마를 훑자 고드름 {n}개가 와르르 떨어졌다." + (f" 성한 것을 주워 얼음덩이 {got}개를 얻었다." if got else " 가방이 꽉 차 얼음은 버렸다.")
        o = self.people.get(s.owner)
        if o and o is not p:
            p.godrum_helps = getattr(p, "godrum_helps", 0) + 1
            if o.active:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 우리 {s.kind} 처마 고드름을 따 줬다. 고맙다."})
            msg += " 이웃 집 처마가 말끔해졌다."
        p.say(msg, "good")
