"""가마우지 (이백아흔넷째 장 "가마우지").

- 얼지 않은 강가(B["gm.reach"]m)에서 물고기를 쥐고 가마우지를 부른다 (명령 gm_call, 행동 B["gm.call_time"]초).
  B["gm.come"] 확률로 (B["gm.sure"]번째엔 꼭) 검은 가마우지가 물고기를 받아먹고 어깨에 앉는다. 가방에 "가마우지"(무게 없음).
- 가마우지 고기잡이 (명령 gm_fish, 행동 B["gm.fish_time"]초): 강에 풀면 자맥질해 물고기를 1~B["gm.max"]마리 문다 (여름엔 하나 더).
  목에 끈을 매 두면(가방에 끈) 큰 고기는 못 삼키고 뱉어 놓는다. 끈이 없으면 제 배만 채우고 빈 부리로 온다.
  잡을 때마다 작은 고기 하나는 가마우지 몫. 한 번 자맥질하면 B["gm.rest"]초 쉰다. 강 토막의 물고기(fish_stock)를 쓴다.
- 겨울엔 강이 얼어 못 푼다. 굶기지 않아도 떠나지 않는다 (자맥질로 제 몫을 먹는다).
- 기록: gm_tamed, gm_calls, gm_dives, gm_fish(가져온 물고기), gm_swallowed(끈 없이 삼킨 번).
"""
from ..config import B

BIRD = "가마우지"


class GamauSystem:
    COMMANDS = {"gm_call": ("_cmd_gm_call", True), "gm_fish": ("_cmd_gm_fish", True)}

    def gm_rest(self, p):
        return max(0.0, getattr(p, "gm_ready", 0.0) - self.t)

    def _gm_bank(self, p):
        return self.near_river(p.x, p.y, B["gm.reach"])

    def _cmd_gm_call(self, p, msg):
        if p.inv.get(BIRD):
            return p.say("가마우지는 벌써 어깨 위에 있다.")
        if self.river_frozen:
            return p.say("강이 얼어 가마우지가 없다. 물 풀리면 부르자.")
        if not self._gm_bank(p):
            return p.say("강가에서 불러야 물새가 온다.")
        if not p.inv.get("물고기"):
            return p.say("가마우지를 꾈 물고기가 없다. 낚아 오자.")
        self._set_action(p, "gamau", B["gm.call_time"], {})
        return True

    def _finish_gamau(self, p, a):
        if p.inv.get(BIRD) or not p.inv.get("물고기"):
            return False
        p.gm_calls = getattr(p, "gm_calls", 0) + 1
        if self.rng.random() >= B["gm.come"] and p.gm_calls < B["gm.sure"]:
            return p.say("물 위를 스치던 검은 새가 힐끔 보더니 멀리 내려앉는다. 물고기를 흔들며 다시 불러 보자.", "info")
        p.take("물고기")
        p.inv[BIRD] = 1
        p.gm_calls = 0
        p.gm_tamed = getattr(p, "gm_tamed", 0) + 1
        return p.say("꽉꽉- 검은 가마우지가 물고기를 꿀꺽 삼키더니 어깨에 앉아 날개를 말린다. 이제 내 고기잡이 짝이다!", "good")

    def _cmd_gm_fish(self, p, msg):
        if not p.inv.get(BIRD):
            return p.say("가마우지가 없다.")
        if self.river_frozen:
            return p.say("강이 얼었다. 가마우지는 봄까지 쉰다.")
        if not self._gm_bank(p):
            return p.say("강가에서 풀어야 자맥질한다.")
        if self.gm_rest(p) > 0:
            return p.say(f"가마우지가 날개를 말리는 중이다 ({int(self.gm_rest(p))}초).")
        self._set_action(p, "gmfish", B["gm.fish_time"], {})
        return True

    def _finish_gmfish(self, p, a):
        if not p.inv.get(BIRD) or self.river_frozen:
            return False
        p.gm_ready = self.t + B["gm.rest"]
        p.gm_dives = getattr(p, "gm_dives", 0) + 1
        seg = self._fish_seg(p.y)
        left = int(self.fish_left(p.y))
        if left <= 1:
            return p.say("가마우지가 몇 번 자맥질하더니 빈 부리로 올라온다. 이 물목엔 고기가 바닥났다. 위아래로 옮기자.", "info")
        n = self.rng.randint(1, int(B["gm.max"])) + (1 if self.season == "여름" else 0)
        n = min(n, left - 1)
        self.fish_stock[seg] = left - n - 1   # 하나는 가마우지 몫
        if not p.inv.get("끈"):
            p.gm_swallowed = getattr(p, "gm_swallowed", 0) + 1
            return p.say(f"가마우지가 물고기 {n + 1}마리를 잡아… 몽땅 꿀꺽 삼켰다! 목에 끈을 매 두어야 큰 고기를 뱉어 놓는다.", "warn")
        got = p.add("물고기", n)
        p.gm_fish = getattr(p, "gm_fish", 0) + got
        p.joy = max(getattr(p, "joy", 0.0), B["gm.joy"])
        tail = "" if got == n else " (가방이 차서 나머지는 놓쳤다)"
        self.witness(p, lambda o: f"{self.label_for(o, p)}의 가마우지가 강에서 물고기를 물고 올라온다.", p.x, p.y)
        return p.say(f"가마우지가 쑥 자맥질하더니 목에 맨 끈 덕에 삼키지 못한 물고기 {got}마리를 뱉어 놓는다{tail}. 작은 놈 하나는 제 몫으로 꿀꺽.", "good")
