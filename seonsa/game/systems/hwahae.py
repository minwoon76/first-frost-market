"""화해 (이백여든아홉째 장 "화해").

- 훔치거나 때려서 이웃(주민)이 언짢아하면(bot.memory_bad) 곁(3.5m)에서 고개 숙여 사과한다 (명령 hw_sorry{id, item}).
  먹을 것·술이나 **훔친 물건**을 내민다 (그 물건은 상대에게 간다). 사과는 B["hw.rest"]초에 한 번.
  - 앙금이 B["hw.reduce"]만큼 풀린다. 훔쳤던 물건을 돌려주면 B["hw.return"]만큼 더 풀리고 훔친 목록(stolen_goods)에서 지운다.
  - 막걸리를 내밀면 "술 한 잔에 털어 버리자" 하나 더 풀린다.
  - 앙금이 다 풀리면 화해: 둘 다 기쁘고 (B["hw.joy"]), 수배 중이었으면 수배도 풀린다 (hw_made).
- 사람에게도 사과할 수 있다: 물건이 건너가고 사과가 전해진다. 훔쳤던 물건을 돌려주면 수배가 풀린다.
- view me.hwGrudge: 나를 언짢아하는 주민 id들 (화면에 "사과하기" 단추).
- 기록: hw_sorry, hw_made.
"""
from ..config import B, ITEMS
from ..terrain import dist


def _offer_ok(item):
    f = (ITEMS.get(item) or {}).get("food")
    return bool(f) and item not in ("생고기", "독버섯")


class HwahaeSystem:
    COMMANDS = {"hw_sorry": ("_cmd_hw_sorry", True)}

    def hw_grudges(self, p):
        """나를 언짢아하는 주민 id (곁 120m 안)."""
        if p is None:
            return []
        return [o.id for o in self.people.values() if o.bot and o.alive and o.present and o.bot.role != "thief"
                and o.bot.memory_bad.get(p.id, 0) > 0 and dist(o.x, o.y, p.x, p.y) <= 120]

    def _cmd_hw_sorry(self, p, msg):
        o = self._person_near(p, msg.get("id"), 3.5)
        if not o or o.downed or not o.alive:
            return p.say("사과할 사람 곁으로 가자.")
        item = msg.get("item")
        if not item or not p.has(item):
            return p.say("빈손으로는 염치가 없다. 먹을 것이나 술, 훔쳤던 물건을 들고 가자.")
        stolen = list(getattr(p, "stolen_goods", None) or [])
        returning = item in stolen
        if not returning and not _offer_ok(item):
            return p.say("사과의 뜻으로는 먹을 것이나 술을 내밀자.")
        if self.t < getattr(p, "hw_until", 0.0):
            return p.say("방금 사과했다. 조금 있다가 다시 찾아가자.")
        bad = o.bot.memory_bad.get(p.id, 0) if o.bot else None
        if o.bot and bad <= 0 and not returning:
            return p.say(f"{self.label_for(p, o)}은(는) 나를 탓할 게 없다고 웃는다.")
        if o.add(item) <= 0 and not o.bot:
            return p.say("상대가 더 들 수 없다.")
        # 재미 시험: 주민 짐이 꽉 차 "상대가 더 들 수 없다" 로 사과를 19번 못 했다 → 주민은 그 자리에서 받아 먹는다 (마음만 받는다)
        p.take(item)
        p.hw_until = self.t + B["hw.rest"]
        p.hw_sorry = getattr(p, "hw_sorry", 0) + 1
        o.known.add(p.id)
        p.known.add(o.id)
        if returning:
            stolen.remove(item)
            p.stolen_goods = stolen
        if o.bot:
            cut = B["hw.reduce"] + (B["hw.return"] if returning else 0) + (1 if item == "막걸리" else 0)
            left = max(0, bad - int(cut))
            if left:
                o.bot.memory_bad[p.id] = left
            else:
                o.bot.memory_bad.pop(p.id, None)
            if left:
                p.say(f"{self.label_for(p, o)}에게 고개 숙여 사과하며 {item}을(를) 내밀었다. \"…두고 봅시다.\" 아직 앙금이 남았다.", "info")
                return True
            return self._hw_made(p, o, item)
        if returning and self.wanted(p):
            return self._hw_made(p, o, item)
        o.out.append({"k": "info", "m": f"{self.label_for(o, p)}이(가) 고개 숙여 사과하며 {item}을(를) 내민다. \"지난번엔 미안했소.\""})
        p.say(f"{self.label_for(p, o)}에게 고개 숙여 사과하며 {item}을(를) 건넸다.", "info")
        return True

    def _hw_made(self, p, o, item):
        p.hw_made = getattr(p, "hw_made", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["hw.joy"])
        o.joy = max(getattr(o, "joy", 0.0), B["hw.joy"])
        freed = self.wanted(p)
        if freed:
            p.wanted_until = 0.0
        if not o.bot:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) {item}을(를) 내밀며 머리를 숙인다. 앙금을 털고 화해했다."})
        cup = " 막걸리 한 사발씩 나눠 마시며" if item == "막걸리" else ""
        p.say(f"{self.label_for(p, o)}에게 진심으로 사과했다.{cup} \"됐소, 다 지난 일이오.\" 화해했다!" + (" 수배도 풀렸다." if freed else ""), "good")
        return True
