"""찔레 (오백서른한째 장 "찔레").

- 덤불을 뒤지면 (gathering 이 jjr_find 를 부른다)
  · 봄: B["jjr.shoot"] 확률로 찔레순 1~2. 껍질을 벗겨 먹으면 달큰하고 아삭하다 (배 조금, 목마름 조금 가심).
  · 가을: B["jjr.hip"] 확률로 빨간 찔레 열매 2~4. 먹으면 시큼한 기운에 고단함(몸살, gwaro.py)이 B["jjr.fat"]만큼 가신다 (jjr_ate).
- 찔레는 가시가 있다: 찾을 때마다 B["jjr.prick"] 확률로 손을 찔려 체력 B["jjr.hurt"].
  털장갑을 끼면 B["jjr.glove"]배, 굳은살(callus, muljip.py)이 박였을수록 (1 - callus)배로 덜 찔린다.
- 기록: jjr_shoots, jjr_hips, jjr_pricks, jjr_eased, jjr_eats.
"""
from ..config import B

SHOOT, HIP = "찔레순", "찔레 열매"


class JjilleSystem:
    COMMANDS = {}

    def jjr_prick_odds(self, p):
        k = B["jjr.prick"]
        if p.has("털장갑"):
            k *= B["jjr.glove"]
        return k * max(0.0, 1.0 - getattr(p, "callus", 0.0))

    def jjr_find(self, p, r):
        """gathering 이 덤불을 뒤진 뒤 부른다."""
        if p.bot or r.kind != "bush":
            return False
        if self.season == "봄":
            item, chance, lo, span, key = SHOOT, B["jjr.shoot"], 1, 2, "jjr_shoots"
        elif self.season == "가을":
            item, chance, lo, span, key = HIP, B["jjr.hip"], 2, 3, "jjr_hips"
        else:
            return False
        if self.rng.random() >= chance:
            return False
        got = p.add(item, lo + int(self.rng.random() * span))
        if got <= 0:
            return False
        setattr(p, key, getattr(p, key, 0) + got)
        p.out.append({"k": "got", "m": f"+{item} {got}", "item": item})
        line = ("덤불 사이로 통통한 찔레순이 올라왔다. 껍질 벗겨 씹던 그 달큰한 맛!" if item == SHOOT
                else "가시덤불에 빨간 찔레 열매가 조롱조롱. 시큼한 게 몸에 좋다던데.")
        if self.rng.random() < self.jjr_prick_odds(p):
            p.hp = max(1.0, p.hp - B["jjr.hurt"])
            p.jjr_pricks = getattr(p, "jjr_pricks", 0) + 1
            line += " 앗, 따가워! 가시에 손끝을 찔렸다." + (" (털장갑을 끼면 덜 찔린다)" if not p.has("털장갑") and p.jjr_pricks <= 2 else "")
        if getattr(p, key) <= 4 or "따가워" in line:
            p.say(line, "warn" if "따가워" in line else "good")
        return True

    def jjr_ate(self, p, item):
        if item not in (SHOOT, HIP) or p.bot:
            return
        p.jjr_eats = getattr(p, "jjr_eats", 0) + 1
        if item != HIP:
            return
        f = getattr(p, "fatigue", 0.0)
        if f <= 0:
            return
        if hasattr(self, "_mom_set"):
            self._mom_set(p, f - B["jjr.fat"])
        else:
            p.fatigue = max(0.0, f - B["jjr.fat"])
        p.jjr_eased = getattr(p, "jjr_eased", 0) + 1
        p.say("시큼털털한 찔레 열매를 오물오물. 찌뿌드드하던 몸이 조금 가볍다.", "good")
