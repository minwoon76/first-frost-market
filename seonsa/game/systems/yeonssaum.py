"""연싸움 (육백일흔아홉째 장 "연싸움").

- 연을 B["yss.h"]m 넘게 띄운 채 B["yss.r"]m 안의 아는 이웃(봇)에게 연싸움을 건다 (yss_start{id}, 이웃마다 하루 한 판).
  이웃도 연을 띄워 내 연줄에 걸어 온다 (그림으로만 있는 연).
- 세 판 두 번: 판마다 이웃 연이 "내리꽂는다" 또는 "솟구친다". B["yss.window"]초 안에
  내리꽂으면 감고(yss_pull{how:"reel"}), 솟구치면 풀어야(how:"let") 줄이 맞서 상대 줄을 끊는다. 틀리거나 늦으면 그 판은 진다.
  이웃마다 버릇이 있다 (crc: 처음 두 판 중 하나는 꼭 버릇대로).
- 이기면: 이웃 연줄이 끊겨 연이 하늘 멀리 날아간다. 기쁨, 정 +B["yss.trust"], 이웃이 껄껄 웃으며 인정한다.
- 지면: 내 연줄이 끊겨 **연을 잃는다**. 다만 **먹인 연줄**(끈 2·송진 1, 송진을 녹여 사금파리 가루를 먹인 줄)을 지녔으면
  줄이 버텨 연은 지키고 먹인 연줄 하나가 닳는다.
- p.yss 는 저장하지 않는다. 기록: yss_fights, yss_wins, yss_lost(잃은 연).
"""
import zlib

from ..config import B
from ..terrain import dist

KITE, LINE = "연", "먹인 연줄"
MOVES = ("dive", "climb")


class YeonssaumSystem:
    COMMANDS = {"yss_start": ("_cmd_yss_start", True), "yss_pull": ("_cmd_yss_pull", True)}

    def _yss_ok(self, p):
        return self.kite_flying(p) and getattr(p, "kite_h", 0) >= B["yss.h"]

    def _yss_rival(self, p, oid):
        o = self.people.get(oid)
        if not o or not o.bot or not o.alive or not o.active or o.id not in p.known or dist(o.x, o.y, p.x, p.y) > B["yss.r"]:
            return None
        return o

    def _yss_done_today(self, p, oid):
        d = getattr(p, "yss_done", None)
        return isinstance(d, dict) and d.get("_d") == self.day_no and d.get(str(oid))

    def _cmd_yss_start(self, p, msg):
        if getattr(p, "yss", None):
            return p.say("벌써 연싸움 중이다! 줄을 잘 봐라.") or True
        if not self._yss_ok(p):
            return p.say(f"연을 {int(B['yss.h'])}m 넘게 띄워야 연싸움을 건다.") or True
        o = self._yss_rival(p, msg.get("id"))
        if not o:
            return p.say("곁의 아는 이웃에게 연싸움을 걸자.") or True
        if self._yss_done_today(p, o.id):
            return p.say(f"{o.name}와(과)는 오늘 겨뤘다. 내일 또 하자.") or True
        d = getattr(p, "yss_done", None)
        if not isinstance(d, dict) or d.get("_d") != self.day_no:
            d = {"_d": self.day_no}
            p.yss_done = d
        d[str(o.id)] = 1
        p.yss_fights = getattr(p, "yss_fights", 0) + 1
        p.yss = {"oid": o.id, "round": 0, "win": 0, "lose": 0, "cue": None, "next": self.t + B["yss.gap"], "until": 0.0,
                 "n": p.yss_fights}
        o.say("연싸움? 좋지! 내 연줄 맛 좀 봐라!")
        p.say(f"{o.name}도 연을 띄워 내 연줄에 슬쩍 건다. 내리꽂으면 감고, 솟구치면 풀어라!", "good")
        return True

    def _yss_move(self, p, g):
        o = self.people.get(g["oid"])
        hab = zlib.crc32(f"ysshab:{o.id if o else 0}".encode()) % 2
        h = zlib.crc32(f"yss:{p.id}:{g['n']}:{g['round']}".encode())
        if g["round"] == 1 and (h >> 3) % 2:
            return MOVES[hab]
        return MOVES[h % 2]

    def _cmd_yss_pull(self, p, msg):
        g = getattr(p, "yss", None)
        if not g or not g["cue"]:
            return True
        how = msg.get("how")
        right = (g["cue"] == "dive" and how == "reel") or (g["cue"] == "climb" and how == "let")
        self._yss_round(p, g, right, "감았다" if how == "reel" else "풀었다")
        return True

    def _yss_round(self, p, g, won, did):
        g["cue"] = None
        g["next"] = self.t + B["yss.gap"]
        if won:
            g["win"] += 1
            p.say(f"줄을 {did}! 사각사각 — 내 줄이 상대 줄을 갉는다. ({g['win']}:{g['lose']})", "good")
        else:
            g["lose"] += 1
            p.say(f"앗, 줄을 {did}… 거꾸로다! 내 줄이 쓸린다. ({g['win']}:{g['lose']})", "warn")
        if g["win"] >= 2 or g["lose"] >= 2:
            self._yss_end(p, g["win"] >= 2)

    def _yss_end(self, p, won):
        g = p.yss
        p.yss = None
        o = self.people.get(g["oid"])
        name = o.name if o else "이웃"
        p.yss_result = (1 if won else 0, self.t)
        if won:
            p.yss_wins = getattr(p, "yss_wins", 0) + 1
            p.joy = max(getattr(p, "joy", 0.0), B["yss.joy"])
            if o and o.bot:
                o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + int(B["yss.trust"])
                o.say("아이고, 내 연! 허허, 줄 다루는 솜씨 한번 좋네. 졌다 졌어!")
            p.say(f"툭! {name}의 연줄이 끊겼다. 연이 빙글빙글 하늘 멀리 날아간다. 이겼다!", "good")
            if p.yss_wins == 1:
                self.chr_add(f"{p.name}이(가) 연싸움에서 {name}의 연줄을 끊었다")
            return
        if p.has(LINE):
            p.take(LINE, 1)
            p.say(f"{name}의 줄에 쓸렸지만 먹인 연줄이라 끊기지 않고 버텼다. 대신 줄이 다 닳았다. 졌다.", "info")
        else:
            p.take(KITE, 1)
            p.kite_until, p.kite_h = 0, 0.0
            p.yss_lost = getattr(p, "yss_lost", 0) + 1
            p.say(f"툭! 내 연줄이 끊겼다. 연이 하늘 멀리 날아가 버렸다… 송진에 사금파리 가루를 먹인 줄이면 버틸 텐데.", "warn")
        if o and o.alive:
            o.say("하하, 내 줄이 이겼다! 또 덤벼!")

    def _step_yeonssaum(self, dt):
        for p in self.people.values():
            g = getattr(p, "yss", None)
            if not g:
                continue
            o = self.people.get(g["oid"])
            if not p.alive or not p.active or not self.kite_flying(p) or not o or not o.alive:
                p.yss = None
                p.say("연싸움이 흐지부지 끝났다.")
                continue
            if g["cue"]:
                if self.t >= g["until"]:
                    self._yss_round(p, g, False, "못 움직였")
                continue
            if self.t >= g["next"]:
                g["round"] += 1
                g["cue"] = self._yss_move(p, g)
                g["until"] = self.t + B["yss.window"]
                p.say(f"{o.name}의 연이 " + ("머리를 처박고 휙 내리꽂는다!" if g["cue"] == "dive" else "바람을 타고 쭉 솟구친다!"), "warn")

    def yss_view(self, p):
        """하는 중: [1, 이웃 id, 이웃 x, y, 판, 이김, 짐, 신호(0 없음, 1 내리꽂음, 2 솟구침), 남은 초, 먹인 줄, 연 높이].
        할 수 있음: [-2, [[id, 이름, x, y]...], 높이 됐나] (연을 안 띄웠으면 -1). 끝난 직후: [3, 결과]."""
        if p.bot:
            return None
        g = getattr(p, "yss", None)
        if g:
            o = self.people.get(g["oid"])
            return [1, g["oid"], round(o.x, 1) if o else None, round(o.y, 1) if o else None, g["round"], g["win"], g["lose"],
                    {"dive": 1, "climb": 2}.get(g["cue"], 0), round(max(0.0, g["until"] - self.t), 1) if g["cue"] else 0,
                    1 if p.has(LINE) else 0, getattr(p, "kite_h", 0)]
        res = getattr(p, "yss_result", None)
        if res and self.t - res[1] < 4.0:
            return [3, res[0]]
        if not p.has(KITE):
            return None
        cands = [[o.id, o.name, round(o.x, 1), round(o.y, 1)] for o in self.people.values()
                 if o.bot and o.alive and o.active and o.id in p.known and dist(o.x, o.y, p.x, p.y) <= B["yss.show"]
                 and not self._yss_done_today(p, o.id)]
        if not cands:
            return None
        if not self.kite_flying(p):
            return [-1, cands, 0]   # 연을 띄우면 걸 수 있다
        return [-2, cands, 1 if getattr(p, "kite_h", 0) >= B["yss.h"] else 0]
