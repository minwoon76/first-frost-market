"""야광귀 (칠백일흔한째 장 "야광귀").

- 설날 밤(is_seol 인 날 밤)이면 하늘에서 야광귀가 내려와 집집마다 신발을 신어 본다. 발에 맞으면 신고 가 버린다.
  그 신발 임자는 한 해 운수가 사납다고들 한다.
- 막는 법: 체(레시피: 나뭇가지 2 + 끈 2)를 내 집 벽에 걸어 둔다 (ygg_hang, 집 B["ygg.reach"]m, 집 inv "체걸이").
  야광귀는 체 구멍을 세다가 자꾸 헷갈려 처음부터 다시 세고, 그러다 닭이 울면 달아난다.
- 설날 밤 한 번 (_step_yagwanggwi, 해마다 한 번 ygg_year):
  · 내 집에 체가 걸렸으면 → "밤새 체 구멍을 세다 달아났다" 기쁨 B["ygg.joy"]초 (ygg_saved).
  · 아니면 가방의 신발(짚신·미투리·털신·새끼 신…) 하나를 신고 가 버린다 (ygg_lost). 신발이 없으면 그냥 간다.
- 기록: ygg_saved, ygg_lost, ygg_year.
"""
from ..config import B, ITEMS
from ..terrain import dist
from .village import struct_role

SIEVE = "체"
HUNG = "체걸이"   # 집 inv 키 (창고에 넣어 둔 체와 헷갈리지 않게)
SHOES = tuple(k for k in ("미투리", "털신", "새끼 신", "짚신", "가죽신", "고무신", "나막신") if k in ITEMS)


class YagwanggwiSystem:
    COMMANDS = {"ygg_hang": ("_cmd_ygg_hang", True)}

    def _ygg_homes(self, p):
        return [s for s in self.structs.values() if s.owner == p.id and struct_role(s.kind) == "shelter"]

    def _ygg_home_near(self, p):
        best = None
        for s in self._ygg_homes(p):
            d = dist(s.x, s.y, p.x, p.y)
            if d <= B["ygg.reach"] and (best is None or d < best[0]):
                best = (d, s)
        return best[1] if best else None

    def ygg_days_to_seol(self):
        sd = int(B["time.season_days"])
        L = sd * 4
        return (sd * 3 - (self.day_no - 1) % L) % L

    def ygg_guarded(self, p):
        return any(s.inv.get(HUNG) for s in self._ygg_homes(p))

    def ygg_can_hang(self, p):
        if not p.has(SIEVE):
            return False
        s = self._ygg_home_near(p)
        return s is not None and not s.inv.get(HUNG)

    def _cmd_ygg_hang(self, p, msg):
        if not p.has(SIEVE):
            return p.say("체가 없다. 나뭇가지 테에 끈을 촘촘히 얽어 만들자.") or True
        s = self._ygg_home_near(p)
        if s is None:
            return p.say("내 집 벽에 걸자. 집 곁으로 가자.") or True
        if s.inv.get(HUNG):
            return p.say("체는 벌써 걸려 있다.") or True
        p.take(SIEVE)
        s.inv[HUNG] = 1
        self.structs_changed = True
        p.ygg_hung = getattr(p, "ygg_hung", 0) + 1
        p.say("집 벽에 체를 걸었다. 설날 밤 야광귀가 오면 이 구멍을 세다 세다 헷갈려 날이 샌다지. 신발은 무사하겠다.", "good")
        return True

    def ygg_night(self):
        return self.is_seol() and self.is_night

    def _step_yagwanggwi(self, dt):
        self._ygg_acc = getattr(self, "_ygg_acc", 0.0) + dt
        if self._ygg_acc < 5.0:
            return
        self._ygg_acc = 0.0
        if not self.ygg_night():
            return
        yr = self.seol_year()
        for p in self.people.values():
            if p.bot or not p.alive or not getattr(p, "present", True) or getattr(p, "ygg_year", None) == yr:
                continue
            if not self._ygg_homes(p):
                continue
            p.ygg_year = yr
            if self.ygg_guarded(p):
                p.ygg_saved = getattr(p, "ygg_saved", 0) + 1
                p.joy = max(getattr(p, "joy", 0.0), B["ygg.joy"])
                p.say("한밤, 벽 쪽에서 \"하나, 둘, 셋… 어라? 하나, 둘…\" 중얼대는 소리가 났다. 야광귀가 체 구멍을 세다 헷갈리고 또 헷갈린다. 신발은 무사하다. 올 한 해 운수 대통!", "good")
                continue
            shoe = next((k for k in SHOES if p.inv.get(k, 0) > 0), None)
            if shoe is None:
                p.say("한밤, 문간에서 누가 신발을 더듬는 기척이 났다. 신발이 없으니 그냥 간 모양이다. 야광귀였나?", "info")
                continue
            p.take(shoe)
            p.ygg_lost = getattr(p, "ygg_lost", 0) + 1
            p.say(f"한밤, 문간에서 누가 신발을 더듬는 기척… {shoe} 한 켤레가 없어졌다! 야광귀가 신어 보고 맞으니 신고 가 버렸다. 다음 설엔 꼭 체를 걸어 두자.", "warn")

    def ygg_view(self, p):
        """[체 걸었나, 지금 걸 수 있나, 집 x, 집 y, 설까지 남은 날, 야광귀 오는 밤 1/0] 또는 None."""
        if p.bot:
            return None
        homes = self._ygg_homes(p)
        if not homes:
            return None
        h = min(homes, key=lambda s: dist(s.x, s.y, p.x, p.y))
        return [1 if self.ygg_guarded(p) else 0, 1 if self.ygg_can_hang(p) else 0, round(h.x, 1), round(h.y, 1),
                self.ygg_days_to_seol(), 1 if self.ygg_night() else 0]
