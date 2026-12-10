"""젓갈 (이백열아홉째 장 "젓갈").

- 젓독(레시피, place "jeotdok", 토기 2 + 돌 2): 그늘에 묻어 두는 큰 독.
- 젓 담그기(jeot_put{id}): 소금 1에 물고기 B["jeot.fish"] (없으면 다슬기 B["jeot.snail"], 참게 B["jeot.crab"])를 켜켜이 절여 넣는다.
  독 inv "삭힘"(남은 초)이 B["jeot.days"]일치로 차고, 여름엔 B["jeot.summer"]배 빨리, 겨울엔 B["jeot.winter"]배로 삭는다.
  다 삭으면 inv "젓"에 젓갈 B["jeot.yield"]이 괸다. 독 하나엔 한 번에 한 독만.
- 젓 뜨기(jeot_take{id}): 다 삭은 젓갈을 떠 온다 (독 주인만).
- 젓갈은 상하지 않는다. 그냥 먹으면 짜기만 하지만, **밥도둑**: 쌀밥·보리밥·콩조밥·조 죽을 먹을 때 가방에 젓갈이 있으면
  한 숟갈(1) 곁들여 배가 B["jeot.rice"] 더 부르고 기쁘다 (items._eat → jeot_side).
- 김장할 때 젓갈이 있으면 하나를 넣어 김치가 B["jeot.kimchi"]포기 더 나온다 (kimchi → jeot_kimchi).
- 기록: jeot_built, jeot_puts, jeot_takes, jeot_got, jeot_rice, jeot_kimchi.
"""
from ..config import B
from ..terrain import dist, CYCLE

JAR = "젓독"
JEOT = "젓갈"
RICE = ("쌀밥", "보리밥", "콩조밥", "조 죽")


class JeotgalSystem:
    COMMANDS = {
        "jeot_put": ("_cmd_jeot_put", True),
        "jeot_take": ("_cmd_jeot_take", True),
    }

    def _jeot_jar(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != JAR or dist(p.x, p.y, s.x, s.y) > B["jeot.reach"]:
            return None
        return s

    def jeot_built(self, p, name):
        if name == JAR:
            p.jeot_built = getattr(p, "jeot_built", 0) + 1
            p.say("그늘진 땅을 파고 젓독을 묻었다. 소금과 물고기를 켜켜이 절여 넣으면 삭아서 젓갈이 된다.", "good")

    def _cmd_jeot_put(self, p, msg):
        s = self._jeot_jar(p, msg)
        if not s:
            return p.say("젓독 곁에 서야 한다.")
        if s.inv.get("삭힘", 0) > 0 or s.inv.get("젓", 0) > 0:
            return p.say("젓독에 이미 젓이 들어 있다. 다 삭으면 떠내고 새로 담그자.")
        if not p.has("소금"):
            return p.say("젓을 절일 소금이 있어야 한다.")
        for item, key in (("물고기", "jeot.fish"), ("다슬기", "jeot.snail"), ("참게", "jeot.crab")):
            n = int(B[key])
            if p.inv.get(item, 0) >= n:
                break
        else:
            return p.say(f"젓감이 모자라다: 물고기 {int(B['jeot.fish'])}마리나 다슬기 {int(B['jeot.snail'])}, 참게 {int(B['jeot.crab'])}마리.")
        p.take("소금")
        p.take(item, n)
        s.inv["삭힘"] = round(B["jeot.days"] * CYCLE, 1)
        s.inv["젓"] = 0
        self.structs_changed = True
        p.jeot_puts = getattr(p, "jeot_puts", 0) + 1
        p.say(f"{item}을(를) 소금에 켜켜이 절여 젓독에 담고 뚜껑을 덮었다. {B['jeot.days']:.0f}날쯤 삭히면 젓갈이 된다 (여름엔 빨리, 겨울엔 더디 삭는다).", "good")

    def _cmd_jeot_take(self, p, msg):
        s = self._jeot_jar(p, msg)
        if not s:
            return p.say("젓독 곁에 서야 한다.")
        if s.owner and s.owner != p.id:
            return p.say("남의 젓독이다.")
        n = int(s.inv.get("젓", 0))
        if n <= 0:
            left = s.inv.get("삭힘", 0)
            return p.say(f"아직 덜 삭았다 (반나절 {left / (CYCLE / 2):.0f}번쯤 더)." if left > 0 else "젓독이 비었다. 소금과 물고기로 젓을 담그자.")
        got = p.add(JEOT, n)
        if got <= 0:
            return p.say("가방이 꽉 찼다.")
        s.inv["젓"] = n - got
        if s.inv["젓"] <= 0:
            s.inv.pop("젓", None)
            s.inv.pop("삭힘", None)
        self.structs_changed = True
        p.jeot_takes = getattr(p, "jeot_takes", 0) + 1
        p.jeot_got = getattr(p, "jeot_got", 0) + got
        p.out.append({"k": "got", "m": f"+젓갈 {got}", "item": JEOT})
        p.say("뚜껑을 여니 곰삭은 젓갈 냄새가 훅 올라온다. 짭조름한 밥도둑이다. 밥 먹을 때 곁들이자.", "good")

    def jeot_side(self, p, item):
        """items._eat: 밥을 먹을 때 젓갈 한 숟갈. 더 부른 배를 돌려준다."""
        if item not in RICE or not p.has(JEOT):
            return 0.0
        p.take(JEOT)
        p.jeot_rice = getattr(p, "jeot_rice", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["jeot.joy"])
        if p.jeot_rice <= 2:
            p.say("밥 위에 젓갈을 한 점 얹었다. 짭조름한 맛에 밥 한 그릇이 뚝딱. 배가 한결 든든하다.", "good")
        return B["jeot.rice"]

    def jeot_kimchi(self, p):
        """kimchi 김장: 젓갈이 있으면 하나 넣어 김치가 더 나온다."""
        if not p.has(JEOT):
            return 0
        p.take(JEOT)
        p.jeot_kimchi = getattr(p, "jeot_kimchi", 0) + 1
        p.say("양념에 젓갈을 넣어 버무렸다. 김칫소가 감칠맛 나고 넉넉하다.", "good")
        return int(B["jeot.kimchi"])

    def _step_jeotgal(self, dt):
        self._jeot_acc = getattr(self, "_jeot_acc", 0.0) + dt
        if self._jeot_acc < 5.0:
            return
        step, self._jeot_acc = self._jeot_acc, 0.0
        rate = B["jeot.summer"] if self.season == "여름" else B["jeot.winter"] if self.season == "겨울" else 1.0
        for s in self.structs.values():
            if s.kind != JAR or s.inv.get("삭힘", 0) <= 0:
                continue
            s.inv["삭힘"] = round(max(0.0, s.inv["삭힘"] - step * rate), 1)
            if s.inv["삭힘"] <= 0:
                s.inv["젓"] = int(B["jeot.yield"])
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.alive and o.present and not o.bot:
                    o.say("젓독의 젓이 곰삭았다. 가서 젓갈을 떠 오자.", "good")
