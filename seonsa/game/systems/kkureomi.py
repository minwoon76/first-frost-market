"""달걀 꾸러미 (육백일흔여섯째 장 "달걀 꾸러미").

- 가방에 날알(알·오리알·거위알·메추리알·꿩 알·새알·개리 알)을 넣고 뛰면, 2초마다 B["gkr.break"] 확률로 하나가 깨진다
  (사람만. 깨진 알은 없어진다 → gkr_broken).
- **달걀 꾸러미** (레시피: 마른풀 4·끈 1): 짚을 길게 엮어 알을 한 줄로 감싸는 꾸러미. 가방에 있으면 알 B["gkr.cap"]개까지는
  뛰어도 안 깨진다 (그 넘는 몫은 여전히 깨질 수 있다).
- 꾸러미째 건네기 (gkr_give{id}): 날알 B["gkr.give"]개를 꾸러미에 담아 곁의 아는 이웃에게 건넨다. 꾸러미와 알이 함께 간다.
  정 +B["gkr.trust"], 외로움 덜기. 옛날엔 달걀 꾸러미가 귀한 선물이었다.
- 기록: gkr_broken(깨뜨린 알), gkr_gives(건넨 꾸러미).
"""
from ..config import B
from ..terrain import dist

PACK = "달걀 꾸러미"
EGGS = ("알", "오리알", "거위알", "메추리알", "꿩 알", "새알", "개리 알")


class KkureomiSystem:
    COMMANDS = {"gkr_give": ("_cmd_gkr_give", True)}

    def gkr_eggs(self, p):
        return sum(p.inv.get(e, 0) for e in EGGS)

    def _step_kkureomi(self, dt):
        self._gkr_acc = getattr(self, "_gkr_acc", 0.0) + dt
        if self._gkr_acc < 2.0:
            return
        self._gkr_acc = 0.0
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or not p.run or abs(p.mx) + abs(p.my) <= 0 or p.stamina <= 1:
                continue
            n = self.gkr_eggs(p)
            if not n:
                continue
            safe = B["gkr.cap"] if p.has(PACK) else 0
            if n <= safe or self.rng.random() >= B["gkr.break"]:
                continue
            egg = next(e for e in EGGS if p.inv.get(e, 0) > 0)
            p.take(egg, 1)
            p.gkr_broken = getattr(p, "gkr_broken", 0) + 1
            if safe:
                p.say(f"뛰다가 꾸러미에 못 든 {egg} 하나가 깨졌다. 꾸러미엔 {int(safe)}개까지만 든다.", "warn")
            elif p.gkr_broken <= 3:
                p.say(f"으악, 뛰다가 가방 속 {egg}이(가) 깨졌다! 끈적하다... 마른풀로 달걀 꾸러미를 엮어 담으면 안 깨질 텐데.", "warn")
            else:
                p.say(f"또 {egg}이(가) 깨졌다. 알을 들고는 살살 걷자.", "warn")

    def _gkr_friend(self, p, oid):
        o = self.people.get(oid)
        if not o or not o.bot or not o.alive or not o.active or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["gkr.r"]:
            return None
        return o

    def _cmd_gkr_give(self, p, msg):
        if not p.has(PACK):
            return p.say("알을 담을 달걀 꾸러미가 없다. 마른풀과 끈으로 엮자.") or True
        need = int(B["gkr.give"])
        if self.gkr_eggs(p) < need:
            return p.say(f"꾸러미를 채우려면 날알이 {need}개는 있어야 한다.") or True
        o = self._gkr_friend(p, msg.get("id"))
        if not o:
            return p.say("곁의 아는 이웃에게 건네자.") or True
        left = need
        for e in EGGS:
            k = min(left, p.inv.get(e, 0))
            if k:
                p.take(e, k)
                o.add(e, k)
                left -= k
            if not left:
                break
        p.take(PACK, 1)
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["gkr.trust"])
        p.gkr_gives = getattr(p, "gkr_gives", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["gkr.joy"])
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["gkr.ease"])
            self.lonely_ease(o, B["gkr.ease"])
        o.say("어머, 달걀 꾸러미네! 하나도 안 깨지고 줄줄이... 이걸 받으면 귀한 손님 대접받는 기분이야.")
        p.say(f"짚 꾸러미에 알 {need}개를 줄줄이 담아 {o.name}에게 건넸다. 옛날엔 이게 귀한 선물이었지.", "good")
        if p.gkr_gives == 1:
            self.chr_add(f"{p.name}이(가) {o.name}에게 달걀 꾸러미를 선물했다")
        return True

    def gkr_view(self, p):
        """[[id, 이름, x, y]] — 꾸러미와 날알 B["gkr.give"]개를 지녔을 때 B["gkr.show"]m 안의 아는 이웃."""
        if p.bot or not p.has(PACK) or self.gkr_eggs(p) < B["gkr.give"]:
            return None
        return [[o.id, o.name, round(o.x, 1), round(o.y, 1)] for o in self.people.values()
                if o.bot and o.alive and o.active and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["gkr.show"]]
