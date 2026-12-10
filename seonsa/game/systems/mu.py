"""무와 동치미 (이백마흔넷째 장 "무와 동치미").

- 여름·가을 풀숲에서 풀을 뜯다 보면 B["mu.find"] 확률로 들무 씨 **무씨** B["mu.n"]줌을 턴다.
- 밭에 무씨를 뿌린다 (farming CROPS "무씨", 여름·가을만). B["mu.time_mult"]배 걸려 굵은 **무**가 B["mu.yield"]배 난다.
  거둘 때 무씨 절반을 받아 둔다. 땅심이 B["mu.soil"] 준다.
- 날무(food "mu"): 아삭하고 시원하다.
- 동치미(레시피, 무 2 + 소금 1 + 물 토기 1, 한 번에 3사발): 무를 통째로 소금물에 담근 시원한 국물 김치.
  마시면(food "dongchimi") 속이 뚫려 배탈이 B["mu.cure"] 확률로 가라앉는다. 겨울엔 기쁨까지.
- 기록: mu_found, mu_harvests, mu_eaten, dongchimi_made, dongchimi_drunk, dongchimi_cured.
"""
from ..config import B

SEED = "무씨"
ROOT = "무"
DC = "동치미"


class MuSystem:
    COMMANDS = {}

    def mu_find(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season not in ("여름", "가을") or self.rng.random() >= B["mu.find"]:
            return False
        n = p.add(SEED, int(B["mu.n"]))
        if n <= 0:
            return False
        p.mu_found = getattr(p, "mu_found", 0) + 1
        p.out.append({"k": "got", "m": f"+무씨 {n}", "item": SEED})
        if p.mu_found <= 2:
            p.say("풀숲에 보랏빛 꽃 진 들무 꼬투리가 달렸다. 털어 보니 동글동글 무씨다. 늦여름·가을 밭에 뿌리자.", "good")
        return True

    def mu_eat(self, p):
        p.mu_eaten = getattr(p, "mu_eaten", 0) + 1

    def dongchimi_made(self, p, name):
        if name != DC:
            return
        p.dongchimi_made = getattr(p, "dongchimi_made", 0) + 1
        if p.dongchimi_made <= 1:
            p.say("무를 통째로 소금물에 담갔다. 살얼음 낀 동치미 국물은 겨울밤 속을 시원하게 뚫어 준다.", "good")

    def dongchimi_drink(self, p):
        p.dongchimi_drunk = getattr(p, "dongchimi_drunk", 0) + 1
        if getattr(p, "ill", "") == "배탈" and self.rng.random() < B["mu.cure"]:
            p.dongchimi_cured = getattr(p, "dongchimi_cured", 0) + 1
            self.cure(p)
            return p.say("시원한 동치미 국물을 들이켰다. 꽉 막혔던 속이 뻥 뚫린다. 배탈이 가라앉았다.", "good")
        if self.season == "겨울":
            p.joy = max(getattr(p, "joy", 0.0), B["mu.joy"])
            return p.say("살얼음 낀 동치미 국물을 들이켰다. 이가 시리게 시원하다! 겨울밤엔 이 맛이다.", "good")
        p.say("동치미 국물을 마셨다. 새콤 시원하다.", "good")
