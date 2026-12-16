"""다슬기 (백예순여섯째 장 "다슬기").

- 여름·가을, 강물 곁(멱감기와 같은 B["muk.reach"]m)에서 얕은 돌 밑을 더듬어 다슬기를 줍는다 (daseul_pick, B["daseul.time"]초).
  낮엔 돌 밑에 숨어 B["daseul.day"]개 남짓, 밤엔 돌 위로 기어 나와 많다(B["daseul.night"]개 남짓). 밤엔 횃불이 타야 보인다.
  물이 불었으면(flood ≥ B["muk.flood"]) 못 줍는다. 물에 들어가니 B["daseul.leech"] 확률로 거머리가 붙는다 (체력 B["muk.leech_hp"]).
- 다슬기 4를 토기에 끓이면 파르스름한 다슬기국 2 (레시피, 불). 먹으면 기운이 B["daseul.stamina"] 차고 체력 B["daseul.heal"]이 돈다.
- 기록: daseul_picks, daseul_got, daseul_night(밤에 주운 번), daseul_eaten.
"""
from ..config import B

SNAIL = "다슬기"


class DaseulgiSystem:
    COMMANDS = {
        "daseul_pick": ("_cmd_daseul_pick", True),
    }

    def _cmd_daseul_pick(self, p, msg):
        if not self.muk_water(p):
            return p.say("다슬기는 얕은 강가 돌 밑에 붙어 산다. 강물 곁으로 가자.")
        if self.season not in ("여름", "가을"):
            return p.say("물이 차서 다슬기가 깊이 숨었다. 여름·가을에 줍자.")
        if self.flood >= B["muk.flood"]:
            return p.say("물이 불어 강바닥이 안 보인다. 물이 빠지면 줍자.")
        if self.dark > 0.6 and getattr(p, "torch", 0) <= 0:
            return p.say("깜깜해서 물속이 안 보인다. 횃불을 들면 밤 다슬기를 주울 수 있다.")
        self._set_action(p, "daseul", B["daseul.time"], {"night": self.dark > 0.6})

    def _finish_daseul(self, p, a):
        if not self.muk_water(p):
            return
        night = a.get("night")
        mean = B["daseul.night"] if night else B["daseul.day"]
        n = max(1, int(round(self.rng.gauss(mean, 1.0))))
        got = p.add(SNAIL, n)
        p.daseul_picks = getattr(p, "daseul_picks", 0) + 1
        p.daseul_got = getattr(p, "daseul_got", 0) + got
        if night:
            p.daseul_night = getattr(p, "daseul_night", 0) + 1
        if not got:
            return p.say("가방이 꽉 차서 다슬기를 담을 데가 없다.")
        msg = (f"횃불을 비추자 돌 위마다 다슬기가 다닥다닥! {got}개를 훑어 담았다." if night
               else f"돌을 들추자 밑에 붙은 다슬기가 보인다. {got}개를 주웠다." + (" 밤에 횃불 들고 오면 더 많다던데." if p.daseul_picks <= 2 else ""))
        if self.rng.random() < B["daseul.leech"]:
            p.hp -= B["muk.leech_hp"]
            p.muk_leech = getattr(p, "muk_leech", 0) + 1
            msg += " 아얏, 발목에 거머리가 붙었다! 떼어 냈다."
        p.out.append({"k": "got", "m": f"+다슬기 {got}", "item": SNAIL})
        p.say(msg + (" 토기에 끓이면 다슬기국이 된다." if p.daseul_picks == 1 else ""), "good")

    def daseul_eat(self, p):
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["daseul.stamina"])
        p.hp = min(100.0, p.hp + B["daseul.heal"])
        p.daseul_eaten = getattr(p, "daseul_eaten", 0) + 1
