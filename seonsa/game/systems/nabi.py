"""나비 (육백열하나째 장 "나비").

- 봄·여름 맑은 낮(nab_on)이면 풀밭과 꽃밭에 나비가 팔랑인다 (그림).
- 올해 첫 나비 (봄, 풀밭이나 핀 꽃밭 곁에서 해마다 한 번, _step_nabi): 무슨 나비를 먼저 보았느냐로 한 해를 점친다.
  · 노랑나비 — 올해 운이 좋다: 기쁨 B["nab.joy"], 고향 생각이 덜하다 (_hyang_add −B["nab.hyang"]).
  · 흰나비 — 근심이 든다 (외로움 +B["nab.worry"]). 이웃에게 털어놓으면(nab_tell) 근심이 걷힌다.
  · 호랑나비 — 기운이 난다: 피로 −B["nab.tiger"].
  색은 crc32("nab:id:해") 로 정해진다 (world rng 안 씀).
- 첫 나비 이야기(nab_tell{id}): 아는 이웃 곁(B["nab.r"]m)에서 해마다 이웃마다 한 번. 이웃도 올해 첫 나비를 말해 준다.
  같은 나비면 "우리 똑같네!" 정 +2, 아니면 +1. 흰나비 근심은 처음 털어놓을 때 걷힌다 (lonely_ease).
- 나비가 꽃가루를 옮긴다: 봄·여름, 꽃이 B["nab.need"]송이 넘게 핀 꽃밭 B["nab.grow_r"]m 안 밭은
  B["nab.grow"]배 잘 자란다 (farming, nab_grow). 꽃밭을 밭 곁에 가꿀 까닭.
- 기록: nab_year, nab_color, nab_seen, nab_tells, nab_same, nab_told(해, [id…]), nab_worry.
"""
import zlib

from ..config import B
from ..terrain import DAY_LEN, MEADOW, dist

COLORS = ("노랑나비", "흰나비", "호랑나비")
BED = "꽃밭"


class NabiSystem:
    COMMANDS = {"nab_tell": ("_cmd_nab_tell", True)}

    def _nab_year(self):
        return ((self.day_no - 1) // 6 + 1) // 4

    def nab_season(self):
        return self.season in ("봄", "여름")

    def nab_on(self):
        return (self.nab_season() and DAY_LEN * 0.2 <= self.tod <= DAY_LEN * 0.8
                and self.weather not in ("rain", "storm") and not self.foggy())

    def nab_color_of(self, pid, year=None):
        y = self._nab_year() if year is None else year
        return zlib.crc32(f"nab:{pid}:{y}".encode()) % len(COLORS)

    def _nab_beds(self):
        return [s for s in self.structs.values() if s.kind == BED and self.fb_count(s) >= B["nab.need"]]

    def nab_grow(self, s):
        """farming 자람 배율: 핀 꽃밭 곁 밭은 나비가 꽃가루를 옮겨 잘 자란다."""
        if not self.nab_season():
            return 1.0
        r = B["nab.grow_r"]
        for b in self._nab_beds():
            if dist(b.x, b.y, s.x, s.y) <= r:
                return B["nab.grow"]
        return 1.0

    def _nab_spot_ok(self, p):
        if self.cell(p.x, p.y) == MEADOW:
            return True
        return any(dist(b.x, b.y, p.x, p.y) <= B["nab.bed_r"] for b in self._nab_beds())

    def _step_nabi(self, dt):
        self._nab_acc = getattr(self, "_nab_acc", 0.0) + dt
        if self._nab_acc < 2.0:
            return
        self._nab_acc = 0.0
        if not self.nab_on() or self.season != "봄":
            return
        year = self._nab_year()
        for p in self.people.values():
            if p.bot or not p.alive or not p.present or getattr(p, "nab_year", None) == year:
                continue
            if not self._nab_spot_ok(p):
                continue
            self.nab_first(p, year)

    def nab_first(self, p, year):
        c = self.nab_color_of(p.id, year)
        p.nab_year, p.nab_color = year, c
        p.nab_seen = getattr(p, "nab_seen", 0) + 1
        p.nab_told = [year, []]
        if c == 0:
            p.joy = max(getattr(p, "joy", 0.0), B["nab.joy"])
            self._hyang_add(p, -B["nab.hyang"])
            p.say("올봄 처음 본 나비가 노랑나비다! 첫 나비가 노라면 한 해 운이 좋다던데. 괜히 웃음이 난다.", "good")
        elif c == 1:
            p.nab_worry = year
            p.lonely = self.lonely_of(p) + B["nab.worry"]
            p.say("올봄 처음 본 나비가 흰나비다... 흰나비를 먼저 보면 근심이 든다던데. 누구한테 털어놓으면 나으려나.", "warn")
        else:
            p.fatigue = max(0.0, getattr(p, "fatigue", 0.0) - B["nab.tiger"])
            p.say("올봄 첫 나비는 커다란 호랑나비! 날개 무늬가 범 같다. 올해는 기운 차게 살겠다.", "good")
        p.out.append({"k": "nab", "c": c})
        if p.nab_seen == 1:
            self.chr_add(f"{p.name}이(가) 올봄 첫 나비로 {COLORS[c]}를 보았다")

    def _nab_told_list(self, p):
        t = getattr(p, "nab_told", None)
        if not t or t[0] != self._nab_year():
            return []
        return t[1]

    def _cmd_nab_tell(self, p, msg):
        year = self._nab_year()
        if getattr(p, "nab_year", None) != year:
            return p.say("올해는 아직 첫 나비를 못 보았다. 봄 풀밭에 나가 보자.") or True
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or o.id not in p.known or not o.alive:
            return p.say("이야기할 사람이 없다.") or True
        if dist(o.x, o.y, p.x, p.y) > B["nab.r"]:
            return p.say(f"{o.name}에게 가까이 가서 말하자.") or True
        told = self._nab_told_list(p)
        if o.id in told:
            return p.say(f"{o.name}에겐 올해 첫 나비 이야기를 벌써 했다.") or True
        told.append(o.id)
        p.nab_told = [year, told]
        mine, theirs = p.nab_color, self.nab_color_of(o.id, year)
        same = mine == theirs
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + (2 if same else 1)
        p.nab_tells = getattr(p, "nab_tells", 0) + 1
        bits = [f"{o.name}: 나는 올봄에 {COLORS[theirs]}를 먼저 봤어요."]
        if same:
            p.nab_same = getattr(p, "nab_same", 0) + 1
            bits.append("우리 똑같네! 둘이 마주 보고 한참 웃었다.")
        if getattr(p, "nab_worry", None) == year:
            p.nab_worry = None
            self.lonely_ease(p, B["nab.ease"])
            bits.append("흰나비 근심을 털어놓으니 " + o.name + "이(가) '그런 건 말로 하면 날아가요' 하고 등을 두드려 주었다. 마음이 가볍다.")
        p.say(" ".join(bits), "good")
        return True

    def nab_view(self, p):
        """{c: 올해 첫 나비(없으면 -1), on: 나비 나는 때, beds: [[x,y]…] 곁 핀 꽃밭, tell: [[id,이름]…]}."""
        if p.bot:
            return None
        season = self.nab_season()
        if not season and getattr(p, "nab_year", None) != self._nab_year():
            return None
        on = self.nab_on()
        beds = [[round(b.x, 1), round(b.y, 1)] for b in self._nab_beds() if dist(b.x, b.y, p.x, p.y) <= 60] if on else []
        c = p.nab_color if getattr(p, "nab_year", None) == self._nab_year() else -1
        tell = []
        if c >= 0:
            told = self._nab_told_list(p)
            for o in self.people.values():
                if o.bot and o.alive and o.id in p.known and o.id not in told and dist(o.x, o.y, p.x, p.y) <= B["nab.r"]:
                    tell.append([o.id, o.name])
        near = self.dew_near(p.x, p.y) if (on and c < 0 and self.season == "봄") else None
        return {"c": c, "on": 1 if on else 0, "m": 1 if self.cell(p.x, p.y) == MEADOW else 0, "beds": beds, "tell": tell[:3],
                "near": list(near) if near else None}
