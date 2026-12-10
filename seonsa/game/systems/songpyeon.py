"""송편 (백일흔셋째 장 "송편").

- 소나무(is_pine)에서 가지를 주우면 철을 가리지 않고 B["song.leaf"] 확률로 솔잎을 함께 딴다.
- 송편(레시피): 쌀 1, 콩 1, 솔잎 1을 불에 쪄 4개. 솔잎을 깔고 쪄야 서로 붙지 않고 솔향이 밴다.
- 추석(seongmyo.chuseok)에 송편을 빚으면 곁(B["song.share_r"]m)의 이웃에게 하나씩 나눠 준다 (빚은 것에서, 남는 만큼).
  받은 이웃은 기쁨 B["song.joy"]초. 기록 song_shared.
- 송편을 먹으면 배가 차고 기쁨 (food songpyeon). 추석에 먹으면 기운이 B["song.stamina"] 더 오르고 기록 song_chuseok.
- 기록: song_leaves, song_made, song_shared, song_eaten, song_chuseok.
"""
from ..config import B
from ..terrain import dist
from .solbang import is_pine

LEAF = "솔잎"
CAKE = "송편"


class SongpyeonSystem:
    COMMANDS = {}

    def song_leaf_find(self, p, r):
        if p.bot or not is_pine(r) or self.rng.random() >= B["song.leaf"] or not p.add(LEAF):
            return False
        p.song_leaves = getattr(p, "song_leaves", 0) + 1
        p.out.append({"k": "got", "m": "+솔잎", "item": LEAF})
        if p.song_leaves == 1:
            p.say("소나무 가지에서 솔잎 한 줌을 훑었다. 쌉싸름한 솔향. 떡을 찔 때 깔면 좋겠다.", "good")
        return True

    def song_made(self, p, name):
        """_finish_craft 에서 만든 뒤 부른다."""
        if name != CAKE:
            return
        p.song_made = getattr(p, "song_made", 0) + 1
        if not self.chuseok():
            if p.song_made <= 2:
                p.say("솔잎을 깔고 찐 송편이 반달처럼 동글다. 솔향이 은은하다.", "good")
            return
        given = []
        for o in self.people.values():
            if o is p or not o.alive or not o.active or getattr(o, "waiting_train", False) or dist(o.x, o.y, p.x, p.y) > B["song.share_r"]:
                continue
            if not p.has(CAKE) or p.inv.get(CAKE, 0) <= 1:
                break
            if not o.add(CAKE):
                continue
            p.take(CAKE, 1)
            o.joy = max(getattr(o, "joy", 0.0), B["song.joy"])
            o.say(f"{self.label_for(o, p)}이(가) 갓 찐 송편을 하나 건넨다. 추석이다!", "good")
            if o.bot:
                o.bot.chat_maybe("chuseok", 30)
            given.append(o)
        if given:
            p.song_shared = getattr(p, "song_shared", 0) + len(given)
            p.joy = max(getattr(p, "joy", 0.0), B["song.joy"])
            p.say(f"추석 송편을 곁의 {len(given)}명과 나눴다. 송편을 예쁘게 빚으면 예쁜 딸을 낳는다나. 다들 웃는다.", "good")
        else:
            p.say("추석 송편을 쪘다. 곁에 이웃이 있으면 나눠 줄 텐데.", "info")

    def song_eat(self, p):
        p.song_eaten = getattr(p, "song_eaten", 0) + 1
        if self.chuseok():
            p.stamina = min(100.0, getattr(p, "stamina", 100.0) + B["song.stamina"])
            p.song_chuseok = getattr(p, "song_chuseok", 0) + 1
