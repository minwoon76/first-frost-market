"""대추 (이백서른일곱째 장 "대추").

- 대추나무(is_daechu: 나무 js_hash(id,71)*9==5, 솔·칡·대숲·다래·옻 빼고): 가을에 나무를 하다 보면 B["daechu.find"] 확률로
  가지를 흔들어 붉은 **대추** B["daechu.n"]알을 턴다. 달고 상하지 않는다 (food "daechu").
- **대추나무 시집보내기** (명령 daechu_wed{나무 id}): 봄에 대추나무 곁(B["daechu.reach"]m)에서 돌 하나를 두 가지 틈에 끼운다.
  그해 가을 그 나무에선 대추가 B["daechu.wed_mult"]배 열린다 (끼운 사람이 털 때). 나무마다 해마다 한 번.
- 대추차 (대추 3, 꿀 1, 토기, 불): 겨울에 마시면 속이 데워지고 (B["daechu.warm"]) 기운이 돈다 (B["daechu.stamina"]).
- 기록: daechu_found, daechu_wed (dict 나무 id → 해), daechu_weds, daechu_bonus, daechu_cha.
"""
from ..config import B
from ..terrain import dist
from .solbang import js_hash, is_pine
from .chik import is_chik
from .daenamu import is_daesup
from .darae import is_darae
from .otchil import is_ot

FRUIT = "대추"


def is_daechu(r):
    return (r.kind == "tree" and int(js_hash(r.id, 71) * 9) == 5 and not is_pine(r) and not is_chik(r)
            and not is_daesup(r) and not is_darae(r) and not is_ot(r))


class DaechuSystem:
    COMMANDS = {"daechu_wed": ("_cmd_daechu_wed", True)}

    def daechu_year(self):
        """봄에 시작하는 한 해 (봄에 시집보내고 그해 가을에 턴다). seol_year 는 여름에 바뀐다."""
        sd = int(B["time.season_days"])
        return (self.day_no - 1 + sd) // (sd * 4)

    def daechu_wed_trees(self, p):
        y = self.daechu_year()
        return [int(k) for k, v in (getattr(p, "daechu_wed", None) or {}).items() if v == y]

    def daechu_find(self, p, r):
        """gathering 이 나무를 한 뒤 부른다."""
        if p.bot or not is_daechu(r) or self.season != "가을" or self.rng.random() >= B["daechu.find"]:
            return False
        wed = (getattr(p, "daechu_wed", None) or {}).get(str(r.id)) == self.daechu_year()
        want = int(round(B["daechu.n"] * (B["daechu.wed_mult"] if wed else 1.0)))
        n = p.add(FRUIT, want)
        if n <= 0:
            return False
        p.daechu_found = getattr(p, "daechu_found", 0) + 1
        p.out.append({"k": "got", "m": f"+대추 {n}", "item": FRUIT})
        if wed:
            p.daechu_bonus = getattr(p, "daechu_bonus", 0) + 1
            p.say("봄에 시집보낸 대추나무다. 가지가 휘도록 대추가 다닥다닥 열렸다!", "good")
        elif p.daechu_found <= 2:
            p.say("가지를 흔드니 붉게 익은 대추가 후드득 떨어진다. 달고 쫀득하다. 봄에 두 가지 틈에 돌을 끼워 '시집보내면' 더 연다고 한다.", "good")
        return True

    def _cmd_daechu_wed(self, p, msg):
        r = self.res.get(msg.get("id"))
        if not r or dist(p.x, p.y, r.x, r.y) > B["daechu.reach"]:
            return p.say("대추나무 곁에 서야 한다.")
        if not is_daechu(r):
            return p.say("대추나무가 아니다. 가지가 비죽비죽 가시 돋은 나무를 찾자.")
        if self.season != "봄":
            return p.say("대추나무 시집보내기는 봄에 한다.")
        wed = getattr(p, "daechu_wed", None)
        if wed is None:
            wed = p.daechu_wed = {}
        y = self.daechu_year()
        if wed.get(str(r.id)) == y:
            return p.say("이 나무는 올해 벌써 시집보냈다.")
        if not p.has("돌"):
            return p.say("가지 틈에 끼울 돌이 없다.")
        p.take("돌")
        wed[str(r.id)] = y
        for k in [k for k, v in wed.items() if v != y]:
            del wed[k]
        p.daechu_weds = getattr(p, "daechu_weds", 0) + 1
        p.say("두 가지가 갈라진 틈에 돌을 꼭 끼웠다. \"대추나무 시집간다!\" 올가을엔 대추가 다닥다닥 열리겠다.", "good")

    def daechu_eat(self, p):
        p.daechu_eaten = getattr(p, "daechu_eaten", 0) + 1

    def daechu_cha(self, p):
        p.daechu_cha = getattr(p, "daechu_cha", 0) + 1
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["daechu.stamina"])
        if self.season == "겨울":
            p.warmth = min(100.0, p.warmth + B["daechu.warm"])
            p.say("달큰한 대추차가 목을 타고 내려가 언 속을 녹인다. 기운이 돈다.", "good")
        else:
            p.say("달큰한 대추차를 마셨다. 기운이 돈다.", "good")
