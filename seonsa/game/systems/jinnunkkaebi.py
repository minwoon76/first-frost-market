"""진눈깨비 (육백아흔한째 장 "진눈깨비").

- 늦가을(가을 B["jnk.from"]일째부터)과 이른 봄(봄 B["jnk.spring"]일째까지)에 비가 오면, 비가 아니라 진눈깨비다 (jnk_on).
  반쯤 언 눈비가 옷에 스며든다: 지붕 없는 데 서 있으면 옷이 젖는다 (p.jnk_wet 0~1, 저장).
  젖는 빠르기 = B["jnk.soak"]/초 × 도롱이·삿갓(straw_wet) × 우산(us_wet). 갈옷·삼베옷은 물이 덜 밴다 (B["jnk.cloth"]).
- 젖은 옷은 진눈깨비가 그쳐도 그대로다: 추위 배율 × (1 + 젖음 × (B["jnk.cold"] − 1)) (weather_cold 에 곱함, 진눈깨비 그친 뒤에도).
  맑은 날 바깥에선 아주 천천히 마르고 (B["jnk.air"]/초), 지핀 불 B["jnk.fire"]m 안에선 빨리 마른다 (B["jnk.dry"]/초).
- 옷 짜기 (jnk_wring): 젖음이 B["jnk.wring_min"] 넘으면 한 번 쥐어짜 B["jnk.wring"]만큼 덜어 낸다. 그다음은 불 곁에서 말려야 한다.
- 처음 진눈깨비가 오면 알린다. 기록: jnk_seen, jnk_dried, jnk_wrung, jnk_chill(젖은 채 밤을 맞음).
"""
from ..config import B
from ..terrain import CYCLE, DAY_LEN, dist, in_wreck


class JinnunSystem:
    COMMANDS = {"jnk_wring": ("_cmd_jnk_wring", True)}

    def jnk_on(self):
        if self.weather not in ("rain", "storm"):
            return False
        s, d = self.season, self.season_day()[0]
        return (s == "가을" and d >= B["jnk.from"]) or (s == "봄" and d <= B["jnk.spring"])

    def _jnk_fire(self, p):
        r = B["jnk.fire"]
        return any(f.lit and dist(f.x, f.y, p.x, p.y) <= r for f in self.fires.values())

    def _step_jinnun(self, dt):
        self._jnk_acc = getattr(self, "_jnk_acc", 0.0) + dt
        if self._jnk_acc < 1.0:
            return
        step, self._jnk_acc = self._jnk_acc, 0.0
        on = self.jnk_on()
        if on and not getattr(self, "_jnk_was", False):
            self.broadcast("빗방울에 허연 눈송이가 섞여 내린다… 진눈깨비다. 옷에 스며들면 뼛속까지 시리다. 지붕 밑으로, 불 곁으로!", "weather")
        self._jnk_was = on
        night = self.t % CYCLE >= DAY_LEN
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            w = getattr(p, "jnk_wet", 0.0)
            roof = self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y)
            if on and not roof:
                if not getattr(p, "_jnk_seen_t", None) or self.t - p._jnk_seen_t > CYCLE:
                    p.jnk_seen = getattr(p, "jnk_seen", 0) + 1
                    if p.jnk_seen == 1:
                        p.say("진눈깨비가 어깨에 내려앉아 녹는다. 비보다 차갑게 옷에 배어든다. 젖은 옷은 그치고 나서도 몸을 식힌다 — 불 곁에서 말려야 한다.", "warn")
                p._jnk_seen_t = self.t
                k = self.straw_wet(p) * self.us_wet(p)
                if p.has("갈옷") or p.has("삼베옷"):
                    k *= B["jnk.cloth"]
                w = min(1.0, w + B["jnk.soak"] * k * step)
            if w > 0:
                if self._jnk_fire(p):   # 불 곁이면 진눈깨비 속에서도 젖는 것보다 빨리 마른다
                    w = max(0.0, w - B["jnk.dry"] * step)
                    if w <= 0:
                        p.jnk_dried = getattr(p, "jnk_dried", 0) + 1
                        # 재미 시험: 진눈깨비 속 불가에선 매초 젖었다 마르며 이 말이 628번 → 한동안 한 번
                        if self.t - getattr(p, "_jnk_dry_said", -1e9) >= B["jnk.dry_say_gap"]:
                            p._jnk_dry_said = self.t
                            p.say("불 곁에서 옷이 다 말랐다. 김이 모락모락 나더니 뽀송하다. 살 것 같다.", "good")
                elif self.weather == "clear" and not night:
                    w = max(0.0, w - B["jnk.air"] * step)
            if w > 0.5 and night and not getattr(p, "_jnk_night", False):
                p._jnk_night = True
                p.jnk_chill = getattr(p, "jnk_chill", 0) + 1
                p.say("젖은 옷을 입은 채 밤이 왔다. 이가 딱딱 부딪친다. 얼른 불을 쬐어 말리자!", "warn")
            elif not night:
                p._jnk_night = False
            p.jnk_wet = round(w, 3)

    def jnk_cold(self, p):
        """weather.py weather_cold: 젖은 옷은 몸을 더 식힌다."""
        w = getattr(p, "jnk_wet", 0.0)
        return 1.0 + w * (B["jnk.cold"] - 1.0) if w > 0 else 1.0

    def _cmd_jnk_wring(self, p, msg):
        w = getattr(p, "jnk_wet", 0.0)
        if w < B["jnk.wring_min"]:
            return p.say("짤 만큼 젖지 않았다.") or True
        if getattr(p, "_jnk_wrung", 0) and self.t - p._jnk_wrung < B["jnk.wring_gap"]:
            return p.say("이미 쥐어짰다. 더는 물이 안 나온다. 불 곁에서 말리자.") or True
        p._jnk_wrung = self.t
        p.jnk_wet = round(max(0.0, w - B["jnk.wring"]), 3)
        p.jnk_wrung = getattr(p, "jnk_wrung", 0) + 1
        p.say("소매며 옷자락을 쥐어짜니 찬물이 주르륵. 조금 낫다. 그래도 불 곁에서 말려야 한다.", "info")
        return True

    def jnk_view(self, p):
        """[진눈깨비 오는 중 0/1, 젖음 0~1, 불 곁 0/1, 짤 수 있나 0/1] 또는 None."""
        if p.bot:
            return None
        on = self.jnk_on()
        w = getattr(p, "jnk_wet", 0.0)
        if not on and w <= 0:
            return None
        can = 1 if w >= B["jnk.wring_min"] and not (getattr(p, "_jnk_wrung", 0) and self.t - p._jnk_wrung < B["jnk.wring_gap"]) else 0
        return [1 if on else 0, round(w, 2), 1 if w > 0 and self._jnk_fire(p) else 0, can]
