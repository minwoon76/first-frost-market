"""동상 (이백일흔일곱째 장 "동상").

- 겨울에 지붕 밑(집·움막·열차 칸)이 아닌 곳에서 체온이 B["dong.cold"] 밑으로 B["dong.secs"]초를 버티면
  손발이 얼어 **동상**에 걸린다 (dong_on). 걸음이 B["dong.speed"]배로 굼뜨고, 일(행동)도 B["dong.work"]배 더디다.
- 따뜻하게(체온 B["dong.warm"] 넘게) B["dong.heal"]초를 지내면 저절로 풀린다 (dong_heal 쌓임).
- **쑥물**(쑥 2, 물 토기 1, 불: 토기는 돌려받는다)에 손발을 담그면 B["dong.soak"]초만큼 한꺼번에 풀린다.
- 곁(B["dong.rub_r"]m) 이웃이 언 손을 비벼 주면(명령 dong_rub{id}, B["dong.rub_rest"]초에 한 번)
  B["dong.rub"]초만큼 풀리고 서로 이름을 안다.
- 기록: dong_got, dong_cured, dong_soaks, dong_rubs, dong_rubbed.
"""
from ..config import B
from ..terrain import dist, in_wreck

SOAK = "쑥물"


class DongsangSystem:
    COMMANDS = {"dong_rub": ("_cmd_dong_rub", True)}

    def dong_on(self, p):
        return bool(getattr(p, "dong", False))

    def dong_speed(self, p):
        return B["dong.speed"] if self.dong_on(p) else 1.0

    def dong_work(self, p):
        return B["dong.work"] if self.dong_on(p) else 1.0

    def _dong_ease(self, p, secs):
        p.dong_heal = getattr(p, "dong_heal", 0.0) + secs
        if p.dong_heal >= B["dong.heal"]:
            p.dong = False
            p.dong_heal = 0.0
            p._dong_acc = 0.0
            p.dong_cured = getattr(p, "dong_cured", 0) + 1
            if not p.bot:
                p.say("얼었던 손발에 피가 돌아 간질간질하더니 붓기가 가라앉았다. 동상이 풀렸다.", "good")
            return True
        return False

    def _step_dongsang(self, dt):
        winter = self.season == "겨울"
        for p in self.people.values():
            if not p.alive or not p.present or getattr(p, "downed", False):
                continue
            if self.dong_on(p):
                if p.warmth >= B["dong.warm"]:
                    self._dong_ease(p, dt * self.sauna_dong(p))   # 찜질방 (jjimjil.py)
                continue
            if not winter or p.bot:
                p._dong_acc = 0.0
                continue
            if p.warmth >= B["dong.cold"] or self.in_shelter(p.x, p.y) or in_wreck(p.x, p.y):
                p._dong_acc = max(0.0, getattr(p, "_dong_acc", 0.0) - dt * 2)
                continue
            p._dong_acc = getattr(p, "_dong_acc", 0.0) + dt * self.bs_dong(p) * self.hand_dong(p)   # 버선 (beoseon.py) · 손난로 (sonnallo.py)
            if p._dong_acc >= B["dong.secs"]:
                p.dong = True
                p.dong_heal = 0.0
                p.dong_got = getattr(p, "dong_got", 0) + 1
                p.say("손가락 발가락이 하얗게 질리더니 감각이 없다. 동상이다! 불 곁에서 녹이거나 쑥물에 담그자. 걸음도 손도 굼뜨다.", "danger")

    def dong_soak(self, p):
        """items._use: 쑥물에 언 손발을 담근다."""
        if not self.dong_on(p):
            return p.say("언 데가 없다. 쑥물은 동상 걸렸을 때 담그자.")
        p.take(SOAK)
        p.add("토기")
        p.dong_soaks = getattr(p, "dong_soaks", 0) + 1
        p.warmth = min(100.0, p.warmth + 8.0)
        if not self._dong_ease(p, B["dong.soak"]):
            p.say("미지근한 쑥물에 언 손발을 담갔다. 화끈화끈 저리며 조금 풀린다.", "info")
        return True

    def _cmd_dong_rub(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or not o.present or dist(o.x, o.y, p.x, p.y) > B["dong.rub_r"]:
            return p.say("곁으로 가서 비벼 주자.")
        if not self.dong_on(o):
            return p.say(f"{self.label_for(p, o)}의 손은 얼지 않았다.")
        if self.t < getattr(p, "dong_rub_until", 0.0):
            return p.say("손이 아직 얼얼하다. 조금 있다가 다시 비벼 주자.")
        p.dong_rub_until = self.t + B["dong.rub_rest"]
        p.dong_rubs = getattr(p, "dong_rubs", 0) + 1
        o.dong_rubbed = getattr(o, "dong_rubbed", 0) + 1
        p.known.add(o.id)
        o.known.add(p.id)
        p.joy = max(getattr(p, "joy", 0.0), B["dong.joy"])
        o.joy = max(getattr(o, "joy", 0.0), B["dong.joy"])
        if not o.bot:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 언 손을 두 손으로 감싸 호호 불며 비벼 준다. 뜨끈하다."})
        self._dong_ease(o, B["dong.rub"])
        return p.say(f"{self.label_for(p, o)}의 언 손을 감싸 쥐고 호호 불며 비벼 주었다.", "good")
