"""소한·대한 (팔백마흔째 장 "소한과 대한").

- 겨울 B["shn.sohan"]째 날은 **소한**: "소한 추위는 꾸어다가도 한다." 하루 내내 추위가 B["shn.cold"]배 (weather_cold → shn_cold).
- 겨울 B["shn.daehan"]째 날은 **대한**: "대한이 소한 집에 놀러 갔다가 얼어 죽었다." 오히려 덜 추워 B["shn.mild"]배.
  소한을 살아 넘긴 사람은 대한 아침에 "소한을 났다" 기쁨 B["shn.joy"]초 (shn_survived).
- 대한 저녁(어둠 ≥ B["shn.dusk"])은 철이 바뀌는 **해넘이**: 내 집 안(쉼터)에서 볶은 콩을 뿌린다(shn_beans).
  "콩 콩 콩! 잡귀야 물러가라!" 볶은 콩 1을 쓰고, 한 해(네 철) 동안 역병이 옮을 확률이 B["shn.plague"]배 (plague → shn_guard).
  곁(B["shn.r"]m) 이웃도 웃으며 기쁘다. 한 해 한 번.
- 볶은 콩(레시피, 콩 3, 불): 고소한 군것질이기도 하다.
- 기록: shn_heard, shn_survived, shn_beans, shn_saved.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

BEAN = "볶은 콩"


class SohanSystem:
    COMMANDS = {"shn_beans": ("_cmd_shn_beans", True)}

    def _shn_year(self):
        return (self.day_no - 1) // (int(B["time.season_days"]) * 4)

    def shn_day(self):
        """0 아님, 1 소한, 2 대한"""
        if self.season != "겨울":
            return 0
        d = self.season_day()[0]
        if d == int(B["shn.sohan"]):
            return 1
        if d == int(B["shn.daehan"]):
            return 2
        return 0

    def shn_cold(self, p):
        k = self.shn_day()
        if k == 1:
            return B["shn.cold"]
        if k == 2:
            return B["shn.mild"]
        return 1.0

    def shn_guard(self, p):
        """plague 옮기 확률 배율: 지난 해넘이에 콩을 뿌린 사람."""
        if getattr(p, "shn_ward", 0) >= self.day_no:
            p.shn_saved = getattr(p, "shn_saved", 0) + 1
            return B["shn.plague"]
        return 1.0

    def _shn_home(self, p):
        s = self.in_shelter(p.x, p.y)
        if s and (s.owner == p.id or self.may_use(p, s)) and struct_role(s.kind) == "shelter":
            return s
        return None

    def _cmd_shn_beans(self, p, msg):
        if self.shn_day() != 2:
            return p.say("콩 뿌리기는 대한 해넘이 저녁에 한다.") or True
        if self.dark < B["shn.dusk"]:
            return p.say("해가 져야 해넘이다. 저녁에 뿌리자.") or True
        y = self._shn_year()
        if getattr(p, "shn_year", -1) == y:
            return p.say("올해 해넘이 콩은 벌써 뿌렸다.") or True
        if not self._shn_home(p):
            return p.say("집 안에서 방구석마다 뿌려야 한다. 집으로 들어가자.") or True
        if not p.inv.get(BEAN):
            return p.say("볶은 콩이 없다. 콩을 불에 달달 볶자.") or True
        p.take(BEAN, 1)
        p.shn_year = y
        p.shn_ward = self.day_no + int(B["time.season_days"]) * 4   # 이듬해 이맘때까지
        p.shn_beans = getattr(p, "shn_beans", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["shn.joy"])
        p.say("\"콩 콩 콩! 잡귀야 물러가라, 복은 들어오너라!\" 방구석마다 볶은 콩을 훌훌 뿌렸다. 고소한 냄새가 집 안에 가득하다. 새해엔 돌림병도 비껴가겠지.", "good")
        r = B["shn.r"]
        for o in self.people.values():
            if o is p or not o.alive or dist(o.x, o.y, p.x, p.y) > r:
                continue
            o.joy = max(getattr(o, "joy", 0.0), B["shn.joy"] * 0.5)
        self.broadcast(f"{p.name}네 집에서 \"콩 콩 콩! 잡귀야 물러가라!\" 콩 튀는 소리가 난다.", "sound", p.x, p.y, r)
        return True

    def _step_sohan(self, dt):
        k = self.shn_day()
        if not k or self.dark >= 0.3:
            return
        y = self._shn_year()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active:
                continue
            if getattr(p, "_shn_heard", None) == (y, k):
                continue
            p._shn_heard = (y, k)
            p.shn_heard = getattr(p, "shn_heard", 0) + 1
            if k == 1:
                p.shn_sohan = y
                p.say("소한이다. '소한 추위는 꾸어다가도 한다'더니 살을 에는 추위다. 땔감을 넉넉히 들이고, 오늘은 멀리 나가지 말자.", "danger")
            else:
                if getattr(p, "shn_sohan", None) == y:
                    p.shn_survived = getattr(p, "shn_survived", 0) + 1
                    p.joy = max(getattr(p, "joy", 0.0), B["shn.joy"])
                    p.say("대한이다. 그런데 어제보다 덜 춥다? '대한이 소한 집에 놀러 갔다가 얼어 죽었다'더니 정말이다. 소한을 무사히 났다! 오늘 저녁은 철이 바뀌는 해넘이, 볶은 콩을 집 안에 뿌려 잡귀를 쫓자.", "good")
                else:
                    p.say("대한이다. '대한이 소한 집에 놀러 갔다가 얼어 죽었다'더니 오히려 푸근하다. 오늘 저녁은 해넘이, 볶은 콩을 집 안에 뿌려 잡귀를 쫓자.", "info")

    def shn_view(self, p):
        """[1 소한/2 대한, 볶은 콩, 콩, 집 안, 올해 뿌렸나, 저녁인가]"""
        if p is None or p.bot:
            return None
        k = self.shn_day()
        if not k:
            return None
        return [k, p.inv.get(BEAN, 0), p.inv.get("콩", 0), 1 if self._shn_home(p) else 0,
                1 if getattr(p, "shn_year", -1) == self._shn_year() else 0, 1 if self.dark >= B["shn.dusk"] else 0]
