"""이삭줍기 (오백예순째 장 "이삭줍기").

- 곡식(조·쌀·보리·메밀·콩·들깨)을 거둔 밭엔 흘린 이삭이 B["isk.n"]줌 남는다 (밭 inv "이삭"·"이삭날"·"이삭감", B["isk.days"]일 뒤 사라짐).
  거둔 사람이 누구든 (farming._cmd_harvest 끝 isk_left).
- 남의 밭 이삭 줍기 (isk_glean{id}, 곁 3.5m): 한 번에 한 줌. 주인 주민이 곁(B["isk.see"]m)에 있으면 "가져가요" 웃으며,
  내가 배고파 보이면(배 < B["isk.hungry"]) 한 줌 더 얹어 준다. 이삭줍기는 서리가 아니다 (앙금 없음).
- 내 밭 이삭은 배고픈 아는 주민(B["isk.r"]m 안)이 주워 간다 (_step_isak 10초): 그 주민 정 +1, "덕분에 한 끼 했어요" (isk_shared).
- 기록: isk_gleaned, isk_shared, isk_given(주인이 얹어 준 번).
"""
from ..config import B
from ..terrain import dist

ITEMS = ("조", "쌀", "보리", "메밀", "콩", "들깨")


class IsakSystem:
    COMMANDS = {"isk_glean": ("_cmd_isk_glean", True)}

    def isk_left(self, p, s, item):
        if item not in ITEMS:
            return
        s.inv["이삭"] = int(B["isk.n"])
        s.inv["이삭날"] = self.day_no
        s.inv["이삭감"] = ITEMS.index(item)
        self.structs_changed = True

    def _isk_live(self, s):
        n = s.inv.get("이삭", 0)
        if not n:
            return 0
        if self.day_no - s.inv.get("이삭날", self.day_no) > B["isk.days"]:
            for k in ("이삭", "이삭날", "이삭감"):
                s.inv.pop(k, None)
            self.structs_changed = True
            return 0
        return n

    def _isk_take(self, s, n):
        left = s.inv.get("이삭", 0) - n
        if left <= 0:
            for k in ("이삭", "이삭날", "이삭감"):
                s.inv.pop(k, None)
        else:
            s.inv["이삭"] = left
        self.structs_changed = True

    def _cmd_isk_glean(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind not in ("밭", "논") or not self._isk_live(s):
            return p.say("거두고 난 밭 곁에서 흘린 이삭을 줍자.") or True
        if s.owner == p.id:
            return p.say("내 밭 이삭은 배고픈 이웃 몫으로 남겨 두자.") or True
        item = ITEMS[int(s.inv.get("이삭감", 0)) % len(ITEMS)]
        n = 1
        owner = self.people.get(s.owner)
        line = f"고랑 사이에 흘린 {item} 이삭을 한 줌 주웠다."
        if owner and owner.bot and owner.alive and owner.active and dist(owner.x, owner.y, p.x, p.y) <= B["isk.see"]:
            if p.hunger < B["isk.hungry"] and s.inv.get("이삭", 0) >= 2:
                n = 2
                p.isk_given = getattr(p, "isk_given", 0) + 1
                line += f" {owner.name}: \"배고파 보이네요. 이것도 가져가요.\" 한 줌을 더 얹어 준다."
            else:
                line += f" {owner.name}: \"흘린 건 줍는 사람 거예요. 가져가요.\""
        got = p.add(item, n)
        if not got:
            return p.say("가방이 꽉 찼다.") or True
        self._isk_take(s, got)
        p.isk_gleaned = getattr(p, "isk_gleaned", 0) + got
        p.say(line, "good")
        return True

    def _step_isak(self, dt):
        self._isk_acc = getattr(self, "_isk_acc", 0.0) + dt
        if self._isk_acc < 10.0:
            return
        self._isk_acc = 0.0
        for s in list(self.fields()):
            if not s.inv.get("이삭") or not self._isk_live(s):
                continue
            p = self.people.get(s.owner)
            if not p or p.bot or not p.alive:
                continue
            o = next((o for o in self.people.values() if o.bot and o.alive and o.active and not o.downed and o.id in p.known
                      and o.hunger < B["isk.hungry"] and dist(o.x, o.y, s.x, s.y) <= B["isk.r"]), None)
            if not o:
                continue
            self._isk_take(s, 1)
            o.hunger = min(100.0, o.hunger + B["isk.food"])
            o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
            p.isk_shared = getattr(p, "isk_shared", 0) + 1
            if p.active:
                p.say(f"{o.name}이(가) 내 밭 고랑에서 이삭을 주워 갔다. \"덕분에 한 끼 했어요. 고마워요!\"", "good")

    def isk_view(self, p):
        if p.bot:
            return None
        out = []
        for s in self.fields():
            if s.owner == p.id or not s.inv.get("이삭") or dist(s.x, s.y, p.x, p.y) > 60:
                continue
            n = self._isk_live(s)
            if not n:
                continue
            o = self.people.get(s.owner)
            out.append([s.id, round(s.x, 1), round(s.y, 1), n, ITEMS[int(s.inv.get("이삭감", 0)) % len(ITEMS)], o.name if o else "?"])
        out.sort(key=lambda e: dist(e[1], e[2], p.x, p.y))
        return out[:3] or None
