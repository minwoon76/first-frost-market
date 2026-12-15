"""황태 (팔백째 장 "황태").

- 겨울 덕장에 물고기를 걸면 밤엔 꽁꽁 얼고 낮엔 햇볕에 녹는다. 아침마다 덕장에 "얼녹"(얼었다 녹은 밤) 하나가 쌓인다
  (_step_hwangtae, 겨울 아침 한 번, 물고기가 걸린 덕장).
- 겨울엔 얼녹이 B["htae.nights"]번 쌓일 때까지 물고기가 다 마르지 않는다 (rack htae_hold).
  다 차고 마르면 말린 생선이 아니라 노랗게 부풀어 포슬포슬한 **황태**가 된다 (rack htae_dry).
  겨울이 끝나 버리면 그냥 말린 생선.
- 황태: 상하지 않고 값이 많이 나간다 (보부상). 
- 황탯국 (레시피: 황태 1 + 물 토기 1, 불, 두 그릇, 토기는 돌려받음): 먹으면 (items food "htae" → htae_ate)
  몸이 B["htae.warm"] 데워지고, 고단함이 B["htae.rest"] 풀리고, 술기운이 싹 가신다 (해장).
- 기록: htae_made(거둔 황태 수), htae_eaten.
"""
from ..config import B

RACK, FISH, HT = "덕장", "물고기", "황태"
MARK = "얼녹"


class HwangtaeSystem:
    COMMANDS = {}

    def htae_hold(self, s):
        """rack: 겨울 물고기는 얼녹이 다 찰 때까지 마르지 않는다."""
        return self.season == "겨울" and s.inv.get(FISH, 0) > 0 and s.inv.get(MARK, 0) < int(B["htae.nights"])

    def htae_dry(self, s, raw, dry):
        """rack 마름: 얼녹이 다 찬 물고기는 황태."""
        if raw == FISH and s.inv.get(MARK, 0) >= int(B["htae.nights"]):
            return HT
        return dry

    def htae_done(self, s, o):
        """rack 다 마른 뒤: 얼녹 지우고 주인에게 알림."""
        if s.inv.pop(MARK, None) is not None and s.inv.get(HT) and o and o.active:
            o.out.append({"k": "good", "m": "덕장 생선이 겨우내 얼었다 녹았다 하더니 노랗게 부풀어 황태가 되었다! 거두러 가자."})

    def htae_took(self, p, dry, k):
        """rack_take: 황태 거둠."""
        if dry == HT:
            p.htae_made = getattr(p, "htae_made", 0) + k
            if p.htae_made <= k:
                p.say("황태를 거두었다. 살이 노랗고 포슬포슬하다. 토기에 물 붓고 끓이면 뽀얀 황탯국. 보부상도 값을 쳐준다.", "good")

    def htae_ate(self, p):
        p.htae_eaten = getattr(p, "htae_eaten", 0) + 1
        p.warmth = min(100.0, p.warmth + B["htae.warm"])
        self._mom_set(p, self.fatigue_of(p) - B["htae.rest"])   # 몸살 (gwaro.py)
        sober = getattr(p, "tipsy_until", 0) > self.t
        if sober:
            p.tipsy_until = self.t
        p.say("뽀얀 황탯국을 후후 불어 들이켰다. 속이 확 풀리고 언 몸이 녹는다." + (" 술기운도 싹 가셨다." if sober else " 고단함이 가신다."), "good")

    def _step_hwangtae(self, dt):
        if self.season != "겨울" or getattr(self, "_htae_day", None) == self.day_no or self.tod < 60 or self.dark > 0.5:
            return
        self._htae_day = self.day_no
        for s in self.structs.values():
            if s.kind == RACK and s.inv.get(FISH, 0) > 0 and s.inv.get("말림", 0) > 0:
                s.inv[MARK] = s.inv.get(MARK, 0) + 1
                self.structs_changed = True
                o = self.people.get(s.owner)
                if o and o.active and not o.bot and s.inv[MARK] == 1:
                    o.out.append({"k": "info", "m": "덕장 물고기가 밤새 꽁꽁 얼었다가 아침 볕에 녹는다. 이렇게 몇 밤을 나면 황태가 된다."})

    def htae_view(self, p):
        if not (getattr(p, "htae_made", 0) or p.inv.get(HT) or getattr(p, "htae_eaten", 0)):
            return None
        return [getattr(p, "htae_made", 0), getattr(p, "htae_eaten", 0)]
