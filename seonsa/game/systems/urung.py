"""우렁이 (백여든아홉째 장 "우렁이").

- 봄·여름·가을, 물이 찬 논(물 ≥ B["urung.wet"]) 곁이나 얕은 강가에서 진흙을 더듬어 우렁이를 줍는다
  (urung_pick, B["urung.time"]초, B["urung.chance"] 확률로 1~2마리).
- 우렁이 논(urung_set{id}): 내 논에 우렁이를 풀어 놓으면 우렁이가 어린 김을 갉아 먹어 김이 B["urung.kim"]배로만 돋는다.
  논을 거둬도 우렁이는 남는다 (_clear_field 가 지키는 칸).
- 우렁각시(urung_jar{id}): 내 물독에 우렁이를 넣어 두면, 아침(해 뜬 뒤 B["urung.morning"] 안)에 독 곁 B["urung.home_r"]m 안에서
  눈을 뜬 날엔 B["urung.gaksi"] 확률로 누가 차려 둔 따뜻한 "우렁각시 밥상"이 놓여 있다. 하루 한 번만.
- 우렁이 2 + 된장 1을 토기에 끓이면 우렁 된장국 2 (레시피).
- 기록: urung_got, urung_paddies, urung_jars, urung_gaksi.
"""
from ..config import B
from ..terrain import CYCLE, dist

SNAIL = "우렁이"
MEAL = "우렁각시 밥상"


class UrungSystem:
    COMMANDS = {
        "urung_pick": ("_cmd_urung_pick", True),
        "urung_set": ("_cmd_urung_set", True),
        "urung_jar": ("_cmd_urung_jar", True),
    }

    def urung_paddy(self, p):
        r = B["urung.reach"]
        for s in self.structs.values():
            if s.kind == "논" and s.inv.get("물", 0) >= B["urung.wet"] and dist(p.x, p.y, s.x, s.y) <= r:
                return s
        return None

    def urung_kim(self, s):
        return B["urung.kim"] if s.inv.get(SNAIL) else 1.0

    def _cmd_urung_pick(self, p, msg):
        if self.season == "겨울":
            return p.say("우렁이는 겨울이면 진흙 깊이 들어가 잠을 잔다. 봄이 오면 줍자.")
        if not (self.urung_paddy(p) or self.muk_water(p)):
            return p.say("우렁이는 물 찬 논이나 얕은 강가 진흙에 산다.")
        if self.dark > 0.6 and getattr(p, "torch", 0) <= 0:
            return p.say("깜깜해서 진흙 바닥이 안 보인다.")
        self._set_action(p, "urung", B["urung.time"], {})

    def _finish_urung(self, p, a):
        if not (self.urung_paddy(p) or self.muk_water(p)):
            return
        if self.rng.random() >= B["urung.chance"]:
            return p.say("진흙을 한참 더듬었지만 빈 껍데기만 나왔다. 다시 찾아보자.")
        got = p.add(SNAIL, 1 + (self.rng.random() < 0.5))
        if not got:
            return p.say("가방이 꽉 차서 우렁이를 담을 데가 없다.")
        p.urung_got = getattr(p, "urung_got", 0) + got
        p.out.append({"k": "got", "m": f"+우렁이 {got}", "item": SNAIL})
        tip = " 논에 풀면 김을 갉아 먹고, 물독에 넣어 두면... 옛이야기가 하나 있다." if p.urung_got <= got else ""
        p.say(f"진흙 속에서 동글동글한 우렁이 {got}마리를 건졌다. 뚜껑을 꼭 닫고 웅크린다.{tip}", "good")

    def _urung_struct(self, p, msg, kind):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != kind or dist(p.x, p.y, s.x, s.y) > B["urung.reach"]:
            return None
        return s

    def _cmd_urung_set(self, p, msg):
        s = self._urung_struct(p, msg, "논")
        if not s:
            return p.say("논 곁에 서야 한다.")
        if not self.may_use(p, s):
            return p.say("남의 논이다.")
        if s.inv.get(SNAIL):
            return p.say("이 논엔 벌써 우렁이가 산다.")
        if not p.has(SNAIL):
            return p.say("우렁이가 없다. 물 찬 논이나 강가 진흙에서 줍자.")
        p.take(SNAIL, 1)
        s.inv[SNAIL] = 1
        s.inv.pop("김", None)
        self.structs_changed = True
        p.urung_paddies = getattr(p, "urung_paddies", 0) + 1
        p.say("논물에 우렁이를 풀었다. 바닥을 슬금슬금 기며 어린 김 싹을 갉아 먹는다. 이제 김이 잘 안 돋는다.", "good")

    def _cmd_urung_jar(self, p, msg):
        s = self._urung_struct(p, msg, "물독")
        if not s:
            return p.say("물독 곁에 서야 한다.")
        if s.owner != p.id:
            return p.say("내 물독이어야 한다.")
        if s.inv.get(SNAIL):
            return p.say("이 물독엔 벌써 우렁이가 산다.")
        if not p.has(SNAIL):
            return p.say("우렁이가 없다.")
        p.take(SNAIL, 1)
        s.inv[SNAIL] = 1
        self.structs_changed = True
        p.urung_jars = getattr(p, "urung_jars", 0) + 1
        p.say("커다란 우렁이 한 마리를 물독에 넣었다. 물속에서 가만히 이쪽을 보는 것 같다. \"우리 집에 잘 왔다.\"", "good")

    def _step_urung(self, dt):
        if self.tod >= CYCLE * B["urung.morning"]:
            return
        today = self.day_no
        done = self.__dict__.setdefault("_urung_day", {})
        for s in self.jars():
            if not s.inv.get(SNAIL) or done.get(s.id) == today:
                continue
            o = self.people.get(s.owner)
            if not o or not o.alive or not getattr(o, "active", True) or dist(o.x, o.y, s.x, s.y) > B["urung.home_r"]:
                continue
            done[s.id] = today
            if self.rng.random() >= B["urung.gaksi"]:
                continue
            if not o.add(MEAL, 1):
                continue
            o.urung_gaksi = getattr(o, "urung_gaksi", 0) + 1
            o.out.append({"k": "got", "m": f"+{MEAL}", "item": MEAL})
            o.say("눈을 뜨니 물독 곁에 누가 차려 둔 따뜻한 밥상이 놓여 있다! 김이 모락모락... 물독 속 우렁이가 시치미를 뗀다.", "good")
