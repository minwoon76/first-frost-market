"""쌍륙 (팔백서른셋째 장 "쌍륙").

- 쌍륙판(레시피: 장작 1 + 돌 3, 돌날): 널빤지에 칸을 새기고 조약돌 말을 깎았다. 주사위 둘은 뼈를 깎아 점을 찍었다.
- 한 판 두기(ssr_play): 판을 지닌 채 곁(B["ssr.near"]m)의 사람과 마주 앉는다. 곁에 없으면 B["ssr.call"]m 안
  주민 하나를 부른다 (bots listen_to + 내 gather_until/gather_at). 낮(어둡지 않을 때)만.
- 말은 셋씩. 길은 B["ssr.len"]칸, 서로 반대쪽에서 출발해 마주 달린다 (내 칸 k 는 상대의 길이-k 칸).
  · 차례가 오면 주사위 둘을 던진다(ssr_roll). 합으로 말 하나를 옮기거나(ssr_move{m:i}),
    나눠서 앞선 말은 큰 수, 뒤처진 말은 작은 수만큼 옮긴다(ssr_move{m:"s"}). 끝 칸을 넘으면 끝 칸(났다).
  · 상대 말이 하나 있는 칸에 서면 그 말은 처음으로 돌아간다 (잡기). 둘 이상 겹친 칸엔 못 선다.
  · 두 주사위가 같으면(쌍) 옮긴 뒤 한 번 더 던진다.
  · 셋 다 먼저 난 쪽이 이긴다. 주민은 B["ssr.bot_wait"]초 생각한 뒤 잡을 수 있으면 잡고, 아니면 날 수 있는 수를 둔다.
- B["ssr.idle"]초 동안 아무도 안 두거나 둘이 B["ssr.near"]+3m 넘게 떨어지면 판이 깨진다.
- 이긴 사람 기쁨, 주민과 두면 이기든 지든 정이 하나 는다 (bot.helped).
- 기록: ssr_games(편 판), ssr_done(끝까지 둔 판), ssr_wins, ssr_caught(잡은 말 수).
"""
import random

from ..config import B
from ..terrain import dist

BOARD = "쌍륙판"
N = 3


class SsangryukSystem:
    COMMANDS = {"ssr_play": ("_cmd_ssr_play", True), "ssr_roll": ("_cmd_ssr_roll", True), "ssr_move": ("_cmd_ssr_move", True)}

    def _ssr_rng(self):
        r = getattr(self, "_ssr_r", None)
        if r is None:
            r = self._ssr_r = random.Random(29)
        return r

    def _ssr_games(self):
        g = getattr(self, "ssr_games", None)
        if g is None:
            g = self.ssr_games = {}
        return g

    def ssr_game_of(self, p):
        for gid, g in self._ssr_games().items():
            if p.id in (g["a"], g["b"]):
                return g
        return None

    def _ssr_len(self):
        return max(6, int(B["ssr.len"]))

    def _ssr_partner(self, p):
        """곁의 사람 (주민 먼저 아닌 가까운 순), 없으면 None."""
        best = None
        for o in self.people.values():
            if o is p or not o.alive or o.downed or getattr(o, "waiting_train", False) or self.ssr_game_of(o):
                continue
            if o.bot is None and not o.active:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["ssr.near"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _ssr_callable(self, p):
        best = None
        for o in self.people.values():
            if not o.bot or not o.alive or o.downed or getattr(o, "waiting_train", False) or self.ssr_game_of(o):
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d <= B["ssr.call"] and (best is None or d < best[0]):
                best = (d, o)
        return best[1] if best else None

    def _cmd_ssr_play(self, p, msg):
        if self.ssr_game_of(p):
            return p.say("벌써 쌍륙 한 판을 두고 있다.") or True
        if not p.inv.get(BOARD):
            return p.say("쌍륙판이 없다. 장작을 켜 칸을 새기고 조약돌로 말을 깎자.") or True
        if self.dark >= 0.5:
            return p.say("어두워서 주사위 눈이 안 보인다. 날이 밝으면 두자.") or True
        o = self._ssr_partner(p)
        if o is None:
            o = self._ssr_callable(p)
            if o is None:
                return p.say("같이 둘 사람이 없다. 이웃 곁에서 판을 펴자.") or True
        if o.bot and getattr(o.bot, "listen_to", None) in (None, p.id):
            o.bot.listen_to = p.id
        p.gather_until = self.t + B["ssr.idle"] * 3
        p.gather_at = (p.x, p.y)
        L = self._ssr_len()
        gid = self.nid() if hasattr(self, "nid") else len(self._ssr_games()) + 1
        g = {"id": gid, "a": p.id, "b": o.id, "pos": {p.id: [0] * N, o.id: [0] * N}, "turn": p.id, "dice": None,
             "t": self.t, "x": p.x, "y": p.y, "last": "", "L": L}
        self._ssr_games()[gid] = g
        p.ssr_games = getattr(p, "ssr_games", 0) + 1
        far = dist(o.x, o.y, p.x, p.y) > B["ssr.near"]
        nm = self.label_for(p, o)
        how = f'{nm}을(를) 불렀다. "쌍륙 한 판 둡시다!"' if far else f"{nm}와(과) 마주 앉았다."
        p.say(f"쌍륙판을 펼쳤다. {how} 말은 셋씩, 먼저 다 나는 쪽이 이긴다. 내가 먼저 던진다.", "good")
        if not o.bot:
            o.ssr_games = getattr(o, "ssr_games", 0) + 1
            o.say(f"{self.label_for(o, p)}이(가) 쌍륙판을 펼쳤다. 한 판 두자! 상대가 먼저 던진다.", "good")
        return True

    def _ssr_opp(self, g, pid):
        return g["b"] if pid == g["a"] else g["a"]

    def _ssr_ready(self, g):
        a, b = self.people.get(g["a"]), self.people.get(g["b"])
        return a and b and dist(a.x, a.y, b.x, b.y) <= B["ssr.near"] + 0.5

    def _cmd_ssr_roll(self, p, msg):
        g = self.ssr_game_of(p)
        if not g:
            return p.say("두고 있는 쌍륙 판이 없다.") or True
        if g["turn"] != p.id:
            return p.say("상대 차례다.") or True
        if g["dice"]:
            return p.say("벌써 던졌다. 말을 옮기자.") or True
        if not self._ssr_ready(g):
            return p.say("상대가 아직 판 앞에 앉지 않았다.") or True
        self._ssr_throw(g, p)
        return True

    def _ssr_throw(self, g, p):
        rng = self._ssr_rng()
        g["dice"] = [rng.randint(1, 6), rng.randint(1, 6)]
        g["t"] = self.t
        opts = self.ssr_options(g, p.id)
        d = g["dice"]
        g["last"] = f"{p.name}: {d[0]}·{d[1]}" + (" 쌍!" if d[0] == d[1] else "")
        if not opts:
            g["last"] += " (옮길 수 없다)"
            g["dice"] = None
            g["turn"] = self._ssr_opp(g, p.id)
            if not p.bot:
                p.say(f"주사위 {d[0]}·{d[1]}. 막혀서 옮길 말이 없다. 차례가 넘어간다.", "info")
        elif not p.bot:
            p.say(f"주사위 {d[0]}·{d[1]}{' — 쌍이다! 옮기고 한 번 더' if d[0] == d[1] else ''}. 어느 말을 옮길까?", "info")

    def _ssr_blocked(self, g, pid, k):
        """pid 의 말이 k 칸에 설 수 없나 (상대 말 둘 이상)."""
        L = g["L"]
        if k <= 0 or k >= L:
            return False
        opp = g["pos"][self._ssr_opp(g, pid)]
        return sum(1 for q in opp if 0 < q < L and L - q == k) >= 2

    def ssr_options(self, g, pid):
        """[(코드, 글, 점수)] 좋은 순. 코드 i(합으로 말 i) 또는 "s"(나눠)."""
        if not g["dice"]:
            return []
        a, b = g["dice"]
        L = g["L"]
        mine = g["pos"][pid]
        opp = g["pos"][self._ssr_opp(g, pid)]
        out = []

        def caught(k):
            return 1 if 0 < k < L and sum(1 for q in opp if 0 < q < L and L - q == k) == 1 else 0

        seen = set()
        for i, k in enumerate(mine):
            if k >= L or k in seen:
                continue
            seen.add(k)
            nk = min(L, k + a + b)
            if self._ssr_blocked(g, pid, nk):
                continue
            sc = caught(nk) * 10 + (5 if nk >= L else 0) + (a + b) * 0.1 + (0.3 if k == 0 else 0)
            out.append((i, f"말 {'처음' if k == 0 else str(k) + '칸'} → {'났다' if nk >= L else str(nk) + '칸'} ({a + b})" + (" 잡기!" if caught(nk) else ""), sc))
        live = sorted([i for i, k in enumerate(mine) if k < L], key=lambda i: -mine[i])
        if len(live) >= 2 and a != b:
            hi, lo = max(a, b), min(a, b)
            f, r = live[0], live[-1]
            nf, nr = min(L, mine[f] + hi), min(L, mine[r] + lo)
            if mine[f] != mine[r] and not self._ssr_blocked(g, pid, nf) and not self._ssr_blocked(g, pid, nr):
                sc = (caught(nf) + caught(nr)) * 10 + (5 if nf >= L else 0) + (5 if nr >= L else 0) + (a + b) * 0.1
                out.append(("s", f"나눠: 앞말 +{hi}, 뒷말 +{lo}" + (" 잡기!" if caught(nf) or caught(nr) else ""), sc))
        out.sort(key=lambda o: -o[2])
        return out

    def _cmd_ssr_move(self, p, msg):
        g = self.ssr_game_of(p)
        if not g or g["turn"] != p.id or not g["dice"]:
            return p.say("지금은 말을 옮길 때가 아니다.") or True
        code = msg.get("m")
        opts = {o[0]: o for o in self.ssr_options(g, p.id)}
        if code not in opts and str(code).isdigit() and int(code) in opts:
            code = int(code)
        if code not in opts:
            return p.say("그 말은 거기 못 간다.") or True
        self._ssr_apply(g, p, code)
        return True

    def _ssr_apply(self, g, p, code):
        a, b = g["dice"]
        L = g["L"]
        mine = g["pos"][p.id]
        oid = self._ssr_opp(g, p.id)
        opp = g["pos"][oid]
        moves = []
        if code == "s":
            live = sorted([i for i, k in enumerate(mine) if k < L], key=lambda i: -mine[i])
            moves = [(live[0], max(a, b)), (live[-1], min(a, b))]
        else:
            moves = [(code, a + b)]
        caught = 0
        for i, n in moves:
            mine[i] = min(L, mine[i] + n)
            k = mine[i]
            if 0 < k < L:
                hit = [j for j, q in enumerate(opp) if 0 < q < L and L - q == k]
                if len(hit) == 1:
                    opp[hit[0]] = 0
                    caught += 1
        o = self.people.get(oid)
        if caught:
            p.ssr_caught = getattr(p, "ssr_caught", 0) + caught
            g["last"] += " 딱! 잡았다"
            if not p.bot:
                p.say("딱! 상대 말을 잡아 처음으로 돌려보냈다.", "good")
            if o and not o.bot:
                o.say(f"{p.name}에게 말을 잡혔다. 처음부터 다시.", "warn")
        g["dice"] = None
        g["t"] = self.t
        if all(k >= L for k in mine):
            self._ssr_end(g, p, o)
            return
        if a != b:
            g["turn"] = oid

    def _ssr_end(self, g, win, lose):
        self._ssr_games().pop(g["id"], None)
        win.ssr_wins = getattr(win, "ssr_wins", 0) + 1
        win.joy = max(getattr(win, "joy", 0.0), B["ssr.joy"])
        for q, w in ((win, True), (lose, False)):
            if q is None:
                continue
            if not q.bot:
                q.ssr_done = getattr(q, "ssr_done", 0) + 1
                other = lose if w else win
                nm = self.label_for(q, other) if other else "상대"
                q.say((f"말 셋이 다 났다! 쌍륙 한 판을 이겼다. {nm}이(가) \"한 판 더!\" 한다." if w
                       else f"{nm}의 말이 먼저 다 났다. 아깝게 졌다. 다음엔 쌍이 나오겠지."), "good" if w else "info")
            else:
                other = lose if w else win
                if other is not None and not other.bot:
                    q.bot.helped[other.id] = q.bot.helped.get(other.id, 0) + 1
        for q in (win, lose):
            if q is not None and not q.bot and getattr(q, "gather_until", 0) > self.t:
                q.gather_until = self.t

    def _ssr_break(self, g, why):
        self._ssr_games().pop(g["id"], None)
        for pid in (g["a"], g["b"]):
            q = self.people.get(pid)
            if q and not q.bot:
                q.say(f"쌍륙 판이 깨졌다. {why}", "info")

    def _step_ssangryuk(self, dt):
        games = getattr(self, "ssr_games", None)
        if not games:
            return
        for g in list(games.values()):
            a, b = self.people.get(g["a"]), self.people.get(g["b"])
            if not a or not b or not a.alive or not b.alive:
                self._ssr_break(g, "상대가 자리를 떴다.")
                continue
            if self.t - g["t"] > B["ssr.idle"]:
                self._ssr_break(g, "한참 아무도 두지 않았다.")
                continue
            ready = self._ssr_ready(g)
            if ready:
                g["sat"] = True
            elif g.get("sat") and dist(a.x, a.y, b.x, b.y) > B["ssr.near"] + 3.0:
                self._ssr_break(g, "둘이 너무 멀어졌다.")
                continue
            elif not g.get("sat") and self.t - g["t"] > 60:
                self._ssr_break(g, "상대가 판 앞에 오지 않았다.")
                continue
            q = self.people.get(g["turn"])
            if q and q.bot and ready and self.t - g["t"] >= B["ssr.bot_wait"]:
                if not g["dice"]:
                    self._ssr_throw(g, q)
                else:
                    opts = self.ssr_options(g, q.id)
                    if opts:
                        self._ssr_apply(g, q, opts[0][0])
                    else:
                        g["dice"] = None
                        g["turn"] = self._ssr_opp(g, q.id)
                        g["t"] = self.t

    def ssr_view(self, p):
        """판 중: [상대 이름, 내 말, 상대 말(내 길 칸으로), 주사위, 내 차례, [[코드, 글]...], 길이, 마지막 수, x, y, 앉았나].
        판 밖: [None, 둘 사람 있나] (낮·곁/부를 주민이 있을 때)."""
        if p is None:
            return None
        g = self.ssr_game_of(p)
        if g:
            L = g["L"]
            oid = self._ssr_opp(g, p.id)
            o = self.people.get(oid)
            opp = [L - q if 0 < q < L else (0 if q >= L else L) for q in g["pos"][oid]]
            opp_done = [1 if q >= L else 0 for q in g["pos"][oid]]
            mine_turn = g["turn"] == p.id
            opts = [[o2[0], o2[1]] for o2 in self.ssr_options(g, p.id)] if mine_turn else []
            return [self.label_for(p, o) if o else "?", list(g["pos"][p.id]), [opp, opp_done], g["dice"], 1 if mine_turn else 0, opts, L,
                    g["last"], round(g["x"], 1), round(g["y"], 1), 1 if self._ssr_ready(g) else 0]
        if self.dark >= 0.5 or p.bot:
            return None
        if self._ssr_partner(p) or self._ssr_callable(p):
            return [None, 1]
        return None
