"""외양간 (칠백여든다섯째 장 "외양간").

- 외양간(레시피, 장작 6 + 나뭇가지 4 + 마른풀 4, 돌도끼, 송아지를 들이고 나서; Struct "외양간", place "barn"):
  집 곁에 기둥을 세우고 이엉을 얹은 소 집. 구유에 여물을 담고 바닥엔 짚을 깐다. 내 소(송아지)가 그 안에 산다 (그림).
- 외양간이 있으면
  · 구유에 여물(cow_feed, 외양간 곁 B["barn.reach"]m): 마른풀이 B["barn.feed"]개면 된다 (흘리지 않는다).
  · 소똥이 가방 대신 외양간에 쌓인다 (짐 "거름", 최대 B["barn.max"]) — 치우기(barn_take{id}).
  · 겨울에도 소가 따뜻하다. **외양간 없이 겨울을 나면** 소가 덜덜 떨어 소똥이 안 나오고 송아지가 안 자란다.
- 기록: barn_built(crafting), barn_takes, barn_cold(겨울 떤 날).
"""
from ..config import B
from ..terrain import dist

BARN = "외양간"


class OeyangganSystem:
    COMMANDS = {"barn_take": ("_cmd_barn_take", True)}

    def barn_of(self, p):
        for s in self.structs.values():
            if s.kind == BARN and s.owner == p.id:
                return s
        return None

    def barn_built(self, p, name):
        if name != BARN:
            return
        p.barn_built = getattr(p, "barn_built", 0) + 1
        s = self.barn_of(p)
        if s is not None:
            self.barn_mark(p, s)
        if p.barn_built <= 1:
            p.say("기둥을 세우고 이엉을 얹어 외양간을 지었다. 구유에 여물을 담고 짚을 깔아 주니 소가 음매— 하고 들어간다.", "good")

    def barn_mark(self, p, s=None):
        """외양간 그림에 소가 보이게 (짐 "소" = 0 없음, 1 송아지, 2 소)."""
        s = s or self.barn_of(p)
        if s is None:
            return
        k = self.cow_of(p)
        if s.inv.get("소", 0) != k:
            s.inv["소"] = k
            self.structs_changed = True

    def barn_feed_need(self, p):
        """cow_feed: 외양간 곁이면 여물이 덜 든다."""
        s = self.barn_of(p)
        if s is not None and dist(s.x, s.y, p.x, p.y) <= B["barn.reach"]:
            return int(B["barn.feed"])
        return int(B["cow.feed"])

    def barn_cold(self, p):
        """cow_dung: 겨울인데 외양간이 없으면 True (떨고 있다)."""
        if self.season != "겨울" or self.barn_of(p) is not None:
            return False
        p.barn_cold = getattr(p, "barn_cold", 0) + 1
        return True

    def barn_dung(self, p, n):
        """cow_dung: 외양간이 있으면 거기 쌓는다. 쌓았으면 True."""
        s = self.barn_of(p)
        if s is None:
            return False
        s.inv["거름"] = min(int(B["barn.max"]), s.inv.get("거름", 0) + n)
        self.structs_changed = True
        return True

    def _cmd_barn_take(self, p, msg):
        s = self.structs.get(msg.get("id")) or self.barn_of(p)
        if not s or s.kind != BARN or dist(s.x, s.y, p.x, p.y) > B["barn.reach"]:
            return p.say("외양간 곁에서 치운다.") or True
        n = s.inv.get("거름", 0)
        if n <= 0:
            return p.say("외양간 바닥이 깨끗하다.") or True
        got = p.add("거름", n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.") or True
        s.inv["거름"] = n - got
        self.structs_changed = True
        p.barn_takes = getattr(p, "barn_takes", 0) + 1
        p.out.append({"k": "got", "m": f"+거름 {got}", "item": "거름"})
        p.say(f"쇠스랑으로 외양간 바닥을 쳐내고 새 짚을 깔았다. 잘 삭은 소똥 거름 {got}개. 밭에 뿌리면 땅심이 오른다.", "good")
        return True

    def barn_view(self, p):
        """[외양간 id, 쌓인 거름, 곁인가] 또는 None."""
        if p.bot:
            return None
        s = self.barn_of(p)
        if s is None:
            return None
        return [s.id, s.inv.get("거름", 0), 1 if dist(s.x, s.y, p.x, p.y) <= B["barn.reach"] else 0]
