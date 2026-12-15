"""백일 (팔백스물넷째 장 "백일").

- 아기(agi.py)가 태어나 B["bkl.days"]일이 되면 **백일**: 무사히 넘긴 고비를 기리며 떡을 빚어 이웃에게 나눈다.
  · **백설기**(가루 2, 시루·토기, 불): 티 없이 깨끗하게 자라라는 하얀 떡.
  · **팥경단**(가루 1 + 팥 1, 토기, 불): 붉은 팥고물이 나쁜 기운을 쫓는다.
- 나누기(bkl_share{id}): 곁(B["bkl.reach"]m) 이웃(사람·주민) 한 사람에게 백설기나 팥경단 하나. 같은 이에게는 한 번.
  받은 이는 떡을 얻고 기쁘며 아기 이름을 안다. 주민은 덕담을 한다.
- B["bkl.need"]집에 나누면 백일잔치가 끝난다: 아기 배가 가득 차고 부모(짝도) 기쁘다. 아기에게 백일 복이 깃들어
  그 뒤로 배 꺼지는 빠르기가 B["bkl.full"]배 (agi._step_agi 가 bkl_hunger_k 를 곱한다).
- 백 집에 나눠야 백 살 산다지만, 여기선 셋이면 된다.
- 기록: bkl_shared(나눈 이 id 목록), bkl_done, bkl_got.
"""
from ..config import B
from ..terrain import dist

CAKES = ("백설기", "팥경단")


class BaegilSystem:
    COMMANDS = {"bkl_share": ("_cmd_bkl_share", True)}

    def bkl_due(self, p):
        b = getattr(p, "baby", None)
        return bool(b) and self.baby_age(p) >= B["bkl.days"] and not b.get("bkl")

    def bkl_hunger_k(self, b):
        return B["bkl.full"] if b.get("bkl") else 1.0

    def _cmd_bkl_share(self, p, msg):
        b = getattr(p, "baby", None)
        if not b:
            return p.say("나눌 백일떡이 없다. 아기가 있어야 백일이다.") or True
        if b.get("bkl"):
            return p.say("백일잔치는 이미 치렀다.") or True
        if not self.bkl_due(p):
            return p.say(f"아직 백일이 안 됐다 ({self.baby_age(p)}/{int(B['bkl.days'])}일).") or True
        cake = next((c for c in CAKES if p.inv.get(c)), None)
        if not cake:
            return p.say("백설기나 팥경단을 먼저 빚자. 가루를 시루에 쪄 백설기, 팥고물을 묻혀 팥경단.") or True
        o = self.people.get(msg.get("id"))
        if not o or o is p or not o.alive or o.waiting_train or dist(o.x, o.y, p.x, p.y) > B["bkl.reach"]:
            return p.say("떡을 건넬 이웃이 곁에 없다.") or True
        given = b.setdefault("bkl_to", [])
        if o.id in given or o is self.spouse_of(p):
            return p.say(f"{self.label_for(p, o)}에게는 이미 나눴다. 다른 집에도 돌리자.") or True
        if o.add(cake, 1) <= 0:
            return p.say(f"{self.label_for(p, o)}의 가방이 꽉 찼다.") or True
        p.take(cake)
        given.append(o.id)
        p.bkl_shared = len(given)
        o.bkl_got = getattr(o, "bkl_got", 0) + 1
        o.joy = max(getattr(o, "joy", 0.0), B["mood.joy_secs"])
        p.known.add(o.id)
        o.known.add(p.id)
        if o.bot:
            o.say(f"아이고, {b['name']} 백일이에요? 백 살까지 무병장수하거라!")
        elif o.active:
            o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) {b['name']} 백일 {cake}을(를) 건넸다. 몽글몽글 따뜻하다."})
        left = int(B["bkl.need"]) - len(given)
        if left > 0:
            p.say(f"{self.label_for(p, o)}에게 {cake}을(를) 나눴다. \"{b['name']} 백일 축하해요!\" 앞으로 {left}집 더.", "good")
            return True
        b["bkl"] = True
        b["full"] = 100.0
        p.bkl_done = 1
        p.joy = max(getattr(p, "joy", 0.0), B["mood.joy_secs"] * 2)
        sp = self.spouse_of(p)
        if sp:
            sp.bkl_done = 1
            sp.joy = max(getattr(sp, "joy", 0.0), B["mood.joy_secs"] * 2)
            if sp.active and not sp.bot:
                sp.out.append({"k": "good", "m": f"{b['name']} 백일잔치를 마쳤다! 이웃들 덕담이 쌓였다."})
        p.say(f"{b['name']} 백일잔치를 마쳤다! 이웃마다 떡을 돌리고 덕담을 받았다. 아기가 방긋 웃는다. 백일 복이 깃들어 배가 덜 꺼진다.", "good")
        return True

    def bkl_view(self, p):
        """[백일인가, 못 줄 이 id 목록(나눈 이·짝), 나눌 집 수, 마쳤나, 나눈 수] — 아기가 없으면 None."""
        b = getattr(p, "baby", None)
        if not b:
            return None
        sp = self.spouse_of(p)
        return [1 if self.bkl_due(p) else 0, list(b.get("bkl_to", [])) + ([sp.id] if sp else []), int(B["bkl.need"]), 1 if b.get("bkl") else 0, len(b.get("bkl_to", []))]
