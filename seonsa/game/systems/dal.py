"""보름달 (백쉰한째 장 "보름달").

- 달은 B["moon.cycle"]일마다 차고 이운다 (moon_phase: 0 그믐 → 0.5 보름 → 1 그믐). 보름 밤엔 땅이 훤하다 (그림).
- 보름 밤, 구름 없는 하늘 아래 집 밖에서 달맞이(dal_wish): 두 손 모아 소원을 빈다. 보름마다 한 번.
  기쁨 B["moon.joy"], 이튿날 해 질 때까지(B["moon.days"]일) 달님 기운으로 채집·만들기가 B["moon.speed"]배로 빠르다 (moon_speed).
  곁(B["moon.reach"]m)에서 함께 빈 이웃이 있으면 둘 다 기쁨이 더 오른다.
- 기록: dal_wishes, dal_with(함께 빈 이웃 수), dal_full(소원 빈 보름의 날).
"""
from ..config import B
from ..terrain import CYCLE, dist


class DalSystem:
    COMMANDS = {
        "dal_wish": ("_cmd_dal_wish", True),
    }

    def moon_phase(self, day=None):
        n = max(2, int(B["moon.cycle"]))
        return ((day if day is not None else self.day_no) % n) / n

    def full_moon(self, day=None):
        n = max(2, int(B["moon.cycle"]))
        return (day if day is not None else self.day_no) % n == n // 2

    def moon_speed(self, p, dur=None):
        if p.bot or self.t >= getattr(p, "dal_until", 0.0):
            return 1.0
        return B["moon.speed"]

    def _cmd_dal_wish(self, p, msg):
        if not self.full_moon():
            return p.say("오늘은 보름이 아니다. 달이 둥글게 차는 밤을 기다리자.")
        if self.dark < 0.6:
            return p.say("아직 달이 뜨지 않았다. 밤이 되면 빌자.")
        if self.weather in ("rain", "storm", "cloudy"):
            return p.say("구름이 달을 가렸다. 걷히길 기다리자.")
        if self.in_shelter(p.x, p.y):
            return p.say("지붕 밑에선 달이 안 보인다. 밖으로 나가 달을 보자.")
        if getattr(p, "dal_full", None) == self.day_no:
            return p.say("오늘 밤 소원은 이미 빌었다.")
        p.dal_full = self.day_no
        p.dal_wishes = getattr(p, "dal_wishes", 0) + 1
        p.dal_until = self.t + B["moon.days"] * CYCLE
        p.joy = max(getattr(p, "joy", 0.0), B["moon.joy"])
        mates = [o for o in self.people.values() if o is not p and o.alive and o.present and dist(o.x, o.y, p.x, p.y) <= B["moon.reach"]
                 and getattr(o, "dal_full", None) == self.day_no]
        for o in mates:
            o.joy = max(getattr(o, "joy", 0.0), B["moon.joy"] * 1.3)
            if o.active:
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}도 곁에서 보름달에 소원을 빈다. 마음이 든든하다."})
        if mates:
            p.dal_with = getattr(p, "dal_with", 0) + len(mates)
            p.joy = max(p.joy, B["moon.joy"] * 1.3)
        p.say("둥근 보름달을 올려다보며 두 손 모아 소원을 빌었다. 마음이 환해진다. 내일은 일이 술술 풀릴 것 같다." + (" 이웃과 함께라 더 좋다." if mates else ""), "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 보름달에 소원을 빈다.", p.x, p.y)
