"""굼벵이 (육백쉰아홉째 장 "굼벵이").

- 늦봄·여름, 잘 삭는 두엄 더미(짐 "삭는" B["gub.need"] 이상이거나 "거름"이 있는) 속에 통통한 굼벵이가 산다.
  두엄 더미 곁 B["gub.reach"]m 에서 헤집으면(gub_dig{id}) 하루 한 번 "굼벵이" B["gub.n"]마리.
  손바닥에 올리면 동그랗게 몸을 말고 데굴데굴 구른다: "굼벵이도 구르는 재주가 있다". 기쁨 B["gub.joy"]초.
- 쓰임:
  · 닭장 모이: 굼벵이 하나 = 모이 B["gub.feed"]줌 (coop.py 모이 배율 gub_feed_k).
  · 낚시 미끼: 매미·지렁이 미끼가 없을 때 입질 ×B["gub.bite"], 물면 하나 쓴다 (fishing gub_bite, gub_bait_used).
  · 구운 굼벵이 (레시피, 불): 먹으면 배가 차고 몸이 데워진다.
- 기록: gub_digs, gub_found, gub_baits.
"""
from ..config import B
from ..terrain import dist

HEAP, GRUB = "두엄 더미", "굼벵이"


class GumbeongiSystem:
    COMMANDS = {"gub_dig": ("_cmd_gub_dig", True)}

    def gub_season(self):
        return self.season == "여름" or (self.season == "봄" and (self.day_no - 1) % 6 >= 3)

    def gub_ripe(self, s):
        return s.inv.get("삭는", 0) >= B["gub.need"] or s.inv.get("거름", 0) >= 1

    def _gub_heap(self, p, r, sid=None):
        best = None
        for s in self.structs.values():
            if s.kind != HEAP or (sid is not None and s.id != sid):
                continue
            d = dist(s.x, s.y, p.x, p.y)
            if d <= r and (best is None or d < best[0]):
                best = (d, s)
        return best

    def _cmd_gub_dig(self, p, msg):
        if not self.gub_season():
            return p.say("굼벵이는 늦봄·여름, 따뜻하게 삭는 두엄 속에서 통통하게 큰다.") or True
        near = self._gub_heap(p, B["gub.reach"], msg.get("id"))
        if not near:
            return p.say("두엄 더미 곁에서 헤집자.") or True
        s = near[1]
        if not self.gub_ripe(s):
            return p.say("두엄이 아직 덜 쌓였다. 마른풀·낙엽을 더 쌓아 푹 삭혀야 굼벵이가 든다.") or True
        if getattr(p, "gub_day", None) == self.day_no:
            return p.say("오늘은 실컷 헤집었다. 굼벵이도 쉬어야지.") or True
        n = int(B["gub.n"])
        if p.add(GRUB, n) <= 0:
            return p.say("가방이 꽉 찼다.") or True
        p.gub_day = self.day_no
        p.gub_digs = getattr(p, "gub_digs", 0) + 1
        p.gub_found = getattr(p, "gub_found", 0) + n
        p.joy = max(getattr(p, "joy", 0.0), B["gub.joy"])
        p.say(f"김이 모락모락 나는 두엄 속을 헤집자 하얗고 통통한 굼벵이 {n}마리. 손바닥에 올리니 동그랗게 몸을 말고 데굴데굴 구른다. "
              "굼벵이도 구르는 재주가 있다더니! 닭 모이로도, 낚시 미끼로도 그만이다.", "good")
        if p.gub_digs == 1:
            p.say("회사에서 나는 굼벵이 소리 듣던 사람이었는데... 여기선 굼벵이도 쓸모가 있다. 나도 구를 재주 하나쯤은 있겠지.")
            self.chr_add(f"{p.name}이(가) 두엄 속에서 굼벵이를 찾았다")
        return True

    def gub_feed_k(self, item):
        """닭장 모이 배율: 굼벵이면 B["gub.feed"], 아니면 0 (다른 배율을 쓴다)."""
        return int(B["gub.feed"]) if item == GRUB else 0

    def gub_bite(self, p):
        if self.river_frozen or not p.has(GRUB) or self.maemi_bite(p) > 1.0 or self.jiren_bite(p) > 1.0:
            return 1.0
        return B["gub.bite"]

    def gub_bait_used(self, p, used):
        if used > 1.0 and p.take(GRUB, 1):
            p.gub_baits = getattr(p, "gub_baits", 0) + 1
            if p.gub_baits <= 2:
                p.say("굼벵이 미끼를 덥석 물었다! 굼벵이 하나를 썼다.", "good")

    def gub_view(self, p):
        """[두엄 더미 id, x, y, 곁인가, 오늘 헤집었나, 굼벵이 들었나] — 늦봄·여름 B["gub.show"]m 안 가장 가까운 두엄 더미."""
        if p.bot or not self.gub_season():
            return None
        near = self._gub_heap(p, B["gub.show"])
        if not near:
            return None
        d, s = near
        return [s.id, s.x, s.y, 1 if d <= B["gub.reach"] else 0,
                1 if getattr(p, "gub_day", None) == self.day_no else 0, 1 if self.gub_ripe(s) else 0]
