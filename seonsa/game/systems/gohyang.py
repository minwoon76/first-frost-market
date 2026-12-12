"""고향 생각 (오백스물셋째 장 "고향 생각").

- 깨어 있는 사람에겐 고향 생각(p.hyang 0~100)이 천천히 쌓인다 (_step_gohyang, 초마다 B["hyang.rise"]).
  밤엔 ×2, 비 오면 ×2. 열차 칸이 또 처박히는 쇳소리를 들으면 단번에 B["hyang.train"] (hyang_train, 하루 한 번).
  내 집 곁(불 피운 집)에 있으면 ×B["hyang.home"]만 쌓인다.
- B["hyang.blue"]를 넘으면 멍하니 일손이 굼뜨다 (모으기 ×B["hyang.slow"], hyang_slow). 처음 넘을 땐 혼잣말.
- 달래기:
  · 옛 물건 꺼내 보기 (hyang_keep{item}): 휴대폰·사원증·교통카드·볼펜… 물건마다 하루 한 번, B["hyang.keep"] 덜고 옛 기억 한 토막.
  · 옛날 이야기 나누기 (hyang_talk{id}): 곁(B["hyang.r"]m)의 이웃과 사람마다 하루 한 번. 주민도 같은 열차를 타고 왔다.
    둘 다 B["hyang.talk"] 덜고 정 1.
- 달래기를 B["hyang.settle"]번 하면 "이제 여기가 내 집이다" (hyang_home): 그 뒤로는 ×B["hyang.settled"]만 쌓인다.
- 기록: hyang, hyang_blue_n, hyang_cures, hyang_home, hyang_keep_day{물건: 날}, hyang_talk_day{id: 날}.
"""
from ..config import B
from ..terrain import dist
from .village import struct_role

KEEP = {
    "휴대폰": "휴대폰을 켜 본다. 배경화면 속 식구들이 웃고 있다. 이 사진을 찍던 날은 비가 왔었지.",
    "사원증": "사원증 사진 속 내가 낯설다. 넥타이를 매고 억지로 웃던 얼굴. …그래도 그땐 그게 내 자리였다.",
    "교통카드": "교통카드를 만지작거린다. 잔액 3,450원. 출근길 2호선, 그 사람 냄새, 그 소음.",
    "볼펜": "볼펜 똑딱이를 몇 번 눌러 본다. 회의 시간마다 하던 버릇이다. 피식 웃음이 난다.",
    "호루라기": "호루라기를 입에 대 본다. 운동장의 아이들 함성이 들리는 것 같다.",
    "이어폰": "줄 꼬인 이어폰을 귀에 꽂아 본다. 아무 소리도 안 나는데, 늘 듣던 노래가 머릿속에 흐른다.",
    "넥타이": "넥타이를 손에 감아 본다. 매일 아침 거울 앞에서 매던 매듭. 이제 이걸로 장작을 묶는다.",
    "출근 외투": "출근 외투 주머니에서 영수증 한 장이 나온다. 편의점 삼각김밥, 1,200원.",
    "우산": "접이식 우산을 펴 본다. 지하철역 앞에서 산 오천 원짜리. 여기 비는 그때 비보다 차다.",
    "초코바": "초코바 포장지를 만지작거린다. 야근하며 먹던 맛. …아껴 두자.",
}
TALES = ("출근길 지옥철 얘기를 하다 둘 다 웃음이 터졌다.", "치킨이랑 맥주 얘기를 하다 둘 다 침을 꿀꺽 삼켰다.",
         "두고 온 식구 얘기를 하다 잠시 말이 끊겼다. 그래도 털어놓으니 한결 낫다.", "월요일 아침 회의 얘기에 같이 몸서리를 쳤다.",
         "편의점 도시락 얘기를 하다 서로 제일 좋아하던 걸 맞혀 보았다.", "그날 아침 지하철에서 뭘 하고 있었는지 이야기했다.")


class GohyangSystem:
    COMMANDS = {"hyang_keep": ("_cmd_hyang_keep", True), "hyang_talk": ("_cmd_hyang_talk", True)}

    def hyang_of(self, p):
        return getattr(p, "hyang", 0.0)

    def hyang_blue(self, p):
        return self.hyang_of(p) >= B["hyang.blue"]

    def hyang_slow(self, p):
        return B["hyang.slow"] if (not p.bot and self.hyang_blue(p)) else 1.0

    def _hyang_at_home(self, p):
        for s in self.structs.values():
            if getattr(s, "owner", None) == p.id and struct_role(s.kind) == "shelter" and dist(s.x, s.y, p.x, p.y) < 10:
                return True
        return False

    def _step_gohyang(self, dt):
        self._hyang_t = getattr(self, "_hyang_t", 0.0) + dt
        if self._hyang_t < 10.0:
            return
        span, self._hyang_t = self._hyang_t, 0.0
        night, rain = self.is_night, self.weather in ("rain", "storm")
        for p in self.people.values():
            if p.bot or not p.alive or not p.active or p.downed:
                continue
            if p.action and p.action.get("kind") == "sleep":
                continue
            k = (2.0 if night else 1.0) * (2.0 if rain else 1.0)
            if getattr(p, "hyang_home", False):
                k *= B["hyang.settled"]
            if self._hyang_at_home(p):
                k *= B["hyang.home"]
            self._hyang_add(p, B["hyang.rise"] * span * k)

    def _hyang_add(self, p, n):
        before = self.hyang_of(p)
        p.hyang = max(0.0, min(100.0, before + n))
        if before < B["hyang.blue"] <= p.hyang:
            p.hyang_blue_n = getattr(p, "hyang_blue_n", 0) + 1
            p.say("문득 손이 멈춘다. …다들 잘 있을까. 고향 생각에 일이 손에 안 잡힌다. (옛 물건을 꺼내 보거나 이웃과 옛날 이야기를 나누자)", "info")

    def hyang_train(self):
        """열차 칸이 또 처박힐 때 (survival)."""
        for p in self.people.values():
            if not p.bot and p.alive and p.active and not p.waiting_train and self.t - getattr(p, "born", self.t) > 60 \
                    and getattr(p, "hyang_train_day", None) != self.day_no:
                p.hyang_train_day = self.day_no
                self._hyang_add(p, B["hyang.train"] * (B["hyang.settled"] if getattr(p, "hyang_home", False) else 1.0))

    def hyang_keeps(self, p):
        days = getattr(p, "hyang_keep_day", None) or {}
        return [k for k in KEEP if p.inv.get(k) and days.get(k) != self.day_no]

    def hyang_talk_to(self, p):
        if p.bot or not self.hyang_blue(p):
            return None
        days = getattr(p, "hyang_talk_day", None) or {}
        best, bd = None, 30.0
        for o in self.people.values():
            if o is p or not o.alive or not o.active or o.downed or o.id not in p.known or days.get(str(o.id)) == self.day_no:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o.id, d
        return best

    def _hyang_cure(self, p, n):
        self._hyang_add(p, -n)
        p.hyang_cures = getattr(p, "hyang_cures", 0) + 1
        if not getattr(p, "hyang_home", False) and p.hyang_cures >= B["hyang.settle"]:
            p.hyang_home = True
            p.joy = max(getattr(p, "joy", 0.0), B["hyang.joy"])
            p.say("모닥불 연기, 이웃들 웃음소리, 손에 밴 흙냄새. …언제부턴가 이곳이 낯설지 않다. 이제 여기가 내 집이다.", "good")
            if hasattr(self, "chr_add"):
                self.chr_add(f"{p.name}이(가) '이제 여기가 내 집'이라고 했다.")

    def _cmd_hyang_keep(self, p, msg):
        item = msg.get("item")
        if item not in KEEP or not p.inv.get(item):
            return p.say("꺼내 볼 옛 물건이 없다.")
        days = dict(getattr(p, "hyang_keep_day", None) or {})
        if days.get(item) == self.day_no:
            return p.say("오늘은 이걸 너무 오래 들여다봤다. 내일 또 보자.")
        days[item] = self.day_no
        p.hyang_keep_day = days
        p.say(KEEP[item], "info")
        self._hyang_cure(p, B["hyang.keep"])
        return True

    def _cmd_hyang_talk(self, p, msg):
        o = self.people.get(msg.get("id"))
        if not o or not o.alive or o is p or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["hyang.r"]:
            return p.say("옛날 이야기를 나눌 이웃이 곁에 없다.")
        days = dict(getattr(p, "hyang_talk_day", None) or {})
        if days.get(str(o.id)) == self.day_no:
            return p.say(f"{o.name}와(과)는 오늘 실컷 얘기했다.")
        days[str(o.id)] = self.day_no
        p.hyang_talk_day = days
        tale = TALES[int(self.rng.random() * len(TALES)) % len(TALES)]
        p.say(f"{o.name}와(과) 옛날 이야기를 나눴다. 전엔 {o.job}였다고 한다. {tale}", "good")
        self._hyang_cure(p, B["hyang.talk"])
        if o.bot:
            if isinstance(getattr(o.bot, "helped", None), dict):
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        else:
            self._hyang_add(o, -B["hyang.talk"])
            o.out.append({"k": "good", "m": f"{p.name}와(과) 옛날 이야기를 나눴다. 마음이 한결 가볍다."})
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["hyang.talk"])
        return True
