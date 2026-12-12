"""귀뚜라미 (오백쉰넷째 장 "귀뚜라미").

- 가을밤(어둠 ≥ 0.5), 곁(B["gtr.grass_r"]m)에 풀숲이 있으면 귀뚜라미를 잡는다 (gtr_catch, 밤마다 B["gtr.tries"]번, B["gtr.find"] 확률).
  한 마리만 머리맡에 둔다 (p.gtr = 잡은 날, 저장). 겨울이 오면 소리가 그치고 놓아준다.
- 머리맡 귀뚜라미 소리에 잠이 깊다: 잘 때 쉼 × B["gtr.rest"] (sleep.py gtr_rest).
  밤마다 처음 잠들 때 고향 생각이 B["gtr.ease"] 덜어진다 (gtr_nights).
- 울음 세기 (gtr_count, 밤마다 한 번, 귀뚜라미를 기르거나 풀숲 곁):
  15초 동안 운 횟수 + 8 ≈ 기온(℃). 가을이 깊을수록(날마다 B["gtr.drop"]℃), 서리 예보 밤이면 3℃ 더 낮다.
  B["gtr.cold"]℃ 아래면 "오늘 밤은 춥다, 땔감을 넉넉히" 일러 준다.
- 기록: gtr_found, gtr_day(밤 잡기 [날, 번]), gtr_nights, gtr_night_day, gtr_counts, gtr_count_day, gtr_cold_n.
"""
from ..config import B


class GwitturamiSystem:
    COMMANDS = {"gtr_catch": ("_cmd_gtr_catch", True), "gtr_count": ("_cmd_gtr_count", True)}

    def _gtr_have(self, p):
        g = getattr(p, "gtr", None)
        if g is None:
            return False
        if self.season == "겨울":
            p.gtr = None
            if not p.bot and p.active:
                p.say("찬바람이 불자 머리맡 귀뚜라미 소리가 그쳤다. 풀숲에 살며시 놓아 주었다.", "info")
            return False
        return True

    def _gtr_night(self):
        return self.season == "가을" and self.dark >= 0.5

    def _gtr_grass(self, p):
        return bool(self.res_near(p.x, p.y, B["gtr.grass_r"], kind="grass", need_amt=False))

    def _gtr_can_catch(self, p):
        if not self._gtr_night() or self._gtr_have(p):
            return False
        d = getattr(p, "gtr_day", None) or [None, 0]
        if d[0] == self.day_no and d[1] >= B["gtr.tries"]:
            return False
        return self._gtr_grass(p)

    def _gtr_can_count(self, p):
        if not self._gtr_night() or getattr(p, "gtr_count_day", None) == self.day_no:
            return False
        return self._gtr_have(p) or self._gtr_grass(p)

    def _cmd_gtr_catch(self, p, msg):
        if not self._gtr_can_catch(p):
            return p.say("가을밤 풀숲 곁에서 잡자. (머리맡에 한 마리면 넉넉하다)") or True
        d = getattr(p, "gtr_day", None) or [None, 0]
        p.gtr_day = [self.day_no, (d[1] if d[0] == self.day_no else 0) + 1]
        if self.rng.random() >= B["gtr.find"]:
            return p.say("귀뚤귀뚤… 소리 나는 쪽을 덮쳤더니 톡 튀어 달아났다.", "info") or True
        p.gtr = self.day_no
        p.gtr_found = getattr(p, "gtr_found", 0) + 1
        p.say("풀잎 아래서 귀뚜라미를 살그머니 잡았다! 머리맡에 두면 밤새 노래해 줄 것이다.", "good")
        return True

    def gtr_temp(self):
        sd, _ = self.season_day()
        t = B["gtr.warm"] - (sd - 1) * B["gtr.drop"]
        if hasattr(self, "seori_state") and self.seori_state() == 1:
            t -= 3
        if self.weather in ("rain", "storm"):
            t += 1
        return t

    def _cmd_gtr_count(self, p, msg):
        if not self._gtr_can_count(p):
            return p.say("가을밤 귀뚜라미 소리가 들릴 때 세자. (밤마다 한 번)") or True
        p.gtr_count_day = self.day_no
        p.gtr_counts = getattr(p, "gtr_counts", 0) + 1
        t = self.gtr_temp() + (self.rng.random() * 2 - 1)
        n = max(0, round(t - 8))
        temp = n + 8
        msg = f"숨죽이고 15초를 세었다. 귀뚤귀뚤… {n}번. 여기에 8을 더하면 오늘 밤은 {temp}도쯤이다."
        if t <= B["gtr.cold"]:
            p.gtr_cold_n = getattr(p, "gtr_cold_n", 0) + 1
            p.say(msg + " 울음이 굼뜨다. 오늘 밤은 꽤 춥겠다. 불 곁에 땔감을 넉넉히!", "warn")
        else:
            p.say(msg + " 아직은 포근한 가을밤이다.", "good")
        return True

    def gtr_rest(self, p):
        """sleep: 머리맡 귀뚜라미 소리에 잠이 깊다."""
        if p.bot or getattr(p, "gtr", None) is None or self.season == "겨울":
            return 1.0
        if getattr(p, "gtr_night_day", None) != self.day_no:
            p.gtr_night_day = self.day_no
            p.gtr_nights = getattr(p, "gtr_nights", 0) + 1
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["gtr.ease"])
            p.say("머리맡에서 귀뚤귀뚤… 시골 외할머니 댁 같은 소리에 스르르 잠이 든다.", "info")
        return B["gtr.rest"]

    def gtr_view(self, p):
        if p.bot:
            return None
        have = 1 if self._gtr_have(p) else 0
        catch = 1 if self._gtr_can_catch(p) else 0
        count = 1 if self._gtr_can_count(p) else 0
        if not (have or catch or count):
            return None
        return [catch, have, count]
