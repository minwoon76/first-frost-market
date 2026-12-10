"""누에치기 (마흔일곱째 장 "누에치기").

- 숲 가장자리 **뽕나무**(자원 "mulberry", core._gen_mulberry, MULB_ID0)에서 뽕잎을 딴다. 겨울엔 잎이 없다.
  잎을 따다 보면 잎 뒤에 붙은 **누에**를 찾는다 (처음 한 번은 꼭, 그 뒤엔 B["silk.worm_find"] 확률).
- **누에 채반**(Struct, place "silk")에 누에와 뽕잎을 넣는다(silk_put). 잎이 있는 동안 누에가 자라고
  (inv "자람" 0→100, B["silk.time"] 초), B["silk.leaf_time"] 초마다 잎 하나를 먹는다.
  다 자라면 누에가 실을 토해 **고치**가 된다. 잎이 떨어진 채 B["silk.starve"] 초가 지나면 누에 하나가 굶어 죽는다.
- 고치를 거두어(silk_take) 물 토기에 삶아 **명주실**, 명주실로 **명주옷**(가볍고 따뜻하다: 추위 B["silk.cold"] 배)을 짓는다.
- 기록: silk_worms(찾은 누에), silk_cocoons(거둔 고치), silk_gifts(명주옷 선물).
"""
from ..config import B

RACK = "누에 채반"


class SilkSystem:
    COMMANDS = {
        "silk_put": ("_cmd_silk_put", True),
        "silk_take": ("_cmd_silk_take", True),
    }

    def init_silk(self):
        self._silk_acc = 0.0

    def silk_gather(self, p, r):
        """뽕잎을 따면 누에를 찾을 때가 있다 (gathering._finish_gather 가 부른다)."""
        if r.kind != "mulberry":
            return
        first = getattr(p, "silk_worms", 0) == 0
        if not first and self.rng.random() >= B["silk.worm_find"]:
            return
        if p.add("누에"):
            p.silk_worms = getattr(p, "silk_worms", 0) + 1
            p.out.append({"k": "got", "m": "+누에", "item": "누에"})
            if first and not p.bot:
                p.say("잎 뒤에 하얀 애벌레가 꼬물거린다. 누에다! 뽕잎을 먹여 키우면 고치를 짓는다.", "good")

    def _silk(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        return s if s and s.kind == RACK else None

    def _cmd_silk_put(self, p, msg):
        s = self._silk(p, msg)
        if not s:
            return p.say("누에 채반 곁에서 넣을 수 있다.")
        if s.inv.get("고치"):
            return p.say("고치부터 거두자.")
        put = []
        room = int(B["silk.cap"]) - s.inv.get("누에", 0)
        n = min(p.inv.get("누에", 0), room)
        if n > 0:
            p.take("누에", n)
            s.inv["누에"] = s.inv.get("누에", 0) + n
            put.append(f"누에 {n}")
        leaf_room = int(B["silk.leaf_cap"]) - s.inv.get("뽕잎", 0)
        m = min(p.inv.get("뽕잎", 0), leaf_room)
        if m > 0 and s.inv.get("누에", 0) > 0:
            p.take("뽕잎", m)
            s.inv["뽕잎"] = s.inv.get("뽕잎", 0) + m
            s.inv["굶음"] = 0
            put.append(f"뽕잎 {m}")
        if not put:
            return p.say("넣을 누에가 없다." if not s.inv.get("누에") else "넣을 뽕잎이 없다 (채반이 찼을 수도).")
        self.structs_changed = True
        p.say("채반에 " + ", ".join(put) + "을(를) 넣었다. 사각사각 잎 갉는 소리가 난다.", "good")
        return True

    def _cmd_silk_take(self, p, msg):
        s = self._silk(p, msg)
        if not s:
            return p.say("누에 채반 곁에서 거둘 수 있다.")
        n = s.inv.get("고치", 0)
        if not n:
            return p.say("아직 고치가 없다.")
        k = 0
        while k < n and p.add("고치"):
            k += 1
        if not k:
            return p.say("가방이 꽉 찼다.")
        if n - k > 0:
            s.inv["고치"] = n - k
        else:
            s.inv.pop("고치", None)
        self.structs_changed = True
        p.silk_cocoons = getattr(p, "silk_cocoons", 0) + k
        p.out.append({"k": "got", "m": f"+고치 {k}", "item": "고치"})
        p.say(f"하얀 고치 {k}개를 거두었다. 물에 삶아 실을 뽑자.", "good")
        return True

    def silk_gift(self, p, o, item):
        if item != "명주옷":
            return
        p.silk_gifts = getattr(p, "silk_gifts", 0) + 1
        if o.bot:
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 3
            o.bot.line("silk")

    def _step_silk(self, dt):
        self._silk_acc += dt
        if self._silk_acc < 2.0:
            return
        step, self._silk_acc = self._silk_acc, 0.0
        rate = 0.5 if self.season == "겨울" else 1.0   # 추우면 더디 자란다
        for s in self.structs.values():
            if s.kind != RACK or not s.inv.get("누에"):
                continue
            o = self.people.get(s.owner)
            if s.inv.get("뽕잎", 0) <= 0:
                s.inv["굶음"] = round(s.inv.get("굶음", 0) + step, 1)
                if s.inv["굶음"] >= B["silk.starve"]:
                    s.inv["굶음"] = 0
                    s.inv["누에"] -= 1
                    if s.inv["누에"] <= 0:
                        s.inv.pop("누에")
                        s.inv.pop("자람", None)
                    self.structs_changed = True
                    if o and o.active:
                        o.out.append({"k": "warn", "m": "채반의 누에 하나가 굶어 죽었다... 뽕잎을 넣어 주자."})
                continue
            s.inv["먹음"] = round(s.inv.get("먹음", 0) + step * rate, 1)
            if s.inv["먹음"] >= B["silk.leaf_time"]:
                s.inv["먹음"] = 0
                s.inv["뽕잎"] -= 1
                if s.inv["뽕잎"] <= 0:
                    s.inv.pop("뽕잎")
                self.structs_changed = True
            s.inv["자람"] = round(min(100.0, s.inv.get("자람", 0) + step * rate * 100.0 / B["silk.time"]), 1)
            if s.inv["자람"] >= 100:
                n = s.inv.pop("누에")
                for k in ("자람", "먹음", "굶음"):
                    s.inv.pop(k, None)
                s.inv["고치"] = s.inv.get("고치", 0) + n
                self.structs_changed = True
                if o and o.active:
                    o.out.append({"k": "good", "m": f"누에 {n}마리가 실을 토해 하얀 고치를 지었다! 거두러 가자."})
            elif int(s.inv["자람"]) // 10 != int(s.inv["자람"] - step * rate * 100.0 / B["silk.time"]) // 10:
                self.structs_changed = True
