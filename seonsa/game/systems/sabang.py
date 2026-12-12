"""사방치기 (오백열한째 장 "사방치기").

- 밝은 낮, 땅에 금을 그어 여덟 칸 사방을 그리고 논다 (sbg_open). 하루 B["sbg.daily"]판.
- 차례: 지금 칸에 납작돌을 던진다 (sbg_toss): 먼 칸일수록 어렵다 (B["sbg.toss"] - 칸마다 B["sbg.toss_drop"]).
  금을 밟거나 칸을 벗어나면 판이 끝난다. 들어가면 깨금발로 돌을 주워 돌아온다 (sbg_hop): B["sbg.hop"] 확률.
  몸살(피로)·딸꾹질·물집 같은 몸 상태가 깨금발을 흔든다. 여덟 칸을 다 따면 이긴다.
- 곁(B["sbg.r"]m)에 아는 주민이 있으면 그 주민도 한 판 한다 (솜씨는 사람마다). 판이 끝나면 누가 더 멀리 갔는지 겨룬다.
  주민을 이기면 정 1과 기쁨, 여덟 칸 다 따면 기쁨이 더 크다.
- 기록: sbg(지금 판, 저장 안 함), sbg_day[날, 판], sbg_plays, sbg_best(가장 멀리 간 칸), sbg_wins(여덟 칸 다 딴 번), sbg_beat(주민을 이긴 번).
"""
import zlib

from ..config import B
from ..terrain import dist

CELLS = 8


class SabangSystem:
    COMMANDS = {"sbg_open": ("_cmd_sbg_open", True), "sbg_toss": ("_cmd_sbg_toss", True), "sbg_hop": ("_cmd_sbg_hop", True)}

    def _sbg_rival(self, p):
        best, bd = None, B["sbg.r"]
        for o in self.people.values():
            if not o.bot or not o.alive or not o.active or o.downed or o.id not in p.known:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= bd:
                best, bd = o, d
        return best

    def sbg_can(self, p):
        if getattr(p, "sbg", None) or self.dark > 0.3 or p.bot:
            return False
        d = getattr(p, "sbg_day", None)
        return not (d and d[0] == self.day_no and d[1] >= B["sbg.daily"])

    def sbg_view(self, p):
        g = getattr(p, "sbg", None)
        if not g:
            return None
        return [g["cell"], CELLS, g["phase"], g.get("rname") or "", round(self._sbg_toss_p(g["cell"]) * 100), round(self._sbg_hop_p(p) * 100)]

    def _sbg_toss_p(self, cell):
        return max(0.05, B["sbg.toss"] - (cell - 1) * B["sbg.toss_drop"])

    def _sbg_hop_p(self, p):
        k = B["sbg.hop"]
        if getattr(p, "fatigue", 0.0) > 50:
            k *= 0.8
        if hasattr(self, "hic_on") and self.hic_on(p):
            k *= 0.7
        if getattr(p, "blis", 0.0) > 0 and hasattr(self, "blis_on") and self.blis_on(p):
            k *= 0.95
        return k

    def _cmd_sbg_open(self, p, msg):
        if not self.sbg_can(p):
            return p.say("지금은 사방치기를 할 수 없다." if not getattr(p, "sbg", None) else "벌써 사방치기 중이다.")
        d = getattr(p, "sbg_day", None)
        n = d[1] if d and d[0] == self.day_no else 0
        p.sbg_day = [self.day_no, n + 1]
        p.sbg_plays = getattr(p, "sbg_plays", 0) + 1
        o = self._sbg_rival(p)
        p.sbg = {"cell": 1, "phase": 0, "rival": o.id if o else None, "rname": o.name if o else None}
        p.say("나뭇가지로 땅에 금을 긋는다. 네모 여덟 칸, 맨 위엔 반달. 납작돌을 하나 골랐다." + (f" {o.name}: \"나도 할래!\"" if o else ""), "info")
        return True

    def _cmd_sbg_toss(self, p, msg):
        g = getattr(p, "sbg", None)
        if not g or g["phase"] != 0:
            return p.say("지금은 돌을 던질 차례가 아니다.")
        if self.rng.random() < self._sbg_toss_p(g["cell"]):
            g["phase"] = 1
            p.say(f"툭— 납작돌이 {g['cell']}번 칸 한가운데 들어갔다. 이제 깨금발로!", "info")
            return True
        return self._sbg_end(p, f"휙— 돌이 {g['cell']}번 칸 금에 걸렸다. 아깝다!")

    def _cmd_sbg_hop(self, p, msg):
        g = getattr(p, "sbg", None)
        if not g or g["phase"] != 1:
            return p.say("지금은 뛸 차례가 아니다.")
        p.stamina = max(0.0, p.stamina - B["sbg.stam"])
        if self.rng.random() >= self._sbg_hop_p(p) or p.stamina <= 0:
            return self._sbg_end(p, f"깽깽… 휘청! {g['cell']}번 칸을 돌아 나오다 든 발이 땅에 닿았다.")
        g["cell"] += 1
        g["phase"] = 0
        if g["cell"] > CELLS:
            return self._sbg_end(p, "깽깽깽… 반달까지 돌아 나왔다! 여덟 칸을 다 땄다!", won=True)
        p.say(f"깽깽깽… 돌을 주워 무사히 돌아왔다. 다음은 {g['cell']}번 칸.", "info")
        return True

    def _sbg_rival_run(self, o):
        skill = 0.75 + (zlib.crc32(f"sb:{o.id}".encode()) % 20) / 100.0
        cell = 1
        while cell <= CELLS:
            if self.rng.random() >= self._sbg_toss_p(cell) * skill / 0.85 or self.rng.random() >= B["sbg.hop"] * skill:
                break
            cell += 1
        return cell - 1

    def _sbg_end(self, p, line, won=False):
        g = p.sbg
        p.sbg = None
        reached = CELLS if won else g["cell"] - 1
        p.sbg_best = max(getattr(p, "sbg_best", 0), reached)
        if won:
            p.sbg_wins = getattr(p, "sbg_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["sbg.joy"] * 2)
        tail = f" ({reached}칸)"
        o = self.people.get(g["rival"]) if g.get("rival") is not None else None
        if o and o.alive:
            rc = self._sbg_rival_run(o)
            if reached > rc:
                p.sbg_beat = getattr(p, "sbg_beat", 0) + 1
                p.joy = max(getattr(p, "joy", 0.0), B["sbg.joy"])
                if isinstance(getattr(o.bot, "helped", None), dict):
                    o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 1
                tail += f" {o.name}은(는) {rc}칸에서 미끄러졌다. 내가 이겼다! {o.name}: \"치, 내일 다시 해!\""
            elif reached < rc:
                tail += f" {o.name}은(는) {rc}칸까지 갔다. {o.name}: \"헤헤, 깨금발은 내가 한 수 위지.\""
            else:
                tail += f" {o.name}도 {rc}칸. 비겼다! 둘이 마주 보고 웃었다."
        p.say(line + tail, "good" if won else "info")
        return True
