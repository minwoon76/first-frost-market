"""호떡 (사백열한째 장 "호떡").

- 호떡(레시피, 가루 2 + 꿀 1 + 들기름 1, 불 곁 → 4): 반죽에 꿀을 넣어 빚고 기름 두른 돌판에 꾹 눌러 굽는다.
  겨울 퇴근길 지하철역 앞 포장마차에서 종이컵에 받아 먹던 그 호떡.
- 먹으면(food "hotteok") 배가 차고 몸이 데워진다. 겨울이나 밤 바깥이면 B["htk.cold"]배 더 데워지고 기쁘다.
- 구운 지 B["htk.hot"]초 안에 먹으면 갓 구운 호떡: 더 따뜻하지만 B["htk.burn"] 확률로 꿀이 터져 입천장을 덴다 (체력 조금).
- 기록: htk_made, htk_eaten, htk_burns.
"""
from ..config import B

HTK = "호떡"


class HotteokSystem:
    COMMANDS = {}

    def htk_made(self, p, name):
        if name != HTK:
            return
        p.htk_made = getattr(p, "htk_made", 0) + 1
        p.htk_t = self.t
        if p.htk_made <= 1 and not p.bot:
            p.say("기름 두른 돌판에 꿀 든 반죽을 꾹 눌렀다. 치이익- 고소한 냄새. 퇴근길 역 앞 포장마차 호떡이다!", "good")

    def hotteok_eat(self, p):
        """items._eat: food "hotteok"."""
        p.htk_eaten = getattr(p, "htk_eaten", 0) + 1
        cold = self.season == "겨울" or (self.dark > 0.5 and not self.fire_at(p.x, p.y, 3.0))
        warm = B["htk.warm"] * (B["htk.cold"] if cold else 1.0)
        fresh = self.t - getattr(p, "htk_t", -1e9) <= B["htk.hot"]
        if fresh:
            warm *= 1.5
        p.warmth = min(100.0, p.warmth + warm)
        p.joy = max(getattr(p, "joy", 0.0), B["htk.joy"] * (1.5 if cold else 1.0))
        msg = "겉은 바삭, 속은 끈적한 꿀이 줄줄. 호떡 하나에 언 몸이 녹는다." if cold else "달달한 호떡을 먹었다."
        if fresh and self.rng.random() < B["htk.burn"]:
            p.hp = max(1.0, p.hp - B["htk.burn_hp"])
            p.htk_burns = getattr(p, "htk_burns", 0) + 1
            msg = "앗 뜨거! 갓 구운 호떡을 덥석 물었다가 꿀이 터져 입천장을 데었다. 그래도 맛있다."
        if p.htk_eaten == 1 and not p.bot:
            msg += " 종이컵이 없어 손바닥에 올려 호호 불었다."
        p.say(msg, "good")
