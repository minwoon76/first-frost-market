"""빙어 (이백예순여덟째 장 "빙어").

- 겨울 언 강 얼음 구멍 낚시에서 물고기가 안 물면, B["bing.bite"] 확률로 은빛 **빙어** 떼가 물려 올라온다
  (fishing._finish_fish → bingeo_fish, 한 번에 B["bing.min"]~B["bing.max"]마리, 물고기 수는 줄지 않는다).
- 곁(B["bing.crowd_r"]m)에서 함께 얼음낚시하는 사람이 있으면 사람마다 ×(1+B["bing.crowd"]) (많아야 ×B["bing.crowd_max"]):
  얼음판에 둘러앉아야 빙어가 잘 문다 (bing_crowd).
- 빙어는 날로도 먹는다(food "bingeo": 살아 팔딱이는 걸 후루룩). **빙어구이**(빙어 3·나뭇가지, 불): 꼬치에 꿰어 구우면
  든든하고(food "bingeo_gui") 몸이 녹는다 (체온 B["bing.warm"]).
- 기록: bing_caught, bing_crowd, bing_eaten, bing_gui.
"""
from ..config import B
from ..terrain import dist

FISH = "빙어"


class BingeoSystem:
    COMMANDS = {}

    def bing_crowd_n(self, p):
        return sum(1 for o in self.people.values() if o is not p and o.active and o.action and o.action.get("kind") == "fish"
                   and dist(o.x, o.y, p.x, p.y) <= B["bing.crowd_r"])

    def bingeo_fish(self, p):
        """얼음낚시 입질이 없을 때 부른다. 빙어를 낚았으면 True."""
        if not self.river_frozen:
            return False
        n_crowd = self.bing_crowd_n(p)
        k = min(B["bing.crowd_max"], 1.0 + B["bing.crowd"] * n_crowd)
        if self.rng.random() >= B["bing.bite"] * k:
            return False
        lo, hi = int(B["bing.min"]), max(int(B["bing.min"]), int(B["bing.max"]))
        n = lo + int(self.rng.random() * (hi - lo + 1))
        got = p.add(FISH, n)
        if got <= 0:
            p.say("빙어 떼가 물었지만 가방이 꽉 찼다. 놓아주었다.", "warn")
            return True
        p.bing_caught = getattr(p, "bing_caught", 0) + got
        if n_crowd:
            p.bing_crowd = getattr(p, "bing_crowd", 0) + 1
        p.out.append({"k": "got", "m": f"+빙어 {got}", "item": FISH})
        tail = f" 곁에서 {n_crowd}명이 함께 낚으니 떼가 몰려든다." if n_crowd else ""
        p.say(f"낚싯줄에 은빛 빙어가 {got}마리 줄줄이! 얼음 위에서 파닥파닥.{tail}", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 얼음 구멍에서 빙어를 낚았다.", p.x, p.y)
        return True

    def bingeo_eat(self, p):
        p.bing_eaten = getattr(p, "bing_eaten", 0) + 1
        p.say("살아 팔딱이는 빙어를 통째로 후루룩. 차갑고 고소하다!", "good")

    def bingeo_gui_eat(self, p):
        p.bing_gui = getattr(p, "bing_gui", 0) + 1
        p.warmth = min(100.0, p.warmth + B["bing.warm"])
        p.say("꼬치에 꿰어 노릇노릇 구운 빙어. 바삭하고 뜨끈하다. 언 손이 녹는다.", "good")
        p.joy = max(getattr(p, "joy", 0.0), B["bing.joy"])
