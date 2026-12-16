"""다리미 (사백스물한째 장 "다리미").

- 다리미(레시피, 쇠 1 + 장작 1 + 돌 1, 돌도끼): 쇠를 두드려 바닥이 반들반들한 배 모양 통을 만들고 나무 손잡이를 단다.
  속에 숯불을 담아 달군다. 어머니가 일요일 저녁마다 와이셔츠를 다리던 그 숯다리미.
- 다림질(use "다리미"): 타는 불 곁(B["irn.fire"]m)에서 숯불을 담아 입은 옷(가죽옷·삼베옷·명주옷·곰가죽 옷·솜옷)을 다린다.
  가방에 숯이 있으면 하나 쓰고 더 오래 간다(× B["irn.charcoal"]), 없으면 불씨만 담는다.
- 다려 입은 동안(p.irn_until, B["irn.secs"]초):
  · 옷감이 차분히 붙어 몸이 덜 식는다: 밤 추위·낮 추위 × B["irn.k"] (survival).
  · 단정한 차림에 마음이 펴진다 (joy B["irn.joy"]).
  · 곁(B["irn.see"]m)의 주민이 처음 보면 "옷매무새가 반듯하네요" 하고 한 번 더 믿는다 (bot.helped +1, 하루 한 사람 한 번).
- 비·눈보라에 젖으면(weather_cold 가 B["irn.wet"] 넘게) 주름이 다시 잡혀 다림질이 풀린다.
- 기록: irn_made, irn_uses, irn_seen.
"""
from ..config import B
from ..terrain import dist

IRON = "다리미"
CLOTHES = ("가죽옷", "삼베옷", "명주옷", "곰가죽 옷", "솜옷", "갈옷")


class DarimiSystem:
    COMMANDS = {}

    def irn_made(self, p, name):
        if name != IRON:
            return
        p.irn_made = getattr(p, "irn_made", 0) + 1
        if p.irn_made <= 1 and not p.bot:
            p.say("쇠를 두드려 바닥이 반들반들한 배 모양 통을 만들고 나무 손잡이를 달았다. 어머니가 와이셔츠를 다리던 숯다리미다. 불 곁에서 숯불을 담아 옷을 다리자.", "good")

    def irn_pressed(self, p):
        return self.t < getattr(p, "irn_until", 0.0)

    def irn_cold(self, p):
        """survival: 몸이 식는 배율."""
        return B["irn.k"] if self.irn_pressed(p) else 1.0

    def irn_use(self, p):
        """items._use "다리미"."""
        cloth = next((c for c in CLOTHES if p.has(c)), None)
        if not cloth:
            return p.say("다릴 옷이 없다. 가죽옷이나 삼베옷부터 지어 입자.")
        if not self.fire_at(p.x, p.y, B["irn.fire"]):
            return p.say("다리미는 타는 불 곁에서 숯불을 담아 달군다.")
        secs = B["irn.secs"]
        if p.has("숯"):
            p.take("숯")
            secs *= B["irn.charcoal"]
            how = "숯 한 덩이를 다리미에 담아"
        else:
            how = "불씨를 다리미에 담아"
        p.irn_until = self.t + secs
        p.irn_uses = getattr(p, "irn_uses", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["irn.joy"])
        p.irn_seen_by = set()
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 불가에서 옷을 다린다. 칙- 하고 김이 오른다.", p.x, p.y)
        return p.say(f"{how} 달구고, 물을 한 모금 머금어 푸- 뿜은 뒤 {cloth}을(를) 쓱쓱 다렸다. 칙- 김이 오르고 주름이 쫙 펴진다 (약 {int(secs // 60)}분).", "good")

    def _step_darimi(self, dt):
        self._irn_acc = getattr(self, "_irn_acc", 0.0) + dt
        if self._irn_acc < 2.0:
            return
        self._irn_acc = 0.0
        for p in self.people.values():
            if not p.alive or not p.present or not self.irn_pressed(p):
                continue
            if self.weather_cold(p) > B["irn.wet"]:   # 비·눈보라에 젖으면 주름이 다시 잡힌다
                p.irn_until = 0.0
                if not p.bot:
                    p.say("비에 젖어 다려 입은 옷이 다시 쭈글쭈글해졌다.")
                continue
            seen = getattr(p, "irn_seen_by", None)
            if seen is None:
                seen = p.irn_seen_by = set()
            for q in self.people.values():
                if q is p or not q.alive or not q.present or not q.bot or q.id in seen or q.bot.role == "thief":
                    continue
                if dist(q.x, q.y, p.x, p.y) > B["irn.see"]:
                    continue
                seen.add(q.id)
                q.bot.helped[p.id] = q.bot.helped.get(p.id, 0) + 1
                p.irn_seen = getattr(p, "irn_seen", 0) + 1
                if not p.bot:
                    p.say(f"{self.label_for(p, q)}: \"옷매무새가 반듯하네요. 어디 좋은 데 가세요?\" 믿음이 한 뼘 늘었다.", "good")
