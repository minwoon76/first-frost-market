"""민들레 (오백열여섯째 장 "민들레").

- 봄 풀밭에서 풀을 뜯다 B["mdl.find"] 확률로 노란 **민들레**를, 여름엔 하얗게 센 **민들레 홀씨**를 꺾는다 (mdl_find, gathering).
- 민들레는 쌉싸름한 나물: 먹으면 배가 조금 차고, 배탈을 앓는 중이면 남은 앓을 때가 B["mdl.cure"]만큼 준다 (mdl_ate, items._eat).
- 민들레 홀씨는 소원을 빌며 후— 분다 (items._use → mdl_blow): 기쁨 B["mdl.joy"].
  곁(B["mdl.r"]m)에 아는 이웃이 있으면 홀씨가 코끝에 날아가 재채기하며 웃는다 (정 1).
- 기록: mdl_found, mdl_seeds, mdl_eaten, mdl_cured, mdl_wishes.
"""
from ..config import B
from ..terrain import dist

FLOWER = "민들레"
SEEDS = "민들레 홀씨"
WISHES = ("다시 지하철을 타고 집에 갈 수 있기를.", "올겨울 아무도 얼지 않기를.", "호랑이가 우리 마을을 비켜 가기를.",
          "이웃들이 오래오래 건강하기를.", "내일은 물고기가 잘 잡히기를.", "엄마한테 잘 지낸다고 전해지기를.",
          "밭에 콩이 주렁주렁 열리기를.", "언젠가 이곳이 진짜 집처럼 느껴지기를.")


class MindeulleSystem:
    def mdl_find(self, p, r):
        if p.bot or r.kind != "grass" or self.season not in ("봄", "여름") or self.rng.random() >= B["mdl.find"]:
            return False
        item = FLOWER if self.season == "봄" else SEEDS
        if p.add(item, 1) <= 0:
            return False
        p.out.append({"k": "got", "m": f"+{item}", "item": item})
        if item == FLOWER:
            p.mdl_found = getattr(p, "mdl_found", 0) + 1
            if p.mdl_found <= 1:
                p.say("노란 민들레를 캤다. 잎은 쌉싸름한 나물이고, 배앓이에 좋다고 할머니가 그러셨다.", "info")
        else:
            p.mdl_seeds = getattr(p, "mdl_seeds", 0) + 1
            if p.mdl_seeds <= 1:
                p.say("하얗게 센 민들레 홀씨를 꺾었다. 소원을 빌며 후— 불어 볼까.", "info")
        return True

    def mdl_ate(self, p, item):
        if item != FLOWER:
            return
        p.mdl_eaten = getattr(p, "mdl_eaten", 0) + 1
        if getattr(p, "ill", "") == "배탈" and getattr(p, "ill_t", 0.0) > 0:
            p.ill_t *= (1 - B["mdl.cure"])
            p.mdl_cured = getattr(p, "mdl_cured", 0) + 1
            p.say("쌉싸름한 민들레가 들어가자 꾸룩대던 배가 좀 가라앉는다.", "good")

    def mdl_blow(self, p):
        if not p.inv.get(SEEDS):
            return p.say("민들레 홀씨가 없다.")
        p.take(SEEDS)
        p.mdl_wishes = getattr(p, "mdl_wishes", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["mdl.joy"])
        wish = WISHES[int(self.rng.random() * len(WISHES)) % len(WISHES)]
        line = f"눈을 감고 소원을 빌었다. '{wish}' 후—! 하얀 홀씨들이 바람을 타고 흩어진다."
        o = next((o for o in self.people.values() if o.bot and o.alive and o.active and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["mdl.r"]), None)
        if o:
            if isinstance(getattr(o.bot, "helped", None), dict):
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            line += f" 홀씨 하나가 {o.name}의 코끝에 앉았다. \"에, 에취! …하하, 무슨 소원 빌었어?\""
        p.say(line, "good")
        return True
