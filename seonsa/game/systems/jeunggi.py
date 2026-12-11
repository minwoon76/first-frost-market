"""증기기관 (삼백여든일곱째 장 "증기기관").

- 발명(invent): 증기기관(쇠 4 + 구리 2 + 토기 2 + 돌 4, 돌도끼; Struct "증기기관", place "steam"):
  돌로 쌓은 아궁이 위에 쇠 솥(보일러)을 얹고, 김이 밀어 올리는 쇠 피스톤이 굴대를 돌린다. 굴대엔 구리 줄 감은 자석.
  출근길 지하철을 끌던 힘의 할아버지. 강이 얼어도, 바람이 자도, 밤에도 땔감만 넣으면 돈다.
- 땔감 넣기(steam_feed{id}): 가방의 석탄(하나에 B["stm.coal"]초)을 먼저, 없으면 장작(B["stm.wood"]초)을
  아궁이에 넣는다 (많아야 B["stm.cap"]초까지). 짐 inv "땔감"(남은 초), 도는 동안 inv "돈다" = 1.
- 도는 동안 물레 발전기보다 B["stm.rate"]배 빨리 전지를 채우고(baljeon), 전기 길(전봇대)의 뿌리가 된다
  (baljeon.dyn_running, jeonbong.grid_nodes, dyn_take 도 된다). 곁(B["stm.warm"]m)은 불 곁처럼 따뜻하다 (survival ×).
- 기록: stm_built, stm_feeds, stm_secs(돈 시간), stm_cells(꺼낸 전지).
"""
from ..config import B
from ..terrain import dist

STEAM = "증기기관"


class JeunggiSystem:
    COMMANDS = {"steam_feed": ("_cmd_steam_feed", True)}

    def stm_built(self, p, name):
        if name != STEAM:
            return
        p.stm_built = getattr(p, "stm_built", 0) + 1
        if p.stm_built <= 1 and not p.bot:
            p.say("돌 아궁이 위에 쇠 솥을 얹고 피스톤을 굴대에 물렸다. 출근길 지하철을 끌던 힘의 할아버지다. 땔감만 넣으면 밤에도 돈다.", "good")

    def stm_running(self, s):
        return s.kind == STEAM and s.inv.get("땔감", 0) > 0

    def stm_rate(self, s):
        """baljeon._step_baljeon: 전지 채우는 빠르기"""
        return B["stm.rate"] if s.kind == STEAM else 1.0

    def stm_warm_at(self, x, y):
        """survival: 도는 증기기관 곁은 따뜻하다."""
        for s in self.structs.values():
            if s.kind == STEAM and s.inv.get("땔감", 0) > 0 and dist(s.x, s.y, x, y) <= B["stm.warm"]:
                return s
        return None

    def _cmd_steam_feed(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != STEAM or dist(s.x, s.y, p.x, p.y) > 3.5:
            return p.say("증기기관 아궁이 곁에서 땔감을 넣는다.")
        room = B["stm.cap"] - s.inv.get("땔감", 0.0)
        if room < min(B["stm.coal"], B["stm.wood"]) * 0.5:
            return p.say("아궁이가 꽉 찼다. 김이 쉭쉭 새어 나온다.")
        put = {}
        for item, secs in (("석탄", B["stm.coal"]), ("장작", B["stm.wood"])):
            while p.inv.get(item, 0) > 0 and room >= secs * 0.5:
                p.take(item, 1)
                s.inv["땔감"] = s.inv.get("땔감", 0.0) + secs
                room -= secs
                put[item] = put.get(item, 0) + 1
            if put:
                break
        if not put:
            return p.say("넣을 석탄이나 장작이 없다.")
        s.inv["땔감"] = min(B["stm.cap"], s.inv["땔감"])
        if not s.inv.get("돈다"):
            s.inv["돈다"] = 1
        self.structs_changed = True
        p.stm_feeds = getattr(p, "stm_feeds", 0) + 1
        what = ", ".join(f"{k} {n}" for k, n in put.items())
        self.broadcast("", "sound", s.x, s.y, 30, snd="steam")
        if p.stm_feeds == 1 and not p.bot:
            p.say(f"아궁이에 {what}을(를) 넣었다. 솥이 끓자 피스톤이 칙- 폭- 굴대를 밀어 돌린다. 증기기관이 깨어났다!", "good")
        else:
            p.say(f"아궁이에 {what}을(를) 넣었다. 칙칙폭폭.", "good")
        return True

    def _step_jeunggi(self, dt):
        self._stm_acc = getattr(self, "_stm_acc", 0.0) + dt
        if self._stm_acc < 1.0:
            return
        step, self._stm_acc = self._stm_acc, 0.0
        for s in self.structs.values():
            if s.kind != STEAM:
                continue
            fuel = s.inv.get("땔감", 0.0)
            if fuel <= 0:
                if s.inv.pop("돈다", None) is not None:
                    s.inv.pop("땔감", None)
                    self.structs_changed = True
                continue
            s.inv["땔감"] = max(0.0, fuel - step)
            o = self.people.get(s.owner)
            if o is not None:
                o.stm_secs = getattr(o, "stm_secs", 0.0) + step
            if s.inv["땔감"] <= 0:
                s.inv.pop("땔감", None)
                s.inv.pop("돈다", None)
                self.structs_changed = True
                if o is not None and o.present and not o.bot and dist(s.x, s.y, o.x, o.y) < 60:
                    o.say("증기기관 아궁이 불이 꺼졌다. 피스톤이 멈췄다. 땔감을 더 넣자.")
