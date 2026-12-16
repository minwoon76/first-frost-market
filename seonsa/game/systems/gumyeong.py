"""구명조끼 (삼백아흔여섯째 장 "구명조끼").

- 발명(invent): 박 구명조끼(박 3 + 삼베 2 + 끈 2, 돌도끼; 손물건, 몸에 두른다 wear "float"):
  마른 박 셋을 삼베 조끼 앞뒤에 끈으로 묶었다. 출근길 한강 다리 밑 수상택시에서 보던 주황 조끼.
- 지니고 있으면 물에 뜬다:
  홍수 물살(weather._step_flood_current)에 덜 떠내려가고(× B["gmj.push"]) 덜 다친다(× B["gmj.hurt"]).
  살얼음이 꺼져 빠져도(sareoreum) 체력은 × B["gmj.hurt"]만 잃는다 (얼음물 추위는 그대로).
  행글라이더로 물에 떨어져도(geullaideo) 첨벙 추위가 × B["gmj.hurt"].
- 기록: gmj_made, gmj_saves(물에서 살린 번), gmj_secs(물살에 떠 버틴 초).
"""
from ..config import B

VEST = "박 구명조끼"


class GumyeongSystem:
    COMMANDS = {}

    def gmj_made(self, p, name):
        if name != VEST:
            return
        p.gmj_made = getattr(p, "gmj_made", 0) + 1
        if p.gmj_made <= 1 and not p.bot:
            p.say("마른 박 셋을 삼베 조끼 앞뒤에 끈으로 단단히 묶었다. 한강 수상택시에서 보던 주황 조끼 생각이 난다. 물에 빠져도 뜬다!", "good")

    def gmj_on(self, p):
        return bool(p.inv.get(VEST))

    def gmj_float(self, p, dt):
        """weather._step_flood_current: (떠밀림 배율, 다침 배율)"""
        if not self.gmj_on(p):
            return 1.0, 1.0
        before = getattr(p, "gmj_secs", 0.0)
        p.gmj_secs = before + dt
        if int(before // 20) != int(p.gmj_secs // 20) or before == 0.0:
            p.gmj_saves = getattr(p, "gmj_saves", 0) + (1 if before == 0.0 else 0)
            if not p.bot:
                p.out.append({"k": "warn", "m": "물살에 휩쓸렸지만 허리의 박이 몸을 띄운다. 숨은 쉴 수 있다. 헤엄쳐 강 밖으로!"})
        return B["gmj.push"], B["gmj.hurt"]

    def gmj_fall(self, p, what):
        """얼음물·강물에 빠졌을 때 다침 배율 (살얼음·행글라이더 첨벙)."""
        if not self.gmj_on(p):
            return 1.0
        p.gmj_saves = getattr(p, "gmj_saves", 0) + 1
        if not p.bot:
            p.out.append({"k": "good", "m": f"{what}! 허리의 박이 몸을 띄워 머리가 물 위로 쑥 올랐다."})
        return B["gmj.hurt"]
