"""심마니 (백셋째 장 "심마니").

- 사방이 숲인 **깊은 숲**에 아주 드물게 **산삼**(자원 ginseng, GINSENG_ID0)이 난다. 여름엔 빨간 열매가 달려 눈에 띈다.
  캐면(gathering → ginseng_found) "심봤다!" 소리가 곁 사람에게 들린다 (ginseng_found 기록).
- 산삼을 먹으면(items._eat food.ginseng → ginseng_eat) 몸이 다 낫고(체력·기력 가득, 앓던 병도 낫는다)
  뛸 때 기력이 B["ginseng.stamina"]% 덜 닳는 몸이 된다 (stamina_bonus 영영 쌓임, 최대 B["ginseng.max"]%, survival → ginseng_drain).
- 귀한 것이라 이웃에게 주면 고마움이 크다 (social, B["ginseng.trust"]).
- 기록: ginseng_found, ginseng_eaten, ginseng_gifts.
"""
from ..config import B


class GinsengSystem:
    def ginseng_found(self, p, r):
        if r.kind != "ginseng":
            return
        p.ginseng_found = getattr(p, "ginseng_found", 0) + 1
        if not p.bot:
            p.say("심봤다! 다섯 갈래 잎 밑에 사람 꼴을 한 뿌리가 나왔다. 귀한 산삼이다.", "good")
        self.witness(p, lambda o: f"멀리서 '심봤다!' 하는 소리가 들린다. {self.label_for(o, p)}이(가) 산삼을 캤다.", p.x, p.y)

    def ginseng_eat(self, p):
        p.hp = 100.0
        p.stamina = 100.0
        if getattr(p, "ill", ""):
            self.cure(p)
        bonus = getattr(p, "stamina_bonus", 0.0)
        add = min(B["ginseng.stamina"], max(0.0, B["ginseng.max"] - bonus))
        p.stamina_bonus = bonus + add
        p.ginseng_eaten = getattr(p, "ginseng_eaten", 0) + 1
        more = f" 기운이 뿌리 깊이 밴다 (뛰어도 {int(p.stamina_bonus)}% 덜 지친다)." if add else ""
        p.say(f"산삼을 꼭꼭 씹었다. 쌉싸름한 맛 끝에 온몸이 훈훈해지며 상처가 아문다.{more}", "good")

    def ginseng_gift(self, p, o, item):
        if item != "산삼":
            return
        p.ginseng_gifts = getattr(p, "ginseng_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + B["ginseng.trust"]

    def ginseng_drain(self, p):
        return 1.0 - min(B["ginseng.max"], getattr(p, "stamina_bonus", 0.0)) / 100.0
