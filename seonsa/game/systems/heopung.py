"""허풍 (오백마흔셋째 장 "허풍").

- 곁(30m 안 가장 가까운)의 아는 주민에게 하루 한 번 내 자랑을 늘어놓는다 (hpg_brag{id, k, size}).
  자랑거리(TOPICS)는 내가 정말 해 본 일만: 잡은 호랑이·멧돼지, 가장 큰 물고기, 제기·물수제비 최고, 씨름·팔씨름 이긴 판…
- size 0 = 있는 그대로, 1 = 조금 부풀려 ×2, 2 = 허풍 ×B["hpg.big"].
  · 그대로: 믿는다. 정 +1 (자랑거리가 B["hpg.wow"] 넘게 굉장하면 +2).
  · 부풀리면 B["hpg.b1"], 허풍이면 B["hpg.b2"] 확률로 넘어간다 (주민 됨됨이 crc32 로 귀가 얇거나 눈치가 빠르다 ±B["hpg.naive"],
    도둑은 늘 눈치가 빠르다). 넘어가면 정 +2/+3, 기쁨. 들키면 "에이, 거짓말!" 앙금 +1 (memory_bad, 소문으로 번진다).
  · 같은 주민에게 들킨 적 있으면 (hpg_liar) 그 주민은 다시는 부풀린 말을 안 믿는다.
- 기록: hpg_n, hpg_tall(넘어간 허풍), hpg_caught, hpg_day{봇: 날}, hpg_liar[봇들].
"""
import zlib

from ..config import B
from ..terrain import dist

TOPICS = (   # (기록 이름, 자랑 말 틀, 단위)
    ("kills", "호랑이를 {v}마리나 잡았다", "마리"),
    ("boar_kills", "멧돼지를 {v}마리 때려잡았다", "마리"),
    ("wc_best", "{v}cm 짜리 물고기를 낚았다", "cm"),
    ("salmon_caught", "연어를 {v}마리 건져 올렸다", "마리"),
    ("jegi_best", "제기를 {v}번 내리 찼다", "번"),
    ("mulsu_best", "물수제비를 {v}번 튀겼다", "번"),
    ("ssireum_wins", "씨름에서 {v}판을 이겼다", "판"),
    ("arm_wins", "팔씨름에서 {v}판을 이겼다", "판"),
)
WOW = {"kills": 1, "boar_kills": 3, "wc_best": 50, "salmon_caught": 5, "jegi_best": 20, "mulsu_best": 8, "ssireum_wins": 5, "arm_wins": 5}


class HeopungSystem:
    COMMANDS = {"hpg_brag": ("_cmd_hpg_brag", True)}

    def hpg_topics(self, p):
        return [[k, int(getattr(p, k, 0) or 0)] for k, _t, _u in TOPICS if (getattr(p, k, 0) or 0) > 0]

    def hpg_can(self, p):
        if p.bot or not self.hpg_topics(p):
            return None
        days = getattr(p, "hpg_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known or days.get(str(o.id)) == self.day_no:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        return best

    def hpg_odds(self, p, o, size):
        if size <= 0:
            return 1.0
        if str(o.id) in (getattr(p, "hpg_liar", None) or []):
            return 0.0
        k = B["hpg.b1"] if size == 1 else B["hpg.b2"]
        n = (zlib.crc32(o.name.encode()) % 3) - 1   # -1 눈치 빠름, 0, +1 귀가 얇음
        if getattr(o.bot, "role", "") == "thief":
            n = -1
        return max(0.0, min(1.0, k + n * B["hpg.naive"]))

    def _cmd_hpg_brag(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["hpg.r"]:
            return p.say("자랑을 들어 줄 이웃이 곁에 없다.") or True
        days = dict(getattr(p, "hpg_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}: \"그 얘긴 아까 들었어.\"", "info") or True
        k = msg.get("k")
        tpl = next((t for kk, t, _u in TOPICS if kk == k), None)
        v = int(getattr(p, k, 0) or 0) if tpl else 0
        if not tpl or v <= 0:
            return p.say("해 본 적도 없는 일을 자랑할 순 없지.") or True
        size = max(0, min(2, int(msg.get("size", 0) or 0)))
        told = v * (1, 2, int(B["hpg.big"]))[size]
        days[str(o.id)] = self.day_no
        p.hpg_day = days
        p.hpg_n = getattr(p, "hpg_n", 0) + 1
        line = f"\"내가 말이야, {tpl.format(v=told)}!\" "
        if self.rng.random() < self.hpg_odds(p, o, size):
            gain = (2 if v >= WOW.get(k, 1e9) else 1) if size == 0 else size + 1
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + gain
            p.joy = max(getattr(p, "joy", 0.0), B["hpg.joy"])
            if size:
                p.hpg_tall = getattr(p, "hpg_tall", 0) + 1
                line += f"{o.name}이(가) 눈이 휘둥그레진다. \"정말? 세상에!\" (넘어갔다. 속이 좀 찔린다)"
            else:
                line += f"{o.name}: \"오, 대단한데!\" 고개를 끄덕인다."
            p.say(line, "good")
        else:
            o.bot.memory_bad[p.id] = o.bot.memory_bad.get(p.id, 0) + 1
            p.hpg_caught = getattr(p, "hpg_caught", 0) + 1
            p.hpg_liar = list(getattr(p, "hpg_liar", None) or []) + [str(o.id)]
            p.say(line + f"{o.name}: \"에이, 거짓말! {v}{next(u for kk, _t, u in TOPICS if kk == k)}인 거 다 알아.\" 얼굴이 화끈하다. (앙금이 남았다)", "warn")
        return True

    def hpg_view(self, p):
        o = self.hpg_can(p)
        if not o:
            return None
        return [o.id, o.name, self.hpg_topics(p), [round(self.hpg_odds(p, o, s) * 100) for s in (0, 1, 2)]]
