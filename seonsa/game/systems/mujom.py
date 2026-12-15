"""무좀 (팔백스물셋째 장 "무좀").

- 발이 젖는다(p.mjm_wet 0~100): 물속(강·물 찬 땅)을 걷거나, 물 댄 논(B["mjm.paddy"]m 안)에서 일하거나, 비에 지붕 없이 서 있으면
  초마다 B["mjm.wet"]씩 오른다. 마른 땅에선 B["mjm.dry"]씩, 불가(4m)나 맑은 여름 한낮엔 곱으로 마른다. 짚신을 지니면 덜 젖는다(× B["mjm.shoe"]).
- 젖은 발(≥ B["mjm.damp"])로 지내면 곰팡이(p.mjm_n, 분)가 쌓인다. B["mjm.on"]분이 넘으면 **무좀**(p.mjm_on):
  B["mjm.gap"]초마다 발가락 사이가 근질근질, 긁느라 기운이 B["mjm.stam"] 빠진다.
- 낫기:
  · 햇볕에 발 말리기(mjm_sun, 맑은 낮·마른 땅, B["mjm.sun_gap"]초에 한 번): 젖은 기 0, 곰팡이 B["mjm.sun"] 줄어든다.
  · 소금물에 발 담그기(mjm_soak: 소금 1 + 물 토기 → 토기): 곰팡이 B["mjm.soak"] 줄어든다.
  · 곰팡이가 0 이 되면 낫는다.
- 기록: mjm_wet, mjm_n, mjm_on, mjm_got, mjm_cured, mjm_suns, mjm_soaks.
"""
from ..config import B
from ..terrain import WATER, dist

SALT = "소금"
POT = "물 토기"


class MujomSystem:
    COMMANDS = {"mjm_sun": ("_cmd_mjm_sun", True), "mjm_soak": ("_cmd_mjm_soak", True)}

    def _mjm_wet_here(self, p):
        if self.cell(p.x, p.y) == WATER:
            return True
        for s in self.structs.values():
            if s.kind == "논" and dist(s.x, s.y, p.x, p.y) <= B["mjm.paddy"]:
                return True
        if self.weather in ("rain", "storm") and not self.in_shelter(p.x, p.y):
            return True
        return False

    def _mjm_sunny(self):
        return self.weather == "clear" and self.dark < 0.2 and self.season != "겨울"

    def _step_mujom(self, dt):
        acc = getattr(self, "_mjm_acc", 0.0) + dt
        if acc < 5.0:
            self._mjm_acc = acc
            return
        self._mjm_acc = 0.0
        sunny = self._mjm_sunny()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or p.waiting_train:
                continue
            wet = getattr(p, "mjm_wet", 0.0)
            if self._mjm_wet_here(p):
                wet += B["mjm.wet"] * acc * (B["mjm.shoe"] if p.has("짚신") else 1.0)
            else:
                k = 1.0
                if any(f.lit and dist(f.x, f.y, p.x, p.y) < 4.0 for f in self.fires.values()):
                    k *= 2.0
                if sunny and self.season == "여름":
                    k *= 2.0
                wet -= B["mjm.dry"] * acc * k
            p.mjm_wet = wet = max(0.0, min(100.0, wet))
            n = getattr(p, "mjm_n", 0.0)
            if wet >= B["mjm.damp"]:
                n += acc / 60.0
            elif not getattr(p, "mjm_on", False) and n > 0:
                n = max(0.0, n - acc / 120.0)   # 무좀 들기 전 마른 발은 곰팡이가 저절로 가신다
            p.mjm_n = n
            if not getattr(p, "mjm_on", False):
                if n >= B["mjm.on"]:
                    p.mjm_on = True
                    p.mjm_got = getattr(p, "mjm_got", 0) + 1
                    p.mjm_itch_t = self.t
                    p.say("발가락 사이가 허옇게 짓무르고 근질근질하다. 무좀이다! 젖은 발로 너무 오래 지냈다. 햇볕에 말리거나 소금물에 담그자.", "warn")
                continue
            if self.t - getattr(p, "mjm_itch_t", 0.0) >= B["mjm.gap"]:
                p.mjm_itch_t = self.t
                p.stamina = max(0.0, p.stamina - B["mjm.stam"])
                if not p.action:
                    p.out.append({"k": "warn", "m": "발가락 사이가 근질근질! 저도 모르게 벅벅 긁었다."})

    def _mjm_less(self, p, n):
        p.mjm_n = max(0.0, getattr(p, "mjm_n", 0.0) - n)
        if getattr(p, "mjm_on", False) and p.mjm_n <= 0:
            p.mjm_on = False
            p.mjm_cured = getattr(p, "mjm_cured", 0) + 1
            return True
        return False

    def _cmd_mjm_sun(self, p, msg):
        if not self._mjm_sunny():
            return p.say("볕이 안 든다. 맑은 낮에 말리자.") or True
        if self._mjm_wet_here(p):
            return p.say("여긴 땅이 젖었다. 마른 땅으로 나가 말리자.") or True
        if self.t - getattr(p, "mjm_sun_t", -1e9) < B["mjm.sun_gap"]:
            return p.say("방금 말렸다. 발이 보송보송하다.") or True
        p.mjm_sun_t = self.t
        p.mjm_wet = 0.0
        p.mjm_suns = getattr(p, "mjm_suns", 0) + 1
        if self._mjm_less(p, B["mjm.sun"]):
            p.say("신을 벗고 발가락을 쫙 펴 볕에 말렸다. 짓무른 데가 꾸덕꾸덕 아물었다. 무좀이 나았다!", "good")
        else:
            p.say("신을 벗고 발가락을 쫙 펴 볕에 말렸다. 보송보송, 근질거림이 덜하다." + (" 며칠 더 말리자." if getattr(p, "mjm_on", False) else ""), "info")
        return True

    def _cmd_mjm_soak(self, p, msg):
        if not p.has(SALT) or not p.has(POT):
            return p.say("소금과 물 토기가 있어야 소금물을 탄다.") or True
        p.take(SALT)
        p.take(POT)
        p.add("토기", 1)
        p.mjm_soaks = getattr(p, "mjm_soaks", 0) + 1
        p.mjm_wet = 0.0
        if self._mjm_less(p, B["mjm.soak"]):
            p.say("토기에 소금물을 타 발을 담갔다. 따끔! 하더니 근질거림이 싹 가신다. 무좀이 나았다!", "good")
        else:
            p.say("토기에 소금물을 타 발을 담갔다. 따끔따끔, 그래도 시원하다. 한두 번 더 담그자.", "info")
        return True

    def mjm_view(self, p):
        """[무좀인가, 곰팡이(분), 젖은 기, 볕에 말릴 수 있나, 나은 번] — 발이 멀쩡하면 None (나은 적 있으면 [0,…])."""
        if p is None:
            return None
        on = getattr(p, "mjm_on", False)
        wet = getattr(p, "mjm_wet", 0.0)
        cured = getattr(p, "mjm_cured", 0)
        if not on and wet < B["mjm.damp"] and not cured:
            return None
        can_sun = 1 if self._mjm_sunny() and not self._mjm_wet_here(p) and self.t - getattr(p, "mjm_sun_t", -1e9) >= B["mjm.sun_gap"] else 0
        return [1 if on else 0, int(getattr(p, "mjm_n", 0.0)), int(wet), can_sun, cured]
