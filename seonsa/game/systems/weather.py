"""계절과 날씨: 6일마다 계절이 바뀌고, 비·눈·폭우가 온다. 폭우면 강이 넘쳐 강가를 쓸어 간다."""
from ..config import B, RECIPES
from ..terrain import H, river_x, river_w, in_wreck, clamp

SEASONS = ["봄", "여름", "가을", "겨울"]


from .village import home_of


class WeatherSystem:
    def init_weather(self):
        self.weather = "clear"
        self.weather_until = self.t + 600
        self.flood = 0.0
        self.season_idx = -1
        self._weather_acc = 0.0

    @property
    def season(self):
        return SEASONS[((self.day_no - 1) // B["time.season_days"] + 1) % 4]   # 여름에 시작

    def flooded(self, x, y):
        """홍수 때 물에 잠기는가"""
        return self.flood > 0 and abs(x - river_x(y)) < river_w(y) / 2 + self.flood and not self.levee_shields(x, y)

    def _step_weather(self, dt):
        s = self.season
        if s != getattr(self, "_last_season", None):
            if getattr(self, "_last_season", None) is not None:
                extra = {"가을": " 덤불마다 열매가 주렁주렁하다. 겨울을 대비해 창고에 쌓아 두자. 첫서리 전에 밭을 거두자.",
                         "겨울": " 찬바람이 분다. 열매는 거의 열리지 않고 짐승도 드물다. 창고와 불이 목숨줄이다.",
                         "봄": " 얼었던 땅이 녹는다. 살아남았다!",
                         "여름": " 해가 뜨겁다. 밭이 금방 마르니 물을 대자. 덤불 덩굴에 콩 꼬투리가 달렸다."}.get(s, "")
                self.broadcast(f"계절이 바뀌었다: {s}.{extra}", "season", snd="dawn")
                if s == "겨울":
                    self.first_frost()
            self._last_season = s
        if self.t >= self.weather_until:
            w = self.weather
            if w == "clear":
                pend = getattr(self, "_ant_pending", False)
                self._ant_pending = False
                rain = pend or self.halo_forced() or self.rng.random() < B["weather.cloudy_chance"] * (B["weather.summer_rain_mult"] if s == "여름" else 1.0)   # 달무리가 지면 꼭 (dalmuri.py)
                if rain and not pend and self.ant_omen_start(s != "겨울" and (self.halo_forced() == "storm" or self.rng.random() < B["weather.storm_chance"])):
                    pass   # 개미 떼 (gaemi.py): 흐려지기 앞서 개미가 먼저 안다
                elif rain:
                    self.weather, self.weather_until = "cloudy", self.t + self.rng.uniform(300, 600)
                    self.broadcast("하늘이 낮게 깔리고 바람 냄새가 바뀌었다. 곧 " + ("눈이" if s == "겨울" else "비가") + " 올 것 같다.",
                                   "weather")
                else:
                    self.weather_until = self.t + self.rng.uniform(600, 1500)
            elif w == "cloudy":
                pre = getattr(self, "_ant_storm", None)
                self._ant_storm = None
                storm = s != "겨울" and (pre if pre is not None else (self.halo_forced() == "storm" or self.rng.random() < B["weather.storm_chance"]))
                self.halo_used()
                self.weather = "storm" if storm else "rain"
                self.weather_until = self.t + self.rng.uniform(360, 720)
                if s == "겨울":
                    self.broadcast("눈이 내리기 시작했다. 몸이 빨리 식는다.", "weather")
                elif storm:
                    self.broadcast("폭우가 쏟아진다! 강물이 불어나기 시작했다. 강가에서 멀어져라!", "danger", snd="roar")
                    self._storm_breaks()
                else:
                    self.broadcast("비가 내리기 시작했다. 지붕 없는 불은 빨리 꺼진다.", "weather")
            elif (jw := self.jangma_weather()):   # 장마: 갤 차례에도 비가 이어진다 (jangma.py)
                self.weather, self.weather_until = jw[0], self.t + jw[1]
            else:
                self.weather, self.weather_until = "clear", self.t + self.rng.uniform(900, 2400)
                self.broadcast("비가 그쳤다.", "weather")
        target = B["weather.flood_max"] if self.weather == "storm" else 0.0
        if self.flood < target:
            self.flood = min(target, self.flood + B["weather.flood_rise"] * dt)
        elif self.flood > target:
            self.flood = max(0.0, self.flood - B["weather.flood_fall"] * dt)
        if self.flood > 0.5:
            self._flood_damage()

    def set_weather(self, w, secs=600):
        """운영 도구: 날씨를 바로 바꾼다."""
        names = {"clear": "비가 그쳤다.", "cloudy": "하늘이 낮게 깔렸다.", "rain": "비가 내리기 시작했다.",
                 "storm": "폭우가 쏟아진다! 강가에서 멀어져라!"}
        if w not in names:
            return False
        self._ant_pending, self._ant_storm = False, None   # 개미 징조 때도 접는다 (gaemi.py)
        self.weather, self.weather_until = w, self.t + secs
        self.broadcast(names[w], "danger" if w == "storm" else "weather")
        return True

    def _flood_damage(self):
        self.levee_flood()
        for f in list(self.fires.values()):
            if self.flooded(f.x, f.y):
                del self.fires[f.id]
                self.broadcast("불어난 강물이 모닥불을 쓸어 갔다!", "danger", f.x, f.y, 120)
        for s in list(self.structs.values()):
            if self.flooded(s.x, s.y) and s.kind == "논":   # 논둑은 남는다 (물꼬가 트였으면 벼가 쓸려 간다)
                self.paddy_flood(s)
            elif s.kind == "물레방아":   # 튼튼한 굴대: 큰물에도 남는다 (그동안은 멈춘다)
                continue
            elif s.kind == "그물":   # 말뚝에 묶여 남고 닳기만 한다 (weaving._step_net)
                continue
            elif s.kind == "다리":
                self.bridge_flood(s)
            elif s.kind == "징검다리":   # 돌은 잠겼다가 남거나 굴러간다 (jinggeom.py)
                self.jing_flood(s)
            elif self.flooded(s.x, s.y):
                self._remove_struct(s)
                self.broadcast(f"강물이 {s.kind}을(를) 쓸어 갔다!", "danger", s.x, s.y, 150)
        for g in list(self.graves.values()):
            if self.flooded(g.x, g.y) and g.cause == "drop":
                del self.graves[g.id]
                self.graves_changed = True

    def _step_flood_current(self, dt):
        """홍수 물살에 사람이 떠내려간다"""
        if self.flood > 0.5:
            for p in self.people.values():
                if p.active and self.flooded(p.x, p.y) and not p.has("떼배") and not p.has("통나무배"):
                    push, hurt = self.gmj_float(p, dt)   # 박 구명조끼 (gumyeong.py)
                    push, hurt = self.stilt_flood(p, push, hurt)   # 죽마 (jukma.py)
                    p.y = clamp(p.y + B["weather.flood_push"] * push * dt, 40, H - 40)
                    p.hp -= B["weather.flood_damage"] * hurt * dt
                    p.cause = "홍수"
                    if self.rng.random() < dt * 0.3:
                        p.say("물살에 휩쓸리고 있다! 강에서 멀리 벗어나라!", "danger")

    def _storm_breaks(self):
        """폭우에 허술한 집(풀 천막 등)이 무너진다."""
        for s in list(self.structs.values()):
            if s.kind in RECIPES and RECIPES[s.kind].get("home") and self.rng.random() < home_of(s.kind)["storm_break"] * max(B["weather.collapse_min"], self.roof_leak(s)):   # 재미 시험 16: 새로 지은 풀 천막이 첫날 밤 폭우에 반반 확률로 무너져 호랑이 밥 → 지붕이 삭을수록 잘 무너진다 (이엉 잇기)
                inside = [p for p in self.people.values() if p.active and self.in_shelter(p.x, p.y) is s]
                del self.structs[s.id]
                self.structs_changed = True
                self.broadcast(f"폭우에 {s.kind}이(가) 무너졌다.", "danger", s.x, s.y, 60)
                for p in inside:   # 재미 시험 10: 자던 집이 무너지자마자 호랑이에게 받혔다 → 빠져나와 불가로 갈 틈
                    p.grace_until = max(getattr(p, "grace_until", 0.0), self.t + B["weather.collapse_grace"])
                    if p.action and p.action.get("kind") == "sleep":
                        p.action = None
                    p.say(f"우지끈! 머리 위로 {s.kind}이(가) 내려앉았다. 빗속으로 기어 나왔다. 어서 불가로!", "danger")

    def weather_cold(self, p):
        """날씨·계절·옷·움막에 따른 추위 배율"""
        k = 1.0
        s = self.season
        if s == "겨울":
            k *= B["cold.winter"]
        elif s == "여름":
            k *= B["cold.summer"]
        wet = self.weather in ("rain", "storm") and not self.thatch_dry(self.in_shelter(p.x, p.y)) and not in_wreck(p.x, p.y)   # 지붕이 많이 새면 집 안도 젖는다
        if wet:
            k *= 1 + (B["cold.wet"] - 1) * (B["cloth.wet"] if p.has("삼베옷") or p.has("갈옷") else 1.0) * self.straw_wet(p) * self.sonagi_wet(p) * self.us_wet(p)
        if p.has("가죽옷"):
            k *= B["cold.leather"]
        if p.has("털신"):
            k *= B["cold.boots"]
        if p.has("명주옷"):
            k *= B["silk.cold"]
        if p.has("곰가죽 옷"):
            k *= B["bear.cold"]
        k *= self.wed_warm(p)   # 짝이 곁에 있으면 덜 춥다
        k *= self.dadum_cold(p)   # 두루마기
        k *= self.fox_scarf(p)   # 여우 목도리 (yeou.py)
        k *= self.glove_cold(p)   # 털장갑 (janggap.py)
        k *= self.bs_cold(p)   # 버선 (beoseon.py)
        k *= self.seol_cold(p)   # 설날 떡국 (seol.py)
        k *= self.cotton_cold(p)   # 솜옷 (mokhwa.py)
        k *= self.coat_cold(p)   # 겨울에 입고 온 출근 외투 (majung.py)
        k *= self.ggot_cold(p)   # 꽃샘추위 (ggotsaem.py)
        k *= self.hanpa_cold(p)   # 한파 (hanpa.py)
        k *= self.lynx_hat(p)   # 스라소니 털모자 (seuraso.py)
        k *= self.ngr_hat(p)   # 너구리 털모자 (neoguri.py)
        k *= self.dew_cold(p)   # 이슬 젖은 바짓가랑이 (iseul.py)
        k *= self.eol_cold(p)   # 얼음골 훈김 (eolgol.py)
        k *= self.dam_cold(p)   # 돌담 바람막이 (doldam.py)
        k *= self.ava_cold(p)   # 눈에 파묻힘 (nunsatae.py)
        k *= self.hwm_warm(p)   # 집들이한 집 (jipdeuri.py)
        k *= self.seori_cold(p)   # 서리 내린 아침 (seori.py)
        k *= self.meoru_cold(p)   # 머루주 (darae.py)
        k *= self.nok_cold(p)   # 녹각탕 (nokgak.py)
        k *= self.hjn_cold(p)   # 해진 옷 (haejin.py)
        k *= self.soju_cold(p)   # 소주 (soju.py)
        k *= self.hand_cold(p)   # 손난로 (sonnallo.py)
        k *= self.jnk_cold(p)   # 진눈깨비에 젖은 옷 (jinnunkkaebi.py)
        k *= self.cso_cold(p)   # 처서 포쇄한 집 (cheoseo.py)
        k *= self.idg_cold(p)   # 입동 치계미 덕담 (idong.py)
        k *= self.shn_cold(p)   # 소한 추위·대한 푸근함 (sohan.py)
        if self.kiln_warm(p.x, p.y):
            k *= B["kiln.warm"]
        s = self.in_shelter(p.x, p.y)
        if s:
            k *= self.thatch_cold(s)   # 지붕이 새면 집이 추위를 덜 막는다
            k *= self.hwaro_cold(s)   # 숯불 든 화로 (hwaro.py)
        return k
