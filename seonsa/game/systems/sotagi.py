"""소 타기 (팔백일곱째 장 "소 등에 올라").

- 다 자란 소(앓지 않는)가 있으면 소 등에 올라탄다 (srd_ride 토글). 말을 타거나 소달구지를 끌 땐 못 탄다.
  · 걸음은 B["srd.slow"]배로 느리지만, 소가 걸으니 다리가 쉰다: 타고 가는 동안 고단함이 초마다 B["srd.rest"]씩 풀린다.
  · 느릿느릿 흔들리는 소 등에선 마음이 느긋하다: 고향 생각이 초마다 B["srd.hyang"]씩 가신다.
  · 피리(버들피리·흙피리·꿩피리)를 가졌으면 소 타고 피리를 분다 — 기쁨이 차오르고 외로움이 가신다 (B["srd.flute"]초마다).
    곁(B["srd.hear"]m) 사람에게 가락이 들린다.
- 소가 앓거나(소 앓이), 소가 없어지거나, 말에 오르면 내린다. 소싸움 한 날은 소가 지쳐 못 탄다.
- 기록: srd_on, srd_rides, srd_secs, srd_tunes.
"""
from ..config import B
from ..terrain import dist

OX = "소"
FLUTES = ("버들피리", "흙피리", "꿩피리")


class SotagiSystem:
    COMMANDS = {"srd_ride": ("_cmd_srd_ride", True)}

    def srd_can(self, p):
        """탈 수 없으면 까닭, 탈 수 있으면 None."""
        if not p.inv.get(OX):
            return "탈 소가 없다." if not p.inv.get("송아지") else "송아지는 아직 어려 등에 탈 수 없다."
        if self.cil_on(p):
            return "앓는 소 등에 오를 수는 없다."
        if self.riding(p):
            return "말을 타고 있다."
        if self.sdj_on(p):
            return "소가 달구지를 끌고 있다. 달구지를 내려놓아야 탄다."
        if self.ssm_tired(p):
            return "싸움판에서 지친 소가 드러누웠다. 오늘은 쉬게 하자."
        return None

    def srd_on(self, p):
        return bool(getattr(p, "srd_on", False))

    def srd_speed(self, p):
        return B["srd.slow"] if self.srd_on(p) else 1.0

    def _cmd_srd_ride(self, p, msg):
        if self.srd_on(p):
            p.srd_on = False
            p.say("소 등에서 내렸다. 소가 음매— 하고 꼬리를 친다.", "info")
            return True
        why = self.srd_can(p)
        if why:
            return p.say(why) or True
        p.srd_on = True
        p.srd_rides = getattr(p, "srd_rides", 0) + 1
        flute = next((f for f in FLUTES if p.inv.get(f)), None)
        p.say("소 등에 훌쩍 올라앉았다. 느릿느릿, 흔들흔들. 다리가 쉰다." + (f" {flute}을(를) 꺼내 입에 물었다." if flute else ""), "good")
        return True

    def _step_sotagi(self, dt):
        acc = getattr(self, "_srd_acc", 0.0) + dt
        if acc < 1.0:
            self._srd_acc = acc
            return
        self._srd_acc = 0.0
        for p in self.people.values():
            if not self.srd_on(p):
                continue
            if not p.alive or self.srd_can(p):
                p.srd_on = False
                if p.alive and not p.bot:
                    p.say("소 등에서 내려야 했다. " + (self.srd_can(p) or ""), "info")
                continue
            if not p.active:
                continue
            p.srd_secs = getattr(p, "srd_secs", 0.0) + acc
            self._mom_set(p, self.fatigue_of(p) - B["srd.rest"] * acc)   # 몸살 (gwaro.py)
            if getattr(p, "hyang", 0.0) > 0:
                self._hyang_add(p, -B["srd.hyang"] * acc)   # 고향 생각 (gohyang.py)
            if not any(p.inv.get(f) for f in FLUTES):
                continue
            last = getattr(p, "_srd_tune_t", -1e9)
            if self.t - last < B["srd.flute"]:
                continue
            p._srd_tune_t = self.t
            p.srd_tunes = getattr(p, "srd_tunes", 0) + 1
            p.joy = min(100.0, getattr(p, "joy", 0.0) + B["srd.joy"])
            self.lonely_ease(p, 1)   # 외로움 (oeroum.py)
            if p.srd_tunes == 1:
                p.say("소 등에 앉아 피리를 분다. 삘릴리— 가락이 들판으로 퍼진다. 지하철 손잡이 잡고 졸던 아침이 꿈만 같다.", "good")
            for o in self.people.values():
                if o is not p and not o.bot and o.active and dist(o.x, o.y, p.x, p.y) <= B["srd.hear"]:
                    o.out.append({"k": "info", "m": f"{self.label_for(o, p)}이(가) 소 등에 앉아 피리를 분다. 삘릴리— 마음이 느긋해진다."})
                    o.joy = min(100.0, getattr(o, "joy", 0.0) + B["srd.joy"] * 0.5)

    def srd_view(self, p):
        if not p.inv.get(OX) and not self.srd_on(p):
            return None
        return [1 if self.srd_on(p) else 0, 0 if self.srd_can(p) else 1, 1 if any(p.inv.get(f) for f in FLUTES) else 0]
