"""백일장 (칠백아흔여섯째 장 "백일장").

- 해마다 가을 B["bij.day"]째 날은 백일장. 아침에 시제(글제)가 붙는다 (해마다 crc 로 TOPICS 가운데 하나).
- 시 짓기 (bij_write): 그날 해 지기 전, 붓을 쥐고 먹 1·한지 1 로 시제에 맞춰 시 한 수를 짓는다 (한 사람 한 해 한 번).
  솜씨 = 운(0~B["bij.luck"]) + 쓴 책·읽은 책 한 권마다 B["bij.book"](다섯 권까지) + 그날 기쁨/B["bij.joy_k"].
- 마을 주민도 B["bij.bots"]명까지 시를 낸다 (운만).
- 해 질 녘(tod ≥ B["bij.judge"]) 마을 어른이 시를 읽고 장원을 뽑는다:
  · 장원(사람이면): 조가비 B["bij.prize"], 어사화를 B["bij.hat_days"]일 머리에 꽂는다 (gear "eosahwa"), 연대기·온 마을에 알림.
  · 차상: 조가비 B["bij.prize2"]. 나머지는 "내년엔 꼭".
- 기록: bij_entries, bij_wins, bij_second, eosahwa_until.
"""
import zlib

from ..config import B
from ..terrain import CYCLE

TOPICS = {
    "가을 달": ["둥근 달이 강물에 내려와 앉았네", "지하철 창밖에도 저 달이 떴었지", "가을 달은 말이 없고 귀뚜라미만 우네", "달빛 아래 볏단이 금빛으로 누웠네"],
    "고향": ["떠나온 그 거리엔 지금도 불이 켜졌을까", "고향은 멀어도 이 불가가 따뜻하다", "어머니 된장찌개 냄새가 바람에 실려 오네", "돌아갈 길 몰라도 여기 사람들이 있네"],
    "첫서리": ["새벽 풀잎마다 하얀 서리꽃 피었네", "서리 내린 밭에 무 한 뿌리 남았네", "첫서리에 손이 시려 불씨를 품었네", "가을이 하룻밤에 겨울 문을 두드리네"],
    "벗": ["말없이 장작을 보태 주던 그 손", "등 두드려 주던 이웃이 곧 벗이로세", "한 그릇 비빔밥에 숟가락이 여럿이네", "모닥불 둘레가 좁을수록 마음은 넓다"],
    "호랑이": ["어흥 소리에 잠 깬 밤이 길었네", "불씨 하나로 호랑이를 이겼노라", "산 너머 줄무늬가 오늘은 조용하다", "호랑이보다 무서운 건 꺼진 불이라"],
}


class BaegiljangSystem:
    COMMANDS = {"bij_write": ("_cmd_bij_write", True)}

    def bij_day(self):
        return self.season == "가을" and self.season_day()[0] == int(B["bij.day"])

    def bij_topic(self):
        keys = list(TOPICS)
        return keys[zlib.crc32(f"bij{self.seol_year()}".encode()) % len(keys)]

    def _bij(self):
        b = getattr(self, "bij_state", None)
        if not b or b.get("day") != self.day_no:
            b = self.bij_state = {"day": self.day_no, "entries": {}, "judged": False}
        return b

    def bij_skill(self, p):
        books = min(5, getattr(p, "books_written", 0) + getattr(p, "books_read", 0))
        return self.rng.uniform(0, B["bij.luck"]) + books * B["bij.book"] + getattr(p, "joy", 0.0) / max(1.0, B["bij.joy_k"])

    def _bij_poem(self, who, topic):
        lines = TOPICS[topic]
        i = zlib.crc32(f"{who}{self.day_no}".encode()) % len(lines)
        return f"{lines[i]} / {lines[(i + 1) % len(lines)]}"

    def _cmd_bij_write(self, p, msg):
        if not self.bij_day():
            return p.say("백일장은 가을 백일장 날에 열린다.")
        b = self._bij()
        if b["judged"] or self.is_night:
            return p.say("오늘 백일장은 벌써 끝났다. 내년 가을에.")
        if p.id in b["entries"]:
            return p.say("올해 시는 벌써 냈다. 해 질 녘 방이 붙기를 기다리자.")
        if not p.has("붓"):
            return p.say("붓이 있어야 시를 쓴다.")
        if not p.has("먹") or not p.has("한지"):
            return p.say("먹 하나와 한지 한 장이 있어야 시를 쓴다.")
        p.take("먹", 1)
        p.take("한지", 1)
        topic = self.bij_topic()
        poem = self._bij_poem(p.name, topic)
        b["entries"][p.id] = [self.bij_skill(p), poem, p.name]
        p.bij_entries = getattr(p, "bij_entries", 0) + 1
        p.say(f"시제 \"{topic}\". 먹을 갈아 한지에 한 수 적었다. 「{poem}」 해 질 녘에 장원 방이 붙는다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 붓을 들고 한지에 시를 쓴다. 백일장이다.", p.x, p.y)
        return True

    def _step_baegiljang(self, dt):
        if not self.bij_day():
            return
        b = self._bij()
        if b["judged"] or self.tod < B["bij.judge"]:
            return
        b["judged"] = True
        if not b["entries"]:
            return
        topic = self.bij_topic()
        bots = [o for o in self.people.values() if o.bot and o.alive][:int(B["bij.bots"])]
        for o in bots:
            b["entries"][o.id] = [self.rng.uniform(0, B["bij.luck"]), self._bij_poem(o.name, topic), o.name]
        rank = sorted(b["entries"].items(), key=lambda kv: -kv[1][0])
        (wid, (_, wpoem, wname)) = rank[0]
        self.broadcast(f"백일장 방이 붙었다! 시제 \"{topic}\" — 장원은 {wname}. 「{wpoem}」")
        for i, (pid, (_, poem, name)) in enumerate(rank):
            p = self.people.get(pid)
            if not p or p.bot:
                continue
            if i == 0:
                p.add("조가비", int(B["bij.prize"]))
                p.bij_wins = getattr(p, "bij_wins", 0) + 1
                p.eosahwa_until = self.t + B["bij.hat_days"] * CYCLE
                p.joy = max(getattr(p, "joy", 0.0), 100.0)
                p.say(f"장원 급제! 마을 어른이 머리에 어사화를 꽂아 준다. 조가비 {int(B['bij.prize'])}개. 회사에선 보고서 한 장 칭찬받은 적이 없었는데…", "good")
                self.chr_add(f"{p.name}이(가) 가을 백일장에서 \"{topic}\"으로 장원을 했다")
            elif i == 1:
                p.add("조가비", int(B["bij.prize2"]))
                p.bij_second = getattr(p, "bij_second", 0) + 1
                p.say(f"백일장 차상! 조가비 {int(B['bij.prize2'])}개. 장원 시가 참 좋더라.", "good")
            else:
                p.say(f"백일장에 이름이 안 올랐다. 장원 {wname}의 시를 곱씹어 본다. 내년엔 꼭.", "info")

    def bij_view(self, p):
        if not self.bij_day():
            return None
        b = self._bij()
        return [self.bij_topic(), 1 if p.id in b["entries"] else 0, 1 if b["judged"] else 0]
