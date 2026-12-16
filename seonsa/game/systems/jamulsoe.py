"""자물쇠 (삼백아흔째 장 "자물쇠").

- 발명(invent): 자물쇠(쇠 1 + 구리 1 + 끈 1, 돌도끼; 손물건): 쇠 걸쇠에 구리 열쇠. 가방 끈을 묶어 잠근다.
  지하철에서 가방을 앞으로 메던 버릇 그대로.
- 지니고 있으면 남이 주머니를 뒤질 때(social._finish_steal) B["lock.block"] 확률로 잠긴 걸쇠에 막힌다:
  아무것도 못 꺼내고, 주인은 덜컥 소리에 알아챈다 (alarm, 주민 주인은 도둑을 나쁘게 기억). 곁 사람도 본다(witness).
  막힐 때마다 B["lock.wear"] 확률로 걸쇠가 비틀려 망가진다 (자물쇠 하나 사라짐).
- 기록: lock_made, lock_saves(막아 낸 손), lock_broken.
"""
from ..config import B

LOCK = "자물쇠"


class JamulsoeSystem:
    COMMANDS = {}

    def lock_made(self, p, name):
        if name != LOCK:
            return
        p.lock_made = getattr(p, "lock_made", 0) + 1
        if p.lock_made <= 1 and not p.bot:
            p.say("쇠 걸쇠에 구리 열쇠를 깎아 맞췄다. 가방 끈을 묶어 딸깍 잠근다. 지하철에서 가방을 앞으로 메던 버릇 그대로.", "good")

    def lock_blocks(self, thief, o):
        """social._finish_steal 첫머리: 잠긴 가방이면 True (훔치기 실패)."""
        if not o.inv.get(LOCK) or self.rng.random() >= B["lock.block"]:
            return False
        o.lock_saves = getattr(o, "lock_saves", 0) + 1
        thief.say("가방 끈에 쇠 걸쇠가 잠겨 있다. 덜컥- 손을 뺐다.", "warn")
        o.out.append({"k": "alarm", "m": f"덜컥! {self.label_for(o, thief)}이(가) 잠긴 가방을 열려다 걸쇠에 막혔다!", "who": thief.id})
        if o.bot:
            o.bot.on_stolen(thief, LOCK, True)
        elif o.lock_saves == 1:
            o.say("자물쇠가 가방을 지켰다. 잃은 것이 없다.", "good")
        self.witness(thief, lambda w: f"{self.label_for(w, thief)}이(가) {self.label_for(w, o)}의 잠긴 가방을 뒤지다 들켰다!",
                     thief.x, thief.y, exclude=(o.id,))
        if self.rng.random() < B["lock.wear"]:
            o.take(LOCK)
            o.lock_broken = getattr(o, "lock_broken", 0) + 1
            o.out.append({"k": "warn", "m": "억지로 비튼 걸쇠가 부러졌다. 자물쇠가 망가졌다."})
        return True
