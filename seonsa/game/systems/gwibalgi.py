"""귀밝이술 (이백예순일곱째 장 "귀밝이술").

- 정월 대보름(봄 보름, bureom_day) 아침(낮의 앞 B["gwi.morning"])에 데우지 않은 막걸리 한 모금을 마신다
  (명령 gwi_drink, 막걸리 1, 해마다 한 번). "귀가 밝아져 한 해 좋은 소식만 듣는다".
  곁(B["gwi.near"]m) 이웃도 함께 귀를 적시면 서로 이름을 알고 기쁘다 (gwi_with).
- 그해(봄~가을, daechu_year) 귀가 밝다: 불빛 밖에 있을 때 호랑이가 B["gwi.hear"]m 안으로 다가오면
  숨소리 경고(tiger.stalk_range)보다 먼저 기척을 듣는다 (_step_gwibalgi, 호랑이마다 B["gwi.every"]초에 한 번, gwi_warns).
- 기록: gwi_year, gwi_drinks, gwi_with, gwi_warns.
"""
import math

from ..config import B
from ..terrain import DAY_LEN, dist

BREW = "막걸리"


class GwibalgiSystem:
    COMMANDS = {"gwi_drink": ("_cmd_gwi_drink", True)}

    def gwi_open(self):
        return self.bureom_day() and self.tod < DAY_LEN * B["gwi.morning"]

    def gwi_done(self, p):
        return getattr(p, "gwi_year", None) == self.daechu_year()

    def _cmd_gwi_drink(self, p, msg):
        if self.gwi_done(p):
            return p.say("올해 귀밝이술은 벌써 마셨다.", "info")
        if not self.gwi_open():
            return p.say("귀밝이술은 정월 대보름 아침에 마신다.", "info")
        if not p.has(BREW):
            return p.say("막걸리가 없다. 귀밝이술은 막걸리 한 모금이다.", "info")
        p.take(BREW)
        p.gwi_year = self.daechu_year()
        p.gwi_drinks = getattr(p, "gwi_drinks", 0) + 1
        self.gwj_clear(p, B["gwj.sul"])   # 귀지 (gwiji.py)
        with_ = [o for o in self.people.values() if o is not p and o.active and dist(o.x, o.y, p.x, p.y) <= B["gwi.near"]]
        for o in with_:
            o.known.add(p.id)
            p.known.add(o.id)
            o.joy = max(getattr(o, "joy", 0.0), B["gwi.joy"])
            if not o.bot:
                o.say(f"{self.label_for(o, p)}이(가) 귀밝이술 잔을 건넨다. 입술을 축이니 귀가 맑아지는 것 같다.", "good")
        p.gwi_with = getattr(p, "gwi_with", 0) + len(with_)
        extra = f" {len(with_)}명과 함께 귀를 적셨다." if with_ else ""
        p.say("데우지 않은 막걸리 한 모금. \"귀 밝아라, 눈 밝아라!\" 올 한 해 좋은 소식만 들리겠다." + extra, "good")
        p.joy = max(getattr(p, "joy", 0.0), B["gwi.joy"])
        return True

    def _step_gwibalgi(self, dt):
        self._gwi_t = getattr(self, "_gwi_t", 0.0) + dt
        if self._gwi_t < 1.0:
            return
        self._gwi_t = 0.0
        if not self.tigers:
            return
        year = self.daechu_year()
        for p in self.people.values():
            if not p.active or p.bot or getattr(p, "gwi_year", None) != year or self.is_safe(p):
                continue
            heard = getattr(p, "_gwi_heard", None)
            if heard is None:
                heard = p._gwi_heard = {}
            for tg in self.tigers.values():
                if tg.state not in ("prowl", "approach", "stalk") or self.t < heard.get(tg.id, -1e9) + B["gwi.every"]:
                    continue
                d = dist(tg.x, tg.y, p.x, p.y)
                if B["tiger.stalk_range"] < d <= B["gwi.hear"]:
                    heard[tg.id] = self.t
                    p.gwi_warns = getattr(p, "gwi_warns", 0) + 1
                    ang = math.degrees(math.atan2(tg.y - p.y, tg.x - p.x))
                    side = ["동", "남동", "남", "남서", "서", "북서", "북", "북동"][int(((ang + 22.5) % 360) // 45)]
                    p.out.append({"k": "danger", "m": f"귀가 쫑긋! {side}쪽 멀리 풀숲에서 큰 짐승이 스치는 소리... 불빛으로 가자. (귀밝이술)",
                                  "snd": "growl_far", "x": tg.x, "y": tg.y})
