"""방물장수 (팔백마흔넷째 장 "방물장수").

- B["bmj.every"]일마다(day_no % every == 1) 낮에 보따리를 인 **방물장수** 할멈이 집집을 돈다:
  사람의 집 곁(없으면 사람 곁)에 와서 "방물 사려어~" (w.bmj, 저장 안 함). 해 질 녘이면 떠난다.
- 방물 사기(bmj_buy{item}, 조가비): 노리개·분·청실홍실.
  · 노리개: 이웃에게 건네면(social._give → bmj_gift) 그 주민이 나를 B["bmj.trust"]번 더 고마워하고 크게 기뻐한다.
  · 분: 바르면(items._use) B["bmj.pretty"]초 동안 얼굴이 뽀얗다 — 곁 이웃이 한 번 알아보고 칭찬, 둘 다 기쁘다.
  · 청실홍실: 혼례(wedding.py) 청혼 끈. 실·쪽물·열매물을 다 모으기 번거로우면 여기서.
- 중매 귀띔(bmj_ask, 방문마다 한 번, 공짜): 방물장수는 이 집 저 집 다니며 듣는 게 많다 —
  짝 없는 주민 가운데 나를 가장 좋게 보는 이를 알려 주고, 혼례까지 정이 얼마나 남았는지 말해 준다.
- 기록: bmj_bought, bmj_asks, bmj_gifts, bmj_praised.
"""
from ..config import B, ITEMS
from ..terrain import dist
from .village import struct_role

MONEY = "조가비"
WARES = ("노리개", "분", "청실홍실")


class BangmulSystem:
    COMMANDS = {"bmj_buy": ("_cmd_bmj_buy", True), "bmj_ask": ("_cmd_bmj_ask", True)}

    def bmj_day(self):
        return self.day_no % max(1, int(B["bmj.every"])) == 1 and self.dark < 0.4

    def bmj_price(self, item):
        return max(1, int(round((ITEMS.get(item) or {}).get("value", 5) * B["bmj.markup"])))

    def _bmj_here(self, p):
        g = getattr(self, "bmj", None)
        return g if g and g["day"] == self.day_no and self.bmj_day() and dist(g["x"], g["y"], p.x, p.y) <= B["bmj.r"] else None

    def _cmd_bmj_buy(self, p, msg):
        g = self._bmj_here(p)
        if not g:
            return p.say("방물장수 곁에서 산다.") or True
        item = msg.get("item")
        if item not in WARES:
            return p.say("\"그런 건 없수.\"") or True
        price = self.bmj_price(item)
        if p.inv.get(MONEY, 0) < price:
            return p.say(f"조가비가 모자란다 ({item} 조가비 {price}).") or True
        if not p.add(item, 1):
            return p.say("가방이 꽉 찼다.") or True
        p.take(MONEY, price)
        p.bmj_bought = getattr(p, "bmj_bought", 0) + 1
        p.say(f"방물장수 보따리에서 {item}을(를) 골랐다 (조가비 {price}). \"아이고 고르는 눈이 있네!\"", "good")
        return True

    def _cmd_bmj_ask(self, p, msg):
        g = self._bmj_here(p)
        if not g:
            return p.say("방물장수 곁에서 묻자.") or True
        if p.id in g["asked"]:
            return p.say("\"아까 다 일러 줬잖수, 호호.\"") or True
        g["asked"].append(p.id)
        p.bmj_asks = getattr(p, "bmj_asks", 0) + 1
        if getattr(p, "spouse", None):
            sp = self.people.get(p.spouse)
            nm = self.label_for(p, sp) if sp else "짝"
            p.say(f"방물장수가 웃는다. \"짝 있는 사람이 뭘 물어! {nm}이(가) 이웃들한테 그렇게 자랑을 한다우. 분이라도 하나 사다 줘.\"", "info")
            return True
        best = None
        for o in self.people.values():
            if not o.bot or not o.alive or getattr(o, "spouse", None) or getattr(o.bot, "role", "") == "thief":
                continue
            h = o.bot.helped.get(p.id, 0)
            if best is None or h > best[0]:
                best = (h, o)
        if not best:
            p.say("방물장수가 고개를 젓는다. \"이 마을엔 짝 없는 이가 없구려.\"", "info")
            return True
        h, o = best
        need = int(B["wed.trust"]) - h
        nm = self.label_for(p, o)
        if h <= 0:
            p.say(f"방물장수가 소곤댄다. \"아직은 누가 눈여겨본다는 말은 못 들었수. {nm}이(가) 사람 좋더구먼, 뭐라도 좀 거들어 줘 봐.\"", "info")
        elif need > 0:
            p.say(f"방물장수가 소곤댄다. \"{nm}이(가) 댁 얘기를 할 때마다 볼이 빨개지더라우. 정을 {need}번만 더 쌓으면 청실홍실 내밀어도 되겠수. 노리개 하나 건네 보든지!\"", "good")
        else:
            p.say(f"방물장수가 소곤댄다. \"{nm}이(가) 댁만 기다린다우! 청실홍실 들고 가서 청혼해 봐요, 호호.\"", "good")
        return True

    def bmj_gift(self, p, o, item):
        """social._give 끝에서: 노리개."""
        if item != "노리개" or o is p:
            return
        p.bmj_gifts = getattr(p, "bmj_gifts", 0) + 1
        o.joy = max(getattr(o, "joy", 0.0), B["bmj.joy"])
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["bmj.trust"])
            p.say(f"{self.label_for(p, o)}이(가) 노리개를 받아 저고리 고름에 달아 보며 수줍게 웃는다.", "good")
        else:
            o.say(f"{self.label_for(o, p)}이(가) 노리개를 건넸다. 오색 술이 달랑달랑.", "good")

    def bmj_use(self, p, item):
        """items._use: 분 바르기."""
        if item != "분":
            return False
        p.take("분", 1)
        p.bmj_pretty = self.t + B["bmj.pretty"]
        p.bmj_seen = 0
        p.joy = max(getattr(p, "joy", 0.0), B["bmj.joy"] * 0.5)
        p.say("분첩으로 얼굴을 톡톡 두드렸다. 뽀얗게 피어난 얼굴이 물그릇에 비친다. 출근 전 화장하던 아침이 생각난다.", "good")
        return True

    def _step_bangmul(self, dt):
        self._bmj_acc = getattr(self, "_bmj_acc", 0.0) + dt
        if self._bmj_acc < 3.0:
            return
        self._bmj_acc = 0.0
        for p in self.people.values():   # 분 바른 얼굴을 이웃이 알아본다
            if p.bot or not p.alive or getattr(p, "bmj_pretty", 0.0) <= self.t or getattr(p, "bmj_seen", 0):
                continue
            for o in self.people.values():
                if o.bot and o.alive and not o.downed and dist(o.x, o.y, p.x, p.y) <= B["bmj.see_r"]:
                    p.bmj_seen = 1
                    p.bmj_praised = getattr(p, "bmj_praised", 0) + 1
                    o.joy = max(getattr(o, "joy", 0.0), B["bmj.joy"] * 0.5)
                    p.say(f"{self.label_for(p, o)}: \"어머, 오늘 얼굴이 뽀얗네! 어디 좋은 데 가나?\" 괜히 어깨가 으쓱하다.", "good")
                    break
        g = getattr(self, "bmj", None)
        if not self.bmj_day():
            self.bmj = None
            return
        if g and g["day"] == self.day_no:
            return
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "waiting_train", False):
                continue
            home = None
            for s in self.structs.values():
                if s.owner == p.id and struct_role(s.kind) == "shelter" and dist(s.x, s.y, p.x, p.y) <= 150:
                    home = s
                    break
            x, y = (home.x + 2.5, home.y + 3.0) if home else (p.x + 3.0, p.y - 1.5)
            self.bmj = {"x": x, "y": y, "day": self.day_no, "asked": []}
            p.say("\"방물 사려어~ 노리개 분 청실홍실 사려어~\" 보따리를 인 방물장수 할멈이 " + ("집 앞에 왔다." if home else "곁으로 다가온다."), "info")
            return

    def bmj_view(self, p):
        """[x, y, 곁인가, [[물건, 값]…], 중매 물었나]"""
        if p is None or p.bot:
            return None
        g = getattr(self, "bmj", None)
        if not g or g["day"] != self.day_no or not self.bmj_day() or dist(g["x"], g["y"], p.x, p.y) > 300:
            return None
        return [round(g["x"], 1), round(g["y"], 1), 1 if dist(g["x"], g["y"], p.x, p.y) <= B["bmj.r"] else 0,
                [[k, self.bmj_price(k)] for k in WARES], 1 if p.id in g["asked"] else 0]
