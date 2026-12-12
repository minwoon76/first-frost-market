"""더위팔기 (이백스물아홉째 장 "더위팔기").

- 정월 대보름(bureom_day: 봄 보름날) 아침(낮 B["dw.morning"] 앞까지), 곁(B["dw.reach"]m) 사람 이름을 불러
  "내 더위 사 가라!" 하면 그해 내 여름 더위를 판다 (명령 dw_sell{id}, 해마다 한 번).
  - 판 사람은 그해 여름 땡볕 더위가 B["dw.sold_k"]배로만 쌓인다 (heat.py heat_k).
  - 산 사람은 산 만큼 더위가 (1 + B["dw.bought_k"] x 산 수)배로 쌓인다 (B["dw.bought_max"]까지).
  - 그런데 상대가 그해 이미 더위를 판 사람이면 "내 더위 먼저 사 가라!" 되받아친다: 판 줄 알았던 내가 도리어 산다.
- AI 주민은 어수룩해 늘 산다.
- 기록: dw_sold(판 해 수), dw_bought(그해 산 수), dw_bounced(되받아쳐 도리어 산 수), dw_year(판 해), dw_buy_year.
"""
from ..config import B
from ..terrain import DAY_LEN, dist


class DeowiSystem:
    COMMANDS = {"dw_sell": ("_cmd_dw_sell", True)}

    def dw_year(self):
        return (self.day_no - 1) // (int(B["time.season_days"]) * 4)

    def dw_open(self):
        return self.bureom_day() and self.tod < DAY_LEN * B["dw.morning"]

    def dw_sold(self, p):
        return getattr(p, "dw_year", None) == self.dw_year()

    def _dw_buy(self, p):
        y = self.dw_year()
        if getattr(p, "dw_buy_year", None) != y:
            p.dw_buy_year, p.dw_bought = y, 0
        p.dw_bought = getattr(p, "dw_bought", 0) + 1

    def dw_heat(self, p):
        """heat_k 가 부른다."""
        y = self.dw_year()
        k = B["dw.sold_k"] if getattr(p, "dw_year", None) == y else 1.0
        if getattr(p, "dw_buy_year", None) == y and getattr(p, "dw_bought", 0) > 0:
            k *= 1.0 + B["dw.bought_k"] * min(int(B["dw.bought_max"]), p.dw_bought)
        return k

    def _cmd_dw_sell(self, p, msg):
        if not self.dw_open():
            return p.say("더위팔기는 정월 대보름날 아침에 한다.")
        if self.dw_sold(p):
            return p.say("올해 더위는 이미 팔았다.")
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or not o.present or dist(o.x, o.y, p.x, p.y) > B["dw.reach"]:
            return p.say("이름을 부를 사람이 곁에 없다.")
        name = self.label_for(p, o)
        if self.dw_sold(o):
            self._dw_buy(p)
            p.dw_bounced = getattr(p, "dw_bounced", 0) + 1
            p.say(f"\"{name}!\" 불렀더니 \"내 더위 먼저 사 가라!\" 되받아친다. 아이고, 도리어 더위를 샀다.", "warn")
            o.say(f"{self.label_for(o, p)}이(가) 더위를 팔려다 도리어 내 더위를 사 갔다. 하하!", "good")
            return
        p.dw_year = self.dw_year()
        p.dw_sold = getattr(p, "dw_sold", 0) + 1
        self._dw_buy(o)
        p.joy = max(getattr(p, "joy", 0.0), B["dw.joy"])
        p.say(f"\"{name}!\" \"응?\" \"내 더위 사 가라!\" 올여름 더위를 팔았다. 땡볕이 덜 괴롭겠다.", "good")
        o.say(f"{self.label_for(o, p)}이(가) 부르길래 대답했더니 더위를 떠넘겼다! 대보름 아침엔 대답하기 전에 먼저 팔 것을…", "warn")
