"""닭 치기 (일흔넷째 장 "닭 치기").

- 봄·여름 풀숲에서 풀을 뜯다 보면 B["coop.nest_chance"] 로 꿩 둥지의 **꿩 알**을 줍는다 (gathering → coop_nest).
- 나뭇가지로 엮은 **닭장**(Struct "닭장", place "coop")에 꿩 알을 넣으면(coop_put, 최대 B["coop.max_eggs"]) 품는다:
  B["coop.hatch"] 초 뒤 알마다 꺼병이가 깨어 닭장에 산다 (짐 "닭", 최대 B["coop.max_birds"]).
- 모이(조·씨앗·볍씨·콩)를 주면(coop_feed) 짐 "모이"가 는다. 닭은 B["coop.lay"] 초마다(겨울엔 두 배 느리게) 모이 하나를 먹고
  알을 하나 낳는다 (짐 "알", 최대 B["coop.cap"]). 모이가 없으면 낳지 않는다.
- 알을 거둬(coop_take) 불에 삶으면 삶은 알.
- 기록: nest_eggs(주운 꿩 알), chicks(깬 병아리), coop_eggs(거둔 알).
"""
from ..config import B
from ..terrain import dist

COOP = "닭장"
WILD_EGG = "꿩 알"
EGG = "알"
FEEDS = ("굼벵이", "방아깨비", "조", "씨앗", "볍씨", "콩")   # 방아깨비 (banga.py, 568장)


class CoopSystem:
    COMMANDS = {
        "coop_put": ("_cmd_coop_put", True),
        "coop_feed": ("_cmd_coop_feed", True),
        "coop_take": ("_cmd_coop_take", True),
    }

    def init_coop(self):
        self._coop_acc = 0.0

    def coop_nest(self, p, r):
        """풀을 뜯을 때 (gathering 이 부른다): 봄·여름엔 꿩 둥지를 찾기도 한다."""
        if r.kind != "grass" or self.season not in ("봄", "여름") or self.rng.random() >= B["coop.nest_chance"]:
            return
        if p.add(WILD_EGG) > 0:
            p.nest_eggs = getattr(p, "nest_eggs", 0) + 1
            p.out.append({"k": "got", "m": f"+{WILD_EGG}", "item": WILD_EGG})
            if not p.bot:
                p.say("풀숲 속에 꿩 둥지가 있었다! 따뜻한 알 하나를 조심스레 주웠다. 닭장에서 품게 하면 깰지도.", "good")

    def _coop(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != COOP:
            p.say("닭장 곁에서 할 수 있다.")
            return None
        if not self.may_use(p, s):
            p.say("남의 닭장이다.")
            return None
        return s

    def _cmd_coop_put(self, p, msg):
        s = self._coop(p, msg)
        if not s:
            return
        room = int(B["coop.max_eggs"]) - int(s.inv.get("품는 알", 0))
        n = min(p.inv.get(WILD_EGG, 0), room)
        if n <= 0:
            return p.say("품힐 꿩 알이 없다." if room > 0 else "닭장이 알로 가득하다. 깨기를 기다리자.")
        for _ in range(n):
            p.take(WILD_EGG)
        s.inv["품는 알"] = s.inv.get("품는 알", 0) + n
        s.inv.setdefault("품음", 0)
        self.structs_changed = True
        p.say(f"꿩 알 {n}개를 마른풀 둥지에 묻었다. 따뜻하게 두면 깰 것이다.", "good")
        return True

    def _cmd_coop_feed(self, p, msg):
        s = self._coop(p, msg)
        if not s:
            return
        item = msg.get("item") if msg.get("item") in FEEDS else next((k for k in FEEDS if p.inv.get(k)), None)
        if not item or not p.inv.get(item):
            return p.say("모이로 줄 곡식이 없다. 조·씨앗·볍씨·콩을 주자.")
        n = min(p.inv[item], int(B["coop.feed_max"]))
        for _ in range(n):
            p.take(item)
        s.inv["모이"] = s.inv.get("모이", 0) + n * (self.gub_feed_k(item) or self.bng_feed_k(item))   # 굼벵이 (gumbeongi.py)
        self.structs_changed = True
        p.coop_feeds = getattr(p, "coop_feeds", 0) + n
        p.say(f"닭장에 {item} {n}줌을 뿌렸다. 꼬꼬꼬, 쪼아 먹는다.", "good")
        return True

    def _cmd_coop_take(self, p, msg):
        s = self._coop(p, msg)
        if not s:
            return
        n = int(s.inv.get(EGG, 0))
        if n <= 0:
            return p.say("아직 낳은 알이 없다." + ("" if s.inv.get("모이") else " 모이를 줘야 알을 낳는다."))
        got = max(0, p.add(EGG, n))
        s.inv[EGG] = n - got
        self.structs_changed = True
        if got:
            p.coop_eggs = getattr(p, "coop_eggs", 0) + got
            p.out.append({"k": "got", "m": f"+{EGG} {got}", "item": EGG})
            p.say(f"닭장에서 따끈한 알 {got}개를 거뒀다.", "good")
        return True

    def _step_coop(self, dt):
        self._coop_acc += dt
        if self._coop_acc < 1.0:
            return
        step, self._coop_acc = self._coop_acc, 0.0
        winter = self.season == "겨울"
        for s in self.structs.values():
            if s.kind != COOP:
                continue
            if s.inv.get("품는 알"):
                s.inv["품음"] = s.inv.get("품음", 0) + step * self.coop_hatch_k(s)   # 닭장 전등 (dakjang.py)
                if s.inv["품음"] >= B["coop.hatch"]:
                    n = min(int(s.inv.pop("품는 알")), int(B["coop.max_birds"]) - int(s.inv.get("닭", 0)))
                    s.inv.pop("품음", None)
                    s.inv["닭"] = s.inv.get("닭", 0) + max(0, n)
                    self.coop_hatched(s, n)
                    self.structs_changed = True
                    o = self.people.get(s.owner)
                    if o and n > 0:
                        o.chicks = getattr(o, "chicks", 0) + n
                        if o.active and not o.bot:
                            o.say(f"삐약삐약! 닭장에서 꺼병이 {n}마리가 깨어났다. 모이를 주면 자라서 알을 낳는다.", "good")
            birds = int(s.inv.get("닭", 0))
            if birds <= 0 or s.inv.get("모이", 0) <= 0 or s.inv.get(EGG, 0) >= B["coop.cap"]:
                continue
            s.inv["낳기"] = s.inv.get("낳기", 0) + step * birds * self.coop_lay_k(s, winter)   # 겨울엔 느리다, 닭장 전등 (dakjang.py)
            if s.inv["낳기"] >= B["coop.lay"]:
                s.inv["낳기"] = 0
                s.inv["모이"] -= 1
                s.inv[EGG] = s.inv.get(EGG, 0) + 1
                self.coop_laid(s)
                self.structs_changed = True
