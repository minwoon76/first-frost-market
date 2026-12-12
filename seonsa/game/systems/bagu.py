"""바구니 (사백여든두째 장 "바구니").

- **바구니**(손물건: 버들가지 3 또는 대나무 2, 끈 1): 버들가지를 엮은 손바구니.
- 바구니를 들고 열매 덤불·약초·버섯을 따면 B["bk.bonus"] 확률로 하나 더 담긴다 (gathering → bk_extra).
- 바구니째 나누기(bk_share{id}): 곁(B["bk.reach"]m) 이웃에게 먹을 것을 B["bk.n"]개 넘게 담아 한꺼번에 건넨다.
  - 받는 이웃은 크게 고마워한다 (helped B["bk.helped"]), 나는 기쁨 B["bk.joy"]초. 같은 이웃에겐 하루 한 번.
  - 사람에게 건네면 그 사람도 기쁨, 서로 알게 된다.
- 마트 비닐봉지 대신, 손으로 엮은 바구니.
- 기록: bk_made, bk_extra_n, bk_shares, bk_got.
"""
from ..config import B, ITEMS, RESOURCES
from ..terrain import dist

BASKET = "바구니"
KINDS = ("bush", "herb", "mushroom", "acorn")


class BaguniSystem:
    COMMANDS = {"bk_share": ("_cmd_bk_share", True)}

    def bk_made(self, p, name):
        if name != BASKET:
            return
        p.bk_made = getattr(p, "bk_made", 0) + 1
        if p.bk_made <= 1 and not p.bot:
            p.say("버들가지를 엮어 바구니를 만들었다. 들고 열매·약초·버섯을 따면 더 담기고, 가득 채워 이웃에게 통째로 건넬 수도 있다.", "good")

    def bk_extra(self, p, r):
        """gathering 이 자원을 딴 뒤 부른다."""
        if r.kind not in KINDS or not p.inv.get(BASKET):
            return False
        if self.rng.random() >= B["bk.bonus"]:
            return False
        item = (RESOURCES.get(r.kind) or {}).get("item")
        if not item or p.add(item, 1) <= 0:
            return False
        p.bk_extra_n = getattr(p, "bk_extra_n", 0) + 1
        p.out.append({"k": "got", "m": f"+{item} 1 (바구니)", "item": item})
        return True

    def _bk_foods(self, p):
        return [k for k, v in p.inv.items() if v > 0 and (ITEMS.get(k) or {}).get("food") and k != BASKET]

    def bk_ready(self, p):
        return p.inv.get(BASKET) and sum(p.inv[k] for k in self._bk_foods(p)) >= B["bk.n"]

    def _cmd_bk_share(self, p, msg):
        if not p.inv.get(BASKET):
            return p.say("바구니가 없다.")
        q = self.people.get(msg.get("id"))
        if not q or q is p or not q.alive or dist(q.x, q.y, p.x, p.y) > B["bk.reach"]:
            return p.say("건넬 이웃이 곁에 없다.")
        if not self.bk_ready(p):
            return p.say(f"바구니가 아직 허전하다. 먹을 것을 {int(B['bk.n'])}개는 담아야 체면이 선다.")
        sent = getattr(p, "_bk_sent", {})
        if sent.get(q.id) == self.day_no:
            return p.say("오늘은 벌써 바구니를 건넸다.")
        n, given = int(B["bk.n"]), []
        for k in sorted(self._bk_foods(p), key=lambda k: -p.inv[k]):
            while n > 0 and p.inv.get(k):
                p.take(k)
                q.add(k, 1)
                given.append(k)
                n -= 1
        sent[q.id] = self.day_no
        p._bk_sent = sent
        p.bk_shares = getattr(p, "bk_shares", 0) + 1
        q.bk_got = getattr(q, "bk_got", 0) + 1
        p.joy = max(getattr(p, "joy", 0.0), B["bk.joy"])
        kinds = "·".join(dict.fromkeys(given))
        if q.bot:
            q.bot.helped[p.id] = q.bot.helped.get(p.id, 0) + int(B["bk.helped"])
            p.say(f"{q.name}에게 바구니째 내밀었다 ({kinds}). \"어머나, 이걸 다요? 고마워서 어쩌나!\" 손을 꼭 잡는다.", "good")
        else:
            q.joy = max(getattr(q, "joy", 0.0), B["bk.joy"])
            if hasattr(p, "known") and isinstance(p.known, set):
                p.known.add(q.id)
            if hasattr(q, "known") and isinstance(q.known, set):
                q.known.add(p.id)
            p.say(f"{q.name}에게 바구니째 건넸다 ({kinds}).", "good")
            q.say(f"{p.name}이(가) 먹을 것을 바구니째 건넸다 ({kinds}). 마음이 따뜻해진다.", "good")
        return True
