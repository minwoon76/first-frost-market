"""마을 연대기 (오백째 장 "연대기").

- 마을이 걸어온 길이 저절로 적힌다 (w.chronicle: [날, 글] 목록, 세계 저장):
  - 처음 세운 것 (마을에서 처음 지은 집·우물·다리… 종류마다 한 번),
  - 누군가 세상을 떠난 날 (몇 날을 살았는지), 혼례를 올린 날, 100일마다 마을의 나이.
- 마을 깃발 곁(B["chr.reach"]m)에서 연대기를 펼쳐 읽는다 (chr_read). 최근 B["chr.show"]줄이 보인다.
  - 하루 한 번 읽으면 "우리가 여기까지 왔구나" 기쁨과 외로움 덜기.
- 줄이 B["chr.max"]를 넘으면 맨 처음 20줄은 남기고 가운데를 덜어 낸다 (시작은 잊지 않는다).
- 기록: chronicle(세계), chr_firsts(세계, 적은 첫 종류), chr_reads, chr_day.
"""
from ..config import B
from ..terrain import dist

FLAG = "마을 깃발"
SKIP_FIRST = {"모닥불 자리", "모닥불", "횃불"}


class YeondaegiSystem:
    COMMANDS = {"chr_read": ("_cmd_chr_read", True)}

    def _chr(self):
        if getattr(self, "chronicle", None) is None:
            self.chronicle = []
        return self.chronicle

    def chr_add(self, text):
        c = self._chr()
        c.append([self.day_no, text])
        mx = int(B["chr.max"])
        if len(c) > mx:
            del c[20:20 + (len(c) - mx)]

    def chr_death(self, p, cause, lived):
        self.chr_add(f"{p.name}({p.job})이(가) {cause}(으)로 세상을 떠났다. 넘긴 밤 {getattr(p, 'nights', 0)}번.")

    def chr_flag_near(self, p):
        for s in self.structs.values():
            if s.kind == FLAG and dist(s.x, s.y, p.x, p.y) <= B["chr.reach"]:
                return s
        return None

    def chr_view(self, p):
        if not getattr(p, "chr_open", 0) or getattr(p, "chr_open", 0) < self.t or not self.chr_flag_near(p):
            return None
        return [list(e) for e in self._chr()[-int(B["chr.show"]):]]

    def _cmd_chr_read(self, p, msg):
        if not self.chr_flag_near(p):
            return p.say("마을 깃발 곁에 가야 연대기를 펼칠 수 있다.")
        c = self._chr()
        if not c:
            return p.say("연대기가 아직 비어 있다. 이제부터 적어 나가자.")
        p.chr_open = self.t + B["chr.open"]
        p.chr_reads = getattr(p, "chr_reads", 0) + 1
        if getattr(p, "chr_day", None) != self.day_no:
            p.chr_day = self.day_no
            p.joy = max(getattr(p, "joy", 0.0), B["chr.joy"])
            if hasattr(self, "lonely_ease"):
                self.lonely_ease(p, B["chr.lonely"])
            p.say(f"깃발 아래 연대기를 펼쳤다. {c[0][0]}일째부터 {len(c)}줄. 우리가 여기까지 왔구나.", "good")
        else:
            p.say("연대기를 다시 펼쳤다.", "info")
        return True

    def _step_yeondaegi(self, dt):
        self._chr_acc = getattr(self, "_chr_acc", 0.0) + dt
        if self._chr_acc < 10.0:
            return
        self._chr_acc = 0.0
        firsts = getattr(self, "chr_firsts", None)
        if firsts is None:
            # 처음 켤 때: 이미 있는 것은 '처음'으로 적지 않는다 (옛 세계)
            self.chr_firsts = firsts = sorted({s.kind for s in self.structs.values()})
            self.chr_age = self.day_no // 100
            self.chr_add(f"마을 연대기를 쓰기 시작했다. 사람 {sum(1 for o in self.people.values() if o.alive and not o.waiting_train)}명.")
        seen = set(firsts)
        for s in list(self.structs.values()):
            if s.kind in seen or s.kind in SKIP_FIRST:
                continue
            seen.add(s.kind)
            firsts.append(s.kind)
            o = self.people.get(getattr(s, "owner", None))
            who = o.name if o else "누군가"
            self.chr_add(f"{who}이(가) 마을에서 처음으로 {s.kind}을(를) 세웠다.")
        wed = getattr(self, "chr_weds", None)
        if wed is None:
            self.chr_weds = wed = sorted({min(o.id, getattr(o, "spouse", None)) for o in self.people.values() if getattr(o, "spouse", None)})
        for o in self.people.values():
            sp = getattr(o, "spouse", None)
            if not sp or not o.alive:
                continue
            k = min(o.id, sp)
            if k in wed:
                continue
            wed.append(k)
            self.chr_add(f"{o.name}와(과) {getattr(o, 'spouse_name', '') or '짝'}이(가) 혼례를 올렸다.")
        age = self.day_no // 100
        if age > getattr(self, "chr_age", 0):
            self.chr_age = age
            self.chr_add(f"마을이 {age * 100}일째를 맞았다.")
