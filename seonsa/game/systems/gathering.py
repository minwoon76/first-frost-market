"""채집과 땅에 놓인 짐: 줍기, 나무 패기, 자원 다시 자라기, 내려놓기, 무덤·짐 챙기기."""
import math

from ..config import B, RESOURCES, RECIPES
from ..entities import Grave
from ..terrain import dist


class GatheringSystem:
    COMMANDS = {
        "gather": ("_cmd_gather", True),
        "drop": ("_cmd_drop", True),
        "loot": ("_cmd_loot", True),
    }

    def _cmd_gather(self, p, msg):
        return self._start_gather(p, msg.get("id"), msg.get("mode"))

    def _cmd_drop(self, p, msg):
        n = msg.get("n")
        return self._drop(p, msg.get("item"), int(n) if isinstance(n, (int, float)) and n >= 1 else None)

    def _cmd_loot(self, p, msg):
        return self._loot(p, msg.get("id"), msg.get("first"))

    def _start_gather(self, p, rid, mode=None):
        r = self.res.get(rid)
        if not r or dist(p.x, p.y, r.x, r.y) > 2.8:
            return p.say("너무 멀다.")
        if r.amt <= 0:   # 재미 시험 111: 자동 걸음·E 가 갓 비운 덤불을 한 번 더 눌러 4분에 42번 같은 말 → 같은 것은 20초에 한 번만 말한다
            last = getattr(p, "_empty_said", None)
            if last and last[0] == rid and self.t - last[1] < 20:
                return False
            p._empty_said = (rid, self.t)
            return p.say("남은 게 없다. 시간이 지나면 다시 생긴다.")
        spec = RESOURCES[r.kind]
        item, dur = spec["item"], spec["time"]
        if mode == "log":
            if r.kind != "tree" or not (p.has("돌도끼") or p.has("구리 도끼") or p.has("쇠도끼")):
                return
            if r.amt < 2:
                return p.say("이 나무는 더 팰 게 없다.")
            item, dur = "장작", 3.0
        dur *= self.axe_speed(p, r.kind)   # 구리·쇠 날은 빠르다 (iron.py)
        dur *= self.dd_fast(r, mode)   # 고사목 (ddakttagu.py)
        dur *= self.saw_speed(p, r, mode)   # 전기톱 (jeongitop.py)
        dur *= self.drum_speed(p)   # 북소리에 흥이 나면 빠르다 (drum.py)
        dur *= self.daedong_speed(p)   # 대동제 뒤 며칠 (daedong.py)
        dur *= self.glove_speed(p, dur)   # 겨울 털장갑 (janggap.py)
        dur *= self.namul_speed(p, dur)   # 봄 춘곤·나물 기운 (namul.py)
        dur *= self.moon_speed(p)   # 보름달 소원 (dal.py)
        dur *= self.gwaro_slow(p)   # 몸살 (gwaro.py)
        dur *= self.blis_slow(p)   # 물집 (muljip.py)
        dur *= self.drl_slow(p)   # 다래끼 (daraekki.py)
        dur *= self.dgk_slow(p)   # 등 가려움 (deunggeuk.py)
        dur *= self.hyang_slow(p)   # 고향 생각 (gohyang.py)
        dur *= self.hic_slow(p)   # 딸꾹질 (ttalkkuk.py)
        dur *= self.snt_slow(p, r.kind)   # 긴 손톱 (sontop.py)
        dur *= self.yot_slow(p)   # 삐끗한 허리 (heori.py)
        dur *= self.jgi_slow(p)   # 욱신거리는 종기 (jonggi.py)
        dur *= self.cbg_work(p, r.kind)   # 철봉으로 붙은 팔 힘 (cheolbong.py)
        dur *= self.gireogi_hurry(p, r.kind)   # 기러기 본 뒤 겨울 채비 (gireogi.py)
        dur *= self.sickle_speed(p, r.kind)   # 청동 낫이면 풀·삼·벼를 빨리 벤다 (sickle.py)
        dur *= self.sut_speed(p, r.kind)   # 숫돌에 간 날 (sutdol.py)
        if p.count() >= p.inv_cap():
            return p.say("더 들 수 없다.")
        self._set_action(p, "gather", dur, {"id": rid, "item": item})

    def _finish_gather(self, p, a):
        r = self.res.get(a["id"])
        if not r or r.amt <= 0:
            return
        self.straw_work(p)
        cost = 2 if a["item"] == "장작" else 1
        if r.amt < cost:
            return
        if r.kind == "hive":   # 벌집: 연기가 없으면 쏘인다 (honey.py)
            return self.hive_gather(p, r)
        if p.add(a["item"]) == 0:
            return p.say("더 들 수 없다.")
        her_was = r.kind == "tree" and self.her_here()   # 왜가리 숲 (waegari.py)
        r.amt -= cost
        if r.regrow_at is None:
            r.regrow_at = self.t + self.regrow_secs(r.kind)
        self.res_changed.add(r.id)
        self.her_chop(p, r, her_was)
        p.out.append({"k": "got", "m": f"+{a['item']}", "item": a["item"]})
        self.tkp_lucky(p, a["item"])   # 네잎클로버 행운 (tokkipul.py)
        self.silk_gather(p, r)
        self.drum_gathered(p)
        self.pumasi_extra(p, a["item"])
        self.sickle_reaped(p, r, a["item"])
        if self.finds_open(p):   # 재미 시험 113: 막 온 사람이 첫 5분에 꿩 알 넷(닭장은 한참 뒤 장)
            self.coop_nest(p, r)
        self.dd_log(p, r, a["item"])   # 고사목 장작 (ddakttagu.py)
        self.saw_log(p, r, a["item"])   # 전기톱 장작 (jeongitop.py)
        self.naite_felled(p, r, a["item"])   # 나이테 (naite.py)
        if self.finds_open(p):   # 재미 시험 14: 한겨울 새로 온 사람이 20초 만에 석탄을 주웠다 (뒤 장 물건)
            self.coal_find(p, r, a["item"])   # 검은 바위 석탄 (seoktan.py)
        self.wasp_gather(p, r)
        self.so_pick(p, r, a["item"])   # 소쿠리 (sokuri.py)
        self.hanji_bark(p, r)
        if self.finds_open(p):   # 처음 온 사람은 하루쯤 덤으로 줍는 것(뒤 장 물건) 없이: 가방과 E 단추가 잡동사니로 차지 않게
            self.glass_sand(p, r)   # 강가 모래 (glass.py)
            self.gam_pick(p, r)
            self.baechu_seed(p, r)
            self.namul_find(p, r)
            self.pine_find(p, r)
            self.bam_find(p, r)
            self.chik_find(p, r)
            self.daenamu_find(p, r)
            self.song_leaf_find(p, r)
            self.pat_find(p, r)
            self.jindal_find(p, r)
            self.ddalgi_find(p, r)
            self.gh_find(p, r)
            self.oksusu_find(p, r)
            self.gamja_find(p, r)
            self.yeon_find(p, r)
            self.duck_find(p, r)
            self.deul_find(p, r)
            self.bongsua_find(p, r)
            self.changpo_find(p, r)
            self.maemi_find(p, r)
            self.eh_find(p, r)
            self.darae_find(p, r)
            self.gosari_find(p, r)
            self.ssuk_find(p, r)
            self.tkp_find(p, r)   # 토끼풀 (tokkipul.py)
            self.mdl_find(p, r)   # 민들레 (mindeulle.py)
            self.ang_find(p, r)   # 앵두 (aengdu.py)
            self.jjr_find(p, r)   # 찔레 (jjille.py)
            self.mwi_find(p, r)   # 머위 (meowi.py)
            self.mch_find(p, r)   # 메추라기 (mechu.py)
            self.buc_find(p, r)   # 부추 (buchu.py)
            self.lady_find(p, r)   # 무당벌레 (mudang.py)
            self.gdb_find(p, r)   # 고들빼기 (godeulppaegi.py)
            self.ot_find(p, r)
            self.gal_find(p, r)
            self.gaeam_find(p, r)
            self.jiren_find(p, r)
            self.songhwa_find(p, r)
            self.mu_find(p, r)
            self.goguma_find(p, r)   # 고구마 (goguma.py)
            self.sik_find(p, r)   # 한식 묘목 (sikmok.py)
            self.mosi_find(p, r)   # 모시풀 (mosi.py)
            self.nok_find(p, r)   # 떨어진 사슴뿔 (nokgak.py)
            self.tick_bite(p, r)   # 여름 풀숲 진드기 (jindeugi.py)
            self.jne_find(p, r)   # 돌 밑 지네 (jine.py)
            self.odi_find(p, r)   # 여름 뽕나무 오디 (odi.py)
            self.sfl_find(p, r)   # 해바라기씨 (haebaragi.py)
            self.sse_find(p, r)   # 수세미씨 (susemi.py)
            self.sbk_find(p, r)   # 수박씨 (subak.py)
            self.csm_fetch(p, r)   # 청설모 (cheongseolmo.py)
            self.bk_extra(p, r)   # 바구니 (bagu.py)
            self.jjg_extra(p, r)   # 점쟁이가 짚은 길한 쪽 (jeomjaengi.py)
            self.yot_lift(p, r)   # 꽉 찬 가방에 무거운 것 (heori.py)
            self.kkum_find(p, r)   # 돼지 꿈 (haemong.py)
            self.bd_find(p, r)   # 봄 물가 버들가지 (beodeul.py)
            self.songjin_find(p, r)
            self.daechu_find(p, r)
            self.hobak_find(p, r)
            self.memil_find(p, r)
            self.bori_find(p, r)
            self.toran_find(p, r)
            self.danpung_find(p, r)
            self.dok_find(p, r)
            self.cotton_find(p, r)
            self.melon_find(p, r)
            self.jachul_find(p, r)
            self.snake_rustle(p, r)
            self.ginseng_found(p, r)
            self.goat_find(p, r)   # 새끼 염소 (yeomso.py)
        self.cart_note(p)
        if p.inv.get("지게") and p.inv.get("장작", 0) >= B["jige.load"] and not getattr(p, "jige_loads", 0):   # 지게로 장작 한 짐
            p.jige_loads = 1
            if not p.bot:
                p.say(f"지게에 장작 {p.inv['장작']}개를 차곡차곡 얹었다. 한 짐이다! 허리가 펴진다.", "good")
        if r.kind == "bush" and self.season != "겨울":   # 여름·가을 덤불 덩굴엔 콩 꼬투리가 섞여 달린다
            ch = B["farm.bean_chance"] * (1.0 if self.season in ("여름", "가을") else 0.5)   # 재미 시험: r34 스물넷째 415일째 가을에 메주 콩 8알을 15% 덤불로 모으다 250m 헤맴 → 콩은 가을이 제철
            if self.rng.random() < ch and p.add("콩"):
                p.out.append({"k": "got", "m": "+콩", "item": "콩"})
        # 사람이 하는 채집은 자리가 빌 때까지 이어서 한다 (움직이면 멈춘다)
        if not p.bot and B["craft.gather_repeat"] and r.amt >= cost and p.count() < p.inv_cap():
            dur = (3.0 if a["item"] == "장작" else RESOURCES[r.kind]["time"]) * self.axe_speed(p, r.kind) * self.drum_speed(p) * self.daedong_speed(p) * self.sickle_speed(p, r.kind) * self.glove_speed(p) * self.namul_speed(p) * self.moon_speed(p) * self.gireogi_hurry(p, r.kind)
            self._set_action(p, "gather", dur, {"id": r.id, "item": a["item"]})

    def finds_open(self, p):
        """덤으로 줍는 것(씨앗·약초·허물…)이 나오나. 새로 온 사람은 finds.newbie_days 동안 없고, 그 뒤 finds.ramp_days 동안 차츰 는다."""
        if p.bot:
            return True
        if p.count() >= p.inv_cap() * B["finds.bag_full"]:   # 재미 시험 11: 덤(꿩 알·매미 허물·자철석·무씨…)이 가방을 메워 이틀째부터 "가방이 꽉 찼다"가 87번
            return False
        day = B["time.day_len"] + B["time.night_len"]
        lived = (self.t - p.born) / max(day, 1.0) - B["finds.newbie_days"]
        if lived < 0:
            return False
        ramp = B["finds.ramp_days"]
        return ramp <= 0 or lived >= ramp or self.rng.random() < lived / ramp

    def regrow_secs(self, kind):
        """다시 나는 데 걸리는 시간. 겨울엔 열매가 거의 안 열린다 (그래서 창고가 필요하다)."""
        base = RESOURCES[kind]["regrow"]
        if kind == "bush" and self.season == "겨울":
            return base * B["season.winter_bush_regrow"]
        if kind == "bush" and self.season == "가을":
            return base * B["season.autumn_bush_regrow"]
        if kind == "mulberry" and self.season == "겨울":   # 겨울 뽕나무는 잎이 없다
            return base * B["acorn.offseason"]
        if kind == "acorn" and self.season != "가을":   # 도토리는 가을에만 떨어진다
            return base * B["acorn.offseason"]
        if kind in ("mushroom", "toadstool"):
            return base * self.mush_regrow_mult(kind)
        return base

    def _step_regrow(self, dt):
        self._regrow_acc += dt
        if self._regrow_acc >= 1.0:
            self._regrow_acc = 0.0
            for r in self.res.values():
                if r.regrow_at is not None and self.t >= r.regrow_at:
                    r.amt += 1
                    self.res_changed.add(r.id)
                    r.regrow_at = self.t + self.regrow_secs(r.kind) if r.amt < r.max else None

    def _drop(self, p, item, n=None):
        if item == "말":
            return p.say("말을 버릴 수는 없다. 끝까지 함께 간다.")
        if item == "매":
            return p.say("매는 내려놓을 수 없다. 굶기면 제 발로 떠난다.")
        if item in ("송아지", "소", "당나귀"):
            return p.say(item + "를 들판에 버려 둘 수는 없다. 끝까지 먹여 키운다.")
        if not p.has(item):
            return
        # 땅에 내려놓은 물건은 작은 '짐'으로 남는다 (무덤과 같은 구조). n 을 주면 그만큼만
        n = min(n or p.inv[item], p.inv[item])
        g = Grave.bundle(self.nid(), p.x + math.cos(p.facing), p.y + math.sin(p.facing), {item: n})
        p.take(item, n)
        if item == "휴대폰":
            p.phone_on = False
        self.graves[g.id] = g
        self.graves_changed = True

    def _read_grave(self, p, g):
        """무덤 곁에 새겨진 그림을 보고 모르는 발명을 배운다. 지식은 닳지 않는다."""
        new = [r for r in getattr(g, "notes", ()) if r not in p.knows][:int(B["grave.learn_max"])]
        for name in new:
            p.knows.add(name)
            if not hasattr(p, "dreamed"):
                p.dreamed = set()
            p.dreamed.add(name)
            hint = RECIPES.get(name, {}).get("hint", "")
            p.out.append({"k": "inherit", "item": name,
                          "m": f"{g.name}의 무덤 곁 나무에 그림이 새겨져 있다. {hint} '{name}' 만드는 법을 알아냈다."})

    def _loot(self, p, gid, first=None):
        g = self.graves.get(gid)
        if not g or dist(p.x, p.y, g.x, g.y) > 2.8:
            return
        if not self.will_loot_ok(p, g):   # 유언장에 적힌 사람 몫 (yueon.py)
            return
        took = []
        for item in sorted(g.inv, key=lambda k: k != first):   # 안내가 바라는 것(빗나간 화살)부터 (재미 시험 11)
            n = p.add(item, g.inv[item])
            if n:
                took.append(f"{item} {n}")
                g.inv[item] -= n
                if g.inv[item] <= 0:
                    del g.inv[item]
        self._read_grave(p, g)
        self.will_looted(p, g, took)   # 유언장 (yueon.py)
        if took:
            p.say("주웠다: " + ", ".join(took))
            if g.name:
                self.witness(p, lambda o: f"{self.label_for(o, p)}이(가) {g.name}의 무덤에서 물건을 챙겼다.", p.x, p.y)
        if not g.inv and g.cause == "drop":
            del self.graves[gid]
        self.graves_changed = True
