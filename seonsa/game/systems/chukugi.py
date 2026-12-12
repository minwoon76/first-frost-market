"""측우기 (이백서른아홉째 장 "측우기").

- 측우기(레시피, place "raingauge", 토기 2 + 돌 2 + 돌도끼): 돌 받침 위에 둔 곧은 원통 그릇. 빗물이 고인 깊이를 잰다.
- 비가 오면(_step_chukugi) 측우기마다 고인 물이 B["chuk.rate"] mm/초 (폭우는 B["chuk.storm"]배) 늘어난다. 겨울엔 눈이 쌓인다.
- 곁(B["chuk.reach"]m)에서 재기(명령 chuk_read{id}): 고인 깊이를 읽고 비운다. 누구나 잴 수 있다.
  하루 한 번 잰 측우기 둘레(B["chuk.r"]m) 밭·논은 비에 맞춰 물을 헤아려 대므로 그날 B["chuk.grow"]배 빨리 자란다 (farming chuk_grow).
  B["chuk.dry_days"]일 넘게 빈 채면 가뭄 기미를 알린다.
- 측우기 inv: "물"(지금 고인 mm), "읽은 날", "지난"(마지막 잰 mm), "비 온 날"(마지막 고인 날).
- 기록: chuk_built, chuk_reads, chuk_mm(잰 빗물 모두), chuk_dry(가뭄을 미리 안 번).
"""
from ..config import B
from ..terrain import dist

GAUGE = "측우기"


class ChukugiSystem:
    COMMANDS = {"chuk_read": ("_cmd_chuk_read", True)}

    def chuk_built(self, p, name):
        """crafting 이 놓은 뒤 부른다."""
        if name != GAUGE:
            return
        p.chuk_built = getattr(p, "chuk_built", 0) + 1
        p.say("돌 받침 위에 곧은 원통을 세웠다. 비가 오면 고인 깊이를 재어 물 대기를 헤아리자.", "good")

    def _step_chukugi(self, dt):
        self._chuk_acc = getattr(self, "_chuk_acc", 0.0) + dt
        if self._chuk_acc < 5.0:
            return
        step, self._chuk_acc = self._chuk_acc, 0.0
        rain = self.weather in ("rain", "storm")
        read = []
        for s in self.structs.values():
            if s.kind != GAUGE:
                continue
            if rain:
                k = B["chuk.storm"] if self.weather == "storm" else 1.0
                s.inv["물"] = round(min(999.0, s.inv.get("물", 0) + B["chuk.rate"] * k * step), 1)
                s.inv["비 온 날"] = self.day_no
            if s.inv.get("읽은 날") == self.day_no:
                read.append((s.x, s.y))
        self._chuk_today = read

    def chuk_grow(self, s):
        """farming 자람 배율: 오늘 잰 측우기 둘레 밭·논."""
        r = B["chuk.r"]
        for x, y in getattr(self, "_chuk_today", ()):
            if abs(x - s.x) <= r and abs(y - s.y) <= r and dist(x, y, s.x, s.y) <= r:
                return B["chuk.grow"]
        return 1.0

    def _cmd_chuk_read(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != GAUGE or dist(s.x, s.y, p.x, p.y) > B["chuk.reach"]:
            return p.say("측우기 곁에서 잰다.")
        if s.inv.get("읽은 날") == self.day_no:
            return p.say(f"오늘은 벌써 쟀다. 고인 물 {s.inv.get('지난', 0):g}mm.")
        mm = s.inv.get("물", 0)
        s.inv["지난"] = mm
        s.inv["물"] = 0
        s.inv["읽은 날"] = self.day_no
        self.structs_changed = True
        self._chuk_today = list(getattr(self, "_chuk_today", ())) + [(s.x, s.y)]
        p.chuk_reads = getattr(p, "chuk_reads", 0) + 1
        p.chuk_mm = round(getattr(p, "chuk_mm", 0.0) + mm, 1)
        snow = self.season == "겨울"
        dry = self.day_no - s.inv.get("비 온 날", self.day_no - 99) if mm <= 0 else 0
        if mm > 0:
            msg = f"측우기에 {'눈 녹은 ' if snow else ''}물이 {mm:g}mm 고였다. " + ("흠뻑 왔다. 밭에 물은 넉넉하다." if mm >= B["chuk.much"] else "알맞게 왔다.")
        elif dry > B["chuk.dry_days"] and not snow:
            p.chuk_dry = getattr(p, "chuk_dry", 0) + 1
            msg = f"측우기가 바짝 말랐다. {dry if dry < 99 else '여러'}날째 비가 없다. 가뭄 기미다. 밭에 물을 대자."
        else:
            msg = "측우기가 비어 있다. 아직 비가 안 왔다."
        p.say(msg + " 재어 둔 날은 둘레 밭에 물을 헤아려 대니 곡식이 잘 자란다.", "good")
