"""강정 (이백아흔일곱째 장 "강정").

- **강정**(레시피, 조청 1 + 쌀 2, 불 곁, 한 번에 4개): 쌀을 튀겨 조청에 버무려 굳힌 바삭한 과자. 상하지 않는다 (keep).
- 먹으면 배가 조금 차고(items.json), 기운이 B["gang.stamina"] 돋는다: 먼 길 품에 넣고 다니는 길양식 (food "gangjeong").
- 설날(is_seol) 이웃에게 건네면 (social._give → gang_gift) 한 해 한 사람에 한 번, 둘 다 크게 기쁘고
  주민이면 정이 든다 (helped +B["gang.helped"]). "올 한 해 달콤하게."
- 기록: gang_made(만든 판), gang_eaten, gang_gifts(설날 건넨 수).
"""
from ..config import B

GANG = "강정"


class GangjeongSystem:
    COMMANDS = {}

    def gang_made_note(self, p, name):
        """crafting 끝에서 부른다."""
        if name == GANG:
            p.gang_made = getattr(p, "gang_made", 0) + 1

    def gang_eat(self, p):
        p.gang_eaten = getattr(p, "gang_eaten", 0) + 1
        p.stamina = min(100.0, p.stamina + B["gang.stamina"])

    def gang_gift(self, p, o, item):
        """social._give: 설날 강정."""
        if item != GANG or not self.is_seol():
            return
        yr = self.seol_year()
        got = getattr(p, "gang_to", None) or {}
        if got.get(str(o.id)) == yr:
            return
        got[str(o.id)] = yr
        p.gang_to = got
        p.gang_gifts = getattr(p, "gang_gifts", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["gang.joy"])
        o.joy = max(getattr(o, "joy", 0.0), B["gang.joy"])
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["gang.helped"])
        else:
            o.out.append({"k": "good", "m": f"설날 {self.label_for(o, p)}이(가) 바삭한 강정을 건넨다. \"올 한 해 달콤하게 지내시라고.\""})
        p.say(f"설날 {self.label_for(p, o)}에게 강정을 건넸다. \"올 한 해 달콤하게!\" 바삭 깨무는 소리에 둘 다 웃었다.", "good")
