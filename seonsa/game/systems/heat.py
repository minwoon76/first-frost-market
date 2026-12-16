"""불볕더위 (백서른다섯째 장 "불볕더위").

- 여름날 아침마다 B["heat.chance"] 확률로 불볕더위가 온다 (heat_until, 저장). 비가 오면 식는다.
- 한낮(어둠 < B["heat.dark"])에 집·열차 칸 밖 땡볕에 있으면 몸에 더위(p.heat 0~100)가 초마다 B["heat.rise"]씩 쌓인다.
  나무 그늘(B["heat.shade"]m 안 나무) x B["heat.shade_k"], 삿갓 x B["heat.hat"], 부채 x B["heat.fan"], 불 곁은 x B["heat.fire"].
  물에 들어가면 곧 식는다. 땡볕을 벗어나면 초마다 B["heat.cool"]씩 식는다.
- 더위가 100에 닿으면 **더위먹음** (sickness.fall_ill, B["heat.ill"]초, 체력 B["heat.hurt"]): 기력이 안 차고 체력이 빠진다.
- 물 토기를 마시면(use) 더위가 B["heat.drink"] 식고 빈 토기가 남는다.
- 더위가 지나가면 그날 더위먹지 않은 사람은 heat_safe +1.
- 기록: heat_seen, heat_strokes, heat_drinks, heat_safe.
"""
from ..config import B
from ..terrain import WATER, in_wreck

ILL = "더위먹음"


class HeatSystem:
    COMMANDS = {}

    def init_heat(self):
        self.heat_until = getattr(self, "heat_until", 0.0)
        self._heat_day = None
        self._heat_acc = 0.0
        self._heat_on = self.t < self.heat_until
        self._heat_struck = set()
        self._heat_felt = set()

    def heatwave(self):
        return self.t < getattr(self, "heat_until", 0.0)

    def hot(self):
        return self.heatwave() and self.dark < B["heat.dark"] and self.weather not in ("rain", "storm")

    def heat_start(self, secs=None):
        self.heat_until = self.t + (secs if secs is not None else B["heat.secs"])
        self._heat_on = True
        self._heat_struck = set()
        for p in self.people.values():
            if p.alive and p.present and not p.bot:
                p.heat_seen = getattr(p, "heat_seen", 0) + 1
                p.say("아침부터 숨이 턱 막힌다. 불볕더위다! 한낮엔 그늘이나 집에서 쉬고, 물을 챙기자.", "danger")

    def heat_k(self, p):
        """땡볕 더위가 쌓이는 배율 (0이면 안 쌓인다)"""
        if self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y) or self.cell(p.x, p.y) == WATER:
            return 0.0
        k = 1.0
        if self.res_near(p.x, p.y, B["heat.shade"], "tree"):
            k *= B["heat.shade_k"]
        k *= self.melon_shade(p)   # 원두막 그늘 (chamoe.py)
        k *= self.gal_shade(p)   # 갈대발 그늘 (galdae.py)
        k *= self.sik_shade(p)   # 심은 나무 그늘 (sikmok.py)
        k *= self.mru_shade(p)   # 미루나무 그늘 (mirunamu.py)
        k *= self.mosi_heat(p)   # 모시옷 (mosi.py)
        k *= self.dw_heat(p)   # 더위팔기 (deowi.py)
        k *= self.mso_heat(p)   # 미숫가루 (misutgaru.py)
        k *= self.omj_heat(p)   # 오미자 화채 (omija.py)
        k *= self.dnm_heat(p)   # 돌나물 물김치 (dolnamul.py)
        k *= self.ydu_heat(p)   # 유두 머리 감기 (yudu.py)
        k *= self.odi_cool(p)   # 오디청 (odi.py)
        k *= self.dm_heat(p)   # 등목 (deungmok.py)
        k *= self.changpo_heat(p)   # 창포물 (changpo.py)
        k *= self.boknal_heat(p)   # 삼계탕 (boknal.py)
        k *= self.fan_heat(p)   # 선풍기 (seonpung.py)
        k *= self.hcut_heat(p)   # 덥수룩한 머리 (meori.py)
        k *= self.eol_heat(p)   # 얼음골 찬 바람 (eolgol.py)
        k *= self.kgs_heat(p)   # 콩국수 (kongguksu.py)
        if p.has("삿갓"):
            k *= B["heat.hat"]
        if p.has("부채"):
            k *= B["heat.fan"]
        if self.fire_at(p.x, p.y, 1.0):
            k *= B["heat.fire"]
        return k

    def heat_drink(self, p):
        if not p.has("물 토기"):
            return False
        p.take("물 토기")
        p.add("토기", 1)
        before = getattr(p, "heat", 0.0)
        p.heat = max(0.0, before - B["heat.drink"])
        if self.heatwave() or before > 0:
            p.heat_drinks = getattr(p, "heat_drinks", 0) + 1
        p.say("토기째 들이켰다. 미지근해도 살 것 같다." if before > 20 else "물을 마셨다. 목이 축여진다.", "good")
        return True

    def _step_heat(self, dt):
        if self._heat_day is None and self.t > 3600:   # 서버를 다시 켠 날(배포마다)은 굴리지 않는다 — 한낮에 새로 시작하거나 끝난 것이 다시 오지 않게 (angae 와 같음)
            self._heat_day = self.day_no
        if self._heat_day != self.day_no:
            self._heat_day = self.day_no
            if self.season == "여름" and not self.heatwave() and self.weather not in ("rain", "storm") and self.omen_roll("heat", B["heat.chance"]):   # 첨성대에서 미리 읽을 수 있게 (cheomseong.py)
                self.heat_start()
        if self.heatwave() and self.weather in ("rain", "storm"):
            self.heat_until = self.t
            for p in self.people.values():
                if p.alive and p.present and not p.bot:
                    p.say("소나기가 쏟아진다. 달아오른 땅이 식는다.", "good")
        if self._heat_on and not self.heatwave():   # 막 지나갔다
            self._heat_on = False
            for p in self.people.values():
                if p.alive and p.present and not p.bot and p.id in self._heat_felt and p.id not in self._heat_struck:
                    p.heat_safe = getattr(p, "heat_safe", 0) + 1
            self._heat_struck = set()
            self._heat_felt = set()
        self._heat_acc += dt
        if self._heat_acc < 1.0:
            return
        step, self._heat_acc = self._heat_acc, 0.0
        hot = self.hot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            h = getattr(p, "heat", 0.0)
            k = self.heat_k(p) if hot and not p.downed else 0.0
            if hot:
                self._heat_felt.add(p.id)   # 더위를 겪었다 (지나간 뒤 heat_safe)
            if k > 0:
                h += B["heat.rise"] * k * step
            else:
                h -= B["heat.cool"] * step * (4.0 if self.cell(p.x, p.y) == WATER else 1.0)
            h = max(0.0, h)
            if h >= 100.0:
                h = B["heat.after"]
                p.hp = max(1.0, p.hp - B["heat.hurt"])
                p.heat_strokes = getattr(p, "heat_strokes", 0) + 1
                self._heat_struck.add(p.id)
                if getattr(p, "ill", "") != ILL:
                    p.ill = ""
                self.fall_ill(p, ILL, B["heat.ill"])
                p.out.append({"k": "danger", "m": "눈앞이 핑 돈다... 더위를 먹었다! 그늘에 누워 물을 마시자."})
            elif h >= 70 and getattr(p, "heat", 0.0) < 70:
                p.out.append({"k": "warn", "m": "머리가 지끈거리고 땀이 비 오듯 한다. 그늘로 피하자." + ("" if p.has("부채") else " (부채가 있으면 덜하다)")})
            p.heat = h
