"""설날 (백쉰여덟째 장 "설날").

- 봄 첫날이 설날이다 (is_seol). 아침에 "새해 첫날" 소식이 돈다 (해마다 한 번).
- 세배(sebae{id}): 설날, 곁(B["seol.reach"]m) 이웃에게 큰절을 올린다 (B["seol.time"]초). 한 해에 한 사람에게 한 번.
  절 받은 사람이 주민(봇)이면 덕담과 세뱃돈(조가비 B["seol.money"])을 준다. 사람이면 둘 다 기쁘고 절 받은 사람에게 알린다.
- 떡국(떡 1, 고기 국 1 → 2그릇): 설날 먹으면 한 살 더 먹는다 (seol_age, 한 해 한 번). 그날부터 B["seol.days"]일 동안 새해 기운으로
  추위를 덜 탄다 (seol_cold: 바깥 추위 B["seol.cold"]배).
- 기록: seol_bows(올린 세배), seol_got(받은 세배), seol_money(받은 세뱃돈), seol_age, seol_year(떡국 먹은 해), seol_until.
"""
from ..config import B
from ..terrain import CYCLE, dist

WORDS = ("올해는 부디 배곯지 말고 등 따숩게 나게.", "호랑이 피해 무탈하게, 밭에 곡식 그득하게.", "새해엔 좋은 짝 만나게.",
         "한 해 내내 불씨 꺼뜨리지 말게.", "올해도 서로 품앗이하며 사세.", "아픈 데 없이 무럭무럭 크게.")


class SeolSystem:
    COMMANDS = {
        "sebae": ("_cmd_sebae", True),
    }

    def init_seol(self):
        self._seol_told = None

    def seol_year(self):
        return (self.day_no - 1) // (int(B["time.season_days"]) * 4)

    def is_seol(self):
        return self.season == "봄" and self.season_day()[0] == 1

    def _step_seol(self, dt):
        if self._seol_told == self.day_no or not self.is_seol() or self.dark > 0.5:
            return
        self._seol_told = self.day_no
        self.broadcast("새해 첫날, 설날이다! 이웃에게 세배하고 떡국을 끓여 먹자. 한 살 더 먹는 날이다.")

    def _cmd_sebae(self, p, msg):
        if not self.is_seol():
            return p.say("세배는 설날에 한다. 봄 첫날을 기다리자.")
        try:
            o = self.people.get(int(msg.get("id")))
        except (TypeError, ValueError):
            o = None
        if not o or o is p or not o.alive or not o.present or dist(o.x, o.y, p.x, p.y) > B["seol.reach"]:
            return p.say("세배 받을 이웃 곁에 서야 한다.")
        done = getattr(p, "seol_bowed", None) or {}
        if done.get(str(o.id)) == self.seol_year():
            return p.say(f"{self.label_for(p, o)}에겐 올해 벌써 세배했다.")
        self._set_action(p, "sebae", B["seol.time"], {"oid": o.id})

    def _finish_sebae(self, p, a):
        o = self.people.get(a.get("oid"))
        if not o or not o.alive or not o.present or dist(o.x, o.y, p.x, p.y) > B["seol.reach"] * 2:
            return p.say("절을 받을 사람이 자리를 떴다.")
        y = self.seol_year()
        done = dict(getattr(p, "seol_bowed", None) or {})
        if done.get(str(o.id)) == y:
            return
        done[str(o.id)] = y
        p.seol_bowed = done
        p.seol_bows = getattr(p, "seol_bows", 0) + 1
        o.seol_got = getattr(o, "seol_got", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["seol.joy"])
        o.joy = max(getattr(o, "joy", 0.0), B["seol.joy"])
        word = WORDS[self.rng.randrange(len(WORDS))]
        who = self.label_for(p, o)
        self.broadcast("", "fx", p.x, p.y, 40, fx="sebae", x=p.x, y=p.y, x2=o.x, y2=o.y)
        if o.bot:
            got = p.add("조가비", int(B["seol.money"]))
            p.seol_money = getattr(p, "seol_money", 0) + got
            more = self.bjm_sebae(p)   # 복주머니 (bokjumeoni.py)
            sbm = self.sbi_sebae(p)   # 설빔 (seolbim.py)
            p.say(f"{who}에게 큰절을 올렸다. \"새해 복 많이 받으세요!\" — \"{word}\"" + (f" 세뱃돈으로 조가비 {got}개를 받았다." if got else "") + (f" 허리춤 복주머니를 보더니 \"복 많이 받아라\" 하며 {more}닢을 더 넣어 준다." if more else "") + (f" \"설빔 곱게 차려입었구나\" 하며 {sbm}닢을 더 얹어 준다." if sbm else ""), "good")
        else:
            p.say(f"{who}에게 큰절을 올렸다. \"새해 복 많이 받으세요!\" 마음이 따뜻해진다.", "good")
            if o.active:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) 큰절을 올리며 새해 복 많이 받으라고 한다. 덕담 한마디 건네자."})
        self.witness(p, lambda v: f"{self.label_for(v, p)}이(가) {self.label_for(v, o)}에게 세배를 올린다.", p.x, p.y, exclude={o.id})

    def seol_eat(self, p):
        """떡국 (items._eat)."""
        if not self.is_seol():
            return
        y = self.seol_year()
        if getattr(p, "seol_year", None) == y:
            return
        p.seol_year = y
        p.seol_age = getattr(p, "seol_age", 0) + 1
        p.seol_until = self.t + B["seol.days"] * CYCLE
        p.say(f"설날 떡국 한 그릇에 한 살 더 먹었다 (선사시대에서 {p.seol_age}번째 설). 새해 기운에 몸이 후끈하다.", "good")

    def seol_cold(self, p):
        return B["seol.cold"] if self.t < getattr(p, "seol_until", 0.0) else 1.0
