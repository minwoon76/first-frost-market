"""꽃다발 (사백쉰넷째 장 "꽃다발").

- 꽃 셋(진달래·봉숭아꽃·국화 아무거나 섞어서)과 끈 1로 꽃다발을 묶는다 (bq_make 명령, 철마다 다른 꽃).
- 건네면(social._give → bq_gift) 받은 이가 크게 기뻐한다 (B["bq.joy"]):
  - 주민은 나를 B["bq.trust"]번 더 고마워한다 (bot.helped): 혼례 청혼(wed.trust)도 그만큼 가까워진다.
  - 짝에게 주면 기쁨이 곱절, 둘 다 기쁘다.
  - 처음 주는 사람이면 서로 알게 된다.
- 졸업식·생일·퇴근길 꽃집에서 사 들던 그 꽃다발.
- 기록: bq_made, bq_given, bq_got, bq_spouse.
"""
from ..config import B

BQ, STRING = "꽃다발", "끈"
FLOWERS = ("진달래", "봉숭아꽃", "국화")


class KkotdabalSystem:
    COMMANDS = {"bq_make": ("_cmd_bq_make", True)}

    def bq_flowers(self, p):
        return sum(p.inv.get(f, 0) for f in FLOWERS)

    def _cmd_bq_make(self, p, msg):
        n = int(B["bq.flowers"])
        if self.bq_flowers(p) < n:
            return p.say(f"꽃이 {n}송이 있어야 다발로 묶는다 (진달래·봉숭아꽃·국화).")
        if not p.has(STRING):
            return p.say("꽃대를 묶을 끈이 하나 있어야 한다.")
        used = []
        left = n
        for f in sorted(FLOWERS, key=lambda f: -p.inv.get(f, 0)):
            k = min(left, p.inv.get(f, 0))
            if k > 0:
                p.take(f, k)
                used.append(f)
                left -= k
            if left <= 0:
                break
        p.take(STRING)
        p.inv[BQ] = p.inv.get(BQ, 0) + 1
        p.bq_made = getattr(p, "bq_made", 0) + 1
        p.say(f"{'·'.join(used)}을(를) 가지런히 모아 끈으로 묶었다. 꽃다발이다. 건네면 누구라도 웃는다.", "good")
        return True

    def bq_gift(self, p, o, item):
        """social._give 끝에서."""
        if item != BQ:
            return
        p.bq_given = getattr(p, "bq_given", 0) + 1
        o.bq_got = getattr(o, "bq_got", 0) + 1
        spouse = getattr(p, "spouse", None) == o.id
        mult = 2.0 if spouse else 1.0
        o.joy = max(getattr(o, "joy", 0.0), B["bq.joy"] * mult)
        o.known.add(p.id)
        p.known.add(o.id)
        if spouse:
            p.bq_spouse = getattr(p, "bq_spouse", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["bq.joy"])
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["bq.trust"])
            o.bot.line("bouquet")
            p.say(f"{self.label_for(p, o)}이(가) 꽃다발을 받아 들고 얼굴이 환해졌다." + (" 짝이 꽃에 코를 묻고 한참 웃는다." if spouse else ""), "good")
        else:
            o.say(f"{self.label_for(o, p)}이(가) 꽃다발을 건넸다. 꽃향기에 가슴이 벅차다." + (" 짝이 준 꽃이다." if spouse else ""), "good")
