"""밤마실 (오백쉰일곱째 장 "밤마실").

- 해 질 녘부터 이른 밤까지(해 지기 B["msl.before"]초 전 ~ 해 진 뒤 B["msl.after"]초), 아는 주민 곁
  (B["msl.r"]m)으로 마실을 간다 (msl_visit{id}, 저녁마다 한 번).
- 불가에 둘러앉아 오늘 있었던 일을 나눈다: 정 +B["msl.bond"], 외로움 -B["msl.ease"] (oeroum lonely_ease, 불가면 ×B["msl.fire"]), 기쁨.
  주민이 군것질을 나눠 주면 배 +B["msl.food"] (B["msl.share"] 확률).
- 같은 주민에게 B["msl.regular"]번 마실을 가면 단골: 정 +B["msl.bond"] 더, 마을 연대기에 적힌다 (msl_regulars).
- 기록: msl_n, msl_day, msl_bots{봇: 번}, msl_regulars.
"""
from ..config import B
from ..core import DAY_LEN, CYCLE
from ..terrain import dist

TALES = (
    "오늘 강가에서 엄청 큰 물고기를 봤는데 글쎄 그물을 찢고 갔지 뭐예요.",
    "낮에 산딸기 덤불에서 뱀을 보고 십 리는 뛰었어요. 아직도 다리가 후들거려요.",
    "예전엔 이 시간이면 퇴근 버스에서 졸고 있었을 텐데. 지금이 더 나은 것 같기도 해요.",
    "불 쬐고 있으면 엄마가 끓여 주던 된장찌개 냄새가 나는 것 같아요.",
    "저 별 좀 봐요. 서울에선 별이 이렇게 많은 줄 몰랐어요.",
    "내일은 비가 올 것 같아요. 무릎이 쑤시거든요. 하하.",
    "어제 꿈에 지하철 안내 방송이 나왔어요. '이번 역은 선사시대, 선사시대입니다.'",
    "같이 있으니까 좋네요. 혼자 있으면 밤이 너무 길어요.",
)


class BammasilSystem:
    COMMANDS = {"msl_visit": ("_cmd_msl_visit", True)}

    def msl_time(self):
        tod = self.tod
        return DAY_LEN - B["msl.before"] <= tod < min(CYCLE, DAY_LEN + B["msl.after"])

    def msl_host(self, p, reach=80.0):
        if p.bot or not self.msl_time() or getattr(p, "msl_day", None) == self.day_no:
            return None
        best, bd = None, reach
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        return best

    def _cmd_msl_visit(self, p, msg):
        if not self.msl_time():
            return p.say("마실은 해 질 녘부터 이른 밤에 가자.") or True
        if getattr(p, "msl_day", None) == self.day_no:
            return p.say("오늘 저녁 마실은 다녀왔다.") or True
        o = self.people.get(msg.get("id"))
        if not o or not o.bot or not o.alive or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["msl.r"]:
            return p.say("마실 갈 이웃 곁으로 가자.") or True
        p.msl_day = self.day_no
        p.msl_n = getattr(p, "msl_n", 0) + 1
        bots = dict(getattr(p, "msl_bots", None) or {})
        n = bots.get(str(o.id), 0) + 1
        bots[str(o.id)] = n
        p.msl_bots = bots
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["msl.bond"])
        fire = self.fire_at(o.x, o.y) or self.fire_at(p.x, p.y)
        if hasattr(self, "lonely_ease"):
            self.lonely_ease(p, B["msl.ease"] * (B["msl.fire"] if fire else 1.0))
        p.joy = max(getattr(p, "joy", 0.0), B["msl.joy"])
        tale = TALES[(o.id * 7 + self.day_no) % len(TALES)]
        line = (f"{o.name}네 불가에 둘러앉았다. " if fire else f"{o.name} 곁에 쪼그려 앉았다. ") + f"{o.name}: \"{tale}\""
        if self.rng.random() < B["msl.share"]:
            p.hunger = min(100.0, p.hunger + B["msl.food"])
            line += f" 불에 묻어 둔 군것질을 반으로 쪼개 건넨다."
        p.say(line, "good")
        if n == int(B["msl.regular"]):
            p.msl_regulars = getattr(p, "msl_regulars", 0) + 1
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["msl.bond"])
            p.say(f"{o.name}: \"이제 저녁만 되면 기다려져요. 내일도 와요!\" 마실 단골이 되었다.", "good")
            if hasattr(self, "chr_add"):
                self.chr_add(f"{p.name}와(과) {o.name}은(는) 저녁마다 불가에 둘러앉는 마실 동무가 되었다.")
        return True

    def msl_view(self, p):
        o = self.msl_host(p)
        if not o:
            return None
        return [o.id, o.name, 1 if dist(o.x, o.y, p.x, p.y) <= B["msl.r"] else 0]
