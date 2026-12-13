"""담비 (육백일곱째 장 "담비").

- 노란 목도리를 두른 숲의 날쌘 사냥꾼 담비는 꿀을 몹시 좋아한다. 겨울이 아닌 밤(깊은 밤에 한 번 굴림, crc32 날·벌통),
  꿀이 B["dmb.min"]덩이 넘게 고인 벌통을 B["dmb.chance"] 확률로 턴다: 꿀 B["dmb.take"]덩이를 핥아 가고
  벌통 둘레에 발자국과 뜯긴 밀랍을 남긴다 (벌통 inv "담비" = 털린 날).
- 막는 법: 벌통을 밧줄로 나무에 높이 매단다(dmb_hang{id}, 밧줄 1, 내 벌통) — 매단 벌통은 못 턴다.
  개가 벌통 B["dmb.dog"]m 안에 있거나, 가시 울타리가 B["dmb.fence"]m 안에 있어도 오지 않는다.
- 아침이 되면 주인에게 알린다 (p.dmb_news, 저장 안 함). 처음 털리면 마을 이야기.
- 기록: dmb_lost(털린 꿀), dmb_raids(털린 번), dmb_hung(매단 벌통 수).
"""
import zlib

from ..config import B
from ..terrain import dist

BOX = "벌통"
FENCE = "가시 울타리"


class DambiSystem:
    COMMANDS = {"dmb_hang": ("_cmd_dmb_hang", True)}

    def dmb_guarded(self, s):
        if s.inv.get("매달림"):
            return "매달림"
        for g in getattr(self, "dogs", {}).values():
            if dist(g.x, g.y, s.x, s.y) <= B["dmb.dog"]:
                return "개"
        for f in self.structs.values():
            if f.kind == FENCE and dist(f.x, f.y, s.x, s.y) <= B["dmb.fence"]:
                return "울타리"
        return None

    def _step_dambi(self, dt):
        self._dmb_acc = getattr(self, "_dmb_acc", 0.0) + dt
        if self._dmb_acc < 5.0:
            return
        self._dmb_acc = 0.0
        if self.dark < 0.5:
            for p in self.people.values():
                news = getattr(p, "dmb_news", None)
                if news and not p.bot and p.alive and p.present:
                    p.dmb_news = None
                    p.say(f"아침에 나가 보니 벌통 둘레에 작은 발자국과 뜯긴 밀랍 부스러기... 밤새 담비가 꿀 {news}덩이를 핥아 갔다! 밧줄로 벌통을 높이 매달거나 개를 곁에 두자.", "warn")
            return
        if self.season == "겨울" or self.dark < 0.9 or getattr(self, "dmb_night", None) == self.day_no:
            return
        self.dmb_night = self.day_no
        for s in list(self.structs.values()):
            if s.kind != BOX or not s.inv.get("벌") or s.inv.get("꿀", 0) < B["dmb.min"]:
                continue
            if self.dmb_guarded(s):
                continue
            if (zlib.crc32(f"dmb:{self.day_no}:{s.id}".encode()) % 1000) / 1000.0 >= B["dmb.chance"]:
                continue
            self.dmb_raid(s)

    def dmb_raid(self, s):
        n = min(int(s.inv.get("꿀", 0)), int(B["dmb.take"]))
        if n <= 0:
            return 0
        s.inv["꿀"] = s.inv.get("꿀", 0) - n
        s.inv["담비"] = self.day_no
        self.structs_changed = True
        o = self.people.get(s.owner)
        if o:
            o.dmb_news = (getattr(o, "dmb_news", None) or 0) + n
            o.dmb_lost = getattr(o, "dmb_lost", 0) + n
            o.dmb_raids = getattr(o, "dmb_raids", 0) + 1
            if o.dmb_raids == 1:
                self.chr_add(f"밤새 담비가 {o.name}네 벌통을 털어 꿀을 핥아 갔다")
        return n

    def _cmd_dmb_hang(self, p, msg):
        s = self._struct_near(p, msg.get("id"), 3.5)
        if not s or s.kind != BOX:
            return p.say("벌통 곁에서 매달 수 있다.") or True
        if s.owner != p.id:
            return p.say("남의 벌통이다.") or True
        if s.inv.get("매달림"):
            return p.say("벌통은 이미 높이 매달려 있다.") or True
        if not p.has("밧줄"):
            return p.say("밧줄이 있어야 벌통을 나무에 높이 매달 수 있다.") or True
        p.take("밧줄", 1)
        s.inv["매달림"] = 1
        s.inv.pop("담비", None)
        self.structs_changed = True
        p.dmb_hung = getattr(p, "dmb_hung", 0) + 1
        p.say("밧줄로 벌통을 나뭇가지에 높이 매달았다. 이제 담비가 기어올라도 미끄러운 밧줄에서 떨어진다. 꿀 뜰 땐 내려서 뜨면 된다.", "good")
        return True
