"""공차기 (사백일흔다섯째 장 "공차기").

- **가죽 공**(가죽 1 + 마른풀 2 + 끈 1, 돌날): 가죽을 꿰매 속에 마른풀을 꽉 채운 공. 쓰면(_use) 발치에 내려놓는다 (w.balls).
- 공 곁 B["ball.r"]m로 걸어 들어가면 공을 찬다: 사람 → 공 쪽으로 B["ball.kick"]m/초 (뛰면 ×B["ball.run"]).
  공은 구르며 B["ball.fric"]만큼씩 느려지고, 숲·바위에 맞으면 튕기고, 물에 빠지면 둥둥 뜬 채 멈춘다.
- 사람이 공을 차면 B["ball.call"]m 안의 주민이 공을 따라 달려와 (gather_at) 찬 사람 쪽으로 되차 준다.
  다른 사람이 B["ball.pass_t"]초 안에 이어 차면 주고받기(pass): 둘 다 기쁨 B["ball.joy"]초, 주민이면 서로 알게 된다.
- 공 곁 B["ball.take"]m에서 공 줍기(ball_take{id})로 다시 가방에.
- 회사 체육대회 족구 말곤 공을 차 본 지 몇 년인지. 발끝에 공이 닿는 느낌이 이렇게 신났었나.
- 기록: ball_kicks, ball_passes.
"""
import math

from ..config import B
from ..terrain import W, H, dist

BALL = "가죽 공"


class GongchagiSystem:
    COMMANDS = {"ball_take": ("_cmd_ball_take", True)}

    def _balls(self):
        if getattr(self, "balls", None) is None:
            self.balls = {}
        return self.balls

    def ball_use(self, p):
        if self.cell(p.x, p.y) == "w":
            return p.say("물속에선 공을 찰 수 없다. 마른 땅에 내려놓자.")
        if not p.take(BALL):
            return
        bid = str(self.nid())
        self._balls()[bid] = {"x": p.x + 0.6, "y": p.y + 0.3, "vx": 0.0, "vy": 0.0, "owner": p.id, "last": None, "lt": -1e9, "who": {}}
        p.say("가죽 공을 발치에 툭 내려놓았다. 한번 차 볼까!", "info")
        return True

    def _cmd_ball_take(self, p, msg):
        bs = self._balls()
        bid = str(msg.get("id", ""))
        b = bs.get(bid)
        if b is None:
            near = [(k, v) for k, v in bs.items() if dist(v["x"], v["y"], p.x, p.y) <= B["ball.take"]]
            if near:
                bid, b = min(near, key=lambda kv: dist(kv[1]["x"], kv[1]["y"], p.x, p.y))
        if not b or dist(b["x"], b["y"], p.x, p.y) > B["ball.take"]:
            return p.say("주울 공이 곁에 없다.")
        if p.add(BALL, 1) < 1:
            return p.say("가방이 꽉 찼다.")
        del bs[bid]
        p.say("공을 주워 들었다.", "info")
        return True

    def ball_view(self):
        return [[k, round(b["x"], 2), round(b["y"], 2), 1 if (abs(b["vx"]) + abs(b["vy"])) > 0.3 else 0] for k, b in self._balls().items()]

    def _ball_kick(self, b, p, aim=None):
        if aim is not None:
            dx, dy = aim[0] - b["x"], aim[1] - b["y"]
        else:
            dx, dy = b["x"] - p.x, b["y"] - p.y
        d = math.hypot(dx, dy)
        if d < 0.05:
            a = self.rng.random() * math.tau
            dx, dy, d = math.cos(a), math.sin(a), 1.0
        sp = B["ball.kick"] * (B["ball.run"] if p.run and p.stamina > 1 else 1.0)
        if aim is not None:
            sp = min(sp, math.sqrt(2 * B["ball.fric"] * d) + 0.5)   # 받기 좋게 그 사람 앞까지 굴러가도록
        b["vx"], b["vy"] = dx / d * sp, dy / d * sp
        b["who"][str(p.id)] = self.t
        if not p.bot:
            p.ball_kicks = getattr(p, "ball_kicks", 0) + 1
        last = self.people.get(b["last"]) if b["last"] is not None else None
        if last and last is not p and self.t - b["lt"] <= B["ball.pass_t"]:
            for o in (p, last):
                o.joy = max(getattr(o, "joy", 0.0), B["ball.joy"])
                if not o.bot:
                    o.ball_passes = getattr(o, "ball_passes", 0) + 1
            p.known.add(last.id)
            last.known.add(p.id)
            if not last.bot and getattr(last, "ball_passes", 0) == 1:
                last.say(f"{p.name}이(가) 공을 되차 준다. 주고받고, 주고받고... 저절로 웃음이 난다.", "good")
            if p.bot and hasattr(p.bot, "chat_maybe"):
                p.bot.chat_maybe("music", 40)
        b["last"], b["lt"] = p.id, self.t

    def _step_gongchagi(self, dt):
        bs = self._balls()
        if not bs:
            return
        fric = B["ball.fric"]
        for bid, b in list(bs.items()):
            sp = math.hypot(b["vx"], b["vy"])
            if sp > 0.01:
                nx, ny = b["x"] + b["vx"] * dt, b["y"] + b["vy"] * dt
                c = self.cell(nx, ny)
                if c in ("f", "r", "c") or not (2 < nx < W - 2 and 2 < ny < H - 2):   # 숲·바위·벼랑: 튕긴다
                    b["vx"], b["vy"] = -b["vx"] * 0.5, -b["vy"] * 0.5
                else:
                    b["x"], b["y"] = nx, ny
                    if c == "w":   # 물: 둥둥 뜬 채 멈춘다
                        b["vx"] = b["vy"] = 0.0
                k = max(0.0, sp - fric * dt) / sp
                b["vx"] *= k
                b["vy"] *= k
            for p in self.people.values():
                if not p.alive or not p.present or p.downed:
                    continue
                r = B["ball.bot_r"] if p.bot else B["ball.r"]
                if dist(p.x, p.y, b["x"], b["y"]) > r or self.t - b["who"].get(str(p.id), -1e9) < 0.8:
                    continue
                if p.bot:
                    host = self.people.get(b["last"]) if b["last"] is not None else None
                    if not host or host.bot or getattr(p.bot, "listen_to", None) != host.id:
                        continue   # 공놀이에 불려 온 주민만 찬다
                    self._ball_kick(b, p, aim=(host.x, host.y))
                else:
                    self._ball_kick(b, p)
                break
            # 사람이 찬 공이면 곁 주민이 따라 달려온다
            host = self.people.get(b["last"]) if b["last"] is not None else None
            if host and not host.bot and host.active and self.t - b["lt"] < B["ball.pass_t"] * 3:
                host.gather_until, host.gather_at = self.t + 3, (b["x"], b["y"])
                if not any(o.bot and getattr(o.bot, "listen_to", None) == host.id for o in self.people.values()):
                    bots = [o for o in self.people.values() if o.bot and o.alive and o.present and not o.downed
                            and o.bot.role != "thief" and getattr(o.bot, "listen_to", None) is None
                            and dist(o.x, o.y, b["x"], b["y"]) < B["ball.call"]]
                    if bots:
                        o = min(bots, key=lambda o: dist(o.x, o.y, b["x"], b["y"]))
                        o.bot.listen_to = host.id
