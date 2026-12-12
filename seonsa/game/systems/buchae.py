"""단오 부채 (이백예순한째 장 "단오 부채").

- 부채(135장 불볕더위에서 만든 것)는 더위를 식힌다. 단오에는 부채를 선물하는 풍습(단오선)이 있다: 단오날 이웃에게 부채를 건네면(social._give) 둘 다 크게 기쁘고
  (B["buchae.dano_joy"]초) 받은 사람은 그해 여름 더위를 덜 탄다. 다른 날 건네도 고마워한다 (B["buchae.joy"]).
- 기록: buchae_made, buchae_gifts, buchae_dano, buchae_got.
"""
from ..config import B

FAN = "부채"


class BuchaeSystem:
    COMMANDS = {}

    def buchae_made(self, p, name):
        if name == FAN:
            p.buchae_made = getattr(p, "buchae_made", 0) + 1

    def buchae_gift(self, p, o, item):
        """_give 가 부른다."""
        if item != FAN:
            return
        dano = self.is_dano()
        p.buchae_gifts = getattr(p, "buchae_gifts", 0) + 1
        o.buchae_got = getattr(o, "buchae_got", 0) + 1
        j = B["buchae.dano_joy"] if dano else B["buchae.joy"]
        if dano:
            p.buchae_dano = getattr(p, "buchae_dano", 0) + 1
            p.say("단오날 부채를 건넸다 (단오선). 올여름 더위 먹지 말라는 마음이 전해졌다.", "good")
            if o.active and not o.bot:
                o.say(f"{self.label_for(o, p)}이(가) 단오 부채를 선물했다! 부치니 바람이 시원하다.", "good")
        p.joy = max(getattr(p, "joy", 0.0), j)   # say("good")가 기쁨을 짧게 덮으므로 뒤에
        o.joy = max(getattr(o, "joy", 0.0), j)
