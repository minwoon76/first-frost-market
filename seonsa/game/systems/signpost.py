"""표지 장대 (백두째 장 "매듭 표지").

- 끈 매듭으로 뜻을 묶어 장대에 거는 **표지 장대**(Struct "표지 장대", place "sign": 나뭇가지 3, 끈 2)를 세운다.
- 주인은 정해진 뜻 가운데 하나를 건다(sign_set, k = SIGNS 번호. 짐 "뜻" = k+1). 말이 달라도 매듭 뜻은 누구나 안다.
- 다른 사람이 B["sign.read"]m 안을 지나면 처음 한 번 그 뜻을 알아챈다(sign_reads). 주인은 sign_readers 가 는다.
  "호랑이 조심" 표지를 읽은 사람은 B["sign.wary"]초 동안 호랑이 쪽 경고(view me.signWarn)를 받는다.
- 기록: sign_sets, sign_reads(내가 읽은 수), sign_readers(내 표지를 읽은 사람 수).
"""
from ..config import B
from ..terrain import dist

SIGN = "표지 장대"
SIGNS = ("호랑이 조심", "물 있음", "먹을 것 나눠요", "도와주세요", "이쪽에 마을", "여기 내 밭")


class SignpostSystem:
    COMMANDS = {
        "sign_set": ("_cmd_sign_set", True),
    }

    def init_signpost(self):
        self._sign_acc = 0.0

    def _cmd_sign_set(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != SIGN:
            return p.say("표지 장대 곁에서 매듭을 건다.")
        if s.owner != p.id:
            return p.say("남의 표지다.")
        try:
            k = int(msg.get("k", 0))
        except (TypeError, ValueError):
            k = 0
        if not 0 <= k < len(SIGNS):
            return p.say("모르는 뜻이다.")
        s.inv["뜻"] = k + 1
        s.readers = set()
        self.structs_changed = True
        p.sign_sets = getattr(p, "sign_sets", 0) + 1
        p.say(f"끈에 매듭을 지어 '{SIGNS[k]}'(이)라는 뜻을 걸었다. 지나는 사람은 누구나 알아본다.", "good")
        return True

    def sign_warn(self, p):
        return max(0, round(getattr(p, "sign_wary_until", 0) - self.t))

    def _step_signpost(self, dt):
        self._sign_acc += dt
        if self._sign_acc < 1.0:
            return
        self._sign_acc = 0.0
        signs = [s for s in self.structs.values() if s.kind == SIGN and s.inv.get("뜻")]
        if not signs:
            return
        r = B["sign.read"]
        for p in self.people.values():
            if not p.active or p.downed:
                continue
            for s in signs:
                if s.owner == p.id or abs(s.x - p.x) > r or abs(s.y - p.y) > r or dist(s.x, s.y, p.x, p.y) > r:
                    continue
                readers = getattr(s, "readers", None)
                if readers is None:
                    readers = s.readers = set()
                if p.id in readers:
                    continue
                readers.add(p.id)
                k = int(s.inv["뜻"]) - 1
                p.sign_reads = getattr(p, "sign_reads", 0) + 1
                o = self.people.get(s.owner)
                if o is not None:
                    o.sign_readers = getattr(o, "sign_readers", 0) + 1
                if k == 0:
                    p.sign_wary_until = self.t + B["sign.wary"]
                if not p.bot:
                    who = self.label_for(p, o) if o else "누군가"
                    p.out.append({"k": "info", "m": f"장대에 매듭이 걸려 있다. '{SIGNS[k]}'. {who}이(가) 남긴 표지다.", "x": s.x, "y": s.y})
