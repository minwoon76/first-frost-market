"""덕장 (서른여섯째 장 "덕장에 말리다").

- **덕장**(Struct "덕장", place "rack"): 나무 기둥에 가로대를 걸친 말림대. 물고기·생고기를 걸면(rack_put)
  B["rack.time"] 초 동안 바람에 말라 **말린 생선**·**육포**가 된다 (상하지 않는다, inv "말림"=남은 초).
  한 번에 B["rack.cap"] 마리까지. 비가 오면 마르지 않고, 겨울엔 B["rack.winter"] 배로 느리다.
- 다 마르면 rack_take 로 거둔다 (dried_takes). 덕장에 걸린 것은 가방·창고처럼 상하지 않는다.
- 말린 생선을 이웃에게 건네면 dried_gifts (social._give).
- 기록: rack_hangs, dried_takes, dried_gifts.
"""
from ..config import B

RACK = "덕장"
RAW = {"물고기": "말린 생선", "생고기": "육포", "감": "곶감", "삶은 고사리": "말린 고사리", "무청": "시래기"}   # 감 → 곶감 (아흔둘째 장), 삶은 고사리 (이백스무째 장)


class RackSystem:
    COMMANDS = {
        "rack_put": ("_cmd_rack_put", True),
        "rack_take": ("_cmd_rack_take", True),
    }

    def init_rack(self):
        self._rack_acc = 0.0

    def _rack(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        return s if s and s.kind == RACK else None

    @staticmethod
    def rack_raw(s):
        return sum(s.inv.get(k, 0) for k in RAW)

    @staticmethod
    def rack_dry(s):
        return sum(s.inv.get(v, 0) for v in RAW.values()) + s.inv.get("황태", 0)   # 황태 (hwangtae.py)

    def _cmd_rack_put(self, p, msg):
        s = self._rack(p, msg)
        if not s:
            return p.say("덕장 곁에서 걸 수 있다.")
        if self.rack_dry(s):
            return p.say("다 마른 것부터 거두자.")
        room = int(B["rack.cap"]) - self.rack_raw(s)
        if room <= 0:
            return p.say("덕장이 꽉 찼다.")
        put = 0
        for raw in RAW:
            n = min(p.inv.get(raw, 0), room - put)
            if n > 0:
                p.take(raw, n)
                s.inv[raw] = s.inv.get(raw, 0) + n
                put += n
        if not put:
            return p.say("걸어 말릴 물고기·생고기·감·삶은 고사리·무청이 없다.")
        if s.inv.get("말림", 0) <= 0:
            s.inv["말림"] = B["rack.time"]
        self.structs_changed = True
        p.rack_hangs = getattr(p, "rack_hangs", 0) + put
        p.say(f"덕장 가로대에 {put}개를 줄줄이 꿰어 걸었다. 바람이 잘 들면 꾸덕꾸덕 마를 것이다.", "good")
        return True

    def _cmd_rack_take(self, p, msg):
        s = self._rack(p, msg)
        if not s:
            return p.say("덕장 곁에서 거둘 수 있다.")
        got = []
        for dry in (*RAW.values(), "황태"):
            n = s.inv.get(dry, 0)
            if not n:
                continue
            k = 0
            while k < n and p.add(dry):
                k += 1
            if k:
                got.append(f"{dry} {k}")
                self.gosari_rack_took(p, dry, k)
                self.htae_took(p, dry, k)   # 황태 (hwangtae.py)
                p.out.append({"k": "got", "m": f"+{dry} {k}", "item": dry})
            if n - k > 0:
                s.inv[dry] = n - k
            else:
                s.inv.pop(dry, None)
        if not got:
            return p.say("가방이 꽉 찼다." if self.rack_dry(s) else "아직 다 마르지 않았다.")
        self.structs_changed = True
        p.dried_takes = getattr(p, "dried_takes", 0) + 1
        p.say("바싹 마른 것을 거두었다: " + ", ".join(got) + ". 이제 겨우내 두어도 상하지 않는다.", "good")
        return True

    def dried_gift(self, p, o, item):
        if item != "말린 생선":
            return
        p.dried_gifts = getattr(p, "dried_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1

    def _step_rack(self, dt):
        self._rack_acc += dt
        if self._rack_acc < 2.0:
            return
        step, self._rack_acc = self._rack_acc, 0.0
        rain = self.weather in ("rain", "storm")
        rate = B["rack.winter"] if self.season == "겨울" else 1.0
        for s in self.structs.values():
            if s.kind != RACK or s.inv.get("말림", 0) <= 0 or not self.rack_raw(s):
                if s.kind == RACK and s.inv.pop("바람", None):
                    self.structs_changed = True
                continue
            k = self.dry_k(s, step, rain)   # 전기 건조기 (geonjo.py)
            if k > 0:
                s.inv["말림"] = round(s.inv["말림"] - step * k, 1)
            elif rain:
                continue
            else:
                s.inv["말림"] = round(s.inv["말림"] - step / rate, 1)
            if s.inv["말림"] <= 0 and self.htae_hold(s):   # 황태: 겨울 물고기는 얼었다 녹기를 다 할 때까지 (hwangtae.py)
                s.inv["말림"] = 1.0
                continue
            if s.inv["말림"] > 0:
                continue
            s.inv.pop("말림", None)
            s.inv.pop("바람", None)
            for raw, dry in RAW.items():
                n = s.inv.pop(raw, 0)
                if n:
                    dry = self.htae_dry(s, raw, dry)   # 황태 (hwangtae.py)
                    s.inv[dry] = s.inv.get(dry, 0) + n
            self.structs_changed = True
            o = self.people.get(s.owner)
            self.htae_done(s, o)
            if o and o.active:
                o.out.append({"k": "good", "m": "덕장에 건 것이 꾸덕꾸덕 다 말랐다. 거두러 가자."})
