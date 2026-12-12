"""손난로 (사백쉰여덟째 장 "손난로").

- **손난로**(레시피: 쇠 1, 소금 1, 숯 1, 삼베 1 → 셋): 쇠를 줄로 갈아 낸 쇳가루에 소금과 숯가루를 섞어 삼베 주머니에 담는다.
  출근길 주머니 속 그 핫팩. 쇳가루가 녹슬며 열을 낸다.
- 쓰면(items._use) 탁탁 흔들어 데운다: B["hand.secs"]초 동안 따끈하다 (p.hand_until, 하나 쓴다).
  · 추위가 덜하다: weather_cold × B["hand.cold"] (hand_cold).
  · 손발이 덜 언다: 동상 쌓임 × B["hand.dong"] (dongsang), 동상에 걸렸으면 체온이 낮아도 B["hand.heal"]배로 풀린다.
  · 처음 쥘 때 체온 +B["hand.warm"].
- 따끈한 손난로를 쥔 채 곁(B["hand.r"]m) 사람과 손을 맞잡으면(hand_share{id}) 그 사람도 B["hand.share"]초 따끈해진다.
  둘 다 기쁘고 서로 이름을 안다. 주민이면 고마워한다(helped). 손난로 하나에 한 번.
- 다 식으면 알려 준다. 기록: hand_made, hand_used, hand_shared, hand_dong_saved(손난로 덕에 동상을 넘긴 밤).
"""
from ..config import B
from ..terrain import dist

HAND = "손난로"


class SonnalloSystem:
    COMMANDS = {"hand_share": ("_cmd_hand_share", True)}

    def hand_made(self, p, name):
        if name != HAND:
            return
        p.hand_made = getattr(p, "hand_made", 0) + 1
        if p.hand_made <= 1 and not p.bot:
            p.say("쇠를 줄로 갈아 쇳가루를 내고, 소금과 숯가루를 섞어 삼베 주머니에 담았다. 흔들면 따끈해지는 출근길 주머니 속 그 핫팩!", "good")

    def hand_on(self, p):
        return self.t < getattr(p, "hand_until", 0.0)

    def hand_cold(self, p):
        """weather.weather_cold 배율."""
        return B["hand.cold"] if self.hand_on(p) else 1.0

    def hand_dong(self, p):
        """dongsang: 동상 쌓임 배율."""
        return B["hand.dong"] if self.hand_on(p) else 1.0

    def hand_use(self, p):
        """items._use: 손난로를 흔들어 데운다."""
        if not p.has(HAND) or p.downed:
            return
        if self.hand_on(p):
            return p.say("손에 쥔 손난로가 아직 따끈하다.")
        p.take(HAND)
        p.hand_until = self.t + B["hand.secs"]
        p._hand_shared = False
        p.hand_used = getattr(p, "hand_used", 0) + 1
        p.warmth = min(100.0, p.warmth + B["hand.warm"])
        mins = int(B["hand.secs"] / 60)
        return p.say(f"탁탁탁 흔드니 삼베 주머니가 금세 따끈해진다. 언 손가락이 풀린다. ({mins}분쯤 간다)", "good")

    def _cmd_hand_share(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not self.hand_on(p):
            return p.say("따끈한 손난로를 쥐고 있어야 나눈다.")
        if getattr(p, "_hand_shared", False):
            return p.say("이 손난로로는 벌써 손을 맞잡았다.")
        if not o or o is p or not o.active or o.downed or dist(o.x, o.y, p.x, p.y) > B["hand.r"]:
            return p.say("손을 맞잡을 사람이 곁에 있어야 한다.")
        p._hand_shared = True
        o.hand_until = max(getattr(o, "hand_until", 0.0), self.t + B["hand.share"])
        o.warmth = min(100.0, o.warmth + B["hand.warm"] * 0.5)
        for a, b in ((p, o), (o, p)):
            a.known.add(b.id)
            a.joy = max(getattr(a, "joy", 0.0), B["hand.joy"])
        p.hand_shared = getattr(p, "hand_shared", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            o.bot.chat_maybe("handwarm", 60)
        else:
            o.say(f"{p.name}이(가) 따끈한 손난로를 쥔 손으로 내 언 손을 감싸 쥐었다. 손끝까지 녹는다.", "good")
        return p.say(f"손난로를 쥔 손으로 {o.name}의 언 손을 감싸 쥐었다. 둘 다 손끝이 녹는다.", "good")

    def _step_sonnallo(self, dt):
        self._hand_acc = getattr(self, "_hand_acc", 0.0) + dt
        if self._hand_acc < 1.0:
            return
        step, self._hand_acc = self._hand_acc, 0.0
        for p in self.people.values():
            until = getattr(p, "hand_until", 0.0)
            if not until or not p.alive:
                continue
            if self.t >= until:
                p.hand_until = 0.0
                if not p.bot and p.present:
                    p.say("손난로가 다 식었다. 주머니 속 쇳가루가 벌겋게 녹슬었다.", "info")
                continue
            if self.dong_on(p) and p.warmth < B["dong.warm"]:   # 체온이 낮아도 손난로가 언 손을 녹인다
                if self._dong_ease(p, step * B["hand.heal"]) and not p.bot:
                    p.hand_dong_saved = getattr(p, "hand_dong_saved", 0) + 1
