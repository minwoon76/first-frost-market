"""싸움: 휘두르기 (호랑이 → 동물 → 사람 순으로 가까이 있는 것을 맞힌다)."""
from ..config import B
from ..terrain import dist


class CombatSystem:
    COMMANDS = {
        "attack": ("_cmd_attack", True),
    }

    def _cmd_attack(self, p, msg):
        return self._attack(p)

    @staticmethod
    def _weapon(p):
        return "청동 검" if p.has("청동 검") else "돌창" if p.has("돌창") else "쇠도끼" if p.has("쇠도끼") else "구리 도끼" if p.has("구리 도끼") else "돌도끼" if p.has("돌도끼") else None

    def _attack(self, p):
        weapon = self._weapon(p)
        dmg = {"돌창": B["combat.spear_tiger"], "돌도끼": B["combat.axe_tiger"], "구리 도끼": B["copper.axe_tiger"], "청동 검": B["bronze.sword_tiger"], "쇠도끼": B["iron.axe_tiger"]}.get(weapon, B["combat.fist_tiger"])
        reach = B["combat.spear_reach"] if weapon in ("돌창", "청동 검") else B["combat.reach"]
        if p.action:
            return
        p.action = {"kind": "swing", "end": self.t + 0.6, "dur": 0.6, "x": p.x, "y": p.y}
        hit = None
        for tg in self.tigers.values():
            if dist(tg.x, tg.y, p.x, p.y) <= reach:
                hit = tg
                break
        if not hit:
            for an in self.animals.values():
                if dist(an.x, an.y, p.x, p.y) <= reach + 0.3:
                    animal_dmg = B["bronze.sword_animal"] if weapon == "청동 검" else B["hunt.spear_animal"] if weapon == "돌창" else B["hunt.axe_animal"] if weapon \
                        else B["hunt.fist_animal"]
                    return self._hit_animal(p, an, animal_dmg)
            self._attack_person(p, weapon, reach)
            return
        hit.hp -= dmg
        self.broadcast("호랑이가 비명을 지른다!", "sound", hit.x, hit.y, 60, snd="roar")
        if hit.hp <= 0:
            self._kill_tiger(p, hit)
        else:
            self._tiger_flee(hit, p, B["combat.tiger_flee_armed"] if weapon else B["combat.tiger_flee_fist"])

    def _attack_person(self, p, weapon, reach):
        best, bd = None, reach
        for o in self.people.values():
            if o is p or not o.active:
                continue
            d = dist(o.x, o.y, p.x, p.y)
            if d < bd:
                best, bd = o, d
        if not best:
            return False
        dmg = {"돌창": B["combat.spear_person"], "돌도끼": B["combat.axe_person"], "구리 도끼": B["combat.axe_person"], "쇠도끼": B["combat.axe_person"], "청동 검": B["combat.spear_person"]}.get(weapon, B["combat.fist_person"])
        p.stamina = max(0.0, p.stamina - B["combat.swing_stamina"])
        best.hp -= dmg
        best.action = None
        verb = '때렸다' if not weapon else weapon + '(으)로 쳤다'
        best.out.append({"k": "alarm", "m": f"{self.label_for(best, p)}이(가) 당신을 {verb}!", "who": p.id, "snd": "hit"})
        p.say(f"{self.label_for(p, best)}을(를) {'때렸다' if not weapon else '쳤다'}.", "warn")
        self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {self.label_for(o, best)}을(를) {verb}!",
                     p.x, p.y, exclude=(best.id,))
        if best.bot:
            best.bot.on_attacked(p)
        for o in self.people.values():
            if o.bot and o is not best and o is not p and dist(o.x, o.y, p.x, p.y) < 15:
                o.bot.on_saw_attack(p, best)
        if best.hp <= 0:
            self._down(best, f"{p.name}의 공격")
        return True
