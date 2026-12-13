"""으름 (육백스물일곱째 장 "으름").

- 숲 활엽수 몇 그루에는 으름덩굴이 감겨 올라간다 (is_eureum, js_hash(id, 103), 감나무·복숭아 등 특별한 나무와 물가 버드나무는 빼고).
  봄·여름·가을이면 줄기를 휘감은 덩굴이 보이고, 가을엔 보랏빛 열매가 주렁주렁 (그림).
- 으름 따기(eur_pick{id}): 가을, 덩굴 곁 B["eur.reach"]m, 나무마다 해마다 한 번 (w.eur_picked, 저장 안 함).
  · 가을 B["eur.open"]일째부터 열매가 쩍 벌어져 하얀 속살이 보인다. 그 전엔 아직 단단해서 못 딴다.
  · 벌어진 지 B["eur.late"]일 넘으면 새들이 먼저 파먹어 B["eur.left"]개만 남는다. 제때 가면 B["eur.n"]개.
  · 곁에 아는 이웃이 있으면 하나씩 나눠 주고 정이 든다 (helped+1, 하루 한 번).
- 으름(food)은 바나나처럼 달고 물컹하다. 까만 씨는 퉤퉤 뱉는다.
- 덩굴 끊기(eur_vine{id}): 겨울 아닐 때, 돌날·돌도끼, 나무마다 해마다 한 번 → "으름 덩굴" B["eur.vine"]개 (질겨서 끈 대신 쓴다).
- 기록: eur_picks, eur_shared, eur_vines.
"""
from ..config import B
from ..terrain import dist, river_x, river_w
from .solbang import js_hash, is_pine
from .chik import is_chik
from .daenamu import is_daesup
from .darae import is_darae
from .otchil import is_ot
from .daechu import is_daechu
from .boksunga import is_peach
from .gamnamu import is_gamtree

FRUIT = "으름"
VINE = "으름 덩굴"
BLADES = ("돌날", "돌도끼")


def is_eureum(r):
    return (r.kind == "tree" and int(js_hash(r.id, 103) * 17) == 5 and not is_pine(r) and not is_chik(r)
            and not is_daesup(r) and not is_darae(r) and not is_ot(r) and not is_daechu(r) and not is_peach(r)
            and not is_gamtree(r)
            and abs(r.x - river_x(r.y)) - river_w(r.y) / 2 > B["bd.river"])   # 물가는 클라가 버드나무로 그린다 (isWillow)


class EureumSystem:
    COMMANDS = {"eur_pick": ("_cmd_eur_pick", True), "eur_vine": ("_cmd_eur_vine", True)}

    def _eur_year(self):
        return ((self.day_no - 1) // 6 + 1) // 4

    def eur_open(self):
        return self.season == "가을" and self.season_day()[0] >= B["eur.open"]

    def _eur_late(self):
        return self.eur_open() and self.season_day()[0] >= B["eur.open"] + B["eur.late"]

    def eur_picked(self, rid):
        return (rid, self._eur_year()) in getattr(self, "eur_picked_set", set())

    def eur_cut(self, rid):
        return (rid, self._eur_year()) in getattr(self, "eur_cut_set", set())

    def _eur_tree(self, p, msg):
        r = self.res.get(msg.get("id"))
        if not r or not is_eureum(r):
            p.say("으름덩굴이 감긴 나무가 아니다.")
            return None
        if dist(p.x, p.y, r.x, r.y) > B["eur.reach"]:
            p.say("덩굴 곁으로 가자.")
            return None
        return r

    def _cmd_eur_pick(self, p, msg):
        r = self._eur_tree(p, msg)
        if not r:
            return True
        if self.season != "가을":
            return p.say("으름은 가을에 익는다.") or True
        if not self.eur_open():
            return p.say("으름이 아직 단단하다. 껍질이 쩍 벌어지면 그때 따자.") or True
        if self.eur_picked(r.id):
            return p.say("이 덩굴 으름은 올해 다 땄다.") or True
        if not hasattr(self, "eur_picked_set"):
            self.eur_picked_set = set()
        self.eur_picked_set.add((r.id, self._eur_year()))
        late = self._eur_late()
        n = int(B["eur.left"] if late else B["eur.n"])
        got = p.add(FRUIT, n)
        p.eur_picks = getattr(p, "eur_picks", 0) + 1
        if late:
            p.say(f"벌어진 으름을 새들이 먼저 다 파먹었다. 빈 껍질뿐... 겨우 {got}개. 내년엔 벌어지자마자 오자.", "warn")
        else:
            p.say(f"쩍 벌어진 보랏빛 으름 {got}개! 하얀 속살이 바나나처럼 달다. 까만 씨는 퉤퉤.", "good")
        shared = 0
        for o in self.people.values():
            if o is p or not o.bot or not o.alive or not o.active or o.id not in p.known or not p.has(FRUIT):
                continue
            if dist(o.x, o.y, p.x, p.y) > B["eur.share"]:
                continue
            key = (o.id, self.day_no)
            done = getattr(self, "eur_share_day", set())
            if key in done:
                continue
            done.add(key)
            self.eur_share_day = done
            p.take(FRUIT, 1)
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            shared += 1
            o.say(f"{p.name}, 으름이네! 어릴 적 산에서 따 먹던 맛이야. 고마워.")
        if shared:
            p.eur_shared = getattr(p, "eur_shared", 0) + shared
            p.say(f"곁의 이웃 {shared}명에게 하나씩 나눠 주었다. 씨 뱉기 시합이 붙었다.", "good")
        if p.eur_picks == 1:
            self.chr_add(f"{p.name}이(가) 숲에서 으름을 따 왔다")
        return True

    def _cmd_eur_vine(self, p, msg):
        r = self._eur_tree(p, msg)
        if not r:
            return True
        if self.season == "겨울":
            return p.say("겨울 덩굴은 말라 부러진다. 봄에 끊자.") or True
        if not any(p.has(b) for b in BLADES):
            return p.say("덩굴이 질기다. 돌날이나 돌도끼가 있어야 끊는다.") or True
        if self.eur_cut(r.id):
            return p.say("이 덩굴은 올해 끊었다. 너무 끊으면 열매가 안 열린다.") or True
        if not hasattr(self, "eur_cut_set"):
            self.eur_cut_set = set()
        self.eur_cut_set.add((r.id, self._eur_year()))
        got = p.add(VINE, int(B["eur.vine"]))
        p.eur_vines = getattr(p, "eur_vines", 0) + got
        p.say(f"질긴 으름 덩굴 {got}줄을 끊었다. 끈 대신 묶을 때 쓰자.", "good")
        return True

    def eur_view(self, p):
        """[[id, x, y, 딴 것, 끊은 것]] — 겨울 아닐 때, B["eur.show"]m 안 으름 덩굴."""
        if p.bot or self.season == "겨울":
            return None
        out = []
        for _, r in self.res_near(p.x, p.y, B["eur.show"], "tree", need_amt=False):
            if is_eureum(r):
                out.append([r.id, round(r.x, 1), round(r.y, 1), 1 if self.eur_picked(r.id) else 0, 1 if self.eur_cut(r.id) else 0])
        return out or None
