"""제작과 발명: 레시피 확인, 만들기, 시제품 실패, 발명자 기록, 보고 배우기, 가르치기.

어떤 걸 만들 수 있는지는 data/recipes.json, 누가 무엇을 기억하는지는 data/jobs.json 에 있다.
"""
import math

from ..config import B, RECIPES, JOBS, SUBSTITUTES
from ..entities import Fire
from ..terrain import WATER, GRAVEL, CLIFF, in_wreck, dist
from .village import struct_role


AFTER_ITEMS = frozenset(r["after"] for r in RECIPES.values() if r.get("after") and not r.get("invent"))


class CraftingSystem:
    COMMANDS = {
        "craft": ("_cmd_craft", True),
        "teach": ("_cmd_teach", True),
    }

    def _cmd_craft(self, p, msg):
        p._pending_name = msg.get("name")
        return self._start_craft(p, msg.get("r"))

    def _cmd_teach(self, p, msg):
        return self._teach(p, msg.get("id"), msg.get("r"))

    # ── 기억 ──
    def memories_for(self, p):
        return list(JOBS.get(p.job, {}).get("memories", [])) + sorted(getattr(p, "dreamed", ()))

    def learn_memories(self, p):
        p.knows = set(self.memories_for(p))
        p.mastered = set()
        p.fails = {}
        p.village = None

    def knows(self, p, name):
        rec = RECIPES.get(name)
        if not rec:
            return False
        if rec.get("invent"):
            return name in p.knows
        if rec.get("after"):
            if rec.get("upgrade_from") and any(s.owner == p.id and s.kind == rec["upgrade_from"] for s in self.structs.values()):
                return True   # 고쳐 지을 집이 있으면 그 집까지 온 길은 안다
            ao = rec.get("after_or")   # 다른 길로도 안다 (소달구지: 말 대신 소, sodalguji.py)
            if ao and (p.has(ao) or ao in getattr(p, "held", ())):
                return True
            return rec["after"] in p.knows or p.has(rec["after"]) or rec["after"] in getattr(p, "held", ())
        return True

    def note_held(self, p):
        """한 번이라도 손에 쥐어 본 '앞 재료'(after)는 다 써 버려도 그 다음 것을 안다 (재미 시험: r34 구리·실을 다 쓰고 거푸집·베틀을 잊음)"""
        if not p.inv:
            return
        got = AFTER_ITEMS.intersection(p.inv)
        if got and not got <= p.held:
            p.held |= got

    # ── 재료 (넥타이는 끈 대신 쓸 수 있다: items.json 의 counts_as) ──
    def _have(self, p, item, sup=()):
        return p.inv.get(item, 0) + sum(p.inv.get(s, 0) for s in SUBSTITUTES.get(item, ())) + sum(d.get(item, 0) for d in sup)

    def _take_one(self, p, item, sup=()):
        if p.take(item):
            return True
        for s in SUBSTITUTES.get(item, ()):
            if p.take(s):
                return True
        for d in sup:   # 곁의 장작더미·내 창고에서 꺼내 쓴다
            if d.get(item, 0) > 0:
                d[item] -= 1
                if d[item] <= 0:
                    del d[item]
                self.structs_changed = True
                return True
        return False

    def build_supplies(self, p, name):
        """집·울타리처럼 땅에 짓는 것은 곁의 장작더미와 (열 수 있는) 창고에 둔 재료도 쓴다.
        주머니 칸보다 재료가 많이 드는 나무집도 쌓아 두고 지을 수 있게."""
        rec = RECIPES.get(name) or {}
        if not rec.get("place") or rec["place"] == "fire":
            return ()
        r, rs = B["craft.build_supply_range"], max(B["craft.build_supply_range"], B["craft.store_supply_range"])
        sup = [f.pile for f in self.fires.values() if f.pile and dist(f.x, f.y, p.x, p.y) <= r]
        sup += [st.inv for st in self.structs.values()   # 내 집 둘레 창고는 조금 떨어져 있어도 쓴다 (집터 안)
                if st.inv and struct_role(st.kind) == "store" and dist(st.x, st.y, p.x, p.y) <= rs and self.may_use(p, st)]
        return sup

    def can_craft(self, p, name):
        rec = RECIPES.get(name)
        if not rec:
            return False
        if rec.get("job") and p.job != rec["job"] and not p.has("활비비"):
            return False
        if not self.knows(p, name):
            return False
        for tool in rec.get("tools", ()):
            if not p.has(tool):
                return False
        sup = self.build_supplies(p, name)
        for item, n in self.recipe_need(p, name).items():
            if self._have(p, item, sup) < n:
                return False
        return True

    def _start_craft(self, p, name):
        rec = RECIPES.get(name)
        if not rec or not self.can_craft(p, name):
            return p.say("재료가 모자란다.")
        if rec.get("job") and p.job != rec["job"]:
            return p.say("어떻게 만드는지 기억나지 않는다.")
        if rec.get("fire") and not self.fire_at(p.x, p.y, 3.0) and not self.cooker_at(p, name) and not self.sol_at(p, name):   # 전기밥솥 (bapsot.py)
            return p.say("불 곁에서만 할 수 있다.")
        if not self.oven_check(p, rec):   # 전기 오븐 (obeun.py)
            return p.say("달궈진 전기 오븐 곁에서만 굽는다. 전지를 잇거나 전기 길 곁에 오븐을 두자.")
        place = rec.get("place")
        if place == "fire":
            if self.cell(p.x, p.y) in (WATER, GRAVEL, CLIFF):
                return p.say("여기는 불을 피우기에 너무 축축하다.")
            if in_wreck(p.x, p.y):
                return p.say("열차 칸 안에서 불을 피우면 연기에 질식한다.")
            for f in self.fires.values():
                if dist(f.x, f.y, p.x, p.y) < 8:
                    return p.say("가까이에 이미 모닥불 자리가 있다.")
        elif place:
            why = self.check_place(p, name)
            if why:
                return p.say(why)
        why = self.glass_check(p, name) or self.hoe_check(p, name) or self.snowman_check(p, name) or self.daljip_check(p, name) or self.gorosoe_check(p, name)   # 유리·석회는 가마 곁에서 (glass.py, hoebyeok.py)
        if why:
            return p.say(why)
        dur = rec["time"] * p.perk("craft.time_mult") * self.wheel_speed(p, name) * self.sot_speed(p, name) * self.glove_speed(p, rec["time"]) * self.namul_speed(p, rec["time"]) * self.moon_speed(p) * self.gwaro_slow(p) * self.blis_slow(p) * self.drl_slow(p) * self.dgk_slow(p) * self.geolgyo_speed(p) * self.dor_build(p, name) * self.cooker_speed(p, name) * self.sew_speed(p, name) * self.glass_speed(p) * self.sol_speed(p, name) * self.gmu_speed(p, name) * self.nbg_slow(p) * self.tjb_speed(p)   # 토정비결 (tojeong.py). 눈병 (nunbyeong.py). 골무 (golmu.py). 태양열 조리기 (taeyang.py). 전기밥솥 (bapsot.py). 도르래 (doreurae.py). 칠석 걸교 (chilseok.py). 돌림판 곁 토기, 가마솥 곁 먹을 것은 빠르다
        self._set_action(p, "craft", dur, {"r": name, "name": str(getattr(p, "_pending_name", "") or "")})

    def _finish_craft(self, p, a):
        name = a["r"]
        rec = RECIPES.get(name)
        if not rec or not self.can_craft(p, name):
            return
        self.straw_work(p)
        need = dict(self.recipe_need(p, name))
        sup = self.build_supplies(p, name)
        upgrading = bool(rec.get("upgrade_need") and self.upgrade_target(p, name))
        if rec.get("invent") and not self.invent_roll(p, name):
            # 시제품 실패: 재료 절반(내림)을 잃는다. 하나뿐인 귀한 재료(가죽·끈)는 남기고,
            # 아무것도 안 잃게 되면 가장 많이 든 재료 하나만 잃는다 (가죽을 통째로 잃어 사냥부터 다시 하던 것)
            lose = {item: n // 2 for item, n in need.items() if n // 2 > 0}
            if not lose and need:
                big = max(need, key=lambda k: need[k])
                lose = {big: 1}
            for item, n in lose.items():
                for _ in range(n):
                    self._take_one(p, item, sup)
            lost = ", ".join(f"{k} {v}" for k, v in lose.items())
            p.say(rec.get("fail", "실패했다.") + (f" ({lost} 잃음)" if lost else "") + " 다시 해 보자. 할수록 손에 익는다.", "warn")
            p.out.append({"k": "fx", "fx": "spark", "x": p.x, "y": p.y})
            return
        for item, n in need.items():
            for _ in range(n):
                self._take_one(p, item, sup)
        if rec.get("invent"):
            self.record_invention(p, name)
            self._witness_craft(p, name)
        place = rec.get("place")
        if place == "fire":
            ang = p.facing
            fx, fy = p.x + math.cos(ang) * 1.6, p.y + math.sin(ang) * 1.6
            f = Fire(self.nid(), fx, fy, p.id)
            self.fires[f.id] = f
            p.say("모닥불 자리를 만들었다. 이제 불을 붙여야 한다.", "good")
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) 모닥불 자리를 만들었다.", p.x, p.y)
        elif place:
            if self.check_place(p, name):
                for item, n in need.items():
                    p.add(item, n)
                return p.say(self.check_place(p, name))
            built = self._place_struct(p, name, a.get("name"))
            verb = "고쳐 지었다" if upgrading else "지었다"
            p.say(f"{name}을(를) {verb}.", "good")
            self.giwa_built(p, name, rec)
            self.naru_built(p, name)
            self.snowman_built(p, name)
            self.daljip_built(p, name)
            self.gorosoe_built(p, name)
            self.pyogo_built(p, name)
            self.owl_built(p, name)
            self.yeon_built(p, name)
            self.deul_built(p, name)
            self.deung_built(p, name)
            self.jeot_built(p, name)
            self.gal_built(p, name)
            self.chuk_built(p, name)
            self.gor_built(p, name)
            self.mung_built(p, name)
            self.pc_built(p, name)   # 풍차 (pungcha.py)
            self.dj_built(p, name)   # 나눔 뒤주 (duiju.py)
            self.jdg_built(p, name)   # 전등 (jeondeung.py)
            self.ef_built(p, name)   # 전기 울타리 (jeongi.py)
            self.dyn_built(p, name)   # 물레 발전기 (baljeon.py)
            self.fan_built(p, name)   # 선풍기 (seonpung.py)
            self.alarm_built(p, name)   # 경보기 (gyeongbo.py)
            self.pole_built(p, name)   # 전봇대 (jeonbong.py)
            self.fr_built(p, name)   # 냉장고 (naengjang.py)
            self.pump_built(p, name)   # 양수기 (yangsu.py)
            self.cook_built(p, name)   # 전기밥솥 (bapsot.py)
            self.show_built(p, name)   # 영사기 (yeongsa.py)
            self.heater_built(p, name)   # 전기난로 (nanro.py)
            self.wg_built(p, name)   # 바람 발전기 (baram.py)
            self.sew_built(p, name)   # 재봉틀 (jaebong.py)
            self.bath_built(p, name)   # 목욕통 (mogyok.py)
            self.tel_built(p, name)   # 전화기 (jeonhwa.py)
            self.oven_built(p, name)   # 전기 오븐 (obeun.py)
            self.clinic_built(p, name)   # 진료소 (uiwon.py)
            self.tap_built(p, name)   # 수도 (sudo.py)
            self.rod_built(p, name)   # 피뢰침 (piroe.py)
            self.board_built(p, name)   # 칠판 (chilpan.py)
            self.bal_built(p, name)   # 열기구 (yeolgi.py)
            self.fbell_built(p, name)   # 불종 (buljong.py)
            self.sol_built(p, name)   # 태양열 조리기 (taeyang.py)
            self.stm_built(p, name)   # 증기기관 (jeunggi.py)
            self.lhs_built(p, name)   # 등대 (deungdae.py)
            self.press_built(p, name)   # 인쇄기 (sinmun.py)
            self.rad_built(p, name)   # 라디에이터 (radiator.py)
            self.gram_built(p, name)   # 축음기 (chugeum.py)
            self.dg_built(p, name)   # 뒷간 (dwitgan.py)
            self.rail_built(p, name)   # 정거장 (gicha.py)
            self.ctw_built(p, name)   # 시계탑 (sigyetap.py)
            self.vault_built(p, name)   # 금고 (geumgo.py)
            self.pop_built(p, name)   # 뻥튀기 기계 (ppeong.py)
            self.pol_built(p, name)   # 파출소 (pachulso.py)
            self.go_built(p, name)   # 바둑판 (baduk.py)
            self.vote_built(p, name)   # 투표함 (seongeo.py)
            self.goat_built(p, name)   # 염소 우리 (yeomso.py)
            self.wash_built(p, name)   # 세탁기 (setakgi.py)
            self.race_built(p, name)   # 청백기 (undonghoe.py)
            self.cap_built(p, name)   # 타임캡슐 (taimkaepsul.py)
            self.pys_built(p, name)   # 평상 (pyeongsang.py)
            self.ss_built(p, name)   # 시소 (siso.py)
            self.dove_built(p, name)   # 비둘기장 (bidulgi.py)
            self.bt_built(p, name)   # 부탁판 (butak.py)
            self.fb_built(p, name)   # 꽃밭 (kkotbat.py)
            self.dam_built_note(p, name)   # 돌담 (doldam.py)
            self.dbg_built_note(p, name)   # 둠벙 (dumbeong.py)
            self.aq_built(p, name)   # 어항 (eohang.py)
            self.bh_built(p, name)   # 새집 (saejip.py)
            self.barn_built(p, name)   # 외양간 (oeyanggan.py)
            self.snh_built(p, name)   # 서낭당 (seonang.py)
            self.ijp_built(p, name)   # 이정표 (ijeongpyo.py)
            self.sauna_built(p, name)   # 찜질방 (jjimjil.py)
            self.sik_built(p, name, built)
            if place == "road":
                self.road_built(p)
            if place == "ditch" and built:
                self.ditch_built(p, built)
            if place == "bridge" and built:
                self.jing_built_note(p, built)
            if name == "물독" and not any(dist(f.x, f.y, p.x, p.y) <= B["farm.jar_range"] + 1.6 for f in self.fields()):
                p.say(f"곁에 밭이 없다. 물독은 밭에서 {int(B['farm.jar_range'])}m 안에 있어야 물을 댄다. 물을 길어 가는 데는 쓸 수 있다.", "warn")
            self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {name}을(를) {verb}.", p.x, p.y)
        else:
            p.add(name, rec.get("yield", 1))
            self.giwa_built(p, name, rec)
            self.yeot_made_note(p, name, rec.get("yield", 1))
            self.glass_made_note(p, name); self.hoe_made_note(p, name); self.soap_made_note(p, name); self.gamani_made_note(p, name); self.bam_roasted(p, name); self.song_made(p, name); self.hwajeon_made(p, name); self.mdm_made(p, name); self.gkt_made(p, name); self.chp_made(p, name); self.sbm_made(p, name); self.ddalgi_made(p, name); self.pyogo_made(p, name); self.nurung_made(p, name); self.crab_made(p, name); self.meoru_made(p, name); self.gosari_made(p, name); self.cg_made(p, name); self.ot_made(p, name); self.jin_made_note(p, name); self.yg_made(p, name); self.dori_made(p, name); self.mulji_made(p, name); self.sc_made(p, name); self.dasik_made(p, name); self.dongchimi_made(p, name); self.sut_made(p, name); self.jori_made(p, name); self.siru_made(p, name); self.goyak_made(p, name); self.seolpi_built(p, name); self.buchae_made(p, name); self.bd_made(p, name); self.ogok_made(p, name); self.jok_made(p, name); self.bs_made_note(p, name); self.gang_made_note(p, name); self.kii_made(p, name); self.neowa_made(p, name); self.nong_made(p, name); self.hy_made(p, name); self.sn_made(p, name); self.so_made(p, name); self.soju_made_note(p, name); self.sk_made(p, name); self.jm_made(p, name); self.sj2_made(p, name); self.jj2_made(p, name); self.radio_made(p, name); self.mega_made(p, name); self.pad_made(p, name); self.fm_made(p, name); self.saw_made(p, name); self.cooker_used(p, name); self.motor_made(p, name); self.bf_made(p, name); self.boat_made(p, name); self.dry_made(p, name); self.jip_made(p, name); self.till_made(p, name); self.sew_used(p, name); self.aed_made(p, name); self.oven_used(p, name); self.glass_made_now(p, name); self.shk_made(p, name); self.can_made(p, name); self.flash_made(p, name); self.kit_made(p, name); self.bag_made(p, name); self.pcl_made(p, name); self.clk_made(p, name); self.will_made(p, name); self.sol_used(p, name); self.lock_made(p, name); self.car_made(p, name); self.gl_made(p, name); self.helm_made(p, name); self.gmj_made(p, name); self.thermo_made(p, name); self.boot_made(p, name); self.bsu_made(p, name); self.flr_made(p, name); self.mask_made(p, name); self.gp_made(p, name); self.tp_made(p, name); self.dive_made(p, name); self.htk_made(p, name); self.ldr_made(p, name); self.ytn_made(p, name); self.scale_made(p, name); self.pd_made(p, name); self.shd_made(p, name); self.irn_made(p, name); self.teeth_made(p, name); self.stilt_made(p, name); self.ski_made(p, name); self.diary_made(p, name); self.bday_made_hook(p, name); self.gun_made(p, name); self.dosi_made(p, name); self.jr_made(p, name); self.plane_made(p, name); self.pg_made(p, name); self.bub_made(p, name); self.hwa_made(p, name); self.ring_made(p, name); self.mat_made(p, name); self.cof_made(p, name); self.card_made(p, name); self.coil_made(p, name); self.hand_made(p, name); self.ttak_made(p, name); self.org_made(p, name); self.crane_made(p, name); self.sing_made(p, name); self.teddy_made(p, name); self.pb_made(p, name); self.lice_made(p, name); self.dgm_made_hook(p, name); self.bk_made(p, name); self.us_made(p, name); self.dgk_made(p, name); self.gmu_made(p, name); self.bkt_made(p, name); self.pupa_made(p, name); self.hodu_made(p, name)
            self.wheel_bonus(p, name)
            self.sot_bonus(p, name)
            p.out.append({"k": "got", "m": f"+{name}", "item": name})
            for item, n in (rec.get("returns") or {}).items():   # 그릇은 돌려받는다 (물 토기 → 빈 토기)
                p.add(item, n)

    # ── 발명 ──
    def invent_roll(self, p, name):
        """시제품: 아직 손에 익지 않았으면 실패할 수 있다. True=성공"""
        if name in p.mastered:
            return True
        fails = p.fails.get(name, 0)
        bonus = B["invent.memory_bonus"] if name in self.memories_for(p) else 0
        bonus += self.ancestor_bonus(p)   # 성묘한 뒤 며칠 (seongmyo.py)
        bonus += self.bolt_bonus(p)   # 벼락부적 (bolt.py)
        chance = min(1.0, B["invent.base_chance"] + B["invent.per_fail"] * fails + bonus)
        if self.rng.random() < chance:
            p.mastered.add(name)
            return True
        p.fails[name] = fails + 1
        return False

    def record_invention(self, p, name):
        if any(i["name"] == name for i in self.inventions):
            return
        season = self.season
        self.inventions.append({"name": name, "by": p.name, "job": p.job, "day": self.day_no, "season": season,
                                "t": self.t})
        self.broadcast(f"{p.name}({p.job})이(가) 이 땅에서 처음으로 {name}을(를) 만들었다! "
                       f"\"{name}, {self.day_no}일째 {season}, {p.name} 발명\"", "legend")

    def _teach(self, p, pid, name):
        o = self._person_near(p, pid, 3.5)
        if not o or name not in getattr(p, "mastered", set()):
            return p.say("내가 손에 익힌 것만 가르칠 수 있다.")
        if name in o.knows:
            # 재미 시험: 이웃이 뭘 아는지 모르니 가르치기 단추를 하나씩 눌러 "이미 아는 사람이다" 20번 (r34 스물한째)
            # → 이미 아는 것이면 아직 모르는 다른 손에 익은 것을 가르친다
            left = sorted(r for r in p.mastered if r not in o.knows)
            if not left:
                return p.say(f"{self.label_for(p, o)}은(는) 내가 손에 익힌 것을 이미 다 안다.")
            name = left[0]
        self._set_action(p, "teach", B["invent.teach_time"], {"id": pid, "r": name})

    def _finish_teach(self, p, a):
        o = self._person_near(p, a["id"], 4.0)
        if not o:
            return
        o.knows.add(a["r"])
        o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) {a['r']} 만드는 법을 가르쳐 줬다."})
        p.say(f"{a['r']} 만드는 법을 가르쳤다.", "good")
        self.witness(p, lambda w: f"{self.label_for(w, p)}이(가) {self.label_for(w, o)}에게 {a['r']} 만드는 법을 가르쳤다.",
                     p.x, p.y, exclude=(o.id,))
        if o.bot:
            o.bot.on_gift(p, a["r"])

    def _witness_craft(self, p, name):
        """만드는 걸 본 사람은 방법을 익힌다"""
        for o in self.people.values():
            if o is p or not o.active or name in o.knows:
                continue
            if dist(o.x, o.y, p.x, p.y) < B["invent.watch_range"] and self.lit_by(p.x, p.y):
                o.knows.add(name)
                o.out.append({"k": "good", "m": f"{self.label_for(o, p)}이(가) {name} 만드는 걸 지켜봤다. 어떻게 하는지 알 것 같다."})
