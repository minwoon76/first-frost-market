"""사투리 (오백스물여섯째 장 "사투리").

- 같은 열차를 탔어도 고향은 제각각이다. 주민마다 고향 말씨가 있다 (이름으로 정해짐: 경상·전라·충청·강원·제주).
- 아는 주민과 이야기를 나누면 (stl_talk{id}, 주민마다 하루 한 번) 그 고장 말을 한마디씩 배운다 (stl_known{고장: 배운 수}).
- 배운 말로 그 고장 사람에게 인사하면 (stl_greet{id}, 주민마다 하루 한 번) 반가워한다: 정 B["stl.bond"], 기쁨.
  모르는 고장 말로 하면 갸웃한다.
- 한 고장 말을 다 배우면 (PHRASES 수) 그 고장 사람 다 된 셈: 그 고장 주민과 처음 만나도 반긴다 (정 1).
- 기록: stl_known, stl_talks, stl_greets, stl_day{봇: 날}, stl_greet_day{봇: 날}.
"""
import zlib

from ..config import B
from ..terrain import dist

REGIONS = ("경상", "전라", "충청", "강원", "제주")
PHRASES = {
    "경상": (("밥 뭇나?", "밥 먹었어?"), ("고맙데이.", "고마워."), ("억수로 좋다!", "아주 좋다!"), ("단디 해라.", "똑바로 잘 해.")),
    "전라": (("밥 묵었는가?", "밥 먹었어?"), ("겁나 고마워라.", "정말 고마워."), ("허벌나게 좋다잉!", "엄청 좋다!"), ("거시기 혀.", "그거 해.")),
    "충청": (("밥 먹었슈?", "밥 먹었어?"), ("고마워유.", "고마워."), ("괜찮아유~", "괜찮아."), ("천천히 혀유.", "천천히 해.")),
    "강원": (("밥 먹었드래요?", "밥 먹었어?"), ("고맙드래요.", "고마워."), ("마커 좋드래요.", "다 좋아."), ("살살 하우야.", "살살 해.")),
    "제주": (("혼저 옵서예.", "어서 오세요."), ("고맙수다.", "고맙습니다."), ("하영 좋수다.", "많이 좋아요."), ("폭삭 속았수다.", "수고 많았어요.")),
}
GLAD = {"경상": "어데서 배웠노! 니 우리 동네 사람 다 됐네!", "전라": "오매, 어디서 배웠당가! 징하게 반갑네잉.",
        "충청": "아이구, 어디서 배웠대유? 반갑네유~", "강원": "어머이, 우리 말을 다 하드래요!", "제주": "아이고, 제주 말을 다 햄수다게!"}


class SaturiSystem:
    COMMANDS = {"stl_talk": ("_cmd_stl_talk", True), "stl_greet": ("_cmd_stl_greet", True)}

    def stl_region(self, bid):
        return REGIONS[zlib.crc32(f"stl:{bid}".encode()) % len(REGIONS)]

    def _stl_known(self, p, region):
        return (getattr(p, "stl_known", None) or {}).get(region, 0)

    def stl_can(self, p):
        """이야기 나눌(배울) 만한 아는 주민 (30m 안 가장 가까운)."""
        if p.bot:
            return None
        days = getattr(p, "stl_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known or days.get(str(o.id)) == self.day_no:
                continue
            if self._stl_known(p, self.stl_region(o.id)) >= len(PHRASES[self.stl_region(o.id)]):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def stl_greet_to(self, p):
        if p.bot:
            return None
        days = getattr(p, "stl_greet_day", None) or {}
        for o in self.people.values():
            if o.bot and o.alive and o.active and o.id in p.known and days.get(str(o.id)) != self.day_no \
                    and self._stl_known(p, self.stl_region(o.id)) > 0 and dist(o.x, o.y, p.x, p.y) <= B["stl.r"]:
                return o.id
        return None

    def stl_view(self, p):
        k = getattr(p, "stl_known", None) or {}
        return [[r, k.get(r, 0), len(PHRASES[r])] for r in REGIONS if k.get(r)]

    def _stl_bot(self, p, bid):
        o = self.people.get(bid)
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["stl.r"]:
            return None
        return o

    def _cmd_stl_talk(self, p, msg):
        o = self._stl_bot(p, msg.get("id"))
        if not o:
            return p.say("이야기 나눌 이웃이 곁에 없다.")
        days = dict(getattr(p, "stl_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}와(과)는 오늘 실컷 이야기했다.")
        days[str(o.id)] = self.day_no
        p.stl_day = days
        p.stl_talks = getattr(p, "stl_talks", 0) + 1
        reg = self.stl_region(o.id)
        n = self._stl_known(p, reg)
        ph = PHRASES[reg]
        if n >= len(ph):
            p.say(f"{o.name}: \"이제 내보다 {reg}도 말을 더 잘하는 거 같은데?\"", "info")
            return True
        known = dict(getattr(p, "stl_known", None) or {})
        known[reg] = n + 1
        p.stl_known = known
        say, mean = ph[n]
        p.say(f"{o.name}은(는) {reg}도 사람이다. \"{say}\" …'{mean}'이라는 뜻이란다. ({reg}도 말 {n + 1}/{len(ph)})", "info")
        if n + 1 == len(ph):
            p.joy = max(getattr(p, "joy", 0.0), B["stl.joy"])
            p.say(f"{reg}도 말을 다 배웠다! 이제 {reg}도 사람을 만나면 고향 사람처럼 반겨 줄 것이다.", "good")
            for q in self.people.values():
                if q.bot and q.alive and self.stl_region(q.id) == reg and isinstance(getattr(q.bot, "helped", None), dict):
                    q.bot.helped[p.id] = max(q.bot.helped.get(p.id, 0), 1)
        return True

    def _cmd_stl_greet(self, p, msg):
        o = self._stl_bot(p, msg.get("id"))
        if not o:
            return p.say("인사할 이웃이 곁에 없다.")
        days = dict(getattr(p, "stl_greet_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say("오늘은 벌써 인사했다.")
        reg = self.stl_region(o.id)
        n = self._stl_known(p, reg)
        if n <= 0:
            return p.say(f"{o.name}의 고향 말은 아직 모른다.")
        days[str(o.id)] = self.day_no
        p.stl_greet_day = days
        p.stl_greets = getattr(p, "stl_greets", 0) + 1
        say = PHRASES[reg][int(self.rng.random() * n) % n][0]
        if isinstance(getattr(o.bot, "helped", None), dict):
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["stl.bond"])
        p.joy = max(getattr(p, "joy", 0.0), B["stl.joy"] * 0.5)
        p.say(f"\"{say}\" {o.name}의 눈이 휘둥그레진다. \"{GLAD[reg]}\"", "good")
        return True
