"""글방 (육백째 장 "글방").

- 지하철에서 온 사람은 글을 안다. 모닥불 가에서 아는 이웃(정 B["seo.trust"] 넘게)에게 한글을 가르친다
  (seo_teach{id}, 불 곁·이웃 B["seo.r"]m 안, 손가락이나 꼬챙이로 땅바닥에, 이웃마다 하루 한 번).
  자작나무 껍질(595장)이 있으면 한 장 써서 또박또박 적어 주니 두 번 배운 셈이다.
- B["seo.need"]번 배우면 그 이웃은 제 이름을 쓴다: 정 +B["seo.bond"], 마을 연대기에. 그 뒤로 불가에서 쉴 때면
  땅바닥에 아는 글자를 끄적인다 (view seo.lit → render drawGroundWord).
- 기록: seo_lessons{봇 id: 배운 번}(저장), seo_students(글 깨친 이웃 수), seo_taught(가르친 번). 마을: seo_day{봇 id: 날}(저장 안 함).
"""
import zlib

from ..config import B
from ..terrain import dist

WORDS = ["불", "물", "나무", "밥", "집", "해", "달", "별", "엄마", "고마워", "봄", "눈", "친구"]


class GeulbangSystem:
    COMMANDS = {"seo_teach": ("_cmd_seo_teach", True)}

    def _seo_lessons(self, p):
        d = getattr(p, "seo_lessons", None)
        if d is None:
            d = p.seo_lessons = {}
        return d

    def _seo_bot_ok(self, p, o):
        return (o is not None and o.bot and o.alive and o.active and o.id in p.known
                and o.bot.helped.get(p.id, 0) >= B["seo.trust"])

    def _seo_today(self):
        d = getattr(self, "seo_day", None)
        if d is None:
            d = self.seo_day = {}
        return d

    def seo_n(self, p, o):
        return int(self._seo_lessons(p).get(str(o.id), 0))

    def _cmd_seo_teach(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not self._seo_bot_ok(p, o) or dist(o.x, o.y, p.x, p.y) > B["seo.r"]:
            return p.say("친한 이웃 곁에서 가르친다.") or True
        if not self.fire_at(p.x, p.y):
            return p.say("모닥불 가에 둘러앉아야 땅바닥 글씨가 보인다.") or True
        need = int(B["seo.need"])
        n = self.seo_n(p, o)
        if n >= need:
            return p.say(f"{self.label_for(p, o)}은(는) 벌써 제 이름을 쓴다.") or True
        if self._seo_today().get(o.id) == self.day_no:
            return p.say("오늘은 이만. 한꺼번에 많이 가르치면 다 잊는다.") or True
        self._seo_today()[o.id] = self.day_no
        step = 1
        if p.take("자작나무 껍질"):
            step = 2
        n = min(need, n + step)
        self._seo_lessons(p)[str(o.id)] = n
        p.seo_taught = getattr(p, "seo_taught", 0) + 1
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        nm = self.label_for(p, o)
        first = o.name[:1] if o.name else "가"
        if n >= need:
            p.seo_students = getattr(p, "seo_students", 0) + 1
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["seo.bond"])
            p.say(f"{nm}이(가) 나뭇가지를 꼭 쥐고 땅바닥에 삐뚤빼뚤 제 이름을 썼다. '{o.name}'. 한참을 들여다보더니 씩 웃는다. "
                  "이 땅에 처음 생긴 글씨다.", "good")
            o.say(f"{o.name}... 이게 나야? 내 이름이 여기 있어!")
            self.chr_add(f"{p.name}이(가) {o.name}에게 글을 가르쳐, {o.name}이(가) 처음으로 제 이름을 썼다")
            return True
        lines = {1: f"'ㄱ, ㄴ, ㄷ...' 땅바닥에 자음을 쓰고 {nm}이(가) 따라 그린다. 갸우뚱.",
                 2: f"'가, 나, 다' 소리 내어 읽으니 {nm}이(가) 무릎을 탁 친다.",
                 3: f"'불', '물'을 써 주니 {nm}이(가) 모닥불과 강을 번갈아 가리킨다.",
                 4: f"{nm}이(가) 제 이름 첫 글자 '{first}'를 혼자 써 보인다. 거의 다 왔다."}
        p.say(lines.get(n, f"{nm}에게 글을 가르쳤다 ({n}/{need}).") + (" 자작나무 껍질에 또박또박 적어 주니 배움이 빠르다." if step == 2 else ""), "good")
        return True

    def seo_view(self, p):
        """{can: [[id, 이름, x, y, 배운 번]] (불가·곁·오늘 아직), lit: [[x, y, 글자]] (글 깨친 이웃이 불가에서 쉴 때), n: 깨친 수}."""
        if p.bot:
            return None
        need = int(B["seo.need"])
        can, lit = [], []
        fire_here = bool(self.fire_at(p.x, p.y))
        today = self._seo_today()
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.id not in p.known:
                continue
            n = self.seo_n(p, o)
            if n >= need:
                if dist(o.x, o.y, p.x, p.y) <= 40 and self.fire_at(o.x, o.y) and not o.action:
                    w = WORDS[zlib.crc32(f"seo:{o.id}:{self.day_no}".encode()) % len(WORDS)]
                    lit.append([round(o.x + 0.9, 1), round(o.y + 0.6, 1), w if (self.day_no + o.id) % 3 else o.name])
            elif fire_here and self._seo_bot_ok(p, o) and dist(o.x, o.y, p.x, p.y) <= B["seo.r"] * 4 and today.get(o.id) != self.day_no:
                can.append([o.id, o.name, round(o.x, 1), round(o.y, 1), n])
        if not can and not lit and not getattr(p, "seo_taught", 0):
            return None
        return {"can": can[:4], "lit": lit[:6], "n": getattr(p, "seo_students", 0)}
