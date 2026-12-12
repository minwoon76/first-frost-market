"""현미경 (삼백예순여섯째 장 "현미경").

- 발명(invent): 현미경(유리 2 + 쇠 1 + 구리 1 + 장작 1, 돌도끼; 손에 드는 물건):
  쇠 대롱 위아래에 유리알 둘, 구리 나사로 초점을 맞춘다. 중학교 과학실 그 현미경.
- 들여다보기(items._use "현미경"): 밝은 데서(낮이거나 B["germ.light"]m 안에 타는 불) 강물 한 방울을 본다.
  처음 보면 "작은 벌레(세균)"를 안다 (p.germ_known). 안 뒤로는
  - 날것·상한 것을 먹어도 배탈이 B["germ.sick"]배로만 난다 (items._eat: 손을 씻고 익혀 먹는 버릇),
  - 돌림병도 B["germ.plague"]배로만 옮는다 (plague).
  가방에 날것이 있으면 그것도 들여다보고 탈 날 몫을 알려 준다.
- 보여 주기: 들여다볼 때 B["germ.show"]m 안 사람도 함께 보고 세균을 알게 된다 (germ_shown). 지식은 나눌수록 마을이 산다.
- 기록: germ_known, germ_looks, germ_shown, germ_saves.
"""
from ..config import B, ITEMS
from ..terrain import dist

SCOPE = "현미경"


class HyeonmiSystem:
    COMMANDS = {}

    def germ_sick(self, p):
        return B["germ.sick"] if getattr(p, "germ_known", False) else 1.0

    def germ_plague(self, p):
        return B["germ.plague"] if getattr(p, "germ_known", False) else 1.0

    def germ_saved(self, p):
        p.germ_saves = getattr(p, "germ_saves", 0) + 1
        if p.germ_saves <= 1 and not p.bot:
            p.say("현미경에서 본 그 꿈틀대는 것들이 떠올라 한 번 더 익혀 먹었다. 탈이 안 났다.", "good")

    def _germ_light(self, p):
        if self.dark < 0.5:
            return True
        return any(f.lit and f.fuel > 0 and dist(f.x, f.y, p.x, p.y) <= B["germ.light"] for f in self.fires.values())

    def germ_look(self, p):
        """items._use "현미경\""""
        if not self._germ_light(p):
            return p.say("너무 어둡다. 낮이나 불 곁에서 들여다보자.")
        p.germ_looks = getattr(p, "germ_looks", 0) + 1
        first = not getattr(p, "germ_known", False)
        p.germ_known = True
        raw = next((k for k, v in p.inv.items() if v > 0 and ((ITEMS.get(k) or {}).get("food") or {}).get("sick_chance")), None)
        shown = 0
        for o in self.people.values():
            if o is p or not o.active or o.downed or getattr(o, "germ_known", False):
                continue
            if dist(o.x, o.y, p.x, p.y) <= B["germ.show"]:
                o.germ_known = True
                shown += 1
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 보여 준 현미경 속 물방울에 작은 벌레가 우글거린다. 앞으론 손 씻고 익혀 먹자."})
        p.germ_shown = getattr(p, "germ_shown", 0) + shown
        if first:
            msg = "강물 한 방울에... 작은 것들이 꿈틀꿈틀 헤엄친다! 세균이다. 날것은 익히고 손을 씻자. 배탈도 돌림병도 덜 걸리겠다."
        else:
            msg = "현미경을 들여다봤다. 물방울 속 작은 것들이 여전히 바쁘다."
        if raw:
            ch = ITEMS[raw]["food"]["sick_chance"]
            msg += f" 가방의 {raw}에도 우글우글. 그냥 먹으면 탈 날 몫 {round(ch * 100)}% → 조심하면 {round(ch * self.soap_sick(p) * B['germ.sick'] * 100)}%."
        if shown:
            msg += f" 곁의 {shown}명에게도 보여 주었다."
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 유리알 대롱을 들여다보며 이웃들과 웅성거린다.", p.x, p.y)
        p.say(msg, "good")
        return True
