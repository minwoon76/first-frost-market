"""돼지 치기 (백넷째 장 "돼지 치기").

- 봄·여름에 멧돼지를 잡으면 B["pig.piglet"] 확률로 곁에 숨은 **멧돼지 새끼**를 데려온다 (animals → pig_piglet, 무덤 짐에 넣는다).
- **돼지우리**(Struct "돼지우리", place "pigpen": 나뭇가지 8, 끈 3, 돌도끼)에 새끼를 넣고(pig_put) 먹이를 주면(pig_feed:
  비지·도토리·열매·조·콩·버섯 B["pig.feed_cap"]까지) 자란다. 짐: "새끼" 수, "돼지" 수, "자람" 0~100, "먹이".
  먹이가 있으면 B["pig.grow"]초에 다 자라 돼지가 된다. 돼지·새끼는 B["pig.eat"]초마다 마리당 먹이 하나를 먹는다. 먹이가 없으면 안 자란다.
- 돼지가 둘 넘고 먹이가 있으면 B["pig.breed"]초마다 새끼를 하나 친다 (모두 B["pig.cap"]마리까지).
- 잡으면(pig_take) 생고기 B["pig.meat"], 가죽 1, 뼈 2. 마지막 한 쌍은 남기라고 일러 준다 (그래도 잡을 수는 있다).
- 비지·도토리 같은 먹고 남는 것이 고기가 된다: 두부(87장)·도토리묵(34장)과 이어진다.
- 기록: piglets_found, pigs_raised(다 자란 수), pig_born, pork(잡은 돼지 수).
"""
from ..config import B

PEN = "돼지우리"
FEEDS = ("비지", "도토리", "열매", "조", "콩", "버섯")


class PigpenSystem:
    COMMANDS = {
        "pig_put": ("_cmd_pig_put", True),
        "pig_feed": ("_cmd_pig_feed", True),
        "pig_take": ("_cmd_pig_take", True),
    }

    def init_pigpen(self):
        self._pig_acc = 0.0

    def pig_piglet(self, p, a, loot):
        if a.kind != "boar" or self.season not in ("봄", "여름") or self.rng.random() >= B["pig.piglet"]:
            return
        loot["멧돼지 새끼"] = 1
        p.piglets_found = getattr(p, "piglets_found", 0) + 1
        if not p.bot:
            p.say("덤불 속에서 줄무늬 새끼 한 마리가 꿀꿀거린다. 데려다 우리에서 기르자.", "good")

    def _pen(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != PEN:
            p.say("돼지우리 곁에서 한다.")
            return None
        if not self.may_use(p, s):
            p.say("남의 돼지우리다.")
            return None
        return s

    def _cmd_pig_put(self, p, msg):
        s = self._pen(p, msg)
        if not s:
            return False
        n = p.inv.get("멧돼지 새끼", 0)
        if n < 1:
            return p.say("넣을 새끼가 없다. 봄·여름 멧돼지 곁에 새끼가 숨어 있다.")
        room = int(B["pig.cap"]) - int(s.inv.get("새끼", 0)) - int(s.inv.get("돼지", 0))
        k = min(n, room)
        if k < 1:
            return p.say("우리가 꽉 찼다.")
        p.take("멧돼지 새끼", k)
        s.inv["새끼"] = s.inv.get("새끼", 0) + k
        self.structs_changed = True
        p.say(f"새끼 {k}마리를 우리에 넣었다. 먹이를 넉넉히 주면 쑥쑥 큰다.", "good")
        return True

    def _cmd_pig_feed(self, p, msg):
        s = self._pen(p, msg)
        if not s:
            return False
        cap = int(B["pig.feed_cap"])
        have = int(s.inv.get("먹이", 0))
        if have >= cap:
            return p.say("구유가 가득 찼다.")
        got = 0
        for f in FEEDS:
            while p.inv.get(f) and have + got < cap:
                p.take(f, 1)
                got += 1
        if not got:
            return p.say("먹일 것이 없다. 비지·도토리·열매·조·콩·버섯을 먹인다.")
        s.inv["먹이"] = have + got
        self.structs_changed = True
        p.pig_feeds = getattr(p, "pig_feeds", 0) + 1
        p.say(f"구유에 먹이 {got}을(를) 부었다. 꿀꿀대며 코를 박는다.", "good")
        return True

    def _cmd_pig_take(self, p, msg):
        s = self._pen(p, msg)
        if not s:
            return False
        if int(s.inv.get("돼지", 0)) < 1:
            return p.say("아직 다 자란 돼지가 없다.")
        s.inv["돼지"] -= 1
        if s.inv["돼지"] <= 0:
            del s.inv["돼지"]
        self.structs_changed = True
        got = {}
        for item, n in (("생고기", int(B["pig.meat"])), ("가죽", 1), ("뼈", 2)):
            g = max(0, p.add(item, n))
            got[item] = g
            if n - g > 0:
                self.graves_drop(p, item, n - g)
        p.pork = getattr(p, "pork", 0) + 1
        left = int(s.inv.get("돼지", 0))
        tip = " 한 쌍은 남겨야 새끼를 친다." if left < 2 else ""
        p.say(f"돼지 한 마리를 잡았다. 생고기 {int(B['pig.meat'])}, 가죽, 뼈.{tip}", "good")
        return True

    def graves_drop(self, p, item, n):
        from ..entities import Grave
        g = Grave.bundle(self.nid(), p.x, p.y, {item: n})
        self.graves[g.id] = g
        self.graves_changed = True

    def _step_pigpen(self, dt):
        self._pig_acc += dt
        if self._pig_acc < 5.0:
            return
        step, self._pig_acc = self._pig_acc, 0.0
        for s in self.structs.values():
            if s.kind != PEN:
                continue
            young, grown, food = int(s.inv.get("새끼", 0)), int(s.inv.get("돼지", 0)), float(s.inv.get("먹이", 0))
            if young + grown == 0 or food <= 0:
                continue
            s.inv["먹이"] = round(max(0.0, food - (young + grown) * step / B["pig.eat"]), 2)
            o = self.people.get(s.owner)
            if young:
                s.inv["자람"] = round(min(100.0, s.inv.get("자람", 0.0) + step / B["pig.grow"] * 100), 1)
                if s.inv["자람"] >= 100:
                    s.inv["돼지"] = grown + young
                    s.inv.pop("새끼", None)
                    s.inv.pop("자람", None)
                    self.structs_changed = True
                    if o:
                        o.pigs_raised = getattr(o, "pigs_raised", 0) + young
                        if o.active:
                            o.out.append({"k": "good", "m": f"우리의 새끼 {young}마리가 통통한 돼지가 되었다!", "x": s.x, "y": s.y})
            if grown >= 2 and young + grown < B["pig.cap"]:
                s.inv["품"] = s.inv.get("품", 0.0) + step
                if s.inv["품"] >= B["pig.breed"]:
                    s.inv["품"] = 0.0
                    s.inv["새끼"] = int(s.inv.get("새끼", 0)) + 1
                    self.structs_changed = True
                    if o:
                        o.pig_born = getattr(o, "pig_born", 0) + 1
                        if o.active:
                            o.out.append({"k": "good", "m": "돼지우리에 새끼가 태어났다!", "x": s.x, "y": s.y})
