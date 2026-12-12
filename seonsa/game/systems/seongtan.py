"""성탄절 (사백마흔여덟째 장 "성탄절").

- 겨울에 소나무를 꾸민다(xmas_deco{id}): 곁(B["xmas.reach"]m) 소나무에 한지 1로 고리 사슬과 별을 단다 (w.xmas_trees{나무 id: {owner, x, y, lit}}).
  밀초가 있으면 하나 더 써서 촛불을 단다 (밤에 반짝인다, lit). 회사 로비의 그 크리스마스트리.
- 겨울 B["xmas.day"]째 날이 **성탄절**(is_xmas, wx.xmas). 그날 동틀 녘, 꾸민 나무 B["xmas.r"]m 안에서 밤을 난 사람 머리맡엔
  **선물 꾸러미**가 놓인다 (xmas_gifts). 풀어 보면(items._use) 조가비·초코바·엿·털신·밀초 중 하나.
- 성탄 전날 밤과 성탄절 밤, 불 켠 트리 곁에 둘 이상 모이면 캐럴을 부른다: 모두 기쁘다 (xmas_carols, 밤에 한 번).
- 봄이 오면 장식은 걷는다 (w.xmas_trees 비움).
- 기록: xmas_decos, xmas_gifts, xmas_carols.
"""
from ..config import B
from ..terrain import dist
from .solbang import is_pine

PAPER, CANDLE, GIFT = "한지", "밀초", "선물 꾸러미"
GIFTS = (("조가비", 5), ("초코바", 1), ("엿", 2), ("털신", 1), ("밀초", 2))


class SeongtanSystem:
    COMMANDS = {"xmas_deco": ("_cmd_xmas_deco", True)}

    def _xt(self):
        t = getattr(self, "xmas_trees", None)
        if t is None:
            t = self.xmas_trees = {}
        return t

    def is_xmas(self):
        return self.season == "겨울" and self.season_day()[0] == int(B["xmas.day"])

    def is_xmas_eve(self):
        return self.season == "겨울" and self.season_day()[0] == int(B["xmas.day"]) - 1

    def xmas_view(self):
        return [[int(k), v["x"], v["y"], 1 if v.get("lit") else 0] for k, v in self._xt().items()]

    def _cmd_xmas_deco(self, p, msg):
        if self.season != "겨울":
            return p.say("트리는 겨울에 꾸민다.")
        if not p.has(PAPER) and not p.has(CANDLE):
            return p.say("한지가 있어야 고리 사슬과 별을 오린다.")
        tree = None
        rid = msg.get("id")
        r0 = self.res.get(rid) if rid is not None else None
        if r0 is not None and is_pine(r0) and dist(r0.x, r0.y, p.x, p.y) <= B["xmas.reach"]:
            tree = r0
        if tree is None:
            bd = B["xmas.reach"]
            for r in self.res.values():
                if is_pine(r):
                    d = dist(r.x, r.y, p.x, p.y)
                    if d <= bd:
                        tree, bd = r, d
        if tree is None:
            return p.say("곁에 소나무가 없다. 소나무 곁으로 가자.")
        cur = self._xt().get(str(tree.id))
        if cur and (cur.get("lit") or not p.has(CANDLE)):
            return p.say("이미 곱게 꾸민 나무다.")
        if cur is None:
            if not p.has(PAPER):
                return p.say("한지가 있어야 고리 사슬과 별을 오린다.")
            p.take(PAPER)
            cur = self._xt()[str(tree.id)] = {"owner": p.id, "x": round(tree.x, 1), "y": round(tree.y, 1), "lit": False}
        lit = False
        if p.has(CANDLE):
            p.take(CANDLE)
            cur["lit"] = lit = True
        p.xmas_decos = getattr(p, "xmas_decos", 0) + 1
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 소나무에 종이 사슬과 별을 달았다. 성탄 트리다!", p.x, p.y)
        p.say("한지를 오려 고리 사슬을 엮고 꼭대기에 별을 달았다." + (" 밀초도 켜 달았다. 밤이면 반짝이겠다." if lit else "") + " 회사 로비의 그 크리스마스트리 같다.", "good")
        return True

    def gift_open(self, p):
        """items._use: 선물 꾸러미."""
        if not p.has(GIFT):
            return
        p.take(GIFT)
        item, n = GIFTS[self.rng.randrange(len(GIFTS))]
        p.inv[item] = p.inv.get(item, 0) + n
        p.joy = max(getattr(p, "joy", 0.0), B["xmas.joy"])
        p.say(f"꾸러미를 풀었더니 {item}{' ' + str(n) + '개' if n > 1 else ''}! 누가 두고 갔을까. 메리 크리스마스!", "good")
        return True

    def _step_seongtan(self, dt):
        self._xmas_acc = getattr(self, "_xmas_acc", 0.0) + dt
        if self._xmas_acc < 2.0:
            return
        self._xmas_acc = 0.0
        xt = self._xt()
        if self.season == "봄" and xt:
            xt.clear()
            return
        if not xt:
            return
        if self.is_xmas() and not self.was_night and getattr(self, "_xmas_gift_day", -1) != self.day_no:
            self._xmas_gift_day = self.day_no
            for p in self.people.values():
                if p.bot or not p.alive or not p.present:
                    continue
                if any(dist(v["x"], v["y"], p.x, p.y) <= B["xmas.r"] for v in xt.values()) and getattr(p, "_xmas_gift_year", -1) != self.seol_year():
                    p._xmas_gift_year = self.seol_year()
                    p.inv[GIFT] = p.inv.get(GIFT, 0) + 1
                    p.xmas_gifts = getattr(p, "xmas_gifts", 0) + 1
                    p.say("성탄절 아침! 트리 밑에 빨간 끈으로 묶은 선물 꾸러미가 놓여 있다. 풀어 보자!", "legend")
        if not (self.was_night and (self.is_xmas() or self.is_xmas_eve())):
            return
        for v in xt.values():
            if not v.get("lit"):
                continue
            near = [o for o in self.people.values() if o.alive and o.present and not o.downed and dist(o.x, o.y, v["x"], v["y"]) <= B["xmas.r"]]
            if len(near) < 2:
                continue
            for o in near:
                if getattr(o, "_xmas_carol_night", None) == self.night_index:
                    continue
                o._xmas_carol_night = self.night_index
                o.joy = max(getattr(o, "joy", 0.0), B["xmas.joy"])
                for q in near:
                    if q is not o:
                        o.known.add(q.id)
                if not o.bot:
                    o.xmas_carols = getattr(o, "xmas_carols", 0) + 1
                    o.say(f"♪ 고요한 밤 거룩한 밤~ 촛불 트리 곁에 {len(near)}명이 모여 캐럴을 불렀다.", "good")
