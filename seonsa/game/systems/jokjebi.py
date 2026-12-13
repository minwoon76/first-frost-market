"""족제비 (이백마흔아홉째 장 "족제비").

- B["jjok.from_day"]일째부터 밤이 오면(해 질 녘 한 번) 닭이나 알이 든 닭장마다 B["jjok.chance"] 확률로 족제비가 든다.
  - 곁(B["jjok.dog_r"]m)에 배부른 내 개가 있으면 짖어 쫓는다 (jjok_dog).
  - 닭장에 족제비 덫을 놓아 두었으면 덫에 걸린다: 닭장 주인에게 족제비 털 (덫은 다시 놓아야 한다).
  - 아니면 알 하나, 알이 없으면 닭 한 마리를 물어 간다. 닭장 inv "족제비" = 든 날 (아침에 발자국이 남는다).
- 족제비 덫(레시피, 나뭇가지 4 + 끈 2 + 돌 1): 닭장 곁에서 놓는다 (명령 jjok_set{닭장 id}, 닭장 inv "덫").
- 족제비 털 + 나뭇가지 → 황모붓: 족제비 꼬리털로 맨 붓. 붓 대신 쓰고 값이 비싸다.
- 기록: jjok_raids(당한 수), jjok_lost(잃은 닭·알), jjok_caught(덫에 잡은 수), jjok_dog(개가 쫓은 수), jjok_sets.
"""
from ..config import B
from ..terrain import dist

COOP = "닭장"
TRAP = "족제비 덫"
PELT = "족제비 털"


class JokjebiSystem:
    COMMANDS = {"jjok_set": ("_cmd_jjok_set", True)}

    def _step_jokjebi(self, dt):
        if not self.is_night or getattr(self, "_jjok_night", None) == self.night_index:
            return
        self._jjok_night = self.night_index
        if self.day_no < int(B["jjok.from_day"]):
            return
        for s in list(self.structs.values()):
            if s.kind == COOP and (s.inv.get("닭", 0) > 0 or s.inv.get("알", 0) > 0) and self.rng.random() < B["jjok.chance"]:
                self.jjok_raid(s)

    def jjok_raid(self, s):
        """족제비 한 마리가 닭장에 든다. 결과: "dog" / "trap" / "egg" / "hen"."""
        o = self.people.get(s.owner)
        if self.goo_honk(s, o, "족제비"):   # 거위 (geowi.py)
            return "goose"
        r = B["jjok.dog_r"]
        for g in self.dogs.values():
            if g.owner is not None and not self.dog_hungry(g) and dist(g.x, g.y, s.x, s.y) <= r:
                m = self.people.get(g.owner)
                if m:
                    m.jjok_dog = getattr(m, "jjok_dog", 0) + 1
                    if m.active:
                        m.say("한밤에 개가 닭장 쪽으로 컹컹 짖었다. 족제비가 꽁지 빠지게 달아났다.", "good")
                return "dog"
        if s.inv.get("덫", 0) > 0:
            s.inv.pop("덫", None)
            self.structs_changed = True
            if o:
                o.jjok_caught = getattr(o, "jjok_caught", 0) + 1
                got = o.add(PELT, 1)
                if not got:
                    s.inv[PELT] = s.inv.get(PELT, 0) + 1
                if o.active:
                    o.say("닭장 곁 덫이 탁 닫혔다. 족제비가 걸렸다! 누런 꼬리털이 곱다. 덫은 다시 놓아야 한다.", "good")
            return "trap"
        what = "egg" if s.inv.get("알", 0) > 0 else "hen"
        key = "알" if what == "egg" else "닭"
        s.inv[key] = s.inv.get(key, 0) - 1
        if s.inv[key] <= 0:
            s.inv.pop(key, None)
        s.inv["족제비"] = self.day_no
        self.structs_changed = True
        if o:
            o.jjok_raids = getattr(o, "jjok_raids", 0) + 1
            o.jjok_lost = getattr(o, "jjok_lost", 0) + 1
            if o.active:
                lost = "알 하나를" if what == "egg" else "닭 한 마리를"
                o.say(f"밤새 닭장이 푸드덕 시끄러웠다. 족제비가 {lost} 물어 갔다. 덫을 놓거나 개를 곁에 두자.", "warn")
        return what

    def _cmd_jjok_set(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != COOP or dist(s.x, s.y, p.x, p.y) > B["jjok.reach"]:
            return p.say("닭장 곁에서 덫을 놓는다.")
        if not self.may_use(p, s):
            return p.say("남의 닭장이다.")
        if s.inv.get("덫", 0) > 0:
            return p.say("덫은 벌써 놓여 있다.")
        if not p.has(TRAP):
            return p.say("족제비 덫이 없다. 나뭇가지 4, 끈 2, 돌 1로 엮자.")
        p.take(TRAP)
        s.inv["덫"] = 1
        self.structs_changed = True
        p.jjok_sets = getattr(p, "jjok_sets", 0) + 1
        p.say("닭장 쥐구멍 앞에 족제비 덫을 놓았다. 밤에 족제비가 들면 탁 걸린다.", "good")
