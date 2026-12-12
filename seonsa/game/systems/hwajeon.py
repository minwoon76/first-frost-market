"""진달래 화전 (백일흔일곱째 장 "화전").

- 덤불 셋 중 하나는 진달래 덤불이다 (그림과 같은 해시: is_jindal). 봄에 그 덤불에서 열매를 딸 때 B["hwajeon.find"] 확률로
  진달래꽃(2)을 딴다. 그런데 닮은 **철쭉**이 섞여 있어 B["hwajeon.cheol"] 확률로 철쭉(1)을 딴다.
  철쭉을 한 번 먹고 탈이 나 보면(cheol_known) 그다음부터는 가려서 진달래만 딴다.
- 진달래는 그냥 먹어도 된다(참꽃). 철쭉을 먹으면 배탈(fall_ill)이 난다(개꽃).
- 화전(레시피): 진달래 2, 쌀 1, 기름 1을 불에 지져 4장. 먹으면 기운 B["hwajeon.stamina"].
- 봄 B["hwajeon.day"]째 날은 **삼짇날**(is_samjit, wx.samjit). 그날 곁(B["hwajeon.reach"]m)에 이웃이 B["hwajeon.party"]명 넘게 있을 때
  화전을 부치면 **화전놀이**: 부친 사람과 곁 이웃 모두 봄나물처럼 B["hwajeon.days"]일 봄기운(namul_eat)이 돌고 기쁘다.
- 기록: jindal_found, cheol_found, cheol_known, hwajeon_made, hwajeon_parties, hwajeon_eaten.
"""
from ..config import B
from ..terrain import dist
from .solbang import js_hash

FLOWER = "진달래"
FAKE = "철쭉"
CAKE = "화전"


def is_jindal(r):
    return r.kind == "bush" and int(js_hash(r.id, 17) * 3) == 1


class HwajeonSystem:
    COMMANDS = {}

    def is_samjit(self):
        return self.season == "봄" and self.season_day()[0] == int(B["hwajeon.day"])

    def jindal_find(self, p, r):
        if p.bot or not is_jindal(r) or self.season != "봄" or self.rng.random() >= B["hwajeon.find"]:
            return False
        if not getattr(p, "cheol_known", False) and self.rng.random() < B["hwajeon.cheol"]:
            if p.add(FAKE, 1) <= 0:
                return False
            p.cheol_found = getattr(p, "cheol_found", 0) + 1
            p.out.append({"k": "got", "m": "+철쭉", "item": FAKE})
            return True
        if p.add(FLOWER, 2) <= 0:
            return False
        p.jindal_found = getattr(p, "jindal_found", 0) + 1
        p.out.append({"k": "got", "m": "+진달래 2", "item": FLOWER})
        if p.jindal_found <= 2:
            p.say("분홍 진달래를 한 움큼 땄다. 그냥 씹어도 새콤하다. 쌀 반죽에 얹어 지지면 화전이다.", "good")
        return True

    def cheol_eat(self, p):
        first = not getattr(p, "cheol_known", False)
        p.cheol_known = True
        p.say("윽, 끈적하고 쓰다! 진달래가 아니라 철쭉(개꽃)이었다. 잎과 꽃이 함께 나고 꽃잎 안쪽에 점이 많았지. 이제 가려 딸 수 있다." if first
              else "철쭉을 또 먹다니... 속이 뒤집힌다.", "warn")
        self.fall_ill(p, "배탈")

    def hwajeon_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name != CAKE:
            return
        p.hwajeon_made = getattr(p, "hwajeon_made", 0) + 1
        if not self.is_samjit():
            if p.hwajeon_made <= 2:
                p.say("기름 두른 돌판에 쌀 반죽을 얹고 진달래 꽃잎을 붙여 지졌다. 분홍 꽃이 핀 떡이다.", "good")
            return
        near = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                and dist(o.x, o.y, p.x, p.y) <= B["hwajeon.reach"]]
        if len(near) < int(B["hwajeon.party"]):
            p.say("삼짇날 화전을 부쳤다. 이웃이 곁에 모이면 화전놀이가 될 텐데.", "info")
            return
        p.hwajeon_parties = getattr(p, "hwajeon_parties", 0) + 1
        for o in [p] + near:
            self.namul_eat(o, B["hwajeon.days"])
            o.joy = max(getattr(o, "joy", 0.0), B["hwajeon.joy"])
            if o is not p and o.active:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 부친 진달래 화전을 나눠 먹었다. 삼짇날 화전놀이다!"})
        p.say(f"삼짇날 화전놀이! 곁의 {len(near)}명과 진달래 화전을 부쳐 먹으며 봄을 맞았다. 다들 봄기운이 돈다.", "good")
        self.broadcast(f"{p.name}네 불가에서 삼짇날 화전놀이가 벌어졌다.", "info", x=p.x, y=p.y)

    def hwajeon_eat(self, p):
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["hwajeon.stamina"])
        p.hwajeon_eaten = getattr(p, "hwajeon_eaten", 0) + 1
