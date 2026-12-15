"""소싸움 (칠백아흔아홉째 장 "소싸움").

- 해마다 가을 B["ssm.day"]째 날은 소싸움 날. 아침에 온 마을에 알린다. 다 거두고 난 뒤 마을 잔치.
- 소싸움 나가기 (ssm_fight): 그날 낮, 다 자란 소(앓지 않는)를 몰고 판에 나간다 (한 사람 한 해 한 번).
  이웃 마을 소와 B["ssm.rounds"]판을 차례로 겨룬다. 머리를 맞대고 밀다가 먼저 등을 보이는 소가 진다.
  · 내 소 힘 = B["ssm.base"] + 살찐 번(usj_fat, B["usj.cap"]번까지) × B["ssm.fat"]
    + 어제·오늘 쇠죽을 먹었으면 B["ssm.mash"] + 코뚜레를 꿰었으면 B["ssm.ring"] (고삐가 들어 힘을 한데 모은다).
  · 상대 소 힘 = B["ssm.foe_lo"]~B["ssm.foe_hi"], 판이 갈수록 B["ssm.foe_up"]씩 세진다.
  · 한 판 이길 확률 = 내 힘 / (내 힘 + 상대 힘). 지면 거기서 끝.
  · 한 판 이길 때마다 조가비 B["ssm.win_prize"]. 다 이기면 "싸움소 임자" — 조가비 B["ssm.prize"], 연대기·온 마을에 알림.
  · 싸운 소는 그날 지쳐 쟁기질을 못 한다 (ssm_tired).
- 기록: ssm_entries, ssm_wins(이긴 판), ssm_champs, ssm_day.
"""
from ..config import B

OX, MONEY = "소", "조가비"
FOES = ("누렁이", "검둥소", "얼룩빼기", "뿔 굽은 황소", "칡소", "고집쟁이 부사리")
PUSH = (
    "뿔을 맞대고 씩씩거린다. 흙먼지가 오른다.",
    "뒷발로 땅을 파며 밀어붙인다. 구경꾼들이 와— 소리를 지른다.",
    "머리를 비틀어 옆구리를 노린다. 고삐를 쥔 손에 땀이 밴다.",
)


class SossaumSystem:
    COMMANDS = {"ssm_fight": ("_cmd_ssm_fight", True)}

    def ssm_on(self):
        return self.season == "가을" and self.season_day()[0] == int(B["ssm.day"])

    def ssm_power(self, p):
        fat = min(getattr(p, "usj_fat", 0), int(B["usj.cap"]))
        pw = B["ssm.base"] + fat * B["ssm.fat"]
        if getattr(p, "sjk_day", None) is not None and self.day_no - p.sjk_day <= 1:
            pw += B["ssm.mash"]
        if getattr(p, "ktr_fit", None):
            pw += B["ssm.ring"]
        return pw

    def ssm_tired(self, p):
        """cow_plow: 소싸움 한 날은 소가 지쳐 쟁기를 못 끈다."""
        return getattr(p, "ssm_day", None) == self.day_no

    def _cmd_ssm_fight(self, p, msg):
        if not self.ssm_on():
            return p.say("소싸움은 가을 소싸움 날에 열린다.") or True
        if self.is_night:
            return p.say("오늘 소싸움 판은 벌써 걷혔다. 내년 가을에.") or True
        if getattr(p, "ssm_day", None) == self.day_no:
            return p.say("올해 소싸움은 벌써 나갔다. 소도 쉬어야지.") or True
        if not p.inv.get(OX):
            if p.inv.get("송아지"):
                return p.say("송아지는 아직 어려 싸움판에 못 나간다. 잘 먹여 키우자.") or True
            return p.say("싸움판에 몰고 나갈 소가 없다.") or True
        if self.cil_on(p):
            return p.say("앓는 소를 싸움판에 낼 수는 없다. 먼저 낫게 하자.") or True
        p.ssm_day = self.day_no
        p.ssm_entries = getattr(p, "ssm_entries", 0) + 1
        mine = self.ssm_power(p)
        rounds = int(B["ssm.rounds"])
        start = self.rng.randrange(len(FOES))
        won = 0
        lines = []
        for i in range(rounds):
            foe = self.rng.uniform(B["ssm.foe_lo"], B["ssm.foe_hi"]) + i * B["ssm.foe_up"]
            name = FOES[(start + i) % len(FOES)]
            push = PUSH[(start + i) % len(PUSH)]
            if self.rng.random() < mine / max(1e-6, mine + foe):
                won += 1
                lines.append(f"{i + 1}판 {name}: {push} 끝내 {name}이(가) 꽁무니를 뺐다!")
            else:
                lines.append(f"{i + 1}판 {name}: {push} 우리 소가 먼저 등을 보였다.")
                break
        p.ssm_wins = getattr(p, "ssm_wins", 0) + won
        if won:
            p.add(MONEY, won * int(B["ssm.win_prize"]))
        body = " ".join(lines)
        if won >= rounds:
            p.add(MONEY, int(B["ssm.prize"]))
            p.ssm_champs = getattr(p, "ssm_champs", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), 100.0)
            p.say(f"소싸움 판에 나갔다. {body} 싸움소 임자가 되었다! 조가비 {won * int(B['ssm.win_prize']) + int(B['ssm.prize'])}개. 소 목에 꽃 고삐를 걸어 준다.", "good")
            self.broadcast(f"소싸움 판이 끝났다. 올해 싸움소는 {p.name}네 소! 판을 다 이겼다.")
            self.chr_add(f"{p.name}이(가) 가을 소싸움에서 판을 다 이겨 싸움소 임자가 되었다")
        elif won:
            p.say(f"소싸움 판에 나갔다. {body} {won}판을 이겼다. 조가비 {won * int(B['ssm.win_prize'])}개. 내년엔 더 먹여 살찌우자.", "good")
        else:
            p.joy = max(0.0, getattr(p, "joy", 0.0) - B["ssm.sad"])
            p.say(f"소싸움 판에 나갔다. {body} 첫판에 졌다. 소 등을 쓸어 준다. 쇠죽 먹여 살찌우고 코뚜레 꿰면 힘이 붙을 텐데.", "info")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 소를 몰고 싸움판에 나섰다. 뿔과 뿔이 부딪친다!", p.x, p.y)
        return True

    def _step_sossaum(self, dt):
        if not self.ssm_on() or getattr(self, "_ssm_told", None) == self.day_no or self.dark > 0.5:
            return
        self._ssm_told = self.day_no
        self.broadcast("오늘은 가을 소싸움 날이다. 잘 먹인 소를 몰고 판에 나가 보자. 이기는 소가 올해 싸움소.")

    def ssm_view(self, p):
        if not self.ssm_on():
            return None
        return [1 if getattr(p, "ssm_day", None) == self.day_no else 0, round(self.ssm_power(p), 1) if p.inv.get(OX) else 0, int(B["ssm.rounds"])]
