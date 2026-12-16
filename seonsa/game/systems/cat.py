"""고양이 (백스물한째 장 "고양이").

- 창고에 쥐가 꾀면(쥐가 처음 곡식을 갉으면) 쥐 냄새를 맡은 **들고양이**가 창고 곁에 어슬렁거린다 (self.cats, 저장).
- 고양이 곁(B["cat.reach"]m)에서 물고기·구운 물고기·생고기를 건네면(cat_feed{id}) 마음을 연다 (trust).
  B["cat.tame"]번 받아먹으면 내 고양이가 되어 내 창고 곁에 산다.
- 내 고양이가 창고 B["cat.guard"]m 안에 있으면 쥐가 꾀는 확률이 B["cat.mice"]배. 가끔 잡은 쥐를 문 앞에 물어다 놓는다 (cat_mice).
- 고양이는 낮엔 창고 둘레를 어슬렁, 밤엔 창고 곁에 몸을 말고 잔다. 쥐를 잡아먹고 사니 따로 먹이지 않아도 된다.
- 기록: cats_tamed, cat_feeds, cat_mice.
"""
import math

from ..config import B
from ..terrain import dist

CAT_FOODS = ("물고기", "구운 물고기", "생고기")


class CatSystem:
    COMMANDS = {
        "cat_feed": ("_cmd_cat_feed", True),
    }

    def init_cat(self):
        self.cats = getattr(self, "cats", {}) or {}
        self._cat_acc = 0.0

    def cat_view(self):
        return [[cid, round(c["x"], 1), round(c["y"], 1), c.get("owner"), c.get("trust", 0), 1 if self.dark > 0.5 else 0]
                for cid, c in self.cats.items()]

    def cat_spawn(self, s):
        """창고 s 곁에 들고양이 (이미 곁에 고양이가 있으면 안 부른다)"""
        if any(dist(c["x"], c["y"], s.x, s.y) < 60 for c in self.cats.values()):
            return None
        cid = self.nid()
        a = self.rng.random() * math.tau
        self.cats[cid] = {"x": s.x + math.cos(a) * 6, "y": s.y + math.sin(a) * 6, "home": s.id, "owner": None, "trust": 0, "tx": None, "ty": None}
        o = self.people.get(s.owner)
        if o and o.active:
            o.out.append({"k": "info", "m": "창고 곁에 얼룩 들고양이가 어슬렁거린다. 쥐 냄새를 맡고 왔나 보다. 물고기를 주면 마음을 열지도."})
        return cid

    def cat_guarding(self, s):
        return any(c.get("owner") is not None and c.get("owner") == s.owner and dist(c["x"], c["y"], s.x, s.y) <= B["cat.guard"]
                   for c in self.cats.values())

    def cat_mice(self, s):
        """쥐가 꾈 확률에 곱하는 몫"""
        return B["cat.mice"] if self.cat_guarding(s) else 1.0

    def cat_mice_lost(self, s):
        """쥐가 곡식을 갉았을 때: 고양이가 없으면 들고양이가 온다"""
        if self.day_no >= B["mice.from_day"]:
            self.cat_spawn(s)

    def _cmd_cat_feed(self, p, msg):
        c = self.cats.get(msg.get("id"))
        if not c or dist(c["x"], c["y"], p.x, p.y) > B["cat.reach"]:
            return p.say("고양이 곁에 가야 한다. 살금살금.")
        food = next((f for f in CAT_FOODS if p.inv.get(f)), None)
        if not food:
            return p.say("고양이는 물고기나 고기를 좋아한다.")
        if c.get("owner") not in (None, p.id):
            return p.say("남의 고양이다. 쓰다듬기만 하자.")
        p.take(food, 1)
        p.cat_feeds = getattr(p, "cat_feeds", 0) + 1
        if c.get("owner") == p.id:
            return p.say(f"고양이가 {food}을(를) 받아먹고 다리에 몸을 비빈다. 그르릉...", "good")
        c["trust"] = c.get("trust", 0) + 1
        if c["trust"] >= B["cat.tame"]:
            c["owner"] = p.id
            store = next((s for s in self.structs.values() if s.kind == "창고" and s.owner == p.id), None)
            if store:
                c["home"] = store.id
            p.cats_tamed = getattr(p, "cats_tamed", 0) + 1
            return p.say("고양이가 그르릉거리며 내 손에 머리를 비빈다. 이제 우리 집 고양이다! 창고의 쥐를 잡아 줄 거다.", "good")
        left = B["cat.tame"] - c["trust"]
        return p.say(f"고양이가 {food}을(를) 물고 저만치 가서 먹는다. 아직 경계한다 (앞으로 {int(left)}번 더).", "info")

    def _step_cat(self, dt):
        if not self.cats:
            return
        self._cat_acc += dt
        if self._cat_acc < 0.5:
            return
        step, self._cat_acc = self._cat_acc, 0.0
        night = self.dark > 0.5
        for cid, c in list(self.cats.items()):
            home = self.structs.get(c.get("home"))
            if not home:
                del self.cats[cid]
                continue
            if night:   # 밤엔 창고 곁에 몸을 말고 잔다
                c["tx"], c["ty"] = home.x + 1.2, home.y + 0.8
            elif c.get("tx") is None or dist(c["x"], c["y"], c["tx"], c["ty"]) < 0.5 or self.rng.random() < 0.02:
                a, r = self.rng.random() * math.tau, 2 + self.rng.random() * (B["cat.guard"] - 2)
                c["tx"], c["ty"] = home.x + math.cos(a) * r, home.y + math.sin(a) * r
            d = dist(c["x"], c["y"], c["tx"], c["ty"])
            if d > 0.1:
                mv = min(d, B["cat.speed"] * step)
                c["x"] += (c["tx"] - c["x"]) / d * mv
                c["y"] += (c["ty"] - c["y"]) / d * mv
            if c.get("owner") is not None and not night and self.rng.random() < B["cat.catch"] * step:
                o = self.people.get(c["owner"])
                if o and home.owner == o.id:
                    o.cat_mice = getattr(o, "cat_mice", 0) + 1
                    if o.active and o.cat_mice <= 3:
                        o.out.append({"k": "good", "m": "고양이가 잡은 쥐를 창고 문 앞에 물어다 놓았다. 자랑스러운 얼굴이다."})
