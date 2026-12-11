"""밥 한 술 (이백여든일곱째 장 "밥 한 술").

- 배가 고프면(허기 B["hs.hungry"] 아래) 곁(3.5m)의 이웃에게 "밥 한 술만…" 청한다 (명령 hs_ask{id}). 한 사람에게 하루 한 번.
  주민(봇)은 먹을 것이 있으면 바로 하나 나눠 준다. 사람에게는 청이 가고(out), 그이가 먹을 것을 건네면 된다.
- 배고플 때 먹을 것을 받으면 **은혜**가 남는다 (hs_owe: 준 사람 id → 수). 나중에 그 사람에게 먹을 것을 건네면 은혜를 갚는다:
  둘 다 기쁘고 (B["hs.joy"]), 주민이면 크게 고마워한다 (helped +B["hs.helped"]) (hs_repaid).
- 배고픈 이를 먹인 사람은 hs_fed가 는다.
- 기록: hs_asked, hs_fed, hs_repaid, hs_owe.
"""
from ..config import B, ITEMS
from ..terrain import dist

NOT_FOOD = ("생고기", "독버섯")


def _food(it):
    return bool((ITEMS.get(it) or {}).get("food")) and it not in NOT_FOOD


class BapsulSystem:
    COMMANDS = {"hs_ask": ("_cmd_hs_ask", True)}

    def hs_owes(self, p):
        return {k: v for k, v in (getattr(p, "hs_owe", None) or {}).items() if v > 0}

    def _cmd_hs_ask(self, p, msg):
        o = self._person_near(p, msg.get("id"), 3.5)
        if not o or o.downed or not o.alive:
            return p.say("곁에 있는 이웃에게 청한다.")
        if p.hunger >= B["hs.hungry"]:
            return p.say("아직 견딜 만하다. 정말 배고플 때 청하자.")
        asked = getattr(p, "hs_day", None) or {}
        if asked.get(str(o.id)) == self.day_no:
            return p.say(f"오늘은 벌써 {self.label_for(p, o)}에게 청했다. 또 청하기는 염치없다.")
        asked[str(o.id)] = self.day_no
        p.hs_day = asked
        p.hs_asked = getattr(p, "hs_asked", 0) + 1
        o.known.add(p.id)
        p.known.add(o.id)
        if o.bot:
            food = None if o.bot.role == "thief" else next((k for k in o.inv if o.inv[k] > 0 and _food(k)), None)
            if not food:
                return p.say(f"\"밥 한 술만…\" {self.label_for(p, o)}이(가) 빈 주머니를 털어 보이며 미안해한다.", "info")
            p.say(f"\"밥 한 술만…\" {self.label_for(p, o)}이(가) \"어이구, 굶으면 안 되지\" 하며 {food}을(를) 쥐여 준다.", "good")
            self._give(o, p.id, food)
            return True
        o.out.append({"k": "info", "m": f"{self.label_for(o, p)}이(가) 허기진 얼굴로 \"밥 한 술만…\" 청한다. 먹을 것을 건네면 은혜로 기억한다."})
        p.say(f"{self.label_for(p, o)}에게 \"밥 한 술만…\" 청했다.", "info")
        return True

    def hs_gift(self, p, o, item):
        """social._give: p가 o에게 item을 건넸다."""
        if not _food(item):
            return
        owe = getattr(p, "hs_owe", None) or {}
        if owe.get(str(o.id), 0) > 0:   # 은혜 갚기
            owe[str(o.id)] -= 1
            if owe[str(o.id)] <= 0:
                owe.pop(str(o.id))
            p.hs_owe = owe
            p.hs_repaid = getattr(p, "hs_repaid", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["hs.joy"])
            o.joy = max(getattr(o, "joy", 0.0), B["hs.joy"])
            if o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["hs.helped"])
            else:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) \"그때 밥 한 술 고마웠소\" 하며 {item}을(를) 건넨다. 은혜를 잊지 않았구나."})
            p.say(f"배고플 때 {self.label_for(p, o)}에게 얻어먹은 은혜를 {item}(으)로 갚았다. 마음이 든든하다.", "good")
            return
        if o.hunger < B["hs.hungry"]:   # 배고픈 이를 먹였다 → 은혜가 남는다
            p.hs_fed = getattr(p, "hs_fed", 0) + 1
            oo = getattr(o, "hs_owe", None) or {}
            oo[str(p.id)] = oo.get(str(p.id), 0) + 1
            o.hs_owe = oo
