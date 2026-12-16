"""국화와 중양절 (이백여덟째 장 "국화").

- 덤불 넷 중 하나엔 가을이면 노란 들국화가 핀다 (그림과 같은 해시: is_gukhwa). 그 덤불에서 열매를 따면 B["gh.find"] 확률로 국화 B["gh.n"]송이.
- 국화차(레시피, 국화 2, 토기, 불, 2잔): 향긋해 마음이 가라앉는다. 기운 B["gh.tea_stamina"], 기쁨, 술기운(tipsy)을 걷어 준다.
- 국화전(레시피, 국화 2 + 쌀 2, 토기, 불, 2장): 쌀 반죽에 국화 꽃잎을 붙여 지진다. 기운 B["gh.jeon_stamina"].
- 중양절(가을 B["gh.day"]째 날, wx.jungyang): 그날 국화차를 마시거나 국화전을 먹으면 한 해 한 번 "오래 산다" —
  뛰어도 덜 지치는 몸(stamina_bonus +B["gh.long"]%, 인삼과 같은 상한). 곁(B["gh.reach"]m)에 이웃이 있으면 국화 놀이로 함께 기쁘다.
- 기록: gh_found, gh_tea, gh_jeon, gh_jungyang, gh_party.
"""
from ..config import B
from ..terrain import dist
from .solbang import js_hash

FLOWER = "국화"


def is_gukhwa(r):
    return r.kind == "bush" and int(js_hash(r.id, 43) * 4) == 1


class GukhwaSystem:
    COMMANDS = {}

    def is_jungyang(self):
        return self.season == "가을" and self.season_day()[0] == int(B["gh.day"])

    def gh_find(self, p, r):
        if p.bot or not is_gukhwa(r) or self.season != "가을" or self.rng.random() >= B["gh.find"]:
            return False
        n = int(B["gh.n"])
        if p.add(FLOWER, n) <= 0:
            return False
        p.gh_found = getattr(p, "gh_found", 0) + 1
        p.out.append({"k": "got", "m": f"+국화 {n}", "item": FLOWER})
        if p.gh_found <= 2:
            p.say("덤불 가에 노란 들국화가 소담하게 피었다. 향이 맑다. 말려 차를 달이거나 쌀 반죽에 붙여 전을 부치자.", "good")
        return True

    def _gh_jungyang(self, p, what):
        if not self.is_jungyang() or getattr(p, "gh_year", None) == self.seol_year():
            return
        p.gh_year = self.seol_year()
        p.gh_jungyang = getattr(p, "gh_jungyang", 0) + 1
        cap = B["ginseng.max"]
        p.stamina_bonus = min(cap, getattr(p, "stamina_bonus", 0.0) + B["gh.long"])
        near = [o for o in self.people.values() if o is not p and o.alive and o.present and not o.downed
                and dist(o.x, o.y, p.x, p.y) <= B["gh.reach"]]
        p.joy = max(getattr(p, "joy", 0.0), B["gh.joy"])
        if near:
            p.gh_party = getattr(p, "gh_party", 0) + 1
            for o in near:
                o.joy = max(getattr(o, "joy", 0.0), B["gh.joy"])
                if o.active and not o.bot:
                    o.out.append({"k": "good", "m": f"{self.label_for(o, p)}와(과) 중양절 국화 {what}을(를) 나누었다. 국화 향이 가득하다."})
        p.say(f"중양절에 국화 {what}! 국화 향을 마시면 오래 산다더니 몸이 가뿐하다 (뛰어도 {int(p.stamina_bonus)}% 덜 지친다)."
              + (f" 곁의 {len(near)}명과 함께 국화 놀이를 했다." if near else ""), "good")

    def gh_tea(self, p):
        """items._eat food "gukhwa_tea"."""
        p.gh_tea = getattr(p, "gh_tea", 0) + 1
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["gh.tea_stamina"])
        p.joy = max(getattr(p, "joy", 0.0), B["gh.tea_joy"])
        if self.t < getattr(p, "tipsy_until", 0.0):
            p.tipsy_until = self.t
            p.say("국화차 한 잔에 술기운이 싹 가셨다. 머리가 맑다.", "good")
        self._gh_jungyang(p, "차")

    def gh_jeon(self, p):
        """items._eat food "gukhwa"."""
        p.gh_jeon = getattr(p, "gh_jeon", 0) + 1
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["gh.jeon_stamina"])
        self._gh_jungyang(p, "전")
