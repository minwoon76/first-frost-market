"""무전기 (삼백서른넷째 장 "무전기").

- 발명(invent): 무전기(구리 2 + 유리 1 + 쇠 1 + 전지 1, 돌도끼): 구리 줄 감은 코일과 유리 진공관, 쇠 안테나.
  출근길 경비 아저씨 허리춤의 그 무전기.
- 무전기를 지닌 사람이 말하면(대화) 거리와 상관없이 무전기를 지닌 모든 사람에게 "[무전]"으로 들린다.
  한 번 말할 때 무전기 전기(p.radio_left)를 하나 쓴다. 다 쓰면 가방의 전지 하나를 끼워 B["radio.msgs"]번 더 (radio_cells).
- 쓰러지면 무전기가 저절로 구조 신호를 보낸다: 무전기를 지닌 모두에게 "어느 쪽 몇 m"인지 들린다 (radio_sos, 한 번 쓰러질 때 한 번).
- 기록: radio_talks, radio_sos, radio_cells.
"""
from ..config import B
from ..terrain import dist
from .tower import direction

RADIO, CELL = "무전기", "전지"


class MujeonSystem:
    COMMANDS = {}

    def radio_made(self, p, name):
        """crafting: 만들 때 끼운 전지로 바로 쓴다."""
        if name == RADIO:
            p.radio_left = getattr(p, "radio_left", 0) + int(B["radio.msgs"])
            if not p.bot:
                p.say("치지직... 무전기에서 잡음이 흐른다. 말하면(대화) 멀리 있는 무전기 임자들에게도 들린다. 쓰러지면 구조 신호도 보낸다.", "good")

    def radio_ready(self, p):
        if not p.inv.get(RADIO):
            return False
        if getattr(p, "radio_left", 0) > 0:
            return True
        if p.take(CELL):
            p.radio_left = int(B["radio.msgs"])
            p.radio_cells = getattr(p, "radio_cells", 0) + 1
            return True
        return False

    def _radio_listeners(self, p):
        return [o for o in self.people.values() if o is not p and o.alive and not o.waiting_train and o.inv.get(RADIO)]

    def radio_chat(self, p, text):
        """social._chat 뒤: 무전기로도 보낸다 (40m 안은 이미 들었다)."""
        if not self.radio_ready(p):
            return
        outs = [o for o in self._radio_listeners(p) if dist(o.x, o.y, p.x, p.y) > 40]
        p.radio_left -= 1
        p.radio_talks = getattr(p, "radio_talks", 0) + 1
        for o in outs:
            o.out.append({"k": "chat", "who": p.id, "name": f"[무전] {self.label_for(o, p)}", "m": text})
        if not outs and not p.bot:
            p.out.append({"k": "info", "m": "치직... 무전기 너머 대답이 없다. 무전기를 가진 사람이 아직 없나 보다."})

    def radio_sos(self, p):
        """survival._down: 쓰러지면 구조 신호."""
        if not self.radio_ready(p):
            return
        p.radio_left -= 1
        p.radio_sos = getattr(p, "radio_sos", 0) + 1
        for o in self._radio_listeners(p):
            d = dist(o.x, o.y, p.x, p.y)
            o.out.append({"k": "danger", "m": f"[무전] 치지직... 구조 요청! {self.label_for(o, p)}이(가) 쓰러졌다. {direction(p.x - o.x, p.y - o.y)}쪽 {int(d)}m.", "x": p.x, "y": p.y})
