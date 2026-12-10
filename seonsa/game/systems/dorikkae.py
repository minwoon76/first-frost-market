"""도리깨 (이백서른째 장 "도리깨").

- 도리깨(레시피, 장작 2 + 끈 2, 돌도끼): 긴 장대 끝에 휘추리 서너 가닥을 달아 빙빙 돌려 내리치는 타작 연장.
- 콩·보리·들깨·메밀처럼 꼬투리·이삭을 두들겨 터는 곡식을 거둘 때 가방에 있으면 낟알이 덜 흩어져 B["dori.yield"]배로 거둔다.
- 곁(B["dori.reach"]m)에 도리깨를 든 이웃이 있으면 "어하!" 장단 맞춰 마주 쳐서 B["dori.pair"]배 더 거두고 둘 다 기쁘다.
- 기록: dori_threshes(도리깨로 턴 수), dori_pairs(마주 친 수), dori_made.
"""
from ..config import B
from ..terrain import dist

FLAIL = "도리깨"
CROPS = ("콩", "보리", "들깨", "메밀")


class DorikkaeSystem:
    COMMANDS = {}

    def dori_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name != FLAIL:
            return
        p.dori_made = getattr(p, "dori_made", 0) + 1
        if p.dori_made <= 1:
            p.say("장대 끝에 휘추리를 달아 도리깨를 맸다. 콩·보리·들깨·메밀을 거둘 때 휘휘 돌려 털면 낟알이 덜 흩어진다.", "good")

    def dori_yield(self, p, crop, n):
        """harvest 가 부른다."""
        if crop not in CROPS or not p.has(FLAIL):
            return n, ""
        p.dori_threshes = getattr(p, "dori_threshes", 0) + 1
        k = B["dori.yield"]
        mate = next((o for o in self.people.values() if o is not p and o.active and o.has(FLAIL)
                     and dist(o.x, o.y, p.x, p.y) <= B["dori.reach"]), None)
        note = " 도리깨를 휘휘 돌려 내리치니 낟알이 우수수 떨어진다."
        if mate:
            k *= B["dori.pair"]
            p.dori_pairs = getattr(p, "dori_pairs", 0) + 1
            mate.dori_pairs = getattr(mate, "dori_pairs", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["dori.joy"])
            mate.joy = max(getattr(mate, "joy", 0.0), B["dori.joy"])
            mate.say(f"{self.label_for(mate, p)}와 \"어하!\" 장단 맞춰 도리깨를 마주 쳤다. 신이 난다.", "good")
            note = f" {self.label_for(p, mate)}와 \"어하!\" 장단 맞춰 도리깨를 마주 치니 일이 술술 풀린다."
        return max(n + 1, round(n * k)), note
