"""복숭아나무 (육백열다섯째 장 "복숭아나무").

- 숲 활엽수 가운데 몇 그루는 복숭아나무다 (is_peach, js_hash(id, 89), 다른 특별한 나무와 안 겹친다).
  봄엔 연분홍 복사꽃이 가지마다 핀다 (그림). 여름엔 발그레한 복숭아가 달린다.
- 복사꽃 구경(pch_look{id}): 봄, 나무 곁(B["pch.reach"]m)에서 하루 한 번 — 기쁨, 고향 생각이 덜하다 (무릉도원).
  곁에 아는 이웃이 있으면 정 +1 (같이 꽃구경).
- 복숭아 따기(pch_pick{id}): 여름, 나무마다 해마다 한 번 (w.pch_picked, 저장 안 함) B["pch.n"]개.
  "복숭아"(food): 달고 물이 많다. 여름엔 더위가 B["pch.cool"] 식는다 (items 먹을 때 pch_ate).
- 복숭아 가지 꺾기(pch_branch{id}): 겨울 아니면, 돌날·돌도끼로 해마다 한 번 (p.pch_branch_year).
  "복숭아 가지"를 지니고 있으면 귀신·도깨비가 꺼린다: 도깨비불에 홀리지 않는다 (dokkaebi trick, pch_ward).
- 기록: pch_looks, pch_picks, pch_eaten, pch_branches, pch_look_day, pch_branch_year.
"""
from ..config import B
from ..terrain import dist
from .solbang import js_hash, is_pine
from .chik import is_chik
from .daenamu import is_daesup
from .darae import is_darae
from .otchil import is_ot
from .daechu import is_daechu

FRUIT = "복숭아"
BRANCH = "복숭아 가지"
TOOLS = ("돌날", "돌도끼")


def is_peach(r):
    return (r.kind == "tree" and int(js_hash(r.id, 89) * 11) == 4 and not is_pine(r) and not is_chik(r)
            and not is_daesup(r) and not is_darae(r) and not is_ot(r) and not is_daechu(r))


class BoksungaSystem:
    COMMANDS = {"pch_look": ("_cmd_pch_look", True), "pch_pick": ("_cmd_pch_pick", True),
                "pch_branch": ("_cmd_pch_branch", True)}

    def _pch_year(self):
        return ((self.day_no - 1) // 6 + 1) // 4

    def _pch_tree(self, p, msg):
        r = self.res.get(msg.get("id"))
        if not r or not is_peach(r) or r.amt <= 0:
            p.say("복숭아나무가 아니다. 봄에 연분홍 꽃이 피는 나무를 찾자.")
            return None
        if dist(p.x, p.y, r.x, r.y) > B["pch.reach"]:
            p.say("복숭아나무 곁으로 가자.")
            return None
        return r

    def _pch_friend(self, p):
        for o in self.people.values():
            if o.bot and o.alive and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["pch.reach"] * 2:
                return o
        return None

    def _cmd_pch_look(self, p, msg):
        r = self._pch_tree(p, msg)
        if not r:
            return True
        if self.season != "봄":
            return p.say("복사꽃은 봄에 핀다.") or True
        if getattr(p, "pch_look_day", None) == self.day_no:
            return p.say("오늘은 꽃구경을 실컷 했다.") or True
        p.pch_look_day = self.day_no
        p.pch_looks = getattr(p, "pch_looks", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["pch.joy"])
        self._hyang_add(p, -B["pch.hyang"])
        o = self._pch_friend(p)
        tail = ""
        if o:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            tail = f" {o.name}도 곁에 와서 한참 올려다보았다. '꼭 꿈속 같네요.'"
        p.say("연분홍 복사꽃이 가지마다 흐드러졌다. 꽃잎이 바람에 날린다. 무릉도원이 따로 없다." + tail, "good")
        if p.pch_looks == 1:
            self.chr_add(f"{p.name}이(가) 복사꽃 핀 나무 아래서 꽃구경을 했다")
        return True

    def _cmd_pch_pick(self, p, msg):
        r = self._pch_tree(p, msg)
        if not r:
            return True
        if self.season != "여름":
            return p.say("복숭아는 여름에 익는다." if self.season == "봄" else "올해 복숭아는 다 졌다.") or True
        picked = self.__dict__.setdefault("pch_picked", {})
        y = self._pch_year()
        if picked.get(r.id) == y:
            return p.say("이 나무 복숭아는 올해 벌써 다 땄다.") or True
        n = p.add(FRUIT, int(B["pch.n"]))
        if n <= 0:
            return p.say("가방이 꽉 찼다.") or True
        picked[r.id] = y
        p.pch_picks = getattr(p, "pch_picks", 0) + 1
        p.out.append({"k": "got", "m": f"+{FRUIT} {n}", "item": FRUIT})
        p.say(f"발그레한 복숭아를 {n}개 땄다. 솜털이 보송보송, 단내가 난다.", "good")
        return True

    def pch_ate(self, p, item):
        """items: 복숭아를 먹었다."""
        if item != FRUIT:
            return
        p.pch_eaten = getattr(p, "pch_eaten", 0) + 1
        if self.season == "여름":
            p.heat = max(0.0, getattr(p, "heat", 0.0) - B["pch.cool"])

    def _cmd_pch_branch(self, p, msg):
        r = self._pch_tree(p, msg)
        if not r:
            return True
        if self.season == "겨울":
            return p.say("언 가지는 툭 부러져 버린다. 봄이 오면 꺾자.") or True
        if getattr(p, "pch_branch_year", None) == self._pch_year():
            return p.say("복숭아 가지는 해마다 한 번만 꺾자. 나무가 아파한다.") or True
        if not any(p.has(t) for t in TOOLS):
            return p.say("돌날이나 돌도끼가 있어야 가지를 벤다.") or True
        if p.add(BRANCH) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.pch_branch_year = self._pch_year()
        p.pch_branches = getattr(p, "pch_branches", 0) + 1
        p.out.append({"k": "got", "m": "+" + BRANCH, "item": BRANCH})
        p.say("동쪽으로 뻗은 복숭아 가지를 하나 꺾었다. 귀신도 도깨비도 복숭아 가지는 무서워한다지. 지니고 다니자.", "good")
        return True

    def pch_ward(self, p):
        """dokkaebi: 복숭아 가지를 지니면 도깨비불에 홀리지 않는다."""
        return p.has(BRANCH)

    def pch_view(self, p):
        """[[id, x, y, 할 일], …] B["pch.show"]m 안 복숭아나무 (가까운 넷, 겨울엔 None). 할 일 비트: 1 꽃구경, 2 따기, 4 가지."""
        if p.bot or self.season == "겨울":
            return None
        y = self._pch_year()
        picked = self.__dict__.get("pch_picked", {})
        look = self.season == "봄" and getattr(p, "pch_look_day", None) != self.day_no
        branch = getattr(p, "pch_branch_year", None) != y and any(p.has(t) for t in TOOLS)
        out = []
        R = B["pch.show"]
        for r in self.res.values():
            if r.kind != "tree" or abs(r.x - p.x) > R or abs(r.y - p.y) > R or r.amt <= 0 or not is_peach(r):
                continue
            m = (1 if look else 0) | (2 if self.season == "여름" and picked.get(r.id) != y else 0) | (4 if branch else 0)
            out.append((dist(r.x, r.y, p.x, p.y), [r.id, round(r.x, 1), round(r.y, 1), m]))
        out.sort(key=lambda t: t[0])
        return [q for _, q in out[:4]] or None
