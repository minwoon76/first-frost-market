"""터(공사 자리): 재료가 모자라도 집·창고·가판·울타리 자리를 먼저 잡고, 누구든 재료를 보태 함께 짓는다.

- site_start {r}: 내가 아는 건물의 터를 잡는다. 가까이 내 집이 있고 고쳐 지을 수 있으면 그 집을 고치는 터가 된다.
- site_give {id, item, n}: 터에 모자란 재료를 보탠다. 보탠 사람은 목격되고, 주인은 고마움을 기억한다.
- 재료가 다 모이면 그 자리에 바로 지어진다 (주인 것). 발명품이면 주인이 손에 익힌 것으로 친다.
- site_cancel {id}: 주인이 터를 거두면 모인 재료는 땅에 남는다(떨어진 짐).
터는 Struct(kind="터", name=지을 것, job=고쳐 지을 건물 id 또는 None, inv=모인 재료)로 저장된다.
"""
from ..config import B, RECIPES, JOBS
from ..entities import Struct, Grave
from ..terrain import dist
from .village import struct_role

SITE = "터"
SITE_ROLES = ("shelter", "store", "stall", "fence")


class SiteSystem:
    COMMANDS = {
        "site_start": ("_cmd_site_start", True),
        "site_give": ("_cmd_site_give", True),
        "site_cancel": ("_cmd_site_cancel", True),
    }

    def site_need(self, s):
        """이 터에 아직 모자란 재료 {물건: 개수}"""
        rec = RECIPES.get(s.name) or {}
        need = rec.get("upgrade_need") if s.job and rec.get("upgrade_need") else rec.get("need", {})
        return {it: n - s.inv.get(it, 0) for it, n in need.items() if s.inv.get(it, 0) < n}

    def _cmd_site_start(self, p, msg):
        name = msg.get("r")
        rec = RECIPES.get(name)
        if not rec or rec.get("place") not in SITE_ROLES:
            return
        if not self.knows(p, name) or (rec.get("job") and p.job != rec["job"]):
            return p.say("어떻게 짓는지 아직 모른다.")
        mine = [s for s in self.structs.values() if s.kind == SITE and s.owner == p.id]
        if len(mine) >= int(B["site.max_per_person"]):
            return p.say("이미 잡아 둔 터가 있다. 그 터부터 마무리하자.", "warn")
        old = self.upgrade_target(p, name)
        if old:
            if any(s.kind == SITE and s.job == old.id for s in self.structs.values()):
                return p.say("이 집은 이미 고치는 중이다.")
            x, y = old.x + 1.2, old.y + 1.6
        else:
            why = self.check_place(p, name)
            if why:
                return p.say(why)
            x, y = p.x, p.y + 1.0
        s = Struct(self.nid(), SITE, x, y, p.id)
        s.name, s.job = name, (old.id if old else None)
        s.village = self.village_at(x, y)
        self.structs[s.id] = s
        self.structs_changed = True
        verb = f"{old.kind}을(를) {name}(으)로 고칠" if old else f"{name}을(를) 지을"
        p.say(f"{verb} 터를 잡았다. 재료를 모아 보태자. 누구든 함께 보탤 수 있다.", "good")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {name} 지을 터를 잡았다.", x, y)
        self._site_finish_maybe(s)
        return True

    def _cmd_site_give(self, p, msg):
        s = self._struct_near(p, msg.get("id"))
        item = msg.get("item")
        if not s or s.kind != SITE:
            return
        left = self.site_need(s).get(item, 0)
        if left <= 0:
            return
        n = min(max(1, int(msg.get("n", left) or left)), left)
        given = 0
        for _ in range(n):
            if not self._take_one(p, item):
                break
            given += 1
        if not given:
            return
        s.inv[item] = s.inv.get(item, 0) + given
        self.structs_changed = True
        owner = self.people.get(s.owner)
        p.out.append({"k": "fuel", "m": f"터에 {item} {given}개를 보탰다."})
        if owner is not p:
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {self.label_for(o, owner) if owner else '누군가'}의 {s.name} 터에 {item}을(를) 보탰다.", s.x, s.y,
                         exclude=(owner.id,) if owner else ())
            if owner and owner.alive:
                owner.say(f"{self.label_for(owner, p)}이(가) 내 {s.name} 터에 {item} {given}개를 보탰다.", "good")
                if owner.bot:
                    owner.bot.on_gift(p, item)
        self._site_finish_maybe(s, p)
        return True

    def _cmd_site_cancel(self, p, msg):
        s = self._struct_near(p, msg.get("id"))
        if not s or s.kind != SITE or s.owner != p.id:
            return
        del self.structs[s.id]
        self.structs_changed = True
        if s.inv:
            g = Grave.bundle(self.nid(), s.x, s.y, dict(s.inv))
            self.graves[g.id] = g
            self.graves_changed = True
        p.say("터를 거뒀다. 모은 재료는 그 자리에 두었다.")

    def _site_finish_maybe(self, s, by=None):
        if self.site_need(s):
            return False
        owner = self.people.get(s.owner)
        old = self.structs.get(s.job) if s.job else None
        del self.structs[s.id]
        if old:
            old.kind = s.name
            built = old
        else:
            built = Struct(self.nid(), s.name, s.x, s.y - 1.0, s.owner)
            built.village = self.village_at(built.x, built.y)
            if struct_role(s.name) == "stall" and owner:
                st = (JOBS.get(owner.job) or {}).get("stall", {})
                built.name, built.job = f"{owner.name}네 {st.get('name', '가판')}", owner.job
            self.structs[built.id] = built
        self.structs_changed = True
        rec = RECIPES.get(s.name) or {}
        if owner and rec.get("invent"):
            owner.mastered.add(s.name)
            self.record_invention(owner, s.name)
        who = owner.name if owner else "누군가"
        self.broadcast(f"여럿이 힘을 모아 {who}의 {s.name}이(가) 다 지어졌다.", "good")
        return True
