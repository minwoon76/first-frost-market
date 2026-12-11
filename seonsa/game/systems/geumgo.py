"""금고 (사백일곱째 장 "금고").

- 발명(invent): 금고(돌 8 + 쇠 2 + 장작 4 + 자물쇠 1, 돌도끼; Struct "금고", place "vault"):
  돌로 두껍게 쌓은 작은 집에 쇠문, 문엔 자물쇠와 둥근 다이얼. 동네 새마을금고 창구가 떠오른다.
- 맡기기(vault_put{id, n?}): 금고 곁(B["vault.reach"]m)에서 조가비를 맡긴다. n이 없으면 B["vault.keep"]개만 남기고 다.
  맡긴 몫(p.vault)은 사람마다 하나, **어느 금고에서든** 찾는다. 가방이 털려도(도둑) 맡긴 것은 안전하다.
- 찾기(vault_take{id, n?}): n이 없으면 다 찾는다.
- 이자: 날마다 동틀 녘(_step_geumgo, 하루 한 번) 맡긴 몫의 B["vault.rate"]만큼 붙는다 (하루 B["vault.max_int"]개까지, 버림).
  이 땅에 금고가 하나라도 서 있어야 붙는다.
- 죽으면: 유언장으로 이을 사람이 정해졌으면(g.heir) 그 사람 몫으로 옮긴다. 아니면 금고에 그대로 잠든다.
- 기록: vault_built, vault_puts, vault_takes, vault_int(받은 이자), vault_got(물려받은 몫).
"""
import math

from ..config import B
from ..terrain import dist

VAULT, SHELL = "금고", "조가비"


class GeumgoSystem:
    COMMANDS = {
        "vault_put": ("_cmd_vault_put", True),
        "vault_take": ("_cmd_vault_take", True),
    }

    def vault_built(self, p, name):
        if name != VAULT:
            return
        p.vault_built = getattr(p, "vault_built", 0) + 1
        if p.vault_built <= 1 and not p.bot:
            p.say("돌을 두껍게 쌓고 쇠문에 자물쇠와 둥근 다이얼을 달았다. 동네 새마을금고 창구가 떠오른다. 조가비를 맡기면 날마다 이자가 붙는다.", "good")

    def _vault_at(self, p, sid):
        s = self.structs.get(sid)
        if not s or s.kind != VAULT or dist(s.x, s.y, p.x, p.y) > B["vault.reach"]:
            return None
        return s

    def _cmd_vault_put(self, p, msg):
        if not self._vault_at(p, msg.get("id")):
            return p.say("금고 곁에서 맡긴다.")
        have = p.inv.get(SHELL, 0)
        n = msg.get("n")
        n = have - int(B["vault.keep"]) if n is None else int(n)
        n = min(n, have)
        if n <= 0:
            return p.say(f"맡길 조가비가 없다 (가방엔 {have}개).")
        p.take(SHELL, n)
        p.vault = getattr(p, "vault", 0) + n
        p.vault_puts = getattr(p, "vault_puts", 0) + 1
        first = p.vault_puts == 1
        p.say(f"조가비 {n}개를 금고에 맡겼다 (맡긴 몫 {p.vault}개)." + (" 장부에 이름을 적고 쇠문을 철컥 잠갔다. 도둑이 가방을 털어도 이건 안전하다." if first else ""), "good")
        return True

    def _cmd_vault_take(self, p, msg):
        if not self._vault_at(p, msg.get("id")):
            return p.say("금고 곁에서 찾는다.")
        bal = getattr(p, "vault", 0)
        n = msg.get("n")
        n = bal if n is None else min(int(n), bal)
        if n <= 0:
            return p.say("맡긴 조가비가 없다.")
        got = p.add(SHELL, n)
        p.vault = bal - got
        p.vault_takes = getattr(p, "vault_takes", 0) + 1
        p.out.append({"k": "got", "m": f"+{SHELL} {got}", "item": SHELL})
        p.say(f"금고에서 조가비 {got}개를 찾았다 (남은 몫 {p.vault}개).", "good")
        return True

    def _step_geumgo(self, dt):
        if getattr(self, "_vault_day", None) == self.day_no:
            return
        first = getattr(self, "_vault_day", None) is None
        self._vault_day = self.day_no
        if first or not any(s.kind == VAULT for s in self.structs.values()):
            return
        rate, cap = B["vault.rate"], int(B["vault.max_int"])
        for p in self.people.values():
            bal = getattr(p, "vault", 0)
            if not p.alive or bal <= 0:
                continue
            add = min(cap, int(math.floor(bal * rate)))
            if add <= 0:
                continue
            p.vault = bal + add
            p.vault_int = getattr(p, "vault_int", 0) + add
            if p.present and not p.bot:
                p.out.append({"k": "good", "m": f"금고 장부에 하룻밤 이자 조가비 {add}개가 붙었다 (맡긴 몫 {p.vault}개)."})

    def vault_on_death(self, p, g):
        """survival._die: 유언장 뒤. 이을 사람이 있으면 맡긴 몫을 옮긴다."""
        bal = getattr(p, "vault", 0)
        if bal <= 0:
            return
        o = self.people.get(getattr(g, "heir", None) or 0)
        if not o or not o.alive:
            return
        p.vault = 0
        o.vault = getattr(o, "vault", 0) + bal
        o.vault_got = getattr(o, "vault_got", 0) + bal
        if not o.bot:
            o.out.append({"k": "warn", "m": f"{p.name}이(가) 금고에 맡겨 둔 조가비 {bal}개가 유언대로 내 몫이 되었다."})
