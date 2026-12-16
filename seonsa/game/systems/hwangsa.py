"""황사 (백열일곱째 장 "황사").

- 봄날 아침마다 B["hwangsa.chance"] 확률로 서쪽 사막에서 누런 먼지 바람이 몰려와 B["hwangsa.secs"]초 머문다 (hwangsa_until, 저장).
- 황사 속 집·움막 밖(열차 칸 밖)에선 B["hwangsa.every"]초마다 목이 칼칼해 체력 B["hwangsa.dmg"]을 잃고 기침한다.
  **수건**(삼베 1, wear "face")으로 코와 입을 가리면 B["hwangsa.mask"]배만 상한다.
- 비가 오면 먼지가 씻겨 황사가 걷힌다.
- 먼지 속에선 멀리 안 보인다: 호랑이 경고 거리 등은 클라이언트가 누런 안개로 가린다 (wx.dust).
- 황사가 걷힌 뒤 B["hwangsa.soil"]만큼 밭 땅심이 오른다 (먼지에 섞인 거름기).
- 기록: hwangsa_masked(수건 쓰고 황사 속에서 보낸 초), hwangsa_coughs, hwangsa_seen.
"""
from ..config import B
from ..terrain import in_wreck

SUGEON = "수건"


class HwangsaSystem:
    COMMANDS = {}

    def init_hwangsa(self):
        self.hwangsa_until = 0.0
        self._hwangsa_day = None
        self._hwangsa_acc = 0.0
        self._hwangsa_on = False

    def dusty(self):
        return self.t < getattr(self, "hwangsa_until", 0.0)

    def hwangsa_start(self, secs=None):
        self.hwangsa_until = self.t + (secs if secs is not None else B["hwangsa.secs"])
        self._hwangsa_on = True
        for p in self.people.values():
            if p.alive and p.present and not p.bot:
                p.say("하늘이 누렇다. 흙먼지 바람, 황사다! 목이 칼칼해진다. 수건으로 코와 입을 가리거나 집 안에 있자.", "danger")
                p.hwangsa_seen = getattr(p, "hwangsa_seen", 0) + 1

    def _step_hwangsa(self, dt):
        if self._hwangsa_day is None and self.t > 3600:   # 서버를 다시 켠 날(배포마다)은 굴리지 않는다 — 한낮에 새로 시작하거나 끝난 것이 다시 오지 않게 (angae 와 같음)
            self._hwangsa_day = self.day_no
        if self._hwangsa_day != self.day_no:
            self._hwangsa_day = self.day_no
            if self.season == "봄" and not self.dusty() and self.omen_roll("hwangsa", B["hwangsa.chance"]):   # 첨성대에서 미리 읽을 수 있게 (cheomseong.py)
                self.hwangsa_start()
        if self.dusty() and self.weather in ("rain", "storm"):
            self.hwangsa_until = self.t
            for p in self.people.values():
                if p.alive and p.present and not p.bot:
                    p.say("빗줄기가 누런 먼지를 씻어 내렸다. 하늘이 다시 파랗다.", "good")
        if not self.dusty():
            if self._hwangsa_on:   # 막 걷혔다: 먼지에 섞인 거름기가 밭에 앉는다
                self._hwangsa_on = False
                for s in self.fields():
                    s.inv["땅심"] = round(min(150.0, s.inv.get("땅심", 100.0) + B["hwangsa.soil"]), 1)
                self.structs_changed = True
            return
        self._hwangsa_on = True
        self._hwangsa_acc += dt
        for p in self.people.values():
            if p.alive and p.present and p.has(SUGEON) and self._hwangsa_out(p):
                p.hwangsa_masked = getattr(p, "hwangsa_masked", 0.0) + dt
        if self._hwangsa_acc < B["hwangsa.every"]:
            return
        self._hwangsa_acc = 0.0
        for p in self.people.values():
            if not p.alive or not p.present or getattr(p, "downed", False) or not self._hwangsa_out(p):
                continue
            mk = self.mask_dust(p)   # 방독면 (bangdok.py)
            dmg = B["hwangsa.dmg"] * (mk if mk is not None else B["hwangsa.mask"] if p.has(SUGEON) else 1.0)
            dmg *= self.mnr_dust(p)   # 미나리 (minari.py)
            if dmg <= 0:
                continue
            p.hp -= dmg
            p.cause = "황사"
            p.hwangsa_coughs = getattr(p, "hwangsa_coughs", 0) + 1
            if not p.bot and p.hwangsa_coughs % 4 == 1:
                p.say("콜록콜록! 먼지가 목에 걸린다" + (". 수건 덕에 그나마 낫다." if p.has(SUGEON) else ". 수건으로 입을 가리자 (삼베 1)."), "danger")
            if p.hp <= 0:
                self._down(p, "황사")

    def _hwangsa_out(self, p):
        return not self.in_shelter(p.x, p.y) and not in_wreck(p.x, p.y)
