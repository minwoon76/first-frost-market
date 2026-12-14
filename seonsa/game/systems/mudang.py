"""무당벌레 (삼백여덟째 장 "무당벌레").

- 봄·여름, 싹이 난 밭(논·온실 빼고)엔 진딧물이 낀다 (분마다 B["aph.chance"] 확률, 밭 inv "진딧물" = 1).
  진딧물 낀 밭은 진을 빨려 B["aph.grow"]배로 더디 자란다.
- 없애기 (곁 B["aph.reach"]m):
  - 재 뿌리기(aph_ash{id}): 아궁이·모닥불 재 B["aph.ash"]줌을 잎에 뿌리면 진딧물이 떨어진다.
  - 무당벌레 놓기(aph_lady{id}): 봄·여름 풀을 뜯다 B["aph.find"] 확률로 잡는 무당벌레를 밭에 놓으면 진딧물을 다 먹어 치우고
    B["aph.guard"]일 동안 지킨다 (밭 inv "무당벌레" = 지킬 마지막 날). 그동안 진딧물이 안 낀다.
- 기록: aph_lost(진딧물 낀 번), aph_ash, aph_lady, lady_found.
"""
from ..config import B
from ..terrain import dist

APHID, LADY = "진딧물", "무당벌레"


def _planted(s):
    from .farming import planted
    return planted(s)


class MudangSystem:
    COMMANDS = {"aph_ash": ("_cmd_aph_ash", True), "aph_lady": ("_cmd_aph_lady", True)}

    def aphid_grow(self, s):
        return B["aph.grow"] if s.inv.get(APHID) else 1.0

    def aphid_roll(self, s, step):
        """_step_farming 에서 자라는 밭마다 부른다."""
        if s.kind != "밭" or self.season not in ("봄", "여름") or s.inv.get("온실") or s.inv.get(APHID):
            return
        if s.inv.get(LADY, -1) >= self.day_no:
            return
        if s.inv.get("할미꽃", -1) >= self.day_no:   # 할미꽃 물 (halmi.py)
            return
        crop, n = _planted(s)
        if not crop or n <= 0:
            return
        if self.rng.random() < B["aph.chance"] * step / 60.0 * self.bks_aphid(s):   # 박새 둥지상자 (baksae.py)
            s.inv[APHID] = 1
            self.structs_changed = True
            o = self.people.get(s.owner)
            if o:
                o.aph_lost = getattr(o, "aph_lost", 0) + 1
                if o.active and not o.bot:
                    o.out.append({"k": "warn", "m": "밭 잎 뒷면에 진딧물이 새카맣게 붙었다. 진을 빨려 잘 안 자란다. 재를 뿌리거나 풀숲에서 무당벌레를 잡아 놓아 주자."})

    def lady_find(self, p, r):
        """gathering 이 풀을 뜯은 뒤 부른다."""
        if p.bot or r.kind != "grass" or self.season not in ("봄", "여름") or self.rng.random() >= B["aph.find"]:
            return False
        if p.add(LADY, 1) <= 0:
            return False
        p.lady_found = getattr(p, "lady_found", 0) + 1
        p.out.append({"k": "got", "m": f"+{LADY}", "item": LADY})
        if p.lady_found <= 2:
            p.say("빨간 등에 까만 점, 무당벌레가 손등으로 기어오른다. 진딧물 낀 밭에 놓아 주면 다 잡아먹는다.", "good")
        return True

    def _aph_field(self, p, msg):
        s = self.structs.get(msg.get("id"))
        if not s or s.kind != "밭" or dist(s.x, s.y, p.x, p.y) > B["aph.reach"]:
            p.say("밭 곁에 서야 한다.")
            return None
        return s

    def _cmd_aph_ash(self, p, msg):
        s = self._aph_field(p, msg)
        if not s:
            return
        if not s.inv.get(APHID):
            return p.say("이 밭엔 진딧물이 없다.")
        need = int(B["aph.ash"])
        if p.inv.get("재", 0) < need:
            return p.say(f"재가 {need}줌 있어야 한다. 꺼진 불 자리에서 재를 긁어 담자.")
        p.take("재", need)
        del s.inv[APHID]
        self.structs_changed = True
        p.aph_ash = getattr(p, "aph_ash", 0) + 1
        p.say("재를 한 줌씩 잎에 흩뿌렸다. 진딧물이 우수수 떨어진다. 다시 낄지도 모르니 무당벌레를 구해 두자.", "good")
        return True

    def _cmd_aph_lady(self, p, msg):
        s = self._aph_field(p, msg)
        if not s:
            return
        if not p.take(LADY, 1):
            return p.say("무당벌레가 없다. 봄·여름 풀숲에서 풀을 뜯다 보면 잡힌다.")
        had = bool(s.inv.pop(APHID, None))
        s.inv[LADY] = self.day_no + int(B["aph.guard"])
        self.structs_changed = True
        p.aph_lady = getattr(p, "aph_lady", 0) + 1
        p.say(("무당벌레를 잎에 놓아 주니 진딧물을 하나하나 먹어 치운다." if had else "무당벌레를 밭에 풀어 놓았다.")
              + f" {int(B['aph.guard'])}일 동안 밭을 지킨다.", "good")
        return True
