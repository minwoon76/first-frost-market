"""이엉 잇기 (여든다섯째 장 "이엉 잇기").

- 사람이 사는 집(움막·흙집·나무집 …)의 지붕(Struct inv "지붕", 0~100, 없으면 100)은 날마다 B["thatch.decay"] 씩 삭는다.
  비 오는 날은 B["thatch.rain"]배, 눈보라·폭풍엔 더. 주민(봇) 집은 주민이 알아서 손보니 삭지 않는다.
- 지붕이 B["thatch.leak"] 아래면 샌다: 집 안의 추위 덜기가 줄고, 절반 아래면 비가 오면 집 안에서도 젖는다.
- **이엉**(마른풀 6, 끈 1)을 엮어 지붕에 얹으면(thatch{id}) 지붕이 B["thatch.add"] 오른다.
  품앗이 일손이나 곁(B["thatch.near"]m)의 이웃이 거들면 한 사람에 B["thatch.help"] 더 (B["thatch.max_help"]명까지).
- 기와집(백일곱째 장)은 기와 지붕이라 삭지 않는다 (TILED).
- 기록: thatches, thatch_helpers, thatch_best.
"""
from ..config import B
from ..terrain import dist, CYCLE
from .village import struct_role, home_of

ROOF = "지붕"
IEONG = "이엉"
TILED = ("기와집",)


class ThatchSystem:
    COMMANDS = {
        "thatch": ("_cmd_thatch", True),
    }

    def init_thatch(self):
        self._thatch_acc = 0.0

    @staticmethod
    def roof_of(s):
        return s.inv.get(ROOF, 100.0)

    def roof_leak(self, s):
        """0(멀쩡) ~ 1(다 샘)"""
        r = self.roof_of(s)
        return max(0.0, min(1.0, (B["thatch.leak"] - r) / B["thatch.leak"])) if B["thatch.leak"] > 0 else 0.0

    def thatch_cold(self, s):
        """weather_cold: 지붕이 새면 집이 추위를 덜 막는다"""
        c = home_of(s.kind)["cold"]
        return (c + (1.0 - c) * self.roof_leak(s) * 0.8) * self.hanji_cold(s) * self.hoe_cold(s) * self.ibul_cold(s)   # 창호지 (hanji.py)

    def thatch_dry(self, s):
        """비가 오면 집 안도 젖나: 지붕이 절반 넘게 새면 젖는다"""
        return s is not None and self.roof_leak(s) < 0.5

    def _step_thatch(self, dt):
        self._thatch_acc += dt
        if self._thatch_acc < 5.0:
            return
        step, self._thatch_acc = self._thatch_acc, 0.0
        wx = getattr(self, "weather", None)
        k = B["thatch.rain"] if wx == "rain" else B["thatch.rain"] * 1.5 if wx == "storm" else 1.0
        if self.season == "겨울":
            k *= 1.3
        loss = B["thatch.decay"] * k * step / CYCLE
        for s in self.structs.values():
            if struct_role(s.kind) != "shelter" or s.owner is None:
                continue
            if s.kind in TILED:   # 기와 지붕은 삭지 않는다 (백일곱째 장 "기와집")
                s.inv.pop(ROOF, None)
                continue
            o = self.people.get(s.owner)
            if not o or o.bot:
                continue
            before = self.roof_of(s)
            s.inv[ROOF] = round(max(0.0, before - loss * self.neowa_decay(s) * self.eok_decay(s)), 2)   # 너와 지붕 (neowa.py)
            if before >= B["thatch.leak"] > s.inv[ROOF] and o.active:
                o.out.append({"k": "warn", "m": f"{s.kind} 지붕이 삭아 새기 시작했다. 이엉(마른풀 6, 끈 1)을 엮어 얹자."})
            if int(before) != int(s.inv[ROOF]):
                self.structs_changed = True

    def _cmd_thatch(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 5.0)
        if not s or struct_role(s.kind) != "shelter":
            return p.say("집 곁에서 지붕에 이엉을 얹는다.")
        if not self.may_use(p, s):
            return p.say("남의 집이다.")
        if self.roof_of(s) >= B["thatch.full"]:
            return p.say(f"지붕이 아직 튼튼하다 ({int(self.roof_of(s))}).")
        item = self.eok_thatch_item(p)   # 억새 이엉 (eoksae.py)
        if not p.has(item):
            return p.say("이엉이 없다. 마른풀 6과 끈 1로 엮자.")
        p.take(item)
        helpers = {o.id: o for o in self.pumasi_helpers(p) if dist(o.x, o.y, s.x, s.y) < 15}
        for o in self.people.values():
            if o.bot and o.active and o is not p and dist(o.x, o.y, s.x, s.y) < B["thatch.near"]:   # 도둑도 지붕 일은 거든다
                helpers[o.id] = o
        hs = list(helpers.values())[: int(B["thatch.max_help"])]
        add = B["thatch.add"] + B["thatch.help"] * len(hs)
        s.inv[ROOF] = round(min(100.0, self.roof_of(s) + add), 1)
        self.eok_thatched(p, s, item)   # 억새 지붕 (eoksae.py)
        self.structs_changed = True
        p.thatches = getattr(p, "thatches", 0) + 1
        p.thatch_best = max(getattr(p, "thatch_best", 0), int(s.inv[ROOF]))
        if hs:
            p.thatch_helpers = getattr(p, "thatch_helpers", 0) + len(hs)
            names = ", ".join(self.label_for(p, o) for o in hs)
            p.say(f"{names}이(가) 지붕에 올라 함께 이엉을 이었다. 금세 끝났다. 지붕 {int(s.inv[ROOF])}.", "good")
            for o in hs:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        else:
            p.say(f"묵은 이엉을 걷어 내고 새 이엉을 덮어 새끼로 동였다. 지붕 {int(s.inv[ROOF])}. 이웃과 함께하면 더 두텁게 인다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 지붕에 이엉을 잇는다.", s.x, s.y)
        return True
