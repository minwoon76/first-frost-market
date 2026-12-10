"""단풍 (백여든다섯째 장 "단풍").

- 가을이면 활엽수(소나무 빼고)가 붉고 노랗게 물든다 (그림 treeSprite 가을판, 잎이 팔랑팔랑 진다).
- 가을에 활엽수에서 가지를 줍다 보면 B["danpung.leaf"] 확률로 **낙엽**(2)을 긁어모은다 (danpung_find).
  낙엽은 불쏘시개(마른풀 대신, solbang.pine_tinder)이고 두엄 더미에 넣으면 거름이 된다 (compost STUFF).
- **단풍 구경**(danpung_view): 가을 낮, 지붕 밖에서 B["danpung.r"]m 안에 물든 나무가 B["danpung.trees"]그루 넘으면
  하루 한 번 크게 기쁘다. 곁(B["danpung.r"]m)에 이웃이 있으면 함께 단풍놀이: 모두 기쁘고, 이웃 마음도 조금 다가온다.
- 기록: leaves_found, danpung_views, danpung_with, danpung_day.
"""
from ..config import B
from ..terrain import dist
from .solbang import is_pine

LEAF = "낙엽"


class DanpungSystem:
    COMMANDS = {
        "danpung_view": ("_cmd_danpung_view", True),
    }

    def danpung_find(self, p, r):
        if p.bot or r.kind != "tree" or self.season != "가을" or is_pine(r) or self.rng.random() >= B["danpung.leaf"]:
            return False
        if p.add(LEAF, 2) <= 0:
            return False
        p.leaves_found = getattr(p, "leaves_found", 0) + 1
        p.out.append({"k": "got", "m": "+낙엽 2", "item": LEAF})
        if p.leaves_found <= 2:
            p.say("바스락바스락, 마른 낙엽을 한 아름 긁어모았다. 불쏘시개로 쓰고, 두엄에 넣으면 거름이 된다.", "good")
        return True

    def danpung_trees(self, x, y):
        return sum(1 for _, r in self.res_near(x, y, B["danpung.r"], "tree", need_amt=False) if not is_pine(r))

    def _cmd_danpung_view(self, p, msg):
        if self.season != "가을":
            return p.say("단풍은 가을에 든다.")
        if self.dark >= 0.3:
            return p.say("어두워서 단풍 빛깔이 안 보인다. 낮에 보자.")
        if self.in_shelter(p.x, p.y):
            return p.say("지붕 밑을 나와 숲 곁에서 보자.")
        if getattr(p, "danpung_day", None) == self.day_no:
            return p.say("오늘 단풍 구경은 실컷 했다.")
        if self.danpung_trees(p.x, p.y) < B["danpung.trees"]:
            return p.say("물든 나무가 몇 그루 없다. 숲이 우거진 데로 가 보자.")
        p.danpung_day = self.day_no
        p.danpung_views = getattr(p, "danpung_views", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), 110.0)
        friends = [o for o in self.people.values() if o is not p and o.alive and o.present and dist(o.x, o.y, p.x, p.y) <= B["danpung.r"]]
        for o in friends:
            o.joy = max(getattr(o, "joy", 0.0), 80.0)
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            elif getattr(o, "danpung_day", None) != self.day_no:
                o.say(f"{self.label_for(o, p)}와(과) 나란히 붉게 물든 숲을 봤다.", "good")
        if friends:
            p.danpung_with = getattr(p, "danpung_with", 0) + 1
            p.say("이웃과 나란히 서서 불타는 듯한 단풍을 봤다. 회사 다닐 땐 단풍 구경 한 번 못 갔는데.", "good")
        else:
            p.say("붉고 노랗게 물든 숲. 바람에 잎이 팔랑팔랑 진다. 가슴이 탁 트인다.", "good")
        return True
