"""태풍 (백서른한째 장 "태풍").

- 여름·가을, B["taepung.from_day"]일째부터 하루 B["taepung.daily"] 꼴로 태풍이 온다 (taepung_at·taepung_until 세계 저장).
- 오기 B["taepung.lead"]초 전부터 하늘이 붉고 바람이 눅눅하다 (wx.typhoon = 1): 집 지붕을 밧줄로 동여매자.
- 지붕 동여매기(taepung_tie{id}): 아무 집이나 곁(B["taepung.reach"]m)에서 밧줄 B["taepung.rope"]개 (집 inv "동여맴", 남의 집이면 품앗이로 센다).
- 몰아치는 동안(B["taepung.secs"]초, wx.typhoon = 2, 날씨는 폭우) B["taepung.every"]초마다:
  - 동여매지 않은 집은 지붕이 B["taepung.roof"]만큼 벗겨진다. 동여맨 줄도 B["taepung.snap"] 확률로 끊어진다.
  - 거적·온실 없는 밭의 곡식이 B["taepung.crop"]만큼 쓰러진다.
  - 밖에 있는 사람은 바람에 기운이 빠지고(B["taepung.tire"]), 곁 나무에서 떨어진 열매(낙과)를 B["taepung.fruit"] 확률로 줍는다.
- 지나가면 동여맨 집 주인은 지붕을 지켰다 (taepung_saved).
- 기록: taepung_seen, taepung_ties, taepung_helps, taepung_saved.
"""
from ..config import B
from ..terrain import CYCLE, dist, in_wreck
from ..entities import Grave
from .village import struct_role

TIE = "동여맴"


class TaepungSystem:
    COMMANDS = {
        "taepung_tie": ("_cmd_taepung_tie", True),
    }

    def init_taepung(self):
        self.taepung_at = getattr(self, "taepung_at", None)
        self.taepung_until = getattr(self, "taepung_until", 0.0)
        self._taepung_acc = 0.0

    def typhoon_state(self):
        if self.taepung_until and self.t < self.taepung_until:
            return 2
        return 1 if self.taepung_at is not None else 0

    def taepung_warn(self, lead=None):
        self.taepung_at = self.t + (B["taepung.lead"] if lead is None else lead)
        for p in self.people.values():
            if p.alive and p.present and not p.bot:
                p.say("남쪽 하늘이 핏빛으로 물들고 바람이 눅눅하다. 제비가 땅에 붙어 난다... 큰 바람, 태풍이 온다! 지붕을 밧줄로 동여매자.", "danger")

    def _cmd_taepung_tie(self, p, msg):
        s = self._struct_near(p, msg.get("id"), B["taepung.reach"])
        if not s or struct_role(s.kind) != "shelter":
            return p.say("동여맬 집 곁에 서야 한다.")
        if s.inv.get(TIE):
            return p.say("이미 지붕을 밧줄로 동여매 두었다.")
        n = int(B["taepung.rope"])
        if p.inv.get("밧줄", 0) < n:
            return p.say(f"밧줄 {n}개가 있어야 지붕을 동여맨다.")
        p.take("밧줄", n)
        s.inv[TIE] = 1
        self.structs_changed = True
        p.taepung_ties = getattr(p, "taepung_ties", 0) + 1
        if s.owner != p.id:
            p.taepung_helps = getattr(p, "taepung_helps", 0) + 1
            o = self.people.get(s.owner)
            if o is not None and o.active and not o.bot:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 우리 집 지붕을 밧줄로 동여매 줬다."})
        p.say("지붕 위로 밧줄을 엇갈려 던져 처마 밑 말뚝에 단단히 묶었다. 이제 바람이 불어도 이엉이 날아가지 않는다.", "good")

    def _step_taepung(self, dt):
        if self.taepung_at is None and not self.taepung_until:
            if self.season in ("여름", "가을") and self.day_no >= B["taepung.from_day"] and self.rng.random() < dt / CYCLE * B["taepung.daily"]:
                self.taepung_warn()
            return
        if self.taepung_at is not None:
            if self.t < self.taepung_at:
                return
            self.taepung_at = None
            self.taepung_until = self.t + B["taepung.secs"]
            self.weather, self.weather_until = "storm", self.taepung_until
            self._taepung_acc = 0.0
            for p in self.people.values():
                if p.alive and p.present:
                    p.taepung_seen = getattr(p, "taepung_seen", 0) + 1
            self.broadcast("휘이이잉! 태풍이 몰아친다. 나무가 휘고 이엉이 들썩인다. 집 안으로!", "danger", snd="roar")
        self._taepung_acc += dt
        if self._taepung_acc >= B["taepung.every"]:
            self._taepung_acc = 0.0
            self._taepung_blow()
        if self.t >= self.taepung_until:
            self.taepung_until = 0.0
            for s in self.structs.values():
                if struct_role(s.kind) == "shelter" and s.inv.get(TIE):
                    o = self.people.get(s.owner)
                    if o is not None:
                        o.taepung_saved = getattr(o, "taepung_saved", 0) + 1
                        if o.active and not o.bot:
                            o.out.append({"k": "good", "m": "태풍이 지나갔다. 동여맨 밧줄 덕에 지붕이 멀쩡하다!"})
            self.broadcast("바람이 잦아들었다. 태풍이 지나갔다. 부러진 가지와 떨어진 열매가 널려 있다.", "weather")

    def _taepung_blow(self):
        for s in self.structs.values():
            role = struct_role(s.kind)
            if role == "shelter":
                if s.inv.get(TIE):
                    if self.rng.random() < B["taepung.snap"]:
                        del s.inv[TIE]
                        o = self.people.get(s.owner)
                        if o is not None and o.active and not o.bot:
                            o.out.append({"k": "warn", "m": "투둑! 지붕을 동여맨 밧줄이 끊어졌다. 다시 매자!"})
                else:
                    s.inv["지붕"] = round(max(0.0, s.inv.get("지붕", 100.0) - B["taepung.roof"] * self.neowa_hit(s)), 1)
            elif s.kind in ("밭", "논") and not s.inv.get("온실") and not s.inv.get("덮개"):
                g = s.inv.get("자람", 0)
                if 0 < g < 100 and any(s.inv.get(c) for c in ("씨앗", "콩", "배추씨", "볍씨")):
                    s.inv["자람"] = round(max(0.0, g - B["taepung.crop"]), 1)
        self.structs_changed = True
        for p in self.people.values():
            if not p.alive or not p.present or self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y):
                continue
            p.stamina = max(0.0, p.stamina - B["taepung.tire"])
            if self.rng.random() < B["taepung.fruit"]:
                tr = [r for _, r in self.res_near(p.x, p.y, 15, need_amt=False) if r.kind in ("tree", "bush", "acorn")]
                if tr:
                    r = self.rng.choice(tr)
                    g = Grave.bundle(self.nid(), r.x + self.rng.uniform(-1.5, 1.5), r.y + 1.2, {"도토리" if r.kind == "acorn" else "열매": 2})
                    self.graves[g.id] = g
                    self.graves_changed = True
