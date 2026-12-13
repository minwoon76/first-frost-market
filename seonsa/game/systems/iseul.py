"""이슬 (육백열째 장 "이슬").

- 봄·여름·가을, 바람 없이 맑게 갠 날 동틀 녘(하루 앞 B["dew.morning"])이면 풀밭(MEADOW)마다 이슬이 맺힌다 (dew_on).
  풀잎 끝마다 반짝반짝 (그림).
- 이슬 털기·모으기(dew_gather, 풀밭에서, 빈 토기 1, 하루 한 번): 토기에 이슬을 털어 모은다 → "이슬물".
  처음이면 마을 이야기에 남는다 (옛날엔 이슬로 차를 끓이고 눈을 씻었다).
- 이슬물 마시기(items._use "이슬물"): 맑고 달다 — 기쁨, 토기를 돌려받는다.
  · 다래끼가 났으면 이슬물로 눈을 씻는다: 남은 날이 B["dew.drl"]일 줄어든다 (dew_drl).
  · 딸꾹질이 나 있으면 멎는다.
- 이슬 젖은 풀밭을 헤치고 다니면 바짓가랑이가 젖는다: 동틀 녘 풀밭에서 B["dew.soak"]초 넘게 걸으면
  B["dew.dry"]초 동안 B["dew.cold"]배로 춥다 (weather_cold, dew_cold). 길(맨땅·자갈)로 다니면 괜찮다.
- 기록: dew_day, dew_gathers, dew_drinks, dew_walk(저장 안 함), dew_wet_until(저장 안 함).
"""
from ..config import B
from ..terrain import CELL, CYCLE, DAY_LEN, MEADOW

POT = "토기"
DEW = "이슬물"


class IseulSystem:
    COMMANDS = {"dew_gather": ("_cmd_dew_gather", True)}

    def dew_on(self):
        return (self.season != "겨울" and self.tod < DAY_LEN * B["dew.morning"]
                and self.weather not in ("rain", "storm") and not self.foggy())

    def dew_cold(self, p):
        return B["dew.cold"] if getattr(p, "dew_wet_until", 0.0) > self.t else 1.0

    def _step_iseul(self, dt):
        self._dew_acc = getattr(self, "_dew_acc", 0.0) + dt
        if self._dew_acc < 1.0:
            return
        step, self._dew_acc = self._dew_acc, 0.0
        if not self.dew_on():
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.present:
                continue
            last = getattr(p, "_dew_pos", None)
            p._dew_pos = (p.x, p.y)
            moved = last is not None and (abs(last[0] - p.x) + abs(last[1] - p.y)) > 0.3
            if not moved or self.cell(p.x, p.y) != MEADOW:
                continue
            p.dew_walk = getattr(p, "dew_walk", 0.0) + step
            if p.dew_walk >= B["dew.soak"]:
                p.dew_walk = 0.0
                was = getattr(p, "dew_wet_until", 0.0) > self.t
                p.dew_wet_until = self.t + B["dew.dry"]
                if not was:
                    p.say("이슬 맺힌 풀밭을 헤치고 왔더니 바짓가랑이가 흠뻑 젖었다. 으슬으슬... 해가 오르면 마르겠지.", "warn")

    def _cmd_dew_gather(self, p, msg):
        if not self.dew_on():
            return p.say("이슬은 맑게 갠 날 동틀 녘 풀밭에 맺힌다.") or True
        if self.cell(p.x, p.y) != MEADOW:
            return p.say("이슬 맺힌 풀밭으로 가자.") or True
        if getattr(p, "dew_day", None) == self.day_no:
            return p.say("오늘 이슬은 이미 모았다. 해가 오르면 다 마른다.") or True
        if not p.has(POT):
            return p.say("빈 토기가 있어야 이슬을 모은다.") or True
        p.take(POT, 1)
        p.add(DEW)
        p.dew_day = self.day_no
        p.dew_gathers = getattr(p, "dew_gathers", 0) + 1
        p.dew_wet_until = self.t + B["dew.dry"] * 0.5   # 털다 보면 소매가 젖는다
        p.out.append({"k": "got", "m": "+" + DEW, "item": DEW})
        p.say("풀잎을 토기 위로 살살 기울여 톡톡 털었다. 방울방울 모인 이슬이 토기 바닥에 찰랑. 맑다.", "good")
        if p.dew_gathers == 1:
            self.chr_add(f"{p.name}이(가) 동틀 녘 풀밭에서 이슬을 모았다")
        return True

    def dew_drink(self, p):
        """items._use "이슬물"."""
        if not p.has(DEW):
            return
        p.take(DEW, 1)
        p.add(POT)
        p.dew_drinks = getattr(p, "dew_drinks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["dew.joy"])
        bits = []
        if self.drl_on(p):
            p.drl_until = max(self.t, p.drl_until - B["dew.drl"] * CYCLE)
            bits.append("이슬물로 따끔한 눈을 씻었다. 한결 시원하다.")
        if self.hic_on(p):
            self._hic_end(p, True)
            bits.append("딸꾹질도 쏙 들어갔다.")
        p.say("이슬물을 한 모금. 맑고 달다. 풀 냄새가 난다." + (" " + " ".join(bits) if bits else ""), "good")

    def dew_near(self, x, y):
        """가장 가까운 풀밭 칸 가운데 (B["dew.look"] m 안, 없으면 None). 칸 단위로 캐시."""
        key = (int(x / CELL), int(y / CELL))
        cache = self.__dict__.setdefault("_dew_near_cache", {})
        if key in cache:
            return cache[key]
        best, bd, r = None, 1e18, int(B["dew.look"] / CELL)
        for dy in range(-r, r + 1):
            for dx in range(-r, r + 1):
                d = dx * dx + dy * dy
                if d >= bd or d > r * r:
                    continue
                cx, cy = (key[0] + dx + 0.5) * CELL, (key[1] + dy + 0.5) * CELL
                if self.cell(cx, cy) == MEADOW:
                    best, bd = (round(cx, 1), round(cy, 1)), d
        if len(cache) > 4000:
            cache.clear()
        cache[key] = best
        return best

    def dew_view(self, p):
        """[이슬 맺혔나, 내 발밑 풀밭, 오늘 모음, 젖음, 가까운 풀밭 x, y] — 이슬 철 동틀 녘에만."""
        if p.bot or not self.dew_on():
            return None
        m = self.dew_near(p.x, p.y)
        return [1, 1 if self.cell(p.x, p.y) == MEADOW else 0, 1 if getattr(p, "dew_day", None) == self.day_no else 0,
                1 if getattr(p, "dew_wet_until", 0.0) > self.t else 0, m[0] if m else None, m[1] if m else None]
