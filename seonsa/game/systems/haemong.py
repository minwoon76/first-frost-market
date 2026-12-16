"""꿈 해몽 (사백여든아홉째 장 "해몽").

- 자다 꿈을 꾸면(sleep._dream) 꿈 하나가 기억에 남는다 (kkum_dreamt): 물고기·돼지·용·이 빠지는 꿈.
- 깬 날 낮(어둠 B["kkum.dark"] 아래)에 아는 주민 곁(B["kkum.reach"]m)에서 꿈 이야기를 하면 풀어 준다 (kkum_ask{id}).
  - 물고기 꿈: 오늘 낚는 물고기가 B["kkum.fish_cm"]cm 더 크다 (wolcheok.wc_catch).
  - 돼지 꿈: 오늘 처음 채집할 때 조가비 B["kkum.pig_shells"]개를 줍는다 (gathering → kkum_find).
  - 용 꿈: 하루 종일 마음이 부풀어 기쁨 B["kkum.dragon_joy"]초.
  - 이 빠지는 꿈: 흉몽 — "오늘은 무리하지 마" 고단함이 B["kkum.tooth_tired"] 쌓인다. 풀어 듣기만 해도 조심하게 된다.
- 해몽을 듣지 않으면 꿈은 그날 지나 잊힌다. 꿈은 꾸어야 맞는다.
- 기록: kkum_dream, kkum_dream_day, kkum_omen, kkum_omen_day, kkum_asked, kkum_pig_got.
"""
from ..config import B
from ..terrain import dist

DREAMS = {
    "물고기": ("물고기가 품에 뛰어드는 꿈", "물고기 꿈이라... 오늘 강에 가 봐. 큰 놈이 물 거야."),
    "돼지": ("돼지가 집 안으로 뛰어드는 꿈", "돼지 꿈은 재물 꿈이야! 오늘 뭘 줍든 눈여겨봐."),
    "용": ("용이 하늘로 오르는 꿈", "용꿈이라니! 오늘은 뭘 해도 마음이 부풀 거야."),
    "이": ("이가 우수수 빠지는 꿈", "이 빠지는 꿈은 몸 조심하라는 거야. 오늘은 무리하지 마."),
}
ORDER = ("물고기", "돼지", "용", "이")


class HaemongSystem:
    COMMANDS = {"kkum_ask": ("_cmd_hm_ask", True)}

    def kkum_dreamt(self, p):
        """sleep._dream: 꿈 하나가 기억에 남는다."""
        if p.bot:
            return
        p.kkum_dream = ORDER[self.rng.randrange(len(ORDER))]
        p.kkum_dream_day = self.day_no

    def kkum_has_dream(self, p):
        d = getattr(p, "kkum_dream", None)
        if not d or getattr(p, "kkum_dream_day", -9) < self.day_no - 1:
            return None
        return d

    def kkum_today(self, p):
        return getattr(p, "kkum_omen", None) if getattr(p, "kkum_omen_day", None) == self.day_no else None

    def kkum_can(self, p):
        """해몽을 청할 만한 곁의 아는 주민 id."""
        if not self.kkum_has_dream(p) or self.dark >= B["kkum.dark"]:
            return None
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _cmd_hm_ask(self, p, msg):
        d = self.kkum_has_dream(p)
        if not d:
            return p.say("간밤에 꾼 꿈이 없다. 푹 자고 나면 꿈을 꾼다.")
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or dist(o.x, o.y, p.x, p.y) > B["kkum.reach"]:
            return p.say("꿈 이야기를 들어 줄 이웃이 곁에 없다.")
        if self.dark >= B["kkum.dark"]:
            return p.say("꿈 이야기는 날 밝을 때 하는 거다.")
        what, line = DREAMS[d]
        p.kkum_dream = None
        p.kkum_omen = d
        p.kkum_omen_day = self.day_no
        p.kkum_asked = getattr(p, "kkum_asked", 0) + 1
        p.kkum_pig_got = False
        if d == "용":
            p.joy = max(getattr(p, "joy", 0.0), B["kkum.dragon_joy"])
        elif d == "이" and hasattr(self, "_mom_set"):
            self._mom_set(p, self.fatigue_of(p) + B["kkum.tooth_tired"])
        p.say(f"{o.name}에게 간밤의 {what} 이야기를 했다. {o.name}: \"{line}\"", "bad" if d == "이" else "good")
        return True

    def kkum_fish_bonus(self, p):
        """wolcheok.wc_catch: 물고기 꿈을 꾼 날은 더 큰 놈이 문다."""
        return B["kkum.fish_cm"] if self.kkum_today(p) == "물고기" else 0.0

    def kkum_find(self, p, r):
        """gathering: 돼지 꿈을 꾼 날 처음 채집에서 조가비."""
        if self.kkum_today(p) != "돼지" or getattr(p, "kkum_pig_got", True):
            return
        p.kkum_pig_got = True
        n = int(B["kkum.pig_shells"])
        if n <= 0:
            return
        p.inv["조가비"] = p.inv.get("조가비", 0) + n
        p.say(f"흙 속에서 반짝이는 조가비 {n}개가 나왔다! 돼지 꿈이 맞았다.", "good")
