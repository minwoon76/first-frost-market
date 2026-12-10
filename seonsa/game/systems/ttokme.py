"""떡메치기 (백아흔넷째 장 "떡메치기").

- **떡메**(장작 2, 돌도끼): 통나무를 깎아 자루를 박은 큰 나무 메. 들고 다니는 연장.
- **떡판**(Struct, place "ttokpan"): 넓적한 통나무 판. 아무나 쓴다.
- ttok_pound{id}: 떡메를 들고 떡판 곁 B["ttok.reach"]m 안에서 메질한다 (B["ttok.time"]초, 기운 B["ttok.stamina"]).
  판에 밥이 없으면 내 쌀밥 B["ttok.rice"]그릇을 먼저 올린다 (판 inv "밥"). 한 번 칠 때마다 판 inv "메" +1,
  곁에서 같은 판을 함께 치는 사람이 있으면 +2 씩 (손을 맞춰 "쿵덕쿵" 노래, 기분 B["ttok.joy"]).
  "메"가 B["ttok.hits"]에 이르면 찰떡이 되어 **인절미** B["ttok.yield"]개가 나온다: 마지막에 친 사람이 갖고,
  함께 친 사람에게 B["ttok.share"]개씩 나눠 준다. 마지막에 친 사람 가방에 콩이 있으면 콩 하나를 볶아 고물을 묻혀
  B["ttok.bean"]개 더 나온다.
- 인절미: food "ttok" → ttok_eat: 기운 B["ttok.eat_stamina"] (찰기가 오래 간다). 명절(설날·추석)에 먹으면 기분 더.
- 판 inv "치는중" = 지금 메질하는 사람 수 (그림: 떡메가 오르내림).
- 기록: ttok_hits(메질한 번), ttok_made(마지막에 쳐서 떡을 낸 번), ttok_duets(함께 친 번), ttok_eaten.
"""
from ..config import B
from ..terrain import dist

BOARD = "떡판"
MALLET = "떡메"
RICE = "쌀밥"
CAKE = "인절미"


class TtokmeSystem:
    COMMANDS = {
        "ttok_pound": ("_cmd_ttok_pound", True),
    }

    def _ttok_board(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != BOARD or dist(p.x, p.y, s.x, s.y) > B["ttok.reach"]:
            return None
        return s

    def _ttok_partners(self, p, s):
        return [q for q in self.people.values()
                if q is not p and q.alive and not getattr(q, "downed", False) and q.action
                and q.action.get("kind") == "ttok" and q.action.get("sid") == s.id]

    def _cmd_ttok_pound(self, p, msg):
        s = self._ttok_board(p, msg)
        if not s:
            return p.say("떡판 곁에 서야 한다.")
        if not p.has(MALLET):
            return p.say("떡메가 없다. 장작을 돌도끼로 깎아 만들자.")
        if p.stamina < B["ttok.stamina"]:
            return p.say("팔에 힘이 없다. 쉬었다가 치자.")
        if not s.inv.get("밥"):
            n = int(B["ttok.rice"])
            if not p.has(RICE, n):
                return p.say(f"떡판에 올릴 쌀밥이 없다. 쌀밥 {n}그릇을 지어 오자.")
            p.take(RICE, n)
            s.inv["밥"] = n
            s.inv["메"] = 0
            self.structs_changed = True
            p.say(f"김 나는 쌀밥 {n}그릇을 떡판에 쏟았다. 이제 떡메로 쳐서 찰지게 만들자.", "good")
        self._set_action(p, "ttok", B["ttok.time"], {"sid": s.id})

    def _finish_ttok(self, p, a):
        s = self.structs.get(a.get("sid"))
        if not s or s.kind != BOARD or not s.inv.get("밥"):
            return p.say("떡판이 비었다. 누가 벌써 떡을 다 냈다.")
        partners = self._ttok_partners(p, s)
        add = 2 if partners else 1
        p.stamina = max(0.0, p.stamina - B["ttok.stamina"])
        p.ttok_hits = getattr(p, "ttok_hits", 0) + 1
        hits = s.inv.get("메", 0) + add
        self.structs_changed = True
        if partners:
            p.ttok_duets = getattr(p, "ttok_duets", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["ttok.joy"])
        if hits < B["ttok.hits"]:
            s.inv["메"] = hits
            left = int(B["ttok.hits"] - hits)
            if partners:
                p.say(f"쿵! 덕! 쿵! 덕! 손을 맞춰 번갈아 내리친다. 밥알이 뭉개져 차지게 늘어난다. (남은 메질 {left})", "good")
            else:
                p.say(f"쿵! 떡메를 내리쳤다. 혼자 치니 손에 물 묻혀 뒤집어 가며 친다. 둘이 치면 곱절 빠르다. (남은 메질 {left})")
            return
        s.inv.pop("밥", None)
        s.inv.pop("메", None)
        n = int(B["ttok.yield"])
        bean = p.has("콩")
        if bean:
            p.take("콩", 1)
            n += int(B["ttok.bean"])
        share = int(B["ttok.share"])
        for q in partners:
            if n - share < 1:
                break
            got = q.add(CAKE, share)
            if got:
                n -= got
                q.out.append({"k": "got", "m": f"+{CAKE} {got}", "item": CAKE})
                q.say(f"함께 친 떡이 다 됐다! 인절미 {got}개를 나눠 받았다.", "good")
        got = p.add(CAKE, n)
        p.out.append({"k": "got", "m": f"+{CAKE} {got}", "item": CAKE})
        p.ttok_made = getattr(p, "ttok_made", 0) + 1
        msg = f"찰떡이 됐다! 떡을 뚝뚝 떼어 인절미 {got}개를 빚었다."
        msg += " 볶은 콩을 빻아 고물을 묻혔다. 고소하다." if bean else " 콩고물이 있으면 더 맛있겠다."
        p.say(msg, "good")
        for q in self.people.values():
            if q is not p and q.alive and not q.bot and dist(q.x, q.y, s.x, s.y) <= B["ttok.hear_r"] and q not in partners:
                q.out.append({"k": "info", "m": "쿵덕쿵 떡메 소리가 멎었다. 어디서 떡을 쳤나 보다."})

    def ttok_eat(self, p):
        p.ttok_eaten = getattr(p, "ttok_eaten", 0) + 1
        p.stamina = min(100.0, p.stamina + B["ttok.eat_stamina"])
        if self.is_seol() or getattr(self, "is_chuseok", lambda: False)():
            p.joy = max(getattr(p, "joy", 0.0), B["ttok.joy"])

    def _step_ttok(self, dt):
        self._tt_acc = getattr(self, "_tt_acc", 0.0) + dt
        if self._tt_acc < 1.0:
            return
        self._tt_acc = 0.0
        busy = {}
        for q in self.people.values():
            a = q.action
            if q.alive and a and a.get("kind") == "ttok":
                busy[a.get("sid")] = busy.get(a.get("sid"), 0) + 1
        for s in self.structs.values():
            if s.kind != BOARD:
                continue
            n = busy.get(s.id, 0)
            if s.inv.get("치는중", 0) != n:
                if n:
                    s.inv["치는중"] = n
                else:
                    s.inv.pop("치는중", None)
                self.structs_changed = True
