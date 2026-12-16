"""살아온 이야기 (오백쉰째 장 "살아온 이야기" — 550장 기념).

- 밤에 불가(fire_at)에서 하루 한 번, 지금까지 살아온 날들을 돌아본다 (lif_tell).
  열차에서 깬 날부터 며칠째인지, 넘긴 밤, 짝, 아이, 별명, 가장 자랑스러운 기록(낚은 물고기·씨름·제기…),
  마을 연대기에 내 이름이 오른 일 몇 가지를 한 줄씩 엮어 들려준다 (out "story": 제목과 줄들).
- 곁(B["lif.r"]m)의 깨어 있는 아는 주민은 귀 기울여 듣는다: 주민마다 그날 처음이면 정 +1, 들은 이가 많을수록 기쁨이 길다.
- 처음 들려준 밤엔 고향 생각(hyang, 523장)이 B["lif.ease"]만큼 가신다: 여기서 산 날도 이만큼 쌓였다.
- B["lif.milestone"]일마다(100일, 200일…) 처음 돌아볼 땐 마을 연대기에 남는다.
- 기록: lif_n, lif_day, lif_heard(들어 준 이웃 수 누적), lif_mark(마지막으로 연대기에 남긴 고비).
"""
from ..config import B
from ..core import CYCLE
from ..terrain import dist

RECORDS = (   # (기록 이름, 말 틀)
    ("kills", "호랑이를 {v}마리 잡았다"), ("boar_kills", "멧돼지를 {v}마리 잡았다"), ("wc_best", "{v}cm 물고기를 낚았다"),
    ("ssireum_wins", "씨름에서 {v}판 이겼다"), ("jegi_best", "제기를 {v}번 찼다"), ("mulsu_best", "물수제비를 {v}번 튀겼다"),
    ("sgg_best", "스무고개를 {v}고개 만에 맞혔다"), ("chj_best", "아침 체조를 {v}일 내리 했다"), ("gil_right", "길을 {v}번 일러 주었다"),
    ("ykj_exposed", "가짜 약장수를 {v}번 밝혀냈다"), ("srg_saved", "수렁에서 {v}번 이웃 손에 살았다"),
)


class SalaonSystem:
    COMMANDS = {"lif_tell": ("_cmd_lif_tell", True)}

    def lif_days(self, p):
        return int(max(0.0, self.t - getattr(p, "born", self.t)) // CYCLE) + 1

    def lif_ready(self, p):
        if p.bot or not p.alive or not self.is_night or not self.fire_at(p.x, p.y):
            return 0
        return 0 if getattr(p, "lif_day", None) == self.day_no else 1

    def lif_lines(self, p):
        days = self.lif_days(p)
        lines = [f"열차에서 깬 지 {days}일째. 넘긴 밤 {getattr(p, 'nights', 0)}번."]
        sp = getattr(p, "spouse_name", "") if getattr(p, "spouse", None) else ""
        if sp:
            lines.append(f"{sp}와(과) 짝이 되었다.")
        babies = getattr(p, "baby_born_n", 0)
        if babies:
            lines.append(f"아이를 {babies}명 품에 안았다.")
        nicks = list(getattr(p, "nicks", None) or [])
        if nicks:
            lines.append("사람들은 나를 '" + "', '".join(str(n) for n in nicks[-3:]) + "'(이)라 부른다.")
        recs = [tpl.format(v=int(getattr(p, k, 0) or 0)) for k, tpl in RECORDS if (getattr(p, k, 0) or 0) > 0]
        lines.extend(recs[:3])
        mine = [txt for _d, txt in (getattr(self, "chronicle", None) or []) if p.name in str(txt)]
        lines.extend(f"마을 연대기: {t}" for t in mine[-3:])
        if len(lines) == 1:
            lines.append("아직은 살아남은 것만으로 벅찼다. 그래도 오늘까지 왔다.")
        return lines

    def _cmd_lif_tell(self, p, msg):
        if not self.is_night or not self.fire_at(p.x, p.y):
            return p.say("지난날은 밤에 불가에 앉아 돌아보자.") or True
        if getattr(p, "lif_day", None) == self.day_no:
            return p.say("오늘 밤 이야기는 다 했다.") or True
        p.lif_day = self.day_no
        first = not getattr(p, "lif_n", 0)
        p.lif_n = getattr(p, "lif_n", 0) + 1
        key = self.day_no
        heard = []
        for o in self.people.values():
            if o is p or not o.alive or not o.active or o.downed or dist(o.x, o.y, p.x, p.y) > B["lif.r"]:
                continue
            heard.append(o.name)
            if o.bot and o.id in p.known:
                seen = o.bot.__dict__.setdefault("_lif_seen", {})
                if seen.get(p.id) != key:
                    seen[p.id] = key
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
        p.lif_heard = getattr(p, "lif_heard", 0) + len(heard)
        p.joy = max(getattr(p, "joy", 0.0), B["lif.joy"] * (1 + 0.5 * min(len(heard), 4)))
        lines = self.lif_lines(p)
        p.out.append({"k": "story", "m": f"살아온 이야기 · {self.lif_days(p)}일째", "lines": lines})
        if first:
            self._hyang_add(p, -B["lif.ease"])   # 고향 생각 (gohyang.py)
        step = max(1, int(B["lif.milestone"]))
        mark = self.lif_days(p) // step * step
        if mark >= step and getattr(p, "lif_mark", 0) < mark and hasattr(self, "chr_add"):
            p.lif_mark = mark
            self.chr_add(f"{p.name}이(가) 이 땅에서 {mark}일을 살았다. 불가에서 지난날을 들려주었다.")
        tail = f" {', '.join(heard[:3])}이(가) 귀 기울여 듣는다." if heard else " 장작 타는 소리만 듣는다."
        p.say("불꽃을 보며 지난날을 하나하나 짚어 본다." + tail, "good")
        return True

    def lif_view(self, p):
        if p.bot:
            return None
        return [self.lif_ready(p), self.lif_days(p), getattr(p, "lif_n", 0)]
