"""박새 둥지상자 (칠백마흔다섯째 장 "박새").

- 장작 2·끈 1·돌도끼로 "박새 둥지상자"를 짠다 (레시피).
- 걸기 (bks_hang): 나무 곁(B["bks.reach"]m)에서 둥지상자를 나무 줄기에 건다. 한 사람 B["bks.max"]개까지.
  세계 키 "bks_boxes" [{"x","y","o"(건 사람),"d"(건 날),"in"(박새가 든 날, 없으면 0)}].
- 봄이면 빈 상자마다 분마다 B["bks.come"] 확률로 박새 한 쌍이 들어온다 ("쯔쯔삐— 쯔쯔삐—").
  박새가 든 상자는 봄·여름 동안 새끼를 먹이느라 애벌레·진딧물을 잔뜩 잡는다:
  상자 B["bks.r"]m 안의 밭은 진딧물이 꾈 확률이 B["bks.aphid"]배 (mudang aphid_roll → bks_aphid).
- 가을이면 새끼가 둥지를 떠나고, 겨울이 오면 상자는 다시 빈다 (이듬해 봄 또 들어온다).
- 기록: bks_hung, bks_moved_in.
"""
from ..config import B
from ..terrain import dist


class BaksaeSystem:
    COMMANDS = {"bks_hang": ("_cmd_bks_hang", True)}

    def _bks(self):
        b = getattr(self, "bks_boxes", None)
        if not isinstance(b, list):
            b = self.bks_boxes = []
        return b

    def _bks_tree(self, p):
        best = None
        for r in self.res.values():
            if r.kind != "tree":
                continue
            d = dist(r.x, r.y, p.x, p.y)
            if d <= B["bks.reach"] and (best is None or d < best[0]):
                best = (d, r)
        return best[1] if best else None

    def _cmd_bks_hang(self, p, msg):
        if not p.has("박새 둥지상자"):
            return p.say("걸 둥지상자가 없다. 장작과 끈으로 짜자.") or True
        tr = self._bks_tree(p)
        if tr is None:
            return p.say("둥지상자는 나무 줄기에 걸어야 한다. 나무 곁으로 가자.") or True
        boxes = self._bks()
        if any(dist(b["x"], b["y"], tr.x, tr.y) < 1.0 for b in boxes):
            return p.say("이 나무엔 벌써 둥지상자가 걸려 있다.") or True
        if sum(1 for b in boxes if b.get("o") == p.id) >= int(B["bks.max"]):
            return p.say(f"둥지상자는 {int(B['bks.max'])}개면 넉넉하다. 박새도 제 땅이 있어 너무 붙여 걸면 다툰다.") or True
        p.take("박새 둥지상자")
        boxes.append({"x": round(tr.x, 2), "y": round(tr.y, 2), "o": p.id, "d": self.day_no, "in": 0})
        p.bks_hung = getattr(p, "bks_hung", 0) + 1
        when = "곧" if self.season == "봄" else "봄이 오면"
        p.say(f"나무 줄기에 둥지상자를 끈으로 단단히 매달았다. 동전만 한 구멍이 동쪽을 본다. {when} 박새가 들어와 살면 둘레 밭의 벌레를 잡아 준다.", "good")
        return True

    def _step_baksae(self, dt):
        self._bks_acc = getattr(self, "_bks_acc", 0.0) + dt
        if self._bks_acc < 5.0:
            return
        step, self._bks_acc = self._bks_acc, 0.0
        boxes = getattr(self, "bks_boxes", None)
        if not boxes:
            return
        if self.season == "겨울":
            for b in boxes:
                b["in"] = 0
            return
        if self.season != "봄":
            return
        for b in boxes:
            if b.get("in"):
                continue
            if self.rng.random() < B["bks.come"] * step / 60.0:
                b["in"] = self.day_no
                o = self.people.get(b.get("o"))
                if o:
                    o.bks_moved_in = getattr(o, "bks_moved_in", 0) + 1
                    if o.active and not o.bot:
                        o.out.append({"k": "good", "m": "쯔쯔삐— 쯔쯔삐—! 넥타이 맨 듯 까만 줄무늬 박새 한 쌍이 둥지상자 구멍을 들락날락한다. 이끼를 물어 나른다. 올해 둘레 밭 벌레 걱정은 덜겠다."})
                    if o.bks_moved_in == 1:
                        self.chr_add(f"{o.name}이(가) 건 둥지상자에 박새 한 쌍이 들어왔다")

    def _bks_live(self, b):
        return bool(b.get("in")) and self.season in ("봄", "여름")

    def bks_aphid(self, s):
        """mudang: 박새가 사는 상자 곁 밭은 진딧물이 덜 꾄다."""
        for b in getattr(self, "bks_boxes", None) or ():
            if self._bks_live(b) and dist(b["x"], b["y"], s.x, s.y) <= B["bks.r"]:
                return B["bks.aphid"]
        return 1.0

    def bks_view(self, p):
        """[[x, y, 박새 사나, 내 것]…(60m 안), 곁 나무 있나(상자 들었을 때)] 또는 None."""
        if p.bot:
            return None
        out = [[b["x"], b["y"], 1 if self._bks_live(b) else 0, 1 if b.get("o") == p.id else 0]
               for b in getattr(self, "bks_boxes", None) or () if dist(b["x"], b["y"], p.x, p.y) <= 60]
        hold = p.has("박새 둥지상자")
        if not out and not hold:
            return None
        return [out, 1 if hold and self._bks_tree(p) is not None else 0]
