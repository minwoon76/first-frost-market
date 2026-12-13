"""흔들바위 (오백여든째 장 "흔들바위").

- 불 피우던 평지에서 B["hdb.far"]m 남짓(남서쪽부터, 집·당산나무와 떨어진 곳)에 너럭바위 위로 집채만 한 둥근 바위가
  얹혀 있다. 자리는 세계마다 땅을 보고 정한다 (저장 안 함). 처음 B["hdb.see"]m 안에 오면 알아본다.
- 흔들바위 밀기 (hdb_push, 바위 곁 B["hdb.r"]m, 해 있을 때, 하루 한 번):
  끄응 밀면 바위가 흔들흔들한다 (화면에서도 흔들린다). 고단함 +B["hdb.cost"], 향수 -B["hdb.hyang"], 기쁨 B["hdb.joy"]초.
  · 곁(B["hdb.crowd"]m)에 다른 사람이 있으면 다 같이 민다. 혼자 밀어도, 여럿이 밀어도 똑같이 흔들릴 뿐이라
    다들 웃음이 터진다: 외로움 -B["hdb.chat"], 곁의 아는 주민마다 정 +1.
  · 날을 달리해 B["hdb.legend"]날 밀면 "소원이 이루어진다"는 옛말대로 마음속 소원을 빈다:
    향수 -B["hdb.wish"], 마을 이야기에 남는다 (사람마다 한 번).
- 기록: hdb_seen, hdb_pushes, hdb_day, hdb_wished, hdb_crowds.
"""
import math

from ..config import B
from ..terrain import CAMP, CLIFF, ROCK, WATER, dist

WISHES = ("가족이 다 무사하기를", "언젠가 집에 돌아가기를", "이 마을이 겨울을 무사히 나기를",
          "다시는 지옥철을 타지 않기를", "내일도 배불리 먹기를", "여기서 만난 이웃들이 오래오래 곁에 있기를")


class HeundeulSystem:
    COMMANDS = {"hdb_push": ("_cmd_hdb_push", True)}

    def hdb_spot(self):
        s = getattr(self, "_hdb_cache", None)
        if s:
            return s
        far = B["hdb.far"]
        dx0, dy0 = self.dsn_spot() if hasattr(self, "dsn_spot") else (-9999, -9999)
        for r in (far, far + 12, far - 12, far + 24):
            for k in range(16):
                a = math.radians(225 + (k + 1) // 2 * 22.5 * (1 if k % 2 else -1))   # 남서쪽부터 양옆으로
                x, y = CAMP[0] + math.cos(a) * r, CAMP[1] - math.sin(a) * r
                ok = all(self.cell(x + dx, y + dy) not in (WATER, CLIFF, ROCK) for dx, dy in ((0, 0), (6, 0), (-6, 0), (0, 6), (0, -6)))
                ok = ok and dist(x, y, dx0, dy0) > 25 and not any(dist(st.x, st.y, x, y) < 9 for st in self.structs.values())
                if ok:
                    self._hdb_cache = (round(x, 1), round(y, 1))
                    return self._hdb_cache
        self._hdb_cache = (round(CAMP[0] - far, 1), round(CAMP[1], 1))
        return self._hdb_cache

    def _hdb_near(self, p, r):
        x, y = self.hdb_spot()
        return dist(x, y, p.x, p.y) <= r

    def hdb_can(self, p):
        return (not p.bot and self.dark < 0.5 and self._hdb_near(p, B["hdb.r"])
                and getattr(p, "hdb_day", None) != self.day_no)

    def _cmd_hdb_push(self, p, msg):
        if not self._hdb_near(p, B["hdb.r"]):
            return p.say("흔들바위 곁으로 가야 밀 수 있다.") or True
        if self.dark >= 0.5:
            return p.say("어두워서 발 디딜 데가 안 보인다. 바위 밑에서 미끄러지면 큰일이다. 낮에 오자.") or True
        if getattr(p, "hdb_day", None) == self.day_no:
            return p.say("오늘은 벌써 밀어 봤다. 팔이 후들거린다.") or True
        p.hdb_day = self.day_no
        p.hdb_pushes = getattr(p, "hdb_pushes", 0) + 1
        if hasattr(self, "_mom_set"):
            self._mom_set(p, getattr(p, "fatigue", 0.0) + B["hdb.cost"])
        if hasattr(self, "_hyang_add"):
            self._hyang_add(p, -B["hdb.hyang"])
        p.joy = max(getattr(p, "joy", 0.0), B["hdb.joy"])
        x, y = self.hdb_spot()
        p.out.append({"k": "hdbrock", "x": x, "y": y})
        mates = [o for o in self.people.values() if o is not p and o.alive and o.active and o.bot and o.id in p.known
                 and dist(o.x, o.y, x, y) <= B["hdb.crowd"]]
        humans = [o for o in self.people.values() if o is not p and o.alive and o.active and not o.bot and dist(o.x, o.y, x, y) <= B["hdb.crowd"]]
        for o in humans:
            o.out.append({"k": "hdbrock", "x": x, "y": y})
        if mates or humans:
            p.hdb_crowds = getattr(p, "hdb_crowds", 0) + 1
            self.lonely_ease(p, B["hdb.chat"])
            for o in mates:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            names = ", ".join(o.name for o in (mates + humans)[:3])
            p.say(f"{names}까지 달라붙어 \"하나, 둘, 셋!\" 다 같이 밀었는데... 바위는 혼자 밀 때랑 똑같이 흔들흔들할 뿐이다. 다들 배를 잡고 웃었다.", "good")
        else:
            p.say("두 손으로 끄응 밀었다. 집채만 한 바위가 흔들흔들한다! 그런데 아무리 밀어도 굴러떨어지지는 않는다.", "good")
        if p.hdb_pushes >= int(B["hdb.legend"]) and not getattr(p, "hdb_wished", None):
            p.hdb_wished = self.day_no
            wish = WISHES[sum(map(ord, p.name)) % len(WISHES)]
            if hasattr(self, "_hyang_add"):
                self._hyang_add(p, -B["hdb.wish"])
            self.chr_add(f"{p.name}이(가) 흔들바위를 {p.hdb_pushes}날 밀고 소원을 빌었다")
            p.say(f"{p.hdb_pushes}날을 밀었다. 흔들바위를 일곱 날 밀면 소원이 이루어진댔지. 눈을 감고 빌었다. \"{wish}.\" 가슴이 조금 가벼워졌다.", "good")
        return True

    def _step_heundeul(self, dt):
        self._hdb_acc = getattr(self, "_hdb_acc", 0.0) + dt
        if self._hdb_acc < 5.0:
            return
        self._hdb_acc = 0.0
        x, y = self.hdb_spot()
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or getattr(p, "hdb_seen", None) or dist(x, y, p.x, p.y) > B["hdb.see"]:
                continue
            p.hdb_seen = self.day_no
            p.say("너럭바위 위에 집채만 한 둥근 바위가 아슬아슬하게 얹혀 있다. 바람이 불 때마다 살짝 기우뚱한다. 밀어 볼까?", "info")

    def hdb_view(self, p):
        """[x, y, 밀 수 있나, 민 날, 소원 빌었나, 소원까지 날]."""
        x, y = self.hdb_spot()
        if p.bot or dist(x, y, p.x, p.y) > 160:
            return None
        return [x, y, 1 if self.hdb_can(p) else 0, getattr(p, "hdb_pushes", 0),
                1 if getattr(p, "hdb_wished", None) else 0, int(B["hdb.legend"])]
