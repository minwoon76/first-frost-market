"""외로움 (사백일흔한째 장 "외로움").

- 깨어 있는 사람은 곁(B["lonely.r"]m)에 아무도 없으면 외로움(p.lonely 0~100)이 초마다 B["lonely.rise"]씩 쌓인다.
  내 강아지(dogs.dog_of)가 곁에 있거나 내 고양이가 있는 집 안이면 ×B["lonely.pet"]배로만 쌓인다.
- 곁에 사람이 있으면 초마다 B["lonely.fall"]씩(둘 넘으면 ×1.5) 풀린다. 인사·말 걸기(social greet·chat)를 하면 B["lonely.talk"]만큼,
  비둘기 편지·우편·종이배 소식을 받으면 B["lonely.letter"]만큼 단번에 풀린다 (lonely_ease).
- 외로움이 B["lonely.sad"]를 넘으면 잠이 얕고(잠 회복 ×B["lonely.rest"]) 기쁨이 금방 식는다 (joy를 초마다 B["lonely.joy_drain"]씩 깎음).
  처음 넘을 땐 "식구 생각이 난다"는 혼잣말이 나온다 (lonely_sad).
  B["lonely.sad"] 넘었던 외로움을 B["lonely.ok"] 아래로 풀면 마음이 놓인다 (lonely_cured).
- 출근길 지하철에서 늘 혼자였던 사람에게, 여기선 곁의 누군가가 살아갈 힘이다.
- 기록: lonely_sads, lonely_cured.
"""
from ..config import B
from ..terrain import dist

MISS = (
    "문득 식구 생각이 난다. 다들 잘 지낼까.",
    "말 한마디 나눌 사람이 그립다.",
    "혼자 먹는 밥은 아무 맛이 없다.",
    "퇴근길 지하철, 그 많던 사람들 틈에서도 외로웠는데... 여긴 더하다.",
)


class OeroumSystem:
    COMMANDS = {}

    def lonely_of(self, p):
        return getattr(p, "lonely", 0.0)

    def lonely_sad(self, p):
        return self.lonely_of(p) >= B["lonely.sad"]

    def lonely_rest(self, p):
        """sleep: 외로우면 잠이 얕다."""
        return B["lonely.rest"] if self.lonely_sad(p) else 1.0

    def lonely_ease(self, p, n):
        if p is None or p.bot:
            return
        before = self.lonely_of(p)
        p.lonely = max(0.0, before - n)
        self._lonely_check(p, before)

    def _lonely_check(self, p, before):
        if getattr(p, "lonely_was_sad", False) and p.lonely < B["lonely.ok"]:
            p.lonely_was_sad = False
            p.lonely_cured = getattr(p, "lonely_cured", 0) + 1
            p.say("곁에 누가 있다는 게 이렇게 든든한 일이었구나. 마음이 한결 놓인다.", "good")

    def _lonely_pet(self, p):
        g = self.dog_of(p) if hasattr(self, "dog_of") else None
        if g and dist(g.x, g.y, p.x, p.y) <= B["lonely.r"]:
            return True
        sh = self.in_shelter(p.x, p.y)
        if sh and sh.owner == p.id:
            for c in (getattr(self, "cats", None) or {}).values():
                if c.get("owner") == p.id and dist(c["x"], c["y"], p.x, p.y) <= B["lonely.r"]:
                    return True
        return False

    def _step_oeroum(self, dt):
        self._lonely_acc = getattr(self, "_lonely_acc", 0.0) + dt
        if self._lonely_acc < 1.0:
            return
        step, self._lonely_acc = self._lonely_acc, 0.0
        live = [o for o in self.people.values() if o.alive and o.present]
        for p in live:
            if p.bot:
                continue
            asleep = p.action and p.action.get("kind") == "sleep"
            near = sum(1 for o in live if o is not p and dist(o.x, o.y, p.x, p.y) <= B["lonely.r"])
            before = self.lonely_of(p)
            if near:
                p.lonely = max(0.0, before - B["lonely.fall"] * (1.5 if near >= 2 else 1.0) * step)
                self._lonely_check(p, before)
            elif not asleep:
                k = B["lonely.pet"] if self._lonely_pet(p) else 1.0
                k *= self.wcr_lonely(p)   # 원추리꽃 본 날 (wonchuri.py)
                k *= self.mbd_lonely(p)   # 짝 잃은 멧비둘기 울음 (metbidulgi.py)
                k *= self.dmj_lonely(p)   # 박각시 본 날 (dalmaji.py)
                p.lonely = min(100.0, before + B["lonely.rise"] * k * step)
            if self.lonely_sad(p):
                if not getattr(p, "lonely_was_sad", False):
                    p.lonely_was_sad = True
                    p.lonely_sads = getattr(p, "lonely_sads", 0) + 1
                    p.say(MISS[int(self.rng.random() * len(MISS)) % len(MISS)] + " 이웃을 찾아가 말이라도 걸어 보자.", "warn")
                if getattr(p, "joy", 0.0) > 0:
                    p.joy = max(0.0, p.joy - B["lonely.joy_drain"] * step)
