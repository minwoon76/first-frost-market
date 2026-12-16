"""마중 (이백일흔한째 장 "마중").

- 열차 칸이 처박혀 새 사람이 오면 (_train), 그 사람은 B["majung.window"]초 동안 "갓 온 사람"이다 (newcomer_until, 사람 깃발 8192).
- 먼저 와 살던 사람이 갓 온 사람에게 먹을 것·입을 것·불붙일 것을 건네면 (social._give → majung_gift) 마중한 것:
  서로 이름을 알고 기쁘며, 갓 온 사람은 B["majung.buff"]초 동안 허기가 B["majung.slow"]배로 천천히 준다 (majung_hunger, 낯선 땅 첫날을 버틴다).
  마중한 사람은 갓 온 사람마다 한 번 센다 (majung_given, majung_to).
- 주민(봇)도 인사해 온 갓 온 사람에게 먹을 것 하나를 건넨다 (bots.on_greet).
- 기록: majung_given, majung_got, majung_to, majung_until, newcomer_until.
"""
from ..config import B, ITEMS

COAT = "출근 외투"
KEEP = ("가죽옷", "털옷", "짚신", "미투리", "횃불", "라이터", "도롱이", "삿갓", "명주옷", "솜옷", "모닥불 자리")


class MajungSystem:
    def majung_arrive(self, p):
        """처음 열차로 온 사람만 (다시 접속해 열차 칸에서 눈뜨는 사람은 갓 온 사람이 아니다)"""
        if getattr(p, "majung_seen", False):
            return
        p.majung_seen = True
        if p.nights > 0:
            return
        p.newcomer_until = self.t + B["majung.window"]
        if self.season == "겨울" and p.add(COAT):   # 겨울 출근길이었다: 두툼한 외투를 입고 왔다 (해지기 전까지 덜 춥다)
            p.coat_until = self.t + B["majung.coat_life"]

    def coat_cold(self, p):
        """겨울에 입고 온 외투: 해지기 전까지 추위 배율. 해지면 벗어 버린다"""
        if not p.has(COAT):
            return 1.0
        if self.t >= getattr(p, "coat_until", 0.0):
            p.take(COAT)
            if not p.bot:
                p.say("출근길에 입고 온 외투가 나뭇가지에 찢기고 해져 너덜너덜하다. 벗어 버렸다. 가죽옷을 지어 입자.", "warn")
            return 1.0
        return B["majung.coat"]

    def majung_new(self, p):
        return self.t < getattr(p, "newcomer_until", 0.0)

    def majung_hunger(self, p):
        return B["majung.slow"] if self.t < getattr(p, "majung_until", 0.0) else 1.0

    def majung_ok_item(self, item):
        it = ITEMS.get(item) or {}
        return bool(it.get("food") and item not in ("생고기", "독버섯")) or bool(it.get("wear")) or item in KEEP

    def majung_gift(self, p, o, item):
        if not self.majung_new(o) or self.majung_new(p) or not self.majung_ok_item(item):
            return
        to = getattr(p, "majung_to", None)
        if to is None:
            to = p.majung_to = []
        if o.id in to:
            return
        to.append(o.id)
        del to[:-30]
        p.majung_given = getattr(p, "majung_given", 0) + 1
        o.majung_got = getattr(o, "majung_got", 0) + 1
        o.majung_until = max(getattr(o, "majung_until", 0.0), self.t) + B["majung.buff"]
        o.known.add(p.id)
        p.known.add(o.id)
        p.joy = max(getattr(p, "joy", 0.0), B["majung.joy"])
        o.joy = max(getattr(o, "joy", 0.0), B["majung.joy"])
        if not o.bot:
            o.say(f"낯선 땅에서 처음 받은 {item}. \"어서 와요, 여기서도 살 수 있어요.\" {self.label_for(o, p)}의 말에 마음이 놓인다. 한동안 허기가 덜하다.", "good")
        if not p.bot:
            p.say(f"갓 온 {self.label_for(p, o)}을(를) 마중했다. 처음 왔을 때가 떠오른다.", "good")
