"""쪽지 (육백한째 장 "쪽지").

- 글방(600장)에서 글을 깨친 이웃은 아침마다 B["ssk.chance"] 확률로 가르쳐 준 사람에게 쪽지를 남긴다
  (자작나무 껍질·나뭇잎에 숯으로 꾹꾹). 쪽지 하나 = 가방 "쪽지" 하나 + p.ssk_q[[보낸 이, 글]] (저장).
  쌓인 쪽지는 B["ssk.max"]장까지.
- 쪽지 읽기 (items._use "쪽지"): 맨 앞 쪽지를 읽는다. 외로움 -B["ssk.ease"]. 글은 철자가 삐뚤빼뚤하지만 쓸모 있다:
  호랑이를 본 쪽(아침에 실제 호랑이 방향), 열매 덤불이 있는 쪽, 고맙다는 말, 내일 날씨 걱정 등.
- 기록: ssk_q, ssk_read, ssk_day(마지막으로 쪽지가 온 날).
"""
import math
import zlib

from ..config import B
from ..terrain import dist

DIRS = ["동쪽", "남동쪽", "남쪽", "남서쪽", "서쪽", "북서쪽", "북쪽", "북동쪽"]
NOTE = "쪽지"


def _dir(x0, y0, x1, y1):
    return DIRS[int(((math.degrees(math.atan2(y1 - y0, x1 - x0)) % 360) + 22.5) % 360 // 45)]


class JjokjiSystem:
    COMMANDS = {}

    def _ssk_students(self, p):
        need = int(B["seo.need"])
        out = []
        for k, n in (getattr(p, "seo_lessons", None) or {}).items():
            o = self.people.get(int(k))
            if o is not None and o.bot and o.alive and int(n) >= need:
                out.append(o)
        return out

    def _ssk_write(self, p, o, h):
        kind = h % 5
        if kind == 0 and self.tigers:
            t = min(self.tigers.values(), key=lambda t: dist(t.x, t.y, p.x, p.y))
            return f"{_dir(p.x, p.y, t.x, t.y)} 숩에 호랑이 바써. 조심해."
        if kind == 1:
            bushes = [r for _, r in self.res_near(o.x, o.y, 80, "bush")] if hasattr(self, "res_near") else []
            if bushes:
                r = bushes[(h >> 4) % len(bushes)]
                return f"{_dir(p.x, p.y, r.x, r.y)}에 열매 마니 열렷어. 가치 따러 가자."
        if kind == 2:
            return "선생님 고마어. 내 이름 쓸 줄 안다. 매일 써."
        if kind == 3:
            return "어재 꿈에 큰 쇠뱀(지하철?) 바써. 너 고향 거기야?"
        return ["오늘 불 내가 지킬게. 푹 자.", "강에 고기 마니 뛰어. 낙시 가.", "너 웃는 거 조아.", "글자 더 갈차줘. 별 이름도."][(h >> 6) % 4]

    def _step_jjokji(self, dt):
        self._ssk_acc = getattr(self, "_ssk_acc", 0.0) + dt
        if self._ssk_acc < 10.0:
            return
        self._ssk_acc = 0.0
        if self.dark >= 0.5:
            return
        for p in self.people.values():
            if p.bot or not p.alive or getattr(p, "ssk_day", None) == self.day_no:
                continue
            studs = self._ssk_students(p)
            if not studs:
                continue
            p.ssk_day = self.day_no
            q = getattr(p, "ssk_q", None) or []
            for o in studs:
                h = zlib.crc32(f"ssk:{p.id}:{o.id}:{self.day_no}".encode())
                if (h % 1000) / 1000.0 >= B["ssk.chance"] or len(q) >= int(B["ssk.max"]):
                    continue
                if not p.add(NOTE):
                    break
                q.append([o.name, self._ssk_write(p, o, h >> 10)])
            p.ssk_q = q
            if q and p.active:
                p.out.append({"k": "info", "m": "머리맡에 삐뚤빼뚤 글씨가 적힌 쪽지가 놓여 있다. (가방의 쪽지를 써서 읽자)"})

    def ssk_read(self, p):
        """items._use "쪽지"."""
        q = getattr(p, "ssk_q", None) or []
        if not p.take(NOTE):
            return
        if not q:
            return p.say("빈 쪽지다. 비에 글씨가 번졌나 보다.")
        who, text = q.pop(0)
        p.ssk_q = q
        p.ssk_read = getattr(p, "ssk_read", 0) + 1
        self.lonely_ease(p, B["ssk.ease"])
        p.say(f"{who}의 쪽지: “{text}”  — 삐뚤빼뚤해도 또박또박 눌러 쓴 글씨. 입가에 웃음이 번진다.", "good")
        if p.ssk_read == 1:
            self.chr_add(f"{p.name}이(가) {who}에게서 이 땅의 첫 쪽지를 받았다")
