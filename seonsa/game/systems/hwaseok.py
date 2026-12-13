"""화석 (오백일흔일곱째 장 "화석").

- 바위 언덕·벼랑 곁(B["hws.r"]m 안에 바위나 벼랑 칸)에서 돌괭이나 돌도끼로 바위를 쪼개면 (hws_dig, 하루 B["hws.tries"]번)
  B["hws.find"] 확률로 화석이 나온다. 비 온 뒤 B["hws.rain_days"]일 안이면 깎인 바위가 드러나 확률이 B["hws.rain_k"]배.
  한 번 쪼갤 때마다 고단함 +B["hws.cost"].
- 화석은 여섯 갈래 (흔한 것부터): 조개 화석·고사리 화석·물고기 화석·삼엽충·암모나이트·공룡 뼈.
  가방엔 "화석" 하나로 들고 (값어치), 무엇을 찾았는지는 p.hws {갈래: 수} 에 적힌다.
  처음 찾은 갈래마다 학교 과학 시간이 떠오른다. 여섯 갈래를 다 모으면 마을 이야기에 남는다.
- 아는 주민 곁(B["hws.show_r"]m)에서 화석을 보여 주면 (hws_show{id}, 하루 한 번) 신기해한다: 정 +1,
  탐험가는 +B["hws.explorer"].
- 기록: hws(갈래별 수), hws_digs, hws_found, hws_day·hws_n(오늘 쪼갠 번), hws_show_day, hws_shows, hws_all.
"""
from ..config import B
from ..core import CYCLE
from ..terrain import CLIFF, ROCK, dist

KINDS = (("조개 화석", 40), ("고사리 화석", 25), ("물고기 화석", 15), ("삼엽충", 10), ("암모나이트", 7), ("공룡 뼈", 3))
TOOLS = ("돌괭이", "돌도끼", "쇠도끼", "청동 도끼")
FIRST = {
    "조개 화석": "돌 속에 조개 무늬가 그대로 찍혀 있다. 여기가 옛날엔 바다였다는 건가?",
    "고사리 화석": "고사리 잎이 돌에 납작하게 눌려 있다. 몇백만 년 묵은 나물이다.",
    "물고기 화석": "뼈 마디마디가 다 보이는 물고기다. 비늘까지 새겨져 있다.",
    "삼엽충": "세 갈래로 나뉜 벌레 등딱지… 중학교 과학책 표지에 있던 그 삼엽충이다!",
    "암모나이트": "빙글빙글 감긴 달팽이 껍데기 같은 돌. 박물관 유리장 안에서 본 암모나이트다!",
    "공룡 뼈": "바위 속에 내 팔뚝만 한 뼈마디가 박혀 있다. 이건… 공룡이다. 소름이 쫙 돋는다.",
}


class HwaseokSystem:
    COMMANDS = {"hws_dig": ("_cmd_hws_dig", True), "hws_show": ("_cmd_hws_show", True)}

    def hws_rock(self, p):
        r = B["hws.r"]
        for dx, dy in ((0, 0), (r, 0), (-r, 0), (0, r), (0, -r), (r * 0.7, r * 0.7), (-r * 0.7, r * 0.7), (r * 0.7, -r * 0.7), (-r * 0.7, -r * 0.7)):
            if self.cell(p.x + dx, p.y + dy) in (ROCK, CLIFF):
                return True
        return False

    def _hws_tool(self, p):
        return next((t for t in TOOLS if p.inv.get(t, 0) >= 1), None)

    def _hws_left(self, p):
        used = getattr(p, "hws_n", 0) if getattr(p, "hws_day", None) == self.day_no else 0
        return int(B["hws.tries"]) - used

    def hws_can_dig(self, p):
        return not p.bot and self.dark < 0.5 and self._hws_left(p) > 0 and bool(self._hws_tool(p)) and self.hws_rock(p)

    def _hws_set(self, p):
        h = getattr(p, "hws", None)
        return dict(h) if isinstance(h, dict) else {}

    def _cmd_hws_dig(self, p, msg):
        if not self.hws_rock(p):
            return p.say("바위 언덕이나 벼랑 곁에서 쪼개 보자.") or True
        tool = self._hws_tool(p)
        if not tool:
            return p.say("맨손으론 바위를 못 쪼갠다. 돌괭이나 돌도끼가 있어야 한다.") or True
        if self.dark >= 0.5:
            return p.say("어두워서 돌 무늬가 안 보인다. 낮에 하자.") or True
        if self._hws_left(p) <= 0:
            return p.say("오늘은 팔이 저려서 더는 못 쪼개겠다.") or True
        if getattr(p, "hws_day", None) != self.day_no:
            p.hws_day, p.hws_n = self.day_no, 0
        p.hws_n += 1
        p.hws_digs = getattr(p, "hws_digs", 0) + 1
        if hasattr(self, "_mom_set"):
            self._mom_set(p, getattr(p, "fatigue", 0.0) + B["hws.cost"])
        chance = B["hws.find"]
        if self.t - getattr(self, "last_rain", -1e9) <= B["hws.rain_days"] * CYCLE:
            chance *= B["hws.rain_k"]
        if self.rng.random() >= chance:
            return p.say(f"{tool}로 바위를 쩍 쪼갰다. 돌가루만 날린다. (오늘 {self._hws_left(p)}번 더)", "info") or True
        total = sum(w for _, w in KINDS)
        roll, kind = self.rng.random() * total, KINDS[0][0]
        for k, wgt in KINDS:
            if roll < wgt:
                kind = k
                break
            roll -= wgt
        if p.add("화석", 1) <= 0:
            return p.say(f"{kind}이(가) 나왔는데 가방이 꽉 찼다. 아깝다.") or True
        h = self._hws_set(p)
        first = kind not in h
        h[kind] = h.get(kind, 0) + 1
        p.hws = h
        p.hws_found = getattr(p, "hws_found", 0) + 1
        p.out.append({"k": "got", "m": f"+화석 ({kind})", "item": "화석"})
        if first:
            p.say(f"쩍 갈라진 돌 속에서 {kind}! {FIRST[kind]} ({len(h)}/{len(KINDS)}갈래)", "good")
            if len(h) == len(KINDS) and not getattr(p, "hws_all", 0):
                p.hws_all = 1
                self.chr_add(f"{p.name}이(가) 여섯 갈래 화석을 다 모았다 (공룡 뼈까지!)")
            elif kind == "공룡 뼈":
                self.chr_add(f"{p.name}이(가) 바위 속에서 공룡 뼈를 찾았다")
        else:
            p.say(f"돌 속에서 {kind}이(가) 또 나왔다. ({kind} {h[kind]}개째)", "good")
        return True

    def _hws_bot(self, p, bid):
        o = self.people.get(bid)
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["hws.show_r"]:
            return None
        return o

    def hws_show_target(self, p):
        if p.bot or not p.inv.get("화석") or getattr(p, "hws_show_day", None) == self.day_no:
            return None
        best, bd = None, 30.0
        for o in self.people.values():
            if o.bot and o.alive and o.active and o.id in p.known:
                d = dist(o.x, o.y, p.x, p.y)
                if d < bd:
                    best, bd = o, d
        return best

    def _cmd_hws_show(self, p, msg):
        o = self._hws_bot(p, msg.get("id"))
        if not o:
            return p.say("보여 줄 이웃 곁으로 가자.") or True
        if not p.inv.get("화석"):
            return p.say("보여 줄 화석이 없다.") or True
        if getattr(p, "hws_show_day", None) == self.day_no:
            return p.say("오늘은 이미 화석 자랑을 했다. 너무 하면 질린다.") or True
        p.hws_show_day = self.day_no
        p.hws_shows = getattr(p, "hws_shows", 0) + 1
        h = self._hws_set(p)
        rare = next((k for k, _ in reversed(KINDS) if h.get(k)), "조개 화석")
        n = int(B["hws.explorer"]) if getattr(o.bot, "role", None) == "explorer" else 1
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + n
        if n > 1:
            p.say(f"{o.name}: \"{rare}?! 이거 진짜예요? 우와, 어디서 났어요? 저도 데려가요!\" 눈이 반짝반짝하다.", "good")
        else:
            p.say(f"{o.name}이(가) {rare}을(를) 이리저리 돌려 본다. \"돌에 이런 게 박혀 있다니, 신기하네요.\"", "good")
        return True

    def hws_view(self, p):
        if p.bot:
            return None
        o = self.hws_show_target(p)
        h = self._hws_set(p)
        tool = self._hws_tool(p)
        if not tool and not o and not h:
            return None
        return {"dig": 1 if self.hws_can_dig(p) else 0, "left": max(0, self._hws_left(p)), "tool": 1 if tool else 0,
                "kinds": [[k, h.get(k, 0)] for k, _ in KINDS], "show": [o.id, o.name, round(o.x, 1), round(o.y, 1),
                1 if dist(o.x, o.y, p.x, p.y) <= B["hws.show_r"] else 0] if o else None}
