"""메밀꽃 (백아흔째 장 "메밀꽃").

- 여름·가을 풀숲을 뜯다 보면 B["memil.find"] 확률로 세모난 들메밀 낟알(**메밀** 3)을 훑는다.
- 밭에 메밀을 뿌린다 (farming CROPS "메밀"): 자람이 B["memil.time_mult"]배 시간이라 빨리 여문다. 늦여름에 뿌려도 첫서리 전에 거둔다.
  척박한 땅에서도 잘 되고(땅심을 B["memil.soil"]만 쓴다) 거두면 낟알이 그대로 씨가 된다.
- 꽃필 때(자람 B["memil.bloom_from"]~B["memil.bloom_to"]) 하얀 메밀꽃 밭 B["memil.bee_r"]m 안 벌통엔 꿀이 B["memil.bee"]배 빨리 고인다 (memil_bee).
  메밀꽃 핀 밭 곁에 서면 하루 한 번 달밤 메밀밭을 바라보며 마음이 놓인다 (memil_view, 밤이면 소금을 뿌린 듯).
- 메밀 2 → 맷돌에 갈면 메밀가루 2. 메밀가루 2 → 메밀묵 3 (토기, 불), 메밀가루 1 + 배추 1 → 메밀전 2 (불).
- 기록: memil_found, memil_harvests, memil_views.
"""
from ..config import B
from ..terrain import dist

GRAIN = "메밀"


class MemilSystem:
    COMMANDS = {
        "memil_view": ("_cmd_memil_view", True),
    }

    def memil_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season not in ("여름", "가을") or self.rng.random() >= B["memil.find"]:
            return False
        if p.add(GRAIN, 3) <= 0:
            return False
        p.memil_found = getattr(p, "memil_found", 0) + 1
        p.out.append({"k": "got", "m": "+메밀 3", "item": GRAIN})
        if p.memil_found <= 2:
            p.say("풀숲에 붉은 줄기, 세모난 까만 낟알... 들메밀이다! 훑어 담았다. 밭에 뿌리면 금세 여문다.", "good")
        return True

    def memil_blooming(self, s):
        if s.kind != "밭" or not s.inv.get(GRAIN) or self.season == "겨울":
            return False
        g = s.inv.get("자람", 0)
        return B["memil.bloom_from"] <= g < B["memil.bloom_to"]

    def memil_bee(self, box):
        r = B["memil.bee_r"]
        for s in self.fields():
            if self.memil_blooming(s) and dist(s.x, s.y, box.x, box.y) <= r:
                return B["memil.bee"]
        return 1.0

    def _cmd_memil_view(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or not self.memil_blooming(s) or dist(p.x, p.y, s.x, s.y) > B["memil.view_r"]:
            return p.say("하얀 메밀꽃이 핀 밭 곁이어야 한다.")
        if getattr(p, "memil_view_day", -1) == self.day_no:
            return p.say("오늘은 벌써 메밀꽃밭을 실컷 바라보았다.")
        p.memil_view_day = self.day_no
        p.memil_views = getattr(p, "memil_views", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["memil.joy"])
        p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["memil.stamina"])
        if self.dark > 0.5:
            msg = "달빛 아래 메밀밭이 소금을 뿌린 듯 하얗다. 숨이 막힐 만큼 고요하다. 지난 삶의 고단함이 멀게 느껴진다."
        else:
            msg = "바람이 지날 때마다 하얀 메밀꽃이 물결친다. 벌들이 잉잉 날아든다. 밤에 보면 더 곱다던데."
        p.say(msg, "good")
