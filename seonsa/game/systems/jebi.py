"""제비와 박씨 (백마흔여덟째 장 "제비와 박씨").

- 봄이 오면 사람이 사는 집 처마 밑에 제비가 둥지를 튼다 (날이 바뀔 때 B["jebi.nest"] 확률, 집 inv "제비집").
- 봄·여름 날이 바뀔 때 B["jebi.fall"] 확률로 제비 새끼가 둥지에서 떨어져 다리를 다친다 (jebi_chicks, 저장 안 함).
  B["jebi.wait"]일 안에 끈 1로 다리를 묶어 둥지에 올려 주면(jebi_mend{id}) 은혜를 입힌다 (집 inv "제비 은혜"=그날).
  못 돌보면 새끼는 숨을 거둔다.
- 은혜를 입은 제비는 B["jebi.repay"]일 뒤 날이 바뀔 때 **박씨**를 물어다 집주인 발치에 떨군다.
- 박씨를 집 곁에 심으면(bak_plant{id}) 박 넝쿨이 지붕을 타고 오른다 (집 inv "박넝쿨"=자란 날). 겨울엔 시든다.
  B["jebi.grow"]일 자라면 지붕에 **박** B["jebi.yield"]통이 열린다 (집 inv "박"). bak_take{id}로 딴다.
- 박 1·돌날로 **바가지** 2를 탄다 (레시피). 바가지가 있으면 밭에 물을 줄 때 고루 퍼서 물기가 B["jebi.scoop"]배 오른다.
- 기록: jebi_nests, jebi_mended, jebi_seeds, bak_planted, bak_taken, bagaji_waters.
"""
from ..config import B
from ..terrain import CYCLE, dist
from .village import struct_role

NEST, GRACE, VINE, GOURD = "제비집", "제비 은혜", "박넝쿨", "박"


class JebiSystem:
    COMMANDS = {
        "jebi_mend": ("_cmd_jebi_mend", True),
        "bak_plant": ("_cmd_bak_plant", True),
        "bak_take": ("_cmd_bak_take", True),
    }

    def init_jebi(self):
        self.jebi_chicks = {}   # 집 id → [x, y, 숨 거둘 때]
        self._jebi_day = self.day_no
        self._jebi_acc = 0.0

    def _jebi_houses(self):
        for s in self.structs.values():
            if struct_role(s.kind) != "shelter" or s.owner is None:
                continue
            o = self.people.get(s.owner)
            if o and not o.bot and o.alive:
                yield s, o

    def _step_jebi(self, dt):
        self._jebi_acc += dt
        if self._jebi_acc < 2.0:
            return
        self._jebi_acc = 0.0
        for hid, c in list(self.jebi_chicks.items()):
            if self.t >= c[2] or hid not in self.structs:
                self.jebi_chicks.pop(hid, None)
                s, o = self.structs.get(hid), self.people.get(getattr(self.structs.get(hid), "owner", None))
                if s and o and o.active:
                    o.out.append({"k": "warn", "m": "처마 밑에 떨어졌던 제비 새끼가 끝내 숨을 거뒀다. 어미 제비가 빙빙 돈다..."})
        if self._jebi_day == self.day_no:
            return
        self._jebi_day = self.day_no
        warm = self.season in ("봄", "여름")
        for s, o in list(self._jebi_houses()):
            changed = False
            if self.season == "봄" and not s.inv.get(NEST) and self.rng.random() < B["jebi.nest"]:
                s.inv[NEST] = 1
                o.jebi_nests = getattr(o, "jebi_nests", 0) + 1
                changed = True
                if o.active:
                    o.out.append({"k": "good", "m": f"지지배배! 강남 갔던 제비가 돌아와 {s.kind} 처마 밑에 진흙 둥지를 틀었다."})
            if self.season == "겨울":
                if s.inv.pop(NEST, None) is not None:
                    changed = True
                if s.inv.pop(VINE, None) is not None:
                    changed = True
            elif warm and s.inv.get(NEST) and s.id not in self.jebi_chicks and not s.inv.get(GRACE) and self.rng.random() < B["jebi.fall"]:
                self.jebi_chicks[s.id] = [round(s.x + 1.6, 2), round(s.y + 1.4, 2), self.t + B["jebi.wait"] * CYCLE]
                if o.active:
                    o.out.append({"k": "warn", "m": "짹짹... 둥지에서 제비 새끼 한 마리가 떨어져 다리를 다쳤다! 끈으로 다리를 묶어 둥지에 올려 주자."})
            g = s.inv.get(GRACE)
            if g and self.day_no - g >= B["jebi.repay"] and self.season != "겨울" and o.present:
                if o.add("박씨"):   # 가방이 꽉 차면 이튿날 다시 온다
                    s.inv.pop(GRACE, None)
                    changed = True
                    o.jebi_seeds = getattr(o, "jebi_seeds", 0) + 1
                    o.out.append({"k": "good", "m": "다리를 고쳐 준 제비가 날아와 발치에 씨앗 하나를 떨구고 지지배배 운다. 박씨다! 집 곁에 심어 보자."})
            if VINE in s.inv and self.season != "겨울":
                s.inv[VINE] = s.inv[VINE] + 1
                if s.inv[VINE] >= B["jebi.grow"] and not s.inv.get(GOURD):
                    s.inv[GOURD] = int(B["jebi.yield"])
                    s.inv[VINE] = 0.01
                    if o.active:
                        o.out.append({"k": "good", "m": f"{s.kind} 지붕 위에 하얀 박이 둥실 열렸다! 따서 바가지를 타자."})
                changed = True
            if changed:
                self.structs_changed = True

    def _jebi_house(self, p, sid, own=True):
        s = self._struct_near(p, sid, 3.5)
        if not s or struct_role(s.kind) != "shelter":
            return None
        if own and s.owner != p.id:
            return None
        return s

    def _cmd_jebi_mend(self, p, msg):
        hid = msg.get("id")
        c = self.jebi_chicks.get(hid)
        if not c or dist(p.x, p.y, c[0], c[1]) > 3.0:
            return p.say("다친 제비 새끼 곁으로 가자.")
        if not p.has("끈"):
            return p.say("다리를 묶을 끈이 없다. 삼실이나 풀로 끈을 꼬자.")
        p.take("끈", 1)
        self.jebi_chicks.pop(hid, None)
        s = self.structs.get(hid)
        if s:
            s.inv[GRACE] = self.day_no
            self.structs_changed = True
        p.jebi_mended = getattr(p, "jebi_mended", 0) + 1
        p.say("부러진 다리에 끈을 감아 동여매고 둥지에 살며시 올려 주었다. 어미 제비가 고개를 갸웃한다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 떨어진 제비 새끼 다리를 묶어 주었다.", p.x, p.y)

    def _cmd_bak_plant(self, p, msg):
        s = self._jebi_house(p, msg.get("id"))
        if not s:
            return p.say("내 집 곁에서 심자. 넝쿨이 지붕을 타고 오른다.")
        if not p.has("박씨"):
            return p.say("박씨가 없다.")
        if self.season == "겨울":
            return p.say("언 땅이다. 봄이 오면 심자.")
        if VINE in s.inv:
            return p.say("벌써 박 넝쿨이 자라고 있다.")
        p.take("박씨", 1)
        s.inv[VINE] = 0.01
        self.structs_changed = True
        p.bak_planted = getattr(p, "bak_planted", 0) + 1
        p.say(f"처마 밑에 박씨를 묻고 넝쿨이 탈 새끼줄을 지붕까지 매었다. {int(B['jebi.grow'])}일쯤이면 박이 열린다.", "good")

    def _cmd_bak_take(self, p, msg):
        s = self._jebi_house(p, msg.get("id"))
        if not s or not s.inv.get(GOURD):
            return p.say("딸 박이 없다.")
        n = s.inv.pop(GOURD)
        got = 0
        for _ in range(int(n)):
            if p.add(GOURD):
                got += 1
        if got < n:
            s.inv[GOURD] = n - got
        self.structs_changed = True
        p.bak_taken = getattr(p, "bak_taken", 0) + got
        if got:
            p.out.append({"k": "got", "m": f"+박 {got}", "item": GOURD})
            p.say("지붕에서 둥근 박을 땄다. 반으로 타서 속을 긁어내면 바가지가 된다.", "good")
        else:
            p.say("더 들 수 없다.")

    def bagaji_k(self, p):
        if not p.has("바가지"):
            return 1.0
        p.bagaji_waters = getattr(p, "bagaji_waters", 0) + 1
        return B["jebi.scoop"]

    def jebi_view(self, vx, vy):
        return [[hid, c[0], c[1]] for hid, c in self.jebi_chicks.items()
                if vx is None or (abs(c[0] - vx) < 90 and abs(c[1] - vy) < 90)]
