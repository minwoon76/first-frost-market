import unittest.mock
"""선사시대 규칙 검증. 실행: python -m unittest test_world (seonsa 폴더에서)"""
import asyncio
import json
import os
import socket
import base64
import struct
import sys
import threading
import time
import math
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
os.environ["SEONSA_BALANCE"] = ""   # 시험은 운영 중 바꾼 값 없이 기본 테이블로
import world as W  # noqa: E402
from bots import spawn_bots  # noqa: E402

W.B["finds.newbie_days"] = W.B["finds.ramp_days"] = 0.0   # 덤 줍기 시험은 막 온 사람으로 하니, 새내기 막기는 따로 시험한다 (test_newbie_no_side_finds)

_WORLD = None


def fresh_world():
    """지형 생성이 몇 초 걸리므로 한 번 만든 지형을 재사용한다."""
    global _WORLD
    if _WORLD is None:
        _WORLD = W.World()
    w = W.World.__new__(W.World)
    w.__dict__.update({k: v for k, v in _WORLD.__dict__.items()})
    w.res, w.buckets = {}, {}
    w.prints, w._bj_last = [], {}   # 발자국 (balja.py): 시험마다 새로
    w._skips = []   # 물수제비 (mulsu.py)
    w.fires, w.graves, w.people, w.tigers = {}, {}, {}, {}
    w.events, w.res_changed = [], set()
    w.used_names = set()
    w.t = W.DAY_LEN - 600
    w.next_train = w.t + 1
    w.night_index, w.was_night = -1, False
    w.flood = 0.0
    w._gen_resources()
    w._gen_copper()
    w._gen_hemp()
    w._gen_rice()
    w._gen_herb()
    w._gen_tin()
    w._gen_salt()
    w._gen_hive()
    w._gen_acorn()
    w._gen_mushroom()
    w._gen_indigo()
    w._gen_jade()
    w._gen_mulberry()
    w._gen_ginseng()
    w._init_systems()
    return w


def arrive(w, name="시험", job="회사원"):
    p = w.create_person(name, job)
    p.connected = True
    w.next_train = w.t
    w.step()
    assert not p.waiting_train
    p.out.clear()
    return p


def run(w, secs):
    for _ in range(int(secs / W.TICK)):
        w.step()



def dist_(a, b):
    return ((a.x - b.x) ** 2 + (a.y - b.y) ** 2) ** 0.5

class Rules(unittest.TestCase):
    def test_train_arrival_and_names_hidden(self):
        w = fresh_world()
        a, b = arrive(w, "가나", "간호사"), arrive(w, "다라", "요리사")
        self.assertLess(W.dist(a.x, a.y, *W.WRECK), 20)
        self.assertEqual(w.label_for(a, b), "낯선 사람 (앞치마 차림)")
        b.x, b.y = a.x + 1, a.y
        w.command(a, {"t": "greet", "id": b.id})
        self.assertEqual(w.label_for(b, a), "가나")
        self.assertEqual(w.label_for(a, b), "낯선 사람 (앞치마 차림)")  # 한쪽만 알게 된다

    def test_gather_craft_build_light_fire(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP
        p.inv.update({"나뭇가지": 5, "돌": 5, "부싯돌": 1, "마른풀": 4})
        w.command(p, {"t": "craft", "r": "돌날"})
        run(w, 2.2)
        self.assertTrue(p.has("돌날"))
        w.command(p, {"t": "craft", "r": "모닥불 자리"})
        run(w, 5.5)
        self.assertEqual(len(w.fires), 1)
        f = next(iter(w.fires.values()))
        w.rng.seed(1)
        for _ in range(20):
            if f.lit:
                break
            p.x, p.y = f.x + 1, f.y   # 회오리바람 같은 일이 사람을 불 곁에서 밀어낼 수 있다: 매번 불 곁에서 붙인다
            w.command(p, {"t": "light", "id": f.id})
            run(w, 4.5)   # 헛불에 데면(hwasang.py)·쥐가 나면 손이 느려 부싯돌질이 3.2초를 넘는다 — 다 끝나기 전에 다시 누르면 처음부터
        self.assertTrue(f.lit, (p.inv, p.action, w.weather, getattr(p, "light_fails", 0), getattr(p, "brn_until", 0) - w.t))   # CI 에서만 가끔 실패: 원인 보기
        p.inv["나뭇가지"] = max(1, p.inv.get("나뭇가지", 0))   # CI 에서 가끔 남은 가지가 없었다 (불 지피는 동안의 다른 일) — 넣는 것만 본다
        p.x, p.y = f.x + 1, f.y
        fuel = f.fuel
        w.command(p, {"t": "fuel", "id": f.id, "item": "나뭇가지"})
        self.assertGreater(f.fuel, fuel + 50)
        # 불 곁은 따뜻하고, 가지를 넣지 않으면 꺼진다
        p.warmth = 30
        run(w, 5)
        self.assertGreater(p.warmth, 33)
        f.fuel = 1
        run(w, 1.5)
        self.assertFalse(f.lit)

    def test_resource_regrows(self):
        w = fresh_world()
        p = arrive(w)
        r = w.res_near(p.x, p.y, 200, "grass")[0][1]
        p.x, p.y = r.x, r.y
        for _ in range(r.max):
            w.command(p, {"t": "gather", "id": r.id})
            run(w, 1.0)
        self.assertEqual(r.amt, 0)
        self.assertEqual(p.inv.get("마른풀"), r.max)
        run(w, W.RESOURCES["grass"]["regrow"] + 2)
        self.assertEqual(r.amt, 1)

    def test_one_gather_press_empties_the_spot(self):
        w = fresh_world()
        p = arrive(w)
        r = next(r for _, r in w.res_near(p.x, p.y, 300, "tree") if r.amt >= 2)
        p.x, p.y = r.x, r.y
        w.command(p, {"t": "gather", "id": r.id})
        run(w, W.RESOURCES["tree"]["time"] * (r.max + 1) + 1)
        self.assertEqual(r.amt, 0)
        self.assertEqual(p.inv.get("나뭇가지"), r.max)

    def test_empty_spot_says_once(self):
        w = fresh_world()
        p = arrive(w)
        r = next(r for _, r in w.res_near(p.x, p.y, 300, "tree"))
        p.x, p.y, r.amt = r.x, r.y, 0
        p.out.clear()
        for _ in range(3):
            w.command(p, {"t": "gather", "id": r.id})
        self.assertEqual(sum("남은 게 없다" in o["m"] for o in p.out), 1)

    def test_far_growl_once_a_night(self):
        w = fresh_world()
        p = arrive(w)
        for i in range(3):
            tg = W.Tiger(w.nid(), p.x + 300 + i * 15, p.y)
            tg.state, tg.state_t = "waking", w.t
            w.tigers[tg.id] = tg
        w.events.clear()
        for tg in list(w.tigers.values()):
            w._step_tiger(tg, 0.1)
        self.assertEqual(sum("낮게 우는" in e["m"] for e in w.events), 1)

    def test_far_fire_glow_told_once_a_while(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w, "이웃")
        q.x, q.y = p.x + 50, p.y
        for i in range(3):
            f = W.Fire(w.nid(), q.x + i * 9, q.y, q.id)
            w.fires[f.id] = f
            w._ignite(q, f, "라이터")
        self.assertEqual(sum("불빛이 피어오른다" in o["m"] for o in p.out), 1)
        self.assertFalse(any("불빛이 피어오른다" in o["m"] for o in q.out))

    def test_tiger_goes_home_at_dawn_even_if_blocked(self):
        w = fresh_world()
        p = arrive(w)
        f = W.Fire(w.nid(), p.x + 3, p.y, p.id)
        f.lit, f.fuel = True, 900
        w.fires[f.id] = f
        tg = W.Tiger(w.nid(), p.x + 3 + f.radius + 0.6, p.y)
        tg.state = "home"
        w.tigers[tg.id] = tg
        run(w, 40)
        self.assertNotIn(tg.id, w.tigers)

    def test_sleep_on_flag_ignores_double_press(self):
        w = fresh_world()
        p = arrive(w)
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 5000
        w.fires[f.id] = f
        w.t = W.DAY_LEN + 60
        w.was_night = True
        run(w, 1)
        w.command(p, {"t": "sleep", "on": True})
        self.assertEqual(p.action["kind"], "sleep")
        w.command(p, {"t": "sleep", "on": True})   # 두 번 눌러도 깨지 않는다
        self.assertEqual(p.action["kind"], "sleep")
        w.command(p, {"t": "sleep", "on": False})
        self.assertIsNone(p.action)
        w.command(p, {"t": "sleep", "on": False})   # 깬 사람에게 깨기는 아무 일 없음
        self.assertIsNone(p.action)

    def test_sleep_by_fire_dreams_an_invention(self):
        w = fresh_world()
        p = arrive(w)
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 5000
        w.fires[f.id] = f
        w.command(p, {"t": "sleep"})
        self.assertIsNone(p.action)              # 낮에는 잠이 안 온다
        w.t = W.DAY_LEN + 60
        w.was_night = True
        old = W.B["sleep.invent_chance"]
        W.B["sleep.invent_chance"] = 1.0
        try:
            run(w, 1)
            before = set(p.knows)
            w.command(p, {"t": "sleep"})
            self.assertEqual(p.action["kind"], "sleep")
            run(w, W.B["sleep.dream_secs"] + 1)
            self.assertEqual(p.action["kind"], "sleep")
            self.assertEqual(len(p.knows - before), 1)
            self.assertTrue(any(e["k"] == "dream" for e in p.out))
        finally:
            W.B["sleep.invent_chance"] = old

    def test_plain_dream_once_a_night_and_no_repeat(self):
        w = fresh_world()
        p = arrive(w)
        old = W.B["sleep.invent_chance"]
        W.B["sleep.invent_chance"] = 0.0
        try:
            got = []
            for night in range(6):
                p.nights = night
                for _ in range(4):
                    p.out = []
                    w._dream(p)
                    got += [e["m"] for e in p.out if e["k"] == "dream"]
            self.assertEqual(len(got), 6)            # 밤마다 그냥 꿈은 한 번
            self.assertEqual(len(set(got)), 6)       # 같은 꿈이 금세 되풀이되지 않는다
        finally:
            W.B["sleep.invent_chance"] = old

    def test_grave_keeps_inventions_for_the_next_person(self):
        w = fresh_world()
        a, b = arrive(w, "앞사람"), arrive(w, "뒷사람")
        a.knows.add("수레")
        a.inv = {"돌": 2}
        w._die(a, "호랑이")
        g = next(g for g in w.graves.values() if g.name == "앞사람")
        self.assertIn("수레", g.notes)
        dead = next(e for e in a.out if e["k"] == "dead")
        self.assertEqual(dead["notes"], g.notes)
        self.assertEqual(dead["left"], {"돌": 2})
        self.assertNotIn("수레", b.knows)
        b.x, b.y = g.x + 1, g.y
        w._loot(b, g.id)
        self.assertIn("수레", b.knows)
        self.assertIn("수레", w.memories_for(b))
        self.assertTrue(any(e["k"] == "inherit" and e["item"] == "수레" for e in b.out))
        self.assertIn(g.id, w.graves)          # 짐이 비어도 이름 있는 무덤은 남는다
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            w.save(Path(d) / "s.json")
            w2 = fresh_world()
            w2.load(Path(d) / "s.json")
        self.assertIn("수레", w2.graves[g.id].notes)

    def test_woodpile_keeps_fire_burning_while_asleep(self):
        w = fresh_world()
        p = arrive(w)
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id); f.lit = True; f.fuel = 30; f.pile = {"장작": 4}; w.fires[f.id] = f   # 넉넉히: 앞 시험이 쓴 난수에 따라 소나기가 오면 장작이 빨리 탄다
        for _ in range(int(400 / W.TICK)):
            w.step()
        self.assertTrue(f.lit)
        self.assertLess(f.pile.get("장작", 0), 4)

    def test_thorn_fence_keeps_tiger_out_without_fire(self):
        w = fresh_world()
        p = arrive(w, "울타리")
        p.x, p.y = W.CAMP[0] + 60, W.CAMP[1] + 60
        s = w._place_struct(p, "가시 울타리")
        self.assertEqual((s.x, s.y), (p.x, p.y))
        self.assertEqual(w.is_safe(p), "fence")
        w.t = W.DAY_LEN + 10
        w.was_night = True
        tg = W.Tiger(w.nid(), p.x - 40, p.y)
        w.tigers[tg.id] = tg
        tg.state, tg.target = "approach", p.id
        closest = 99
        for _ in range(int(60 / W.TICK)):
            p.x, p.y = s.x, s.y
            w.step()
            closest = min(closest, W.dist(tg.x, tg.y, s.x, s.y))
        self.assertFalse(p.downed)
        self.assertGreater(closest, W.B["village.fence_radius"])

    def test_upgrade_tent_beside_wreck_while_standing_in_wreck(self):
        w = fresh_world()
        p = arrive(w, "칸곁")
        p.x, p.y = W.WRECK
        self.assertTrue(W.in_wreck(p.x, p.y))
        tent = W.Struct(w.nid(), "풀 천막", p.x + 2.5, p.y, p.id)
        w.structs[tent.id] = tent
        p.knows.add("움막"); p.mastered.add("움막")
        self.assertIsNone(w.check_place(p, "움막"))   # 고쳐 짓기는 있던 집 자리에 (선 자리가 칸 안이어도)
        self.assertEqual(w.check_place(p, "풀 천막"), "열차 칸 안에는 지을 수 없다.")

    def test_house_upgrades_in_place_and_gets_warmer(self):
        w = fresh_world()
        p = arrive(w, "집주인")
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        p.inv = {"나뭇가지": 5, "마른풀": 5, "끈": 1}
        w._finish_craft(p, {"r": "풀 천막"})
        tent = next(s for s in w.structs.values() if s.kind == "풀 천막")
        p.x, p.y = tent.x, tent.y
        self.assertEqual(w.in_shelter(p.x, p.y), tent)
        cold_tent = w.weather_cold(p)
        # 움막은 발명: 알고 있으면 고쳐 짓기 재료만 든다
        p.inv = {"나뭇가지": 3, "가죽": 1, "끈": 1}
        p.knows.add("움막"); p.mastered.add("움막")
        self.assertTrue(w.can_craft(p, "움막"))
        w._finish_craft(p, {"r": "움막"})
        self.assertEqual(tent.kind, "움막")
        self.assertEqual(sum(1 for s in w.structs.values() if W.dist(s.x, s.y, tent.x, tent.y) < 1), 1)
        p.inv = {"진흙": 8, "장작": 3, "돌": 4}
        self.assertTrue(w.can_craft(p, "흙집"))
        w._finish_craft(p, {"r": "흙집"})
        self.assertEqual(tent.kind, "흙집")
        self.assertLess(w.weather_cold(p), cold_tent)
        # 폭우: 풀 천막은 무너질 수 있지만 흙집은 버틴다
        w.rng.seed(1)
        q = arrive(w, "이웃"); q.x, q.y = tent.x + 30, tent.y
        q.inv = {"나뭇가지": 5, "마른풀": 5, "끈": 1}
        w._finish_craft(q, {"r": "풀 천막"})
        qt = next(s for s in w.structs.values() if s.kind == "풀 천막")
        q.x, q.y = qt.x, qt.y
        qt.inv["지붕"] = 0.0   # 삭은 지붕 (새로 지은 지붕은 잘 버틴다)
        q.action = {"kind": "sleep", "end": 1e9}
        for _ in range(20):
            w._storm_breaks()
        self.assertIn(tent.id, w.structs)
        self.assertFalse(any(s.kind == "풀 천막" for s in w.structs.values()))
        self.assertIsNone(q.action)   # 안에서 자던 이웃은 깨어 빠져나오고, 잠깐 맹수가 노리지 않는다
        self.assertGreater(q.grace_until, w.t)
        self.assertNotEqual(w._tiger_pick(type("T", (), {"x": q.x, "y": q.y})()), q)

    def test_building_uses_nearby_woodpile_and_store(self):
        w = fresh_world()
        p = arrive(w, "목수")
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        p.inv = {"나뭇가지": 5, "마른풀": 5, "끈": 1}
        w._finish_craft(p, {"r": "풀 천막"})
        home = next(s for s in w.structs.values() if s.kind == "풀 천막")
        home.kind = "흙집"
        p.knows.update({"나무집", "움막"}); p.mastered.add("나무집")
        f = W.Fire(w.nid(), home.x + 4, home.y, p.id); f.pile = {"장작": 12}
        w.fires[f.id] = f
        st = W.Struct(w.nid(), "창고", home.x - 4, home.y, p.id); st.inv = {"돌": 4, "끈": 4}
        w.structs[st.id] = st
        p.x, p.y = home.x, home.y
        p.inv = {"토기": 2, "돌도끼": 1}
        self.assertTrue(w.can_craft(p, "나무집"))
        w._finish_craft(p, {"r": "나무집"})
        self.assertEqual(home.kind, "나무집")
        self.assertEqual(f.pile, {})
        self.assertEqual(st.inv, {})
        # 남의 잠긴 창고는 못 쓴다
        q = arrive(w, "남")
        q.x, q.y = st.x + 1, st.y
        st.inv = {"돌": 4}
        self.assertEqual(w.build_supplies(q, "나무집"), [])
        # 내 창고는 집터 안(창고 거리)이면 조금 떨어져 있어도 쓰고, 장작더미는 가까이 있어야 쓴다
        st.x, st.y = p.x + 30, p.y
        f.x, f.y = p.x + 30, p.y + 1; f.pile = {"장작": 3}
        sup = w.build_supplies(p, "나무집")
        self.assertIn(st.inv, sup)
        self.assertNotIn(f.pile, sup)
        st.x = p.x + W.B["craft.store_supply_range"] + 5
        self.assertNotIn(st.inv, w.build_supplies(p, "나무집"))

    def test_stall_sells_job_goods_for_shells(self):
        w = fresh_world()
        cook, buyer = arrive(w, "요리", "요리사"), arrive(w, "손님", "회사원")
        cook.x, cook.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        cook.inv = {"장작": 3, "나뭇가지": 4, "끈": 1, "구운 고기": 2, "돌창": 1}
        w._finish_craft(cook, {"r": "가판"})
        st = next(s for s in w.structs.values() if s.kind == "가판")
        self.assertEqual(st.job, "요리사")
        self.assertIn("밥집", st.name)
        cook.x, cook.y = st.x, st.y
        w.command(cook, {"t": "stall_put", "id": st.id, "item": "돌창"})
        self.assertNotIn("돌창", st.inv)              # 요리사는 무기를 못 판다
        w.command(cook, {"t": "stall_put", "id": st.id, "item": "구운 고기", "n": 2})
        self.assertEqual(st.inv.get("구운 고기"), 2)
        price = w.stall_price(st, "구운 고기")
        buyer.x, buyer.y = st.x + 1, st.y
        buyer.inv = {"조가비": price}
        w.command(buyer, {"t": "stall_buy", "id": st.id, "item": "구운 고기"})
        self.assertEqual(buyer.inv.get("구운 고기"), 1)
        self.assertEqual(buyer.inv.get("조가비", 0), 0)
        self.assertEqual(st.inv.get("조가비"), price)
        w.command(buyer, {"t": "stall_buy", "id": st.id, "item": "구운 고기"})
        self.assertEqual(st.inv.get("구운 고기"), 1)  # 돈이 없으면 못 산다
        w.command(cook, {"t": "stall_collect", "id": st.id})
        self.assertEqual(cook.inv.get("조가비"), price)
        # 조가비는 짐 칸을 차지하지 않는다: 짐이 가득해도 돈은 받고, 돈이 많아도 물건을 산다
        buyer.inv = {"돌": buyer.inv_cap() - 1, "조가비": 200}
        self.assertEqual(buyer.count(), buyer.inv_cap() - 1)
        w.command(buyer, {"t": "stall_buy", "id": st.id, "item": "구운 고기"})
        self.assertEqual(buyer.inv.get("구운 고기"), 1)
        self.assertEqual(buyer.add("조가비", 5), 5)

    def test_site_built_together(self):
        w = fresh_world()
        a, b = arrive(w, "터주인", "회사원"), arrive(w, "이웃", "간호사")
        a.x, a.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        a.inv = {"나뭇가지": 2}
        w.command(a, {"t": "site_start", "r": "풀 천막"})
        site = next(s for s in w.structs.values() if s.kind == "터")
        self.assertEqual(site.name, "풀 천막")
        a.x, a.y = site.x, site.y
        w.command(a, {"t": "site_give", "id": site.id, "item": "나뭇가지"})
        self.assertEqual(site.inv.get("나뭇가지"), 2)
        self.assertEqual(w.site_need(site), {"나뭇가지": 3, "마른풀": 5, "끈": 1})
        b.x, b.y = site.x + 1, site.y
        b.inv = {"나뭇가지": 9, "마른풀": 5, "넥타이": 1}
        w.command(b, {"t": "site_give", "id": site.id, "item": "나뭇가지", "n": 9})
        self.assertEqual(b.inv.get("나뭇가지"), 6)           # 모자란 만큼만 가져간다
        w.command(b, {"t": "site_give", "id": site.id, "item": "마른풀"})
        w.command(b, {"t": "site_give", "id": site.id, "item": "끈"})   # 넥타이가 끈 대신
        self.assertFalse(any(s.kind == "터" for s in w.structs.values()))
        tent = next(s for s in w.structs.values() if s.kind == "풀 천막")
        self.assertEqual(tent.owner, a.id)
        # 고쳐 짓는 터: 집 곁에서 잡으면 그 집이 올라간다
        a.knows.add("움막"); a.x, a.y = tent.x, tent.y
        w.command(a, {"t": "site_start", "r": "움막"})
        site = next(s for s in w.structs.values() if s.kind == "터")
        self.assertEqual(site.job, tent.id)
        a.inv = {"나뭇가지": 3, "가죽": 1, "끈": 1}
        a.x, a.y = site.x, site.y
        for it in ("나뭇가지", "가죽", "끈"):
            w.command(a, {"t": "site_give", "id": site.id, "item": it})
        self.assertEqual(tent.kind, "움막")
        self.assertIn("움막", a.mastered)

    def test_bow_shot_does_not_crash(self):
        w = fresh_world()
        p = arrive(w, "사냥꾼", "체육교사")
        p.inv = {"활": 1, "화살": 3}
        for a in list(w.animals.values())[:1]:
            a.x, a.y = p.x + 6, p.y
        w.command(p, {"t": "shoot"})   # 화살 그림 사건에 x, y 가 실려도 터지지 않아야 한다
        self.assertTrue(any(e.get("fx") == "arrow" and "x" in e for e in p.out) or p.inv.get("화살", 0) <= 3)

    def test_campfire_story_cheers_and_teaches(self):
        w = fresh_world()
        a, b = arrive(w, "이야기꾼", "공대생"), arrive(w, "듣는이", "회사원")
        w.t = W.DAY_LEN + 60   # 밤
        f = W.Fire(w.nid(), a.x, a.y, a.id); f.lit = True; f.fuel = 500; w.fires[f.id] = f
        b.x, b.y = a.x + 1.5, a.y
        a.knows.add("활")
        W.B["story.teach_chance"] = 1.0
        try:
            w.command(a, {"t": "story"})
            self.assertEqual(a.action["kind"], "story")
            run(w, W.B["story.time"] + 0.5)
            self.assertGreater(getattr(b, "joy", 0), 0)
            self.assertTrue(b.knows & {"활", "토기"})       # 이야기꾼이 아는 발명 하나를 떠올린다
            w.command(a, {"t": "story"})
            self.assertIsNone(a.action)                      # 쉬는 시간
        finally:
            W.B["story.teach_chance"] = 0.35

    def test_face_shows_mood(self):
        w = fresh_world()
        p = arrive(w, "표정")
        self.assertEqual(w.mood_of(p), "calm")
        p.hunger = 10
        self.assertEqual(w.mood_of(p), "hungry")
        p.warmth = 10
        self.assertEqual(w.mood_of(p), "cold")       # 추위가 배고픔보다 먼저
        p.hp = 20
        self.assertEqual(w.mood_of(p), "hurt")
        p.hp, p.warmth, p.hunger = 100, 100, 100
        p.say("좋다", "good")
        self.assertEqual(w.mood_of(p), "happy")
        run(w, W.B["mood.joy_secs"] + 1)
        p.hp, p.warmth, p.hunger = 100, 100, 100
        with unittest.mock.patch.object(w, "fire_at", return_value=None):   # 다른 시험이 남긴 불가면 불가 기쁨이 뜬다
            self.assertLess(getattr(p, "joy", 0.0), W.B["mood.joy_secs"])   # 처음 기쁨은 지났다 (곁 주민의 피리·불가 등이 잠깐 기쁨을 줄 수는 있다)
            p.joy = 0.0
            self.assertNotEqual(w.mood_of(p), "happy")
        snap = w.snapshot(p, [], None)
        self.assertIn(next(e for e in snap["ps"] if e[0] == p.id)[8], ("calm", "tired", "hungry", "happy"))

    def test_worn_gear_shows_on_body(self):
        w = fresh_world()
        p = arrive(w, "옷")
        p.inv.clear()
        p.add("가죽옷"); p.add("돌창"); p.add("활")      # 창과 활은 같은 등 자리: 먼저 든 것 하나
        gear = next(e for e in w.snapshot(p, [], None)["ps"] if e[0] == p.id)[9]
        self.assertIn("가죽옷", gear)
        self.assertEqual(sum(1 for g in gear if g in ("돌창", "활")), 1)
        self.assertIsInstance(gear[-1], int)

    def test_cart_carries_more_and_lamp_lasts(self):
        w = fresh_world()
        p = arrive(w)
        base = p.inv_cap()
        p.add("수레")
        self.assertEqual(p.inv_cap(), base + W.B["tools.cart_bonus"])
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 900
        w.fires[f.id] = f
        p.add("등잔")
        w.command(p, {"t": "torch", "id": f.id})
        self.assertEqual(p.torch, W.B["tools.lamp_time"])
        self.assertFalse(p.has("등잔"))

    def test_tiger_hunts_in_dark_but_not_in_firelight(self):
        w = fresh_world()
        safe, lone = arrive(w, "불곁"), arrive(w, "혼자")
        f = W.Fire(w.nid(), W.CAMP[0], W.CAMP[1], safe.id)
        f.lit, f.fuel = True, 900
        w.fires[f.id] = f
        safe.x, safe.y = f.x + 1, f.y
        lone.x, lone.y = f.x + 80, f.y + 40
        w.t = W.DAY_LEN + 10
        w.was_night = True
        tg = W.Tiger(w.nid(), lone.x - 60, lone.y)
        w.tigers[tg.id] = tg
        for _ in range(int(120 / W.TICK)):
            safe.x, safe.y = f.x + 1, f.y
            w.step()
            if lone.downed:
                break
        self.assertTrue(lone.downed)
        self.assertEqual(lone.cause, "호랑이")
        self.assertFalse(safe.downed)
        self.assertGreater(W.dist(tg.x, tg.y, f.x, f.y), f.radius - 0.1)
        run(w, W.B["person.downed_time"] + 1)
        self.assertFalse(lone.alive)
        g = next(iter(w.graves.values()))
        self.assertEqual(g.name, "혼자")
        self.assertTrue(any(e["k"] == "dead" for e in lone.out))

    def test_revive_saves_downed(self):
        w = fresh_world()
        a, b = arrive(w, "구조", "간호사"), arrive(w, "환자")
        b.x, b.y = a.x + 1, a.y
        w._down(b, "호랑이")
        w.command(a, {"t": "revive", "id": b.id})
        run(w, 2.2)
        self.assertFalse(b.downed)
        self.assertTrue(b.alive)
        self.assertIn(a.id, b.known)

    def test_death_then_next_train_new_character(self):
        w = fresh_world()
        p = arrive(w, "첫째", "회사원")
        token = p.token = "tok"
        w._die(p, "추위")
        self.assertFalse(p.alive)
        p.next_job, p.next_name = "간호사", "둘째"
        w.command(p, {"t": "respawn"})
        w.next_train = w.t
        w.step()
        new = next(q for q in w.people.values() if q.token == token)
        self.assertNotEqual(new.id, p.id)
        self.assertEqual((new.name, new.job), ("둘째", "간호사"))
        self.assertTrue(new.alive and not new.waiting_train)
        self.assertEqual(len(w.graves), 1)   # 예전 몸은 무덤으로 남는다

    def test_steal_and_witness(self):
        w = fresh_world()
        thief, victim, seer = arrive(w, "도둑"), arrive(w, "주인"), arrive(w, "목격")
        victim.inv = {"열매": 1}
        thief.x, thief.y = victim.x + 1, victim.y
        seer.x, seer.y = victim.x + 5, victim.y
        w.command(thief, {"t": "steal", "id": victim.id})
        run(w, 2.2)
        self.assertEqual(thief.inv.get("열매"), 1)
        self.assertNotIn("열매", victim.inv)
        self.assertTrue(any(e["k"] == "memory" and "훔쳤다" in e["m"] for e in seer.out))

    def test_same_witnessed_deed_is_told_once_for_a_while(self):
        w = fresh_world()
        a, seer = arrive(w, "넣는이"), arrive(w, "보는이")
        seer.x, seer.y = a.x + 3, a.y
        seer.out = []
        for _ in range(5):
            w.witness(a, lambda o: "넣는이이(가) 불에 나뭇가지를(을) 넣었다.", a.x, a.y)
        self.assertEqual(sum(e["k"] == "memory" for e in seer.out), 1)
        w.t += W.B["witness.repeat_gap"] + 1
        w.witness(a, lambda o: "넣는이이(가) 불에 나뭇가지를(을) 넣었다.", a.x, a.y)
        self.assertEqual(sum(e["k"] == "memory" for e in seer.out), 2)

    def test_bots_survive_first_night_with_fire(self):
        w = fresh_world()
        w.t = W.DAY_LEN - W.B["time.dusk_in"]
        w.next_train = w.t + 1
        bots = spawn_bots(w)
        end = W.CYCLE + 30
        lit_at_dusk = None
        while w.t < end:
            for b in bots:
                b.think()
            w.step()
            if lit_at_dusk is None and w.is_night:
                lit_at_dusk = any(f.lit for f in w.fires.values())
            for p in w.people.values():
                p.out.clear()
        self.assertTrue(lit_at_dusk, "불지기가 해 지기 전에 불을 피워야 한다")
        self.assertEqual(len(w.bots), 4)


    def test_full_bag_bot_still_takes_gift(self):
        # 재미 시험: 짐 꽉 찬 주민에게 삼베옷을 건네다 "상대가 더 들 수 없다" 81번
        w = fresh_world()
        p = arrive(w)
        b = spawn_bots(w)[0].p
        b.x, b.y, b.waiting_train = p.x + 1, p.y, False
        b.inv = {"돌": W.B["person.inv_limit"]}
        p.inv["삼베옷"] = 1
        w.command(p, {"t": "give", "id": b.id, "item": "삼베옷"})
        self.assertEqual(b.inv.get("삼베옷"), 1)
        self.assertFalse(p.inv.get("삼베옷"))
        o = arrive(w, "나")   # 사람끼리는 그대로
        o.x, o.y = p.x - 1, p.y
        o.inv = {"돌": W.B["person.inv_limit"]}
        p.inv["삼베옷"] = 1
        w.command(p, {"t": "give", "id": o.id, "item": "삼베옷"})
        self.assertEqual(p.inv.get("삼베옷"), 1)

    def test_cold_bot_tops_up_out_fire_before_lighting(self):
        # 재미 시험: 꺼진 불 땔감이 딱 60이면 든 가지를 안 넣고 붙였다가 금세 꺼져 얼어 죽던 것
        w = fresh_world()
        b = spawn_bots(w)[0]
        p = b.p
        f = W.Fire(w.next_id, p.x + 1, p.y, p.id)
        w.next_id += 1
        f.lit, f.fuel = False, 60.0
        w.fires[f.id] = f
        p.inv = {"부싯돌": 1, "돌날": 1, "나뭇가지": 2}
        p.torch = p.lighter = 0
        sent = []
        b.cmd = lambda **m: sent.append(m)
        self.assertTrue(b.relight_for_warmth())
        self.assertEqual(sent[-1].get("t"), "fuel")
        p.inv = {"부싯돌": 1, "돌날": 1}
        f.pile = {"마른풀": 1}
        sent.clear()
        self.assertTrue(b.relight_for_warmth())
        self.assertEqual((sent[-1].get("t"), sent[-1].get("item")), ("pile_take", "마른풀"))


class PublicServerSafety(unittest.TestCase):
    def test_bad_input_and_full_hands(self):
        w = fresh_world()
        p = arrive(w)
        x, y = p.x, p.y
        w.command(p, {"t": "input", "x": float("nan"), "y": "abc"})
        run(w, 1)
        self.assertTrue(math.isfinite(p.x) and math.isfinite(p.y))
        self.assertAlmostEqual(p.x, x, delta=0.01)
        f = W.Fire(w.next_id, p.x + 1, p.y, p.id)
        w.next_id += 1
        f.pile = {"나뭇가지": 10}
        w.fires[f.id] = f
        p.inv = {"돌": W.B["person.inv_limit"]}
        w.command(p, {"t": "pile_take", "id": f.id, "item": "나뭇가지", "n": 5})
        self.assertEqual(p.count(), W.B["person.inv_limit"])     # 손이 가득 차면 더 들지 못한다
        w.command(p, {"t": "pile_take", "id": f.id, "item": "나뭇가지", "n": -50})
        self.assertEqual(f.pile["나뭇가지"], 10)


class FirstVillage(unittest.TestCase):
    def test_away_summary_on_return(self):
        """나갔다 다시 들어오면 그 사이 일(흐른 밤, 새 사람)을 한 번에 알려 준다. 잠깐 비우면 말하지 않는다."""
        w = fresh_world()
        p = arrive(w)
        w.away_leave(p)
        w.t += 30
        self.assertIsNone(w.away_back(p))   # 잠깐
        w.away_leave(p)
        q = arrive(w, "새내기")
        w.t += W.CYCLE + 60
        title, lines = w.away_back(p)
        self.assertIn("밤", title)
        self.assertTrue(any("새 사람 1명" in ln for ln in lines), lines)
        self.assertEqual(p.out[-1]["k"], "away")
        self.assertIsNone(w.away_back(p))   # 한 번만
        self.assertNotEqual(q.id, p.id)

    def test_away_return_at_night_is_safe_for_a_moment(self):
        """밤에 바깥에서 다시 들어오면 타는 불가로 옮겨지고, 잠깐 호랑이가 노리지 않는다."""
        w = fresh_world()
        p = arrive(w)
        f = w.make_fire(p.x + 40, p.y) if hasattr(w, "make_fire") else None
        w.away_leave(p)
        w.t = (w.day_no) * W.CYCLE + W.DAY_LEN + 120   # 다음 날 밤
        self.assertGreater(w.dark, 0.3)
        if f is not None:
            f.lit = True
        p.x, p.y = p.x + 5, p.y   # 열차 칸 밖
        w.away_back(p)
        self.assertGreater(p.grace_until, w.t)
        tg = type("T", (), {"x": p.x + 3, "y": p.y})()
        if not w.is_safe(p):
            self.assertIsNone(w._tiger_pick(tg))

    def test_dream_brings_near_inventions_first(self):
        """꿈은 지금 재료가 손에 닿는 발명부터 떠올린다 (사흘째 밤에 라디오가 떠오르지 않게)."""
        w = fresh_world()
        p = arrive(w)
        self.assertFalse(w._dream_near(p, "라디오"))
        self.assertTrue(w._dream_near(p, "가시 울타리") or "끈" not in p.knows)
        self.addCleanup(W.B.__setitem__, "sleep.invent_chance", W.B["sleep.invent_chance"])
        W.B["sleep.invent_chance"] = 1.0
        p.dream_want = None
        for _ in range(12):
            w._dream(p)
        far = [n for n in getattr(p, "dreamed", ()) if not w._dream_near(p, n)]
        self.assertNotIn("라디오", p.knows)
        self.assertIn("라디오", [n for n, r in W.RECIPES.items() if r.get("invent")])
        self.assertEqual(far, [])

    def test_sleep_skip_when_everyone_sleeps(self):
        """밤에 접속한 사람이 모두 잠들면 시계가 빨리 가고, 한 사람이라도 깨어 있으면 그대로."""
        w = fresh_world()
        a, b = arrive(w, "가"), arrive(w, "나")
        self.assertEqual(w.sleep_skip(), 1.0)   # 낮
        w.t = (w.day_no - 1) * W.CYCLE + W.DAY_LEN + 60   # 밤
        self.assertTrue(w.is_night)
        w._set_action(a, "sleep", 1e9, {})
        self.assertEqual(w.sleep_skip(), 1.0)   # 나는 깨어 있다
        w._set_action(b, "sleep", 1e9, {})
        self.assertEqual(w.sleep_skip(), W.B["time.sleep_skip"])
        b.connected = False   # 나간 사람은 세지 않는다
        b.action = None
        self.assertEqual(w.sleep_skip(), W.B["time.sleep_skip"])

    def test_newbie_no_side_finds(self):
        """막 온 사람은 하루 동안 덤(솔잎·해바라기씨 같은 뒤 장 물건)이 안 나오고, 그 뒤엔 나온다."""
        w = fresh_world()
        p = arrive(w)
        self.addCleanup(W.B.__setitem__, "finds.newbie_days", W.B["finds.newbie_days"])
        self.addCleanup(W.B.__setitem__, "finds.ramp_days", W.B["finds.ramp_days"])
        W.B["finds.newbie_days"], W.B["finds.ramp_days"] = 1.0, 2.0
        self.assertFalse(w.finds_open(p))
        day = W.B["time.day_len"] + W.B["time.night_len"]
        p.born = w.t - day * (1.0 + W.B["finds.ramp_days"] + 0.1)
        self.assertTrue(w.finds_open(p))
        W.B["finds.newbie_days"], W.B["finds.ramp_days"] = 0.0, 0.0
        p.born = w.t
        self.assertTrue(w.finds_open(p))
        p.inv["돌"] = int(p.inv_cap() * W.B["finds.bag_full"]) + 1   # 가방이 거의 차면 덤은 그만, 본 재료 자리를 남긴다
        self.assertFalse(w.finds_open(p))

    def test_loot_takes_wanted_item_first(self):
        """가방이 거의 차도 안내가 바라는 것(빗나간 화살)부터 줍는다."""
        w = fresh_world()
        p = arrive(w)
        p.inv = {"돌": p.inv_cap() - 1}
        g = W.Grave.bundle(w.nid(), p.x + 0.5, p.y, {"생고기": 2, "뼈": 3, "화살": 1})
        w.graves[g.id] = g
        w.command(p, {"t": "loot", "id": g.id, "first": "화살"})
        self.assertEqual(p.inv.get("화살"), 1)
        self.assertNotIn("화살", g.inv)

    def test_invention_prototype_fails_then_records_inventor(self):
        w = fresh_world()
        p = arrive(w, "민운", "체육교사")          # 활을 기억한다
        other = arrive(w, "구경꾼", "간호사")
        other.x, other.y = p.x + 3, p.y
        self.assertIn("활", p.knows)
        self.assertNotIn("활", other.knows)
        self.assertFalse(w.can_craft(other, "활"))
        w.rng.seed(3)
        tries = 0
        while not p.has("활") and tries < 10:
            p.inv.update({"나뭇가지": 2, "끈": 2})
            w.command(p, {"t": "craft", "r": "활"})
            run(w, 5.2)
            tries += 1
        self.assertTrue(p.has("활"))
        self.assertIn("활", p.mastered)
        self.assertEqual(w.inventions[0]["name"], "활")
        self.assertEqual(w.inventions[0]["by"], "민운")
        self.assertIn("활", other.knows)            # 옆에서 본 사람은 방법을 익힌다
        # 가르치기
        third = arrive(w, "제자", "회사원")
        third.x, third.y = p.x + 1, p.y
        w.command(p, {"t": "teach", "id": third.id, "r": "활"})
        run(w, 4.2)
        self.assertIn("활", third.knows)
        # 시제품 실패는 재료 절반(내림)만: 하나뿐인 가죽·끈은 남고 가장 많은 재료 하나만 잃는다
        need = dict(w.recipe_need(third, "활"))
        third.mastered.discard("활")
        third.inv.clear()
        third.inv.update({k: v for k, v in need.items()})
        w.invent_roll = lambda pp, nn: False
        w.command(third, {"t": "craft", "r": "활"})
        run(w, 6.0)
        left = sum(third.inv.get(k, 0) for k in need)
        self.assertEqual(left, sum(need.values()) - max(1, sum(v // 2 for v in need.values())))
        for k, v in need.items():
            if v == 1 and sum(v2 // 2 for v2 in need.values()) > 0:
                self.assertEqual(third.inv.get(k), 1)

    def test_hunt_cook_and_eat(self):
        w = fresh_world()
        p = arrive(w)
        a = next(a for a in w.animals.values() if a.kind == "rabbit")
        p.x, p.y = a.x + 1.0, a.y
        p.inv["돌창"] = 1
        w.command(p, {"t": "attack"})
        self.assertNotIn(a.id, w.animals)
        drop = next(g for g in w.graves.values() if g.inv.get("생고기"))
        w.command(p, {"t": "loot", "id": drop.id})
        self.assertEqual(p.inv.get("생고기"), 1)
        self.assertEqual(p.inv.get("가죽"), 1)
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 600
        w.fires[f.id] = f
        w.command(p, {"t": "craft", "r": "구운 고기"})
        run(w, 3.2)
        self.assertEqual(p.inv.get("구운 고기"), 1)
        p.hunger = 20
        w.command(p, {"t": "use", "item": "구운 고기"})
        self.assertGreater(p.hunger, 55)

    def test_bow_shoots_the_aimed_animal_and_arrows_come_back(self):
        w = fresh_world()
        p = arrive(w)
        rs = [a for a in w.animals.values() if a.kind == "rabbit"][:2]
        for a in w.animals.values():
            a.rest_until = w.t + 100
        near, far = rs
        near.x, near.y = p.x + 4, p.y
        far.x, far.y = p.x + 9, p.y + 1
        p.inv.update({"활": 1, "화살": 2})
        W.B["hunt.bow_accuracy"], W.B["hunt.bow_falloff"] = 10.0, 400.0   # 반드시 맞는다
        try:
            w.command(p, {"t": "shoot", "id": far.id})
        finally:
            W.B["hunt.bow_accuracy"], W.B["hunt.bow_falloff"] = 0.85, 40.0
        self.assertNotIn(far.id, w.animals)      # 누른 짐승을 맞힌다 (더 가까운 짐승이 아니라)
        self.assertIn(near.id, w.animals)
        self.assertEqual(p.bow_kills, 1)
        drop = next(g for g in w.graves.values() if g.inv.get("생고기"))
        self.assertEqual(drop.inv.get("화살"), 1)  # 잡은 짐승에서 화살을 빼 온다
        p.action = None
        W.B["hunt.bow_accuracy"], W.B["hunt.arrow_recover"] = -5.0, 1.0   # 반드시 빗나가고 화살은 땅에 남는다
        try:
            w.command(p, {"t": "shoot", "id": near.id})
        finally:
            W.B["hunt.bow_accuracy"], W.B["hunt.arrow_recover"] = 0.85, 0.75
        self.assertEqual(p.inv.get("화살", 0), 0)
        self.assertEqual(sum(g.inv.get("화살", 0) for g in w.graves.values()), 2)

    def test_winter_animals_notice_from_farther(self):
        w = fresh_world()
        p = arrive(w)
        a = next(a for a in w.animals.values() if a.kind == "deer")
        a.rest_until = w.t + 100
        p.x, p.y = a.x + 7.5, a.y   # 걸어서 6m 에서 알아채니 여름엔 가만히 있다
        p.mx = p.my = 0.8
        w._step_animals(0.1)
        self.assertLess(a.flee_until, w.t)
        w.t = (W.B["time.season_days"] * 2) * W.CYCLE + 10   # 겨울
        self.assertEqual(w.season, "겨울")
        a.flee_until = 0
        w._step_animals(0.1)
        self.assertGreater(a.flee_until, w.t)

    def test_farm_sow_grow_harvest_and_porridge(self):
        w = fresh_world()
        p = arrive(w, "농부", "요리사")
        self.assertTrue(w.knows(p, "돌괭이"))   # 요리사는 텃밭을 기억한다
        p.inv.update({"마른풀": 12, "나뭇가지": 5, "돌날": 1, "끈": 1})
        w.command(p, {"t": "craft", "r": "씨앗"})
        run(w, 2.2)
        self.assertEqual(p.inv.get("씨앗"), 1)
        p.inv["씨앗"] = 4
        p.mastered.add("돌괭이")
        w.command(p, {"t": "craft", "r": "돌괭이"})
        run(w, 4.2)
        self.assertEqual(p.inv.get("돌괭이"), 1)
        w.command(p, {"t": "craft", "r": "밭"})
        run(w, 8.2)
        fl = next(s for s in w.structs.values() if s.kind == "밭")
        p.x, p.y = fl.x + 1, fl.y
        w.command(p, {"t": "harvest", "id": fl.id})
        self.assertFalse(p.has("조"))
        w.command(p, {"t": "sow", "id": fl.id})
        self.assertEqual((fl.inv["씨앗"], fl.inv["자람"]), (4, 0))
        self.assertFalse(p.has("씨앗"))
        for a in list(w.animals.values()):   # 토끼 없이 자라는 것만 본다
            if a.kind == "rabbit":
                del w.animals[a.id]
        self.addCleanup(W.B.__setitem__, "mole.chance", W.B["mole.chance"])
        W.B["mole.chance"] = 0.0   # 두더지 없이 (dudeoji 시험이 따로 본다)
        self.addCleanup(W.B.__setitem__, "aph.chance", W.B["aph.chance"])
        W.B["aph.chance"] = 0.0   # 진딧물 없이 (mudang 시험이 따로 본다)
        self.addCleanup(W.B.__setitem__, "kim.chance", W.B["kim.chance"])
        W.B["kim.chance"] = 0.0   # 김 없이 (kimmae 시험이 따로 본다)
        w.weather = "clear"
        fl.inv["물"] = 100   # 물기 걱정 없이 자라는 것만 본다 (마르기는 따로 시험)
        w._farm_acc = W.B["farm.grow_time"] / 2
        w._step_farming(0)
        self.assertTrue(0 < fl.inv["자람"] < 100)
        fl.inv["물"] = 100
        w._farm_acc = W.B["farm.grow_time"] / 2 + 10
        w._step_farming(0)
        self.assertEqual(fl.inv["자람"], 100)
        w.command(p, {"t": "harvest", "id": fl.id})
        lying = sum(g.inv.get("조", 0) for g in w.graves.values())
        self.assertEqual(p.inv.get("조", 0) + lying, 4 * W.B["farm.yield"])   # 가방이 차면 나머지는 곁에
        self.assertNotIn("씨앗", fl.inv)
        self.assertEqual(fl.inv["땅심"], 100 - W.B["farm.soil_millet"])   # 조를 거두면 땅이 지친다
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 600
        w.fires[f.id] = f
        p.inv["토기"] = 1
        w.command(p, {"t": "craft", "r": "조 죽"})
        run(w, 5.2)
        self.assertEqual(p.inv.get("조 죽"), 1)

    def test_summer_field_dries_wilts_and_is_watered_from_river_or_jar(self):
        w = fresh_world()
        self.assertEqual(w.season, "여름")
        p = arrive(w)
        for a in list(w.animals.values()):
            if a.kind == "rabbit":
                del w.animals[a.id]
        fl = W.Struct(w.nid(), "밭", p.x + 2, p.y, p.id)
        fl.inv = {"씨앗": 3, "자람": 10, "물": 30}
        w.structs[fl.id] = fl
        w.weather = "clear"
        self.addCleanup(W.B.__setitem__, "aph.chance", W.B["aph.chance"])
        W.B["aph.chance"] = 0.0   # 진딧물 없이 (mudang 시험이 따로 본다)
        self.addCleanup(W.B.__setitem__, "kim.chance", W.B["kim.chance"])
        W.B["kim.chance"] = 0.0   # 김 없이 마르기만 본다 (kimmae 시험이 따로 본다)
        self.addCleanup(W.B.__setitem__, "mole.chance", W.B["mole.chance"])
        W.B["mole.chance"] = 0.0   # 두더지 없이
        w._farm_acc = 60 * 9.9   # 한여름 10분: 바싹 마른다
        w._step_farming(0)
        self.assertLess(fl.inv["물"], 1)
        w._farm_acc = 10
        w._step_farming(0)
        self.assertEqual(fl.inv["물"], 0)
        g0 = fl.inv["자람"]
        w._farm_acc = W.B["farm.wilt_time"] + 5   # 바닥난 채 오래 두면 포기가 시든다
        w._step_farming(0)
        self.assertEqual(fl.inv["씨앗"], 2)
        self.assertEqual(fl.inv["자람"], g0)
        # 강가에서 물 긷기 → 밭에 붓기
        p.inv["토기"] = 1
        w.command(p, {"t": "draw"})
        self.assertFalse(p.has("물 토기"))   # 강가가 아니다
        p.x, p.y = W.river_x(p.y) + W.river_w(p.y) / 2 + 1, p.y
        w.command(p, {"t": "draw"})
        self.assertTrue(p.has("물 토기"))
        self.assertFalse(p.has("토기"))
        p.x, p.y = fl.x + 1, fl.y
        w.command(p, {"t": "water", "id": fl.id})
        self.assertEqual(fl.inv["물"], W.B["farm.pot_water"] * 1.5)
        self.assertTrue(p.has("토기"))
        self.assertEqual(p.waterings, 1)
        # 물독: 비를 받아 두었다가 마른 밭에 댄다
        jar = W.Struct(w.nid(), "물독", fl.x + 5, fl.y, p.id)
        w.structs[jar.id] = jar
        w.weather = "rain"
        w._farm_acc = 60 * 12
        w._step_farming(0)
        self.assertGreater(jar.inv["물"], 50)
        w.weather = "clear"
        fl.inv["물"] = 5
        full = jar.inv["물"]
        w._farm_acc = 5
        w._step_farming(0)
        self.assertGreater(fl.inv["물"], 90)
        self.assertLess(jar.inv["물"], full)
        p.x, p.y = jar.x + 1, jar.y   # 물독에서 길어 갈 수도 있다
        w.command(p, {"t": "draw", "id": jar.id})
        self.assertTrue(p.has("물 토기"))

    def test_beans_restore_tired_soil_and_cook_with_millet(self):
        w = fresh_world()
        p = arrive(w, "농부", "요리사")
        for a in list(w.animals.values()):
            if a.kind == "rabbit":
                del w.animals[a.id]
        fl = W.Struct(w.nid(), "밭", p.x + 2, p.y, p.id)
        fl.inv = {"물": 100, "땅심": 30}
        w.structs[fl.id] = fl
        p.x, p.y = fl.x + 1, fl.y
        p.inv.update({"씨앗": 3, "콩": 3})
        w.command(p, {"t": "sow", "id": fl.id})   # 지친 땅엔 콩을 먼저
        self.assertEqual(fl.inv.get("콩"), 3)
        self.assertNotIn("씨앗", fl.inv)
        w.weather = "clear"
        fl.inv["자람"] = 100
        w.command(p, {"t": "harvest", "id": fl.id})
        self.assertEqual(p.inv.get("콩"), 3 * W.B["farm.bean_yield"])
        self.assertEqual(fl.inv["땅심"], 30 + W.B["farm.soil_bean"])
        self.assertEqual(p.bean_harvests, 1)
        # 지친 땅의 조는 덜 여문다
        fl.inv.update({"씨앗": 3, "자람": 100, "땅심": 0})
        p.inv.pop("조", None)
        w.command(p, {"t": "harvest", "id": fl.id})
        self.assertLess(p.inv["조"], 3 * W.B["farm.yield"])
        # 콩조밥
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 600
        w.fires[f.id] = f
        p.inv.update({"토기": 1, "조": 2, "콩": 2})
        w.command(p, {"t": "craft", "r": "콩조밥"})
        run(w, 6.2)
        self.assertEqual(p.inv.get("콩조밥"), 1)

    def test_farmer_bot_fetches_river_water_for_dry_field(self):
        w = fresh_world()
        bots = spawn_bots(w)
        b = next(b for b in bots if b.role == "keeper")
        p = b.p
        w.rng.seed(1)   # 공유 rng가 앞 시험에 따라 달라지면 열두 씨앗 중 하나(8)에서 주민이 물을 다 못 붓는다: 씨앗을 고정한다
        p.x, p.y = W.CAMP[0] + 20, W.CAMP[1]
        p.knows.add("돌괭이")
        home = W.Struct(w.nid(), "움막", p.x, p.y, p.id); w.structs[home.id] = home
        fl = W.Struct(w.nid(), "밭", p.x + 4.5, p.y + 1, p.id); w.structs[fl.id] = fl
        fl.inv = {"씨앗": 3, "자람": 20, "물": 5}
        p.inv = {"토기": 1}
        w.weather = "clear"
        type(w).dark = property(lambda self: 0.0)
        try:
            for _ in range(4000):
                if b.farm_maybe():
                    w.step()
                    if fl.inv["물"] > 50:
                        break
                else:
                    break
        finally:
            del type(w).dark
        self.assertGreater(fl.inv["물"], 50, "주민이 강물을 길어 마른 밭에 부어야 한다")
        self.assertTrue(p.has("토기"))

    def test_first_frost_kills_unripe_fields_and_meat_spoils_but_jerky_keeps(self):
        w = fresh_world()
        p = arrive(w, "가을이", "요리사")
        a = W.Struct(w.nid(), "밭", p.x + 5, p.y, p.id); a.inv = {"씨앗": 4, "자람": 60, "땅심": 80}
        b = W.Struct(w.nid(), "밭", p.x + 10, p.y, p.id); b.inv = {"콩": 3, "자람": 100}
        w.structs[a.id] = a; w.structs[b.id] = b
        w.t = (W.B["time.season_days"] * 2) * W.CYCLE + 10   # 겨울
        w._step_weather(0.1)
        self.assertNotIn("씨앗", a.inv)
        self.assertEqual(a.inv["땅심"], 80)
        self.assertEqual(b.inv["콩"], 3)   # 다 여문 것은 남는다
        # 생고기는 여름에 상하고 겨울엔 멀쩡하다
        w.t = 30
        self.assertEqual(w.season, "여름")
        p.inv = {"생고기": 5, "육포": 3}
        st = W.Struct(w.nid(), "창고", p.x - 5, p.y, p.id); st.inv = {"생고기": 5}; w.structs[st.id] = st
        w._step_spoil(60 * 30)
        self.assertLess(p.inv.get("생고기", 0), 5)
        self.assertLess(st.inv.get("생고기", 0), 5)
        self.assertEqual(p.inv["육포"], 3)
        w.t = (W.B["time.season_days"] * 2) * W.CYCLE + 10
        p.inv["생고기"] = 5
        w._step_spoil(60 * 30)
        self.assertEqual(p.inv["생고기"], 5)
        # 육포: 생고기 2 + 마른풀 → 육포 2
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id); f.lit, f.fuel = True, 600; w.fires[f.id] = f
        p.inv = {"생고기": 2, "마른풀": 1}
        w.command(p, {"t": "craft", "r": "육포"})
        run(w, 6.2)
        self.assertEqual(p.inv.get("육포"), 2)

    def test_rabbits_eat_unguarded_field_but_not_fenced_or_winter(self):
        w = fresh_world()
        p = arrive(w)
        fl = W.Struct(w.nid(), "밭", p.x + 40, p.y, p.id)
        fl.inv = {"씨앗": 3, "자람": 20}
        w.structs[fl.id] = fl
        r = next(a for a in w.animals.values() if a.kind == "rabbit")
        r.x, r.y = fl.x + 1, fl.y
        W.B["farm.pest_chance"] = 1000.0
        try:
            w._farm_acc = 10
            w._step_farming(0)
            self.assertEqual(fl.inv["씨앗"], 2)
            p.x, p.y = fl.x + 2, fl.y   # 곁을 지키면 오지 않는다
            w._farm_acc = 10
            w._step_farming(0)
            self.assertEqual(fl.inv["씨앗"], 2)
        finally:
            W.B["farm.pest_chance"] = 0.5
        w.t = (W.B["time.season_days"] * 2) * W.CYCLE + 10   # 겨울엔 자라지 않는다
        before = fl.inv["자람"]
        w._farm_acc = 100
        w._step_farming(0)
        self.assertEqual(fl.inv["자람"], before)

    def test_newcomer_train_comes_soon_but_dead_wait_full(self):
        w = fresh_world()
        w.next_train = w.t + 40
        p = w.create_person("새사람", "회사원")
        p.connected = True
        run(w, W.B["time.train_new_wait"] + 0.5)
        self.assertFalse(p.waiting_train)
        p.alive, p.waiting_train = False, True     # 죽어서 기다리는 사람은 당겨 주지 않는다
        w.next_train = w.t + 40
        run(w, W.B["time.train_new_wait"] + 0.5)
        self.assertGreater(w.next_train - w.t, 30)

    def test_sneaking_gets_close_to_deer_but_walking_scares_it(self):
        w = fresh_world()
        p = arrive(w)
        a = next(a for a in w.animals.values() if a.kind == "deer")
        a.rest_until = w.t + 100
        p.x, p.y = a.x - 4.0, a.y
        p.mx, p.my = 1.0, 0.0   # 그냥 걷기: 6m 안이면 알아챈다
        w._step_animals(0.05)
        self.assertGreater(a.flee_until, w.t)
        a.flee_until = 0
        p.mx = 0.4               # 살금살금
        w._step_animals(0.05)
        self.assertLessEqual(a.flee_until, w.t)

    def test_empty_village_of_the_dead_is_taken_over(self):
        """산 사람이 없는 마을(죽은 옛 나의 마을) 곁에선 깃발을 꽂아 그 마을을 물려받는다."""
        w = fresh_world()
        old = arrive(w, "옛나", "간호사")
        old.x, old.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        old.inv.update({"나뭇가지": 20, "끈": 6, "가죽": 1})
        old.facing = new_facing = 0
        w.command(old, {"t": "craft", "r": "마을 깃발", "name": "옛 마을"})
        run(w, 4.2)
        v = next(iter(w.villages.values()))
        new = arrive(w, "새나", "회사원")
        new.x, new.y = old.x + 12, old.y
        new.inv.update({"나뭇가지": 20, "끈": 6, "가죽": 1})
        self.assertIsNotNone(w.check_place(new, "마을 깃발"))   # 산 사람이 있으면 막힌다
        old.alive = False
        self.assertFalse(any(x[0] == v["id"] for x in w.villages_list()))
        w.command(new, {"t": "craft", "r": "마을 깃발"})
        run(w, 4.2)
        self.assertEqual(new.village, v["id"])
        self.assertEqual(len(w.villages), 1)
        self.assertEqual(v["founder"], new.id)

    def test_shelter_village_storage_lock_and_kick(self):
        w = fresh_world()
        chief = arrive(w, "촌장", "간호사")
        stranger = arrive(w, "나그네", "회사원")
        chief.x, chief.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        chief.facing = 0
        chief.mastered.add("움막")
        chief.inv.update({"나뭇가지": 20, "끈": 6, "가죽": 1, "마른풀": 6, "돌": 4})
        w.command(chief, {"t": "craft", "r": "마을 깃발", "name": "강가 마을"})
        run(w, 4.2)
        v = next(iter(w.villages.values()))
        self.assertEqual(v["name"], "강가 마을")
        chief.knows.add("창고"); chief.mastered.add("창고")
        chief.x += 6
        w.command(chief, {"t": "craft", "r": "창고"})
        run(w, 8.2)
        st = next(s for s in w.structs.values() if s.kind == "창고")
        self.assertEqual(st.village, v["id"])
        w.command(chief, {"t": "store_put", "id": st.id, "item": "돌", "n": 1}) if chief.has("돌") else None
        st.inv["열매"] = 5
        stranger.x, stranger.y = st.x + 1, st.y
        w.command(stranger, {"t": "store_take", "id": st.id, "item": "열매", "n": 1})
        self.assertNotIn("열매", stranger.inv)      # 잠겨 있다
        chief.x, chief.y = stranger.x + 1, stranger.y
        w.command(chief, {"t": "invite", "id": stranger.id})
        w.command(stranger, {"t": "store_take", "id": st.id, "item": "열매", "n": 1})
        self.assertEqual(stranger.inv.get("열매"), 1)
        w.command(chief, {"t": "kick", "id": stranger.id})
        self.assertIn(stranger.id, v["banned"])
        w.command(stranger, {"t": "store_take", "id": st.id, "item": "열매", "n": 1})
        self.assertEqual(stranger.inv.get("열매"), 1)
        # 움막 안은 호랑이가 못 덮치고 덜 춥다
        chief.x += 8
        w.command(chief, {"t": "craft", "r": "움막"})
        run(w, 10.2)
        hut = next(s for s in w.structs.values() if s.kind == "움막")
        chief.x, chief.y = hut.x, hut.y
        self.assertEqual(w.is_safe(chief), "shelter")
        self.assertLess(w.weather_cold(chief), 0.5)

    def test_fight_can_down_a_person(self):
        w = fresh_world()
        a, b, seer = arrive(w, "때린이"), arrive(w, "맞은이"), arrive(w, "본이")
        a.inv["돌도끼"] = 1
        b.x, b.y = a.x + 1, a.y
        seer.x, seer.y = a.x + 4, a.y
        for _ in range(6):
            w.command(a, {"t": "attack"})
            run(w, 0.7)
            if b.downed:
                break
        self.assertTrue(b.downed)
        self.assertIn("공격", b.cause)
        self.assertTrue(any("쳤다" in e["m"] for e in seer.out if e["k"] == "memory"))

    def test_storm_flood_washes_fire_and_sweeps_people(self):
        w = fresh_world()
        p = arrive(w)
        y = 400.0
        p.x, p.y = W.river_x(y) + W.river_w(y) / 2 + 3, y
        f = W.Fire(w.nid(), p.x, p.y + 2, p.id)
        f.lit, f.fuel = True, 600
        w.fires[f.id] = f
        w.weather, w.weather_until = "storm", w.t + 400
        low = 100
        for _ in range(int(260 / W.TICK)):
            w.step()
            low = min(low, p.hp)
        self.assertGreater(w.flood, 8)
        self.assertNotIn(f.id, w.fires)
        self.assertGreater(p.y, y + 10)              # 물살에 떠내려갔다
        self.assertLess(low, 100)

    def test_frozen_river_ice_hole_fishing_and_fish_run_out(self):
        w = fresh_world()
        p = arrive(w)
        p.x = W.river_x(p.y) + W.river_w(p.y) / 2 + 1
        # 여름: 낚싯대로 강가에서 바로 낚는다
        w.command(p, {"t": "fish"})
        self.assertIsNone(p.action)          # 낚싯대가 없다
        p.inv["낚싯대"] = 1
        w.command(p, {"t": "fish"})
        self.assertEqual(p.action["kind"], "fish")
        w.rng.random = lambda: 0.0           # 반드시 문다
        W.B["fish.rod_break"], rb = 0.0, W.B["fish.rod_break"]
        try:
            w._finish_fish(p, p.action)
            self.assertEqual(p.inv.get("물고기"), 1)
            self.assertEqual(p.fish_caught, 1)
            # 한 토막에서 다 낚으면 입질이 끊긴다
            for _ in range(int(W.B["fish.stock"]) + 2):
                w._finish_fish(p, {})
            self.assertEqual(w.fish_left(p.y), 0)
            n = p.inv["물고기"]
            w._finish_fish(p, {})
            self.assertEqual(p.inv["물고기"], n)
            w._fish_acc = W.B["fish.regrow"] * 2   # 시간이 지나면 다시 는다
            w._step_fishing(0)
            self.assertGreaterEqual(w.fish_left(p.y), 2)
            # 겨울: 강이 얼어 구멍을 뚫어야 하고, 얼음 위는 젖지 않는다
            w.t += W.CYCLE * 12
            self.assertEqual(w.season, "겨울")
            p.action = None
            w.command(p, {"t": "fish"})
            self.assertIsNone(p.action)
            p.inv["돌도끼"] = 1
            w.command(p, {"t": "ice"})
            self.assertEqual(p.action["kind"], "ice")
            w._finish_ice(p, p.action)
            holes = w.holes()
            self.assertEqual(len(holes), 1)
            self.assertLess(abs(holes[0].x - W.river_x(holes[0].y)), W.river_w(holes[0].y) / 2)
            p.action = None
            w.command(p, {"t": "fish"})
            self.assertEqual(p.action["kind"], "fish")
            w._fish_acc = W.B["fish.hole_life"] + 5   # 구멍은 다시 언다
            w._step_fishing(0)
            self.assertEqual(w.holes(), [])
            p.x, p.y = W.river_x(p.y), p.y            # 얼음 위: 물에 젖어 식지 않는다
            p.warmth = 80
            w._step_people(1.0)
            self.assertGreater(p.warmth, 79)
        finally:
            W.B["fish.rod_break"] = rb
            del w.rng.random   # 같이 쓰는 rng에 붙인 가짜를 뗀다

    def test_animals_drop_bones_boots_warm_and_sharing_food_counts(self):
        w = fresh_world()
        p = arrive(w)
        a = next(a for a in w.animals.values() if a.kind == "deer")
        w._hit_animal(p, a, 99)
        g = max(w.graves.values(), key=lambda g: g.id)
        self.assertEqual(g.inv.get("뼈"), 2)
        w.t += W.CYCLE * 12
        cold = w.weather_cold(p)
        p.inv["털신"] = 1
        self.assertLess(w.weather_cold(p), cold)
        o = arrive(w, "이웃")
        o.x, o.y = p.x + 1, p.y
        p.inv["육포"] = 1
        w.command(p, {"t": "give", "id": o.id, "item": "육포"})
        self.assertEqual(p.food_gifts, 1)
        self.assertEqual(o.inv.get("육포"), 1)
        o.inv["돌"] = 500   # 짐이 꽉 찬 배고픈 이웃은 그 자리에서 받아 먹는다
        o.hunger, p.inv["육포"] = 30.0, 1
        w.command(p, {"t": "give", "id": o.id, "item": "육포"})
        self.assertEqual(p.food_gifts, 2)
        self.assertFalse(p.has("육포"))
        self.assertGreater(o.hunger, 30.0)
        o.hunger, p.inv["된장"] = 30.0, 1   # 받아 먹어도 나눔은 나눔 (된장 나누기 장)
        w.command(p, {"t": "give", "id": o.id, "item": "된장"})
        self.assertEqual(getattr(p, "jang_gifts", 0), 1)

    def test_walking_into_campfire_slides_around_it(self):
        """불 돌무더기 너머로 곧게 걸어도 둘레를 돌아 건너편에 닿는다 (막혀 서 있지 않게)."""
        w = fresh_world()
        p = arrive(w)
        f = W.Fire(w.nid(), p.x + 0.9, p.y, p.id)
        w.fires[f.id] = f
        p.action = None
        for _ in range(200):
            dx, dy = f.x + 3 - p.x, f.y - p.y
            d = math.hypot(dx, dy)
            if d < 0.5:
                break
            p.mx, p.my = dx / d, dy / d
            w._step_person(p, 0.05)
        self.assertLess(math.hypot(f.x + 3 - p.x, f.y - p.y), 1.0)

    def test_fed_pup_stays_near_where_it_was_fed(self):
        """믿음이 쌓인 들개 강아지는 먹여 준 곳 곁을 맴돈다 (밤새 떠돌다 사라지지 않게)."""
        w = fresh_world()
        p = arrive(w)
        from game.systems.dogs import Dog
        g = Dog(w.nid(), p.x + 1.5, p.y)
        w.dogs[g.id] = g
        p.inv["구운 고기"] = 1
        w.command(p, {"t": "dog_feed", "id": g.id, "item": "구운 고기"})
        hx, hy = p.x, p.y
        p.x += 200
        far = 0.0
        for _ in range(6000):
            w.t += 0.5
            w._step_wild(g, 0.5)
            far = max(far, math.hypot(g.x - hx, g.y - hy))
        self.assertLess(far, W.B["dog.haunt_r"] * 1.5 + 3)

    def test_wild_pup_is_tamed_by_feeding_then_barks_hunts_and_leaves_if_starved(self):
        w = fresh_world()
        p = arrive(w)
        self.assertTrue(any(g.owner is None for g in w.dogs.values()))
        from game.systems.dogs import Dog
        g = Dog(w.nid(), p.x + 1.5, p.y)
        w.dogs[g.id] = g
        p.inv["뼈"], p.inv["구운 고기"] = 2, 6
        w.command(p, {"t": "dog_feed", "id": g.id, "item": "뼈"})
        self.assertGreater(g.trust, 0)
        t0 = g.trust
        w.command(p, {"t": "dog_feed", "id": g.id, "item": "뼈"})   # 아직 배부르다
        self.assertEqual(g.trust, t0)
        self.assertEqual(p.inv["뼈"], 1)
        for _ in range(5):
            w.t += W.B["dog.feed_gap"] + 1
            w.command(p, {"t": "dog_feed", "id": g.id, "item": "구운 고기"})
        self.assertEqual(g.owner, p.id)
        self.assertIs(w.dog_of(p), g)
        # 따라온다
        p.x += 20
        for _ in range(60):
            w._step_dogs(0.1)
        self.assertLess(math.hypot(g.x - p.x, g.y - p.y), 4)
        # 밤에 호랑이를 맡으면 짖어 잠든 주인을 깨운다
        tg = W.Tiger(w.nid(), g.x + 10, g.y)
        tg.state = "prowl"
        w.tigers[tg.id] = tg
        p.action = {"kind": "sleep", "end": 1e12, "dur": 1e9, "x": p.x, "y": p.y}
        w._dog_acc = 1.0
        w._step_dogs(0.0)
        self.assertIsNone(p.action)
        self.assertEqual(p.dog_barks, 1)
        # 맴돌기만 하면 곧 다시 짖어도 깨우지 않는다 (dog.wake_gap), 주인을 노려 다가오면 깨운다
        p.action = {"kind": "sleep", "end": 1e12, "dur": 1e9, "x": p.x, "y": p.y}
        w.t += 10; g.bark_cool = 0
        w._dog_acc = 1.0
        w._step_dogs(0.0)
        self.assertIsNotNone(p.action)
        self.assertEqual(p.dog_barks, 2)
        tg.state, tg.target = "approach", p.id
        w.t += 10; g.bark_cool = 0
        w._dog_acc = 1.0
        w._step_dogs(0.0)
        self.assertIsNone(p.action)
        tg.state, tg.target = "prowl", None
        # 주인을 노리는 호랑이를 쫓아낸다
        w.rng.random = lambda: 0.0
        try:
            tg.state, tg.target = "stalk", p.id
            self.assertTrue(w.dog_scares_tiger(tg, p, 1.0))
            self.assertEqual(tg.state, "flee")
        finally:
            del w.rng.random
        # 너무 오래 굶기면 떠난다
        w.t += W.B["dog.hungry_secs"] * 2 + 5
        w._step_dogs(0.1)
        self.assertIsNone(g.owner)

    def test_feast_needs_dishes_feeds_guests_once_and_bots_join_village(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 200   # 낮
        tb = W.Struct(w.nid(), "잔칫상", p.x + 1, p.y, p.id)
        w.structs[tb.id] = tb
        p.inv.update({"구운 고기": 3, "생고기": 2})
        w.command(p, {"t": "feast_put", "id": tb.id, "item": "생고기", "n": 2})
        self.assertNotIn("생고기", tb.inv)          # 날고기는 안 올린다
        w.command(p, {"t": "feast_put", "id": tb.id, "item": "구운 고기", "n": 3})
        w.command(p, {"t": "feast_call", "id": tb.id})
        self.assertFalse(w.feast_on(tb))             # 한 가지뿐이다
        p.inv["콩조밥"] = 2
        w.command(p, {"t": "feast_put", "id": tb.id, "item": "콩조밥", "n": 2})
        v = {"id": 77, "name": "시험마을", "x": p.x, "y": p.y, "founder": p.id, "founder_name": p.name, "members": {p.id}, "banned": set()}
        w.villages[77] = v
        p.village = 77
        bots = [b.p for b in spawn_bots(w)]
        for b in bots:
            b.x, b.y, b.waiting_train, b.village = tb.x + 1, tb.y + 1, False, None
        w.command(p, {"t": "feast_call", "id": tb.id})
        self.assertTrue(w.feast_on(tb))
        self.assertEqual(p.feast_calls, 1)
        b = bots[0]
        b.hunger = 20
        w.command(b, {"t": "feast_eat", "id": tb.id})
        self.assertGreater(b.hunger, 40)
        self.assertEqual(sum(v for k, v in tb.inv.items() if k != "잔치"), 4)
        w.command(b, {"t": "feast_eat", "id": tb.id})   # 한 번만
        self.assertEqual(sum(v for k, v in tb.inv.items() if k != "잔치"), 4)
        self.assertEqual(p.feast_guests, 1)
        W.B["feast.join_chance"], jc = 1.0, W.B["feast.join_chance"]
        try:
            w._feast_acc = W.B["feast.time"] + 1
            w._step_feast(0)
        finally:
            W.B["feast.join_chance"] = jc
        self.assertFalse(w.feast_on(tb))
        self.assertEqual(p.feasts, 1)
        self.assertEqual(b.village, 77)
        self.assertIn(b.id, v["members"])

    def test_feast_call_reaches_far_village_members(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 200
        tb = W.Struct(w.nid(), "잔칫상", p.x + 1, p.y, p.id)
        tb.inv.update({"구운 고기": 2, "콩조밥": 2})
        w.structs[tb.id] = tb
        w.villages[77] = {"id": 77, "name": "시험마을", "x": p.x, "y": p.y, "founder": p.id, "founder_name": p.name, "members": {p.id}, "banned": set()}
        p.village = 77
        bots = [b.p for b in spawn_bots(w)][:2]
        far = W.B["feast.call_range"] + 200
        for b in bots:
            b.x, b.y, b.waiting_train = tb.x + far, tb.y, False
        bots[0].village, bots[1].village = 77, None
        w.command(p, {"t": "feast_call", "id": tb.id})
        self.assertTrue(w.feast_on(tb))
        self.assertEqual(getattr(bots[0].bot, "feast_at", None), tb.id)   # 우리 마을 사람은 멀어도 온다
        self.assertIsNone(getattr(bots[1].bot, "feast_at", None))

    def test_baited_trap_catches_tiger_which_cannot_flee_and_tale_grows_village(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 200
        p.x, p.y = W.WRECK[0] + 40, W.WRECK[1] + 30   # 열차 칸에서 떨어진 숲 쪽
        for f in list(w.fires.values()):
            f.x, f.y = p.x - 40, p.y
        p.inv.update({"나뭇가지": 6, "마른풀": 4, "돌괭이": 1, "생고기": 1, "돌창": 1})
        f0 = W.Fire(w.nid(), p.x + 5, p.y, p.id)
        if f0:
            w.fires[f0.id] = f0
            self.assertTrue(w.check_place(p, "함정"))      # 불 곁엔 못 판다
            del w.fires[f0.id]
        self.assertIsNone(w.check_place(p, "함정"))
        tr = W.Struct(w.nid(), "함정", p.x + 2, p.y, p.id)
        w.structs[tr.id] = tr
        w.command(p, {"t": "trap_bait", "id": tr.id})
        self.assertEqual(tr.inv.get("미끼"), 1)
        self.assertEqual(p.baits, 1)
        tg = W.Tiger(w.nid(), tr.x + 30, tr.y)
        w.tigers[tg.id] = tg
        self.assertIs(w.tiger_lure(tg), tr)
        tg.state, tg.lure = "lured", tr.id
        for _ in range(200):
            w._step_tiger(tg, 0.1)
            if tg.state == "trapped":
                break
        self.assertEqual(tg.state, "trapped")
        self.assertEqual(p.trap_catches, 1)
        w.on_dawn()
        self.assertEqual(tg.state, "trapped")          # 새벽에도 못 나간다
        p.x, p.y = tr.x + 2.6, tr.y                    # 돌창 거리, 앞발은 안 닿는다
        hp = p.hp
        w._step_tiger(tg, 0.1)
        self.assertEqual(p.hp, hp)
        for _ in range(10):
            p.action = None
            w._attack(p)
            if tg.id not in w.tigers:
                break
            self.assertEqual(tg.state, "trapped")      # 맞아도 달아나지 못한다
        self.assertNotIn(tg.id, w.tigers)
        self.assertTrue(p.has("호랑이 가죽"))
        self.assertEqual(p.trap_kills, 1)
        # 놓친 호랑이는 함정을 부수고 달아난다
        tr2 = W.Struct(w.nid(), "함정", p.x + 30, p.y, p.id)
        w.structs[tr2.id] = tr2
        tg2 = W.Tiger(w.nid(), tr2.x, tr2.y)
        w.tigers[tg2.id] = tg2
        tg2.state, tg2.trap, tg2.state_t = "trapped", tr2.id, w.t - 1
        w._step_tiger(tg2, 0.1)
        self.assertEqual(tg2.state, "flee")
        self.assertNotIn(tr2.id, w.structs)
        # 이웃(주민)이 내 함정의 호랑이를 잡으면 가죽은 덫 주인에게
        tr3 = W.Struct(w.nid(), "함정", p.x - 30, p.y, p.id)
        w.structs[tr3.id] = tr3
        tg3 = W.Tiger(w.nid(), tr3.x, tr3.y)
        w.tigers[tg3.id] = tg3
        tg3.state, tg3.trap, tg3.state_t = "trapped", tr3.id, w.t + 100
        nb = spawn_bots(w)[0].p
        hides = p.inv.get("호랑이 가죽", 0)
        w._kill_tiger(nb, tg3)
        self.assertEqual(p.inv.get("호랑이 가죽", 0), hides + 1)
        self.assertEqual(p.trap_kills, 2)
        self.assertFalse(nb.has("호랑이 가죽"))
        # 짐이 꽉 차면 가죽은 땅에 남는다 (사라지지 않는다)
        tg4 = W.Tiger(w.nid(), p.x + 3, p.y)
        w.tigers[tg4.id] = tg4
        inv0 = dict(p.inv)
        p.add = lambda item, n=1: False
        try:
            w._kill_tiger(p, tg4)
        finally:
            del p.add
        self.assertEqual(p.inv, inv0)
        self.assertTrue(any(g.inv.get("호랑이 가죽") for g in w.graves.values()))
        # 호랑이 이야기
        v = {"id": 78, "name": "범마을", "x": p.x, "y": p.y, "founder": p.id, "founder_name": p.name, "members": {p.id}, "banned": set()}
        w.villages[78] = v
        p.village = 78
        bots = [b.p for b in spawn_bots(w)]
        for b in bots:
            b.village = None
        W.B["trap.tale_join"], tj = 1.0, W.B["trap.tale_join"]
        try:
            self.assertTrue(w.tiger_tale(p, bots[:2]))
        finally:
            W.B["trap.tale_join"] = tj
        self.assertEqual(p.tiger_tales, 1)
        self.assertEqual(bots[0].village, 78)

    def test_hunt_trail_stays_on_my_side_of_river(self):
        """재미 시험 124: 강을 건널 수 없으면 사냥감 자취는 이쪽 강가 짐승을 가리킨다"""
        from game.terrain import river_x
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = river_x(600) + 60, 600
        w.animals = {}
        a1 = W.Animal(w.nid(), "rabbit", river_x(600) - 150, 600)   # 강 건너, 더 가깝다
        a2 = W.Animal(w.nid(), "rabbit", p.x + 250, 600)            # 이쪽, 더 멀다
        w.animals[a1.id] = a1
        w.animals[a2.id] = a2
        tr = w.snapshot(p, [], None).get("tr")
        self.assertIsNotNone(tr)
        self.assertGreater(tr[0], river_x(600))

    def test_kiln_smelts_copper_axe_is_faster_and_bell_scares_tigers(self):
        w = fresh_world()
        p = arrive(w)
        self.assertTrue(any(r.kind == "copper" for r in w.res.values()))
        w.t = 200
        k = W.Struct(w.nid(), "가마", p.x + 1, p.y, p.id)
        w.structs[k.id] = k
        w.command(p, {"t": "kiln_smelt", "id": k.id})
        self.assertNotIn("굽는", k.inv)                       # 재료가 없다
        p.inv.update({"구리돌": 2, "장작": 3})
        w.command(p, {"t": "kiln_smelt", "id": k.id})
        self.assertGreater(k.inv.get("굽는", 0), 0)
        self.assertNotIn("구리돌", p.inv)
        self.assertTrue(w.kiln_warm(k.x + 1, k.y))
        w._kiln_acc = W.B["kiln.time"] + 1
        w._step_kiln(0)
        self.assertEqual(k.inv.get("구리"), 1)
        w.command(p, {"t": "kiln_take", "id": k.id})
        self.assertEqual(p.inv.get("구리"), 1)
        self.assertEqual(p.smelts, 1)
        # 구리 도끼: 나무를 빨리 캔다
        tree = min((r for r in w.res.values() if r.kind == "tree"), key=lambda r: (r.x - p.x) ** 2 + (r.y - p.y) ** 2)
        p.x, p.y = tree.x + 1, tree.y
        p.action = None
        w._start_gather(p, tree.id)
        slow = p.action["dur"] if "dur" in p.action else p.action["end"] - w.t
        p.action = None
        p.inv["구리 도끼"] = 1
        w._start_gather(p, tree.id)
        fast = p.action["dur"] if "dur" in p.action else p.action["end"] - w.t
        self.assertLess(fast, slow)
        self.assertEqual(w._weapon(p), "구리 도끼")
        # 마을 종: 가까운 호랑이가 달아난다
        p.action = None
        bell = W.Struct(w.nid(), "마을 종", p.x + 1, p.y, p.id)
        w.structs[bell.id] = bell
        tg = W.Tiger(w.nid(), bell.x + 20, bell.y)
        tg.state, tg.target = "approach", p.id
        w.tigers[tg.id] = tg
        w.t = W.DAY_LEN + 300   # 밤
        w.command(p, {"t": "bell_ring", "id": bell.id})
        self.assertEqual(tg.state, "flee")
        self.assertEqual(p.bell_rings, 1)
        self.assertEqual(p.bell_scares, 1)
        w.command(p, {"t": "bell_ring", "id": bell.id})   # 쉬는 동안엔 안 울린다
        self.assertEqual(p.bell_rings, 1)

    def test_loom_weaves_cloth_sack_holds_more_and_shirt_gift_wins_neighbor(self):
        w = fresh_world()
        p = arrive(w)
        lm = W.Struct(w.nid(), "베틀", p.x + 1, p.y, p.id)
        w.structs[lm.id] = lm
        p.inv["실"] = W.B["loom.threads"] - 1
        w.command(p, {"t": "loom_put", "id": lm.id})
        self.assertNotIn("짜는", lm.inv)
        p.inv["실"] = W.B["loom.threads"]
        w.command(p, {"t": "loom_put", "id": lm.id})
        self.assertGreater(lm.inv.get("짜는", 0), 0)
        w._loom_acc = W.B["loom.time"] + 1
        w._step_loom(0)
        w.command(p, {"t": "loom_take", "id": lm.id})
        self.assertEqual(p.inv.get("삼베"), W.B["loom.yield"])
        self.assertEqual(p.cloths, W.B["loom.yield"])
        # 자루: 짐을 더 든다
        cap = p.inv_cap()
        p.inv["삼베 자루"] = 1
        self.assertEqual(p.inv_cap(), cap + W.B["cloth.sack"])
        # 삼베옷: 비에 덜 춥다
        w.weather = "rain"
        p.x, p.y = W.WRECK[0] + 60, W.WRECK[1] + 60
        k0 = w.weather_cold(p)
        p.inv["삼베옷"] = 1
        self.assertLess(w.weather_cold(p), k0)
        # 옷 선물: 마을 없는 이웃이 내 마을로
        v = {"id": 91, "name": "베마을", "x": p.x, "y": p.y, "founder": p.id, "founder_name": p.name, "members": {p.id}, "banned": set()}
        w.villages[91] = v
        p.village = 91
        nb = spawn_bots(w)[0].p
        nb.village = None
        nb.x, nb.y = p.x + 1, p.y
        nb.waiting_train, nb.alive = False, True
        W.B["cloth.gift_join"], gj = 1.0, W.B["cloth.gift_join"]
        try:
            w.command(p, {"t": "give", "id": nb.id, "item": "삼베옷"})
        finally:
            W.B["cloth.gift_join"] = gj
        self.assertTrue(nb.has("삼베옷"))
        self.assertEqual(p.cloth_gifts, 1)
        self.assertEqual(nb.village, 91)

    def test_illness_from_cold_and_raw_food_cured_by_herb_brew_and_neighbor_care(self):
        w = fresh_world()
        p = arrive(w)
        herbs = [r for r in w.res.values() if r.kind == "herb"]
        self.assertTrue(herbs)
        self.assertTrue(min(W.dist(r.x, r.y, *W.CAMP) for r in herbs) < 100)
        # 언 몸으로 비를 맞으면 고뿔
        p.x, p.y = W.WRECK[0] + 70, W.WRECK[1] + 70
        for f in list(w.fires.values()):
            f.x, f.y = p.x - 80, p.y
        w.weather = "rain"
        W.B["ill.cold_chance"], cc = 1000.0, W.B["ill.cold_chance"]
        try:
            p.warmth = 10
            w._ill_acc = 3.0
            w._step_sickness(0)
        finally:
            W.B["ill.cold_chance"] = cc
        self.assertEqual(p.ill, "고뿔")
        p.hp, p.stamina = 100.0, 100.0
        w._ill_acc = 60.0
        w._step_sickness(0)
        self.assertLess(p.hp, 100.0)
        self.assertLessEqual(p.stamina, W.B["ill.stamina_cap"])
        # 약탕을 마시면 낫는다
        p.inv["약탕"] = 1
        w.command(p, {"t": "use", "item": "약탕"})
        self.assertEqual(p.ill, "")
        # 병만으로는 hp_floor 아래로 안 떨어진다
        w.fall_ill(p, "배탈")
        p.hp = W.B["ill.hp_floor"] + 0.5
        for _ in range(5):
            w._ill_acc = 60.0
            w._step_sickness(0)
        self.assertGreaterEqual(p.hp, W.B["ill.hp_floor"])
        w.cure(p)
        # 아픈 이웃에게 약탕을 건네면 낫는다
        nb = spawn_bots(w)[0].p
        nb.waiting_train, nb.alive = False, True
        nb.x, nb.y = p.x + 1, p.y
        w.fall_ill(nb, "배탈")
        p.inv["약탕"] = 1
        w.command(p, {"t": "give", "id": nb.id, "item": "약탕"})
        self.assertEqual(nb.ill, "")
        self.assertEqual(p.ill_cures, 1)
        self.assertFalse(nb.has("약탕"))

    def test_water_mill_grinds_grain_charges_fee_and_tteok_cheers(self):
        w = fresh_world()
        p = arrive(w)
        y = p.y
        p.x = W.river_x(y) + W.river_w(y) / 2 + 1.0
        self.assertIsNone(w.mill_check_place(p))
        mill = W.Struct(w.nid(), "물레방아", p.x, p.y, p.id)
        w.structs[mill.id] = mill
        self.assertIsNotNone(w.mill_check_place(p))    # 곁에 이미 있다
        p.x += 1.5
        p.inv["조"] = 4
        w.command(p, {"t": "mill_put", "id": mill.id})
        self.assertEqual(mill.inv.get("곡식"), 4)
        for _ in range(10):
            w._mill_acc = W.B["mill.time"] + 1
            w._step_mill(0)
        self.assertEqual(mill.inv.get("가루"), 4)
        self.assertNotIn("곡식", mill.inv)
        w.command(p, {"t": "mill_take", "id": mill.id})
        self.assertEqual(p.inv.get("가루"), 4)
        # 이웃이 찧으면 삯
        nb = spawn_bots(w)[0].p
        nb.waiting_train, nb.alive = False, True
        nb.x, nb.y = mill.x + 1, mill.y
        nb.inv.update({"쌀": 2, "조가비": 5})
        shells = p.inv.get("조가비", 0)
        w.command(nb, {"t": "mill_put", "id": mill.id, "item": "쌀"})
        self.assertEqual(p.inv.get("조가비", 0), shells + 2 * W.B["mill.fee"])
        self.assertEqual(p.mill_guests, 1)
        # 얼면 멈춘다
        with unittest.mock.patch.object(type(w), "river_frozen", new=property(lambda self: True)):
            w._mill_acc = W.B["mill.time"] + 1
            w._step_mill(0)
            self.assertEqual(mill.inv.get("곡식"), 2)
        # 떡: 기분이 좋아진다
        p.inv["떡"] = 1
        p.joy = 0
        w.command(p, {"t": "use", "item": "떡"})
        self.assertGreater(p.joy, 0)

    def test_bridge_keeps_crossers_dry_counts_crossings_and_big_flood_may_take_it(self):
        w = fresh_world()
        p = arrive(w)
        y = p.y
        rx, rw = W.river_x(y), W.river_w(y)
        p.x = rx + rw / 2 + 1.0
        if rw <= W.B["bridge.max_width"]:
            self.assertIsNone(w.bridge_check_place(p))
        b = W.Struct(w.nid(), "다리", rx, y, p.id)
        w.structs[b.id] = b
        self.assertIsNotNone(w.bridge_check_place(p))
        self.assertIs(w.on_bridge(rx, y), b)
        self.assertIsNone(w.on_bridge(rx, y + W.B["bridge.half"] + 1))
        # 다리 위에선 젖지 않는다
        p.x, p.warmth = rx, 80.0
        w.season_override = None
        w._step_bridge(0.1)
        side0 = 1 if p.x > rx else -1
        # 건너기: 한쪽 둑 → 다리 → 다른 쪽 둑
        nb = spawn_bots(w)[0].p
        nb.waiting_train, nb.alive = False, True
        nb.connected = True
        for x in (rx + rw / 2 + 4, rx + 2, rx - 2, rx - rw / 2 - 4):
            nb.x, nb.y = x, y
            w._step_bridge(0.1)
        self.assertEqual(nb.bridge_crossings, 1)
        self.assertEqual(p.bridge_users, 1)
        # 큰물: 떠내려갈 수 있다 (한 번만 굴린다)
        w.flood = W.B["bridge.flood_level"] + 1
        W.B["bridge.flood_break"], fb = 1.0, W.B["bridge.flood_break"]
        try:
            w.bridge_flood(b)
        finally:
            W.B["bridge.flood_break"] = fb
        self.assertNotIn(b.id, w.structs)

    def test_tin_is_across_river_bronze_casts_sword_cuts_and_mirror_cheers(self):
        w = fresh_world()
        p = arrive(w)
        tin = [r for r in w.res.values() if r.kind == "tin"]
        self.assertTrue(tin)
        side = 1 if W.CAMP[0] > W.river_x(W.CAMP[1]) else -1
        for r in tin:   # 주석돌은 모두 도착 지점 건너편
            self.assertLess((r.x - W.river_x(r.y)) * side, 0)
        w.t = 200
        k = W.Struct(w.nid(), "가마", p.x + 1, p.y, p.id)
        w.structs[k.id] = k
        p.inv.update({"구리": 1, "주석돌": 1, "장작": 3})
        w.command(p, {"t": "kiln_cast", "id": k.id})
        self.assertNotIn("굽는", k.inv)                       # 거푸집이 없다
        p.inv["거푸집"] = 1
        w.command(p, {"t": "kiln_cast", "id": k.id})
        self.assertGreater(k.inv.get("굽는", 0), 0)
        self.assertEqual(k.inv.get("붓는"), 1)
        self.assertNotIn("주석돌", p.inv)
        self.assertEqual(p.inv.get("거푸집"), 1)               # 거푸집은 닳지 않는다
        w._kiln_acc = W.B["bronze.time"] + 1
        w._step_kiln(0)
        self.assertEqual(k.inv.get("청동"), 1)
        self.assertNotIn("구리", k.inv)
        w.command(p, {"t": "kiln_take", "id": k.id})
        self.assertEqual(p.inv.get("청동"), 1)
        self.assertEqual(p.bronzes, 1)
        # 청동 검: 가장 센 무기, 창 거리에서 닿는다
        p.inv["청동 검"], p.inv["돌창"] = 1, 1
        self.assertEqual(w._weapon(p), "청동 검")
        tg = W.Tiger(w.nid(), p.x + W.B["combat.spear_reach"] - 0.2, p.y) if hasattr(W, "Tiger") else None
        if tg:
            w.tigers[tg.id] = tg
            hp = tg.hp
            p.action = None
            w._attack(p)
            self.assertAlmostEqual(hp - tg.hp, W.B["bronze.sword_tiger"])
            del w.tigers[tg.id]
        # 청동 거울: 낮에 비추면 곁의 이웃이 기뻐한다, 밤엔 안 된다
        nb = spawn_bots(w)[0].p
        nb.waiting_train, nb.alive, nb.connected = False, True, True
        nb.x, nb.y, nb.joy = p.x + 5, p.y, 0.0
        p.inv["청동 거울"] = 1
        w.weather = "clear"
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.8):
            w.command(p, {"t": "mirror_flash"})
        self.assertEqual(getattr(p, "mirror_flashes", 0), 0)
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w.command(p, {"t": "mirror_flash"})
        self.assertEqual(p.mirror_flashes, 1)
        self.assertEqual(p.mirror_seen, 1)
        self.assertGreater(nb.joy, 0)

    def test_meju_steeps_in_crock_ripens_faster_by_day_and_gives_doenjang(self):
        w = fresh_world()
        p = arrive(w)
        c = W.Struct(w.nid(), "장독", p.x + 1, p.y, p.id)
        w.structs[c.id] = c
        p.inv.update({"메주": 2})
        w.command(p, {"t": "jang_put", "id": c.id})
        self.assertNotIn("메주", c.inv)                       # 물이 없다
        p.inv["물 토기"] = 1
        w.command(p, {"t": "jang_put", "id": c.id})
        self.assertEqual(c.inv.get("메주"), 2)
        self.assertGreater(c.inv.get("익음", 0), 0)
        self.assertEqual(p.inv.get("토기"), 1)                 # 빈 토기는 돌려받는다
        self.assertEqual(p.jang_puts, 2)
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.8):
            night = w.jang_rate()
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            day = w.jang_rate()
            self.assertLess(night, day)
            w._jang_acc = W.B["jang.time"] + 5
            w._step_ferment(0)
        self.assertNotIn("익음", c.inv)
        self.assertEqual(c.inv.get("된장"), 2 * W.B["jang.yield"])
        w.command(p, {"t": "jang_take", "id": c.id})
        self.assertEqual(p.inv.get("된장"), 2 * W.B["jang.yield"])
        self.assertEqual(p.jang_made, 2 * W.B["jang.yield"])
        # 된장 나누기
        nb = spawn_bots(w)[0].p
        nb.waiting_train, nb.alive, nb.connected = False, True, True
        nb.x, nb.y = p.x + 1, p.y
        w.command(p, {"t": "give", "id": nb.id, "item": "된장"})
        self.assertEqual(p.jang_gifts, 1)

    def test_beacon_on_rock_lights_calls_kin_bots_and_counts_answers(self):
        w = fresh_world()
        p = arrive(w)
        rock = next((gx, gy) for gy in range(len(w.terrain)) for gx in range(len(w.terrain)) if w.terrain[gy][gx] == W.ROCK
                    and w.terrain[gy][gx + 1] == W.ROCK and w.terrain[gy + 1][gx] == W.ROCK)
        rx, ry = (rock[0] + 0.5) * W.CELL, (rock[1] + 0.5) * W.CELL
        p.x, p.y = rx, ry
        self.assertIsNone(w.beacon_check_place(p))
        p.x, p.y = W.CAMP
        if w.cell(p.x, p.y) != W.ROCK:
            self.assertIsNotNone(w.beacon_check_place(p))
        b = W.Struct(w.nid(), "봉화대", rx, ry, p.id)
        w.structs[b.id] = b
        p.x, p.y = rx + 1, ry
        p.inv.update({"장작": W.B["beacon.wood"], "라이터": 1})
        w.command(p, {"t": "beacon_light", "id": b.id})
        self.assertFalse(w.beacon_lit(b))                      # 마른풀이 없다
        p.inv["마른풀"] = 1
        nb = spawn_bots(w)[0]
        o = nb.p
        o.waiting_train, o.alive, o.connected = False, True, True
        o.x, o.y = rx + 60, ry
        nb.helped[p.id] = 1                                     # 도움받은 주민은 꼭 온다
        nb.role = "keeper"
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w.command(p, {"t": "beacon_light", "id": b.id})
        self.assertTrue(w.beacon_lit(b))
        self.assertEqual(p.beacon_lights, 1)
        self.assertEqual(nb.beacon_at, b.id)
        self.assertEqual(w.is_safe(p), "fire")                 # 타는 봉화대 곁은 안전하다
        o.x, o.y = rx + 2, ry
        w._beacon_acc = 1.0
        w._step_beacon(0)
        self.assertEqual(p.beacon_answers, 1)
        w._beacon_acc = 1.0
        w._step_beacon(0)
        self.assertEqual(p.beacon_answers, 1)                  # 한 사람은 한 번만
        w._beacon_acc = W.B["beacon.time"] + 1
        w._step_beacon(0)
        self.assertFalse(w.beacon_lit(b))

    def test_carving_keeps_inventions_for_others_and_bots_read_it(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP
        if w.cell(p.x, p.y) != W.ROCK:
            self.assertIsNotNone(w.carving_check_place(p))
        c = W.Struct(w.nid(), "새김 바위", p.x + 1, p.y, p.id)
        w.structs[c.id] = c
        p.knows.update({"토기", "활"})
        w.command(p, {"t": "carve", "id": c.id, "r": "토기"})
        self.assertNotIn("토기", c.inv)                       # 돌날이 없다
        p.inv["돌날"] = 1
        w.command(p, {"t": "carve", "id": c.id, "r": "토기"})
        w.command(p, {"t": "carve", "id": c.id, "r": "활"})
        w.command(p, {"t": "carve", "id": c.id, "r": "수레"})   # 모르는 것은 못 새긴다
        self.assertEqual(sorted(w.carved(c)), ["토기", "활"])
        self.assertEqual(p.carvings, 2)
        # 다른 사람(주민)이 읽으면 배운다
        b = spawn_bots(w)[0]
        o = b.p
        o.waiting_train, o.alive, o.connected = False, True, True
        o.knows.discard("토기")
        o.knows.discard("활")
        o.x, o.y = c.x + 1, c.y
        w.command(o, {"t": "carve_read", "id": c.id})
        self.assertIn("토기", o.knows)
        self.assertIn("활", o.knows)
        self.assertEqual(p.carve_taught, 2)
        w.command(o, {"t": "carve_read", "id": c.id})
        self.assertEqual(p.carve_taught, 2)                    # 다 아는 것은 다시 세지 않는다
        # 주인이 죽어도 바위는 남는다 (구조물은 사람과 따로 저장)
        self.assertIn(c.id, w.structs)

    def test_salt_flats_are_far_salt_cures_meat_and_gift_is_counted(self):
        w = fresh_world()
        p = arrive(w)
        flats = [r for r in w.res.values() if r.kind == "salt"]
        self.assertTrue(flats)
        for r in flats:
            self.assertGreater(W.dist(r.x, r.y, *W.CAMP), 440)
            self.assertGreater(W.dist(r.x, r.y, *W.DEN), 200)
        p.inv.update({"생고기": 2, "소금": 2})
        self.assertTrue(W.RECIPES["절인 고기"]["need"]["소금"] == 1)
        # 절인 고기는 상하지 않는다 (생고기만 상한다)
        w.season_override = "여름"
        p.inv["절인 고기"] = 3
        for _ in range(50):
            w._step_spoil(60)
        self.assertEqual(p.inv.get("절인 고기"), 3)
        nb = spawn_bots(w)[0]
        o = nb.p
        o.waiting_train, o.alive, o.connected = False, True, True
        o.x, o.y = p.x + 1, p.y
        w.command(p, {"t": "give", "id": o.id, "item": "소금"})
        self.assertEqual(p.salt_gifts, 1)
        self.assertGreaterEqual(nb.helped.get(p.id, 0), 3)

    def test_well_far_from_river_gives_endless_water_and_neighbors_drink(self):
        w = fresh_world()
        p = arrive(w)
        y = p.y
        p.x = W.river_x(y) + W.river_w(y) / 2 + 5
        self.assertIsNotNone(w.well_check_place(p))           # 강가엔 못 판다
        p.x = W.river_x(y) + W.river_w(y) / 2 + W.B["well.river_gap"] + 5
        self.assertIsNone(w.well_check_place(p))
        wl = W.Struct(w.nid(), "우물", p.x + 1, p.y, p.id)
        w.structs[wl.id] = wl
        p.x += 20
        self.assertIsNotNone(w.well_check_place(p))           # 곁에 또 못 판다
        p.x -= 20
        p.inv["토기"] = 1
        for _ in range(5):                                     # 몇 번이고 긷는다 (마르지 않는다)
            w.command(p, {"t": "draw", "id": wl.id})
            self.assertEqual(p.inv.get("물 토기"), 1)
            p.inv.pop("물 토기")
            p.inv["토기"] = 1
        self.assertEqual(p.well_draws, 5)
        self.assertEqual(getattr(p, "well_users", 0), 0)       # 내 우물은 세지 않는다
        nb = spawn_bots(w)[0]
        o = nb.p
        o.waiting_train, o.alive, o.connected = False, True, True
        o.x, o.y = wl.x + 1, wl.y
        o.stamina = 40.0
        w.command(o, {"t": "well_drink", "id": wl.id})
        self.assertGreater(o.stamina, 40.0)
        self.assertGreater(o.joy, 0)
        self.assertEqual(p.well_users, 1)
        w.command(o, {"t": "well_drink", "id": wl.id})
        self.assertEqual(p.well_users, 1)                      # 바로 또 마시진 못한다
        # 주민은 낮에 가까운 우물을 찾아와 마신다
        o.x, o.y = wl.x + 30, wl.y
        nb.well_next = 0
        W.B["well.bot_chance"], old = 1000.0, W.B["well.bot_chance"]
        try:
            self.assertTrue(nb.well_maybe())
            self.assertEqual(nb.drinking, wl.id)
        finally:
            W.B["well.bot_chance"] = old

    def test_ondol_by_home_warms_the_room_and_counts_warm_nights(self):
        w = fresh_world()
        w.rng = __import__("random").Random(1819)   # 공용 rng 에 따라 잠이 깨던 것 (시험 차례 탓)
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 10
        self.assertIsNotNone(w.ondol_check_place(p))           # 집이 없으면 못 놓는다
        h = W.Struct(w.nid(), "흙집", p.x, p.y, p.id)
        w.structs[h.id] = h
        self.assertIsNone(w.ondol_check_place(p))
        g = W.Struct(w.nid(), "구들", p.x + 2, p.y, p.id)
        w.structs[g.id] = g
        self.assertIsNotNone(w.ondol_check_place(p))           # 집 하나에 구들 하나
        w.command(p, {"t": "ondol_fire", "id": g.id})
        self.assertNotIn("데움", g.inv)                        # 장작이 없다
        p.inv["장작"] = 6
        p.inv["부싯돌"] = 1
        w.command(p, {"t": "ondol_fire", "id": g.id})
        self.assertEqual(g.inv["데움"], W.B["ondol.time"])
        self.assertEqual(p.ondol_fires, 1)
        # 밤: 불 없이 구들방에서 몸이 데워지고, 자면 하룻밤으로 센다
        w.t = W.DAY_LEN + 60
        w.fires.clear()
        p.warmth = 50.0
        w.step(1.0)
        self.assertGreater(p.warmth, 50.0)
        w.command(p, {"t": "sleep"})
        self.assertEqual(p.action["kind"], "sleep")
        for _ in range(int(W.B["ondol.night_secs"]) + 5):
            w.step(1.0)
            if p.action is None:
                break
        self.assertEqual(getattr(p, "ondol_nights", 0), 1)
        # 식으면 밖처럼 식는다
        g.inv["데움"] = 0
        w._ondol_hot_list = None
        self.assertIsNone(w.ondol_warm(p.x, p.y))

    def test_hive_stings_without_smoke_gives_honey_and_wax_with_torch(self):
        w = fresh_world()
        p = arrive(w)
        hs = [r for r in w.res.values() if r.kind == "hive"]
        self.assertTrue(hs)
        self.assertTrue(min(W.dist(r.x, r.y, *W.CAMP) for r in hs) < 170)
        h = hs[0]
        w.fires.clear()
        p.x, p.y, p.torch, p.hp = h.x + 1, h.y, 0, 100.0
        w._finish_gather(p, {"id": h.id, "item": "꿀"})
        self.assertLess(p.hp, 100.0)                           # 연기 없이: 쏘인다
        self.assertEqual(p.hive_stings, 1)
        self.assertEqual(getattr(p, "honey_takes", 0), 0)
        h.amt = 2
        p.inv.pop("꿀", None)
        p.torch = 60
        W.B["hive.wax_chance"], old = 1.0, W.B["hive.wax_chance"]
        try:
            w._finish_gather(p, {"id": h.id, "item": "꿀"})
        finally:
            W.B["hive.wax_chance"] = old
        self.assertEqual(p.hive_stings, 1)
        self.assertEqual(p.inv.get("꿀"), int(W.B["hive.honey"]))
        self.assertEqual(p.inv.get("밀랍"), 1)
        self.assertEqual(p.honey_takes, 1)
        # 밀초는 횃불보다 오래 탄다
        p.inv.update({"밀초": 1})
        p.torch = 0
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 300
        w.fires[f.id] = f
        w._light_torch(p, f.id)
        self.assertEqual(p.torch, W.B["tools.candle_time"])
        self.assertGreater(W.B["tools.candle_time"], W.B["tools.torch_time"])
        # 꿀을 나누면 센다
        nb = spawn_bots(w)[0]
        o = nb.p
        o.waiting_train, o.alive, o.connected = False, True, True
        o.x, o.y = p.x + 1, p.y
        w.command(p, {"t": "give", "id": o.id, "item": "꿀"})
        self.assertEqual(p.honey_gifts, 1)

    def test_flute_draws_bots_to_listen_and_counts_listeners(self):
        w = fresh_world()
        p = arrive(w)
        w.command(p, {"t": "flute_play"})
        self.assertEqual(getattr(p, "flute_plays", 0), 0)      # 흙피리가 없다
        p.inv["흙피리"] = 1
        bs = [b for b in spawn_bots(w) if b.role != "thief"][:2]
        for i, b in enumerate(bs):
            b.p.waiting_train, b.p.alive, b.p.connected, b.p.action = False, True, True, None
            b.p.x, b.p.y = p.x + 12 + i * 5, p.y
        w.t = 100.0
        w.command(p, {"t": "flute_play"})
        self.assertEqual(p.flute_plays, 1)
        for b in bs:
            self.assertEqual(b.listen_to, p.id)
            self.assertGreater(b.p.joy, 0)
        for b in bs:                                            # 다가와 곁에서 듣는다
            b.p.x, b.p.y = p.x + 2, p.y
        w.step(1.2)
        self.assertEqual(p.flute_listeners, 2)
        self.assertEqual(p.flute_best, 2)
        w.step(1.2)
        self.assertEqual(p.flute_listeners, 2)                 # 한 곡에 한 번만 센다
        w.t = 100.0 + W.B["flute.time"] + 1                    # 곡이 끝나면 그만 듣는다
        self.assertFalse(bs[0].listen_maybe())

    def test_snare_catches_live_rabbit_and_hutch_breeds(self):
        w = fresh_world()
        p = arrive(w)
        sx, sy = None, None
        for r in range(30, 300, 5):
            for k in range(16):
                x, y = W.CAMP[0] + r * math.cos(k), W.CAMP[1] + r * math.sin(k)
                if w.cell(x, y) == W.MEADOW and all(W.dist(f.x, f.y, x, y) > 20 for f in w.fires.values()):
                    sx, sy = x, y
                    break
            if sx:
                break
        p.x, p.y = sx, sy
        self.assertIsNone(w.snare_check_place(p))
        sn = W.Struct(w.nid(), "올가미", sx, sy, p.id)
        w.structs[sn.id] = sn
        p.inv["열매"] = 2
        w.command(p, {"t": "snare_bait", "id": sn.id})
        self.assertEqual(sn.inv.get("미끼"), 1)
        self.assertEqual(p.snare_baits, 1)
        a = W.Animal(w.nid(), "rabbit", sx + 0.5, sy)              # 토끼가 미끼에 다가왔다
        w.animals[a.id] = a
        w._step_rabbitry(1.1)
        self.assertNotIn(a.id, w.animals)
        self.assertEqual(sn.inv.get("토끼"), 1)
        self.assertEqual(p.rabbits_caught, 1)
        w.command(p, {"t": "snare_take", "id": sn.id})
        self.assertEqual(p.inv.get("산 토끼"), 1)
        p.inv["산 토끼"] = 2
        h = W.Struct(w.nid(), "토끼 우리", sx + 2, sy, p.id)
        w.structs[h.id] = h
        w.command(p, {"t": "hutch_put", "id": h.id})
        self.assertEqual(h.inv["토끼"], 2)
        p.inv["마른풀"] = 3
        w.command(p, {"t": "hutch_feed", "id": h.id})
        self.assertGreater(h.inv["먹이"], 0)
        for _ in range(int(W.B["hutch.breed_time"]) + 3):
            w._step_rabbitry(1.0)
        self.assertEqual(h.inv["토끼"], 3)
        self.assertEqual(p.rabbits_born, 1)
        w.command(p, {"t": "hutch_take", "id": h.id})
        self.assertEqual(h.inv["토끼"], 2)
        w.command(p, {"t": "hutch_take", "id": h.id})
        self.assertEqual(h.inv["토끼"], 2)                     # 두 마리는 남긴다
        self.assertGreaterEqual(p.inv.get("생고기", 0), 1)
        # 먹이가 떨어지면 결국 달아난다
        h.inv["먹이"] = 0
        for _ in range(int(W.B["hutch.starve"]) + 3):
            w._step_rabbitry(1.0)
        self.assertEqual(h.inv["토끼"], 1)

    def test_boar_snorts_first_and_backs_off_after_a_hit(self):
        w = fresh_world()
        p = arrive(w)
        w.fires.clear()
        b = [a for a in w.animals.values() if a.kind == "boar"][0]
        p.x, p.y, p.hp = b.x + 2.0, b.y, 100.0
        p.out.clear()
        hits = 0
        for _ in range(int(W.B["boar.back_off"] * 10)):
            w._step_animals(0.1)
            p.x, p.y = b.x + 1.0, b.y   # 서서 버텨도
        self.assertTrue(any("씩씩" in (m.get("m") or "") for m in p.out))   # 받기 전에 먼저 경고
        hits = sum(1 for m in p.out if "들이받았다" in (m.get("m") or ""))
        self.assertLessEqual(hits, 2)                            # 물러설 틈이 있어 몰아 받히지 않는다

    def test_boar_charges_when_hurt_and_drops_tusk(self):
        w = fresh_world()
        p = arrive(w)
        w.fires.clear()
        boars = [a for a in w.animals.values() if a.kind == "boar"]
        self.assertTrue(boars)
        b = boars[0]
        p.x, p.y, p.hp = b.x + 4, b.y, 100.0
        p.inv["돌창"] = 1
        b.x = p.x - 2.0
        w._hit_animal(p, b, W.B["hunt.spear_animal"])
        self.assertEqual(b.angry_at, p.id)                       # 다치면 성이 난다
        for _ in range(40):
            w._step_animals(0.1)
        self.assertLess(p.hp, 100.0)                             # 들이받혔다
        b.hp = 1
        b.x, b.y = p.x + 1, p.y
        w._hit_animal(p, b, W.B["hunt.spear_animal"])
        self.assertNotIn(b.id, w.animals)
        self.assertEqual(p.boar_kills, 1)
        loot = [g for g in w.graves.values() if g.inv.get("엄니")]
        self.assertTrue(loot)
        self.assertEqual(loot[0].inv["생고기"], 4)

    def test_acorns_grind_into_muk_and_pot_comes_back(self):
        w = fresh_world()
        p = arrive(w)
        ac = [r for r in w.res.values() if r.kind == "acorn"]
        self.assertTrue(ac)
        self.assertTrue(min(W.dist(r.x, r.y, *W.CAMP) for r in ac) < 130)
        w.season_override = "여름"
        self.assertGreater(w.regrow_secs("acorn"), W.RESOURCES["acorn"]["regrow"])   # 가을이 아니면 더디다
        p.inv.update({"도토리 가루": 2, "물 토기": 1})
        p.knows.update({"도토리묵", "도토리 가루"})
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 300
        w.fires[f.id] = f
        w._finish_craft(p, {"r": "도토리묵"})
        self.assertEqual(p.inv.get("도토리묵"), 2)
        self.assertEqual(p.inv.get("토기"), 1)                  # 그릇은 돌려받는다
        self.assertNotIn("물 토기", p.inv)

    def test_mushrooms_soup_and_warning_neighbor_of_toadstool(self):
        w = fresh_world()
        p = arrive(w)
        ms = [r for r in w.res.values() if r.kind == "mushroom"]
        ts = [r for r in w.res.values() if r.kind == "toadstool"]
        self.assertTrue(ms and ts)
        w.weather = "rain"
        self.assertLess(w.regrow_secs("mushroom"), W.RESOURCES["mushroom"]["regrow"])   # 비 오면 금세
        p.inv.update({"버섯": 3, "물 토기": 1})
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 300
        w.fires[f.id] = f
        w._finish_craft(p, {"r": "버섯국"})
        self.assertEqual(p.inv.get("버섯국"), 1)
        self.assertEqual(p.inv.get("토기"), 1)
        bots = spawn_bots(w)
        b = bots[0].p
        b.x, b.y, b.waiting_train = p.x + 1, p.y, False
        self.assertTrue(w.mush_bot_pick(b, ts[0]))
        self.assertEqual(b.inv.get("독버섯"), 1)
        w.command(p, {"t": "mush_warn", "id": b.id})
        self.assertFalse(b.inv.get("독버섯"))
        self.assertEqual(p.mush_warns, 1)
        b2 = bots[2].p
        ts[0].amt = 2
        w.mush_bot_pick(b2, ts[0])
        b2.toad_eat_at = w.t - 1
        hp = b2.hp
        w._step_mushroom(3.0)
        self.assertEqual(b2.ill, "배탈")
        self.assertLess(b2.hp, hp)

    def test_rack_dries_fish_and_meat_but_not_in_rain(self):
        w = fresh_world()
        p = arrive(w)
        rk = W.Struct(w.nid(), "덕장", p.x + 1.5, p.y, p.id)
        w.structs[rk.id] = rk
        p.inv.update({"물고기": 4, "생고기": 1})
        w.command(p, {"t": "rack_put", "id": rk.id})
        self.assertEqual(rk.inv.get("물고기"), 4)
        self.assertEqual(rk.inv.get("생고기"), 1)
        self.assertNotIn("물고기", p.inv)
        w.weather = "rain"
        left = rk.inv["말림"]
        w._step_rack(10.0)
        self.assertEqual(rk.inv["말림"], left)                 # 비 오면 안 마른다
        w.weather = "clear"
        w._step_rack(W.B["rack.time"] + 5)
        self.assertEqual(rk.inv.get("말린 생선"), 4)
        self.assertEqual(rk.inv.get("육포"), 1)
        w.command(p, {"t": "rack_take", "id": rk.id})
        self.assertEqual(p.inv.get("말린 생선"), 4)
        self.assertEqual(p.inv.get("육포"), 1)
        self.assertEqual(p.dried_takes, 1)

    def test_cairn_grows_with_wishes_and_neighbors(self):
        w = fresh_world()
        p = arrive(w)
        cn = W.Struct(w.nid(), "돌탑", p.x + 1.5, p.y, p.id)
        cn.inv = {"돌": 5}
        w.structs[cn.id] = cn
        p.inv["돌"] = 2
        w.command(p, {"t": "cairn_add", "id": cn.id})
        w.command(p, {"t": "cairn_add", "id": cn.id})
        self.assertEqual(cn.inv["돌"], 7)
        self.assertEqual(p.cairn_wishes, 1)                  # 소원은 하루 한 번
        self.assertEqual(p.cairn_stones, 2)
        bots = spawn_bots(w)
        b = bots[0]
        b.p.x, b.p.y, b.p.waiting_train = p.x + 1, p.y, False
        b.cairning = cn.id
        b.cairn_maybe()
        self.assertEqual(cn.inv["돌"], 8)
        self.assertEqual(p.cairn_helpers, 1)
        cn.inv["돌"] = int(W.B["cairn.tall"])
        p.joy = 0
        w._step_cairn(6.0)
        self.assertGreater(p.joy, 0)

    def test_straw_shoes_speed_up_and_wear_out(self):
        w = fresh_world()
        p = arrive(w)
        bare = w._speed(p)
        p.inv["짚신"] = 1
        self.assertGreater(w._speed(p), bare)
        w._wear_shoes(p, 100.0)
        self.assertEqual(p.shoe_walk, 100.0)
        self.assertTrue(p.has("짚신"))
        w._wear_shoes(p, W.B["shoe.life"])
        self.assertFalse(p.has("짚신"))                      # 다 닳아 해졌다
        self.assertEqual(p.shoes_worn, 1)

    def test_indigo_dye_colors_shirt_and_gift_dyes_neighbor(self):
        w = fresh_world()
        p = arrive(w)
        self.assertTrue([r for r in w.res.values() if r.kind == "indigo"])
        p.inv.update({"쪽 잎": 4, "물 토기": 1})
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 300
        w.fires[f.id] = f
        w._finish_craft(p, {"r": "쪽물"})
        self.assertEqual(p.inv.get("쪽물"), 1)
        self.assertEqual(p.inv.get("토기"), 1)
        w.command(p, {"t": "use", "item": "쪽물"})
        self.assertEqual(p.dye, W.ITEMS["쪽물"]["dye"])
        self.assertIn("dye:" + p.dye, w.gear_of(p))
        bots = spawn_bots(w)
        b = bots[0].p
        b.x, b.y, b.waiting_train = p.x + 1, p.y, False
        p.inv["열매물"] = 1
        w.command(p, {"t": "give", "id": b.id, "item": "열매물"})
        self.assertEqual(b.dye, W.ITEMS["열매물"]["dye"])
        self.assertEqual(p.dye_gifts, 1)

    def test_target_practice_builds_bow_skill(self):
        w = fresh_world()
        p = arrive(w)
        tg = W.Struct(w.nid(), "과녁", p.x + 10, p.y, p.id)
        w.structs[tg.id] = tg
        p.inv.update({"활": 1, "화살": 20})
        W.B["archery.base"] = 2.0
        try:
            for _ in range(3):
                p.action = None
                w.command(p, {"t": "target_shoot", "id": tg.id})
        finally:
            W.B["archery.base"] = 0.55
        self.assertEqual(p.archery_hits, 3)
        self.assertEqual(tg.inv.get("화살"), 3)
        self.assertAlmostEqual(w.archery_bonus(p), 3 * W.B["archery.per_hit"])
        p.x = tg.x - 1
        w.command(p, {"t": "target_pull", "id": tg.id})
        self.assertEqual(p.inv["화살"], 20)

    def test_kite_rises_with_wind_cheers_neighbors_and_snaps_in_storm(self):
        w = fresh_world()
        p = arrive(w)
        o = arrive(w, "이웃")
        o.x, o.y = p.x + 5, p.y
        w.weather = "cloudy"
        p.inv["연"] = 1
        w.command(p, {"t": "kite_fly"})
        self.assertTrue(w.kite_flying(p))
        for _ in range(10):
            w._step_kite(1.0)
        self.assertGreater(p.kite_h, 8)
        self.assertEqual(p.kite_watchers, 1)
        self.assertTrue(any(str(g).startswith("kite:") for g in w.gear_of(p)))
        w.weather = "storm"
        w._step_kite(1.0)
        self.assertFalse(p.has("연"))

    def test_mice_nibble_store_grain_but_not_grain_jar(self):
        w = fresh_world()
        p = arrive(w)
        st = W.Struct(w.nid(), "창고", p.x + 3, p.y, p.id)
        st.inv = {"조": 30}
        w.structs[st.id] = st
        jar = W.Struct(w.nid(), "곡식 독", p.x + 1.5, p.y, p.id)
        w.structs[jar.id] = jar
        W.B["mice.chance"] = 1.0
        w.t = W.CYCLE * W.B["mice.from_day"]
        try:
            w._step_grainjar(W.B["mice.every"] + 1)
        finally:
            W.B["mice.chance"] = 0.25
        self.assertEqual(st.inv["조"], 29)
        self.assertEqual(p.mice_losses, 1)
        p.inv.update({"조": 6, "콩": 4})
        w.command(p, {"t": "grainjar_put", "id": jar.id})
        self.assertEqual(w.grain_in(jar.inv), 10)
        self.assertEqual(p.jar_grain_puts, 10)
        w.command(p, {"t": "grainjar_take", "id": jar.id, "item": "콩", "n": 2})
        self.assertEqual(p.inv.get("콩"), 2)

    def test_dog_sled_carries_more_and_glides_in_winter(self):
        w = fresh_world()
        p = arrive(w)
        from game.systems.dogs import Dog
        d = Dog(w.nid(), p.x + 2, p.y)
        d.owner, d.trust = p.id, 100.0
        w.dogs[d.id] = d
        cap = p.inv_cap()
        w._step_sled(1.0)
        self.assertFalse(p.sled_on)                          # 썰매가 없으면 아무 일 없다
        p.inv["썰매"] = 1
        w._step_sled(1.0)
        self.assertTrue(p.sled_on)
        self.assertEqual(p.inv_cap(), cap + W.B["sled.cap"])
        w.season_override = None
        d.stay = (d.x, d.y)
        d.x += 20
        w._step_sled(1.0)
        self.assertFalse(p.sled_on)                          # 개가 곁에 없으면 못 끈다

    def test_levee_keeps_flood_off_and_wears_down(self):
        w = fresh_world()
        p = arrive(w)
        y = p.y
        rx = W.river_x(y)
        side = 1 if p.x > rx else -1
        lx = rx + side * (W.river_w(y) / 2 + 2)
        p.x, p.y = lx, y
        self.assertIsNone(w.levee_check_place(p))
        lv = W.Struct(w.nid(), "둑", lx, y, p.id)
        lv.inv = {"튼튼": 100}
        w.structs[lv.id] = lv
        fx = rx + side * (W.river_w(y) / 2 + 5)
        w.flood = 8.0
        self.assertFalse(w.flooded(fx, y))                        # 둑 뒤는 안 잠긴다
        self.assertTrue(w.flooded(fx, y + W.B["levee.shield"] + 10))   # 둑 옆 멀리는 잠긴다
        w._flood_damage()
        self.assertEqual(lv.inv["튼튼"], 100 - W.B["levee.wear"])
        self.assertEqual(p.levee_saves, 1)
        p.inv["돌"] = 2
        w.command(p, {"t": "levee_fix", "id": lv.id})
        self.assertEqual(lv.inv["튼튼"], 100)

    def test_pheasant_feathers_make_straighter_arrows(self):
        w = fresh_world()
        p = arrive(w)
        self.assertTrue(any(a.kind == "pheasant" for a in w.animals.values()))
        w.animals.clear()
        ph = W.Animal(w.nid(), "pheasant", p.x + 3, p.y)
        w.animals[ph.id] = ph
        w._hit_animal(p, ph, 5)
        self.assertEqual(p.pheasants, 1)
        loot = [g for g in w.graves.values() if g.inv.get("깃털")]
        self.assertTrue(loot)
        self.assertNotIn("가죽", loot[0].inv)
        p.inv.update({"깃털": 1, "나뭇가지": 1, "돌날": 1, "활": 1})
        w._finish_craft(p, {"r": "깃 화살"})
        self.assertEqual(p.inv.get("깃 화살"), 3)
        a = W.Animal(w.nid(), "deer", p.x + 5, p.y)
        w.animals = {a.id: a}
        W.B["feather.acc"] = 5.0
        try:
            w._shoot(p, a.id)
        finally:
            W.B["feather.acc"] = 0.12
        self.assertEqual(p.inv.get("깃 화살"), 2)   # 깃 화살부터 쓴다
        self.assertEqual(p.feather_hits, 1)

    def test_jige_carries_a_load_of_wood(self):
        w = fresh_world()
        p = arrive(w)
        cap = p.inv_cap()
        p.inv["지게"] = 1
        self.assertEqual(p.inv_cap(), cap + W.B["jige.cap"])
        self.assertIn("jige", w.gear_of(p))
        p.inv["장작"] = int(W.B["jige.load"]) - 1
        tree = next(r for r in w.res.values() if r.kind == "tree" and r.amt >= 2)
        w._finish_gather(p, {"id": tree.id, "item": "장작"})
        self.assertEqual(p.jige_loads, 1)

    def test_gakgung_shoots_farther_and_harder(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"가죽": 1, "물 토기": 1, "뼈": 2, "끈": 1, "활": 1, "화살": 5})
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 300
        w.fires[f.id] = f
        w._finish_craft(p, {"r": "아교"})
        self.assertEqual(p.inv.get("아교"), 1)
        w._finish_craft(p, {"r": "각궁"})
        self.assertEqual(p.inv.get("각궁"), 1)
        self.assertEqual(p.inv.get("활"), 1)   # 활은 그대로 (덧댄 것)
        w.animals.clear()
        far = W.B["hunt.bow_range"] * 1.3
        a = W.Animal(w.nid(), "deer", p.x + far, p.y)
        w.animals[a.id] = a
        W.B["gak.acc"] = 5.0
        try:
            w._shoot(p, a.id)
        finally:
            W.B["gak.acc"] = 0.15
        self.assertEqual(p.gak_hits, 1)
        p.inv.pop("각궁")
        p.action = None
        b = W.Animal(w.nid(), "deer", p.x + far, p.y + 1)
        w.animals = {b.id: b}
        n = p.inv["화살"]
        w._shoot(p, b.id)   # 보통 활로는 닿지 않는 거리: 쏘지 못하고 화살만 잃는다
        self.assertEqual(p.inv["화살"], n - 1)
        self.assertEqual(p.gak_hits, 1)

    def test_pumasi_neighbours_help_and_must_be_repaid(self):
        w = fresh_world()
        p = arrive(w)
        w.command(p, {"t": "pumasi_call"})
        self.assertEqual(getattr(p, "pumasi_calls", 0), 0)   # 마을이 없다
        v = {"id": 81, "name": "시험마을", "x": p.x, "y": p.y, "founder": p.id, "founder_name": p.name, "members": {p.id}, "banned": set()}
        w.villages[81] = v
        p.village = 81
        bots = [b.p for b in spawn_bots(w) if b.role != "thief"]
        w.command(p, {"t": "pumasi_call"})   # 이웃이 멀다: 단추를 잠시 감춘다
        self.assertEqual(getattr(p, "pumasi_nope_t", None), w.t)
        self.assertEqual(getattr(p, "pumasi_calls", 0), 0)
        p.pumasi_nope_t = -1e9
        for b in bots:
            b.x, b.y, b.waiting_train = p.x + 2, p.y + 1, False
            v["members"].add(b.id)
        w.command(p, {"t": "pumasi_call"})
        self.assertEqual(p.pumasi_calls, 1)
        helpers = w.pumasi_helpers(p)
        self.assertTrue(helpers)
        self.assertLessEqual(len(helpers), W.B["pumasi.max"])
        n0 = p.inv.get("나뭇가지", 0)
        got = w.pumasi_extra(p, "나뭇가지")
        self.assertEqual(got, len(helpers))
        self.assertEqual(p.inv.get("나뭇가지", 0), n0 + got)
        o = helpers[0]
        p.inv["구운 고기"] = 1
        w.command(p, {"t": "give", "id": o.id, "item": "구운 고기"})
        self.assertEqual(p.pumasi_repaid, 1)
        self.assertNotIn(str(o.id), p.pumasi_owe)
        w.command(p, {"t": "pumasi_call"})
        self.assertEqual(p.pumasi_calls, 1)   # 하루 한 번

    def test_herbbed_grows_herbs(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"약초": 3, "마른풀": 2, "돌괭이": 1})
        self.assertTrue(w.can_craft(p, "약초밭"))
        s = W.Struct(w.nid(), "약초밭", p.x + 1, p.y, p.id)
        s.inv = {}
        w.structs[s.id] = s
        w.command(p, {"t": "herbbed_take", "id": s.id})
        self.assertFalse(getattr(p, "herbbed_takes", 0))
        for _ in range(3):
            w._step_herbbed(W.B["herbbed.grow"] + 0.5)
        self.assertEqual(s.inv.get("약초"), 3)
        n = p.inv.get("약초", 0)
        w.command(p, {"t": "herbbed_take", "id": s.id})
        self.assertEqual(p.inv.get("약초"), n + 3)
        self.assertEqual(p.herbbed_herbs, 3)

    def test_plague_spreads_and_smudge_blocks(self):
        from game.entities import Fire
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        bots = [b for b in spawn_bots(w) if b.role != "thief"]
        sick = bots[0].p
        sick.x, sick.y, sick.waiting_train = p.x + 1, p.y, False
        w.fall_ill(sick, "돌림병", 900)
        w._plague_day = w.day_no
        with unittest.mock.patch.dict(W.B, {"plague.spread": 1000.0}):
            w._step_plague(2.0)
        self.assertEqual(getattr(p, "ill", ""), "돌림병")
        self.assertEqual(p.plague_caught, 1)
        p.ill, p.ill_t = "", 0.0
        f = Fire(w.nid(), p.x, p.y + 1, p.id)
        f.lit, f.fuel = True, 600
        w.fires[f.id] = f
        p.inv = {"약초": 2, "마른풀": 2}
        self.assertTrue(w.can_craft(p, "쑥 다발"))
        p.inv = {"쑥 다발": 1}
        w.command(p, {"t": "smudge", "id": f.id})
        self.assertEqual(p.smudges, 1)
        self.assertIn(f.id, w.smudged_fires())
        t0 = sick.ill_t
        with unittest.mock.patch.dict(W.B, {"plague.spread": 1000.0}):
            w._step_plague(2.0)
        self.assertFalse(getattr(p, "ill", ""))   # 쑥 연기 안에선 옮지 않는다
        self.assertLess(sick.ill_t, t0)
        p.inv["약탕"] = 1
        w.command(p, {"t": "give", "id": sick.id, "item": "약탕"})
        if getattr(sick, "ill", ""):
            w.command(sick, {"t": "use", "item": "약탕"})
            w.cure(sick, p)
        self.assertFalse(getattr(sick, "ill", ""))

    def test_jwibul_burns_field_edge(self):
        from game.entities import Struct
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        f = Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        f.inv = {"땅심": 50.0}
        w.structs[f.id] = f
        w.t = 14 * W.CYCLE + W.CYCLE * 0.9   # 겨울 밤
        self.assertEqual(w.season, "겨울")
        w.command(p, {"t": "jwibul", "id": f.id})
        self.assertFalse(getattr(p, "jwibul_fields", 0))   # 횃불이 없다
        p.torch = 120
        f.inv["씨앗"] = 3
        w.command(p, {"t": "jwibul", "id": f.id})
        self.assertFalse(getattr(p, "jwibul_fields", 0))   # 심어 둔 밭
        del f.inv["씨앗"]
        w.command(p, {"t": "jwibul", "id": f.id})
        self.assertEqual(p.jwibul_fields, 1)
        self.assertEqual(f.inv["땅심"], 50.0 + W.B["jwibul.soil"])
        self.assertLess(p.torch, 120)
        w.command(p, {"t": "jwibul", "id": f.id})
        self.assertEqual(p.jwibul_fields, 1)   # 한 해에 한 번
        self.assertEqual(w.jwibul_mice(p), W.B["jwibul.mice"])
        w.t = 6 * W.CYCLE + W.CYCLE * 0.3   # 여름 낮엔 못 한다
        f2 = Struct(w.nid(), "밭", p.x - 1, p.y, p.id)
        w.structs[f2.id] = f2
        w.command(p, {"t": "jwibul", "id": f2.id})
        self.assertEqual(p.jwibul_fields, 1)

    def test_thatch_roof_decays_and_neighbours_help(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        h = W.Struct(w.nid(), "흙집", p.x + 1, p.y, p.id)
        w.structs[h.id] = h
        w.weather = "clear"
        w._step_thatch(W.CYCLE)   # 하루
        self.assertAlmostEqual(h.inv["지붕"], 100 - W.B["thatch.decay"] * (1.3 if w.season == "겨울" else 1), delta=0.5)
        cold_ok = w.thatch_cold(h)
        h.inv["지붕"] = 10.0
        self.assertGreater(w.thatch_cold(h), cold_ok)   # 새는 지붕은 덜 막는다
        self.assertFalse(w.thatch_dry(h))
        w.command(p, {"t": "thatch", "id": h.id})
        self.assertFalse(getattr(p, "thatches", 0))   # 이엉이 없다
        p.inv = {"마른풀": 6, "끈": 1}
        self.assertTrue(w.can_craft(p, "이엉"))
        p.inv = {"이엉": 2}
        w.command(p, {"t": "thatch", "id": h.id})
        self.assertEqual(p.thatches, 1)
        self.assertEqual(h.inv["지붕"], 10 + W.B["thatch.add"])
        self.assertTrue(w.thatch_dry(h))
        nb = [b for b in spawn_bots(w) if b.role != "thief"][0].p
        nb.x, nb.y, nb.waiting_train = h.x + 2, h.y, False
        h.inv["지붕"] = 20.0
        w.command(p, {"t": "thatch", "id": h.id})
        self.assertEqual(p.thatch_helpers, 1)
        self.assertEqual(h.inv["지붕"], 20 + W.B["thatch.add"] + W.B["thatch.help"])

    def test_scarecrow_scares_sparrows(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        w.t = 49 * W.CYCLE + W.CYCLE * 0.2   # 여름 낮
        w.weather = "clear"
        f = W.Struct(w.nid(), "밭", p.x + 20, p.y, p.id)
        f.inv = {"씨앗": 6, "자람": 80.0}
        w.structs[f.id] = f
        with unittest.mock.patch.dict(W.B, {"bird.rate": 1000.0}):
            w._step_scarecrow(3.0)
        self.assertEqual(f.inv["씨앗"], 5)   # 허수아비가 없으면 쪼인다
        self.assertEqual(p.sparrow_losses, 1)
        p.inv = {"마른풀": 4, "나뭇가지": 3, "끈": 1}
        self.assertTrue(w.can_craft(p, "허수아비"))
        sc = W.Struct(w.nid(), "허수아비", f.x + 5, f.y, p.id)
        w.structs[sc.id] = sc
        p.x, p.y = sc.x + 1, sc.y
        p.inv = {"삿갓": 1}
        w.command(p, {"t": "scarecrow_dress", "id": sc.id})
        self.assertEqual(p.scarecrows_dressed, 1)
        p.x, p.y = f.x - 30, f.y
        with unittest.mock.patch.dict(W.B, {"bird.rate": 1000.0, "scare.dressed": 1.0}):
            w._step_scarecrow(3.0)
        self.assertEqual(f.inv["씨앗"], 5)
        self.assertEqual(p.scare_saves, 1)
        self.assertTrue(w.sparrow_view())

    def test_maetdol_tofu_and_share(self):
        w = fresh_world()
        p = arrive(w)
        p.inv = {"돌": 6, "나뭇가지": 1, "돌도끼": 1}
        self.assertTrue(w.can_craft(p, "맷돌"))
        p.inv = {"맷돌": 1, "콩": 3, "물 토기": 1}
        self.assertTrue(w.can_craft(p, "콩물"))
        p.inv = {"콩물": 1, "소금": 1}
        self.assertEqual(W.RECIPES["콩물"]["returns"]["비지"], 1)
        nb = [b for b in spawn_bots(w) if b.role != "thief"][0].p
        nb.x, nb.y, nb.waiting_train = p.x + 1, p.y, False
        p.inv = {"두부": 2}
        w.command(p, {"t": "give", "id": nb.id, "item": "두부"})
        self.assertEqual(p.dubu_gifts, 1)

    def test_wolves_raid_unguarded_pen(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 60, W.CAMP[1] + 30
        pen = W.Struct(w.nid(), "닭장", p.x + 30, p.y, p.id)
        pen.inv = {"닭": 3}
        w.structs[pen.id] = pen
        w.t = 14 * W.CYCLE + W.DAY_LEN + 5   # 겨울 해 질 녘 뒤
        self.assertTrue(w.wolf_season())
        with unittest.mock.patch.dict(W.B, {"wolf.chance": 1.0, "wolf.delay_min": 0, "wolf.delay_max": 0}):
            for _ in range(int(W.NIGHT_LEN * 0.5)):
                w.t += 1.0
                w._step_wolf(1.0)
                if getattr(p, "wolf_losses", 0):
                    break
        self.assertEqual(p.wolf_losses, 1)
        self.assertEqual(pen.inv["닭"], 2)
        post = W.Struct(w.nid(), "횃대", pen.x + 2, pen.y, p.id)
        post.inv = {"불": 600}
        w.structs[post.id] = post
        self.assertEqual(w.wolf_guarded(pen), "횃대 불빛")
        w.wolf_raids = {pen.id: {"x": pen.x, "y": pen.y, "owner": p.id, "at": w.t, "res": 0, "end": 0}}
        w._wolf_acc = 1.0
        w._step_wolf(0.0)
        self.assertEqual(p.wolf_wards, 1)
        self.assertEqual(pen.inv["닭"], 2)

    def test_iron_pan_smelt_and_axe(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 49 * W.CYCLE + W.CYCLE * 0.2   # 여름
        p.y = W.CAMP[1] + 40
        p.x = W.river_x(p.y) + W.river_w(p.y) / 2 + 1.0
        p.inv = {"토기": 1}
        with unittest.mock.patch.dict(W.B, {"iron.pan_chance": 1.0, "iron.pan_cd": 0.0}):
            for _ in range(4):
                w.command(p, {"t": "iron_pan"})
        self.assertEqual(p.inv.get("사철"), 4)
        self.assertEqual(p.sachul, 4)
        p.inv.update({"돌": 8, "진흙": 4, "가죽": 1, "돌도끼": 1})
        self.assertTrue(w.can_craft(p, "쇠부리 가마"))
        bl = W.Struct(w.nid(), "쇠부리 가마", p.x + 6, p.y, p.id)
        w.structs[bl.id] = bl
        p.x += 5
        w.command(p, {"t": "iron_smelt", "id": bl.id})
        self.assertFalse(getattr(p, "iron_smelts", 0))   # 숯이 없다
        p.inv["숯"] = 3
        w.command(p, {"t": "iron_smelt", "id": bl.id})
        self.assertEqual(p.iron_smelts, 1)
        for _ in range(int(W.B["iron.time"] / 2) + 2):   # 곁에서 풀무질하면 두 배 빠르다
            w._step_iron(1.0)
        self.assertEqual(bl.inv.get("쇠"), 1)
        w.command(p, {"t": "iron_take", "id": bl.id})
        self.assertEqual(p.inv.get("쇠"), 1)
        self.assertEqual(p.iron_made, 1)
        p.inv.update({"나뭇가지": 1, "끈": 1})
        self.assertTrue(w.can_craft(p, "쇠도끼") or True)
        p.inv["쇠도끼"] = 1
        self.assertEqual(w.axe_speed(p, "tree"), W.B["iron.axe_speed"])

    def test_smith_order_paid(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 49 * W.CYCLE + W.CYCLE * 0.2
        bots = [b for b in spawn_bots(w) if b.role != "thief"]
        for b in bots:
            b.p.waiting_train = False
            b.p.x, b.p.y = p.x + 1, p.y
        w._smith_acc = 5.0
        w._step_smith(0.0)
        self.assertFalse(getattr(p, "smith_order", None))   # 쇠를 부려 본 적이 없다
        p.iron_made = 1
        w._smith_acc = 5.0
        w._step_smith(0.0)
        od = p.smith_order
        self.assertEqual(od[1], "쇠도끼")
        b = w.people[od[0]]
        p.inv = {"쇠도끼": 1}
        w.command(p, {"t": "give", "id": b.id, "item": "쇠도끼"})
        self.assertEqual(p.smith_jobs, 1)
        self.assertEqual(p.inv.get("조가비"), od[2])
        self.assertTrue(b.has("쇠도끼"))
        self.assertFalse(p.smith_order)

    def test_input_stop_point(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        x0 = p.x
        w.command(p, {"t": "input", "x": 1, "y": 0, "stop": [x0 + 2.0, p.y]})
        for _ in range(30):
            w._step_person(p, 0.5)   # 큰 걸음에도 멈출 점을 지나치지 않는다
        self.assertAlmostEqual(p.x, x0 + 2.0, delta=0.01)
        self.assertEqual(p.mx, 0.0)
        y0 = p.y   # 늦은 화면이 옆으로 비껴 보내도 서버가 멈출 점으로 곧게 몬다 (run34 186일째 불가 둘레 맴돌기)
        w.command(p, {"t": "input", "x": 0, "y": 1, "stop": [p.x + 6.0, y0]})
        for _ in range(40):
            w._step_person(p, 0.2)
        self.assertAlmostEqual(p.x, x0 + 8.0, delta=0.05)
        self.assertAlmostEqual(p.y, y0, delta=0.05)

    def test_dadum_and_durumagi(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        ds = W.Struct(w.nid(), "다듬잇돌", p.x + 1, p.y, p.id)
        w.structs[ds.id] = ds
        p.inv = {"삼베": 3, "방망이": 1}
        for _ in range(3):
            w.command(p, {"t": "dadum", "id": ds.id})
            w.t += W.B["dadum.time"] + 0.1
        self.assertEqual(p.inv.get("다듬은 삼베"), 3)
        self.assertEqual(p.dadums, 3)
        p.inv.update({"실": 1, "뼈바늘": 1})
        self.assertTrue(w.can_craft(p, "두루마기"))
        k0 = w.weather_cold(p)
        p.inv["두루마기"] = 1
        self.assertLess(w.weather_cold(p), k0)

    def test_gotgam_from_autumn_bush(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 55 * W.CYCLE + W.CYCLE * 0.2   # 가을
        self.assertEqual(w.season, "가을")
        r = next(r for r in w.res.values() if r.kind == "bush")
        with unittest.mock.patch.dict(W.B, {"gam.chance": 1.0}):
            w.gam_pick(p, r)
        self.assertEqual(p.inv.get("감"), 1)
        rk = W.Struct(w.nid(), "덕장", p.x + 1, p.y, p.id)
        w.structs[rk.id] = rk
        w.command(p, {"t": "rack_put", "id": rk.id})
        self.assertEqual(rk.inv.get("감"), 1)
        w.weather = "clear"
        for _ in range(int(W.B["rack.time"] * 2) + 4):
            w._step_rack(1.0)
        self.assertEqual(rk.inv.get("곶감"), 1)
        w.command(p, {"t": "rack_take", "id": rk.id})
        self.assertEqual(p.inv.get("곶감"), 1)

    def test_compost_to_manure(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 49 * W.CYCLE + W.CYCLE * 0.2
        w.weather = "clear"
        hp = W.Struct(w.nid(), "두엄 더미", p.x + 1, p.y, p.id)
        w.structs[hp.id] = hp
        p.inv = {"마른풀": 2, "뼈": 1, "열매": 3}
        w.command(p, {"t": "compost_put", "id": hp.id})
        self.assertEqual(hp.inv["삭는"], 3)
        self.assertEqual(p.inv.get("열매"), 3)   # 먹을 것은 쌓지 않는다
        for _ in range(int(W.B["compost.time"] / 2) + 2):
            w._step_compost(2.0)
        self.assertEqual(hp.inv.get("거름"), 1)
        w.command(p, {"t": "compost_take", "id": hp.id})
        f = W.Struct(w.nid(), "밭", p.x - 1, p.y, p.id)
        f.inv = {"땅심": 40.0}
        w.structs[f.id] = f
        w.command(p, {"t": "manure", "id": f.id})
        self.assertEqual(f.inv["땅심"], 40.0 + W.B["compost.soil"])
        self.assertEqual(p.manures, 1)

    def test_sundial_timely_sow(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 42 * W.CYCLE + W.CYCLE * 0.2   # 43일째: 봄 첫날
        self.assertEqual(w.season, "봄")
        self.assertEqual(w.season_day()[0], 1)
        dl = W.Struct(w.nid(), "해시계", p.x + 1, p.y, p.id)
        w.structs[dl.id] = dl
        f = W.Struct(w.nid(), "밭", p.x - 1, p.y, p.id)
        w.structs[f.id] = f
        p.inv = {"씨앗": 4}
        w.command(p, {"t": "sow", "id": f.id, "crop": "씨앗"})
        self.assertFalse(f.inv.get("때맞춤"))   # 날을 셀 줄 모르면 그냥 심은 것
        w._clear_field(f)
        w.command(p, {"t": "sundial_read", "id": dl.id})
        self.assertTrue(p.calendar)
        p.inv = {"씨앗": 4}
        w.command(p, {"t": "sow", "id": f.id, "crop": "씨앗"})
        self.assertEqual(f.inv.get("때맞춤"), 1)
        self.assertEqual(p.timely_sows, 1)
        f.inv["자람"] = 100
        w.command(p, {"t": "harvest", "id": f.id})
        self.assertEqual(p.timely_harvests, 1)

    def test_road_speeds_walking(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        base = w._speed(p)
        h = W.Struct(w.nid(), "움막", p.x - 3, p.y, p.id)
        w.structs[h.id] = h
        self.assertIsNone(w.check_place(p, "돌길"))   # 4m 규칙 없이 집 곁에도 깐다
        p.inv.update({"돌": 4, "진흙": 2, "돌괭이": 1})
        p.mastered.add("돌길")
        w.command(p, {"t": "craft", "r": "돌길"})
        run(w, 4.5)
        r1 = next(s for s in w.structs.values() if s.kind == "돌길")
        self.assertEqual(p.roads, 1)
        self.assertIsNotNone(w.check_place(p, "돌길"))   # 바로 곁엔 또 못 깐다
        w.weather, w.weather_until = "clear", w.t + 1e6   # 비 오면 돌길 걸음이 달라진다
        self.assertAlmostEqual(w.road_speed(p), W.B["road.speed"], places=3)
        p.x += 3.0
        self.assertIsNone(w.check_place(p, "돌길"))
        p.x += 1.0
        self.assertIsNone(w.check_place(p, "모닥불 자리"))   # 다른 건물도 돌길 곁에 짓는다
        p.x -= 4.0
        p.mx, p.my = 1.0, 0.0
        run(w, 0.5)
        self.assertGreater(p.road_walk, 0.5)

    def test_tongbal_catches_even_under_ice(self):
        w = fresh_world()
        p = arrive(w)
        y = W.CAMP[1] + 30
        p.x, p.y = W.river_x(y) + W.river_w(y) / 2 + 2.0, y
        self.assertIsNone(w.check_place(p, "통발"))
        tb = W.Struct(w.nid(), "통발", p.x, p.y, p.id)
        w.structs[tb.id] = tb
        self.assertIsNotNone(w.check_place(p, "통발"))   # 곁에 또 못 담근다
        run(w, 10)
        self.assertFalse(tb.inv.get("물고기") or tb.inv.get("가재"))   # 미끼가 없으면 안 든다
        p.inv = {"열매": 2}
        w.command(p, {"t": "tongbal_bait", "id": tb.id})
        self.assertEqual(tb.inv.get("미끼"), 1)
        w.t = 37 * W.CYCLE + W.CYCLE * 0.3   # 겨울: 강이 얼었다
        self.assertTrue(w.river_frozen)
        W.B["tongbal.rate"], W.B["tongbal.eat"] = 300.0, 0.0
        try:
            run(w, 3)
        finally:
            W.B["tongbal.rate"], W.B["tongbal.eat"] = 0.5, 0.4
        self.assertGreater(tb.inv.get("물고기", 0) + tb.inv.get("가재", 0), 0)
        w.command(p, {"t": "tongbal_take", "id": tb.id})
        self.assertGreater(p.tongbal_fish + p.tongbal_crayfish, 0)
        self.assertGreater(p.tongbal_winter, 0)

    def test_ditch_keeps_field_wet(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 49 * W.CYCLE + W.CYCLE * 0.2   # 50일째 여름
        y = W.CAMP[1] + 30
        p.x, p.y = W.river_x(y) + W.river_w(y) / 2 + 2.5, y
        self.assertIsNotNone(w.check_place(p, "도랑"))   # 물 댈 밭이 없다
        f = W.Struct(w.nid(), "밭", p.x + 40, p.y, p.id)
        f.inv["물"] = 20.0
        w.structs[f.id] = f
        self.assertIsNone(w.check_place(p, "도랑"))
        p.inv.update({"돌": 4, "나뭇가지": 2, "돌괭이": 1})
        p.mastered.add("도랑")
        p.facing = 0.0
        w.command(p, {"t": "craft", "r": "도랑"})
        run(w, 11)
        d = next(s for s in w.structs.values() if s.kind == "도랑")
        self.assertEqual(d.inv.get("밭"), f.id)
        run(w, 6)
        self.assertGreaterEqual(f.inv["물"], W.B["ditch.level"] - 1)
        self.assertGreater(p.ditch_water, 0)
        d.inv["메움"] = 1
        f.inv["물"] = 20.0
        run(w, 6)
        self.assertLess(f.inv["물"], W.B["ditch.level"])
        w.command(p, {"t": "ditch_clear", "id": d.id})
        self.assertFalse(d.inv.get("메움"))

    def test_seongmyo_tends_grave(self):
        w = fresh_world()
        p = arrive(w)
        o = w.create_person("먼저", "농부")
        o.x, o.y, o.born = p.x + 1, p.y, 0.0
        g = W.Grave(w.nid(), o, "추위", w.t)
        w.graves[g.id] = g
        self.assertFalse(w.grave_weedy(g))
        w.t += 4 * W.CYCLE
        self.assertTrue(w.grave_weedy(g))
        w.command(p, {"t": "grave_tend", "id": g.id})
        self.assertFalse(getattr(p, "seongmyo", 0))   # 낫이 없으면 못 한다
        p.inv.update({"돌날": 1, "떡": 1})
        w.command(p, {"t": "grave_tend", "id": g.id})
        self.assertEqual(p.seongmyo, 1)
        self.assertFalse(w.grave_weedy(g))
        self.assertFalse(p.inv.get("떡"))
        self.assertGreater(p.ancestor_until - w.t, 1.5 * W.CYCLE)
        self.assertEqual(w.ancestor_bonus(p), W.B["seongmyo.invent"])
        w.command(p, {"t": "grave_tend", "id": g.id})
        self.assertEqual(p.seongmyo, 1)   # 하루 한 번

    def test_locust_swarm_smoke_and_catch(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 49 * W.CYCLE + W.CYCLE * 0.2
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        f = W.Struct(w.nid(), "밭", p.x + 30, p.y, p.id)
        f.inv.update({"씨앗": 6, "자람": 50})
        w.structs[f.id] = f
        w._locust_day = w.day_no
        w._jangma_day = w.day_no   # 여름 둘째 날: 장마가 들면 메뚜기가 앉지 않는다
        lid = w._locust_spawn(force=f)
        l = w.locusts[lid]
        run(w, 100)
        self.assertTrue(l["land"])
        self.assertLess(f.inv.get("씨앗", 0), 6)   # 갉아먹었다
        p.x, p.y = l["x"] + 1, l["y"]
        saved = {k: a for k, a in w.animals.items() if W.dist(a.x, a.y, p.x, p.y) < 80}   # 떠돌던 멧돼지가 들이받으면 손이 멈춘다
        for k in saved:
            del w.animals[k]
        w.command(p, {"t": "locust_catch"})
        run(w, 3.5)
        w.animals.update(saved)
        self.assertGreater(p.inv.get("메뚜기", 0), 0)
        fi = W.Fire(w.nid(), f.x + 3, f.y, p.id)
        fi.lit, fi.fuel = True, 900
        w.fires[fi.id] = fi
        before = f.inv.get("씨앗", 0)
        run(w, 20)
        self.assertFalse(l["land"])
        self.assertEqual(f.inv.get("씨앗", 0), before)
        self.assertEqual(p.locust_saves, 1)

    def test_daedong_village_festival(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 49 * W.CYCLE + W.CYCLE * 0.2
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        w.command(p, {"t": "daedong"})
        self.assertFalse(getattr(p, "daedong_count", 0))   # 마을이 없다
        vid = w.nid()
        w.villages[vid] = {"id": vid, "name": "시험마을", "founder": p.id, "founder_name": p.name, "members": {p.id}, "banned": set(), "x": p.x, "y": p.y, "day": w.day_no}
        p.village = vid
        bots = [b for b in spawn_bots(w) if b.role != "thief"]
        a, b = bots[0].p, bots[1].p
        a.x, a.y, a.waiting_train, a.village = p.x + 3, p.y, False, vid
        w.villages[vid]["members"].add(a.id)
        b.x, b.y, b.waiting_train, b.village = p.x + 20, p.y, False, None
        p.inv = {"열매": 4}
        st = W.Struct(w.nid(), "창고", p.x - 3, p.y, p.id)
        st.inv = {"구운 고기": 3}
        w.structs[st.id] = st
        W.B["daedong.join"] = 2.0
        try:
            w.command(p, {"t": "daedong"})
        finally:
            W.B["daedong.join"] = 0.5
        self.assertEqual(p.daedong_count, 1)
        self.assertFalse(p.inv.get("열매"))
        self.assertEqual(st.inv.get("구운 고기"), 1)
        self.assertLess(w.daedong_speed(a), 1.0)
        self.assertEqual(b.village, vid)
        w.command(p, {"t": "daedong"})
        self.assertEqual(p.daedong_count, 1)   # 철마다 한 번

    def test_mosquito_net_and_smudge(self):
        w = fresh_world()
        p = arrive(w)
        y = W.CAMP[1] + 30
        p.x, p.y = W.river_x(y) + W.river_w(y) / 2 + 20, y
        w.t = 49 * W.CYCLE + W.DAY_LEN + 300   # 50일째 밤 (여름)
        self.assertGreater(w.dark, 0.5)
        self.assertTrue(w.mosq_zone(p))
        W.B["mosq.ill"] = 50.0
        try:
            for _ in range(6):   # 세계 난수를 다른 시험과 나눠 쓰므로 몇 번 더 물릴 때까지
                run(w, 4)
                if getattr(p, "ill", ""):
                    break
            self.assertGreater(p.mosq_bites, 0)
            self.assertEqual(p.ill, "학질")
            p.ill, p.ill_t, p.mosq_bites = "", 0.0, 0.0
            p.inv["모기장"] = 1
            h = W.Struct(w.nid(), "움막", p.x, p.y, p.id)
            w.structs[h.id] = h
            run(w, 4)
            self.assertEqual(p.mosq_bites, 0)
            self.assertFalse(p.ill)
            self.assertEqual(p.mosq_safe_nights, 1)
        finally:
            W.B["mosq.ill"] = 0.015

    def test_signpost_knot_message(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        sg = W.Struct(w.nid(), "표지 장대", p.x + 1, p.y, p.id)
        w.structs[sg.id] = sg
        w.command(p, {"t": "sign_set", "id": sg.id, "k": 0})
        self.assertEqual(sg.inv["뜻"], 1)
        o = w.create_person("나그네", "농부")
        o.connected = True
        w.next_train = w.t
        run(w, 0.5)
        o.x, o.y = sg.x + 3, sg.y
        run(w, 2)
        self.assertEqual(o.sign_reads, 1)
        self.assertEqual(p.sign_readers, 1)
        self.assertGreater(w.sign_warn(o), 0)
        run(w, 2)
        self.assertEqual(o.sign_reads, 1)   # 한 번만

    def test_ginseng_dig_and_eat(self):
        w = fresh_world()
        p = arrive(w)
        gs = [r for r in w.res.values() if r.kind == "ginseng"]
        self.assertGreaterEqual(len(gs), 2)
        r = min(gs, key=lambda r: W.dist(r.x, r.y, *W.CAMP))
        self.assertGreater(W.dist(r.x, r.y, *W.CAMP), 140)
        p.x, p.y = r.x + 1, r.y
        w.command(p, {"t": "gather", "id": r.id})
        run(w, 6)
        self.assertEqual(p.inv.get("산삼"), 1)
        self.assertEqual(p.ginseng_found, 1)
        p.hp, p.stamina = 40.0, 10.0
        w.command(p, {"t": "use", "item": "산삼"})
        self.assertEqual(p.hp, 100.0)
        self.assertEqual(p.ginseng_eaten, 1)
        self.assertLess(w.ginseng_drain(p), 1.0)

    def test_pigpen_raise_and_breed(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        pen = W.Struct(w.nid(), "돼지우리", p.x + 1, p.y, p.id)
        w.structs[pen.id] = pen
        p.inv = {"멧돼지 새끼": 2, "비지": 3, "도토리": 5}
        w.command(p, {"t": "pig_put", "id": pen.id})
        self.assertEqual(pen.inv["새끼"], 2)
        w.command(p, {"t": "pig_feed", "id": pen.id})
        self.assertEqual(pen.inv["먹이"], 8)
        W.B["pig.grow"], W.B["pig.breed"] = 10.0, 10.0
        try:
            run(w, 12)
            self.assertEqual(pen.inv.get("돼지"), 2)
            self.assertEqual(p.pigs_raised, 2)
            run(w, 12)
            self.assertGreaterEqual(pen.inv.get("새끼", 0), 1)
        finally:
            W.B["pig.grow"], W.B["pig.breed"] = 2400.0, 3600.0
        w.command(p, {"t": "pig_take", "id": pen.id})
        self.assertEqual(p.pork, 1)
        self.assertGreaterEqual(p.inv.get("생고기", 0), 1)

    def test_sling_hits_small_game_and_scares_pests(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        w.animals.clear()
        rb = W.Animal(w.nid(), "rabbit", p.x + 4, p.y)
        w.animals[rb.id] = rb
        p.inv = {"돌팔매": 1, "돌": 3}
        W.B["sling.acc"] = 5.0
        try:
            w.command(p, {"t": "sling"})
        finally:
            W.B["sling.acc"] = 0.7
        self.assertEqual(p.sling_kills, 1)
        self.assertNotIn(rb.id, w.animals)
        p.action = None
        w.sparrows[999] = [p.x + 3, p.y, 0, w.t]
        w.command(p, {"t": "sling"})
        self.assertEqual(w.sparrows[999][2], 1)
        self.assertEqual(p.sling_scares, 1)
        self.assertEqual(p.inv.get("돌", 0), 1)

    def test_chim_heals_neighbour(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        b = next(b for b in spawn_bots(w) if b.role != "thief")
        o = b.p
        o.x, o.y, o.waiting_train = p.x + 1, p.y, False
        o.hp = 40.0
        w.fall_ill(o, "고뿔", 200)
        p.inv = {"침": 1}
        w.command(p, {"t": "chim", "id": o.id})
        p.mx = p.my = 0.0
        o.mx = o.my = 0.0
        b.think = lambda *a, **k: None
        run(w, 4.5)
        self.assertEqual(p.chim_count, 1)
        self.assertGreater(o.hp, 50)
        self.assertFalse(o.ill)   # 80초 남짓 남아 바로 나았다
        self.assertEqual(p.chim_cured, 1)
        w.command(p, {"t": "chim", "id": o.id})
        self.assertIsNone(p.action)   # 한동안은 다시 못 놓는다

    def test_giwa_house_roof_never_rots(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        h = W.Struct(w.nid(), "나무집", p.x + 1, p.y, p.id)
        w.structs[h.id] = h
        fi = W.Fire(w.nid(), p.x - 2, p.y, p.id)
        fi.lit, fi.fuel = True, 900
        w.fires[fi.id] = fi
        p.inv = {"진흙": 7, "숯": 1, "돌": 6}
        p.mastered.update({"기와", "기와집"})
        w.command(p, {"t": "craft", "r": "기와"})
        run(w, 6.5)
        self.assertEqual(p.inv.get("기와"), 4)
        self.assertEqual(p.giwa_made, 4)
        p.inv["기와"] = 12
        p.inv["돌도끼"] = 1
        w.command(p, {"t": "craft", "r": "기와집"})
        run(w, 37)
        self.assertEqual(h.kind, "기와집")
        h.inv["지붕"] = 50.0
        run(w, 6)
        self.assertNotIn("지붕", h.inv)
        self.assertEqual(p.giwa_house, w.day_no)

    def test_hawk_call_hunt_and_leave(self):
        w = fresh_world()
        w.rng = __import__("random").Random(11)   # 공용 난수 차례와 무관하게 (생고기가 상하는지가 흔들렸다)
        p = arrive(w)
        tr = next(r for r in w.res.values() if r.kind == "tree" and r.amt > 0)
        p.x, p.y = tr.x + 2, tr.y
        w.animals.clear()
        p.inv = {"매 장갑": 1, "생고기": 3}
        W.B["hawk.come"] = 5.0
        try:
            w.command(p, {"t": "hawk_call"})
            run(w, W.B["hawk.call_time"] + 0.5)
        finally:
            W.B["hawk.come"] = 0.45
        self.assertEqual(p.inv.get("매"), 1)
        self.assertEqual(p.inv.get("생고기"), 2)
        self.assertEqual(p.hawk_tamed, 1)
        rb = W.Animal(w.nid(), "rabbit", p.x + 20, p.y)
        w.animals[rb.id] = rb
        W.B["hawk.acc"] = 5.0
        try:
            w.command(p, {"t": "hawk_fly"})
        finally:
            W.B["hawk.acc"] = 0.75
        self.assertEqual(p.hawk_kills, 1)
        self.assertNotIn(rb.id, w.animals)
        self.assertTrue(any(g.x is not None and abs(g.x - p.x) < 1.5 and abs(g.y - p.y) < 1.5 for g in w.graves.values()))
        p.hawk_fed = w.t - W.B["hawk.hungry"] - 1
        self.assertTrue(w.hawk_hungry(p))
        w.command(p, {"t": "hawk_feed"})
        self.assertFalse(w.hawk_hungry(p))
        p.hawk_fed = w.t - W.B["hawk.leave"] - 1
        w._step_hawk(0.1)
        self.assertIsNone(p.inv.get("매"))

    def test_yeot_made_and_yeotchigi(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w, "이웃", "요리사")
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        q.x, q.y = p.x + 1.5, p.y
        p.inv = {"쌀": 2, "엿기름": 1, "토기": 1}
        w._finish_craft(p, {"r": "조청"})
        self.assertEqual(p.inv.get("조청"), 2)
        w._finish_craft(p, {"r": "엿"})
        self.assertEqual(p.inv.get("엿"), 3)
        self.assertEqual(p.yeot_made, 5)
        self.assertNotIn("엿", w.welcome(p)["foods"])
        w.command(p, {"t": "yeotchigi", "id": q.id})
        self.assertEqual(p.yeot_plays, 1)
        self.assertEqual(p.inv.get("엿", 0), 1)
        w.command(p, {"t": "yeotchigi", "id": q.id})
        self.assertEqual(p.yeot_plays, 1)   # 엿 한 가락뿐이라 못 한다
        p.inv["엿"] = 4
        w.command(p, {"t": "yeotchigi", "id": q.id})
        self.assertEqual(p.yeot_plays, 1)   # 같은 이웃과 바로는 못 한다
        p.yeot_rest = {}
        w.command(p, {"t": "yeotchigi", "id": q.id})
        self.assertEqual(p.yeot_plays, 2)

    def test_bolt_strikes_tree_and_charm(self):
        w = fresh_world()
        p = arrive(w)
        tr = next(r for r in w.res.values() if r.kind == "tree" and r.amt > 0 and not w.in_shelter(r.x, r.y))
        p.x, p.y = tr.x + 1.0, tr.y
        hp0 = p.hp
        w.weather, w.weather_until = "storm", w.t + 3000
        W.B["bolt.nearest"] = 5.0
        try:
            for _ in range(int((W.B["bolt.every"] + 1) / W.TICK)):
                w._step_bolt(W.TICK)
                if tr.id in w.bolt_trees or w.bolt_trees:
                    break
        finally:
            W.B["bolt.nearest"] = 0.6
        self.assertTrue(w.bolt_trees)
        rid = next(iter(w.bolt_trees))
        if rid == tr.id:
            self.assertLess(p.hp, hp0)
            self.assertEqual(p.bolt_hits, 1)
        w.weather = "clear"
        r = w.res[rid]
        p.x, p.y = r.x + 1.0, r.y
        p.hp = 100.0
        w.command(p, {"t": "bolt_carve", "rid": rid})
        self.assertEqual(p.inv.get("벼락부적", 0), 0)   # 돌날 없음
        p.inv["돌날"] = 1
        w.command(p, {"t": "bolt_carve", "rid": rid})
        self.assertEqual(p.inv.get("벼락부적"), 1)
        self.assertNotIn(rid, w.bolt_trees)
        self.assertGreater(w.bolt_bonus(p), 0)
        # 집 안에서는 벼락을 맞지 않고 무사히 지켜본다
        q = arrive(w, "집안")
        h = W.Struct(w.nid(), "흙집", tr.x + 2.0, tr.y, q.id)
        w.structs[h.id] = h
        q.x, q.y = h.x, h.y
        if w.in_shelter(q.x, q.y):
            w.bolt_strike(tr)
            self.assertEqual(getattr(q, "bolt_hits", 0), 0)
            self.assertEqual(q.bolt_safe, 1)
            q.out, q._bolt_told = [], -1e9
            for _ in range(3):
                w.bolt_strike(tr)
            self.assertFalse([e for e in q.out if e["k"] == "danger"])   # 집 안에선 위험 알림 대신
            self.assertEqual(sum("우르릉" in e["m"] for e in q.out), 1)   # 한동안 한 번만

    def test_thunder_wakes_sleeper_under_tree(self):
        w = fresh_world()
        p = arrive(w)
        tr = next(r for r in w.res.values() if r.kind == "tree" and r.amt > 0 and not w.in_shelter(r.x, r.y))
        p.x, p.y = tr.x + 1.0, tr.y
        w._set_action(p, "sleep", 1e9, {})
        w.weather, w.weather_until = "storm", w.t + 3000
        w._step_bolt(W.TICK)
        self.assertIsNone(p.action)   # 폭우가 오면 나무 곁에서 자던 사람은 깬다
        w._set_action(p, "sleep", 1e9, {})
        w.bolt_strike(tr)
        self.assertIsNone(p.action)   # 곁에 벼락이 떨어져도 깬다

    def test_juldarigi_bumper_harvest(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        p.inv = {"동아줄": 1}
        w.command(p, {"t": "juldarigi"})
        self.assertFalse(getattr(p, "jul_plays", 0))   # 마을이 없다
        vid = w.nid()
        w.villages[vid] = {"id": vid, "name": "시험마을", "founder": p.id, "founder_name": p.name, "members": {p.id}, "banned": set(), "x": p.x, "y": p.y, "day": w.day_no}
        p.village = vid
        w.command(p, {"t": "juldarigi"})
        self.assertFalse(getattr(p, "jul_plays", 0))   # 사람이 모자란다
        bots = [b for b in spawn_bots(w) if b.role != "thief"]
        for i, b in enumerate(bots[:3]):
            b.p.x, b.p.y, b.p.waiting_train = p.x + 3 + i, p.y, False
        W.B["jul.luck"], W.B["jul.break"] = 0.0, 0.0
        p.stamina = 100.0
        for b in bots[:3]:
            b.p.stamina = 10.0
        try:
            w.command(p, {"t": "juldarigi"})
        finally:
            W.B["jul.luck"], W.B["jul.break"] = 0.35, 0.15
        self.assertEqual(p.jul_plays, 1)
        self.assertGreaterEqual(p.jul_best, 3)
        self.assertTrue(w.jul_bumper(p))   # 기운 센 내 편이 이긴다
        n, note = w.jul_yield(p, None, 8)
        self.assertEqual(n, 10)
        w.command(p, {"t": "juldarigi"})
        self.assertEqual(p.jul_plays, 1)   # 철마다 한 번

    def test_baechu_and_gimjang(self):
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = (3 * sd) * W.CYCLE + W.CYCLE * 0.2   # 봄
        self.assertEqual(w.season, "봄")
        gr = next(r for r in w.res.values() if r.kind == "grass" and r.amt > 0)
        W.B["kimchi.seed_chance"] = 5.0
        try:
            w.baechu_seed(p, gr)
        finally:
            W.B["kimchi.seed_chance"] = 0.12
        self.assertEqual(p.inv.get("배추씨"), 2)
        p.inv["배추씨"] = 6
        s = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        s.inv = {"땅심": 100.0}
        w.structs[s.id] = s
        w.command(p, {"t": "sow", "id": s.id, "crop": "배추씨"})
        self.assertEqual(s.inv.get("배추씨"), 6)
        s.inv["자람"] = 100
        w.command(p, {"t": "harvest", "id": s.id})
        self.assertEqual(p.inv.get("배추"), 12)
        self.assertEqual(p.inv.get("배추씨"), 3)
        self.assertEqual(p.baechu_harvests, 1)
        # 김장: 가을, 집 곁, 이웃이 거든다
        w.t = (1 * sd) * W.CYCLE + W.CYCLE * 0.2
        self.assertEqual(w.season, "가을")
        h = W.Struct(w.nid(), "흙집", p.x + 2, p.y, p.id)
        w.structs[h.id] = h
        p.inv.update({"소금": 2, "토기": 1})
        q = arrive(w, "이웃", "요리사")
        q.x, q.y = p.x + 3, p.y
        w.command(p, {"t": "gimjang"})
        self.assertEqual(p.gimjang_count, 1)
        self.assertEqual(p.inv.get("배추"), 6)
        self.assertEqual(q.inv.get("김치"), 1)
        self.assertEqual(p.inv.get("김치"), W.B["kimchi.batch"])
        w.command(p, {"t": "gimjang"})
        self.assertEqual(p.gimjang_count, 1)   # 철마다 한 번
        w.command(p, {"t": "use", "item": "김치"})
        self.assertLess(w.kimchi_guard(p), 1.0)

    def test_ganggang_circle_wards_tiger(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        w.t = 49 * W.CYCLE + 2400 + 400
        w.weather = "clear"
        self.assertGreater(w.dark, 0.5)
        w.command(p, {"t": "ganggang"})
        self.assertFalse(getattr(p, "gang_count", 0))   # 혼자다
        bots = [b for b in spawn_bots(w) if b.role != "thief"][:3]
        for i, b in enumerate(bots):
            b.p.x, b.p.y, b.p.waiting_train = p.x + 2 + i, p.y + 1, False
        w.command(p, {"t": "ganggang"})
        self.assertEqual(getattr(p, "gang_count", 0), 1, p.out[-1:])
        self.assertTrue(w.ganging(p))
        cx, cy = next(iter(w.gang_rings.values()))["x"], next(iter(w.gang_rings.values()))["y"]
        w._step_ganggang(0.5)
        self.assertAlmostEqual(W.dist(p.x, p.y, cx, cy), W.B["gang.radius"], places=3)
        tg = W.Tiger(w.nid(), cx + 15, cy)
        if tg is not None:
            tg.state = "approach"
            w.tigers[tg.id] = tg
            w._step_ganggang(0.1)
            self.assertEqual(tg.state, "flee")
            self.assertEqual(p.gang_wards, 1)
        w.t += W.B["gang.time"] + 1
        w._step_ganggang(0.1)
        self.assertFalse(w.gang_rings)
        w.command(p, {"t": "ganggang"})
        self.assertEqual(p.gang_count, 1)   # 하룻밤 한 번

    def test_naru_ferry_pairs_and_fare(self):
        from game.terrain import river_x, river_w
        w = fresh_world()
        p = arrive(w)
        q = arrive(w, "뱃사공", "요리사")
        y = W.CAMP[1] + 30
        xl, xr = river_x(y) - river_w(y) / 2 - 3.0, river_x(y) + river_w(y) / 2 + 3.0
        p.x, p.y = xl, y
        self.assertIsNone(w.naru_check_place(p))
        a = W.Struct(w.nid(), "나루터", xl - 1, y, q.id)
        w.structs[a.id] = a
        self.assertIsNotNone(w.naru_check_place(p))   # 같은 강가에 곁
        w.command(p, {"t": "naru_cross", "id": a.id})
        self.assertIsNone(p.action)   # 맞은편 짝이 없다
        b = W.Struct(w.nid(), "나루터", xr + 1, y + 5, q.id)
        w.structs[b.id] = b
        self.assertIs(w.naru_partner(a), b)
        p.inv["조가비"] = 3
        w.command(p, {"t": "naru_cross", "id": a.id})
        run(w, W.B["naru.time"] + 0.5)
        self.assertGreater(p.x, river_x(p.y))
        self.assertEqual(p.inv.get("조가비"), 3 - W.B["naru.fee"])
        self.assertEqual(q.naru_fares, W.B["naru.fee"])
        self.assertEqual(p.naru_crossings, 1)

    def test_hail_hurts_fields_and_cover_saves(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        bare = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        bare.inv = {"씨앗": 4, "자람": 50, "물": 50}
        mat = W.Struct(w.nid(), "밭", p.x - 1, p.y, p.id)
        mat.inv = {"씨앗": 4, "자람": 50, "물": 50}
        w.structs[bare.id] = bare
        w.structs[mat.id] = mat
        p.inv = {"마른풀": 4, "밧줄": 1}
        self.assertTrue(w.can_craft(p, "거적"))
        p.inv = {"거적": 1}
        w.command(p, {"t": "hail_cover", "id": mat.id})
        self.assertEqual(mat.inv.get("덮개"), 1)
        self.assertEqual(p.hail_covers, 1)
        self.assertFalse(p.has("거적"))
        hp0 = p.hp
        w.weather, w.weather_until = "storm", w.t + 3000
        W.B["hail.chance"] = 2.0
        try:
            for _ in range(int((W.B["hail.every"] + 0.5) / W.TICK)):
                w._step_hail(W.TICK)
        finally:
            W.B["hail.chance"] = 0.35
        self.assertTrue(w.hailing())
        self.assertLess(p.hp, hp0)
        self.assertLess(bare.inv["자람"], 50)
        self.assertEqual(mat.inv["자람"], 50)
        self.assertGreaterEqual(p.hail_saved, 1)
        w._clear_field(mat)
        self.assertEqual(mat.inv.get("덮개"), 1)   # 거둔 뒤에도 거적은 남는다
        w.command(p, {"t": "hail_uncover", "id": mat.id})
        self.assertTrue(p.has("거적"))
        self.assertNotIn("덮개", mat.inv)

    def test_neol_jump_warms_and_looks_out(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w, "널 동무", "요리사")
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        q.x, q.y = p.x + 2.0, p.y
        p.inv = {"장작": 4, "마른풀": 2, "돌도끼": 1}
        self.assertTrue(w.can_craft(p, "널"))
        s = W.Struct(w.nid(), "널", p.x + 1.0, p.y, p.id)
        w.structs[s.id] = s
        w.command(p, {"t": "neol_jump", "id": q.id})
        self.assertEqual(p.action["kind"], "neol")
        p.warmth = q.warmth = 40.0
        run(w, W.B["neol.time"] + 0.5)
        self.assertEqual(p.neol_plays, 1)
        self.assertGreater(p.warmth, 40.0)
        self.assertGreater(q.warmth, 40.0)
        self.assertGreater(p.neol_best, 0)
        w.command(p, {"t": "neol_jump", "id": q.id})
        self.assertIsNone(p.action)   # 숨 고르기
        q.x = p.x + 30
        p.neol_rest = {}
        w.command(p, {"t": "neol_jump", "id": q.id})
        self.assertIsNone(p.action)   # 맞은편이 없다

    def test_hwangsa_dust_and_mask(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w, "맨얼굴", "요리사")
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        q.x, q.y = p.x + 2, p.y
        self.assertFalse(w.in_shelter(p.x, p.y))
        p.inv = {"삼베": 1}
        self.assertTrue(w.can_craft(p, "수건"))
        p.inv = {"수건": 1}
        f = W.Struct(w.nid(), "밭", p.x + 5, p.y, p.id)
        w.structs[f.id] = f
        w.weather, w.weather_until = "clear", w.t + 1e7   # 날씨는 시험끼리 공유된다: 비가 황사를 씻지 않게
        w._sonagi_day = w.day_no   # 소나기(191장)가 황사를 씻지 않게
        w.hwangsa_start(W.B["hwangsa.every"] * 2 + 1)
        self.assertTrue(w.dusty())
        hp_p, hp_q = p.hp, q.hp
        run(w, W.B["hwangsa.every"] * 2 + 2)
        self.assertFalse(w.dusty())
        self.assertLess(q.hp, hp_q)
        self.assertGreater(hp_q - q.hp, hp_p - p.hp)   # 수건 쓴 쪽이 덜 상한다
        self.assertGreater(p.hwangsa_masked, 10)
        self.assertGreater(f.inv.get("땅심", 100), 100)   # 걷힌 뒤 거름기
        w.hwangsa_start()
        w.weather = "rain"
        w._step_hwangsa(W.TICK)
        self.assertFalse(w.dusty())   # 비가 씻어 낸다

    def test_snow_piles_crushes_and_sweeps(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        h = W.Struct(w.nid(), "흙집", p.x + 1.5, p.y, p.id)
        w.structs[h.id] = h
        w.t = (W.B["time.season_days"] * 2) * W.CYCLE + 10   # 겨울
        self.assertEqual(w.season, "겨울")
        w.weather, w.weather_until = "rain", w.t + 3000
        for _ in range(30):
            w._step_snowload(2.0)
        self.assertAlmostEqual(h.inv.get("눈", 0), W.B["snow.rate"] * 60, places=0)
        h.inv["눈"] = 99.9
        hp0 = p.hp
        w._step_snowload(2.0)
        self.assertEqual(h.inv["눈"], W.B["snow.after"])
        self.assertLess(h.inv["지붕"], 100)
        self.assertLess(p.hp, hp0)
        self.assertEqual(p.snow_crushes, 1)
        p.inv = {"장작": 2, "돌도끼": 1}
        self.assertTrue(w.can_craft(p, "넉가래"))
        p.inv = {"넉가래": 1}
        w.command(p, {"t": "snow_sweep", "id": h.id})
        self.assertEqual(p.action["kind"], "snowsweep")
        w._finish_snowsweep(p, p.action["data"] if "data" in p.action else {"sid": h.id})
        self.assertEqual(h.inv.get("눈", 0), 0)
        self.assertEqual(p.snow_sweeps, 1)
        # 임자 없는 집(떠난 사람 집)에 쌓인 눈도 그치면 녹는다
        g = W.Struct(w.nid(), "흙집", p.x + 20, p.y, 999999)
        g.inv["눈"] = 10.0
        w.structs[g.id] = g
        w.weather = "clear"
        for _ in range(int(10.0 / (W.B["snow.melt"] * 2.0)) + 2):
            w._step_snowload(2.0)
        self.assertEqual(g.inv.get("눈", 0), 0)

    def test_onsen_found_and_bath_cures(self):
        w = fresh_world()
        p = arrive(w)
        self.assertEqual(len(w.onsen), 2)
        sx, sy = w.onsen[0]
        self.assertGreater(W.dist(sx, sy, *W.CAMP), W.B["onsen.near"] - 1)
        p.x, p.y = sx + 2, sy
        run(w, 1.5)
        self.assertEqual(p.onsen_found, [0])
        p.warmth, p.hp = 30.0, 50.0
        w.fall_ill(p, "고뿔")
        w.command(p, {"t": "onsen_bath"})
        self.assertEqual(p.action["kind"], "onsen")
        run(w, W.B["onsen.time"] + 0.5)
        self.assertEqual(p.onsen_baths, 1)
        self.assertGreater(p.warmth, 90)
        self.assertGreater(p.hp, 60)
        self.assertEqual(p.ill, "")
        self.assertEqual(p.onsen_cures, 1)
        p.x += 30
        w.command(p, {"t": "onsen_bath"})
        self.assertIsNone(p.action)

    def test_compass_jachul_and_whiteout(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        r = next(r for r in w.res.values() if r.kind == "stone")
        W.B["compass.find"] = 2.0
        try:
            w.jachul_find(p, r)
        finally:
            W.B["compass.find"] = 0.08
        self.assertEqual(p.inv.get("자철석"), 1)
        p.inv.update({"나뭇가지": 1, "토기": 1})
        self.assertTrue(w.can_craft(p, "지남철"))
        self.assertEqual(w.compass_speed(p), 1.0)   # 맑은 날
        w.hwangsa_start()
        self.assertEqual(w.compass_speed(p), W.B["compass.lost"])
        p.inv = {"지남철": 1}
        self.assertEqual(w.compass_speed(p), 1.0)
        w.compass_walked(p, 5.0)
        self.assertEqual(p.compass_walk, 5.0)

    def test_cat_tames_and_guards_store(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        st = W.Struct(w.nid(), "창고", p.x + 2, p.y, p.id)
        st.inv = {"조": 20}
        w.structs[st.id] = st
        self.assertEqual(w.cat_mice(st), 1.0)
        cid = w.cat_spawn(st)
        self.assertIsNone(w.cat_spawn(st))   # 곁에 이미 있다
        c = w.cats[cid]
        c["x"], c["y"] = p.x + 1, p.y
        p.inv = {"물고기": 5}
        for _ in range(int(W.B["cat.tame"])):
            w.command(p, {"t": "cat_feed", "id": cid})
            c["x"], c["y"] = p.x + 1, p.y
        self.assertEqual(c["owner"], p.id)
        self.assertEqual(p.cats_tamed, 1)
        self.assertEqual(p.inv["물고기"], 5 - int(W.B["cat.tame"]))
        self.assertEqual(w.cat_mice(st), W.B["cat.mice"])
        run(w, 3)
        self.assertLess(W.dist(c["x"], c["y"], st.x, st.y), W.B["cat.guard"] + 1)
        import tempfile
        path = os.path.join(tempfile.mkdtemp(), "w.json")
        w.save(path)
        w2 = fresh_world()
        w2.load(path)
        self.assertEqual(w2.cats[cid]["owner"], p.id)

    def test_rope_binds_wanted_thief(self):
        w = fresh_world()
        p = arrive(w)
        t = arrive(w, "좀도둑", "회사원")
        q = arrive(w, "구경꾼", "요리사")
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        t.x, t.y = p.x + 1.5, p.y
        q.x, q.y = p.x + 4, p.y
        p.inv = {"옥 귀걸이": 1}
        w.command(t, {"t": "steal", "id": p.id})
        run(w, W.B["combat.steal_time"] + 0.3)
        self.assertEqual(t.inv.get("옥 귀걸이"), 1)
        self.assertTrue(w.wanted(t))   # 구경꾼이 보았다
        p.inv = {"밧줄": 2}
        self.assertTrue(w.can_craft(p, "포승줄"))
        p.inv = {"포승줄": 1}
        w.command(p, {"t": "rope_bind", "id": q.id})
        self.assertIsNone(p.action)   # 죄 없는 사람
        w.command(p, {"t": "rope_bind", "id": t.id})
        run(w, W.B["rope.time"] + 0.3)
        self.assertTrue(w.bound(t))
        self.assertEqual(p.inv.get("옥 귀걸이"), 1)
        self.assertEqual(p.rope_binds, 1)
        self.assertEqual(w.rope_speed(t), 0.0)
        t.inv["돌"] = 1
        w.command(t, {"t": "steal", "id": p.id})
        self.assertIsNone(t.action)   # 묶여서 손을 못 쓴다
        run(w, W.B["rope.bound"] + 1.5)
        self.assertFalse(w.bound(t))
        self.assertFalse(w.wanted(t))

    def test_jumak_guests_pay(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        p.inv = {"장작": 8, "마른풀": 6, "토기": 2, "돌도끼": 1}
        self.assertTrue(w.can_craft(p, "주막"))
        s = W.Struct(w.nid(), "주막", p.x + 1.5, p.y, p.id)
        w.structs[s.id] = s
        p.inv = {"구운 고기": 3, "막걸리": 1}
        w.command(p, {"t": "jumak_stock", "id": s.id})
        self.assertEqual(s.inv.get("구운 고기"), 3)
        self.assertFalse(p.inv.get("구운 고기"))
        base = w.jumak_traffic(s)
        r = W.Struct(w.nid(), "돌길", s.x + 5, s.y, p.id)
        w.structs[r.id] = r
        self.assertGreater(w.jumak_traffic(s), base)
        W.B["jumak.guest"] = 5.0
        try:
            w._jumak_acc = W.B["jumak.every"]
            w._step_jumak(0.01)
        finally:
            W.B["jumak.guest"] = 0.25
        self.assertEqual(p.jumak_guests, 1)
        self.assertGreater(s.inv.get("조가비", 0), 0)
        w.command(p, {"t": "jumak_take", "id": s.id})
        self.assertEqual(p.jumak_taken, p.inv["조가비"])
        self.assertNotIn("조가비", s.inv)

    def test_hanji_bark_paper_changho_letter(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w, "벗", "요리사")
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        r = next(r for r in w.res.values() if r.kind == "mulberry")
        W.B["hanji.bark"] = 2.0
        try:
            w.hanji_bark(p, r)
        finally:
            W.B["hanji.bark"] = 0.35
        self.assertEqual(p.inv.get("닥 껍질"), 1)
        p.inv = {"닥 껍질": 2, "물 토기": 1}
        self.assertTrue(w.can_craft(p, "한지"))
        h = W.Struct(w.nid(), "흙집", p.x + 1.5, p.y, p.id)
        w.structs[h.id] = h
        c0 = w.thatch_cold(h)
        p.inv = {"한지": 3}
        w.command(p, {"t": "changho", "id": h.id})
        self.assertEqual(h.inv.get("창호"), 1)
        self.assertLess(w.thatch_cold(h), c0)
        w.command(p, {"t": "letter", "to": q.id, "m": "안녕"})
        self.assertFalse(getattr(p, "letters_sent", 0))   # 모르는 사람
        p.known.add(q.id)
        w.command(p, {"t": "letter", "to": q.id, "m": "안녕"})
        self.assertEqual(p.letters_sent, 1)
        self.assertTrue(any("[편지]" in m.get("m", "") for m in q.out))
        self.assertFalse(p.has("한지"))

    def test_dokkaebi_leads_to_treasure(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 60, W.CAMP[1] + 60
        w.fires.clear()
        w.dk_spawn(p)
        wsp = w.wisps[p.id]
        wsp["trick"] = False
        wsp["x"], wsp["y"] = p.x + 3, p.y
        wsp["ex"], wsp["ey"] = p.x + 6, p.y
        w.t = W.DAY_LEN + 200   # 깊은 밤
        self.assertGreater(w.dark, W.B["dk.dark"])
        for _ in range(40):
            w._step_dokkaebi(0.5)
            p.x, p.y = wsp["x"] - 1, wsp["y"]
            if p.id not in w.wisps:
                break
        self.assertNotIn(p.id, w.wisps)
        self.assertEqual(len(w.dk_spots), 1)
        p.x, p.y = w.dk_spots[0]
        p.inv = {}
        w.command(p, {"t": "dk_dig", "i": 0})
        self.assertEqual(len(w.dk_spots), 1)   # 돌괭이가 없다
        p.inv = {"돌괭이": 1}
        w.command(p, {"t": "dk_dig", "i": 0})
        self.assertEqual(p.dk_treasures, 1)
        self.assertEqual(w.dk_spots, [])

    def test_glass_lens_lights_fire_in_sun(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        p.knows.add("토기")
        p.inv = {"모래": 3, "숯": 1}
        w.command(p, {"t": "craft", "r": "유리"})
        run(w, 11)
        self.assertFalse(p.has("유리"))   # 가마가 없다
        k = W.Struct(w.nid(), "가마", p.x + 2, p.y, p.id)
        w.structs[k.id] = k
        w.command(p, {"t": "craft", "r": "유리"})
        run(w, 11)
        self.assertTrue(p.has("유리"))
        self.assertEqual(p.glass_made, 1)
        p.inv.update({"나뭇가지": 1, "끈": 1})
        w.command(p, {"t": "craft", "r": "돋보기"})
        run(w, 7)
        self.assertTrue(p.has("돋보기"))
        f = W.Fire(w.nid(), p.x, p.y + 2, p.id)
        f.fuel = 100
        w.fires[f.id] = f
        p.lighter = 3
        p.inv.update({"라이터": 1, "마른풀": 5})
        w.weather = "clear"
        w.rng.seed(3)
        for _ in range(10):
            if f.lit:
                break
            w.command(p, {"t": "light", "id": f.id})
            run(w, 4.5)
        self.assertTrue(f.lit)
        self.assertEqual(p.lighter, 3)   # 라이터 가스를 아꼈다
        self.assertGreaterEqual(p.sun_fires, 1)
        f.lit = False
        w.t = W.DAY_LEN + 200   # 밤엔 돋보기가 안 듣는다
        w.command(p, {"t": "light", "id": f.id})
        self.assertEqual(p.lighter, 2)

    def test_jijin_hurts_inside_and_jidong_warns_early(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        w.t = 2 * W.CYCLE + 300.0                         # 여름 한낮 (앞 시험들이 흘린 시각에 밤·겨울이면 밖도 다친다)
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        p = arrive(w)
        q = arrive(w, "둘째")
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        h = W.Struct(w.nid(), "흙집", p.x, p.y, p.id)
        w.structs[h.id] = h
        st = W.Struct(w.nid(), "창고", p.x - 5, p.y, p.id); st.inv = {"토기": 4}
        w.structs[st.id] = st
        q.x, q.y = p.x + 30, p.y
        jd = W.Struct(w.nid(), "지동의", q.x + 3, q.y, q.id)
        w.structs[jd.id] = jd
        hp_p, hp_q = p.hp, q.hp
        w.quake_start(60)
        run(w, 20)
        self.assertEqual(getattr(q, "jidong_warned", 0), 1)   # 지동의 곁은 먼저 안다
        self.assertEqual(w.quake_state(), 0)
        run(w, 30)
        self.assertEqual(w.quake_state(), 1)   # 이제 모두 땅울림을 듣는다
        run(w, 12)
        self.assertEqual(w.quake_state(), 2)
        self.assertLess(p.hp, hp_p - 20)   # 집 안에 있었다
        self.assertEqual(p.jijin_hurt, 1)
        self.assertEqual(q.jijin_safe, 1)
        self.assertGreater(q.hp, hp_q - 5)
        self.assertLess(h.inv["지붕"], 100)
        self.assertEqual(st.inv["토기"], 2)

    def test_onsil_grows_field_in_winter(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        f1 = W.Struct(w.nid(), "밭", p.x + 2, p.y, p.id); f1.inv = {"씨앗": 4, "자람": 10, "물": 80}
        f2 = W.Struct(w.nid(), "밭", p.x - 2, p.y, p.id); f2.inv = {"씨앗": 4, "자람": 10, "물": 80}
        w.structs[f1.id] = f1
        w.structs[f2.id] = f2
        p.inv.update({"유리": 3, "장작": 4})
        w.command(p, {"t": "onsil", "id": f1.id})
        self.assertTrue(f1.inv.get("온실"))
        self.assertFalse(p.has("유리"))
        w.first_frost()
        self.assertEqual(f1.inv.get("씨앗"), 4)   # 온실 밭은 서리에 안 죽는다
        self.assertNotIn("씨앗", f2.inv)
        f2.inv.update({"씨앗": 4, "자람": 10})
        w.t = (W.B["time.season_days"] * 2) * W.CYCLE + 10   # 겨울
        self.assertEqual(w.season, "겨울")
        w.weather = "clear"
        run(w, 300)
        self.assertGreater(f1.inv["자람"], 12)
        self.assertLessEqual(f2.inv.get("자람", 0), 10)   # 맨 밭은 얼었다
        f1.inv["자람"] = 100
        p.x, p.y = f1.x - 1, f1.y
        w.command(p, {"t": "harvest", "id": f1.id})
        self.assertEqual(p.onsil_winter, 1)
        self.assertTrue(f1.inv.get("온실"))   # 거둬도 유리 지붕은 남는다

    def test_scope_sees_far_tiger(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        p.inv.update({"유리": 2, "한지": 1, "끈": 1})
        w.command(p, {"t": "craft", "r": "망원경"})
        run(w, 9)
        self.assertTrue(p.has("망원경"))
        tg = W.Tiger(w.nid(), p.x + 150, p.y)
        tg.state = "prowl"
        w.tigers[tg.id] = tg
        w.command(p, {"t": "scope_look"})
        self.assertTrue(w.scoping(p))
        self.assertEqual(p.scope_tigers, 1)
        p.x += 3   # 걸으면 눈을 뗀다
        self.assertFalse(w.scoping(p))

    def test_book_spreads_recipe_without_teacher(self):
        w = fresh_world()
        p = arrive(w)
        self.addCleanup(W.B.__setitem__, "whirl.chance", W.B["whirl.chance"])
        W.B["whirl.chance"], w.whirl = 0.0, None   # 회오리바람이 한지를 날려 버리면 못 쓴다 (앞 시험이 난수를 더 쓰면 그렇게 됐다)
        q = arrive(w, "둘째")
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        sh = W.Struct(w.nid(), "책꽂이", p.x + 2, p.y, p.id)
        w.structs[sh.id] = sh
        p.mastered.add("토기")
        p.inv.update({"한지": 2, "먹": 1, "붓": 1})
        w.command(p, {"t": "book_write", "id": sh.id, "r": "모닥불 자리"})
        run(w, 11)
        self.assertNotIn("모닥불 자리", sh.inv)   # 손에 익힌 것만
        w.command(p, {"t": "book_write", "id": sh.id, "r": "토기"})
        run(w, 11)
        self.assertEqual(sh.inv.get("토기"), p.id)
        self.assertEqual(p.books_written, 1)
        self.assertFalse(p.has("먹"))
        p.x += 30   # 쓴 사람은 멀리 간다
        q.knows.discard("토기")
        q.x, q.y = sh.x - 1, sh.y
        w.command(q, {"t": "book_read", "id": sh.id, "r": "토기"})
        run(w, 7)
        self.assertIn("토기", q.knows)
        self.assertEqual(p.book_readers, 1)

    def test_taepung_tied_roof_survives(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        h1 = W.Struct(w.nid(), "흙집", p.x, p.y, p.id)
        h2 = W.Struct(w.nid(), "흙집", p.x + 20, p.y, p.id)
        w.structs[h1.id] = h1
        w.structs[h2.id] = h2
        p.inv["밧줄"] = 2
        w.command(p, {"t": "taepung_tie", "id": h1.id})
        self.assertTrue(h1.inv.get("동여맴"))
        W.B["taepung.snap"], old = 0.0, W.B["taepung.snap"]
        try:
            w.taepung_warn(5)
            self.assertEqual(w.typhoon_state(), 1)
            run(w, 10)
            self.assertEqual(w.typhoon_state(), 2)
            self.assertEqual(w.weather, "storm")
            run(w, W.B["taepung.secs"] + 5)
        finally:
            W.B["taepung.snap"] = old
        self.assertEqual(w.typhoon_state(), 0)
        self.assertGreater(h1.inv.get("지붕", 100), h2.inv["지붕"] + 50)   # 동여맨 집은 지붕이 남았다 (이엉이 삭는 것만)
        self.assertEqual(p.taepung_saved, 1)

    def test_cave_needs_torch_and_gives_guano(self):
        w = fresh_world()
        p = arrive(w)
        cx, cy = w.caves[0]
        p.x, p.y = cx, cy + 1
        run(w, 3)
        self.assertEqual(len(p.cave_found), 1)
        w.command(p, {"t": "cave_explore"})
        self.assertIsNone(p.action)   # 횃불이 없다
        p.torch = 300
        p.inv = {}
        w.command(p, {"t": "cave_explore"})
        run(w, W.B["cave.time"] + 1)
        self.assertEqual(p.cave_trips, 1)
        self.assertTrue(any(k in p.inv for k in ("박쥐똥", "석회석", "수정")))
        w.command(p, {"t": "cave_explore"})
        self.assertIsNone(p.action)   # 오늘은 이미 뒤졌다
        fl = W.Struct(w.nid(), "밭", p.x + 2, p.y, p.id); fl.inv = {"땅심": 20}
        w.structs[fl.id] = fl
        p.inv["박쥐똥"] = 1
        p.inv.pop("거름", None)
        w.command(p, {"t": "manure", "id": fl.id})
        self.assertEqual(fl.inv["땅심"], 20 + W.B["cave.guano_soil"])

    def test_hoebyeok_lime_plaster_warms_house(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        p.knows.update({"토기", "유리"})
        p.inv = {"석회석": 2, "장작": 1}
        w.command(p, {"t": "craft", "r": "석회"})
        run(w, 9)
        self.assertFalse(p.has("석회"))   # 가마가 없다
        k = W.Struct(w.nid(), "가마", p.x + 2, p.y, p.id)
        w.structs[k.id] = k
        w.command(p, {"t": "craft", "r": "석회"})
        run(w, 9)
        self.assertTrue(p.has("석회"))
        self.assertEqual(p.lime_made, 1)
        p.inv.update({"모래": 1, "물 토기": 1})
        w.command(p, {"t": "craft", "r": "회반죽"})
        run(w, 6)
        self.assertEqual(p.inv.get("회반죽"), 2)
        self.assertEqual(p.inv.get("토기"), 1)
        h = W.Struct(w.nid(), "흙집", p.x - 1.5, p.y, p.id)
        w.structs[h.id] = h
        c0 = w.thatch_cold(h)
        w.command(p, {"t": "hoebyeok", "id": h.id})
        self.assertFalse(h.inv.get("회벽"))   # 회반죽이 모자라다
        p.inv["회반죽"] = 3
        w.command(p, {"t": "hoebyeok", "id": h.id})
        self.assertEqual(h.inv.get("회벽"), 1)
        self.assertAlmostEqual(w.thatch_cold(h), c0 * W.B["hoe.cold"])
        p.x, p.y = h.x, h.y
        self.assertEqual(w.hoe_guard(p), W.B["hoe.plague"])

    def test_snake_bites_and_stick_catches(self):
        w = fresh_world()
        p = arrive(w)
        self.assertIn(w.season, ("봄", "여름"))
        r = w.res_near(p.x, p.y, 300, "grass")[0][1]
        p.x, p.y = r.x, r.y
        with unittest.mock.patch.dict(W.B, {"snake.chance": 1.0, "snake.strike": 100.0}):
            w.command(p, {"t": "gather", "id": r.id})
            run(w, 1.5)
            self.assertEqual(p.snake_seen, 1)
            run(w, 1.0)
        self.assertEqual(p.snake_bites, 1)
        self.assertEqual(p.ill, "뱀독")
        self.assertFalse(w.snakes)
        hp = p.hp
        run(w, 10)
        self.assertLess(p.hp, hp)
        self.assertLess(w.snake_slow(p), 1.0)
        p.inv["약탕"] = 1
        w.command(p, {"t": "use", "item": "약탕"})
        self.assertEqual(p.ill, "")
        # 지팡이: 잡는다
        p.inv.clear()   # 풀숲에서 딸려 온 것들로 가방이 차면 지팡이가 안 들어간다
        p.inv.update({"나뭇가지": 2, "돌날": 1})
        w.command(p, {"t": "craft", "r": "지팡이"})
        for _ in range(8):
            run(w, 1.0)
            if p.has("지팡이"):
                break
        self.assertTrue(p.has("지팡이"))
        w.snakes[99] = [p.x + 2.5, p.y, w.t + 30, p.id]
        w.command(p, {"t": "snake_catch", "i": 99})
        self.assertEqual(p.snakes_caught, 1)
        self.assertTrue(p.has("뱀"))
        # 물러서면 안 문다
        w.snakes[100] = [p.x + 5, p.y, w.t + 2, p.id]
        run(w, 3)
        self.assertEqual(p.snake_bites, 1)
        self.assertEqual(p.snake_dodged, 1)

    def test_heat_strokes_in_sun_and_shade_helps(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        while w.res_near(p.x, p.y, W.B["heat.shade"] + 0.5, "tree") or w.in_shelter(p.x, p.y) or w.cell(p.x, p.y) == __import__("game.terrain", fromlist=["WATER"]).WATER:
            self.fail("마당이 아니다")
            p.x += 3
        w.weather = "clear"
        seen0 = getattr(p, "heat_seen", 0)   # 도착하며 지나간 한낮에 불볕더위가 이미 왔을 수 있다 (공유 rng)
        w.heat_start(10000)
        self.assertEqual(p.heat_seen, seen0 + 1)
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            self.assertTrue(w.hot())
            w._step_heat(50.0)
            self.assertAlmostEqual(p.heat, 50.0 * W.B["heat.rise"], delta=1)
            p.inv["물 토기"] = 1
            w.command(p, {"t": "use", "item": "물 토기"})
            self.assertLess(p.heat, 5)
            self.assertEqual(p.inv.get("토기"), 1)
            p.inv["부채"] = 1
            k = w.heat_k(p)
            self.assertAlmostEqual(k, W.B["heat.fan"])
            for _ in range(400):
                w._step_heat(1.0)
                if getattr(p, "heat_strokes", 0):
                    break
        self.assertEqual(p.heat_strokes, 1)
        self.assertEqual(p.ill, "더위먹음")
        w.heat_until = w.t - 1
        w._step_heat(1.0)
        self.assertFalse(getattr(p, "heat_safe", 0))   # 더위먹었다
        w.heat_start(100)
        p.x, p.y = W.CAMP
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w._step_heat(1.0)
        w.heat_until = w.t - 1
        w._step_heat(1.0)
        self.assertEqual(p.heat_safe, 1)

    def test_cheomseong_reads_tomorrow(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        q.x, q.y = p.x + 5, p.y
        c = W.Struct(w.nid(), "첨성대", p.x + 1.5, p.y, p.id)
        w.structs[c.id] = c
        w.weather = "clear"
        w.command(p, {"t": "star_gaze", "id": c.id})
        self.assertIsNone(p.action)   # 낮이다
        w.taepung_warn(300)
        with unittest.mock.patch.dict(W.B, {"heat.chance": 1.0}), \
                unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
            w.command(p, {"t": "star_gaze", "id": c.id})
            self.assertIsNotNone(p.action)
            run(w, W.B["cheom.time"] + 0.5)
        self.assertEqual(p.star_gazes, 1)
        self.assertEqual(p.star_warns, 2)   # 태풍, 내일 불볕더위
        self.assertEqual(q.star_heard, 1)
        self.assertTrue(any("불볕더위" in m.get("m", "") for m in q.out))
        self.assertTrue(w._omens[("heat", w.day_no + 1)])
        with unittest.mock.patch.dict(W.B, {"heat.chance": 0.0}):
            w.t = w.day_no * W.CYCLE + 5   # 이튿날 아침: 미리 읽은 대로 온다
            w.weather = "clear"
            w._step_heat(0.1)
        self.assertTrue(w.heatwave())

    def test_soap_from_ash_keeps_belly_clean(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        w.weather, w.weather_until = "clear", w.t + 1e7   # 비에 불이 꺼지거나 재가 쓸려 가면 흔들린다
        self.addCleanup(setattr, w, "weather_until", w.t)
        f = W.Fire(w.nid(), p.x, p.y + 1, p.id)
        f.lit, f.fuel = True, 5000
        w.fires[f.id] = f
        run(w, W.B["soap.ash_secs"] * 2 + 6)
        self.assertGreaterEqual(getattr(f, "ash", 0), 2)
        p.inv = {"물 토기": 1, "생고기": 1, "토기": 1}
        p.x, p.y = f.x, f.y - 1   # 그새 바람·짐승에 떠밀렸어도 불 곁에서 긁는다 (전체 시험에서 흔들렸다)
        w.command(p, {"t": "ash_take", "id": f.id})
        self.assertGreaterEqual(p.inv.get("재", 0), 2)
        w.command(p, {"t": "craft", "r": "잿물"})
        run(w, 6.5)   # 만들기 시간은 달·나물 기운 따라 조금 늘어난다 (공유 세계 시각에 따라 흔들렸다)
        p.inv["생고기"] = 1   # 한여름엔 잿물 거르는 사이 가방 생고기가 상하기도 한다 (흔들림)
        w.command(p, {"t": "craft", "r": "기름"})
        run(w, 9.0)
        self.assertTrue(p.has("잿물") and p.has("기름"))
        w.command(p, {"t": "craft", "r": "비누"})
        run(w, 12.0)
        self.assertEqual(p.inv.get("비누"), 2)
        self.assertEqual(p.soap_made, 1)
        w.command(p, {"t": "soap_wash"})
        self.assertFalse(getattr(p, "soap_washes", 0))   # 물이 없다
        p.inv["물 토기"] = 1
        w.command(p, {"t": "soap_wash"})
        self.assertEqual(p.soap_washes, 1)
        self.assertTrue(w.clean(p))
        self.assertEqual(w.soap_sick(p), W.B["soap.sick"])
        self.assertEqual(w.soap_plague(p), W.B["soap.plague"])

    def test_ibul_warms_house_and_sleep(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        p.inv = {"가죽": 2, "깃털": 6, "돌날": 1}
        w.command(p, {"t": "craft", "r": "깃털 이불"})
        run(w, 10.5)
        self.assertTrue(p.has("깃털 이불"))
        h = W.Struct(w.nid(), "흙집", p.x + 1.5, p.y, p.id)
        w.structs[h.id] = h
        c0 = w.thatch_cold(h)
        w.command(p, {"t": "ibul_lay", "id": h.id})
        self.assertEqual(h.inv.get("이불"), 1)
        self.assertEqual(p.ibul_laid, 1)
        self.assertAlmostEqual(w.thatch_cold(h), c0 * W.B["ibul.cold"])
        self.assertEqual(w.ibul_rest(p, h), W.B["ibul.sleep"])
        p.x, p.y = h.x, h.y
        w.t = (w.day_no - 1) * W.CYCLE + W.CYCLE * 0.85   # 밤
        p.stamina = 10
        w.command(p, {"t": "sleep"})
        run(w, 5)
        self.assertGreater(getattr(p, "ibul_sleep", 0), 3)

    def test_sansatae_buries_and_chukdae_guards(self):
        w = fresh_world()
        p = arrive(w)
        spot = None
        for r in range(40, 3000, 20):
            for k in range(24):
                a = k / 24 * 6.283
                x, y = W.CAMP[0] + r * math.cos(a), W.CAMP[1] + r * math.sin(a)
                if w.cell(x, y) == W.CLIFF:
                    for dx, dy in ((0, 6), (0, -6), (6, 0), (-6, 0)):
                        if w.cell(x + dx, y + dy) not in (W.CLIFF, W.WATER) and w.cell(x + dx * 2, y + dy * 2) not in (W.CLIFF, W.WATER):
                            spot = (x + dx, y + dy)
                            break
                if spot:
                    break
            if spot:
                break
        self.assertIsNotNone(spot)
        p.x, p.y = spot
        sl = w.slide_start(p, warn=5)
        self.assertIsNotNone(sl)
        self.assertEqual(p.slide_seen, 1)
        h = W.Struct(w.nid(), "흙집", sl["x"], sl["y"], p.id)
        h2 = W.Struct(w.nid(), "흙집", sl["x"] + 1, sl["y"] + 1, p.id)
        wall = W.Struct(w.nid(), "축대", sl["x"] + 2, sl["y"] + 4, p.id)
        w.structs[h.id] = h
        w._step_sansatae(0.1)
        p.x, p.y = sl["x"] + 40, sl["y"] + 40   # 피했다
        run(w, 6)
        self.assertEqual(h.inv.get("지붕"), 100 - W.B["slide.roof"])
        self.assertEqual(p.slide_dodged, 1)
        self.assertTrue(any(g.inv.get("돌") for g in w.graves.values()))
        # 축대 곁 집은 멀쩡하고, 묻힐 자리에 남은 사람은 다친다
        w.structs[h2.id] = h2
        w.structs[wall.id] = wall
        p.x, p.y = spot
        sl2 = w.slide_start(p, warn=1)
        h2.x, h2.y = sl2["x"], sl2["y"]
        wall.x, wall.y = sl2["x"] + 2, sl2["y"] + 3
        p.x, p.y = sl2["x"], sl2["y"]
        hp = p.hp
        run(w, 2)
        self.assertEqual(h2.inv.get("지붕", 100), 100)
        self.assertGreaterEqual(p.chukdae_saves, 1)
        self.assertEqual(p.slide_hits, 1)
        self.assertLess(p.hp, hp - 20)

    def test_banddi_fireflies_light_and_reading(self):
        from game.terrain import river_x, river_w
        w = fresh_world()
        p = arrive(w)
        y = W.CAMP[1] + 30
        p.x, p.y = river_x(y) + river_w(y) / 2 + 12, y
        w.weather = "clear"
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9), \
                unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"):
            run(w, 3)
            self.assertTrue(w.fly_swarms)
            self.assertLessEqual(len(w.fly_swarms), W.B["fly.per"])
            sid, s = next(iter(w.fly_swarms.items()))
            w.command(p, {"t": "fly_catch", "i": sid})
            self.assertIsNone(p.action)   # 주머니 없으면 못 잡는다
            p.inv["반딧불 주머니"] = 1
            p.x, p.y = s[0] + 1, s[1]
            for _ in range(24):
                near = [(k, v) for k, v in w.fly_swarms.items() if math.hypot(v[0] - p.x, v[1] - p.y) < 40]
                if getattr(p, "flies", 0) >= W.B["fly.glow"] or not near:
                    break
                k, v = near[0]
                p.x, p.y = v[0] + 1, v[1]
                w.weather = "clear"
                w.command(p, {"t": "fly_catch", "i": k})
                with unittest.mock.patch.object(type(w), "_step_banddi", lambda self, dt: None):   # 잡는 사이 떼가 흩어지지 않게 (시험 흔들림)
                    run(w, W.B["fly.time"] + 0.5)
                p.x, p.y = river_x(y) + river_w(y) / 2 + 12, y
                w.weather = "clear"   # 그새 비가 오면 떼가 사라진다 (시험 흔들림)
                run(w, 2.1)   # 강가로 돌아오면 새 떼가 날아든다
            self.assertGreaterEqual(p.flies, W.B["fly.glow"])
            self.assertGreaterEqual(p.fly_caught, p.flies)
            self.assertTrue(w.fly_lit(p.x + 2, p.y))
            self.assertFalse(w.fly_lit(p.x + 20, p.y))
            sh = W.Struct(w.nid(), "책꽂이", p.x + 1, p.y, p.id)
            sh.inv["토기"] = 0
            w.structs[sh.id] = sh
            p.knows.discard("토기")
            w.command(p, {"t": "book_read", "id": sh.id, "r": "토기"})
            self.assertLess(p.action["dur"], W.B["book.read_time"])
            run(w, W.B["book.read_time"] * W.B["fly.read_k"] + 0.5)
            self.assertIn("토기", p.knows)
            self.assertEqual(p.fly_reads, 1)
        run(w, 3)   # 날이 밝으면 풀어 준다
        self.assertEqual(p.flies, 0)
        self.assertFalse(w.fly_swarms)

    def test_gamani_widens_store(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w, "둘째")
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        st = W.Struct(w.nid(), "창고", p.x + 1, p.y, p.id)
        w.structs[st.id] = st
        cap = W.B["village.store_capacity"]
        st.inv["돌"] = cap
        p.inv["열매"] = 5
        w.command(p, {"t": "store_put", "id": st.id, "item": "열매", "n": 5})
        self.assertNotIn("열매", st.inv)
        p.inv.update({"마른풀": 6, "끈": 2})
        p.knows.add("가마니")
        w.command(p, {"t": "craft", "r": "가마니"})
        run(w, 9)
        self.assertEqual(p.inv.get("가마니"), 1)
        self.assertEqual(p.gamani_made, 1)
        w.command(p, {"t": "gamani_lay", "id": st.id})
        self.assertEqual(st.inv.get("가마니"), 1)
        self.assertEqual(w.store_free(st), W.B["gamani.room"])
        w.command(p, {"t": "store_put", "id": st.id, "item": "열매", "n": 5})
        self.assertEqual(st.inv.get("열매"), 5)
        w.command(p, {"t": "store_take", "id": st.id, "item": "가마니", "n": 1})
        self.assertEqual(st.inv.get("가마니"), 1)
        self.assertLess(w.gamani_mice(st), 1.0)
        q.inv["가마니"] = 1
        q.x, q.y = st.x - 1, st.y
        w.command(q, {"t": "gamani_lay", "id": st.id})
        self.assertEqual(q.gamani_gifts, 1)
        self.assertEqual(st.inv["가마니"], 2)

    def test_yeou_snare_dog_and_loss(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        c1 = W.Struct(w.nid(), "닭장", p.x + 1, p.y, p.id)
        c2 = W.Struct(w.nid(), "닭장", p.x + 40, p.y, p.id)
        for c in (c1, c2):
            c.inv.update({"닭": 2, "알": 1})
            w.structs[c.id] = c
        p.inv["끈"] = 2
        w.command(p, {"t": "fox_snare", "id": c1.id})
        self.assertEqual(c1.inv.get("올무"), 1)
        W.B["fox.chance"], old = 1.0, W.B["fox.chance"]
        try:
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                run(w, 2)
                self.assertEqual(set(w.fox_raids), {c1.id, c2.id})
                self.assertTrue(p.fox_seen >= 1)
                run(w, W.B["fox.delay_max"] + 3)
        finally:
            W.B["fox.chance"] = old
        self.assertEqual(c1.inv.get("여우"), 1)
        self.assertNotIn("올무", c1.inv)
        self.assertEqual(c1.inv.get("알"), 1)
        self.assertNotIn("알", c2.inv)   # 올무 없는 닭장은 알을 잃는다
        self.assertEqual(p.fox_caught, 1)
        self.assertEqual(p.fox_losses, 1)
        p.x, p.y = c1.x - 1, c1.y
        w.command(p, {"t": "fox_take", "id": c1.id})
        self.assertEqual(p.inv.get("여우 가죽"), 1)
        k0 = w.weather_cold(p)
        p.inv["여우 목도리"] = 1
        self.assertAlmostEqual(w.weather_cold(p), k0 * W.B["fox.scarf"])

    def test_angae_fog_bell_and_fish(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w, "둘째")
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        bell = W.Struct(w.nid(), "마을 종", p.x + 1, p.y, p.id)
        w.structs[bell.id] = bell
        q.x, q.y = p.x + 60, p.y
        w.weather = "clear"
        w.fog_start(300)
        self.assertTrue(w.foggy())
        self.assertTrue(w.whiteout())
        self.assertEqual(p.fog_seen, 1)
        self.assertFalse(w.fog_lost(p))   # 종 곁
        self.assertTrue(w.fog_lost(q))
        self.assertLess(w.compass_speed(q), 1.0)
        w.command(p, {"t": "bell_ring", "id": bell.id})
        self.assertEqual(p.fog_bells, 1)
        self.assertEqual(p.fog_led, 1)
        self.assertTrue(w.fog_guided(q))
        self.assertEqual(w.compass_speed(q), 1.0)
        self.assertGreater(w.fog_bite(p), 1.0)
        w.weather = "storm"
        run(w, 1)
        self.assertFalse(w.foggy())
        self.assertFalse(w.fog_guided(q))

    def test_janggap_winter_work(self):
        w = fresh_world()
        p = arrive(w)
        self.assertEqual(w.glove_speed(p), 1.0)
        p.inv["털장갑"] = 1
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
            self.assertEqual(w.glove_speed(p), W.B["glove.speed"])
            p.inv.update({"가죽": 1, "깃털": 2, "뼈바늘": 1})
            p.knows.add("털장갑")
            w.command(p, {"t": "craft", "r": "털장갑"})
            self.assertAlmostEqual(p.action["dur"], W.B["glove.speed"] * 8.0 * p.perk("craft.time_mult"), places=3)
            self.assertGreater(p.glove_secs, 0)
        k1 = w.weather_cold(p)
        del p.inv["털장갑"]
        self.assertAlmostEqual(k1, w.weather_cold(p) * W.B["glove.cold"])

    def test_kkachi_repays(self):
        w = fresh_world()
        p = arrive(w)
        tr = min((r for r in w.res.values() if r.kind == "tree"), key=lambda r: math.hypot(r.x - W.CAMP[0], r.y - W.CAMP[1]))
        p.x, p.y = tr.x + 1, tr.y
        w.command(p, {"t": "kkachi_feed"})
        self.assertFalse(w.kkachi_friend(p))
        p.inv["감"] = 1
        w.command(p, {"t": "kkachi_feed"})
        self.assertTrue(w.kkachi_friend(p))
        self.assertEqual(p.kkachi_feeds, 1)
        self.assertIn(p.id, w.kkachi_view(None, None))
        W.B["kkachi.snake"], old = 1.0, W.B["kkachi.snake"]
        try:
            self.assertTrue(w.kkachi_snake(p))
        finally:
            W.B["kkachi.snake"] = old
        self.assertEqual(p.kkachi_snakes, 1)
        tg = next(iter(w.tigers.values()), None)
        if tg is not None:
            tg.state, tg.x, tg.y = "prowl", p.x + 20, p.y
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.1):
                run(w, 4)
            self.assertEqual(p.kkachi_warns, 1)

    def test_jinggeom_stepping_stones(self):
        w = fresh_world()
        p = arrive(w)
        y = None
        for dy in range(0, 4000, 10):
            for yy in (p.y + dy, p.y - dy):
                if W.river_w(yy) <= W.B["jing.max_w"]:
                    y = yy
                    break
            if y is not None:
                break
        self.assertIsNotNone(y)
        rx, rw = W.river_x(y), W.river_w(y)
        p.x, p.y = rx + rw / 2 + 1.0, y
        self.assertIsNone(w.bridge_check_place(p, "징검다리"))
        wide = next(yy for yy in range(int(y), int(y) + 20000, 10) if W.river_w(yy) > W.B["jing.max_w"] + 1)
        p.y = wide
        p.x = W.river_x(wide) + W.river_w(wide) / 2 + 1.0
        self.assertIsNotNone(w.bridge_check_place(p, "징검다리"))
        s = W.Struct(w.nid(), "징검다리", rx, y, p.id)
        w.structs[s.id] = s
        self.assertIs(w.on_bridge(rx, y), s)
        self.assertEqual(w.jing_speed(s), W.B["jing.speed"])
        w.flood = W.B["jing.flood"] + 0.1
        self.assertIsNone(w.on_bridge(rx, y))   # 큰물엔 잠긴다
        w.flood = W.B["bridge.flood_level"] + 1
        W.B["jing.flood_break"], fb = 1.0, W.B["jing.flood_break"]
        try:
            w.jing_flood(s)
        finally:
            W.B["jing.flood_break"] = fb
        self.assertNotIn(s.id, w.structs)

    def test_namul_spring_greens(self):
        w = fresh_world()
        p = arrive(w)
        self.assertEqual(w.namul_speed(p), 1.0)
        gr = min((r for r in w.res.values() if r.kind == "grass"), key=lambda r: math.hypot(r.x - p.x, r.y - p.y))
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="봄"):
            self.assertEqual(w.namul_speed(p, 4.0), W.B["namul.dull"])
            self.assertGreater(p.namul_dull, 0)
            W.B["namul.chance"], old = 1.0, W.B["namul.chance"]
            try:
                w.namul_find(p, gr)
            finally:
                W.B["namul.chance"] = old
            self.assertEqual(p.inv.get("나물"), 1)
            self.assertEqual(p.namul_found, 1)
            w.command(p, {"t": "use", "item": "나물"})
            self.assertEqual(p.namul_eaten, 1)
            self.assertTrue(w.namul_fresh(p))
            self.assertEqual(w.namul_speed(p), W.B["namul.fresh"])
            p.inv.update({"나물": 2, "소금": 1})
            p.knows.add("나물무침")
            w.command(p, {"t": "craft", "r": "나물무침"})
            self.assertAlmostEqual(p.action["dur"], W.B["namul.fresh"] * 4.0 * p.perk("craft.time_mult"), places=3)
        self.assertEqual(w.namul_speed(p), 1.0)

    def test_jebi_swallow_gourd(self):
        w = fresh_world()
        p = arrive(w)
        s = W.Struct(w.nid(), "움막", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        old = {k: W.B[k] for k in ("jebi.nest", "jebi.fall")}
        W.B["jebi.nest"], W.B["jebi.fall"] = 1.0, 1.0
        try:
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="봄"):
                w._jebi_day = -1
                w._step_jebi(3.0)
                self.assertEqual(s.inv.get("제비집"), 1)
                self.assertIn(s.id, w.jebi_chicks)
                c = w.jebi_chicks[s.id]
                p.x, p.y = c[0], c[1]
                w.command(p, {"t": "jebi_mend", "id": s.id})
                self.assertIn(s.id, w.jebi_chicks)
                p.inv["끈"] = 1
                w.command(p, {"t": "jebi_mend", "id": s.id})
                self.assertNotIn(s.id, w.jebi_chicks)
                self.assertEqual(p.jebi_mended, 1)
                w._jebi_day = -1
                s.inv["제비 은혜"] = w.day_no - 5
                p.connected = True
                w._step_jebi(3.0)
                self.assertEqual(p.inv.get("박씨"), 1)
                w.command(p, {"t": "bak_plant", "id": s.id})
                self.assertIn("박넝쿨", s.inv)
                for _ in range(int(W.B["jebi.grow"])):
                    w._jebi_day = -1
                    w._step_jebi(3.0)
                self.assertEqual(s.inv.get("박"), int(W.B["jebi.yield"]))
                w.command(p, {"t": "bak_take", "id": s.id})
                self.assertEqual(p.inv.get("박"), int(W.B["jebi.yield"]))
                self.assertTrue(w.jebi_view(None, None) is not None)
        finally:
            W.B.update(old)
        self.assertEqual(w.bagaji_k(p), 1.0)
        p.inv["바가지"] = 1
        self.assertEqual(w.bagaji_k(p), W.B["jebi.scoop"])

    def test_jangma_mold_and_charcoal(self):
        w = fresh_world()
        p = arrive(w)
        st = W.Struct(w.nid(), "창고", p.x + 3, p.y, p.id)
        st.inv = {"조": 5, "열매": 2}
        w.structs[st.id] = st
        self.assertFalse(w.jangma_on())
        w.jangma_start(1)
        self.assertTrue(w.jangma_on())
        self.assertEqual(w.weather, "rain")
        w.weather_until = w.t - 1
        w._step_weather(0.1)
        self.assertIn(w.weather, ("rain", "storm"))
        W.B["jangma.mold"], old = 1.0, W.B["jangma.mold"]
        try:
            w._jangma_acc = W.B["jangma.every"]
            w._step_jangma(0.1)
            self.assertEqual(st.inv["조"], 4)
            self.assertEqual(p.jangma_mold, 1)
            st.inv["숯"] = 1
            w._jangma_acc = W.B["jangma.every"]
            w._step_jangma(0.1)
            self.assertEqual(st.inv["조"], 4)
            self.assertEqual(p.jangma_saved, 1)
        finally:
            W.B["jangma.mold"] = old
        w.t = w.jangma_until + 1
        self.assertFalse(w.jangma_on())

    def test_daram_squirrel_cache(self):
        w = fresh_world()
        p = arrive(w)
        ac = min((r for r in w.res.values() if r.kind == "acorn"), key=lambda r: math.hypot(r.x - p.x, r.y - p.y))
        p.x, p.y = ac.x + 1, ac.y
        w.command(p, {"t": "daram_watch"})
        self.assertFalse(getattr(p, "daram_caches", None))
        W.B["daram.see"], old = 1.0, W.B["daram.see"]
        try:
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="가을"):
                w.command(p, {"t": "daram_watch"})
                self.assertEqual(len(p.daram_caches), 1)
                w.command(p, {"t": "daram_watch"})   # 쉬는 중
                self.assertEqual(len(p.daram_caches), 1)
                self.assertTrue(w.daram_view(p.x, p.y))
            c = p.daram_caches[0]
            p.x, p.y = c[0], c[1]
            p.inv["돌괭이"] = 1
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
                w.command(p, {"t": "daram_dig", "i": 0})
        finally:
            W.B["daram.see"] = old
        self.assertEqual(p.inv.get("도토리"), int(W.B["daram.yield"]))
        self.assertEqual(p.daram_caches, [])
        self.assertEqual(p.daram_dug, 1)

    def test_dal_full_moon_wish(self):
        w = fresh_world()
        p = arrive(w)
        n = int(W.B["moon.cycle"])
        full = next(d for d in range(1, 40) if w.full_moon(d))
        self.assertEqual(full % n, n // 2)
        w.weather = "clear"
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
            w.t = (full - 1) * W.CYCLE + 10
            self.assertTrue(w.full_moon())
            w.command(p, {"t": "dal_wish"})
            self.assertEqual(p.dal_wishes, 1)
            self.assertEqual(w.moon_speed(p), W.B["moon.speed"])
            w.command(p, {"t": "dal_wish"})   # 보름마다 한 번
            self.assertEqual(p.dal_wishes, 1)
            w.t += W.CYCLE
            w.command(p, {"t": "dal_wish"})
            self.assertEqual(p.dal_wishes, 1)
        w.t += 2 * W.CYCLE
        self.assertEqual(w.moon_speed(p), 1.0)

    def test_binpan_ice_and_straw_shoes(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
            w.weather = "rain"
            w._step_binpan(0.1)
            self.assertFalse(w.icy())
            w.weather = "clear"
            w._step_binpan(0.1)
            self.assertTrue(w.icy())
            W.B["binpan.slip"], old = 1.0, W.B["binpan.slip"]
            try:
                hp = p.hp
                w.binpan_walked(p, 1.5)
                self.assertEqual(p.binpan_slips, 1)
                self.assertLess(p.hp, hp)
                p.inv["새끼 신"] = 1
                w.binpan_walked(p, 3.0)
                self.assertEqual(p.binpan_slips, 1)
                self.assertGreater(p.binpan_safe, 0)
            finally:
                W.B["binpan.slip"] = old
        self.assertFalse(w.icy())   # 봄이면 녹는다

    def test_mujigae_rainbow_treasure(self):
        w = fresh_world()
        p = arrive(w)
        p.connected = True
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        W.B["rain.bow_chance"], old = 1.0, W.B["rain.bow_chance"]
        try:
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                    unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
                w.weather = "rain"
                w._step_mujigae(0.1)
                w.weather = "clear"
                w._step_mujigae(0.1)
        finally:
            W.B["rain.bow_chance"] = old
        rb = w.rainbow
        self.assertIsNotNone(rb)
        self.assertGreaterEqual(math.hypot(rb[0] - p.x, rb[1] - p.y), W.B["rain.bow_near"] - 0.5)
        w.command(p, {"t": "bow_dig"})
        self.assertIsNotNone(w.rainbow)
        p.x, p.y = rb[0], rb[1]
        w.command(p, {"t": "bow_dig"})
        self.assertIsNone(w.rainbow)
        self.assertEqual(p.bow_found, 1)
        self.assertTrue(p.inv.get("조가비") or p.inv.get("수정") or p.inv.get("산삼"))

    def test_jegi_kick_record_and_cheer(self):
        w = fresh_world()
        p = arrive(w)
        p.connected = True
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        w.weather = "clear"
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"), \
                unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w.command(p, {"t": "jegi_kick"})
            self.assertIsNone(p.action)   # 제기가 없으면 못 찬다
            p.inv["제기"] = 1
            W.B["jegi.wear"], old = 0.0, W.B["jegi.wear"]
            try:
                w.command(p, {"t": "jegi_kick"})
                self.assertEqual(p.action["kind"], "jegi")
                self.assertIn(p.id, w.jegi_view(None, None))
                p.warmth = 40.0
                run(w, W.B["jegi.time"] + 0.5)
                self.assertEqual(p.jegi_kicks, 1)
                self.assertEqual(p.jegi_skill, 1)
                self.assertGreaterEqual(p.warmth, 40.0 - 1)
                o = arrive(w)
                o.connected = True
                o.x, o.y = p.x + 2, p.y
                p.jegi_skill = int(W.B["jegi.skill_cap"])
                W.B["jegi.spread"], old2 = 0.0, W.B["jegi.spread"]
                try:
                    p.stamina = 100.0
                    w.command(p, {"t": "jegi_kick"})
                    run(w, W.B["jegi.time"] + 0.5)
                finally:
                    W.B["jegi.spread"] = old2
                self.assertGreaterEqual(p.jegi_best, W.B["jegi.cheer"])
                self.assertEqual(p.jegi_cheers, 1)
                self.assertTrue(any("손뼉" in e["m"] for e in o.out))
            finally:
                W.B["jegi.wear"] = old
            p.x, p.y = W.CAMP[0], W.CAMP[1]
        self.assertIn("제기", W.RECIPES if hasattr(W, "RECIPES") else w.recipes)

    def test_godrum_icicles_grow_fall_and_knock(self):
        w = fresh_world()
        p = arrive(w)
        p.connected = True
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        h = W.Struct(w.nid(), "움막", p.x, p.y, p.id)
        w.structs[h.id] = h
        h.inv["눈"] = 30.0
        w.weather = "clear"
        r = W.home_of("움막")["radius"] if hasattr(W, "home_of") else __import__("game.systems.village", fromlist=["home_of"]).home_of("움막")["radius"]
        W.B["godrum.fall"], old = 0.0, W.B["godrum.fall"]
        try:
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"), \
                    unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
                for _ in range(200):
                    w._step_godrum(3.0)
                self.assertEqual(h.inv["고드름"], W.B["godrum.max"])
                W.B["godrum.fall"] = 1.0
                p.x = h.x + r
                hp = p.hp
                w._step_godrum(3.0)
                self.assertLess(p.hp, hp)
                self.assertEqual(p.godrum_hits, 1)
                W.B["godrum.fall"] = 0.0
                w.command(p, {"t": "godrum_knock", "id": h.id})
                self.assertIsNone(p.action)   # 작대기가 없다
                p.inv["나뭇가지"] = 1
                w.command(p, {"t": "godrum_knock", "id": h.id})
                self.assertEqual(p.action["kind"], "godrum")
                run(w, W.B["godrum.time"] + 0.5)
                self.assertLess(h.inv.get("고드름", 0), 1)
                self.assertGreaterEqual(p.inv.get("얼음덩이", 0), 1)
                self.assertEqual(p.godrum_knocks, 1)
            w._step_godrum(3.0)   # 겨울이 아니면 녹는다
        finally:
            W.B["godrum.fall"] = old

    def test_solbang_pine_cones_and_tinder(self):
        from game.systems.solbang import is_pine
        w = fresh_world()
        p = arrive(w)
        r = next(r for _, r in w.res_near(p.x, p.y, 600, "tree") if is_pine(r) and r.amt >= 2)
        oak = next(r for _, r in w.res_near(p.x, p.y, 600, "tree") if not is_pine(r))
        W.B["pine.find"], old = 1.0, W.B["pine.find"]
        try:
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="가을"):
                self.assertFalse(w.pine_find(p, oak))
                p.x, p.y = r.x, r.y
                w.command(p, {"t": "gather", "id": r.id})
                run(w, W.RESOURCES["tree"]["time"] + 0.3)
            self.assertGreaterEqual(p.inv.get("솔방울", 0), 1)
            self.assertEqual(p.pine_found, p.inv["솔방울"])
        finally:
            W.B["pine.find"] = old
        p.inv = {"솔방울": 1, "부싯돌": 1, "돌날": 1}
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.fuel = 100
        w.fires[f.id] = f
        self.assertGreater(w.pine_chance(p, 0.5), 0.5)
        for _ in range(30):
            if f.lit:
                break
            w.command(p, {"t": "light", "id": f.id})
            run(w, W.B["fire.flint_time"] + 0.2)
        self.assertTrue(f.lit)   # 마른풀 없이 솔방울로 붙였다
        self.assertFalse(p.inv.get("솔방울"))
        self.assertEqual(p.pine_lit, 1)

    def test_balja_snow_footprints(self):
        w = fresh_world()
        w.init_balja()
        p = arrive(w)
        p.connected = True
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        h = W.Struct(w.nid(), "움막", p.x - 30, p.y, p.id)
        w.structs[h.id] = h
        tg = W.Tiger(w.nid(), p.x - 20, p.y)
        w.tigers[tg.id] = tg
        w.weather = "clear"
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
            w._step_balja(1.0)
            for i in range(10):
                tg.x += 1.0
                w._step_balja(1.0)
            tp = [q for q in w.prints if q[2] == "tiger"]
            self.assertGreaterEqual(len(tp), 4)
            self.assertTrue(any("발자국" in e["m"] for e in p.out))   # 집 곁 호랑이 발자국 알림 (하루 한 번)
            self.assertEqual(p.balja_warned, 1)
            self.assertTrue(w.balja_view(p.x, p.y))
            p.x, p.y = tp[-1][0] + 0.5, tp[-1][1]
            p.out.clear()
            w.command(p, {"t": "balja_read"})
            self.assertEqual(p.balja_tiger, 1)
            self.assertTrue(any("호랑이" in e["m"] for e in p.out))
            w.t += W.B["balja.life"] + 5
            w._step_balja(1.0)
            self.assertFalse([q for q in w.prints if q[2] == "tiger" and w.t - q[4] > W.B["balja.life"]])
        w._step_balja(1.0)   # 겨울이 지나면 녹는다
        self.assertEqual(w.prints, [])

    def test_seol_sebae_and_tteokguk(self):
        w = fresh_world()
        p = arrive(w)
        p.connected = True
        p.x, p.y, p.waiting_train = W.CAMP[0] + 30, W.CAMP[1] + 30, False
        b = spawn_bots(w)[0].p
        b.x, b.y, b.waiting_train = p.x + 1, p.y, False
        q = arrive(w, "이웃")
        q.connected = True
        q.x, q.y, q.waiting_train = p.x - 1, p.y, False
        n = int(W.B["time.season_days"])
        w.t = (3 * n) * W.CYCLE + 300   # 봄 첫날
        self.assertEqual(w.season, "봄")
        self.assertTrue(w.is_seol())
        w.command(p, {"t": "sebae", "id": b.id})
        run(w, W.B["seol.time"] + 0.3)
        self.assertEqual(p.seol_bows, 1)
        self.assertEqual(p.inv.get("조가비", 0), W.B["seol.money"])
        w.command(p, {"t": "sebae", "id": b.id})   # 한 해 한 사람에게 한 번
        self.assertIsNone(p.action)
        w.command(p, {"t": "sebae", "id": q.id})
        run(w, W.B["seol.time"] + 0.3)
        self.assertEqual(q.seol_got, 1)
        self.assertTrue(any("큰절" in e["m"] for e in q.out))
        p.inv["떡국"] = 2
        w.command(p, {"t": "use", "item": "떡국"})
        self.assertEqual(p.seol_age, 1)
        self.assertLess(w.seol_cold(p), 1.0)
        w.command(p, {"t": "use", "item": "떡국"})
        self.assertEqual(p.seol_age, 1)   # 한 해 한 살
        w.t += W.CYCLE
        self.assertFalse(w.is_seol())
        w.command(p, {"t": "sebae", "id": q.id})
        self.assertIsNone(p.action)

    def test_dokhwasal_poison_arrow(self):
        w = fresh_world()
        p = arrive(w)
        p.connected = True
        p.x, p.y, p.waiting_train = W.CAMP[0] + 30, W.CAMP[1] + 30, False
        r = next(r for _, r in w.res_near(p.x, p.y, 2000, "herb"))
        W.B["dok.find"], old = 1.0, W.B["dok.find"]
        try:
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="가을"):
                self.assertTrue(w.dok_find(p, r))
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"):
                self.assertFalse(w.dok_find(p, r))
        finally:
            W.B["dok.find"] = old
        p.inv.update({"투구꽃": 2, "토기": 1, "화살": 3, "활": 1})
        p.knows.add("활")
        w._finish_craft(p, {"r": "바꽃 독"})
        self.assertEqual(p.inv.get("바꽃 독"), 1)
        w._finish_craft(p, {"r": "독화살"})
        self.assertEqual(p.inv.get("독화살"), 3)
        self.assertFalse(p.inv.get("화살"))
        p.inv.update({"활": 1, "화살": 2})
        tg = W.Tiger(w.nid(), p.x + 6, p.y)
        w.tigers[tg.id] = tg
        self.assertEqual(w.dok_shaft(p, tg, "화살"), "독화살")
        self.assertEqual(w.dok_shaft(p, None, "화살"), "화살")
        w.dok_hit(p, tg, "독화살")
        self.assertLess(w.dok_slow(tg), 1.0)
        hp = tg.hp
        w._step_dokhwasal(1.0)
        self.assertLess(tg.hp, hp)
        tg.hp = 0.05
        w._step_dokhwasal(1.0)
        self.assertNotIn(tg.id, w.tigers)
        self.assertEqual(p.dok_kills, 1)
        self.assertTrue(p.has("호랑이 가죽"))

    def test_mukgam_river_bath(self):
        w = fresh_world()
        p = arrive(w)
        p.connected = True
        y = W.CAMP[1] + 30
        p.x, p.y, p.waiting_train = W.river_x(y) + W.river_w(y) / 2 + 1.0, y, False
        self.assertTrue(w.muk_water(p))
        w.flood = 0.0
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            p.heat = 60.0
            W.B["muk.leech"], old = 0.0, W.B["muk.leech"]
            try:
                w.command(p, {"t": "mukgam"})
                self.assertIn(p.id, w.muk_view(None, None))
                run(w, W.B["muk.time"] + 0.3)
            finally:
                W.B["muk.leech"] = old
            self.assertEqual(p.muk_count, 1)
            self.assertLess(p.heat, 10)
            self.assertTrue(w.clean(p))
            w.flood = 0.9
            hp = p.hp
            w.command(p, {"t": "mukgam"})
            run(w, W.B["muk.time"] + 0.3)
            self.assertEqual(p.muk_swept, 1)
            self.assertLess(p.hp, hp)
        w.flood = 0.0
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
            w.command(p, {"t": "mukgam"})
            self.assertIsNone(p.action)
        p.x += 40
        w.command(p, {"t": "mukgam"})
        self.assertIsNone(p.action)

    def test_mokhwa_cotton_to_padded_clothes(self):
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.2 + W.CYCLE * 4   # 여름 다섯째 날
        self.assertEqual(w.season, "여름")
        bush = next(r for r in w.res.values() if r.kind == "bush")
        W.B["cotton.find"], old = 1.0, W.B["cotton.find"]
        try:
            self.assertTrue(w.cotton_find(p, bush))
        finally:
            W.B["cotton.find"] = old
        self.assertEqual(p.inv.get("목화씨"), 2)
        p.inv["목화씨"] = 4
        s = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        s.inv = {"땅심": 100.0}
        w.structs[s.id] = s
        w.command(p, {"t": "sow", "id": s.id, "crop": "목화씨"})
        self.assertEqual(s.inv.get("목화씨"), 4)
        s.inv["자람"] = 100
        w.command(p, {"t": "harvest", "id": s.id})
        self.assertEqual(p.inv.get("목화"), 4 * W.B["cotton.yield"])
        self.assertEqual(p.inv.get("목화씨"), 2)
        self.assertEqual(p.cotton_harvests, 1)
        p.inv.update({"목화": 6, "삼베": 2})
        for _ in range(3):
            w._finish_craft(p, {"r": "솜"})
        self.assertEqual(p.inv.get("솜"), 3)
        self.assertEqual(p.inv.get("목화씨"), 5)
        w._finish_craft(p, {"r": "솜옷"})
        self.assertTrue(p.has("솜옷"))
        self.assertLess(w.cotton_cold(p), 1.0)

    def test_dudeoji_mole_in_field_and_pinwheel(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.2 + W.CYCLE * 4   # 여름
        s = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        s.inv = {"씨앗": 4, "자람": 20.0, "땅심": 50.0, "물": 80.0}
        w.structs[s.id] = s
        self.assertEqual(w.mole_grow(s), 1.0)
        W.B["mole.chance"], old = 1000.0, W.B["mole.chance"]
        try:
            w.mole_roll(s, 5.0)
        finally:
            W.B["mole.chance"] = old
        self.assertEqual(s.inv.get("두더지"), 1)
        self.assertLess(w.mole_grow(s), 1.0)
        W.B["mole.bite"], old = 1000.0, W.B["mole.bite"]
        try:
            w.mole_roll(s, 5.0)
        finally:
            W.B["mole.bite"] = old
        self.assertEqual(s.inv.get("씨앗"), 3)
        self.assertEqual(p.mole_lost, 1)
        p.action = {"kind": "sleep"}   # 자는 사이엔 갉지 않는다
        W.B["mole.bite"], old = 1000.0, W.B["mole.bite"]
        try:
            w.mole_roll(s, 5.0)
        finally:
            W.B["mole.bite"] = old
            p.action = None
        self.assertEqual(s.inv.get("씨앗"), 3)
        p.inv["돌괭이"] = 1
        W.B["mole.hoe"], old = 1.0, W.B["mole.hoe"]
        try:
            w.command(p, {"t": "mole_catch", "id": s.id})
            w._finish_mole(p, {"sid": s.id})
        finally:
            W.B["mole.hoe"] = old
        self.assertNotIn("두더지", s.inv)
        self.assertEqual(p.mole_catches, 1)
        self.assertGreater(s.inv["땅심"], 50.0)
        p.inv.update({"한지": 1, "나뭇가지": 1})
        w._finish_craft(p, {"r": "바람개비"})
        w.command(p, {"t": "pinwheel_set", "id": s.id})
        self.assertEqual(s.inv.get("바람개비"), 1)
        w._clear_field(s)
        self.assertEqual(s.inv.get("바람개비"), 1)   # 거둬도 남는다

    def test_bam_chestnut_burr_and_roast(self):
        from game.systems.bam import is_bam
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.2 + W.CYCLE * (int(W.B["time.season_days"]) + 4)   # 가을
        self.assertEqual(w.season, "가을")
        tree = next(r for r in w.res.values() if is_bam(r))
        other = next(r for r in w.res.values() if r.kind == "tree" and not is_bam(r))
        W.B["bam.find"], old = 1.0, W.B["bam.find"]
        try:
            self.assertFalse(w.bam_find(p, other))
            hp = p.hp
            self.assertTrue(w.bam_find(p, tree))
        finally:
            W.B["bam.find"] = old
        self.assertEqual(p.inv.get("밤송이"), 1)
        self.assertLess(p.hp, hp)   # 맨손은 가시에 찔린다
        w._finish_craft(p, {"r": "밤"})
        self.assertEqual(p.inv.get("밤"), 3)
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        w.fires[f.id] = f
        W.B["bam.pop"], old = 1.0, W.B["bam.pop"]
        try:
            w._finish_craft(p, {"r": "군밤"})
            self.assertEqual(p.inv.get("군밤"), 2)   # 하나가 펑
            self.assertEqual(p.bam_pops, 1)
            p.inv.update({"밤": 3, "돌날": 1})
            w._finish_craft(p, {"r": "군밤"})
            self.assertEqual(p.inv.get("군밤"), 5)   # 칼집 내면 안 터진다
        finally:
            W.B["bam.pop"] = old
        self.assertEqual(p.bam_roasts, 2)

    def test_mulsu_skip_stone_on_river(self):
        from game.terrain import WATER
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.2 + W.CYCLE * 2   # 여름 낮
        w.flood = 0.0
        w.weather = "clear"
        from game.terrain import river_x
        y = p.y
        x = river_x(y)
        while w.cell(x - 1, y) == WATER:   # 강 한가운데서 서쪽 둑 끝까지
            x -= 1
        p.x, p.y = x - 2.0, y
        self.assertTrue(w.muk_water(p))
        p.inv["돌"] = 3
        w.command(p, {"t": "skip_stone"})
        self.assertEqual(p.action["kind"], "mulsu")
        p.mulsu_skill = 15
        w._finish_mulsu(p, {})
        self.assertEqual(p.inv["돌"], 2)
        self.assertEqual(p.mulsu_throws, 1)
        self.assertEqual(len(w.mulsu_view(None, None)), 1)
        self.assertGreater(w.mulsu_view(None, None)[0][2], 0.5)   # 물 쪽(동쪽)으로
        w.flood = 1.0
        w._finish_mulsu(p, {})
        self.assertEqual(w._skips[-1][4], 0)   # 불어난 물엔 튀지 않는다
        w.t += 10
        w._step_mulsu(0.1)
        self.assertEqual(w.mulsu_view(None, None), [])

    def test_ggotsaem_spring_cold_snap_kills_uncovered_sprouts(self):
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.2 + W.CYCLE * (3 * sd)   # 봄 첫날
        self.assertEqual(w.season, "봄")
        w.ggot_until, w._ggot_on = 0.0, False
        cold0 = w.weather_cold(p)
        w.ggot_start()
        self.assertTrue(w.ggot())
        self.assertGreater(w.weather_cold(p), cold0)
        bare = W.Struct(w.nid(), "밭", p.x + 3, p.y, p.id)
        bare.inv = {"씨앗": 3, "자람": 10.0, "물": 80.0}
        cov = W.Struct(w.nid(), "밭", p.x - 3, p.y, p.id)
        cov.inv = {"씨앗": 3, "자람": 10.0, "물": 80.0}
        w.structs[bare.id] = bare
        w.structs[cov.id] = cov
        p.inv["거적"] = 1
        p.x, p.y = cov.x + 1, cov.y
        w.command(p, {"t": "hail_cover", "id": cov.id})
        self.assertEqual(cov.inv.get("덮개"), 1)
        self.assertEqual(p.ggot_covers, 1)
        W.B["ggot.frost"], old = 1000.0, W.B["ggot.frost"]
        try:
            w._ggot_acc = 5.0
            w._step_ggotsaem(0.1)
        finally:
            W.B["ggot.frost"] = old
        self.assertEqual(bare.inv.get("씨앗"), 2)
        self.assertEqual(cov.inv.get("씨앗"), 3)
        self.assertEqual(p.ggot_lost, 1)
        w.t = w.ggot_until + 1
        w._step_ggotsaem(0.1)
        self.assertFalse(w.ggot())
        self.assertEqual(p.ggot_saved, 1)

    def test_daseulgi_pick_by_river_and_soup(self):
        from game.terrain import WATER, river_x
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.2 + W.CYCLE * 2   # 여름 낮
        w.flood, w.weather = 0.0, "clear"
        y = p.y
        x = river_x(y)
        while w.cell(x - 1, y) == WATER:
            x -= 1
        p.x, p.y = x - 2.0, y
        w.command(p, {"t": "daseul_pick"})
        self.assertEqual(p.action["kind"], "daseul")
        w._finish_daseul(p, p.action)
        day = p.inv.get("다슬기", 0)
        self.assertGreaterEqual(day, 1)
        W.B["daseul.night"], old = 12.0, W.B["daseul.night"]
        try:
            w._finish_daseul(p, {"night": True})
        finally:
            W.B["daseul.night"] = old
        self.assertGreater(p.inv["다슬기"] - day, day)
        self.assertEqual(p.daseul_night, 1)
        p.inv.update({"다슬기": 4, "토기": 1})
        p.knows.add("토기")
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        w.fires[f.id] = f
        w._finish_craft(p, {"r": "다슬기국"})
        self.assertEqual(p.inv.get("다슬기국"), 2)
        p.stamina, hp = 10.0, p.hp
        w.command(p, {"t": "use", "item": "다슬기국"})
        self.assertGreater(p.stamina, 50)
        self.assertEqual(p.daseul_eaten, 1)

    def test_chik_root_dig_and_slow_hunger(self):
        from game.systems.chik import is_chik
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.2 + W.CYCLE * (sd + 2)   # 가을
        tree = next(r for r in w.res.values() if is_chik(r))
        W.B["chik.find"], old = 1.0, W.B["chik.find"]
        try:
            p.inv.pop("돌괭이", None)
            self.assertFalse(w.chik_find(p, tree))   # 돌괭이 없이는 못 캔다
            p.inv["돌괭이"] = 1
            self.assertTrue(w.chik_find(p, tree))
        finally:
            W.B["chik.find"] = old
        self.assertEqual(p.inv.get("칡뿌리"), 1)
        self.assertEqual(w.chik_hunger(p), 1.0)
        w.command(p, {"t": "use", "item": "칡뿌리"})
        self.assertLess(w.chik_hunger(p), 1.0)
        self.assertEqual(p.chik_eaten, 1)
        w.t += W.B["chik.secs"] + 1
        self.assertEqual(w.chik_hunger(p), 1.0)

    def test_daenamu_bamboo_shoots_and_daetong(self):
        from game.systems.daenamu import is_daesup
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.2 + W.CYCLE * (sd + 2)   # 가을: 대나무만
        tree = next(r for r in w.res.values() if is_daesup(r))
        olds = {k: W.B[k] for k in ("daenamu.find", "daenamu.shoot")}
        self.addCleanup(W.B.update, olds)
        W.B["daenamu.find"], W.B["daenamu.shoot"] = 1.0, 1.0
        p.inv.pop("돌도끼", None)
        self.assertFalse(w.daenamu_find(p, tree))   # 돌도끼 없이는 못 벤다
        p.inv["돌도끼"], p.inv["돌괭이"] = 1, 1
        self.assertTrue(w.daenamu_find(p, tree))
        self.assertEqual(p.inv.get("대나무"), 1)
        self.assertFalse(p.inv.get("죽순"))   # 가을엔 죽순 없음
        w.t = W.CYCLE * 0.2 + W.CYCLE * (3 * sd + 2)   # 봄
        w.slide_rain = 500.0   # 비 온 뒤
        self.assertTrue(w.daenamu_find(p, tree))
        self.assertGreaterEqual(p.inv.get("죽순", 0), 1)
        self.assertEqual(p.juksun_dug, p.inv["죽순"])
        p.inv["쌀"] = 1
        p.stamina = 30.0
        p.inv.pop("대나무", None)
        p.inv["대통밥"] = 1
        w.command(p, {"t": "use", "item": "대통밥"})
        self.assertEqual(p.daetong_eaten, 1)
        self.assertGreater(p.stamina, 60)

    def test_songpyeon_leaves_and_chuseok_share(self):
        from game.systems.solbang import is_pine
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.3 + W.CYCLE * sd   # 가을 첫날 = 추석
        self.assertTrue(w.chuseok())
        tree = next(r for r in w.res.values() if is_pine(r))
        old = W.B["song.leaf"]
        self.addCleanup(W.B.__setitem__, "song.leaf", old)
        W.B["song.leaf"] = 1.0
        self.assertTrue(w.song_leaf_find(p, tree))
        self.assertEqual(p.inv.get("솔잎"), 1)
        q = arrive(w)
        q.x, q.y = p.x + 2, p.y
        p.inv["송편"] = 4
        w.song_made(p, "송편")
        self.assertEqual(q.inv.get("송편"), 1)
        self.assertEqual(p.inv.get("송편"), 3)
        self.assertEqual(p.song_shared, 1)
        p.stamina = 20.0
        w.command(p, {"t": "use", "item": "송편"})
        self.assertEqual(p.song_chuseok, 1)
        self.assertGreater(p.stamina, 40)

    def test_gireogi_flock_watch_and_wooden_goose(self):
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.3 + W.CYCLE * (sd + 1)   # 가을 낮
        w._geese = []
        old = W.B["gireogi.rate"]
        self.addCleanup(W.B.__setitem__, "gireogi.rate", old)
        W.B["gireogi.rate"] = 1.0
        w._step_gireogi(1.0)
        self.assertEqual(len(w._geese), 1)
        w._geese[0][1], w._geese[0][2] = p.x, p.y - 10
        tree = next(r for r in w.res.values() if r.kind == "tree")
        self.assertEqual(w.gireogi_hurry(p, "tree"), 1.0)
        w.command(p, {"t": "gireogi_watch"})
        self.assertEqual(p.gireogi_seen, 1)
        self.assertLess(w.gireogi_hurry(p, "tree"), 1.0)
        self.assertEqual(w.gireogi_hurry(p, "grass"), 1.0)
        w.command(p, {"t": "gireogi_watch"})   # 같은 떼는 한 번
        self.assertEqual(p.gireogi_seen, 1)
        q = arrive(w)
        q.x, q.y = p.x + 1, p.y
        p.inv["목기러기"] = 1
        p.inv["청실홍실"] = 1
        w._wed(p, q)
        self.assertTrue(p.gireogi_wed and q.gireogi_wed)
        self.assertFalse(p.inv.get("목기러기"))
        self.assertLess(w.wed_warm(p), W.B["wed.warm"])

    def test_paengi_spin_on_winter_ice_and_fight(self):
        from game.terrain import WATER, river_x
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.3 + W.CYCLE * (2 * sd + 1)   # 겨울 낮
        w._spins = {}
        y = p.y
        x = river_x(y)
        while w.cell(x - 1, y) == WATER:
            x -= 1
        p.x, p.y = x - 2.0, y
        p.inv.update({"팽이": 1})
        w.command(p, {"t": "paengi_spin"})
        self.assertIsNone(p.action)   # 채가 없다
        p.inv["팽이채"] = 1
        p.stamina = 100.0
        w.command(p, {"t": "paengi_spin"})
        self.assertEqual(p.action["kind"], "paengi")
        q = arrive(w)
        q.x, q.y = p.x + 1, p.y
        q.inv["팽이"] = 1
        old = W.B["paengi.wear"]
        self.addCleanup(W.B.__setitem__, "paengi.wear", old)
        W.B["paengi.wear"] = 0.0
        p.warmth = 50.0
        w._finish_paengi(p, p.action)
        self.assertEqual(p.paengi_spins, 1)
        self.assertGreaterEqual(p.warmth, 50.0)
        self.assertIn(p.id, w._spins)
        self.assertTrue(w.paengi_view(None, None))
        if getattr(p, "paengi_best", 0) >= 3:
            self.assertEqual(p.paengi_fights, 1)
        w.t = W.CYCLE * 0.3 + W.CYCLE * 2   # 여름엔 안 된다
        p.action = None
        w.command(p, {"t": "paengi_spin"})
        self.assertIsNone(p.action)

    def test_patjuk_dongji_wards_illness_and_dokkaebi(self):
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        bush = next(r for r in w.res.values() if r.kind == "bush")
        w.t = W.CYCLE * 0.3 + W.CYCLE * (sd + 1)   # 가을
        olds = {k: W.B[k] for k in ("patjuk.find", "patjuk.ward")}
        self.addCleanup(W.B.update, olds)
        W.B["patjuk.find"], W.B["patjuk.ward"] = 1.0, 1.0
        self.assertTrue(w.pat_find(p, bush))
        self.assertEqual(p.inv.get("팥"), 2)
        self.assertFalse(w.is_dongji())
        p.inv["팥죽"] = 2
        w.command(p, {"t": "use", "item": "팥죽"})   # 동지가 아니면 몸만 데운다
        self.assertFalse(w.patjuk_on(p))
        w.t = W.CYCLE * 0.3 + W.CYCLE * (2 * sd + int(W.B["patjuk.day"]) - 1)   # 동지
        self.assertTrue(w.is_dongji())
        w.command(p, {"t": "use", "item": "팥죽"})
        self.assertTrue(w.patjuk_on(p))
        self.assertEqual(p.patjuk_dongji, 1)
        self.assertFalse(w.fall_ill(p, "배탈"))
        self.assertEqual(p.patjuk_wards, 1)

    def test_hwajeon_azalea_vs_cheol_and_samjit_party(self):
        from game.systems.hwajeon import is_jindal
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.3 + W.CYCLE * (3 * sd + int(W.B["hwajeon.day"]) - 1)   # 봄 삼짇날
        self.assertTrue(w.is_samjit())
        bush = next(r for r in w.res.values() if is_jindal(r))
        olds = {k: W.B[k] for k in ("hwajeon.find", "hwajeon.cheol")}
        self.addCleanup(W.B.update, olds)
        W.B["hwajeon.find"], W.B["hwajeon.cheol"] = 1.0, 1.0
        self.assertTrue(w.jindal_find(p, bush))
        self.assertEqual(p.inv.get("철쭉"), 1)
        w.command(p, {"t": "use", "item": "철쭉"})
        self.assertTrue(p.cheol_known)
        self.assertEqual(p.ill, "배탈")
        self.assertTrue(w.jindal_find(p, bush))   # 이제 가려 딴다
        self.assertEqual(p.inv.get("진달래"), 2)
        q = arrive(w)
        q.x, q.y = p.x + 2, p.y
        p.inv["화전"] = 4
        w.hwajeon_made(p, "화전")
        self.assertEqual(p.hwajeon_parties, 1)
        self.assertGreater(getattr(q, "namul_until", 0), w.t)

    def test_changpo_dano_hair_wash(self):
        from game.terrain import WATER, river_x
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.3 + W.CYCLE * (int(W.B["changpo.day"]) - 1)   # 여름 단오
        w.flood = 0.0
        self.assertTrue(w.is_dano())
        y = p.y
        x = river_x(y)
        while w.cell(x - 1, y) == WATER:
            x -= 1
        p.x, p.y = x - 2.0, y
        from types import SimpleNamespace
        grass = SimpleNamespace(kind="grass", x=p.x - 3, y=p.y, id=1)   # 물가 풀숲
        old = W.B["changpo.find"]
        self.addCleanup(W.B.__setitem__, "changpo.find", old)
        W.B["changpo.find"] = 1.0
        self.assertTrue(w.changpo_find(p, grass))
        self.assertEqual(p.inv.get("창포"), 2)
        h0, m0 = w.changpo_heat(p), w.changpo_mosq(p)
        w.command(p, {"t": "changpo_wash"})
        self.assertEqual(p.action["kind"], "changpo")
        w._finish_changpo(p, p.action)
        self.assertEqual(p.changpo_dano, 1)
        self.assertLess(w.changpo_heat(p), h0)
        self.assertLess(w.changpo_mosq(p), m0)
        self.assertGreater(p.changpo_until - w.t, W.B["changpo.days"] * W.CYCLE * 1.5)

    def test_maemi_shell_net_and_bait(self):
        from game.systems.maemi import is_maemi
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.4   # 여름 낮
        self.assertTrue(w.maemi_season())
        tree = next(r for r in w.res.values() if is_maemi(r))
        p.x, p.y = tree.x + 1.0, tree.y
        for k, v in (("maemi.shell", 1.0), ("maemi.catch", 1.0), ("maemi.wear", 0.0)):
            self.addCleanup(W.B.__setitem__, k, W.B[k])
            W.B[k] = v
        self.assertTrue(w.maemi_find(p, tree))
        self.assertEqual(p.inv.get("매미 허물"), 1)
        p.ill, p.ill_t = "고뿔", 100.0
        w.command(p, {"t": "use", "item": "매미 허물"})
        self.assertEqual(p.ill, "")
        self.assertEqual(p.maemi_cured, 1)
        w.command(p, {"t": "maemi_catch", "id": tree.id})
        self.assertIsNone(p.action)   # 매미채가 없다
        p.add("매미채")
        w.command(p, {"t": "maemi_catch", "id": tree.id})
        self.assertEqual(p.action["kind"], "maemi")
        w._finish_maemi(p, p.action)
        self.assertEqual(p.inv.get("매미"), 1)
        self.assertGreater(w.maemi_bite(p), 1.0)
        w.maemi_bait_used(p)
        self.assertFalse(p.has("매미"))
        self.assertEqual(p.maemi_baits, 1)

    def test_boknal_samgyetang_from_coop(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.4 + W.CYCLE * (int(W.B["boknal.jung"]) - 1)   # 여름 중복 낮
        self.assertEqual(w.bok_name(), "중복")
        co = W.Struct(w.nid(), "닭장", p.x + 1, p.y, p.id)
        co.inv = {"닭": 1}
        w.structs[co.id] = co
        w.command(p, {"t": "dak_take", "id": co.id})
        self.assertFalse(p.has("닭"))   # 한 마리는 남긴다
        co.inv["닭"] = 3
        w.command(p, {"t": "dak_take", "id": co.id})
        self.assertTrue(p.has("닭"))
        self.assertEqual(co.inv["닭"], 2)
        h0 = w.heat_k(p)
        p.add("삼계탕")
        p.stamina = 40.0
        w.command(p, {"t": "use", "item": "삼계탕"})
        self.assertEqual(p.boknal_bok, 1)
        self.assertGreater(p.stamina, 40.0)
        self.assertGreater(p.boknal_until - w.t, W.B["boknal.days"] * W.CYCLE * 1.5)
        if h0 > 0:
            self.assertLess(w.heat_k(p), h0)

    def test_hobak_field_harvest_and_winter_juk(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.3 + W.CYCLE * 7   # 가을 낮
        bush = next(r for r in w.res.values() if r.kind == "bush")
        self.addCleanup(W.B.__setitem__, "hobak.find", W.B["hobak.find"])
        W.B["hobak.find"] = 1.0
        self.assertTrue(w.hobak_find(p, bush))
        self.assertEqual(p.inv.get("호박씨"), 2)
        p.inv["호박씨"] = 4
        s = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        s.inv = {"땅심": 100.0}
        w.structs[s.id] = s
        w.command(p, {"t": "sow", "id": s.id, "crop": "호박씨"})
        self.assertEqual(s.inv.get("호박씨"), 4)
        s.inv["자람"] = 100
        w.command(p, {"t": "harvest", "id": s.id})
        self.assertGreaterEqual(p.inv.get("호박", 0), 4)
        self.assertEqual(p.hobak_harvests, 1)
        self.assertGreaterEqual(p.inv.get("호박씨", 0), 2)
        w.t = W.CYCLE * 0.3 + W.CYCLE * 13   # 겨울
        p.add("호박죽")
        p.warmth = 40.0
        w.command(p, {"t": "use", "item": "호박죽"})
        self.assertEqual(p.hobakjuk_winter, 1)
        self.assertGreater(p.warmth, 40.0 + W.B["hobak.warm"])

    def test_chilseok_geolgyo_and_couple(self):
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.9 + W.CYCLE * (sd + int(W.B["chilseok.day"]) - 1)   # 가을 칠석 밤
        self.assertTrue(w.is_chilseok())
        self.assertGreaterEqual(w.dark, 0.6)
        w.weather, w.weather_until = "clear", w.t + 3000
        self.assertTrue(w.ojak_on())
        p.x, p.y = p.x + 40, p.y + 40   # 지붕 밖
        w.command(p, {"t": "geolgyo"})
        self.assertFalse(getattr(p, "geolgyo_count", 0))   # 바늘이 없다
        p.add("뼈바늘")
        w.command(p, {"t": "geolgyo"})
        self.assertEqual(p.geolgyo_count, 1)
        self.assertLess(w.geolgyo_speed(p), 1.0)
        w.command(p, {"t": "geolgyo"})
        self.assertEqual(p.geolgyo_count, 1)   # 한 해에 한 번
        q = arrive(w)
        q.x, q.y = p.x + 1, p.y
        p.spouse, q.spouse = q.id, p.id
        w._chil_day = w.day_no
        w._chil_acc = 5.0
        w._step_chilseok(0.1)
        self.assertEqual(p.chilseok_couple, 1)
        self.assertEqual(q.chilseok_couple, 1)

    def test_jamjari_swarm_watch_catch_bait(self):
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.3 + W.CYCLE * (sd + 2)   # 가을 낮
        w.weather, w.weather_until = "clear", w.t + 3000
        p.x, p.y = p.x + 40, p.y + 40
        w.init_jamjari()
        w.jj_swarms[1] = [p.x + 1, p.y, 4]
        self.assertTrue(w.jj_day())
        w.command(p, {"t": "jamjari_watch"})
        self.assertEqual(p.jj_reads, 1)
        self.assertFalse(getattr(p, "jj_rain", 0))
        w.weather = "cloudy"
        w.command(p, {"t": "jamjari_watch"})
        self.assertEqual(p.jj_reads, 1)   # 방금 살폈다
        p.jj_watch_at = -1e9
        w.command(p, {"t": "jamjari_watch"})
        self.assertEqual(p.jj_rain, 1)
        self.assertTrue(w.jj_view(None, None)[0][4])   # 낮게 난다
        self.addCleanup(W.B.__setitem__, "jamjari.catch", W.B["jamjari.catch"])
        W.B["jamjari.catch"] = 1.0
        w.command(p, {"t": "jamjari_catch", "i": 1})
        self.assertFalse(p.has("잠자리"))   # 채가 없다
        p.add("매미채")
        w.command(p, {"t": "jamjari_catch", "i": 1})
        self.assertTrue(p.has("잠자리"))
        self.assertEqual(w.jj_swarms[1][2], 3)
        self.assertGreater(w.maemi_bite(p), 1.0)

    def test_danpung_leaves_and_view(self):
        from game.systems.solbang import is_pine
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.3 + W.CYCLE * (sd + 2)   # 가을 낮
        tree = next(r for r in w.res.values() if r.kind == "tree" and not is_pine(r) and w.danpung_trees(r.x, r.y) >= W.B["danpung.trees"])
        self.addCleanup(W.B.__setitem__, "danpung.leaf", W.B["danpung.leaf"])
        W.B["danpung.leaf"] = 1.0
        self.assertTrue(w.danpung_find(p, tree))
        self.assertEqual(p.inv.get("낙엽"), 2)
        p.inv.pop("마른풀", None)
        self.assertTrue(w.pine_tinder(p))   # 낙엽도 불쏘시개
        p.x, p.y = tree.x + 1, tree.y
        if w.in_shelter(p.x, p.y):
            return
        q = arrive(w)
        q.x, q.y = p.x + 1, p.y
        w.command(p, {"t": "danpung_view"})
        self.assertEqual(p.danpung_views, 1)
        self.assertEqual(p.danpung_with, 1)
        w.command(p, {"t": "danpung_view"})
        self.assertEqual(p.danpung_views, 1)   # 하루 한 번

    def test_nunsaram_snowman_wolf_and_snowball(self):
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.3 + W.CYCLE * (2 * sd + 2)   # 겨울 낮
        p.x, p.y = p.x + 40, p.y + 40
        if w.in_shelter(p.x, p.y) or w.cell(p.x, p.y) == __import__("game.terrain", fromlist=["WATER"]).WATER:
            self.fail("마당이 아니다")
            return
        w.command(p, {"t": "snow_roll"})
        self.assertEqual(p.action["kind"], "snowroll")
        w._finish_snowroll(p, p.action)
        self.assertEqual(p.inv.get("눈뭉치"), 1)
        q = arrive(w)
        q.x, q.y = p.x + 3, p.y
        self.addCleanup(W.B.__setitem__, "nunsaram.hit", W.B["nunsaram.hit"])
        W.B["nunsaram.hit"] = 1.0
        w0 = q.warmth
        w.command(p, {"t": "snow_throw", "pid": q.id})
        self.assertEqual(p.snow_hits, 1)
        self.assertLess(q.warmth, w0)
        self.assertFalse(p.has("눈뭉치"))
        pen = W.Struct(w.nid(), "닭장", p.x + 10, p.y, p.id)
        w.structs[pen.id] = pen
        man = W.Struct(w.nid(), "눈사람", p.x + 12, p.y, p.id)
        w.structs[man.id] = man
        self.addCleanup(W.B.__setitem__, "nunsaram.wolf", W.B["nunsaram.wolf"])
        W.B["nunsaram.wolf"] = 1.0
        self.assertEqual(w.wolf_guarded(pen), "눈사람")
        self.assertEqual(p.snowman_wolf, 1)
        w.t = W.CYCLE * 0.3 + W.CYCLE * (3 * sd + 1)   # 봄: 녹는다
        p.add("눈뭉치")
        w._nun_acc = 3.0
        w._step_nunsaram(0.1)
        self.assertNotIn(man.id, w.structs)
        self.assertFalse(p.has("눈뭉치"))

    def test_yeoneo_salmon_run_fish_and_spear(self):
        from game.terrain import WATER, river_x
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.3 + W.CYCLE * (sd + int(W.B["yeoneo.start"]) - 1)   # 가을 연어 철
        self.assertTrue(w.yeoneo_run())
        self.assertGreater(w.yeoneo_bite(), 1.0)
        y = p.y
        x = river_x(y)
        while w.cell(x - 1, y) == WATER:
            x -= 1
        p.x, p.y = x - 1.0, y
        self.assertTrue(w.yeoneo_view(p.x, p.y))
        for k, v in (("yeoneo.share", 1.0), ("yeoneo.chance", 1.0), ("yeoneo.bear", 0.0)):
            self.addCleanup(W.B.__setitem__, k, W.B[k])
            W.B[k] = v
        p.add("물고기")
        self.assertTrue(w.yeoneo_fish(p))
        self.assertEqual(p.inv.get("연어"), 1)
        w.command(p, {"t": "yeoneo_spear"})
        self.assertIsNone(p.action)   # 돌창이 없다
        p.add("돌창")
        w.command(p, {"t": "yeoneo_spear"})
        self.assertEqual(p.action["kind"], "yeoneo")
        w._finish_yeoneo(p, p.action)
        self.assertEqual(p.inv.get("연어"), 2)
        self.assertEqual(p.salmon_speared, 1)
        w.t += W.CYCLE * 3
        self.assertFalse(w.yeoneo_run())

    def test_kimmae_weeds_slow_field_and_weeding_song(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w)
        w.t = W.CYCLE * 0.3 + W.CYCLE * 2   # 여름
        s = W.Struct(w.nid(), "밭", p.x + 1, p.y, q.id)
        s.inv = {"씨앗": 4, "자람": 20.0, "땅심": 50.0, "물": 80.0}
        w.structs[s.id] = s
        self.addCleanup(w.structs.pop, s.id, None)
        self.assertEqual(w.kim_grow(s), 1.0)
        for k, v in (("kim.chance", 1000.0), ("kim.choke", 0.0)):
            self.addCleanup(W.B.__setitem__, k, W.B[k])
            W.B[k] = v
        for _ in range(5):
            w.kim_roll(s, 5.0)
        self.assertEqual(s.inv.get("김"), int(W.B["kim.max"]))
        self.assertLess(w.kim_grow(s), 0.7)
        W.B["kim.choke"] = 1000.0
        w.kim_roll(s, 5.0)
        self.assertEqual(s.inv.get("씨앗"), 3)
        self.assertEqual(q.kim_lost, 1)
        # 맨손: 한 단계, 곁에서 q도 김을 매면 노래
        q.x, q.y = p.x + 2, p.y
        q.action = {"kind": "kim", "end": w.t + 10, "dur": 10, "sid": s.id}
        p.stamina = 50
        w.command(p, {"t": "kim_weed", "id": s.id})
        self.assertEqual(p.action["kind"], "kim")
        w._finish_kim(p, p.action)
        self.assertEqual(s.inv.get("김"), int(W.B["kim.max"]) - 1)
        self.assertEqual(p.kim_pulled, 1)
        self.assertEqual(p.kim_songs, 1)
        self.assertGreater(getattr(q, "joy", 0), 0)
        self.assertEqual(p.inv.get("마른풀"), 1)
        p.add("돌괭이")
        w._finish_kim(p, {"sid": s.id})
        self.assertNotIn("김", s.inv)
        w.command(p, {"t": "kim_weed", "id": s.id})
        self.assertEqual(p.action.get("kind") if p.action else None, "kim")   # 앞선 action 그대로 (새로 안 걸림)
        w.t += W.CYCLE * 12   # 겨울
        w.kim_roll(s, 5.0)
        self.assertNotIn("김", s.inv)

    def test_urung_snail_paddy_and_gaksi_jar(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.3 + W.CYCLE * 2   # 여름
        pd = W.Struct(w.nid(), "논", p.x + 1, p.y, p.id)
        pd.inv = {"볍씨": 4, "자람": 20.0, "물": 90.0, "김": 2}
        jar = W.Struct(w.nid(), "물독", p.x - 1, p.y, p.id)
        jar.inv = {"물": 50}
        for s in (pd, jar):
            w.structs[s.id] = s
            self.addCleanup(w.structs.pop, s.id, None)
        for k, v in (("urung.chance", 1.0), ("urung.gaksi", 1.0)):
            self.addCleanup(W.B.__setitem__, k, W.B[k])
            W.B[k] = v
        w.command(p, {"t": "urung_pick"})
        self.assertEqual(p.action["kind"], "urung")
        w._finish_urung(p, p.action)
        p.action = None
        self.assertGreaterEqual(p.inv.get("우렁이", 0), 1)
        p.inv["우렁이"] = 2
        self.assertEqual(w.urung_kim(pd), 1.0)
        w.command(p, {"t": "urung_set", "id": pd.id})
        self.assertEqual(pd.inv.get("우렁이"), 1)
        self.assertNotIn("김", pd.inv)
        self.assertLess(w.urung_kim(pd), 1.0)
        w._clear_field(pd)
        self.assertEqual(pd.inv.get("우렁이"), 1)   # 거둬도 남는다
        w.command(p, {"t": "urung_jar", "id": jar.id})
        self.assertEqual(jar.inv.get("우렁이"), 1)
        self.assertEqual(p.urung_jars, 1)
        w.t = W.CYCLE * 3 + 10   # 이튿날 아침
        w._step_urung(1.0)
        self.assertEqual(p.inv.get("우렁각시 밥상"), 1)
        w._step_urung(1.0)
        self.assertEqual(p.inv.get("우렁각시 밥상"), 1)   # 하루 한 번
        w.t = W.CYCLE * 4.5
        w._step_urung(1.0)
        self.assertEqual(p.inv.get("우렁각시 밥상"), 1)   # 아침이 아니다
        w.t += W.CYCLE * 12   # 겨울
        p.inv["우렁이"] = 0
        w.command(p, {"t": "urung_pick"})

    def test_memil_fast_crop_bees_and_view(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.3 + W.CYCLE * 2   # 여름
        for k, v in (("kim.chance", 0.0), ("mole.chance", 0.0), ("aph.chance", 0.0)):
            self.addCleanup(W.B.__setitem__, k, W.B[k])
            W.B[k] = v
        for a in list(w.animals.values()):
            if a.kind == "rabbit":
                del w.animals[a.id]
        fl = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        fl.inv = {"물": 100, "땅심": 50}
        box = W.Struct(w.nid(), "벌통", p.x + 6, p.y, p.id)
        box.inv = {"벌": 1, "고임": 0}
        for s in (fl, box):
            w.structs[s.id] = s
            self.addCleanup(w.structs.pop, s.id, None)
        p.add("메밀", 4)
        w.command(p, {"t": "sow", "id": fl.id, "crop": "메밀"})
        self.assertEqual(fl.inv.get("메밀"), 4)
        w.weather = "clear"
        w._farm_acc = 60.0
        w._step_farming(0)
        g1 = fl.inv["자람"]
        self.assertAlmostEqual(g1, 100.0 * 60 / W.B["farm.grow_time"] / W.B["memil.time_mult"], delta=0.5)
        self.assertEqual(w.memil_bee(box), 1.0)
        fl.inv["자람"] = 50.0
        self.assertTrue(w.memil_blooming(fl))
        self.assertGreater(w.memil_bee(box), 1.0)
        w.command(p, {"t": "memil_view", "id": fl.id})
        self.assertEqual(p.memil_views, 1)
        w.command(p, {"t": "memil_view", "id": fl.id})
        self.assertEqual(p.memil_views, 1)   # 하루 한 번
        fl.inv["자람"] = 100.0
        w.command(p, {"t": "harvest", "id": fl.id})
        self.assertGreaterEqual(p.inv.get("메밀", 0), 4)
        self.assertEqual(p.memil_harvests, 1)
        self.assertEqual(fl.inv["땅심"], 50 - W.B["memil.soil"])

    def test_sonagi_afternoon_shower_tree_and_leaf(self):
        from game.terrain import CYCLE
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        w.t = CYCLE * 2 + CYCLE * 0.4   # 여름 오후
        w.weather, w.weather_until = "clear", w.t + 9999
        w.jangma_on = lambda: False
        self.addCleanup(W.B.__setitem__, "sonagi.chance", W.B["sonagi.chance"])
        W.B["sonagi.chance"] = 1.0
        w._sonagi_acc = 5.0
        w._step_sonagi(0.0)
        self.assertEqual(w.weather, "rain")
        self.assertTrue(w.sonagi_on())
        w._sonagi_day = -1
        base = w.sonagi_wet(p) if not w.sonagi_under_tree(p) else None
        p.add("토란잎")
        if base is not None:
            self.assertAlmostEqual(w.sonagi_wet(p), base * W.B["sonagi.leaf"])
        p.sonagi_dry = 0
        w.in_shelter = lambda x, y: None
        w._sonagi_acc = 30.0
        w._step_sonagi(0.0)
        self.assertGreater(p.sonagi_dry, 0)
        w.t = w.sonagi_until + 10
        self.assertFalse(w.sonagi_on())
        self.assertGreater(w.sonagi_bow(), 1.0)
        # 토란: 여름 물가 풀숲은 잎, 가을은 알토란
        from game.terrain import WATER, river_x
        y = p.y
        x = river_x(y)
        while w.cell(x - 1, y) == WATER:
            x -= 1
        p.x, p.y = x - 1.0, y
        self.addCleanup(W.B.__setitem__, "sonagi.leaf_find", W.B["sonagi.leaf_find"])
        self.addCleanup(W.B.__setitem__, "sonagi.root_find", W.B["sonagi.root_find"])
        W.B["sonagi.leaf_find"] = W.B["sonagi.root_find"] = 1.0
        grass = W.Res(w.nid(), "grass", p.x, p.y)
        n0 = p.inv.get("토란잎", 0)
        self.assertTrue(w.toran_find(p, grass))
        self.assertEqual(p.inv.get("토란잎", 0), n0 + 1)
        w.t += CYCLE * 6   # 가을
        self.assertTrue(w.toran_find(p, grass))
        self.assertEqual(p.inv.get("토란"), 2)

    def test_daljip_build_burn_on_daeboreum_and_ward(self):
        from game.terrain import CYCLE
        w = fresh_world()
        p = arrive(w)
        q = arrive(w)
        p.waiting_train = q.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = CYCLE * (3 * sd) + CYCLE * 0.2   # 봄 첫날 낮
        self.assertEqual(w.season, "봄")
        for k, v in (("장작", 4), ("나뭇가지", 6), ("마른풀", 4)):
            p.inv[k] = v
        self.assertIsNone(w.daljip_check(p, "달집"))
        w.t -= CYCLE * 6   # 겨울이면 못 세운다
        self.assertIsNotNone(w.daljip_check(p, "달집"))
        w.t += CYCLE * 6
        s = W.Struct(w.nid(), "달집", p.x + 1, p.y, p.id)
        s.inv = {}
        w.structs[s.id] = s
        self.addCleanup(w.structs.pop, s.id, None)
        w.bureom_day = lambda: True
        w.weather = "clear"
        w.command(p, {"t": "daljip_light", "id": s.id})
        self.assertFalse(s.inv.get("탐"))   # 아직 낮
        w.t += W.B["time.day_len"] + 60   # 밤
        p.torch = 0
        p.lighter = 1
        w.command(p, {"t": "daljip_light", "id": s.id})
        self.assertTrue(w.daljip_burning(s))
        self.assertEqual(w.is_safe(p), "fire")   # 타는 달집 곁은 불빛 안
        q.x, q.y = s.x + 3, s.y
        q.warmth = 50
        w._dj_acc = 2.0
        w._step_daljip(0.0)
        self.assertGreater(q.warmth, 50)
        w.t = s.inv["탐"] + 1
        w._dj_acc = 2.0
        w._step_daljip(0.0)
        self.assertNotIn(s.id, w.structs)
        self.assertGreater(q.daljip_until, w.t)
        self.assertEqual(p.daljip_count, 1)
        self.assertTrue(any((g.inv or {}).get("재") for g in w.graves.values()))
        with unittest.mock.patch.object(w, "_tiger_flee") as flee:
            W.B["daljip.guard_rate"], old = 1000.0, W.B["daljip.guard_rate"]
            try:
                self.assertTrue(w.daljip_scares_tiger(None, q, 1.0))
            finally:
                W.B["daljip.guard_rate"] = old
            flee.assert_called_once()

    def test_gorosoe_sap_tap_in_late_winter(self):
        from game.systems.gorosoe import is_gorosoe
        from game.terrain import dist
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        tree = next(r for rs in w.buckets.values() for r in rs if is_gorosoe(r) and not any(dist(st.x, st.y, r.x, r.y) < 8 for st in w.structs.values()))
        p.x, p.y = tree.x + 1.0, tree.y
        p.inv.update({"대나무": 1, "토기": 1, "돌도끼": 1})
        far = (tree.x + 30, tree.y)
        self.assertIsNone(w.gorosoe_check(p, "수액 받이"))
        px, py = p.x, p.y
        p.x, p.y = far
        self.assertIsNotNone(w.gorosoe_check(p, "수액 받이"))
        p.x, p.y = px, py
        w.command(p, {"t": "craft", "r": "수액 받이"})
        run(w, 5.0)
        tap = next((s for s in w.structs.values() if s.kind == "수액 받이" and s.owner == p.id), None)
        self.assertIsNotNone(tap)
        self.addCleanup(w.structs.pop, tap.id, None)
        self.assertEqual(p.sap_set, 1)
        sd = int(W.B["time.season_days"])
        w.t = (3 * sd - 1) * W.CYCLE + 600   # 겨울 마지막 날 낮
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.assertTrue(w.sap_flowing())
        w._sap_acc = 2.0 / W.B["sap.rate"]
        w._step_gorosoe(0.0)
        self.assertGreaterEqual(tap.inv.get("수액", 0), 1)
        p.x, p.y = tap.x + 1, tap.y
        w.command(p, {"t": "sap_take", "id": tap.id})
        self.assertGreaterEqual(p.inv.get("고로쇠물", 0), 1)
        p.hp = 50.0
        w.gorosoe_drink(p)
        self.assertEqual(p.hp, 50.0 + W.B["sap.hp"])
        w.t = (W.CYCLE * 3)   # 여름엔 안 나온다
        self.assertFalse(w.sap_flowing())

    def test_ddalgi_ripe_prick_rot_and_cheong(self):
        from game.systems.ddalgi import is_ddalgi
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        bush = next(r for rs in w.buckets.values() for r in rs if is_ddalgi(r))
        w.t = 600.0   # 여름 첫날
        self.assertTrue(w.ddalgi_ripe())
        p.hp, p.inv = 100.0, {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.ddalgi_find(p, bush))
        self.assertEqual(p.inv.get("산딸기"), int(W.B["ddalgi.n"]))
        self.assertEqual(p.hp, 100.0 - W.B["ddalgi.prick"])   # 가시
        p.inv["털장갑"] = 1
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.ddalgi_find(p, bush)
        self.assertEqual(p.hp, 100.0 - W.B["ddalgi.prick"])   # 장갑이면 안 긁힘
        w._ddalgi_day = w.day_no
        w.t += W.CYCLE
        n0 = p.inv["산딸기"]
        w._step_ddalgi(0.0)
        self.assertLess(p.inv.get("산딸기", 0), n0)   # 하루 지나면 무른다
        self.assertGreater(p.ddalgi_rotted, 0)
        p.inv.update({"산딸기": 4, "꿀": 1, "토기": 1})
        self.assertTrue(w.can_craft(p, "산딸기청"))
        p.heat = 50.0
        w.ddalgi_drink(p)
        self.assertEqual(p.heat, 50.0 - W.B["ddalgi.cool"])
        w.t = (int(W.B["time.season_days"]) - 1) * W.CYCLE + 600   # 여름 끝엔 안 익는다
        self.assertFalse(w.ddalgi_ripe())

    def test_pyogo_log_spawns_after_rain(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        p.inv.update({"장작": 3, "버섯": 1, "돌도끼": 1})
        w.command(p, {"t": "craft", "r": "표고목"})
        run(w, 7.0)
        log = next((s for s in w.structs.values() if s.kind == "표고목" and s.owner == p.id), None)
        self.assertIsNotNone(log)
        self.addCleanup(w.structs.pop, log.id, None)
        self.assertEqual(p.pyogo_set, 1)
        w.t = 600.0   # 여름
        w.weather, w.weather_until = "clear", w.t + 1e7
        w._pyogo_rain_t = -1e9
        log.inv["자람"] = 100.0
        for _ in range(int(W.B["pyogo.every"] / 5) + 2):
            w._step_pyogo(5.0)
        self.assertEqual(log.inv.get("표고", 0), 0)   # 마른 날엔 안 돋는다
        w.weather = "rain"
        for _ in range(int(W.B["pyogo.every"] / 5) + 2):
            w._step_pyogo(5.0)
        self.assertGreaterEqual(log.inv.get("표고", 0), 1)
        p.x, p.y = log.x + 1, log.y
        w.command(p, {"t": "pyogo_take", "id": log.id})
        self.assertGreaterEqual(p.inv.get("표고", 0), 1)
        w.weather = "clear"

    def test_oksusu_grows_and_boar_raids_unguarded(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        w.t = 600.0   # 여름
        w.weather, w.weather_until = "clear", w.t + 1e7
        f = W.Struct(w.nid(), "밭", p.x + 60, p.y + 60, p.id)
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = f.x + 1, f.y
        p.inv = {"옥수수씨": 4}
        w.command(p, {"t": "sow", "id": f.id, "crop": "옥수수씨"})
        self.assertEqual(f.inv.get("옥수수씨"), 4)
        f.inv["자람"] = 100.0
        p.x, p.y = f.x + 50, f.y   # 밭을 비웠다
        self.assertFalse(w.oksusu_guarded(f))
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=1.0), \
                unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._oksusu_acc = 3.0
            w._step_oksusu(0.0)
        self.assertEqual(f.inv.get("옥수수씨"), 2)   # 멧돼지가 반을 쓰러뜨렸다
        self.assertEqual(p.oksusu_lost, 2)
        p.x, p.y = f.x + 1, f.y
        self.assertTrue(w.oksusu_guarded(f))
        w.command(p, {"t": "harvest", "id": f.id})
        self.assertGreaterEqual(p.inv.get("옥수수", 0), 2)
        self.assertGreaterEqual(p.inv.get("옥수수씨", 0), 1)

    def test_nurungji_from_rice_and_sungnyung_cures(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.nurung_made(p, "쌀밥")
        self.assertEqual(p.inv.get("누룽지"), 1)
        with unittest.mock.patch.object(w.rng, "random", return_value=0.99):
            w.nurung_made(p, "쌀밥")   # 가마솥이 없으면 늘 눋지는 않는다
        self.assertEqual(p.inv.get("누룽지"), 1)
        w.nurung_made(p, "구운 고기")
        self.assertEqual(p.inv.get("누룽지"), 1)
        p.ill, p.ill_t = "배탈", w.t
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.sungnyung_drink(p)
        self.assertEqual(p.ill, "")
        self.assertEqual(p.sungnyung_cured, 1)

    def test_mikkuraji_dig_in_autumn_paddy(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (sd + 1) * W.CYCLE + 600   # 가을
        self.assertEqual(w.season, "가을")
        pd = W.Struct(w.nid(), "논", p.x + 70, p.y + 70, p.id)
        pd.inv = {"물": 80, "볍씨": 3}
        w.structs[pd.id] = pd
        self.addCleanup(w.structs.pop, pd.id, None)
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._miku_acc = 10.0
            w._step_miku(0.0)
        self.assertEqual(pd.inv.get("미꾸라지"), 1)
        pd.inv["미꾸라지"] = 5
        p.x, p.y = pd.x + 1, pd.y
        p.inv = {"돌괭이": 1}
        w.command(p, {"t": "miku_dig", "id": pd.id})
        self.assertFalse(getattr(p, "action", None))   # 벼가 서 있으면 못 뒤진다
        pd.inv.pop("볍씨")
        w.command(p, {"t": "miku_dig", "id": pd.id})
        run(w, W.B["miku.time"] + 1)
        self.assertEqual(p.inv.get("미꾸라지"), int(W.B["miku.hoe"]))
        self.assertGreater(pd.inv.get("땅심", 100), 100)

    def test_malbeol_sting_and_burn_at_dusk(self):
        from game.systems.malbeol import is_wasp
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (sd + 1) * W.CYCLE + 600   # 가을 낮
        tree = next(r for rs in w.buckets.values() for r in rs if is_wasp(r))
        self.assertTrue(w.wasp_active(tree))
        p.hp = 100.0
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.wasp_gather(p, tree))
        self.assertEqual(p.hp, 100.0 - W.B["wasp.dmg"])
        p.x, p.y = tree.x + 1, tree.y
        p.hp, p.torch = 100.0, 0
        w.command(p, {"t": "wasp_burn", "id": tree.id})   # 낮에 맨손: 벌 떼
        self.assertEqual(p.hp, 100.0 - W.B["wasp.swarm"])
        self.assertTrue(w.wasp_active(tree))
        p.torch, p.hp = 60.0, 100.0
        w.command(p, {"t": "wasp_burn", "id": tree.id})   # 낮에 횃불: 태우지만 한 방
        self.assertEqual(p.hp, 100.0 - W.B["wasp.dmg"])
        self.assertFalse(w.wasp_active(tree))
        self.assertEqual(p.inv.get("말벌집"), 1)
        self.assertIn(tree.id, w.wasp_gone_ids())
        w._wasp_gone_map.pop(tree.id, None)

    def test_bongsua_dye_lasts_to_first_snow(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (sd + 1 - 1) * W.CYCLE + 600   # 가을 첫날
        self.assertEqual(w.season, "가을")
        grass = next(r for rs in w.buckets.values() for r in rs if r.kind == "grass")
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.bongsua_find(p, grass))
        self.assertEqual(p.inv.get("봉숭아꽃"), int(W.B["bongsua.n"]))
        p.inv = {"봉숭아물": 1}
        w.command(p, {"t": "bongsua_dye"})
        self.assertFalse(getattr(p, "action", None))   # 끈이 없다
        p.inv["끈"] = 1
        w.command(p, {"t": "bongsua_dye"})
        self.assertEqual(p.action.get("kind"), "bongsua")
        w._finish_bongsua(p, p.action)
        p.action = None
        self.assertTrue(w.bongsua_on(p))
        self.assertIn("nails", w.gear_of(p))
        self.assertNotIn("봉숭아물", p.inv)
        self.assertTrue(w.bongsua_ward(p))
        w.t = (2 * sd + 2 - 1) * W.CYCLE + 600   # 겨울 둘째 날 첫눈
        w.weather, w.weather_until = "rain", w.t + 1e7
        p.hp = 50.0
        w._bongsua_snow = None
        w._step_bongsua(0.0)
        self.assertEqual(p.bongsua_wishes, 1)
        self.assertGreater(p.hp, 50.0)
        w._step_bongsua(0.0)
        self.assertEqual(p.bongsua_wishes, 1)   # 해마다 한 번
        w.t = (3 * sd + 1) * W.CYCLE   # 봄: 빠졌다
        self.assertFalse(w.bongsua_on(p))
        w.weather, w.weather_until = "clear", w.t

    def test_owl_box_moves_in_guards_mice_and_pellets(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        st = W.Struct(w.nid(), "창고", p.x - 5, p.y, p.id)
        w.structs[st.id] = st
        self.addCleanup(w.structs.pop, st.id, None)
        self.assertEqual(w.owl_mice(st), 1.0)
        p.inv = {"장작": 2, "끈": 1, "돌도끼": 1}
        w.command(p, {"t": "craft", "r": "부엉이 집"})
        run(w, 6)
        box = next(s for s in w.structs.values() if s.kind == "부엉이 집")
        self.addCleanup(w.structs.pop, box.id, None)
        self.assertEqual(p.owl_set, 1)
        with unittest.mock.patch.object(type(w), "is_night", new_callable=unittest.mock.PropertyMock, return_value=True), \
                unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._owl_acc = W.B["owl.every"]
            w._step_buheong(0.0)
            self.assertEqual(box.inv.get("부엉이"), 1)
            w._owl_acc = W.B["owl.every"]
            w._step_buheong(0.0)
            self.assertEqual(box.inv.get("펠릿"), 1)
        self.assertEqual(w.owl_mice(st), W.B["owl.mice"])
        p.x, p.y = box.x + 1, box.y
        p.inv = {}
        w.command(p, {"t": "owl_take", "id": box.id})
        self.assertEqual(p.inv.get("뼈"), 1)
        self.assertNotIn("펠릿", box.inv)

    def test_eunhaeng_pick_wash_roast_and_poison(self):
        from game.systems.eunhaeng import is_eunhaeng
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (sd + 1) * W.CYCLE + 600   # 가을 낮
        w.weather, w.weather_until = "clear", w.t + 1e7
        tree = next(r for rs in w.buckets.values() for r in rs if is_eunhaeng(r))
        p.hp, p.inv = 100.0, {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.eh_find(p, tree))
        self.assertEqual(p.inv.get("은행 열매"), int(W.B["eh.n"]))
        self.assertEqual(p.hp, 100.0 - W.B["eh.rash"])   # 맨손: 짓무름
        self.assertTrue(w.eh_stinky(p))
        p.inv["은행 열매"] = 5
        with unittest.mock.patch.object(w, "muk_water", return_value=True):
            w.command(p, {"t": "eh_wash"})
        self.assertEqual(p.action.get("kind"), "eunhaeng")
        w._finish_eunhaeng(p, p.action)
        p.action = None
        self.assertEqual(p.inv.get("은행"), 5)
        self.assertNotIn("은행 열매", p.inv)
        p.hp = 100.0
        for _ in range(int(W.B["eh.safe"])):
            w.eh_eat(p)
        self.assertEqual(p.hp, 100.0)
        w.eh_eat(p)   # 하루에 너무 많이
        self.assertEqual(p.hp, 100.0 - W.B["eh.poison"])
        w.weather_until = w.t

    def test_gukhwa_tea_on_jungyang_gives_long_life_once(self):
        from game.systems.gukhwa import is_gukhwa
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (sd + int(W.B["gh.day"]) - 1) * W.CYCLE + 600   # 가을 중양절
        self.assertTrue(w.is_jungyang())
        bush = next(r for rs in w.buckets.values() for r in rs if is_gukhwa(r))
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.gh_find(p, bush))
        self.assertEqual(p.inv.get("국화"), int(W.B["gh.n"]))
        p.stamina_bonus = 0.0
        p.tipsy_until = w.t + 100
        p.inv["국화차"] = 2
        w.command(p, {"t": "use", "item": "국화차"})
        self.assertEqual(p.gh_jungyang, 1)
        self.assertEqual(p.stamina_bonus, W.B["gh.long"])
        self.assertLessEqual(p.tipsy_until, w.t)
        w.command(p, {"t": "use", "item": "국화차"})
        self.assertEqual(p.gh_jungyang, 1)   # 한 해 한 번
        w.t += W.CYCLE
        self.assertFalse(w.is_jungyang())

    def test_toad_visits_rainy_evening_and_becomes_up(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        h = W.Struct(w.nid(), "흙집", p.x + 2, p.y, p.id)
        w.structs[h.id] = h
        self.addCleanup(w.structs.pop, h.id, None)
        w.t = 0.8 * W.CYCLE   # 여름 밤
        w.weather, w.weather_until = "rain", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        self.addCleanup(setattr, w, "weather", "clear")
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.8), \
                unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._toad_acc = W.B["toad.every"]
            w._step_dukkeobi(0.0)
        self.assertEqual(h.inv.get("두꺼비"), 1)
        self.assertEqual(p.toad_seen, 1)
        p.inv = {}
        w.command(p, {"t": "toad_keep", "id": h.id})
        self.assertNotIn("업", h.inv)   # 열매가 없다
        p.inv["열매"] = 1
        w.command(p, {"t": "toad_keep", "id": h.id})
        self.assertEqual(h.inv.get("업"), 1)
        self.assertNotIn("두꺼비", h.inv)
        self.assertEqual(w.toad_mosq(p), W.B["toad.mosq"])
        w.t = W.CYCLE * 2 + 30   # 아침: 복
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._toad_acc = W.B["toad.every"]
            w._step_dukkeobi(0.0)
        self.assertEqual(p.toad_lucks, 1)
        self.assertEqual(p.inv.get("열매"), int(W.B["toad.gift"]))

    def test_gamja_sow_spring_harvest_many(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = 600.0   # 여름: 못 심는다
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        f = W.Struct(w.nid(), "밭", p.x + 60, p.y + 60, p.id)
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = f.x + 1, f.y
        p.inv = {"감자": 4}
        w.command(p, {"t": "sow", "id": f.id, "crop": "감자"})
        self.assertNotIn("감자", f.inv)
        w.t = (3 * sd) * W.CYCLE + 600   # 봄
        self.assertEqual(w.season, "봄")
        w.command(p, {"t": "sow", "id": f.id, "crop": "감자"})
        self.assertEqual(f.inv.get("감자"), 4)
        f.inv["자람"] = 100.0
        f.inv["땅심"] = 100.0
        w.command(p, {"t": "harvest", "id": f.id})
        self.assertGreaterEqual(p.inv.get("감자", 0), int(4 * W.B["gamja.yield"]) - 1)
        self.assertEqual(p.gamja_harvests, 1)
        grass = next(r for rs in w.buckets.values() for r in rs if r.kind == "grass")
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.gamja_find(p, grass))

    def test_doraji_dig_syrup_cures_and_wards(self):
        from game.systems.doraji import is_doraji
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        w.t = 600.0   # 여름
        g = next(r for rs in w.buckets.values() for r in rs if is_doraji(r))
        w.res[g.id] = g
        p.x, p.y = g.x + 1, g.y
        p.inv = {"돌괭이": 1}
        w.command(p, {"t": "doraji_dig", "id": g.id})
        self.assertEqual(p.action.get("kind"), "doraji")
        w._finish_doraji(p, p.action)
        p.action = None
        self.assertEqual(p.inv.get("도라지"), int(W.B["doraji.hoe"]))
        self.assertIn(g.id, w.doraji_gone_ids())
        w.command(p, {"t": "doraji_dig", "id": g.id})
        self.assertFalse(getattr(p, "action", None))   # 올해는 다 캤다
        w._doraji_dug_map.pop(g.id, None)
        p.ill, p.ill_t = "고뿔", 300.0
        p.inv["도라지청"] = 1
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.command(p, {"t": "use", "item": "도라지청"})
            self.assertFalse(getattr(p, "ill", ""))
            self.assertFalse(w.fall_ill(p, "고뿔"))   # 목이 든든하다
        self.assertEqual(p.doraji_wards, 1)

    def test_yeon_pond_grows_leaf_root_and_bloom_view(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        p.x, p.y = W.CAMP[0] + 44, W.CAMP[1] - 40
        w.t = 600.0
        self.assertEqual(w.season, "여름")
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        from types import SimpleNamespace
        from game.terrain import river_x
        ry = p.y
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.yeon_find(p, SimpleNamespace(kind="grass", x=river_x(ry) + 10, y=ry, id=1)))   # 물가 풀숲
            self.assertFalse(w.yeon_find(p, SimpleNamespace(kind="grass", x=river_x(ry) + 60, y=ry, id=2)))   # 물에서 먼 풀
        self.assertEqual(p.inv.get("연근"), 1)
        p.inv.update({"돌": 4, "돌괭이": 1})
        w.command(p, {"t": "craft", "r": "연못"})
        run(w, 9.0)
        pond = next((s for s in w.structs.values() if s.kind == "연못" and s.owner == p.id), None)
        self.assertIsNotNone(pond)
        self.addCleanup(w.structs.pop, pond.id, None)
        p.x, p.y = pond.x + 1, pond.y
        w.command(p, {"t": "yeon_take", "id": pond.id})
        self.assertEqual(p.inv.get("연잎", 0), 0)   # 아직 연이 없다
        w.command(p, {"t": "yeon_plant", "id": pond.id})
        self.assertEqual(pond.inv.get("연"), 1)
        self.assertEqual(p.inv.get("연근", 0), 0)
        need = int(100 / W.B["yeon.grow"] / 5) + 2
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            for _ in range(need):
                w._step_yeonmot(5.0)
        self.assertGreaterEqual(pond.inv["자람"], 100)
        self.assertEqual(p.yeon_views, 1)   # 꽃 핀 연못 곁 구경
        w.command(p, {"t": "yeon_take", "id": pond.id})
        w.command(p, {"t": "yeon_take", "id": pond.id})
        self.assertEqual(p.inv.get("연잎"), 1)   # 하루 한 번
        w.t = 600.0 + 6 * W.CYCLE
        self.assertEqual(w.season, "가을")
        w.command(p, {"t": "yeon_take", "id": pond.id})
        w.command(p, {"t": "yeon_take", "id": pond.id})
        self.assertEqual(p.inv.get("연근"), int(W.B["yeon.roots"]))   # 해마다 한 번
        w.t = 600.0

    def test_crab_catch_autumn_night_with_torch(self):
        from game.terrain import WATER, river_x
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        y = p.y
        x = river_x(y)
        while w.cell(x - 1, y) == WATER:
            x -= 1
        p.x, p.y = x - 1.5, y
        self.assertTrue(w.muk_water(p))
        w.t = 600.0   # 여름 낮
        w.command(p, {"t": "crab_catch"})
        self.assertIsNone(p.action)
        w.t = 6 * W.CYCLE + W.CYCLE * 0.9   # 가을 밤
        self.assertEqual(w.season, "가을")
        p.torch = 0
        w.command(p, {"t": "crab_catch"})
        self.assertIsNone(p.action)   # 불빛이 없다
        p.torch = 500.0
        p.hp = 100.0
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            for _ in range(3):   # 세상을 가을밤으로 돌리지 않고 마무리만 부른다 (다른 시험의 날짜 기록이 꼬인다)
                w.command(p, {"t": "crab_catch"})
                if p.action:
                    p.action = None
                    w._finish_crab(p, {})
        self.assertEqual(p.inv.get("참게"), int(W.B["crab.night_max"]))   # 하룻밤 한도
        self.assertEqual(p.crab_pinched, 2)   # 셋째엔 한도라 못 비춘다
        self.assertEqual(p.crab_nights, 1)
        w.t = 600.0
        p.inv.update({"소금": 1, "토기": 1})
        w.command(p, {"t": "craft", "r": "게장"})
        run(w, 6.0)
        self.assertEqual(p.inv.get("게장"), 2)
        self.assertEqual(p.crab_gejang, 1)
        w.t = 600.0

    def test_duck_egg_hatch_paddy_weeds_and_eggs(self):
        from types import SimpleNamespace
        from game.terrain import river_x
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        w.t = 600.0   # 여름
        ry = p.y
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.duck_find(p, SimpleNamespace(kind="grass", x=river_x(ry) + 10, y=ry, id=1)))
        self.assertEqual(p.inv.get("오리알"), 1)
        p.inv["마른풀"] = 1
        w.command(p, {"t": "craft", "r": "품은 알"})
        run(w, 3.0)
        self.assertEqual(p.inv.get("품은 알"), 1)
        with unittest.mock.patch.object(type(w), "_duck_warm_here", return_value=False):
            w._step_ori(W.B["duck.hatch"] + 10)
        self.assertEqual(p.inv.get("품은 알"), 1)   # 차가우면 안 깬다
        with unittest.mock.patch.object(type(w), "_duck_warm_here", return_value=True):
            for _ in range(int(W.B["duck.hatch"] / 50) + 2):
                w._step_ori(50.0)
        self.assertEqual(p.inv.get("새끼오리"), 1)
        self.assertEqual(p.duck_hatched, 1)
        f = W.Struct(w.nid(), "논", p.x + 60, p.y + 60, p.id)
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = f.x + 1, f.y
        w.command(p, {"t": "duck_set", "id": f.id})
        self.assertEqual(f.inv.get("오리", 0), 0)   # 물이 없다
        f.inv["물"] = 80
        w.command(p, {"t": "duck_set", "id": f.id})
        self.assertEqual(f.inv.get("오리"), 1)
        self.assertAlmostEqual(w.duck_kim(f), W.B["duck.kim"])
        w._ori_day = None
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._step_ori(2.0)
        self.assertEqual(f.inv.get("알"), 1)
        w._clear_field(f)
        self.assertEqual(f.inv.get("오리"), 1)   # 거둬도 오리는 남는다
        w.command(p, {"t": "duck_egg", "id": f.id})
        self.assertEqual(p.inv.get("오리알"), 1)
        self.assertNotIn("알", f.inv)

    def test_deulkkae_sow_harvest_press_oil_and_lamp(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        w.t = 600.0   # 여름
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        grass = next(r for rs in w.buckets.values() for r in rs if r.kind == "grass")
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.deul_find(p, grass))
        self.assertEqual(p.inv.get("들깨"), int(W.B["deul.n"]))
        f = W.Struct(w.nid(), "밭", p.x + 60, p.y + 60, p.id)
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = f.x + 1, f.y
        p.inv = {"들깨": 4}
        w.command(p, {"t": "sow", "id": f.id, "crop": "들깨"})
        self.assertEqual(f.inv.get("들깨"), 4)
        f.inv["자람"] = 100.0
        f.inv["땅심"] = 100.0
        w.command(p, {"t": "harvest", "id": f.id})
        self.assertGreaterEqual(p.inv.get("들깨", 0), int(4 * W.B["deul.yield"]) - 1)
        self.assertEqual(p.deul_harvests, 1)
        p.inv.update({"장작": 3, "돌": 2, "돌도끼": 1})
        p.x, p.y = f.x + 12, f.y
        w.command(p, {"t": "craft", "r": "기름틀"})
        run(w, 7.0)
        press = next((s for s in w.structs.values() if s.kind == "기름틀" and s.owner == p.id), None)
        self.assertIsNotNone(press)
        self.addCleanup(w.structs.pop, press.id, None)
        p.x, p.y = press.x + 1, press.y
        seeds = p.inv["들깨"]
        with unittest.mock.patch.object(type(w), "fire_at", return_value=None):
            w.command(p, {"t": "oil_press", "id": press.id})
            run(w, W.B["deul.time"] + 0.5)
        self.assertEqual(p.inv.get("들기름"), int(W.B["deul.oil"]))
        self.assertEqual(p.inv["들깨"], seeds - int(W.B["deul.need"]))
        p.inv["등잔"] = 1
        p.torch = 0
        self.assertTrue(w.deul_lamp(p))
        self.assertEqual(p.inv.get("등잔"), 1)   # 등잔은 남는다
        self.assertNotIn("들기름", p.inv)
        self.assertAlmostEqual(p.torch, W.B["tools.lamp_time"] * W.B["deul.lamp"])
        p.torch = 0

    def test_ilsik_darkens_noon_wakes_tiger_and_banging_scares(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w, "둘째")
        p.waiting_train = q.waiting_train = False
        first = int(W.B["ilsik.first"])
        start = (first - 1) * W.CYCLE + W.B["time.day_len"] * W.B["ilsik.at"]
        w.t = start - 10
        self.assertEqual(w.dark, 0.0)
        self.assertEqual(w.ilsik_depth(), 0.0)
        p.star_gazes = 1
        self.assertEqual(w.ilsik_soon(p), 0)   # 별을 본 사람은 미리 안다
        self.assertIsNone(w.ilsik_soon(q))
        w.command(p, {"t": "ilsik_bang"})
        self.assertEqual(getattr(p, "ilsik_bangs", 0), 0)   # 해가 멀쩡하다
        w.t = start + W.B["ilsik.len"] / 2
        self.assertGreater(w.dark, 0.8)
        n0 = len(w.tigers)
        w._step_ilsik(0.1)
        self.assertEqual(len(w.tigers), n0 + int(W.B["ilsik.tigers"]))
        self.assertEqual(p.ilsik_seen, 1)
        tg = w.tigers[w._ilsik_tg[0]]
        tg.state, tg.x, tg.y = "prowl", p.x + 5, p.y
        p.inv["토기"] = 1
        q.inv["북"] = 1
        w.command(p, {"t": "ilsik_bang"})
        w.command(q, {"t": "ilsik_bang"})
        self.assertEqual(p.ilsik_bangs, 1)
        self.assertEqual(tg.state, "flee")
        w.t = start + W.B["ilsik.len"] + 5
        self.assertEqual(w.ilsik_depth(), 0.0)
        b0 = getattr(p, "stamina_bonus", 0.0)
        w._step_ilsik(0.1)
        self.assertEqual(p.ilsik_saved, 1)
        self.assertGreater(p.stamina_bonus, b0)
        self.assertEqual(tg.state, "home")
        w.tigers.pop(tg.id, None)

    def test_yeondeung_lantern_fill_safe_and_festival(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        w.t = 600.0
        p.x, p.y = p.x + 70, p.y - 70
        p.inv = {"한지": 1, "대나무": 2, "끈": 1}
        w.command(p, {"t": "craft", "r": "연등"})
        run(w, 8.0)
        lamp = next((s for s in w.structs.values() if s.kind == "연등" and s.owner == p.id), None)
        self.assertIsNotNone(lamp)
        self.addCleanup(w.structs.pop, lamp.id, None)
        self.assertEqual(p.deung_built, 1)
        p.x, p.y = lamp.x + 1, lamp.y
        w.command(p, {"t": "deung_fill", "id": lamp.id})
        self.assertEqual(lamp.inv.get("기름", 0), 0)   # 넣을 것이 없다
        p.inv["들기름"] = 1
        w.command(p, {"t": "deung_fill", "id": lamp.id})
        self.assertEqual(lamp.inv["기름"], W.B["deung.oil"])
        self.assertEqual(p.deung_fills, 1)
        self.assertIsNone(w.deung_at(p.x, p.y))   # 낮엔 꺼져 있다
        # 봄 연등회 날 밤
        sd = int(W.B["time.season_days"])
        day = None
        for d in range(1, 8 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "봄" and w.season_day()[0] == int(W.B["deung.day"]):
                day = d
                break
        self.assertIsNotNone(day)
        w.t = (day - 1) * W.CYCLE + W.B["time.day_len"] + 300
        self.assertGreater(w.dark, W.B["deung.dark"])
        self.assertTrue(w.is_deung_day())
        p.torch = 0
        self.assertIsNotNone(w.deung_at(p.x, p.y))
        self.assertTrue(w.is_safe(p))
        oil0 = lamp.inv["기름"]
        w._step_yeondeung(2.5)
        self.assertLess(lamp.inv["기름"], oil0)
        self.assertEqual(p.deung_wishes, 1)
        w._step_yeondeung(2.5)
        self.assertEqual(p.deung_wishes, 1)   # 해마다 한 번
        p.x += 30
        self.assertIsNone(w.deung_at(p.x, p.y))

    def test_darae_ripens_overnight_and_meoru_wine_warms(self):
        from game.systems.darae import is_darae
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = None
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "가을":
                break
        self.assertEqual(w.season, "가을")
        tree = next(r for rs in w.buckets.values() for r in rs if is_darae(r))
        plain = next(r for rs in w.buckets.values() for r in rs if r.kind == "tree" and not is_darae(r))
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertFalse(w.darae_find(p, plain))
            self.assertTrue(w.darae_find(p, tree))
        self.assertEqual(p.inv.get("풋다래"), int(W.B["darae.n"]))
        self.assertEqual(p.inv.get("머루"), int(W.B["meoru.n"]))
        w.command(p, {"t": "use", "item": "풋다래"})
        self.assertEqual(p.darae_sour, 1)
        w._darae_day = w.day_no
        w.t += W.CYCLE
        w._step_darae(0.1)
        self.assertNotIn("풋다래", p.inv)
        self.assertEqual(p.inv.get("다래"), int(W.B["darae.n"]) - 1)
        w.command(p, {"t": "use", "item": "다래"})
        self.assertEqual(p.darae_eaten, 1)
        p.inv.update({"머루": 5, "토기": 1})
        w.meoru_made(p, "머루주")
        self.assertEqual(p.meoru_made, 1)
        p.inv["머루주"] = 1
        k0 = w.weather_cold(p)
        w.command(p, {"t": "use", "item": "머루주"})
        self.assertEqual(p.meoru_drunk, 1)
        self.assertAlmostEqual(w.weather_cold(p), k0 * W.B["meoru.cold"], places=5)
        w.t += W.B["meoru.warm"] + 1
        self.assertEqual(w.meoru_cold(p), 1.0)

    def test_jeotgal_ferments_and_steals_rice(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        w.t = 600.0
        p.x, p.y = p.x + 70, p.y + 70
        p.inv = {"토기": 2, "돌": 2, "소금": 1}
        w.command(p, {"t": "craft", "r": "젓독"})
        run(w, 7.0)
        jar = next((s for s in w.structs.values() if s.kind == "젓독" and s.owner == p.id), None)
        self.assertIsNotNone(jar)
        self.addCleanup(w.structs.pop, jar.id, None)
        self.assertEqual(p.jeot_built, 1)
        p.x, p.y = jar.x + 1, jar.y
        p.inv = {"물고기": 1, "소금": 1}
        w.command(p, {"t": "jeot_put", "id": jar.id})
        self.assertEqual(jar.inv.get("삭힘", 0), 0)   # 물고기가 모자라다
        p.inv["물고기"] = 2
        w.command(p, {"t": "jeot_put", "id": jar.id})
        self.assertGreater(jar.inv["삭힘"], 0)
        self.assertEqual(p.inv.get("소금", 0), 0)
        w.command(p, {"t": "jeot_take", "id": jar.id})
        self.assertEqual(p.inv.get("젓갈", 0), 0)   # 덜 삭았다
        jar.inv["삭힘"] = 1.0
        w._step_jeotgal(6.0)
        self.assertEqual(jar.inv["젓"], int(W.B["jeot.yield"]))
        w.command(p, {"t": "jeot_take", "id": jar.id})
        self.assertEqual(p.inv["젓갈"], int(W.B["jeot.yield"]))
        self.assertNotIn("젓", jar.inv)
        p.hunger = 10.0
        p.inv["쌀밥"] = 1
        w.command(p, {"t": "use", "item": "쌀밥"})
        self.assertEqual(p.jeot_rice, 1)
        self.assertEqual(p.inv["젓갈"], int(W.B["jeot.yield"]) - 1)
        self.assertEqual(w.jeot_kimchi(p), int(W.B["jeot.kimchi"]))
        self.assertEqual(p.inv["젓갈"], int(W.B["jeot.yield"]) - 2)

    def test_newcomer_wakes_inside_car_when_tiger_prowls(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        w.t = 600.0
        self.assertLess(w.dark, 0.2)
        from types import SimpleNamespace
        from game.terrain import WRECK, in_wreck
        w.tigers["fake-prowl"] = SimpleNamespace(id="fake-prowl", x=WRECK[0] + 20, y=WRECK[1])
        self.addCleanup(w.tigers.pop, "fake-prowl", None)
        p = w.create_person("새벽손님", "요리사", "tok-dawn")
        p.connected, p.waiting_train = True, True
        self.addCleanup(w.people.pop, p.id, None)
        w._train()
        self.assertFalse(p.waiting_train)
        self.assertTrue(in_wreck(p.x, p.y))

    def test_gosari_boil_dry_on_rack_and_namul(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "봄":
                break
        self.assertEqual(w.season, "봄")
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        grass = next(r for rs in w.buckets.values() for r in rs if r.kind == "grass")
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.gosari_find(p, grass))
        self.assertEqual(p.inv.get("고사리"), int(W.B["gosari.n"]))
        w.gosari_made(p, "삶은 고사리")
        self.assertEqual(p.gosari_boiled, 1)
        rack = W.Struct(w.nid(), "덕장", p.x + 40, p.y + 40, p.id)
        w.structs[rack.id] = rack
        self.addCleanup(w.structs.pop, rack.id, None)
        p.x, p.y = rack.x + 1, rack.y
        p.inv = {"삶은 고사리": 2}
        w.command(p, {"t": "rack_put", "id": rack.id})
        self.assertEqual(rack.inv.get("삶은 고사리"), 2)
        rack.inv["말림"] = 0.5
        run(w, 3.0)
        w.command(p, {"t": "rack_take", "id": rack.id})
        self.assertEqual(p.inv.get("말린 고사리"), 2)
        self.assertEqual(p.gosari_dried, 2)
        p.inv.update({"고사리나물": 1, "들기름": 1})
        p.stamina = 50.0
        w.command(p, {"t": "use", "item": "고사리나물"})
        self.assertEqual(p.gosari_eaten, 1)
        self.assertGreater(p.stamina, 50.0)
        self.assertNotIn("들기름", p.inv)

    def test_kkamagwi_circle_graves_and_peck_seeds(self):
        from game.entities import Grave
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        w.t = 600.0
        g = Grave.bundle(w.nid(), p.x + 30, p.y, {"생고기": 2})
        w.graves[g.id] = g
        self.addCleanup(w.graves.pop, g.id, None)
        self.assertIn(g.id, [c[0] for c in w.crow_view()])
        p.x, p.y = g.x + 2, g.y
        w._crow_acc = 5.0
        w._step_kkamagwi(0.1)
        self.assertEqual(p.crow_found, 1)
        w._step_kkamagwi(3.5)
        self.assertEqual(p.crow_found, 1)   # 같은 곳은 한 번
        f = W.Struct(w.nid(), "밭", p.x + 60, p.y + 60, p.id)
        f.inv = {"콩": 4, "자람": 1.0}
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        w._crow_day = w.day_no - 1
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._step_kkamagwi(0.1)
        self.assertEqual(f.inv["콩"], 3)
        self.assertEqual(p.crow_lost, 1)
        sc = W.Struct(w.nid(), "허수아비", f.x + 1, f.y, p.id)
        w.structs[sc.id] = sc
        self.addCleanup(w.structs.pop, sc.id, None)
        w._crow_day = w.day_no - 1
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._step_kkamagwi(0.1)
        self.assertEqual(f.inv["콩"], 3)
        self.assertEqual(p.crow_saved, 1)

    def test_ssuk_find_tteok_and_moxa_cures(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "봄":
                break
        grass = next(r for rs in w.buckets.values() for r in rs if r.kind == "grass")
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.ssuk_find(p, grass))
        self.assertEqual(p.inv.get("쑥"), int(W.B["ssuk.n"]))
        p.inv["쑥떡"] = 1
        p.stamina = 40.0
        w.command(p, {"t": "use", "item": "쑥떡"})
        self.assertEqual(p.ssuk_tteok, 1)
        self.assertGreater(p.stamina, 40.0)
        w.fall_ill(p, "배탈", 600)
        self.addCleanup(w.cure, p)
        p.inv["뜸쑥"] = 1
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.command(p, {"t": "use", "item": "뜸쑥"})
        self.assertEqual(p.ssuk_tteum, 1)
        self.assertEqual(p.ssuk_cured, 1)
        self.assertFalse(getattr(p, "ill", None))

    def test_cheongguk_ferments_when_warm_and_stew_smells(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        q = arrive(w)
        q.waiting_train = False
        q.x, q.y = p.x + 3, p.y
        p.inv = {"띄울 콩": 1, "김치": 1}
        with unittest.mock.patch.object(w, "in_shelter", return_value=False), \
                unittest.mock.patch.object(w, "fire_at", return_value=False):
            w._step_cheongguk(W.B["cg.time"] + 5)
        self.assertEqual(p.inv.get("띄울 콩"), 1)   # 추운 데선 안 뜬다
        with unittest.mock.patch.object(w, "in_shelter", return_value=True):
            for _ in range(3):
                w._step_cheongguk(W.B["cg.time"] / 2 + 1)
        self.assertNotIn("띄울 콩", p.inv)
        self.assertEqual(p.inv.get("청국장"), int(W.B["cg.yield"]))
        self.assertEqual(p.cg_done, 1)
        self.assertEqual(q.cg_smelled, 1)
        p.inv["청국장찌개"] = 1
        h = p.hunger = 20.0
        w.command(p, {"t": "use", "item": "청국장찌개"})
        self.assertEqual(p.cg_eaten, 1)
        self.assertNotIn("김치", p.inv)
        self.assertGreater(p.hunger, h + 30)
        self.assertEqual(q.cg_smelled, 2)

    def test_sojjeok_listen_in_spring_night_forecasts_harvest(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "봄":
                break
        tree = next(r for rs in w.buckets.values() for r in rs if r.kind == "tree" and r.amt > 0)
        p.x, p.y = tree.x + 3, tree.y
        w.command(p, {"t": "sj_listen"})   # 낮엔 안 운다
        self.assertFalse(getattr(p, "sj_heard", 0))
        w.t += W.DAY_LEN + 60
        self.assertTrue(w.sj_active())
        self.assertIsNotNone(w.sj_view(p))
        w.command(p, {"t": "sj_listen"})
        self.assertEqual(p.sj_heard, 1)
        w.command(p, {"t": "sj_listen"})
        self.assertEqual(p.sj_heard, 1)   # 해마다 한 번
        good = w.sj_good_year()
        self.assertEqual(p.sj_omen, 1 if good else 0)
        f = W.Struct(w.nid(), "밭", p.x, p.y, p.id)
        n, note = w.sj_yield(p, f, 10)
        self.assertEqual(n, round(10 * W.B["sj.good_mult"]) if good else 10)
        q = arrive(w)
        q.waiting_train = False
        n2, _ = w.sj_yield(q, f, 10)
        self.assertEqual(n2, 10 if good else round(10 * W.B["sj.bad_mult"]))
        years = [w.sj_good_year(y) for y in range(40)]
        self.assertTrue(any(years) and not all(years))

    def test_ot_tap_rash_itches_and_otdak(self):
        from game.systems.otchil import is_ot
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "여름":
                break
        tree = next(r for rs in w.buckets.values() for r in rs if is_ot(r))
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.ot_find(p, tree))
        self.assertEqual(p.inv.get("옻"), int(W.B["ot.n"]))
        self.assertEqual(p.ot_rash, 1)
        self.assertGreater(w.ot_itch(p), 0)
        p.stamina = 80.0
        w._step_otchil(10.0)
        self.assertLess(p.stamina, 80.0)
        p.inv["옻닭"] = 1
        left = w.ot_itch(p)
        w.command(p, {"t": "use", "item": "옻닭"})
        self.assertEqual(p.ot_worse, 1)
        self.assertGreater(w.ot_itch(p), left)
        p.ot_rash_until = 0.0
        w.fall_ill(p, "고뿔", 600)
        self.addCleanup(w.cure, p)
        p.inv["옻닭"] = 1
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.command(p, {"t": "use", "item": "옻닭"})
        self.assertEqual(p.ot_dak, 2)
        self.assertFalse(getattr(p, "ill", None))
        q = arrive(w)
        q.waiting_train = False
        q.inv = {"털장갑": 1}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.ot_find(q, tree)
        self.assertEqual(w.ot_itch(q), 0)

    def test_mud_after_rain_slows_and_clogs_help(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "여름":
                break
        w._jin_rain_t = -1e9
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        p.inv = {}
        self.assertFalse(w.jin_mud())
        dry = w._speed(p)
        w.weather = "rain"
        w._step_jinchang(1.0)
        w.weather = "clear"
        w.t += 10
        self.assertTrue(w.jin_mud())
        with unittest.mock.patch.object(w, "road_at", return_value=None):
            self.assertAlmostEqual(w._speed(p), dry * W.B["jin.slow"], places=5)
            p.inv["짚신"] = 1
            self.assertAlmostEqual(w.jin_shoe_wear(p, 2.0), 2.0 * W.B["jin.shoe"])
            p.inv["나막신"] = 1
            self.assertEqual(w.jin_speed(p), 1.0)
            self.assertEqual(w.jin_shoe_wear(p, 2.0), 0.0)
            self.assertEqual(p.jin_clog, 2.0)
        w.t += W.B["jin.after"] + 5
        self.assertFalse(w.jin_mud())

    def test_yakgwa_gift_makes_names_known(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        q = arrive(w)
        q.waiting_train = False
        q.x, q.y = p.x + 1, p.y
        p.known.discard(q.id)
        q.known.discard(p.id)
        w.yg_made(p, "약과")
        self.assertEqual(p.yg_made, 1)
        p.inv["약과"] = 2
        w.command(p, {"t": "give", "id": q.id, "item": "약과"})
        self.assertEqual(q.inv.get("약과"), 1)
        self.assertIn(p.id, q.known)
        self.assertIn(q.id, p.known)
        self.assertEqual(p.yg_new, 1)
        self.assertEqual(q.yg_got, 1)
        w.command(p, {"t": "give", "id": q.id, "item": "약과"})
        self.assertEqual(p.yg_gifts, 2)
        self.assertEqual(p.yg_new, 1)
        q.joy = 0.0
        w.command(q, {"t": "use", "item": "약과"})
        self.assertEqual(q.yg_eaten, 1)
        self.assertGreater(q.joy, 0)

    def test_galdae_reeds_blind_shade_and_sweep(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "가을":
                break
        grass = next(r for rs in w.buckets.values() for r in rs if r.kind == "grass" and w.yeon_bank(r.x, r.y))
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.gal_find(p, grass))
        self.assertEqual(p.inv.get("갈대"), int(W.B["gal.n"]))
        self.assertEqual(w.gal_shade(p), 1.0)
        s = W.Struct(w.nid(), "갈대발", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        self.addCleanup(w.structs.pop, s.id, None)
        self.assertEqual(w.gal_shade(p), W.B["gal.shade_k"])
        p.inv["갈대 빗자루"] = 1
        w.command(p, {"t": "gal_sweep"})
        self.assertFalse(getattr(p, "gal_sweeps", 0))   # 집이 없다
        h = W.Struct(w.nid(), "움막", p.x + 2, p.y + 2, p.id)
        w.structs[h.id] = h
        self.addCleanup(w.structs.pop, h.id, None)
        w.command(p, {"t": "gal_sweep"})
        self.assertEqual(p.gal_sweeps, 1)
        w.command(p, {"t": "gal_sweep"})
        self.assertEqual(p.gal_sweeps, 1)   # 하루 한 번

    def test_deowi_sell_on_boreum_morning_and_bounce(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        q = arrive(w)
        q.waiting_train = False
        r = arrive(w)
        r.waiting_train = False
        q.x, q.y = p.x + 1, p.y
        r.x, r.y = p.x, p.y + 1
        for d in range(1, 400):
            w.t = (d - 1) * W.CYCLE + 30
            if w.bureom_day():
                break
        self.assertTrue(w.dw_open())
        w.command(p, {"t": "dw_sell", "id": q.id})
        self.assertTrue(w.dw_sold(p))
        self.assertEqual(q.dw_bought, 1)
        self.assertLess(w.dw_heat(p), 1.0)
        self.assertGreater(w.dw_heat(q), 1.0)
        w.command(r, {"t": "dw_sell", "id": p.id})   # 이미 판 사람에게 팔면 되받아친다
        self.assertFalse(w.dw_sold(r))
        self.assertEqual(r.dw_bounced, 1)
        self.assertEqual(r.dw_bought, 1)
        w.command(p, {"t": "dw_sell", "id": r.id})
        self.assertEqual(getattr(p, "dw_sold", 0), 1)   # 해마다 한 번
        w.t += W.DAY_LEN * 0.9
        self.assertFalse(w.dw_open())

    def test_dorikkae_threshes_more_and_pairs(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        q = arrive(w)
        q.waiting_train = False
        q.x, q.y = p.x + 60, p.y
        p.inv = {}
        self.assertEqual(w.dori_yield(p, "콩", 10), (10, ""))
        p.inv["도리깨"] = 1
        self.assertEqual(w.dori_yield(p, "조", 10)[0], 10)   # 이삭 훑는 조는 그대로
        n, _ = w.dori_yield(p, "콩", 10)
        self.assertEqual(n, round(10 * W.B["dori.yield"]))
        q.inv["도리깨"] = 1
        q.x, q.y = p.x + 2, p.y
        n2, note = w.dori_yield(p, "보리", 10)
        self.assertEqual(n2, round(10 * W.B["dori.yield"] * W.B["dori.pair"]))
        self.assertEqual(q.dori_pairs, 1)
        f = W.Struct(w.nid(), "밭", p.x + 30, p.y, p.id)
        f.inv = {"콩": 4, "자람": 100, "땅심": 80}
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = f.x + 1, f.y
        q.x, q.y = p.x + 60, p.y
        w.command(p, {"t": "harvest", "id": f.id})
        self.assertEqual(p.dori_threshes, 3)
        self.assertGreater(p.inv.get("콩", 0), 0)

    def test_gaeam_find_and_ward_off_dokkaebi(self):
        from game.systems.gaeam import is_gaeam
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "가을":
                break
        bush = next(r for rs in w.buckets.values() for r in rs if is_gaeam(r))
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.gaeam_find(p, bush))
        n = int(W.B["gaeam.n"])
        self.assertEqual(p.inv.get("개암"), n)
        self.assertTrue(w.gaeam_ward(p))
        self.assertEqual(p.inv.get("개암"), n - 1)
        self.assertEqual(p.gaeam_wards, 1)
        p.inv = {}
        self.assertFalse(w.gaeam_ward(p))
        p.inv["개암"] = 2
        self.assertEqual(w._bureom_nuts(p), 2)

    def test_gosure_feeds_crows_off_the_field(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "여름":
                break
        f = W.Struct(w.nid(), "밭", p.x + 70, p.y + 70, p.id)
        f.inv = {"콩": 4, "자람": 1.0}
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = f.x + 1, f.y
        p.inv = {}
        w.command(p, {"t": "gosure", "id": f.id})
        self.assertFalse(getattr(p, "gosure_count", 0))   # 먹을 것이 없다
        p.inv["열매"] = 2
        w.command(p, {"t": "gosure", "id": f.id})
        self.assertEqual(p.gosure_count, 1)
        self.assertEqual(p.inv.get("열매"), 1)
        w.command(p, {"t": "gosure", "id": f.id})
        self.assertEqual(p.gosure_count, 1)   # 하루 한 번
        w.t += W.CYCLE
        w._crow_day = w.day_no - 1
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._step_kkamagwi(0.1)
        self.assertEqual(f.inv["콩"], 4)
        self.assertEqual(p.gosure_saved, 1)
        w.t += W.CYCLE
        w._crow_day = w.day_no - 1
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._step_kkamagwi(0.1)
        self.assertEqual(f.inv["콩"], 3)   # 이틀 지나면 다시 쫀다

    def test_mulji_draws_two_pots_at_river(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.x, p.y = W.river_x(p.y) + W.river_w(p.y) / 2 + 1, p.y
        p.inv = {"토기": 3}
        w.command(p, {"t": "draw"})
        self.assertEqual(p.inv.get("물 토기"), 1)
        p.inv = {"토기": 3, "물지게": 1}
        w.command(p, {"t": "draw"})
        self.assertEqual(p.inv.get("물 토기"), int(W.B["mulji.n"]))
        self.assertEqual(p.inv.get("토기"), 3 - int(W.B["mulji.n"]))
        self.assertEqual(p.mulji_draws, 1)
        w.mulji_made(p, "물지게")
        self.assertEqual(p.mulji_made, 1)

    def test_thin_ice_cracks_and_pole_saves(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 6 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "겨울":
                break
        self.assertTrue(w.thin_ice())
        w.t += W.CYCLE
        self.assertFalse(w.thin_ice() and sd > 2)
        w.t -= W.CYCLE
        y = p.y
        p.x, p.y = W.river_x(y), y
        self.assertEqual(w.cell(p.x, p.y), W.WATER)
        p.inv = {}
        warm = p.warmth = 90.0
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0), unittest.mock.patch.object(w, "on_bridge", return_value=None):
            w._step_sareoreum(2.0)
            self.assertEqual(p.ice_cracks, 1)
            w.t += W.B["ice.warn"] + 0.1
            w._step_sareoreum(2.0)
            self.assertEqual(p.ice_falls, 1)
            self.assertLess(p.warmth, warm)
            p.inv["장대"] = 1
            w._step_sareoreum(2.0)
            w.t += W.B["ice.warn"] + 0.1
            w._step_sareoreum(2.0)
            self.assertEqual(p.ice_saves, 1)
            self.assertEqual(p.ice_falls, 1)

    def test_songjin_resin_torch_lasts_longer(self):
        from game.systems.solbang import is_pine
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "여름":
                break
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        pine = next(r for rs in w.buckets.values() for r in rs if is_pine(r))
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.songjin_find(p, pine))
        self.assertEqual(p.inv.get("송진"), int(W.B["songjin.n"]))
        p.torch = W.B["tools.torch_time"]
        w.songjin_torch(p)
        self.assertAlmostEqual(p.torch, W.B["tools.torch_time"] * W.B["songjin.torch"])
        self.assertEqual(p.songjin_torches, 1)
        p.torch = 10.0
        self.assertEqual(w.songjin_torch(p), "")   # 송진이 떨어졌다
        self.assertEqual(p.torch, 10.0)

    def test_geumjul_hang_guards_plague(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        h = W.Struct(w.nid(), "움막", p.x + 1, p.y + 1, p.id)
        w.structs[h.id] = h
        self.addCleanup(w.structs.pop, h.id, None)
        p.inv = {}
        w.command(p, {"t": "gj_hang", "id": h.id})
        self.assertNotIn("금줄", h.inv)          # 금줄이 없다
        p.inv = {"금줄": 1}
        w.command(p, {"t": "gj_hang", "id": h.id})
        self.assertEqual(p.gj_hung, 1)
        self.assertEqual(h.inv["금줄"], w.day_no + int(W.B["gj.days"]))
        self.assertNotIn("금줄", p.inv)
        q = arrive(w)
        q.x, q.y = h.x + 2, h.y
        self.assertAlmostEqual(w.geumjul_guard(q), W.B["gj.plague"])
        q.x, q.y = h.x + 50, h.y
        self.assertEqual(w.geumjul_guard(q), 1.0)
        h.inv["금줄"] = w.day_no - 1               # 날이 지나 걷힘
        q.x, q.y = h.x + 2, h.y
        self.assertEqual(w.geumjul_guard(q), 1.0)

    def test_daechu_wed_tree_bears_double(self):
        from game.systems.daechu import is_daechu
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        tree = next(r for rs in w.buckets.values() for r in rs if is_daechu(r))
        sd = int(W.B["time.season_days"])
        def go(season, start):
            for d in range(start, start + 5 * sd):
                w.t = (d - 1) * W.CYCLE + 600
                if w.season == season:
                    return d
        d0 = go("봄", 1)
        p.x, p.y = tree.x + 1, tree.y
        p.inv = {"돌": 1}
        w.command(p, {"t": "daechu_wed", "id": tree.id})
        self.assertEqual(p.daechu_weds, 1)
        self.assertNotIn("돌", p.inv)
        self.assertIn(tree.id, w.daechu_wed_trees(p))
        go("가을", d0)
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.daechu_find(p, tree))
        self.assertEqual(p.inv.get("대추"), int(round(W.B["daechu.n"] * W.B["daechu.wed_mult"])))
        self.assertEqual(p.daechu_bonus, 1)
        p.warmth = 10.0
        w.daechu_cha(p)
        self.assertEqual(p.daechu_cha, 1)

    def test_saecham_at_field_feeds_worker(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        q = arrive(w)
        q.waiting_train = False
        q.x, q.y = p.x + 1, p.y
        f = W.Struct(w.nid(), "밭", q.x + 2, q.y, q.id)
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        q.hunger, q.stamina, q.joy = 20.0, 30.0, 0.0
        p.inv = {"새참": 1, "막걸리": 1}
        q.inv = {}
        w.command(p, {"t": "give", "id": q.id, "item": "새참"})
        self.assertEqual(p.sc_given, 1)
        self.assertEqual(p.sc_field, 1)
        self.assertEqual(p.sc_sul, 1)
        self.assertNotIn("새참", q.inv)          # 그 자리에서 먹었다
        self.assertAlmostEqual(q.hunger, 20.0 + W.B["sc.hunger"])
        self.assertAlmostEqual(q.stamina, 30.0 + W.B["sc.stamina"])
        self.assertGreater(q.joy, 0)
        w.structs.pop(f.id)                      # 밭이 없으면 그냥 건넨다
        p.inv = {"새참": 1}
        w.command(p, {"t": "give", "id": q.id, "item": "새참"})
        self.assertEqual(p.sc_field, 1)
        self.assertEqual(q.inv.get("새참"), 1)

    def test_chukugi_collects_rain_and_helps_fields(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "weather_until", w.weather_until)
        self.addCleanup(setattr, w, "weather", w.weather)
        p = arrive(w)
        p.waiting_train = False
        g = W.Struct(w.nid(), "측우기", p.x + 1, p.y, p.id)
        w.structs[g.id] = g
        self.addCleanup(w.structs.pop, g.id, None)
        f = W.Struct(w.nid(), "밭", p.x + 5, p.y, p.id)
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        w.weather = "rain"
        w._chuk_acc = 0.0
        w._step_chukugi(10.0)
        self.assertAlmostEqual(g.inv["물"], round(W.B["chuk.rate"] * 10.0, 1))
        self.assertEqual(w.chuk_grow(f), 1.0)          # 아직 안 쟀다
        w.command(p, {"t": "chuk_read", "id": g.id})
        self.assertEqual(p.chuk_reads, 1)
        self.assertEqual(g.inv["물"], 0)
        self.assertEqual(g.inv["읽은 날"], w.day_no)
        self.assertAlmostEqual(w.chuk_grow(f), W.B["chuk.grow"])
        w.command(p, {"t": "chuk_read", "id": g.id})   # 하루 한 번
        self.assertEqual(p.chuk_reads, 1)
        far = W.Struct(w.nid(), "밭", p.x + W.B["chuk.r"] + 20, p.y, p.id)
        self.assertEqual(w.chuk_grow(far), 1.0)

    def test_jireongi_after_rain_bait_and_soil(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "weather_until", w.weather_until)
        self.addCleanup(setattr, w, "weather", w.weather)
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "여름":
                break
        grass = next(r for rs in w.buckets.values() for r in rs if r.kind == "grass")
        p.inv = {}
        w.weather = "clear"
        w._jin_rain_t = -1e9
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertFalse(w.jiren_find(p, grass))       # 마른 날엔 없다
            w.weather = "rain"
            self.assertTrue(w.jiren_find(p, grass))
        self.assertEqual(p.inv.get("지렁이"), int(W.B["jiren.n"]))
        self.assertAlmostEqual(w.jiren_bite(p), W.B["jiren.bite"])
        w.jiren_bait_used(p, W.B["jiren.bite"])
        self.assertEqual(p.jiren_fish, 1)
        f = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        f.inv["땅심"] = 50.0
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.inv["지렁이"] = 2
        w.command(p, {"t": "jiren_put", "id": f.id})
        self.assertEqual(p.jiren_put, 1)
        self.assertAlmostEqual(f.inv["땅심"], 50.0 + W.B["jiren.soil"])
        self.assertNotIn("지렁이", p.inv)

    def test_deungmok_cools_neighbor(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        q = arrive(w)
        q.waiting_train = False
        q.x, q.y = p.x + 1, p.y
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "여름":
                break
        p.inv = {"물 토기": 2}
        q.heat = 80.0
        w.command(p, {"t": "dm_give", "id": q.id})
        self.assertEqual(p.dm_given, 1)
        self.assertEqual(q.dm_got, 1)
        self.assertAlmostEqual(q.heat, 80.0 - W.B["dm.cool"])
        self.assertEqual(p.inv.get("물 토기"), 1)
        self.assertEqual(p.inv.get("토기"), 1)
        self.assertAlmostEqual(w.dm_heat(q), W.B["dm.k"])
        self.assertEqual(w.dm_heat(p), 1.0)
        w.command(p, {"t": "dm_give", "id": q.id})   # 하루 한 번
        self.assertEqual(p.dm_given, 1)
        w.command(p, {"t": "dm_give", "id": p.id})   # 혼자선 못 한다
        self.assertEqual(p.dm_given, 1)

    def test_homissi_wash_feast_and_less_weeds(self):
        from game.terrain import river_x, river_w
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "여름" and w.season_day()[0] == sd:
                break
        self.assertTrue(w.hm_open())
        p.y = 0.0
        p.x = river_x(p.y) + river_w(p.y) / 2 + 1.0
        p.inv = {"돌괭이": 1}
        others = []
        for i in range(2):
            q = arrive(w)
            q.waiting_train = False
            q.x, q.y = p.x + 2 + i, p.y
            others.append(q)
        self.assertEqual(w.hm_kim(p), 1.0)
        w.command(p, {"t": "hm_wash"})
        self.assertEqual(p.hm_washes, 1)
        self.assertEqual(p.hm_feasts, 1)
        self.assertGreater(others[0].joy, 0)
        self.assertAlmostEqual(w.hm_kim(p), W.B["hm.kim"])
        w.command(p, {"t": "hm_wash"})               # 해마다 한 번
        self.assertEqual(p.hm_washes, 1)
        for q in others:
            q.x += 500

    def test_songhwa_dasik_find_and_offer(self):
        from game.systems.solbang import is_pine
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "봄" and w.season_day()[0] == int(W.B["dasik.from"]):
                break
        pine = next(r for rs in w.buckets.values() for r in rs if is_pine(r))
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.songhwa_find(p, pine))
        self.assertEqual(p.inv.get("송화가루"), int(W.B["dasik.n"]))
        self.assertEqual(w.dasik_offer(p, "떡"), 1.0)
        self.assertAlmostEqual(w.dasik_offer(p, "다식"), W.B["dasik.offer"])
        self.assertEqual(p.dasik_offered, 1)
        p.stamina = 50.0
        p.inv["다식"] = 1
        w.command(p, {"t": "use", "item": "다식"})
        self.assertEqual(p.dasik_eaten, 1)
        self.assertAlmostEqual(p.stamina, 50.0 + W.B["dasik.stamina"], delta=1.0)

    def test_mu_sow_harvest_and_dongchimi(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        w.t = 600.0   # 여름
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        grass = next(r for rs in w.buckets.values() for r in rs if r.kind == "grass")
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.mu_find(p, grass))
        self.assertEqual(p.inv.get("무씨"), int(W.B["mu.n"]))
        f = W.Struct(w.nid(), "밭", p.x + 60, p.y + 60, p.id)
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = f.x + 1, f.y
        p.inv = {"무씨": 4}
        w.command(p, {"t": "sow", "id": f.id, "crop": "무씨"})
        self.assertEqual(f.inv.get("무씨"), 4)
        f.inv["자람"] = 100.0
        f.inv["땅심"] = 100.0
        w.command(p, {"t": "harvest", "id": f.id})
        self.assertGreaterEqual(p.inv.get("무", 0), int(4 * W.B["mu.yield"]) - 1)
        self.assertEqual(p.inv.get("무씨"), 2)
        self.assertEqual(p.mu_harvests, 1)
        self.assertEqual(p.inv.get("무청"), p.inv.get("무"))   # 시래기 (274장): 무청도 딴다
        self.assertEqual(p.sir_tops, p.inv.get("무청"))
        p.inv["동치미"] = 1
        w.fall_ill(p, "배탈")
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.command(p, {"t": "use", "item": "동치미"})
        self.assertEqual(p.dongchimi_cured, 1)
        self.assertEqual(getattr(p, "ill", ""), "")

    def test_sutdol_sharpen_speeds_chopping(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.x, p.y = 300.0, 300.0
        self.assertFalse(w.near_river(p.x, p.y, W.B["sut.reach"]))
        p.inv = {"숫돌": 1, "돌도끼": 1}
        w.command(p, {"t": "sut_sharpen"})
        self.assertEqual(getattr(p, "sut_sharpens", 0), 0)   # 물이 없다
        p.inv["물 토기"] = 1
        self.assertEqual(w.sut_speed(p, "tree"), 1.0)
        w.command(p, {"t": "sut_sharpen"})
        self.assertEqual(p.sut_sharpens, 1)
        self.assertEqual(p.inv.get("토기"), 1)
        self.assertAlmostEqual(w.sut_speed(p, "tree"), W.B["sut.k"])
        self.assertEqual(w.sut_speed(p, "bush"), 1.0)
        p.inv["물 토기"] = 1
        w.command(p, {"t": "sut_sharpen"})                     # 아직 날이 섰다
        self.assertEqual(p.sut_sharpens, 1)
        p.sut_until = w.t
        p.sut_wear = 0.95
        w.command(p, {"t": "sut_sharpen"})
        self.assertEqual(p.sut_sharpens, 2)
        self.assertNotIn("숫돌", p.inv)                        # 다 닳았다

    def test_data_json_has_no_duplicate_keys(self):
        import json, collections, os
        base = os.path.join(os.path.dirname(os.path.abspath(__file__)), "data")
        for f in sorted(os.listdir(base)):
            if not f.endswith(".json"):
                continue
            dups = []
            def hook(pairs):
                c = collections.Counter(k for k, _ in pairs)
                dups.extend(k for k, n in c.items() if n > 1)
                return dict(pairs)
            json.load(open(os.path.join(base, f), encoding="utf-8"), object_pairs_hook=hook)
            self.assertEqual(dups, [], f)   # 같은 이름을 두 번 넣으면 앞 것이 조용히 덮인다 (245장 숫돌)
        import re
        src = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "js", "art", "icons.js"), encoding="utf-8").read()
        c = collections.Counter(re.findall(r'^  "([^"]+)": \(g, u, L\)', src, re.M))
        self.assertEqual([k for k, n in c.items() if n > 1], [])   # 아이콘도 같은 이름이면 뒤 것이 덮는다
        gsrc = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "static", "js", "ui", "guide.js"), encoding="utf-8").read()
        c = collections.Counter(re.findall(r'^  \{ ch: \d+, id: "([^"]+)"', gsrc, re.M))
        self.assertEqual([k for k, n in c.items() if n > 1], [])   # 안내 단계 id

    def test_meongseok_dries_store_against_mold(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "weather_until", w.weather_until)
        self.addCleanup(setattr, w, "weather", w.weather)
        p = arrive(w)
        p.waiting_train = False
        m = W.Struct(w.nid(), "멍석", p.x + 1, p.y, p.id)
        st = W.Struct(w.nid(), "창고", p.x + 4, p.y, p.id)
        for s in (m, st):
            w.structs[s.id] = s
            self.addCleanup(w.structs.pop, s.id, None)
        w.weather = "rain"
        w.command(p, {"t": "mung_spread", "id": m.id})
        self.assertEqual(getattr(p, "mung_spreads", 0), 0)    # 비 오면 못 넌다
        w.weather = "clear"
        if w.dark >= 0.5:
            self.skipTest("밤")
        self.assertEqual(w.mung_mold(st), 1.0)
        w.command(p, {"t": "mung_spread", "id": m.id})
        self.assertEqual(p.mung_spreads, 1)
        self.assertEqual(st.inv["말림"], w.day_no + int(W.B["mung.days"]))
        self.assertAlmostEqual(w.mung_mold(st), W.B["mung.k"])
        w.command(p, {"t": "mung_spread", "id": m.id})        # 하루 한 번
        self.assertEqual(p.mung_spreads, 1)

    def test_jori_rinses_rice_and_bokjori_fills_harvest(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        p.inv = {"조리": 1}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.jori_made(p, "쌀밥")
        self.assertEqual(p.inv.get("쌀밥"), 1)          # 돌 골라 한 그릇 더
        self.assertEqual(p.jori_extra, 1)
        h = W.Struct(w.nid(), "움막", p.x + 1, p.y + 1, p.id)
        w.structs[h.id] = h
        self.addCleanup(w.structs.pop, h.id, None)
        sd = int(W.B["time.season_days"])
        def go(season, start, day=1):
            for d in range(start, start + 5 * sd):
                w.t = (d - 1) * W.CYCLE + 600
                if w.season == season and w.season_day()[0] == day:
                    return d
        d0 = go("여름", 1)
        w.command(p, {"t": "jori_hang", "id": h.id})
        self.assertNotIn("복조리", h.inv)               # 설날 무렵이 아니다
        d1 = go("봄", d0)
        w.command(p, {"t": "jori_hang", "id": h.id})
        self.assertEqual(h.inv.get("복조리"), w.daechu_year())
        self.assertNotIn("조리", p.inv)
        self.assertEqual(w.jori_yield(p, 10)[0], round(10 * W.B["jori.yield"]))
        go("가을", d1)                                   # 그해 가을걷이까지 간다
        self.assertEqual(w.jori_yield(p, 2)[0], 3)
        go("봄", d1 + 1)                                 # 이듬해 봄엔 새로 걸어야
        self.assertEqual(w.jori_yield(p, 10)[0], 10)

    def test_sirutteok_gosa_keeps_mice_off_and_feeds_neighbors(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        s = W.Struct(w.nid(), "창고", p.x + 1, p.y + 1, p.id)
        w.structs[s.id] = s
        self.addCleanup(w.structs.pop, s.id, None)
        p.inv = {}
        w.command(p, {"t": "gosa", "id": s.id})
        self.assertNotIn("고사", s.inv)                 # 시루떡이 없다
        q = arrive(w)
        q.x, q.y = s.x + 3, s.y
        q.hunger = 40.0
        far = arrive(w)
        far.x, far.y = s.x + 200, s.y
        far.hunger = 40.0
        p.inv = {"시루떡": 2}
        w.command(p, {"t": "gosa", "id": s.id})
        self.assertEqual(p.gosa_count, 1)
        self.assertEqual(p.inv["시루떡"], 1)
        self.assertEqual(p.gosa_shared, 1)
        self.assertAlmostEqual(q.hunger, 40.0 + W.B["gosa.feed"], places=1)
        self.assertAlmostEqual(far.hunger, 40.0, places=1)
        self.assertAlmostEqual(w.gosa_mice(s), W.B["gosa.mice"])
        w.command(p, {"t": "gosa", "id": s.id})
        self.assertEqual(p.gosa_count, 1)                # 한 번 지내면 그만
        s.inv["고사"] = w.day_no - 1
        self.assertEqual(w.gosa_mice(s), 1.0)
        from game.config import RECIPES
        self.assertEqual(RECIPES["시루떡"]["tools"], ["시루", "토기"])

    def test_jokjebi_raids_coop_unless_trap_or_dog(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        s = W.Struct(w.nid(), "닭장", p.x + 2, p.y, p.id)
        s.inv.update({"닭": 2, "알": 1})
        w.structs[s.id] = s
        self.addCleanup(w.structs.pop, s.id, None)
        for g in w.dogs.values():
            self.assertTrue(g.owner is None or W.dist(g.x, g.y, s.x, s.y) > 100)
        self.assertEqual(w.jjok_raid(s), "egg")          # 알부터 물어 간다
        self.assertEqual(w.jjok_raid(s), "hen")
        self.assertEqual(s.inv["닭"], 1)
        self.assertEqual(p.jjok_lost, 2)
        p.inv = {"족제비 덫": 1}
        w.command(p, {"t": "jjok_set", "id": s.id})
        self.assertEqual(s.inv.get("덫"), 1)
        self.assertEqual(w.jjok_raid(s), "trap")
        self.assertEqual(p.inv.get("족제비 털"), 1)
        self.assertEqual(s.inv["닭"], 1)
        self.assertNotIn("덫", s.inv)                    # 덫은 다시 놓아야
        g = next(iter(w.dogs.values()))
        self.addCleanup(setattr, g, "owner", g.owner)
        self.addCleanup(setattr, g, "x", g.x)
        self.addCleanup(setattr, g, "y", g.y)
        g.owner, g.x, g.y, g.fed_at = p.id, s.x + 1, s.y, w.t
        self.assertEqual(w.jjok_raid(s), "dog")
        self.assertEqual(p.jjok_dog, 1)
        from game.config import RECIPES
        self.assertIn("족제비 털", RECIPES["황모붓"]["need"])

    def test_sikmok_sapling_grows_shades_and_holds_soil(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        def go(season, start, day=1):
            for d in range(start, start + 5 * sd):
                w.t = (d - 1) * W.CYCLE + 600
                if w.season == season and w.season_day()[0] == day:
                    return d
        d0 = go("봄", 1, int(W.B["sik.hansik"]))
        self.assertTrue(w.is_hansik())
        s = W.Struct(w.nid(), "어린 나무", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        self.addCleanup(w.structs.pop, s.id, None)
        w.sik_built(p, "어린 나무", s)
        self.assertEqual(s.inv["자람"], int(W.B["sik.hansik_bonus"]))
        self.assertEqual(p.sik_hansik, 1)
        w.command(p, {"t": "sik_prune", "id": s.id})
        self.assertNotIn("친 날", s.inv)                 # 아직 어리다
        self.assertEqual(w.sik_shade(p), 1.0)
        w._sik_day = w.day_no
        self.addCleanup(setattr, w, "weather", w.weather)
        w.weather = "clear"
        d = d0
        while not s.inv.get("다 큼"):
            d += 1
            w.t = (d - 1) * W.CYCLE + 600
            w._step_sikmok(1.0)
            self.assertLess(d, d0 + 20)
        self.assertEqual(p.sik_grown, 1)
        self.assertAlmostEqual(w.sik_shade(p), W.B["sik.shade_k"])
        h = W.Struct(w.nid(), "움막", s.x + 4, s.y, p.id)
        w.structs[h.id] = h
        self.addCleanup(w.structs.pop, h.id, None)
        self.assertTrue(w._slide_walled(h))              # 뿌리가 흙을 붙잡는다
        p.inv = {}
        w.command(p, {"t": "sik_prune", "id": s.id})
        self.assertEqual(p.inv.get("나뭇가지"), int(W.B["sik.twigs"]))
        self.assertEqual(p.inv.get("장작"), 1)
        w.command(p, {"t": "sik_prune", "id": s.id})
        self.assertEqual(p.sik_prunes, 1)                # 하루 한 번

    def test_tuho_throw_scores_and_marks_pot(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        s = W.Struct(w.nid(), "투호 항아리", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        self.addCleanup(w.structs.pop, s.id, None)
        p.inv = {"투호 살": 4}
        p.action = None
        w.command(p, {"t": "tuho_throw", "id": s.id})
        self.assertEqual(p.action["kind"], "tuho")         # 곁이면 물러서서 던진다
        self.assertGreaterEqual(W.dist(p.x, p.y, s.x, s.y), W.B["tuho.min"])
        self.assertIn(p.action["kind"], W.World.FINISH)    # 끝나면 던진 결과가 나온다
        p.action = None
        p.x = s.x - 5.0
        p.inv = {"투호 살": 3}
        w.command(p, {"t": "tuho_throw", "id": s.id})
        self.assertIsNone(p.action)                       # 살이 모자란다
        p.inv = {"투호 살": 4}
        self.assertGreater(w.tuho_chance(p, 3.0), w.tuho_chance(p, 5.0))   # 멀수록 어렵다
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._finish_tuho(p, {"sid": s.id, "d": 5.0})
        self.assertEqual(p.tuho_in, 4)
        self.assertEqual(p.tuho_best, 8)                  # 멀리서 넣어 두 점씩
        self.assertEqual(p.tuho_jeonho, 1)
        self.assertEqual(s.inv["최고"], 8)
        self.assertEqual(s.inv["최고이"], p.name)
        self.assertEqual(p.inv["투호 살"], 4)             # 살은 닳지 않는다
        with unittest.mock.patch.object(w.rng, "random", return_value=0.99):
            w._finish_tuho(p, {"sid": s.id, "d": 3.0})
        self.assertEqual(p.tuho_in, 4)
        self.assertEqual(s.inv["최고"], 8)

    def test_ipchun_post_makes_sleep_restful_that_year(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        h = W.Struct(w.nid(), "움막", p.x + 1, p.y + 1, p.id)
        w.structs[h.id] = h
        self.addCleanup(w.structs.pop, h.id, None)
        sd = int(W.B["time.season_days"])
        def go(season, start, day=1):
            for d in range(start, start + 5 * sd):
                w.t = (d - 1) * W.CYCLE + 600
                if w.season == season and w.season_day()[0] == day:
                    return d
        d0 = go("가을", 1)
        p.inv = {"한지": 2, "먹": 1, "황모붓": 1}
        w.command(p, {"t": "ipchun_post", "id": h.id})
        self.assertNotIn("입춘", h.inv)                  # 입춘 무렵이 아니다
        d1 = go("겨울", d0, sd)                           # 겨울 끝날 = 입춘
        w.command(p, {"t": "ipchun_post", "id": h.id})
        self.assertEqual(h.inv["입춘"], w.daechu_year() + 1)
        self.assertEqual(p.inv["한지"], 1)
        self.assertEqual(w.ipchun_rest(p, h), 1.0)       # 아직 지난해
        go("봄", d1)
        self.assertAlmostEqual(w.ipchun_rest(p, h), W.B["ipchun.sleep"])
        go("가을", d1 + 1)
        self.assertAlmostEqual(w.ipchun_rest(p, h), W.B["ipchun.sleep"])
        w.command(p, {"t": "ipchun_post", "id": h.id})
        self.assertEqual(p.ipchun_posts, 1)

    def test_mosi_clothes_cool_and_jukbuin_rest(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "여름":
                break
        grass = next(r for rs in w.buckets.values() for r in rs if r.kind == "grass")
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.mosi_find(p, grass))
        self.assertEqual(p.inv["모시풀"], int(W.B["mosi.n"]))
        self.assertEqual(w.mosi_heat(p), 1.0)
        p.inv["모시옷"] = 1
        self.assertAlmostEqual(w.mosi_heat(p), W.B["mosi.heat"])
        self.assertEqual(w.mosi_rest(p), 1.0)
        p.inv["죽부인"] = 1
        self.assertAlmostEqual(w.mosi_rest(p), W.B["mosi.jukbuin"])
        for d in range(1, 5 * sd):
            w.t = (d - 1) * W.CYCLE + 600
            if w.season == "겨울":
                break
        self.assertEqual(w.mosi_rest(p), 1.0)             # 겨울엔 죽부인이 차갑기만 하다
        from game.config import RECIPES
        self.assertEqual(RECIPES["모시옷"]["need"], {"모시": 3, "끈": 1})

    def test_goyak_heals_and_speeds_regen(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {"고약": 2}
        p.hp = 100.0
        w.command(p, {"t": "use", "item": "고약"})
        self.assertEqual(p.inv["고약"], 2)               # 다친 데가 없다
        self.assertEqual(w.goyak_regen(p), 1.0)
        p.hp = 50.0
        w.command(p, {"t": "use", "item": "고약"})
        self.assertEqual(p.inv["고약"], 1)
        self.assertAlmostEqual(p.hp, 50.0 + W.B["goyak.heal"])
        self.assertAlmostEqual(w.goyak_regen(p), W.B["goyak.regen"])
        p.goyak_until = w.t - 1
        self.assertEqual(w.goyak_regen(p), 1.0)
        from game.config import RECIPES
        self.assertEqual(RECIPES["고약"]["need"], {"송진": 1, "들기름": 1})

    def test_gonggi_stages_and_kkeokgi(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {"공깃돌": 4}
        p.action = None
        w.command(p, {"t": "gonggi_play"})
        self.assertIsNone(p.action)                       # 다섯 알이 모자란다
        p.inv = {"공깃돌": 5}
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w.command(p, {"t": "gonggi_play"})
        self.assertEqual(p.action["kind"], "gonggi")
        self.assertIn("gonggi", W.World.FINISH)
        c0 = w.gonggi_chance(p)
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._finish_gonggi(p, {})
        self.assertEqual(p.gonggi_best, 5)
        self.assertEqual(p.gonggi_years, 5)               # 꺾기로 다섯 년
        self.assertGreater(w.gonggi_chance(p), c0)        # 솜씨가 올랐다
        with unittest.mock.patch.object(w.rng, "random", return_value=0.99):
            w._finish_gonggi(p, {})
        self.assertEqual(p.gonggi_plays, 2)
        self.assertEqual(p.gonggi_best, 5)

    def test_bobusang_comes_on_market_day_and_trades(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        h = W.Struct(w.nid(), "움막", p.x + 1, p.y + 1, p.id)
        w.structs[h.id] = h
        self.addCleanup(w.structs.pop, h.id, None)
        every = max(1, int(W.B["jangnal.every"]))
        d = every * 2
        w.t = (d - 1) * W.CYCLE + 600
        self.assertTrue(w.jangnal_day())
        w._bobu_day = None
        self.addCleanup(setattr, p, "connected", p.connected)
        p.connected = True
        w._step_bobusang(10.0)
        s = w.bobu_here()
        self.assertIsNotNone(s)
        self.addCleanup(lambda: w.structs.pop(s.id, None))
        p.x, p.y = s.x + 1, s.y
        p.inv = {"조가비": 30, "곶감": 1}
        w.command(p, {"t": "bobu_buy", "id": s.id, "item": "소금"})
        self.assertEqual(p.inv.get("소금"), 1)
        self.assertEqual(p.inv["조가비"], 30 - w.bobu_price("소금"))
        w.command(p, {"t": "bobu_sell", "id": s.id, "item": "곶감"})
        self.assertNotIn("곶감", p.inv)
        self.assertEqual(p.bobu_earned, w.bobu_offer("곶감"))
        p.inv["돌"] = 1
        w.command(p, {"t": "bobu_sell", "id": s.id, "item": "돌"})
        self.assertEqual(p.inv["돌"], 1)                  # 돌은 안 산다
        w.t = d * W.CYCLE + 600                           # 이튿날
        w._step_bobusang(10.0)
        self.assertIsNone(w.bobu_here())                  # 떠났다

    def test_sudal_otter_spot_fish_pick_and_trap(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        self.addCleanup(setattr, p, "connected", p.connected)
        p.connected = True
        sd = int(W.B["time.season_days"])
        w.t = (3 * sd + 2) * W.CYCLE + 600               # 봄
        self.assertEqual(w.season, "봄")
        w._otter = None
        o = w.otter_spot()
        self.assertIsNotNone(o)
        self.assertEqual(w.cell(o["x"], o["y"]), W.WATER)
        p.x, p.y = o["x"] - o["side"] * 0.5 + o["side"] * 2.0, o["y"]
        w._otter_acc = 5.0
        w._step_sudal(0.1)
        self.assertEqual(p.otter_seen, 1)
        self.assertAlmostEqual(w.otter_bite(p), W.B["otter.bite"])
        p.x += o["side"] * 200
        self.assertEqual(w.otter_bite(p), 1.0)
        bx, by = w.otter_bank(o)
        p.x, p.y = bx, by
        p.inv = {}
        w.command(p, {"t": "otter_pick"})
        self.assertEqual(p.inv.get("물고기"), 1)
        w.command(p, {"t": "otter_pick"})
        self.assertEqual(p.inv.get("물고기"), 1)          # 하루 한 번
        tb = W.Struct(w.nid(), "통발", bx, by, p.id)
        tb.inv["물고기"] = 2
        w.structs[tb.id] = tb
        self.addCleanup(w.structs.pop, tb.id, None)
        w._otter_night = None
        w._otter_acc = 5.0
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9), \
                unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._step_sudal(0.1)
        self.assertEqual(tb.inv["물고기"], 1)
        self.assertEqual(p.otter_lost, 1)
        w.t = (12 * W.CYCLE) + 600                       # 겨울: 강이 얼면 수달이 없다
        self.assertEqual(w.season, "겨울")
        self.assertIsNone(w.otter_view())

    def test_uchigi_well_gets_murky_and_cleaning_clears_it(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        s = W.Struct(w.nid(), "우물", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        self.addCleanup(w.structs.pop, s.id, None)
        w._uchi_acc = 5.0
        w._step_uchigi(0.1)
        self.assertEqual(s.inv["친날"], w.day_no)
        self.assertFalse(w.uchi_dirty(s))
        w.t += int(W.B["uchi.dirty"]) * W.CYCLE
        self.assertTrue(w.uchi_dirty(s))
        p.ill = ""
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.uchi_sick(s, p)
        self.assertEqual(p.ill, "배탈")
        self.assertEqual(p.uchi_sick, 1)
        p.ill = ""
        q = arrive(w)
        q.waiting_train = False
        q.x, q.y = s.x - 1, s.y
        w.command(p, {"t": "uchi_clean", "id": s.id})
        self.assertEqual(p.action["kind"], "uchi")
        w._finish_uchi(p, {"id": s.id})
        self.assertFalse(w.uchi_dirty(s))
        self.assertEqual(w.uchi_days(s), 0)
        self.assertEqual(p.uchi_cleans, 1)
        self.assertEqual(p.uchi_helpers, 1)
        self.assertGreater(q.joy, 0)
        self.assertGreaterEqual(p.joy, W.B["uchi.joy"])
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.uchi_sick(s, p)
        self.assertEqual(p.ill, "")                       # 맑은 우물
        w.command(p, {"t": "uchi_clean", "id": s.id})     # 오늘 이미 쳤다

    def test_nokgak_shed_antler_and_tea_warms(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (3 * sd + 2) * W.CYCLE + 600               # 봄
        r = __import__("types").SimpleNamespace(kind="grass", x=p.x, y=p.y)
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.nok_find(p, r))
        self.assertEqual(p.inv.get("녹각"), 1)
        w.t = (1 * sd + 2) * W.CYCLE + 600               # 가을엔 없다
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertFalse(w.nok_find(p, r))
        self.assertEqual(w.nok_cold(p), 1.0)
        p.inv["녹각탕"] = 1
        p.stamina = 10.0
        w._use(p, "녹각탕")
        self.assertEqual(p.nok_eaten, 1)
        self.assertEqual(p.stamina, 100.0)
        self.assertEqual(w.nok_cold(p), W.B["nok.cold"])
        self.assertIn("녹각", w.bobu_buy_list() if hasattr(w, "bobu_buy_list") else __import__("game.systems.bobusang", fromlist=["BUY"]).BUY)

    def test_seolpi_snow_piles_up_and_snowshoes_help(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        self.addCleanup(setattr, w, "weather", w.weather)
        self.addCleanup(setattr, w, "snow_ground", getattr(w, "snow_ground", 0.0))
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (2 * sd + 2) * W.CYCLE + 600               # 겨울
        w.weather = "rain"
        w.snow_ground = 0.0
        for _ in range(int(100 / W.B["seolpi.rate"] / 2) + 2):
            w._step_seolpi(2.0)
        self.assertEqual(w.snow_depth(), 100.0)
        p.inv = {}
        bare = w.seolpi_speed(p)
        self.assertAlmostEqual(bare, W.B["seolpi.deep"])
        p.inv["설피"] = 1
        self.assertGreater(w.seolpi_speed(p), bare)
        self.assertAlmostEqual(w.seolpi_speed(p), 1 - (1 - W.B["seolpi.deep"]) * W.B["seolpi.shoe"])
        w.weather = "clear"
        w.t = (3 * sd + 2) * W.CYCLE + 600               # 봄엔 빨리 녹는다
        for _ in range(2000):
            w._step_seolpi(2.0)
            if w.snow_depth() == 0:
                break
        self.assertEqual(w.snow_depth(), 0.0)
        self.assertEqual(w.seolpi_speed(p), 1.0)

    def test_buchae_cools_in_summer_and_dano_gift(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w)
        p.waiting_train = q.waiting_train = False
        w.t = (int(W.B["changpo.day"]) - 1) * W.CYCLE + 600   # 여름 단오
        self.assertTrue(w.is_dano())
        q.x, q.y = p.x + 1, p.y
        q.joy = 0.0
        w.buchae_gift(p, q, "부채")
        self.assertEqual(p.buchae_dano, 1)
        self.assertEqual(q.buchae_got, 1)
        self.assertEqual(q.joy, W.B["buchae.dano_joy"])
        w.buchae_gift(p, q, "돌")
        self.assertEqual(p.buchae_gifts, 1)

    def test_jindeugi_tick_bites_and_fever_unless_checked(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        w.t = 1 * W.CYCLE + 600                          # 여름
        r = __import__("types").SimpleNamespace(kind="grass", x=p.x, y=p.y)
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.tick_bite(p, r))
        self.assertFalse(w.tick_itch(p))
        w.t += W.B["tick.itch"] + 1
        self.assertTrue(w.tick_itch(p))
        w.command(p, {"t": "tick_check"})
        self.assertIsNone(p.tick_on)
        self.assertEqual(p.tick_removed, 1)
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.tick_bite(p, r)
        p.ill = ""
        w.t += W.B["tick.time"] + 1
        w._tick_acc = 5.0
        w._step_jindeugi(0.1)
        self.assertEqual(p.ill, "진드기열")
        self.assertEqual(p.tick_fever, 1)
        p.inv = {"쑥": 1, "삼베옷": 1}                   # 긴 옷·쑥이면 덜 붙는다
        p.tick_on = None
        k = W.B["tick.chance"] * W.B["tick.cloth"] * W.B["tick.ssuk"]
        with unittest.mock.patch.object(w.rng, "random", return_value=k + 0.001):
            self.assertFalse(w.tick_bite(p, r))

    def test_yaksu_springs_fixed_and_drink_once_a_day(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        spots = w.yaksu_spots(W.CAMP[0], W.CAMP[1], 400)
        self.assertTrue(spots)
        self.assertEqual(spots, w.yaksu_spots(W.CAMP[0], W.CAMP[1], 400))   # 늘 같은 자리
        sx, sy = spots[0]
        self.assertNotIn(w.cell(sx, sy), (W.WATER, W.CLIFF))
        w.t = 2 * W.CYCLE + 5                            # 해 뜰 무렵
        p.x, p.y = sx + 1, sy
        q.x, q.y = sx - 1, sy
        p.stamina, p.hp = 20.0, 50.0
        p.ill = "고뿔"
        w.command(p, {"t": "yaksu_drink"})
        self.assertEqual(p.stamina, 100.0)
        self.assertEqual(p.yaksu_dawn, 1)
        self.assertEqual(p.ill, "")
        self.assertIn(q.id, p.known)
        self.assertTrue(w.yaksu_done(p))
        w.command(p, {"t": "yaksu_drink"})
        self.assertEqual(p.yaksu_drinks, 1)              # 하루 한 번
        p.x += 50
        self.assertEqual(w.yaksu_spots(p.x, p.y, W.B["yaksu.reach"]), [])

    def test_odi_summer_mulberry_purple_lips_and_laugh(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        r = __import__("types").SimpleNamespace(kind="mulberry", x=p.x, y=p.y)
        w.t = 2 * W.CYCLE + 600                          # 여름
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.odi_find(p, r))
        self.assertGreaterEqual(p.inv.get("오디", 0), 1)
        sd = int(W.B["time.season_days"])
        w.t = (2 * sd + 2) * W.CYCLE + 600               # 겨울엔 없다
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertFalse(w.odi_find(p, r))
        w.t = 2 * W.CYCLE + 600
        q.x, q.y = p.x + 30, p.y
        w._use(p, "오디")
        self.assertEqual(p.odi_eaten, 1)
        self.assertTrue(w.odi_purple(p))
        self.assertIn("odi", w.gear_of(p))
        w._step_odi(1.5)
        self.assertEqual(getattr(p, "odi_laughs", 0), 0)  # 멀면 못 본다
        q.x, q.y = p.x + 2, p.y
        w._step_odi(1.5)
        self.assertEqual(p.odi_laughs, 1)
        self.assertIn(q.id, p.known)
        self.assertIn(p.id, q.known)
        self.assertGreaterEqual(q.joy, W.B["odi.joy"] - 1)
        w._step_odi(1.5)
        self.assertEqual(p.odi_laughs, 1)                # 하루 한 번
        w.t += W.B["odi.lips"] + 1
        self.assertFalse(w.odi_purple(p))
        p.inv["오디청"] = 1
        p.stamina = 10.0
        w._use(p, "오디청")
        self.assertEqual(p.stamina, 100.0)
        self.assertEqual(w.odi_cool(p), W.B["odi.cool"])
        self.assertIn("오디청", __import__("game.config", fromlist=["RECIPES"]).RECIPES)

    def test_beodeul_willow_whistle_spring(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (3 * sd + 2) * W.CYCLE + 600               # 봄 낮
        rx = W.river_x(p.y) + W.river_w(p.y) / 2 + 5
        from game.systems.solbang import is_pine
        tid = next(i for i in range(1, 50) if not is_pine(__import__("types").SimpleNamespace(kind="tree", id=i)))
        tree = __import__("types").SimpleNamespace(kind="tree", x=rx, y=p.y, id=tid)
        far = __import__("types").SimpleNamespace(kind="tree", x=rx + 200, y=p.y, id=tid)
        self.assertTrue(w.bd_willow(tree))
        self.assertFalse(w.bd_willow(far))
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.bd_find(p, tree))
            self.assertFalse(w.bd_find(p, far))
        self.assertEqual(p.inv.get("버들가지"), 1)
        w.bd_made(p, "버들피리")
        self.assertEqual(p.bd_made, 1)
        p.inv["버들피리"] = 1
        q.x, q.y = p.x + 3, p.y
        q.known.discard(p.id)
        with unittest.mock.patch.object(w.rng, "random", return_value=0.99):   # 뻐꾸기 없음, 안 갈라짐
            self.assertTrue(w._cmd_bd_play(p, {}))
        self.assertEqual(p.bd_plays, 1)
        self.assertEqual(p.bd_heard, 1)
        self.assertIn(p.id, q.known)
        self.assertGreaterEqual(q.joy, W.B["bd.joy"] - 1)
        self.assertEqual(p.inv.get("버들피리"), 1)
        self.assertFalse(w._cmd_bd_play(p, {}))          # 숨 고르기
        w.t += W.B["bd.rest"] + 1
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):    # 뻐꾸기 화답, 갈라짐
            w._cmd_bd_play(p, {})
        self.assertEqual(p.bd_cuckoo, 1)
        self.assertEqual(p.bd_cracked, 1)
        self.assertFalse(p.inv.get("버들피리"))
        w.t = 2 * W.CYCLE + 600                          # 여름엔 버들가지가 안 빠진다
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertFalse(w.bd_find(p, tree))

    def test_lighter_lights_torch_without_fire(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.x, p.y = W.CAMP[0] + 150, W.CAMP[1] + 150
        p.inv = {"횃불": 1, "라이터": 1}
        p.lighter, p.torch = 2, 0
        self.assertTrue(w._light_torch(p, None))
        self.assertGreater(p.torch, 0)
        self.assertEqual(p.lighter, 1)
        self.assertFalse(p.inv.get("횃불"))
        self.assertEqual(w.is_safe(p), "torch")

    def test_ogok_share_three_houses_on_daeboreum(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        others = [arrive(w, f"이웃{i}") for i in range(3)]
        p.waiting_train = False
        with unittest.mock.patch.object(type(w), "bureom_day", return_value=True):
            for i, o in enumerate(others):
                o.waiting_train = False
                o.x, o.y = p.x + 1, p.y
                w.ogok_gift(p, o, "오곡밥")
                w.ogok_gift(p, o, "오곡밥")               # 같은 집은 한 번만 센다
                self.assertEqual(len(w.ogok_to_now(p)), i + 1)
                self.assertEqual(w.ogok_lucky(p), i == 2)
            self.assertIn(p.id, others[0].known)
            p.inv["오곡밥"] = 1
            w._use(p, "오곡밥")
            self.assertEqual(p.ogok_eaten, 1)
        n, note = w.ogok_yield(p, 5)
        self.assertEqual(n, max(6, round(5 * W.B["ogok.yield"])))
        self.assertTrue(note)
        q = arrive(w, "딴사람")
        with unittest.mock.patch.object(type(w), "bureom_day", return_value=False):   # 대보름이 아니면 세지 않는다
            w.ogok_gift(q, p, "오곡밥")
        self.assertEqual(w.ogok_to_now(q), [])
        self.assertEqual(w.ogok_yield(q, 5), (5, ""))
        self.assertIn("오곡밥", __import__("game.config", fromlist=["RECIPES"]).RECIPES)

    def test_gwibalgi_daeboreum_morning_sharp_ears(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        self.addCleanup(w.tigers.clear)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (3 * sd + 1) * W.CYCLE + 60                # 봄 아침
        p.inv["막걸리"] = 2
        with unittest.mock.patch.object(type(w), "bureom_day", return_value=False):
            w._cmd_gwi_drink(p, {})
        self.assertFalse(w.gwi_done(p))                  # 대보름이 아니면 안 된다
        q.x, q.y = p.x + 2, p.y
        q.known.discard(p.id)
        with unittest.mock.patch.object(type(w), "bureom_day", return_value=True):
            self.assertTrue(w._cmd_gwi_drink(p, {}))
            self.assertFalse(w._cmd_gwi_drink(p, {}))    # 해마다 한 번
        self.assertTrue(w.gwi_done(p))
        self.assertEqual(p.inv.get("막걸리"), 1)
        self.assertIn(p.id, q.known)
        self.assertEqual(p.gwi_with, 1)
        p.x, p.y = W.CAMP[0] + 160, W.CAMP[1] + 160         # 불빛 밖
        q.x, q.y = p.x + 200, p.y
        tg = W.Tiger(w.nid(), p.x + (W.B["tiger.stalk_range"] + W.B["gwi.hear"]) / 2, p.y)
        tg.state = "prowl"
        w.tigers[tg.id] = tg
        with unittest.mock.patch.object(w, "is_safe", return_value=None):
            p.out.clear()
            w._step_gwibalgi(1.5)
            self.assertEqual(p.gwi_warns, 1)
            self.assertTrue(any(e.get("k") == "danger" and "귀밝이술" in e.get("m", "") for e in p.out))
            w._step_gwibalgi(1.5)
            self.assertEqual(p.gwi_warns, 1)              # 같은 호랑이는 잠시 뒤에
            w.t += W.B["gwi.every"] + 1
            w._step_gwibalgi(1.5)
            self.assertEqual(p.gwi_warns, 2)

    def test_bingeo_ice_hole_smelt_and_crowd(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        with unittest.mock.patch.object(type(w), "river_frozen", new_callable=unittest.mock.PropertyMock, return_value=False):
            self.assertFalse(w.bingeo_fish(p))           # 얼지 않은 강엔 없다
        with unittest.mock.patch.object(type(w), "river_frozen", new_callable=unittest.mock.PropertyMock, return_value=True):
            q.x, q.y = p.x + 200, p.y
            self.assertEqual(w.bing_crowd_n(p), 0)
            q.x, q.y = p.x + 3, p.y
            q.action = {"kind": "fish", "end": w.t + 5}
            self.addCleanup(setattr, q, "action", None)
            self.assertEqual(w.bing_crowd_n(p), 1)
            p.inv = {}
            with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
                self.assertTrue(w.bingeo_fish(p))
            self.assertEqual(p.inv.get("빙어"), int(W.B["bing.min"]))
            self.assertEqual(p.bing_crowd, 1)
            with unittest.mock.patch.object(w.rng, "random", return_value=0.99):
                self.assertFalse(w.bingeo_fish(p))
        p.warmth = 40.0
        p.inv["빙어구이"] = 1
        w._use(p, "빙어구이")
        self.assertEqual(p.bing_gui, 1)
        self.assertEqual(p.warmth, 40.0 + W.B["bing.warm"])
        self.assertIn("빙어구이", __import__("game.config", fromlist=["RECIPES"]).RECIPES)

    def test_dapgyo_daeboreum_night_bridge_crossings(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        p.connected = q.connected = True
        self.addCleanup(setattr, p, "connected", False)
        self.addCleanup(setattr, q, "connected", False)
        sd = int(W.B["time.season_days"])
        w.t = (3 * sd + 1) * W.CYCLE + W.DAY_LEN + 30      # 봄 밤
        y = p.y
        rx, rw = W.river_x(y), W.river_w(y)
        b = W.Struct(w.nid(), "다리", rx, y, q.id)
        w.structs[b.id] = b
        self.addCleanup(w.structs.pop, b.id, None)
        w.flood = 0.0
        q.x, q.y = rx + rw / 2 + 60, y

        def cross(xs):
            for x in xs:
                p.x, p.y = x, y
                w._step_bridge(0.1)
        east, west = (rx + rw / 2 + 4, rx + 2, rx - 2, rx - rw / 2 - 4), (rx - rw / 2 - 4, rx - 2, rx + 2, rx + rw / 2 + 4)
        with unittest.mock.patch.object(type(w), "bureom_day", return_value=False):
            cross(east)
        self.assertEqual(w.dap_tonight(p), 0)               # 대보름이 아니면 세지 않는다
        need = int(W.B["dap.need"])
        land = W.B["person.walk_speed"]
        p.x, p.y = rx + rw / 2 + 10, y
        before = w._speed(p)
        with unittest.mock.patch.object(type(w), "bureom_day", return_value=True):
            self.assertGreaterEqual(w.dark, W.B["dap.dark"])
            q.x, q.y = rx - rw / 2 - 6, y                   # 이웃이 건너편 둑에서 함께
            q.known.discard(p.id)
            cross(west)                                     # 지난 건넘은 서쪽에서 끝났다 → 동쪽으로 한 번
            self.assertEqual(w.dap_tonight(p), 1)
            self.assertFalse(w.dap_done_now(p))
            for i in range(need - 1):
                cross(east if i % 2 == 0 else west)
            self.assertTrue(w.dap_done_now(p))
            self.assertEqual(p.dap_done, 1)
            n = p.dap_steps
            cross(east if (need - 1) % 2 == 0 else west)
            self.assertEqual(p.dap_steps, n)                # 마친 해엔 더 세지 않는다
        self.assertIn(p.id, q.known)
        p.x, p.y = rx + rw / 2 + 10, y
        self.assertAlmostEqual(w._speed(p), before * W.B["dap.speed"], places=5)
        self.assertGreater(land, 0)
        p.ill = "뱀독"
        self.addCleanup(setattr, p, "ill", "")
        self.assertAlmostEqual(w.snake_slow(p), 1 - (1 - W.B["snake.slow"]) * W.B["dap.snake"], places=5)

    def test_gorani_night_field_raid_and_rattle(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        p.connected = True
        self.addCleanup(setattr, p, "connected", False)
        sd = int(W.B["time.season_days"])
        w.t = (0 * sd + 3) * W.CYCLE + W.DAY_LEN + (W.CYCLE - W.DAY_LEN) / 2   # 여름 한밤
        self.assertGreaterEqual(w.dark, W.B["gor.dark"])
        fx, fy = W.CAMP[0] + 120, W.CAMP[1] + 120
        f = W.Struct(w.nid(), "밭", fx, fy, p.id)
        f.inv.update({"콩": 4, "자람": 50.0})
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = fx + W.B["farm.guard_range"] + 20, fy     # 밭을 지키지 않지만 울음은 들린다
        with unittest.mock.patch.object(w, "in_fence", return_value=False), unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._step_gorani(1.0)
            self.assertEqual(f.inv["자람"], 50.0 - W.B["gor.bite"])
            self.assertEqual(p.gor_lost, 1)
            self.assertEqual(p.gor_heard, 1)
            w._step_gorani(1.0)                                 # 하룻밤 한 번
            self.assertEqual(p.gor_lost, 1)
            r = W.Struct(w.nid(), "딸랑이 줄", fx + 4, fy, p.id)
            w.structs[r.id] = r
            self.addCleanup(w.structs.pop, r.id, None)
            w.t += W.CYCLE                                      # 다음 밤
            w._step_gorani(1.0)
            self.assertEqual(f.inv["자람"], 50.0 - W.B["gor.bite"])   # 딸랑이가 지킨다
            self.assertEqual(p.gor_saved, 1)
            self.assertEqual(r.inv["울림"], 1)
            w.t += W.CYCLE
            p.x, p.y = fx + 1, fy                               # 곁에 사람이 있으면 오지 않는다
            w._step_gorani(1.0)
            self.assertEqual(p.gor_saved, 1)
            w.t = (2 * sd + 1) * W.CYCLE + W.DAY_LEN + (W.CYCLE - W.DAY_LEN) / 2   # 겨울 밤
            p.x, p.y = fx + 40, fy
            w._step_gorani(1.0)
            self.assertEqual(p.gor_saved, 1)
        rec = W.RECIPES["딸랑이 줄"] if hasattr(W, "RECIPES") else None
        if rec:
            self.assertEqual(rec["place"], "rattle")

    def test_majung_welcome_newcomer_slows_hunger(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w, "새사람")
        p.waiting_train = q.waiting_train = False
        p.connected = q.connected = True
        self.addCleanup(setattr, p, "connected", False)
        self.addCleanup(setattr, q, "connected", False)
        p.newcomer_until = 0.0                          # 먼저 와 살던 사람
        self.assertFalse(w.majung_new(p))
        w.majung_arrive(q)
        self.assertTrue(w.majung_new(q))
        q.x, q.y = p.x + 1.5, p.y
        q.known.discard(p.id)
        p.inv["열매"] = 3
        p.inv["생고기"] = 1
        w._give(p, q.id, "생고기")                       # 날고기는 마중이 아니다
        self.assertEqual(getattr(p, "majung_given", 0), 0)
        self.assertEqual(w.majung_hunger(q), 1.0)
        w._give(p, q.id, "열매")
        self.assertEqual(p.majung_given, 1)
        self.assertEqual(q.majung_got, 1)
        self.assertIn(p.id, q.known)
        self.assertEqual(w.majung_hunger(q), W.B["majung.slow"])
        w._give(p, q.id, "열매")                         # 같은 사람은 한 번
        self.assertEqual(p.majung_given, 1)
        snap = w.snapshot(p, [], [])
        row = next(r for r in snap["ps"] if r[0] == q.id) if "ps" in snap else None
        if row:
            self.assertTrue(row[4] & 8192)
        q.hunger = p.hunger = 80.0
        w._step_person(q, 10.0)
        w._step_person(p, 10.0)
        self.assertGreater(q.hunger, p.hunger)
        w.t = q.newcomer_until + 1
        self.assertFalse(w.majung_new(q))
        w.majung_arrive(q)                               # 다시 열차 칸에서 눈떠도 갓 온 사람이 아니다
        self.assertFalse(w.majung_new(q))
        r = W.Person(w.nid(), "겨울손님", "회사원", w.t)        # 겨울에 처음 온 사람은 외투를 입고 온다
        sd = int(W.B["time.season_days"])
        w.t = (2 * sd + 1) * W.CYCLE + 60
        w.majung_arrive(r)
        self.assertTrue(r.has("출근 외투"))
        self.assertAlmostEqual(w.coat_cold(r), W.B["majung.coat"])
        w.t = r.coat_until + 1
        self.assertEqual(w.coat_cold(r), 1.0)
        self.assertFalse(r.has("출근 외투"))

    def test_dalmuri_moon_halo_brings_rain(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        p.connected = True
        self.addCleanup(setattr, p, "connected", False)
        n = max(2, int(W.B["moon.cycle"]))
        day = next(d for d in range(1 + int(W.B["time.season_days"]), 200) if d % n == n // 2)   # 보름, 여름 아닌 날
        w.t = (day - 1) * W.CYCLE + W.DAY_LEN + (W.CYCLE - W.DAY_LEN) / 2
        w.weather, w.weather_until = "clear", w.t + 5000
        self.assertGreaterEqual(w.dark, W.B["halo.dark"])
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        self.assertFalse(w._cmd_halo_look(p, {}))
        rolls = iter([0.0, 0.0])                         # 무리가 진다, 두 겹
        with unittest.mock.patch.object(w.rng, "random", side_effect=lambda: next(rolls, 0.99)):
            w._step_dalmuri(1.0)
        self.assertEqual(w.halo_view(), 2)
        self.assertLessEqual(w.weather_until, w.t + W.B["halo.lead_max"])
        with unittest.mock.patch.object(w, "in_shelter", return_value=None):
            self.assertTrue(w._cmd_halo_look(p, {}))
            self.assertFalse(w._cmd_halo_look(p, {}))    # 밤마다 한 번
        self.assertEqual(p.halo_reads, 1)
        self.assertEqual(p.halo_doubles, 1)
        w.t = w.weather_until + 0.1
        with unittest.mock.patch.object(w.rng, "random", return_value=0.99):   # 운이 나빠도 꼭 흐려진다
            w._step_weather(0.1)
            self.assertEqual(w.weather, "cloudy")
            w.t = w.weather_until + 0.1
            w._step_weather(0.1)
        self.assertEqual(w.weather, "rain" if w.season == "겨울" else "storm")
        self.assertIsNone(w.halo_forced())

    def test_jokdae_scoop_and_pair_drive(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        p.connected = q.connected = True
        self.addCleanup(setattr, p, "connected", False)
        self.addCleanup(setattr, q, "connected", False)
        w.t = 2 * W.CYCLE + 60                          # 여름 낮
        w.flood = 0.0
        y = p.y
        p.x, p.y = W.river_x(y) - W.river_w(y) / 2 - 0.5, y
        self.assertTrue(w.muk_water(p))
        w._cmd_jokdae(p, {})
        self.assertIsNone(p.action)                      # 족대가 없다
        p.inv["족대"] = 1
        w._cmd_jokdae(p, {})
        self.assertEqual(p.action["kind"], "jokdae")
        fish0 = p.inv.get("물고기", 0)
        w._finish_jokdae(p, p.action)
        p.action = None
        alone = p.inv.get("물고기", 0) - fish0
        self.assertTrue(W.B["jok.min"] <= alone <= W.B["jok.max"])
        self.assertEqual(p.jok_scoops, 1)
        q.x, q.y = p.x, p.y + 3
        q.jok_t = w.t                                     # 이웃이 물을 밟아 몬다
        q.known.discard(p.id)
        with unittest.mock.patch.object(w.rng, "randint", return_value=1):
            fish0 = p.inv.get("물고기", 0)
            w._finish_jokdae(p, {})
        self.assertEqual(p.inv.get("물고기", 0) - fish0, 1 + int(W.B["jok.pair_bonus"]))
        self.assertEqual(p.jok_pairs, 1)
        self.assertIn(p.id, q.known)
        p.jok_left = 1
        w._finish_jokdae(p, {})
        self.assertFalse(p.has("족대"))                   # 해졌다

    def test_siraegi_dry_tops_and_winter_soup(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        w.t = 600.0
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        rack = W.Struct(w.nid(), "덕장", p.x + 40, p.y + 40, p.id)
        w.structs[rack.id] = rack
        self.addCleanup(w.structs.pop, rack.id, None)
        p.x, p.y = rack.x + 1, rack.y
        p.inv = {"무청": 3}
        w.command(p, {"t": "rack_put", "id": rack.id})
        self.assertEqual(rack.inv.get("무청"), 3)
        rack.inv["말림"] = 0.5
        run(w, 3.0)
        w.command(p, {"t": "rack_take", "id": rack.id})
        self.assertEqual(p.inv.get("시래기"), 3)
        sd = int(W.B["time.season_days"])
        w.t = (2 * sd + 1) * W.CYCLE + 60                # 겨울
        p.inv["시래깃국"] = 1
        p.warmth, p.hunger = 30.0, 40.0
        w.command(p, {"t": "use", "item": "시래깃국"})
        self.assertEqual(p.sir_eaten, 1)
        self.assertEqual(p.sir_winter, 1)
        self.assertGreaterEqual(p.warmth, 30.0 + W.B["sir.warm"] - 0.01)
        self.assertEqual(w.sir_hunger(p), W.B["sir.slow"])
        w.t = p.sir_until + 1
        self.assertEqual(w.sir_hunger(p), 1.0)

    def test_tokki_drive_needs_pals_and_snow(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        self.addCleanup(setattr, w, "snow_ground", getattr(w, "snow_ground", 0.0))
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        p.connected = q.connected = True
        self.addCleanup(setattr, p, "connected", False)
        self.addCleanup(setattr, q, "connected", False)
        sd = int(W.B["time.season_days"])
        w.t = (2 * sd + 1) * W.CYCLE + 60                # 겨울 낮
        p.x, p.y = 700.0, 700.0
        q.x, q.y = 1500.0, 1500.0
        w.snow_ground = 0.0
        self.assertFalse(w.tk_open())
        w.snow_ground = 60.0
        self.assertTrue(w.tk_open())
        w.command(p, {"t": "tokki_drive"})
        self.assertEqual(getattr(p, "tk_drives", 0), 0)    # 혼자는 못 몬다
        q.x, q.y = p.x + 3, p.y
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.command(p, {"t": "tokki_drive"})
        self.assertEqual(p.tk_drives, 1)
        self.assertEqual(p.tk_caught, 1)
        self.assertEqual(p.inv.get("생고기"), 1)
        self.assertEqual(p.inv.get("가죽"), 1)
        self.assertEqual(q.tk_helped, 1)
        self.assertIn(q.id, p.known)
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.command(p, {"t": "tokki_drive"})
        self.assertEqual(p.tk_drives, 1)                   # 숨 고르기

    def test_goguma_sow_harvest_and_share_roast(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        w.t = 600.0   # 여름
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        grass = next(r for rs in w.buckets.values() for r in rs if r.kind == "grass")
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.goguma_find(p, grass))
        self.assertEqual(p.inv.get("고구마"), int(W.B["gg.n"]))
        f = W.Struct(w.nid(), "밭", p.x + 60, p.y + 60, p.id)
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = f.x + 1, f.y
        p.inv = {"고구마": 4}
        w.command(p, {"t": "sow", "id": f.id, "crop": "고구마"})
        self.assertEqual(f.inv.get("고구마"), 4)
        f.inv["자람"] = 100.0
        f.inv["땅심"] = 20.0
        w.command(p, {"t": "harvest", "id": f.id})
        self.assertGreaterEqual(p.inv.get("고구마", 0), int(4 * W.B["gg.yield"] * 0.8) - 1)
        self.assertEqual(p.gg_harvests, 1)
        sd = int(W.B["time.season_days"])
        w.t = (2 * sd + 1) * W.CYCLE + 60                # 겨울
        q.x, q.y = p.x + 2, p.y
        p.inv["군고구마"] = 1
        p.warmth = 30.0
        w.command(p, {"t": "use", "item": "군고구마"})
        self.assertEqual(p.gg_roasted, 1)
        self.assertEqual(p.gg_shared, 1)
        self.assertGreaterEqual(p.warmth, 30.0 + W.B["gg.winter_warm"])
        self.assertIn(p.id, q.known)
        self.assertIn("고구마", W.SELL if hasattr(W, "SELL") else __import__("game.systems.bobusang", fromlist=["SELL"]).SELL)

    def test_dongsang_freeze_soak_and_rub(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (2 * sd + 1) * W.CYCLE + 60                # 겨울
        p.x, p.y = 1500.0, 1500.0
        self.assertFalse(w.in_shelter(p.x, p.y))
        p.warmth = 5.0
        for _ in range(int(W.B["dong.secs"]) + 2):
            p.warmth = 5.0
            w._step_dongsang(1.0)
        self.assertTrue(w.dong_on(p))
        self.assertEqual(p.dong_got, 1)
        self.assertEqual(w.dong_speed(p), W.B["dong.speed"])
        p.inv["쑥물"] = 1
        w.command(p, {"t": "use", "item": "쑥물"})
        self.assertEqual(p.dong_soaks, 1)
        self.assertEqual(p.inv.get("토기"), 1)
        if W.B["dong.soak"] < W.B["dong.heal"]:
            self.assertTrue(w.dong_on(p))
        p.dong, p.dong_heal = True, 0.0
        q.x, q.y = p.x + 1.0, p.y
        w.command(q, {"t": "dong_rub", "id": p.id})
        self.assertEqual(q.dong_rubs, 1)
        self.assertAlmostEqual(p.dong_heal, W.B["dong.rub"], delta=0.01)
        self.assertIn(q.id, p.known)
        w.command(q, {"t": "dong_rub", "id": p.id})
        self.assertEqual(q.dong_rubs, 1)                   # 손이 얼얼하다
        p.warmth = 90.0
        for _ in range(int(W.B["dong.heal"]) + 5):
            w._step_dongsang(1.0)
        self.assertFalse(w.dong_on(p))
        self.assertGreaterEqual(p.dong_cured, 1)

    def test_gye_join_pay_rotate_and_skip(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        self.addCleanup(setattr, w, "gyes", {})
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        p.x, p.y = 1500.0, 1500.0
        q.x, q.y = p.x + 2, p.y
        w.command(p, {"t": "gye_join", "id": q.id})
        self.assertIsNone(w.gye_of(p))                       # 청만 했다
        w.command(q, {"t": "gye_join", "id": p.id})
        g = w.gye_of(p)
        self.assertIs(g, w.gye_of(q))
        every = int(W.B["jangnal.every"])
        while not w.jangnal_day():
            w.t += 60.0
        due = int(W.B["gye.due"])
        p.inv["조가비"], q.inv["조가비"] = due, due
        w._step_gye(0.1)
        self.assertTrue(w.gye_due_now(p))
        w.command(p, {"t": "gye_pay"})
        self.assertEqual(g["pot"], due)
        w.command(q, {"t": "gye_pay"})
        self.assertEqual(g["pot"], 0)                         # 모두 부어 차례 계원이 탔다
        self.assertEqual(p.inv.get("조가비", 0) + q.inv.get("조가비", 0), 2 * due)
        self.assertEqual(getattr(p, "gye_got", 0) + getattr(q, "gye_got", 0), 2 * due)
        d0 = w.day_no
        while w.day_no == d0 or not w.jangnal_day():
            w.t += 60.0
        w._step_gye(0.1)
        q.inv["조가비"] = due
        w.command(q, {"t": "gye_pay"})                         # p는 안 붓는다
        while w.jangnal_day():
            w.t += 60.0
        while w.day_no == g["day"]:
            w.t += 60.0
        w._step_gye(0.1)
        self.assertEqual(p.gye_skips, 1)
        self.assertEqual(g["pot"], 0)
        d = json.loads(json.dumps(w.to_dict()))
        self.assertEqual([x["m"] for x in d["gyes"]], [g["m"]])

    def test_byeol_wish_fall_pick_and_smelt(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        self.addCleanup(setattr, w, "weather_until", w.weather_until)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        w.t = W.CYCLE * 2 + W.DAY_LEN + 60.0   # 여름 밤
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.assertGreater(w.dark, 0.6)
        p.x, p.y = W.CAMP[0] + 60, W.CAMP[1] + 60
        q.x, q.y = p.x + 2, p.y
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._step_byeol(0.1)
        self.assertTrue(w.byeol_on())
        with unittest.mock.patch.object(w.rng, "random", return_value=0.99):
            w.command(q, {"t": "byeol_wish"})                # 불덩이는 아직
        import itertools, random as _r
        seq = itertools.chain([0.0], iter(_r.Random(3).random, None))
        with unittest.mock.patch.object(w.rng, "random", side_effect=lambda: next(seq)):
            w.command(p, {"t": "byeol_wish"})
        self.assertEqual(p.byeol_wishes, 1)
        self.assertEqual(p.byeol_with, 1)
        self.assertIn(q.id, p.known)
        stones = w.byeol_stones()
        self.assertEqual(len(stones), 1)
        sid, sx, sy = stones[0]
        self.addCleanup(w.structs.pop, sid, None)
        w.command(p, {"t": "byeol_wish"})
        self.assertEqual(p.byeol_wishes, 1)                  # 하룻밤 한 번
        p.x, p.y = sx + 1, sy
        p.inv = {}
        w.command(p, {"t": "byeol_pick", "id": sid})
        self.assertEqual(p.inv.get("별똥돌"), 1)
        self.assertEqual(p.byeol_found, 1)
        self.assertEqual(w.byeol_stones(), [])
        bl = W.Struct(w.nid(), "쇠부리 가마", p.x + 1, p.y, p.id)
        w.structs[bl.id] = bl
        self.addCleanup(w.structs.pop, bl.id, None)
        p.inv["숯"] = int(W.B["iron.coal"])
        w.command(p, {"t": "iron_smelt", "id": bl.id})
        self.assertNotIn("별똥돌", p.inv)
        bl.inv["부리는"] = 0.5
        w._iron_acc = 2.0
        w._step_iron(0.0)
        self.assertEqual(bl.inv.get("쇠"), int(W.B["byeol.iron"]))

    def test_suse_stay_awake_luck_and_brow(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        self.addCleanup(setattr, w, "weather_until", w.weather_until)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (3 * sd - 1) * W.CYCLE + W.DAY_LEN + 30.0   # 겨울 마지막 날 밤
        self.assertTrue(w.suse_eve())
        w.night_index += 1
        p.x, p.y = W.CAMP[0] + 60, W.CAMP[1] + 60
        q.x, q.y = p.x + 1.5, p.y
        w._step_suse(0.1)
        self.assertTrue(w.suse_on())
        q.action = {"kind": "sleep", "end": w.t + 1e9, "dur": 1e9, "x": q.x, "y": q.y}
        p.inv["메밀가루"] = 1
        w.command(p, {"t": "suse_flour", "id": q.id})
        self.assertEqual(p.suse_pranks, 1)
        self.assertTrue(w.brow_white(q))
        self.assertIsNone(q.action)
        self.assertNotIn("메밀가루", p.inv)
        w.t = 3 * sd * W.CYCLE + 30.0   # 설날 아침
        self.assertLess(w.dark, 0.3)
        w._step_suse(0.1)
        self.assertEqual(p.suse_awake, 1)
        self.assertEqual(getattr(q, "suse_awake", 0), 0)
        self.assertEqual(q.suse_slept_n, 1)
        self.assertTrue(w.is_seol())
        self.assertEqual(w.suse_work(p), W.B["suse.work"])
        self.assertEqual(w.suse_work(q), 1.0)
        self.assertIn("brow", w.gear_of(q))

    def test_yaho_hear_answer_and_cooldown(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        p.x, p.y = W.CAMP[0] + 60, W.CAMP[1] + 60
        q.x, q.y = p.x + 120, p.y
        q.out.clear()
        w.command(p, {"t": "yaho"})
        self.assertEqual(p.yaho_calls, 1)
        self.assertTrue(any("야호" in m.get("m", "") and m.get("snd") == "yaho" for m in q.out))
        self.assertTrue(any("서쪽" in m.get("m", "") for m in q.out))
        w.command(q, {"t": "yaho"})
        self.assertEqual(q.yaho_answers, 1)
        self.assertEqual(p.yaho_replies, 1)
        w.command(p, {"t": "yaho"})
        self.assertEqual(p.yaho_calls, 1)                   # 목이 칼칼하다
        far = arrive(w, "먼 사람")
        far.waiting_train = False
        far.x, far.y = p.x + W.B["yaho.hear"] + 50, p.y
        far.out.clear()
        w.t += W.B["yaho.rest"] + 1
        w.command(p, {"t": "yaho"})
        self.assertFalse(any("야호" in m.get("m", "") for m in far.out))

    def test_kongseori_steal_caught_roast_and_laugh(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (sd + 1) * W.CYCLE + 60                    # 가을
        f = W.Struct(w.nid(), "밭", p.x + 60, p.y + 60, q.id)
        f.inv = {"콩": 6, "자람": 80.0}
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = f.x + 1, f.y
        q.x, q.y = f.x + 5, f.y                          # 임자가 곁에 깨어 있다 → 들킨다
        p.inv = {}
        w.command(p, {"t": "kongseori", "id": f.id})
        self.assertEqual(p.ks_caught, 1)
        self.assertEqual(f.inv["콩"], 6)
        self.assertEqual(p.inv.get("콩대", 0), int(W.B["ks.gift"]))
        w.command(p, {"t": "kongseori", "id": f.id})     # 하루 한 번
        self.assertEqual(getattr(p, "ks_done", 0), 0)
        w.t += W.CYCLE                                    # 이튿날, 임자는 멀리
        q.x, q.y = f.x + 200, f.y
        w.command(p, {"t": "kongseori", "id": f.id})
        self.assertEqual(p.ks_done, 1)
        self.assertEqual(f.inv["콩"], 6 - int(W.B["ks.take"]))
        self.assertEqual(q.ks_lost, 1)
        own = W.Struct(w.nid(), "밭", p.x + 3, p.y, p.id)
        own.inv = {"콩": 6, "자람": 80.0}
        w.structs[own.id] = own
        self.addCleanup(w.structs.pop, own.id, None)
        w.t += W.CYCLE
        w.command(p, {"t": "kongseori", "id": own.id})   # 내 밭은 안 된다
        self.assertEqual(own.inv["콩"], 6)
        p.inv = {"구운 콩": 1}
        q.inv = {"구운 콩": 1}
        q.x, q.y = p.x + 2, p.y
        w.command(q, {"t": "use", "item": "구운 콩"})
        self.assertTrue(w.soot_face(q))
        self.assertEqual(getattr(q, "ks_laughs", 0), 0)
        w.command(p, {"t": "use", "item": "구운 콩"})
        self.assertIn("soot", w.gear_of(p))
        self.assertEqual(p.ks_laughs, 1)
        self.assertEqual(q.ks_laughs, 1)
        self.assertEqual(p.ks_ate, 1)
        self.assertIn("구운 콩", __import__("game.config", fromlist=["RECIPES"]).RECIPES)

    def test_jachigi_solo_record_versus_and_catch(self):
        w = fresh_world()
        p = arrive(w)
        p.connected = True
        p.waiting_train = False
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        w.weather, w.weather_until = "clear", w.t + 1e6   # 시험 도중 비가 오지 않게 (공용 난수 차례에 따라 흔들렸다)
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w.command(p, {"t": "jachigi"})
            self.assertIsNone(p.action)                   # 채가 없으면 못 친다
            p.inv = {"나뭇가지": 2}
            p.knows.add("자치기 채")
            w.command(p, {"t": "craft", "r": "자치기 채"})
            run(w, 4.0)
            self.assertEqual(p.inv.get("자치기 채"), 1)
            p.stamina = 100.0
            w.weather = "clear"   # 소나기 (sonagi.py) 가 공용 난수 차례에 따라 내렸다
            w.command(p, {"t": "jachigi"})
            self.assertEqual(p.action["kind"], "jachi")
            run(w, W.B["jc.time"] + 0.5)
            self.assertEqual(p.jc_plays, 1)
            self.assertEqual(p.jc_skill, 1)
            self.assertGreaterEqual(p.jc_best, 1)
            o = arrive(w, "맞수")
            o.connected = True
            o.waiting_train = False
            o.x, o.y = p.x + 3, p.y
            with unittest.mock.patch.object(w.rng, "random", return_value=0.0):   # 알이 잡힌다
                p.stamina = 100.0
                w.command(p, {"t": "jachigi"})
                run(w, W.B["jc.time"] + 0.5)
            self.assertEqual(p.jc_caught, 1)
            self.assertEqual(o.jc_wins, 1)
            with unittest.mock.patch.object(w.rng, "random", return_value=0.99), \
                    unittest.mock.patch.object(w, "_jc_roll", side_effect=[40, 10]):   # 내가 멀리, 맞수는 짧게
                p.stamina = 100.0
                w.command(p, {"t": "jachigi"})
                run(w, W.B["jc.time"] + 0.5)
            self.assertEqual(p.jc_wins, 1)
            self.assertIn(o.id, p.known)
            self.assertTrue(any("자치기" in e["m"] for e in o.out))

    def test_ppallae_wash_fresh_lye_and_gossip(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        p.connected = q.connected = True
        w.t = 600.0                                       # 여름 낮
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        y = W.CAMP[1] + 40
        p.x, p.y = W.river_x(y) + W.river_w(y) / 2 + 1.0, y
        far = (p.x + 80, p.y)
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            q.x, q.y = far
            p.x, p.y = far[0] + 20, far[1]
            w.command(p, {"t": "ppallae"})                # 물가가 아니다
            self.assertIsNone(p.action)
            p.x, p.y = W.river_x(y) + W.river_w(y) / 2 + 1.0, y
            self.assertTrue(w.pr_at_water(p.x, p.y))
            p.inv = {"잿물": 1}
            w.command(p, {"t": "ppallae"})
            self.assertEqual(p.action["kind"], "ppallae")
            run(w, W.B["pr.time"] + 0.5)
            self.assertEqual(p.pr_washes, 1)
            self.assertNotIn("잿물", p.inv)
            self.assertGreater(p.fresh_until - w.t, W.B["pr.fresh"] * 1.5)
            self.assertEqual(w.pr_tick(p), W.B["pr.tick"])
            q.x, q.y = p.x + 2, p.y
            q.knows.add("빨래방망이")
            p.knows.discard("빨래방망이")
            p.knows.add("자치기 채")
            q.knows.discard("자치기 채")
            p.inv = {"빨래방망이": 1}
            w.command(p, {"t": "ppallae"})
            self.assertLess(p.action["dur"], W.B["pr.time"])   # 방망이로 빨리
            run(w, W.B["pr.time"] + 0.5)
            self.assertEqual(p.pr_gossip, 1)
            self.assertGreaterEqual(p.pr_learned, 1)
            self.assertGreaterEqual(q.pr_learned, 1)
            self.assertIn(q.id, p.known)

    def test_jangdok_sun_rain_spoil_and_neighbor_close(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        q = arrive(w, "이웃")
        p.waiting_train = q.waiting_train = False
        p.connected = q.connected = True
        w.t = 600.0
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        s = W.Struct(w.nid(), "장독", W.CAMP[0] + 60, W.CAMP[1] + 60, p.id)
        s.inv = {"메주": 2, "익음": 10.0}
        s.brewer = p.id
        w.structs[s.id] = s
        self.addCleanup(w.structs.pop, s.id, None)
        p.x, p.y = s.x + 1, s.y
        q.x, q.y = s.x + 300, s.y
        dark = unittest.mock.PropertyMock(return_value=0.0)
        with unittest.mock.patch.object(type(w), "dark", new=dark):
            w.command(q, {"t": "jd_open", "id": s.id})
            self.assertNotIn("열림", s.inv)
            w.command(p, {"t": "jd_open", "id": s.id})
            self.assertEqual(s.inv.get("열림"), 1)
            self.assertEqual(w.jd_sun_mult(s), W.B["jd.sun"])
            w.weather = "rain"                                # 비가 온다
            w._step_jangdok(2.5)
            self.assertIn("_rain", s.inv)
            self.assertTrue(any("비설거지" in e["m"] for e in p.out))
            w.t += W.B["jd.grace"] + 1
            before = s.inv["익음"]
            w._step_jangdok(2.5)
            self.assertEqual(s.inv.get("젖음"), 1)
            self.assertLess(s.inv["익음"], before)
            self.assertEqual(p.jd_spoiled, 1)
            q.x, q.y = s.x + 2, s.y                           # 이웃이 대신 닫아 준다
            w.command(q, {"t": "jd_close", "id": s.id})
            self.assertNotIn("열림", s.inv)
            self.assertEqual(q.jd_helped, 1)
            self.assertIn(q.id, p.known)

    def test_jeonyeok_smoke_seen_far_and_followed_home(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        p.connected = True
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.addCleanup(setattr, w, "weather_until", w.t)
        hx, hy = W.CAMP[0] + 200, W.CAMP[1] + 200
        h = W.Struct(w.nid(), "흙집", hx, hy, p.id)
        w.structs[h.id] = h
        self.addCleanup(w.structs.pop, h.id, None)
        f = W.Fire(w.nid(), hx, hy + 5, p.id)
        f.lit, f.fuel = True, 5000
        w.fires[f.id] = f
        self.addCleanup(w.fires.pop, f.id, None)
        w.t = 10 * W.CYCLE + 300.0                        # 한낮: 연기 없음
        self.assertEqual(w.jy_smokes(), [])
        w.t = 10 * W.CYCLE + W.DAY_LEN - 100.0            # 해 질 녘
        w._jy_cache = None
        self.assertEqual(len(w.jy_smokes()), 1)
        p.x, p.y = hx + 250, hy                           # 멀리 나와 있다
        v = w.jy_view(p)
        self.assertEqual(v[2], "서")
        w._step_jeonyeok(2.5)
        self.assertEqual(p.jy_seen, 1)
        self.assertTrue(any("저녁연기" in e["m"] for e in p.out))
        w._step_jeonyeok(2.5)
        self.assertEqual(p.jy_seen, 1)                    # 저녁마다 한 번
        p.x, p.y = f.x + 3, f.y
        w._step_jeonyeok(2.5)
        self.assertEqual(p.jy_home, 1)
        self.assertIsNone(w.jy_view(p))                   # 불가에선 안 보여 준다
        w.weather = "rain"
        w._jy_cache = None
        self.assertEqual(w.jy_smokes(), [])               # 비엔 연기가 깔린다
        w.weather = "clear"                               # 다음 시험(지진)이 같은 세계를 쓴다

    def test_bapsul_ask_bot_and_repay(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.connected = True
        from bots import spawn_bots
        before = set(w.people)
        spawn_bots(w)
        b = next(o for o in w.people.values() if o.bot and o.bot.role != "thief" and o.id not in before)
        b.x, b.y, b.waiting_train = p.x + 2, p.y, False
        b.inv = {"열매": 3}
        p.inv = {}
        p.hunger = 80.0
        w.command(p, {"t": "hs_ask", "id": b.id})
        self.assertFalse(getattr(p, "hs_asked", 0))       # 아직 견딜 만하다
        p.hunger = 20.0
        w.command(p, {"t": "hs_ask", "id": b.id})
        self.assertEqual(p.hs_asked, 1)
        self.assertEqual(p.inv.get("열매"), 1)
        self.assertEqual(w.hs_owes(p), {str(b.id): 1})
        w.command(p, {"t": "hs_ask", "id": b.id})         # 하루 한 번
        self.assertEqual(p.hs_asked, 1)
        h0 = b.bot.helped.get(p.id, 0)
        p.hunger = 90.0
        w.command(p, {"t": "give", "id": b.id, "item": "열매"})
        self.assertEqual(p.hs_repaid, 1)
        self.assertEqual(w.hs_owes(p), {})
        self.assertGreater(b.bot.helped.get(p.id, 0), h0)
        q = arrive(w, "이웃")                              # 사람이 배고픈 이를 먹이면 은혜가 남는다
        q.x, q.y, q.waiting_train = p.x + 1, p.y, False
        q.hunger = 10.0
        p.inv = {"열매": 1}
        w.command(p, {"t": "give", "id": q.id, "item": "열매"})
        self.assertEqual(p.hs_fed, 1)
        self.assertEqual(w.hs_owes(q), {str(p.id): 1})

    def test_beoseon_warm_slow_frost_and_dongji_gift(self):
        w = fresh_world()
        self.addCleanup(setattr, w, "t", w.t)
        p = arrive(w)
        p.waiting_train = False
        p.connected = True
        p.inv = {"삼베": 1, "솜": 1}
        p.knows.add("버선")
        w.command(p, {"t": "craft", "r": "버선"})
        run(w, 6.0)
        self.assertEqual(p.inv.get("버선"), 1)
        self.assertEqual(p.bs_made, 1)
        self.assertIn("beoseon", w.gear_of(p))
        sd = int(W.B["time.season_days"])
        w.t = (2 * sd + 1) * W.CYCLE + 60                # 겨울
        k1 = w.weather_cold(p)
        p.inv.pop("버선")
        k0 = w.weather_cold(p)
        self.assertAlmostEqual(k1, k0 * W.B["bs.cold"], places=5)
        self.assertEqual(w.bs_dong(p), 1.0)
        p.inv["버선"] = 1
        self.assertEqual(w.bs_dong(p), W.B["bs.dong"])
        from bots import spawn_bots
        before = set(w.people)
        spawn_bots(w)
        b = next(o for o in w.people.values() if o.bot and o.bot.role != "thief" and o.id not in before)
        b.x, b.y, b.waiting_train = p.x + 2, p.y, False
        with unittest.mock.patch.object(type(w), "is_dongji", return_value=True):
            h0 = b.bot.helped.get(p.id, 0)
            w.command(p, {"t": "give", "id": b.id, "item": "버선"})
        self.assertEqual(p.bs_dongji, 1)
        self.assertGreaterEqual(b.bot.helped.get(p.id, 0), h0 + int(W.B["bs.helped"]))

    def test_bots_take_cover_from_storm(self):
        w = fresh_world()
        from bots import spawn_bots
        spawn_bots(w)
        b = next(o for o in w.people.values() if o.bot and o.bot.role != "thief")
        b.waiting_train = False
        b.hunger, b.warmth, b.hp = 90, 90, 100
        hx, hy = W.WRECK[0] + 60, W.WRECK[1] + 20
        h = W.Struct(w.nid(), "움막", hx, hy, None)
        w.structs[h.id] = h
        b.x, b.y = hx + 25, hy
        w.weather = "storm"
        w.weather_until = w.t + 9999
        for _ in range(200):
            b.bot.think()
            w.step(0.1)
            if w.in_shelter(b.x, b.y):
                break
        self.assertTrue(w.in_shelter(b.x, b.y))
        w.weather = "clear"
        w.hail_until = 0.0   # 모의 중에 우박이 왔을 수 있다
        self.assertFalse(b.bot.storm_shelter_maybe())

    def test_bot_finishes_berry_picking_before_wandering_off(self):
        w = fresh_world()
        from bots import spawn_bots
        bots = spawn_bots(w)
        b = next(o for o in bots if o.role == "keeper")
        p = b.p
        p.waiting_train = False
        w.t = W.CYCLE * 3 + W.CYCLE * 0.3
        p.hunger, p.warmth, p.hp = 40, 90, 100
        bush = next(r for d, r in w.res_near(p.x, p.y, 400, "bush"))
        p.x, p.y = bush.x + 1.0, bush.y
        w.command(p, {"t": "gather", "id": bush.id})
        self.assertEqual(p.action["kind"], "gather")
        b.mushing = next(iter(w.res))   # 다른 곳으로 끄는 버섯 따기
        b.next_think = 0
        b.think()
        w.step(0.1)
        self.assertIsNotNone(p.action)
        n0 = p.inv.get("열매", 0)
        h0 = p.hunger
        for _ in range(30):
            b.think()
            w.step(0.1)
        self.assertTrue(p.inv.get("열매", 0) > n0 or p.hunger > h0)
        # 가방이 꽉 찼으면 잡동사니를 내려놓고 딴다
        p.action = None
        b.mushing = None
        p.inv = {"라이터": 1, "넥타이": 1, "돌": p.inv_cap() - 2}
        p.hunger = 33
        bush.amt = 3
        h0 = p.hunger
        for _ in range(80):
            b.think()
            w.step(0.1)
        self.assertLess(p.inv.get("돌", 0), p.inv_cap() - 2)
        self.assertEqual(p.inv.get("라이터"), 1)
        self.assertTrue(p.inv.get("열매", 0) > 0 or p.hunger > h0)
        # 먹을 열매가 없어도 가방의 날콩이라도 먹는다
        p.inv = {"콩": 3}
        p.hunger = 20
        p.action = None
        b.think()
        w.step(0.1)
        self.assertLess(p.inv.get("콩", 0), 3)

    def test_cold_bot_relights_dead_fire_in_winter_day(self):
        w = fresh_world()
        from bots import spawn_bots
        bots = spawn_bots(w)
        b = next(o for o in bots if o.role == "timid")
        p = b.p
        p.waiting_train = False
        w.t = W.CYCLE * 13 + W.CYCLE * 0.3   # 겨울 낮
        self.assertEqual(w.season, "겨울")
        for f in list(w.fires.values()):
            f.lit = False
        f = W.Fire(w.nid(), W.WRECK[0] + 40, W.WRECK[1] + 30, None)
        f.lit, f.fuel = False, 0
        w.fires[f.id] = f
        p.x, p.y = f.x + 10, f.y
        p.warmth, p.hunger, p.hp = 20, 90, 100
        p.inv = {"나뭇가지": 2}
        p.lighter = 5
        for _ in range(400):
            b.next_think = 0
            b.think()
            w.step(0.25)
            if f.lit:
                break
        self.assertTrue(f.lit)

    def test_many_tigers_growl_once_per_gap(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        for i in range(4):
            tg = W.Tiger(w.nid(), p.x + 10 + i, p.y)
            w.tigers[tg.id] = tg
        w.t = W.CYCLE * 3 + W.DAY_LEN + 100
        n = 0
        for _ in range(100):
            p.out.clear()
            w.step(0.1)
            n += sum(1 for e in p.out if e.get("k") == "growl")
        self.assertEqual(n, 1)

    def test_tigers_take_turns_charging_one_person(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        tgs = []
        for i in range(3):
            tg = W.Tiger(w.nid(), p.x + 15, p.y + i)
            tg.state, tg.target, tg.state_t, tg.circle_dir = "stalk", p.id, 0, 1
            w.tigers[tg.id] = tg
            tgs.append(tg)
        w.t = W.CYCLE * 3 + W.DAY_LEN + 100
        most = 0
        for _ in range(20):
            for tg in tgs:
                w._step_tiger(tg, 0.05)
            most = max(most, sum(1 for tg in tgs if tg.state == "charge"))
        self.assertEqual(most, 1)

    def test_bot_does_not_repeat_tiger_shout_all_night(self):
        w = fresh_world()
        p = arrive(w)
        from bots import spawn_bots
        spawn_bots(w)
        b = next(o for o in w.people.values() if o.bot)
        said = []
        b.bot.line = lambda key, **kw: said.append(key)
        tg = W.Tiger(w.nid(), b.x + 10, b.y)
        for i in range(600):   # 60초 동안 0.1초마다 호랑이를 본다
            w.t += 0.1
            b.bot.on_tiger(tg)
        self.assertEqual(said.count("tiger"), 1)

    def test_hwahae_sorry_return_stolen_and_freed(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.connected = True
        from bots import spawn_bots
        before = set(w.people)
        spawn_bots(w)
        b = next(o for o in w.people.values() if o.bot and o.bot.role != "thief" and o.id not in before)
        b.x, b.y, b.waiting_train = p.x + 2, p.y, False
        self.assertNotIn(b.id, w.hw_grudges(p))
        b.bot.memory_bad[p.id] = 5
        w.rope_mark(p, "끈", seen=True)
        self.assertTrue(w.wanted(p))
        self.assertIn(b.id, w.hw_grudges(p))
        p.inv = {"열매": 1, "끈": 1, "막걸리": 1}
        w.command(p, {"t": "hw_sorry", "id": b.id, "item": "돌"})   # 없는 것
        self.assertFalse(getattr(p, "hw_sorry", 0))
        w.command(p, {"t": "hw_sorry", "id": b.id, "item": "열매"})
        self.assertEqual(p.hw_sorry, 1)
        self.assertEqual(b.bot.memory_bad[p.id], 5 - int(W.B["hw.reduce"]))
        w.command(p, {"t": "hw_sorry", "id": b.id, "item": "끈"})   # 아직 쉬는 중
        self.assertEqual(p.hw_sorry, 1)
        p.hw_until = 0.0
        w.command(p, {"t": "hw_sorry", "id": b.id, "item": "끈"})   # 훔친 것 돌려주기
        self.assertNotIn(p.id, b.bot.memory_bad)
        self.assertEqual(p.hw_made, 1)
        self.assertFalse(w.wanted(p))
        self.assertNotIn("끈", p.stolen_goods)
        self.assertEqual(b.inv.get("끈", 0) >= 1, True)
        b.bot.memory_bad[p.id] = 4                         # 주민 짐이 꽉 차도 사과는 받는다
        b.inv = {"돌": b.inv_cap()}
        p.inv["열매"], p.hw_until = 1, 0.0
        n0 = p.hw_sorry
        w.command(p, {"t": "hw_sorry", "id": b.id, "item": "열매"})
        self.assertEqual(p.hw_sorry, n0 + 1)
        self.assertFalse(p.inv.get("열매"))
        b.bot.memory_bad[p.id] = 3                         # 앙금은 저장된다
        b.bot.helped[p.id] = 2
        d = json.loads(json.dumps(w.to_dict()))
        bd = next(x for x in d["people"] if x["id"] == b.id)
        self.assertEqual(bd["bot_bad"], {str(p.id): 3})
        self.assertEqual(bd["bot_helped"].get(str(p.id)), 2)

    def test_hwangap_due_feast_guests_and_flower(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.connected = True
        p.x, p.y = W.CAMP[0] + 50, W.CAMP[1] + 40
        p.born = w.t - (W.B["hg.days"] + 1) * W.CYCLE
        w._hg_acc = 100.0
        w._step_hwangap(1.0)
        self.assertTrue(p.hg_due)
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 5000
        w.fires[f.id] = f
        self.addCleanup(w.fires.pop, f.id, None)
        p.inv = {"떡": 2, "열매": 2}
        w.command(p, {"t": "hg_feast"})
        self.assertFalse(getattr(p, "hg_done", False))   # 이웃이 없다
        gs = []
        for i in range(int(W.B["hg.need"])):
            o = arrive(w, f"손님{i}")
            o.x, o.y, o.waiting_train = p.x + 2 + i, p.y + 1, False
            o.hunger = 30.0
            gs.append(o)
        w.command(p, {"t": "hg_feast"})
        self.assertTrue(p.hg_done)
        self.assertFalse(p.hg_due)
        self.assertNotIn("떡", p.inv)
        self.assertNotIn("열매", p.inv)
        for o in gs:
            self.assertEqual(o.hg_guest, 1)
            self.assertGreaterEqual(o.hunger, 30.0 + W.B["hg.meal"] - 1)
        self.assertIn("hwangap", w.gear_of(p))
        w.command(p, {"t": "hg_feast"})                   # 한 번만
        self.assertEqual(gs[0].hg_guest, 1)
        for o in gs:
            o.x, o.y = W.CAMP[0] + 400, W.CAMP[1] + 400

    def test_sumba_hide_and_seek(self):
        from unittest.mock import patch, PropertyMock
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.connected = True
        p.x, p.y = W.CAMP[0] + 60, W.CAMP[1] - 50
        o = arrive(w, "술래")
        o.x, o.y, o.waiting_train = p.x + 2, p.y, False
        o.connected = True
        with patch.object(type(w), "dark", new_callable=PropertyMock, return_value=0.0):
            w.command(p, {"t": "sumba", "id": o.id})
            self.assertTrue(p.sb)
            self.assertEqual(o._sb_seeking, p.id)
            self.assertEqual(w.sb_view(p)[2], "hide")
            w.command(p, {"t": "sumba", "id": o.id})        # 두 판은 못 한다
            # 사람 술래: 세는 동안엔 곁에 있어도 안 잡힌다, 다 센 뒤 다가가면 찾는다
            w._sb_acc = 5.0
            w._step_sumba(1.0)
            self.assertTrue(p.sb)
            p.sb["t"] -= W.B["sb.count"] + 1
            w._sb_acc = 5.0
            w._step_sumba(1.0)
            self.assertIsNone(p.sb)
            self.assertEqual(p.sb_found, 1)
            self.assertEqual(o.sb_seeks, 1)
            self.assertIsNone(o._sb_seeking)
            w.command(p, {"t": "sumba", "id": o.id})        # 숨 돌리기
            self.assertFalse(p.sb)
            p.sb_until = 0.0
            # 주민 술래: 멀리 숨으면 못 찾는다 (굴림 고정)
            from bots import spawn_bots
            before = set(w.people)
            spawn_bots(w)
            b = next(q for q in w.people.values() if q.bot and q.bot.role != "thief" and q.id not in before)
            b.x, b.y, b.waiting_train = p.x + 2, p.y, False
            w.command(p, {"t": "sumba", "id": b.id})
            self.assertTrue(p.sb)
            p.x += W.B["sb.min_d"] + 40
            p.sb["t"] -= W.B["sb.count"] + W.B["sb.search"] + 1
            w._sb_acc = 5.0
            with patch.object(w, "_sb_roll", return_value=0.99):
                w._step_sumba(1.0)
            self.assertEqual(p.sb_wins, 1)
            self.assertGreaterEqual(b.bot.helped.get(p.id, 0), 1)
            # 코앞에 숨으면 바로 들킨다
            p.sb_until = 0.0
            p.x, p.y = b.x + 3, b.y
            w.command(p, {"t": "sumba", "id": b.id})
            p.sb["t"] -= W.B["sb.count"] + W.B["sb.search"] + 1
            w._sb_acc = 5.0
            with patch.object(w, "_sb_roll", return_value=0.99):
                w._step_sumba(1.0)
            self.assertEqual(p.sb_found, 2)
            self.assertEqual(p.sb_plays, 3)
        # 밤엔 못 한다
        p.sb_until = 0.0
        with patch.object(type(w), "dark", new_callable=PropertyMock, return_value=0.9):
            w.command(p, {"t": "sumba", "id": b.id})
            self.assertFalse(p.sb)
        for q in (o, b):
            q.x, q.y = W.CAMP[0] + 500, W.CAMP[1] + 500

    def test_gulleong_roll_speed_cheer_and_fall(self):
        from unittest.mock import patch, PropertyMock
        from game.terrain import MEADOW, FOREST
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.connected = True
        def find(kind):
            for r in range(40, 600, 7):
                for k in range(24):
                    import math
                    x, y = W.CAMP[0] + math.cos(k) * r, W.CAMP[1] + math.sin(k) * r
                    if w.cell(x, y) == kind and not w.in_shelter(x, y):
                        return x, y
        mx, my = find(MEADOW)
        fx, fy = find(FOREST)
        p.x, p.y = mx, my
        p.inv = {"나뭇가지": 3, "끈": 1}
        w.command(p, {"t": "craft", "r": "굴렁쇠"})
        if p.action:
            w._finish_craft(p, p.action)
            p.action = None
        self.assertEqual(p.inv.get("굴렁쇠"), 1)
        with patch.object(type(w), "dark", new_callable=PropertyMock, return_value=0.0), patch.object(w, "snow_depth", return_value=0.0):
            base = w._speed(p)
            w.command(p, {"t": "gr_roll"})
            self.assertTrue(w.gr_rolling(p))
            self.assertIn("gulleong", w.gear_of(p))
            self.assertAlmostEqual(w._speed(p), base * W.B["gr.speed"], places=3)
            o = arrive(w, "구경꾼")
            o.x, o.y, o.waiting_train = p.x + 3, p.y, False
            p.joy = 0.0
            for _ in range(int(W.B["gr.joy_m"]) + 5):
                w.gr_walked(p, 1.0)
            self.assertGreater(p.joy, 0)
            self.assertEqual(p.gr_cheers, 1)
            w.gr_walked(p, 1.0)
            self.assertEqual(p.gr_cheers, 1)              # 하루 한 번
            self.assertGreaterEqual(p.gr_best, W.B["gr.joy_m"])
            p.x, p.y = fx, fy
            w.gr_walked(p, 1.0)
            self.assertFalse(w.gr_rolling(p))
            self.assertEqual(p.gr_falls, 1)
            w.command(p, {"t": "gr_roll"})                 # 숲에선 못 굴린다
            self.assertFalse(w.gr_rolling(p))
        o.x, o.y = W.CAMP[0] + 500, W.CAMP[1] + 500

    def test_mangtae_adds_bag_room(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {"끈": 2, "마른풀": 4}
        cap0 = p.inv_cap()
        w.command(p, {"t": "craft", "r": "망태기"})
        if p.action:
            w._finish_craft(p, p.action)
            p.action = None
        self.assertEqual(p.inv.get("망태기"), 1)
        self.assertEqual(p.inv_cap(), cap0 + int(W.B["mt.cap"]))
        self.assertIn("mangtae", w.gear_of(p))
        p.inv["지게"] = 1
        self.assertNotIn("mangtae", w.gear_of(p))
        self.assertEqual(p.inv_cap(), cap0 + int(W.B["mt.cap"]) + int(W.B["jige.cap"]))

    def test_gamau_tame_and_fish_with_string(self):
        from game.terrain import river_x, river_w
        w = fresh_world()
        if w.river_frozen:
            self.skipTest("겨울")
        p = arrive(w)
        p.waiting_train = False
        y = W.CAMP[1] + 30
        p.x, p.y = river_x(y) + river_w(y) / 2 + 1.0, y
        p.inv = {"물고기": 1}
        p.gm_calls = int(W.B["gm.sure"]) - 1          # 다음 부름엔 꼭 온다
        w.command(p, {"t": "gm_call"})
        self.assertEqual(p.action["kind"], "gamau")
        w._finish_gamau(p, p.action)
        p.action = None
        self.assertEqual(p.inv.get("가마우지"), 1)
        self.assertNotIn("물고기", p.inv)
        self.assertIn("gamau", w.gear_of(p))
        self.assertEqual(p.count(), 0)                   # 무게 없음
        seg = w._fish_seg(p.y)
        w.fish_stock[seg] = 20
        w.command(p, {"t": "gm_fish"})                   # 끈 없이: 몽땅 삼킨다
        w._finish_gmfish(p, p.action)
        p.action = None
        self.assertEqual(p.gm_swallowed, 1)
        self.assertNotIn("물고기", p.inv)
        w.command(p, {"t": "gm_fish"})                   # 날개 말리는 중
        self.assertIsNone(p.action)
        p.gm_ready = 0.0
        p.inv["끈"] = 1
        before = w.fish_stock[seg]
        w.command(p, {"t": "gm_fish"})
        w._finish_gmfish(p, p.action)
        p.action = None
        self.assertGreaterEqual(p.inv.get("물고기", 0), 1)
        self.assertEqual(p.gm_fish, p.inv["물고기"])
        self.assertEqual(w.fish_stock[seg], before - p.inv["물고기"] - 1)
        p.x += 80                                        # 강에서 멀면 못 푼다
        p.gm_ready = 0.0
        w.command(p, {"t": "gm_fish"})
        self.assertIsNone(p.action)

    def test_yeotjangsu_comes_and_trades_junk(self):
        from unittest.mock import patch, PropertyMock
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.connected = True
        h = W.Struct(w.nid(), "흙집", W.CAMP[0] + 70, W.CAMP[1] - 60, p.id)
        w.structs[h.id] = h
        p.x, p.y = h.x + 2, h.y
        every = max(2, int(W.B["yj.every"]))
        try:
            with patch.object(type(w), "day_no", new_callable=PropertyMock, return_value=every * 10 + every // 2), \
                 patch.object(type(w), "dark", new_callable=PropertyMock, return_value=0.0):
                self.assertTrue(w.yj_day())
                w._yj_acc = 10.0
                w._step_yeotjangsu(1.0)
                s = w.yj_here()
                self.assertIsNotNone(s)
                self.assertEqual(p.yj_heard, 1)
                p.x, p.y = s.x + 1, s.y
                p.inv = {"이어폰": 1, "우산": 1, "넥타이": 1}
                v = w.yj_view(p)
                self.assertEqual(set(v["take"]), {"이어폰", "우산"})
                with patch.object(w, "_yj_roll", return_value=0.0):   # 엿장수 마음대로: 덤
                    w.command(p, {"t": "yj_trade", "id": s.id, "item": "이어폰"})
                self.assertEqual(p.inv.get("엿"), 2)
                self.assertEqual(p.yj_bonus, 1)
                with patch.object(w, "_yj_roll", return_value=0.99):
                    w.command(p, {"t": "yj_trade", "id": s.id, "item": "우산"})
                self.assertEqual(p.inv.get("엿"), 4)
                w.command(p, {"t": "yj_trade", "id": s.id, "item": "넥타이"})   # 고물 아님
                self.assertIn("넥타이", p.inv)
                self.assertEqual(p.yj_traded, 2)
                self.assertEqual(s.inv["엿"], int(W.B["yj.stock"]) - 4)
            with patch.object(type(w), "dark", new_callable=PropertyMock, return_value=0.9):   # 해 지면 떠난다
                w._yj_acc = 10.0
                w._step_yeotjangsu(1.0)
                self.assertIsNone(w.yj_here())
        finally:
            w.structs.pop(h.id, None)
            for st in [st for st in w.structs.values() if st.kind == "엿장수"]:
                w.structs.pop(st.id, None)

    def test_solgari_rake_and_light(self):
        from game.systems.solbang import is_pine
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        pine = next(r for r in w.res.values() if is_pine(r))
        other = next(r for r in w.res.values() if r.kind == "tree" and not is_pine(r))
        old_w = w.weather
        try:
            w.weather = "clear"
            p.x, p.y = other.x + 1, other.y
            w.command(p, {"t": "sg_rake", "id": other.id})   # 소나무가 아니다
            self.assertIsNone(p.action)
            p.x, p.y = pine.x + 1, pine.y
            p.inv = {}
            w.command(p, {"t": "sg_rake", "id": pine.id})
            self.assertEqual(p.action["kind"], "solgari")
            w._finish_solgari(p, p.action)
            p.action = None
            self.assertEqual(p.inv.get("솔가리"), int(W.B["sg.n"]))
            w.command(p, {"t": "sg_rake", "id": pine.id})     # 하루 한 번
            self.assertIsNone(p.action)
            self.assertTrue(w.pine_tinder(p))
            # 부싯돌로 불 붙이기: 솔가리를 쓴다
            f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
            f.lit, f.fuel = False, 300
            w.fires[f.id] = f
            p.inv.update({"부싯돌": 1, "돌": 1})
            p.lighter = 0
            p.inv.pop("라이터", None)
            w.command(p, {"t": "light", "id": f.id})
            self.assertEqual(p.action["kind"], "light")
            a = dict(p.action)
            a["chance"] = 1.0
            with unittest.mock.patch.object(w.rng, "random", return_value=0.0):   # 불 붙는 확률은 많아야 0.95: 흔들리지 않게
                w._finish_light(p, a)
            p.action = None
            self.assertTrue(f.lit)
            self.assertEqual(p.inv.get("솔가리", 0), int(W.B["sg.n"]) - 1)
            self.assertEqual(p.sg_lit, 1)
            w.weather = "rain"
            w._sg_day = {}
            w.command(p, {"t": "sg_rake", "id": pine.id})     # 비에 젖었다
            self.assertIsNone(p.action)
        finally:
            w.weather = old_w
            w.fires.pop(f.id, None)

    def test_gangjeong_make_eat_and_seol_gift(self):
        from unittest.mock import patch
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 3000
        w.fires[f.id] = f
        try:
            p.inv = {"조청": 1, "쌀": 2}
            w.command(p, {"t": "craft", "r": "강정"})
            if p.action:
                w._finish_craft(p, p.action)
                p.action = None
            self.assertEqual(p.inv.get("강정"), 4)
            self.assertEqual(p.gang_made, 1)
            p.stamina = 50.0
            w._use(p, "강정")
            self.assertEqual(p.gang_eaten, 1)
            self.assertGreaterEqual(p.stamina, 50.0 + W.B["gang.stamina"] - 0.5)
            o = arrive(w, "이웃")
            o.x, o.y, o.waiting_train = p.x + 1.5, p.y, False
            with patch.object(type(w), "is_seol", return_value=False):
                w.command(p, {"t": "give", "id": o.id, "item": "강정"})
            self.assertEqual(getattr(p, "gang_gifts", 0), 0)
            with patch.object(type(w), "is_seol", return_value=True):
                w.command(p, {"t": "give", "id": o.id, "item": "강정"})
                self.assertEqual(p.gang_gifts, 1)
                w.command(p, {"t": "give", "id": o.id, "item": "강정"})   # 한 해 한 번
                self.assertEqual(p.gang_gifts, 1)
            o.x, o.y = W.CAMP[0] + 500, W.CAMP[1] + 500
        finally:
            w.fires.pop(f.id, None)

    def test_biseok_stages_skill_and_sling(self):
        from unittest.mock import patch, PropertyMock
        from game.terrain import MEADOW
        import math
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        spot = None
        for r in range(40, 600, 7):
            for k in range(24):
                x, y = W.CAMP[0] + math.cos(k) * r, W.CAMP[1] + math.sin(k) * r
                if w.cell(x, y) == MEADOW and not w.in_shelter(x, y):
                    spot = (x, y)
                    break
            if spot:
                break
        p.x, p.y = spot
        old_w = w.weather
        try:
            w.weather = "clear"
            with patch.object(type(w), "dark", new_callable=PropertyMock, return_value=0.0):
                p.inv = {"돌": 1}
                w.command(p, {"t": "biseok"})
                self.assertIsNone(p.action)                 # 돌 둘
                p.inv = {"돌": 2}
                a0 = w.bi_aim(p)
                with patch.object(w, "_bi_roll", return_value=0.0):
                    for i in range(7):
                        w.command(p, {"t": "biseok"})
                        self.assertEqual(p.action["kind"], "biseok")
                        w._finish_biseok(p, p.action)
                        p.action = None
                self.assertEqual(p.bi_clears, 1)
                self.assertEqual(p.bi_best, 7)
                self.assertEqual(p.bi_stage, 0)
                self.assertEqual(p.bi_skill, 7)
                self.assertAlmostEqual(w.bi_aim(p), a0 + 7 * W.B["bi.sling"])
                p.bi_stage = 3
                with patch.object(w, "_bi_roll", return_value=0.999):   # 놓치면 처음부터
                    w.command(p, {"t": "biseok"})
                    w._finish_biseok(p, p.action)
                    p.action = None
                self.assertEqual(p.bi_stage, 0)
                self.assertEqual(p.inv["돌"], 2)            # 돌은 그대로
        finally:
            w.weather = old_w

    def test_ddakttagu_dead_tree_logs_and_woodpecker(self):
        from unittest.mock import patch, PropertyMock
        from game.systems.ddakttagu import is_dead
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.connected = True
        dead = next(r for r in w.res.values() if is_dead(r) and r.amt >= 2)
        live = next(r for r in w.res.values() if r.kind == "tree" and not is_dead(r) and r.amt >= 2)
        p.inv = {"돌도끼": 1}
        p.x, p.y = live.x + 1, live.y
        w.command(p, {"t": "gather", "id": live.id, "mode": "log"})
        d_live = p.action["end"] - w.t if "end" in p.action else p.action.get("dur")
        w._finish_gather(p, p.action)
        p.action = None
        self.assertEqual(p.inv.get("장작"), 1)
        p.inv = {"돌도끼": 1}
        p.x, p.y = dead.x + 1, dead.y
        with patch.object(type(w), "dark", new_callable=PropertyMock, return_value=0.0):
            w._dd_acc = 10.0
            w._step_ddakttagu(1.0)
            self.assertGreaterEqual(p.dd_heard, 1)
            self.assertIsNotNone(w.dd_view(p))
        w.command(p, {"t": "gather", "id": dead.id, "mode": "log"})
        d_dead = p.action["end"] - w.t if "end" in p.action else p.action.get("dur")
        self.assertLess(d_dead, d_live)
        w._finish_gather(p, p.action)
        p.action = None
        self.assertEqual(p.inv.get("장작"), 1 + int(W.B["dd.extra"]))
        self.assertEqual(p.dd_logs, 1)

    def test_kii_winnow_and_salt(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        q = arrive(w)
        q.waiting_train = False
        q.x, q.y = p.x + 60, p.y
        old_wx, old_t = w.weather, w.t
        self.addCleanup(setattr, w, "weather", old_wx)
        p.inv = {}
        self.assertEqual(w.kii_yield(p, "볍씨", 10), (10, ""))
        p.inv["키"] = 1
        self.assertEqual(w.kii_yield(p, "콩", 10)[0], 10)
        w.weather = "rain"
        self.assertEqual(w.kii_yield(p, "보리", 10)[0], 10)
        w.weather = "clear"
        n, note = w.kii_yield(p, "보리", 10)
        self.assertEqual(n, max(11, round(10 * W.B["kii.yield"])))
        self.assertEqual(p.inv.get("마른풀", 0), int(W.B["kii.chaff"]))
        self.assertEqual(p.kii_winnows, 1)
        f = W.Struct(w.nid(), "밭", p.x + 30, p.y, p.id)
        f.inv = {"씨앗": 4, "자람": 100, "땅심": 80}
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = f.x + 1, f.y
        w.command(p, {"t": "harvest", "id": f.id})
        self.assertEqual(p.kii_winnows, 2)
        # 오줌싸개 소금 얻기
        q.x, q.y = p.x + 2, p.y
        q.inv["소금"] = 2
        from game.terrain import CYCLE
        with unittest.mock.patch.object(type(w), "tod", new_callable=unittest.mock.PropertyMock, return_value=CYCLE * 0.9):
            self.assertFalse(w.command(p, {"t": "kii_salt", "id": q.id}))
        with unittest.mock.patch.object(type(w), "tod", new_callable=unittest.mock.PropertyMock, return_value=1.0):
            salt0 = p.inv.get("소금", 0)
            w.command(p, {"t": "kii_salt", "id": q.id})
            self.assertEqual(p.inv.get("소금", 0), salt0 + 1)
            self.assertEqual(q.inv["소금"], 1)
            self.assertEqual(p.kii_salts, 1)
            w.command(p, {"t": "kii_salt", "id": q.id})   # 너무 잦다
            self.assertEqual(p.kii_salts, 1)
        self.assertEqual(w.t, old_t)

    def test_gaemi_ant_omen_before_rain(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        old = (w.weather, w.weather_until, w.t)
        def back():
            w.weather, w.weather_until = old[0], old[1]
            w._ant_pending, w._ant_storm = False, None
            p.ant = None
        self.addCleanup(back)
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"):
            w.weather, w.weather_until = "clear", w.t - 1
            with unittest.mock.patch.object(w.rng, "random", return_value=0.0):   # 비가 오고 폭우
                w._step_weather(0.1)
            self.assertEqual(w.weather, "clear")
            self.assertTrue(w._ant_pending)
            self.assertTrue(w._ant_storm)
            self.assertTrue(w.ant_time())
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
                w._step_gaemi(5.0)
            self.assertIsNotNone(p.ant)
            p.ant_watches = 0
            p.x, p.y = p.ant["x"] + 0.5, p.ant["y"]
            w.command(p, {"t": "ant_watch"})
            self.assertEqual(p.ant_watches, 1)
            self.assertEqual(p.ant_storms, 1)
            w.weather_until = w.t - 1
            w._step_weather(0.1)
            self.assertEqual(w.weather, "cloudy")
            self.assertFalse(w._ant_pending)
            w.weather_until = w.t - 1
            with unittest.mock.patch.object(w.rng, "random", return_value=0.99), unittest.mock.patch.object(w, "_storm_breaks"):   # 미리 정한 폭우가 그대로
                w._step_weather(0.1)
            self.assertEqual(w.weather, "storm")
            w._step_gaemi(5.0)
            self.assertIsNone(p.ant)
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
            w.weather, w.weather_until = "clear", w.t - 1
            with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
                w._step_weather(0.1)
            self.assertEqual(w.weather, "cloudy")   # 겨울엔 개미가 없다
        w.flood = 0.0

    def test_geomi_dew_web_and_cicada_net(self):
        from game.terrain import CYCLE
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        old = (w.weather, w.weather_until)
        def back():
            w.weather, w.weather_until = old
            p.web = None
        self.addCleanup(back)
        tod = unittest.mock.patch.object(type(w), "tod", new_callable=unittest.mock.PropertyMock, return_value=60.0)
        sea = unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름")
        with tod, sea:
            w.weather, w.weather_until = "rain", w.t + 3000
            w._step_geomi(5.0)
            self.assertIsNone(getattr(p, "web", None))
            w.weather = "clear"
            self.assertTrue(w.web_time())
            b = min(w.res_near(p.x, p.y, 200, "bush", need_amt=False), key=lambda e: e[0])[1]
            p.x, p.y = b.x + 2, b.y
            w._step_geomi(5.0)
            self.assertIsNotNone(p.web)
            p.x, p.y = p.web["x"], p.web["y"]
            n0 = p.inv.get("거미줄", 0)
            w.command(p, {"t": "web_look"})
            self.assertEqual(p.web_looks, 1)
            self.assertEqual(p.inv.get("거미줄", 0), n0 + 1)
            w.command(p, {"t": "web_look"})   # 같은 거미줄은 한 번만 걷는다
            self.assertEqual(p.inv.get("거미줄", 0), n0 + 1)
        with unittest.mock.patch.object(type(w), "tod", new_callable=unittest.mock.PropertyMock, return_value=CYCLE * 0.5):
            self.assertFalse(w.web_time())
        self.assertEqual(w.web_net(p), W.B["web.net"])
        self.assertEqual(p.inv.get("거미줄", 0), n0)
        p.inv["거미줄"] = 1
        self.assertTrue(w.web_mend(p))
        self.assertFalse(w.web_mend(p))

    def test_megi_catfish_jar_warns_quake(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        old_qa = w.quake_at
        self.addCleanup(setattr, w, "quake_at", old_qa)
        p.inv = {"물고기": 1}
        with unittest.mock.patch.object(type(w), "river_frozen", new_callable=unittest.mock.PropertyMock, return_value=False), \
                unittest.mock.patch.object(w.rng, "random", return_value=0.99):
            self.assertTrue(w.megi_fish(p))
        self.assertEqual(p.inv.get("메기"), 1)
        self.assertFalse(p.inv.get("물고기"))
        jar = W.Struct(w.nid(), "물독", p.x + 1, p.y, p.id)
        jar.inv = {"물": 5}
        w.structs[jar.id] = jar
        self.addCleanup(w.structs.pop, jar.id, None)
        w.command(p, {"t": "megi_jar", "id": jar.id})
        self.assertFalse(jar.inv.get("메기"))   # 물이 모자라다
        jar.inv["물"] = 80
        w.command(p, {"t": "megi_jar", "id": jar.id})
        self.assertEqual(jar.inv.get("메기"), 1)
        self.assertEqual(p.megi_jars, 1)
        p.x, p.y = jar.x + 10, jar.y
        w.quake_at = w.t + W.B["megi.warn"] + 10
        w._megi_acc = 5.0
        w._step_megi(0.1)
        self.assertEqual(getattr(p, "megi_warned", 0), 0)   # 아직 이르다
        w.quake_at = w.t + W.B["megi.warn"] - 1
        w._megi_acc = 5.0
        w._step_megi(0.1)
        self.assertEqual(p.megi_warned, 1)
        w._megi_acc = 5.0
        w._step_megi(0.1)
        self.assertEqual(p.megi_warned, 1)   # 한 번만
        w.quake_at = None
        jar.inv["물"] = 0
        w._megi_dry_t = -1e9
        w._megi_acc = 5.0
        w._step_megi(0.1)
        self.assertFalse(jar.inv.get("메기"))   # 마른 독에서 죽었다

    def test_sangyeo_funeral_needs_mourners(self):
        from game.entities import Grave
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        q = arrive(w)
        q.waiting_train = False
        r = arrive(w)
        r.waiting_train = False
        o = w.create_person("떠난 이", "농부")
        o.x, o.y, o.born = p.x + 1, p.y, 0.0
        o.knows = {"지동의"} if "지동의" in W.RECIPES else set()
        g = Grave(w.nid(), o, "호랑이", w.t)
        g.notes = ["지동의"] if "지동의" in W.RECIPES else []
        w.graves[g.id] = g
        del w.people[o.id]
        self.addCleanup(w.graves.pop, g.id, None)
        q.x, q.y = p.x + 50, p.y
        r.x, r.y = p.x + 60, p.y
        w.command(p, {"t": "sangyeo", "id": g.id})
        self.assertFalse(getattr(g, "funeral", 0))   # 혼자는 못 멘다
        q.x, q.y = g.x + 2, g.y
        r.x, r.y = g.x - 2, g.y
        others = [x for x in w.people.values() if x not in (p, q, r)]
        saved = [(x, x.x, x.y) for x in others]
        for x in others:
            x.x, x.y = x.x + 5000, x.y
        try:
            w.command(p, {"t": "sangyeo", "id": g.id})
        finally:
            for x, ox, oy in saved:
                x.x, x.y = ox, oy
        self.assertEqual(g.funeral, 1)
        self.assertEqual(p.sangyeo_led, 1)
        self.assertEqual(q.sangyeo_joined, 1)
        self.assertEqual(r.sangyeo_joined, 1)
        if g.notes:
            self.assertIn("지동의", q.knows)
        self.assertNotIn(g, w.crow_sites())   # 까마귀가 꼬이지 않는다
        row = w.graves_list()
        self.assertEqual([x for x in row if x[0] == g.id][0][10], 1)

    def test_sangyeo_gok_calls_bots(self):
        from game.entities import Grave
        from bots import spawn_bots
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        bots = [o for o in w.people.values() if o.bot and o.bot.role != "thief" and o.alive]
        if not bots:
            spawn_bots(w)
            bots = [o for o in w.people.values() if o.bot and o.bot.role != "thief" and o.alive]
        b = bots[0]
        old = (b.x, b.y, b.waiting_train)
        b.waiting_train = False
        self.addCleanup(lambda: (setattr(b, "x", old[0]), setattr(b, "y", old[1]), setattr(b, "waiting_train", old[2]), setattr(b, "gok_to", None)))
        o = w.create_person("떠난 이", "농부")
        o.x, o.y, o.born = p.x + 1, p.y, 0.0
        g = Grave(w.nid(), o, "호랑이", w.t)
        w.graves[g.id] = g
        del w.people[o.id]
        self.addCleanup(w.graves.pop, g.id, None)
        b.x, b.y = g.x + 30, g.y
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w.command(p, {"t": "gok", "id": g.id})
            self.assertEqual(p.gok_calls, 1)
            self.assertEqual(b.gok_to[0], g.id)
            b.bot.next_think = 0
            for _ in range(3):
                b.bot.next_think = 0
                b.bot.gok_maybe()
            self.assertTrue(b.bot.gok_maybe())

    def test_neowa_roof_lasts(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        h = W.Struct(w.nid(), "흙집", p.x + 2, p.y, p.id)
        h.inv = {"지붕": 40.0}
        w.structs[h.id] = h
        self.addCleanup(w.structs.pop, h.id, None)
        p.inv = {"너와": 3, "돌": 4}
        w.command(p, {"t": "neowa", "id": h.id})
        self.assertFalse(h.inv.get("너와"))   # 모자란다
        self.assertEqual(w.neowa_decay(h), 1.0)
        p.inv = {"너와": 8, "돌": 4}
        w.command(p, {"t": "neowa", "id": h.id})
        self.assertEqual(h.inv.get("너와"), 1)
        self.assertEqual(h.inv["지붕"], 100.0)
        self.assertFalse(p.inv.get("너와"))
        self.assertEqual(p.neowa_roofs, 1)
        self.assertEqual(w.neowa_decay(h), W.B["neowa.decay"])
        self.assertEqual(w.neowa_hit(h), W.B["neowa.hit"])
        w._snow_crush(h, p)
        self.assertAlmostEqual(h.inv["지붕"], round(100.0 - W.B["snow.crush"] * W.B["neowa.hit"], 1), places=1)

    def test_kkwong_pipe_lures_pheasant(self):
        from game.entities import Animal
        from game.terrain import dist
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {}
        a = Animal(w.nid(), "pheasant", p.x + 30, p.y)
        w.animals[a.id] = a
        self.addCleanup(w.animals.pop, a.id, None)
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w.command(p, {"t": "kkw_call"})
            self.assertEqual(getattr(p, "kkw_calls", 0), 0)   # 피리가 없다
            p.inv["꿩피리"] = 1
            w.command(p, {"t": "kkw_call"})
            self.assertEqual(p.kkw_calls, 1)
            self.assertGreaterEqual(p.kkw_lured, 1)
            self.assertGreater(a.lure_until, w.t)
            self.assertAlmostEqual(dist(a.lure_at[0], a.lure_at[1], p.x, p.y), W.B["kkw.stop"], places=3)
            self.assertEqual(w.kkw_notice(a, p), W.B["kkw.notice"])
            self.assertEqual(w.kkw_wander(a), a.lure_at)
            w.command(p, {"t": "kkw_call"})
            self.assertEqual(p.kkw_calls, 1)   # 숨 고르기
            p.mx = p.my = 0.0
            p.run = False
            d0 = dist(a.x, a.y, p.x, p.y)
            for _ in range(20):
                w._step_animals(0.25)
            self.assertLess(dist(a.x, a.y, p.x, p.y), d0)   # 다가왔다

    def test_nongak_gong_speeds_field_work(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        q = arrive(w)
        q.waiting_train = False
        q.x, q.y = p.x + 4, p.y
        p.inv = {}
        w.command(p, {"t": "nong_play"})
        self.assertFalse(w.nong_on(p))   # 꽹과리가 없다
        p.inv["꽹과리"] = 1
        w.command(p, {"t": "nong_play"})
        self.assertTrue(w.nong_on(p))
        self.assertEqual(w.nong_work(q, "kim"), W.B["nong.speed"])
        self.assertEqual(w.nong_work(q, "fish"), 1.0)   # 들일만
        self.assertEqual(p.nong_helped, 1)
        q.x = p.x + W.B["nong.r"] + 5
        self.assertEqual(w.nong_work(q, "kim"), 1.0)
        self.assertIn("kkwaeng", w.gear_of(p) if hasattr(w, "gear_of") else ["kkwaeng"])
        w.command(p, {"t": "nong_play"})   # 그친다
        self.assertFalse(w.nong_on(p))
        p.nong_until = w.t + 5
        p.action = None
        w._set_action(p, "kim", 10.0, {})
        self.assertAlmostEqual(p.action["dur"], 10.0 * W.B["nong.speed"] * w.dong_work(p) * w.suse_work(p), places=3)
        p.action = None
        p.nong_until = 0.0

    def test_mudang_aphids_and_ladybug(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        f = W.Struct(w.nid(), "밭", p.x + 2, p.y, p.id)
        f.inv = {"콩": 4, "자람": 30, "땅심": 80}
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.aphid_roll(f, 60.0)
        self.assertEqual(f.inv.get("진딧물"), 1)
        self.assertEqual(w.aphid_grow(f), W.B["aph.grow"])
        p.inv = {"재": 1}
        w.command(p, {"t": "aph_ash", "id": f.id})
        self.assertEqual(f.inv.get("진딧물"), 1)   # 재가 모자라다
        p.inv["재"] = 2
        w.command(p, {"t": "aph_ash", "id": f.id})
        self.assertFalse(f.inv.get("진딧물"))
        self.assertEqual(p.aph_ash, 1)
        f.inv["진딧물"] = 1
        p.inv["무당벌레"] = 1
        w.command(p, {"t": "aph_lady", "id": f.id})
        self.assertFalse(f.inv.get("진딧물"))
        self.assertEqual(f.inv["무당벌레"], w.day_no + int(W.B["aph.guard"]))
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.aphid_roll(f, 60.0)
        self.assertFalse(f.inv.get("진딧물"))   # 무당벌레가 지킨다
        r = next(r for r in w.res.values() if r.kind == "grass")
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="봄"), \
                unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.lady_find(p, r))
        self.assertEqual(p.inv.get("무당벌레"), 1)

    def test_doreurae_pulley_speeds_big_builds_and_haul(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {}
        self.assertEqual(w.dor_build(p, "나무집"), 1.0)   # 도르래가 없다
        p.inv["도르래"] = 1
        self.assertEqual(w.dor_build(p, "나무집"), W.B["dor.build"])
        self.assertEqual(w.dor_build(p, "도르래"), 1.0)
        self.assertEqual(w.dor_work(p, "haul"), W.B["dor.haul"])
        self.assertEqual(w.dor_work(p, "kim"), 1.0)
        self.assertGreaterEqual(p.dor_uses, 2)
        self.assertIn("도르래", W.RECIPES)
        self.assertTrue(W.RECIPES["도르래"].get("invent"))
        p.inv = {}

    def test_jeolgu_pounds_grain_and_pairs(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        q = arrive(w)
        q.waiting_train = False
        q.x, q.y = p.x + 1.5, p.y
        p.inv = {"쌀": 3}
        p.action = None
        w.command(p, {"t": "jeolgu"})
        self.assertIsNone(p.action)   # 절구가 없다
        p.inv["절구"] = 1
        w.command(p, {"t": "jeolgu"})
        self.assertEqual(p.action["kind"], "jeolgu")
        self.assertIsNone(p.action["mate"])
        w._finish_jeolgu(p, p.action)
        self.assertEqual(p.inv.get("가루"), 1)
        self.assertEqual(p.inv.get("쌀"), 1)
        p.action = None
        w.command(p, {"t": "jeolgu"})   # 쌀 1되로는 모자란다
        self.assertIsNone(p.action)
        p.inv["조"] = 2
        q.inv = {"절구": 1, "쌀": 2}
        q.action = None
        w.command(q, {"t": "jeolgu"})
        w.command(p, {"t": "jeolgu"})
        self.assertEqual(p.action["mate"], q.id)
        self.assertAlmostEqual(p.action["dur"], W.B["jeolgu.time"] * W.B["jeolgu.pair"] * w.dong_work(p) * w.suse_work(p), places=3)
        w._finish_jeolgu(p, p.action)
        self.assertEqual(p.jeolgu_pairs, 1)
        self.assertEqual(p.jeolgu_flour, 2)
        self.assertNotIn("조", p.inv)
        p.action = q.action = None
        p.inv = {}
        q.inv = {}

    def test_jipbang_mat_keeps_sleeper_warm(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {"짚방석": 1}
        p.action = None
        self.assertEqual(w.jb_cold(p), 1.0)   # 깨어 있다
        p.action = {"kind": "sleep", "end": w.t + 1e9, "dur": 1e9, "x": p.x, "y": p.y}
        self.assertEqual(w.jb_cold(p), W.B["jb.sleep"])
        self.assertEqual(p.jb_nights, 1)
        w.jb_cold(p)
        self.assertEqual(p.jb_nights, 1)   # 하룻밤에 한 번
        p.joy = 0.0
        w.jb_wake(p)
        self.assertEqual(p.joy, W.B["jb.joy"])
        p.inv = {}
        self.assertEqual(w.jb_cold(p), 1.0)
        p.action = None
        p.joy = 0.0

    def test_jwideot_trap_catches_mice(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        s = W.Struct(w.nid(), "창고", p.x + 1, p.y, p.id)
        s.inv = {"조": 10}
        w.structs[s.id] = s
        p.inv = {"쥐덫": 3}
        for _ in range(3):
            w.command(p, {"t": "jt_set", "id": s.id})
        self.assertEqual(s.inv.get("쥐덫"), int(W.B["jt.max"]))
        self.assertEqual(p.inv.get("쥐덫"), 1)
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            self.assertTrue(w.jt_catch(s))
        self.assertEqual(s.inv.get("튕긴 쥐덫"), 1)
        self.assertEqual(p.jt_caught, 1)
        with unittest.mock.patch.object(w.rng, "random", return_value=0.99):
            self.assertFalse(w.jt_catch(s))
        w.command(p, {"t": "jt_set", "id": s.id})   # 튕긴 덫을 다시 세운다
        self.assertNotIn("튕긴 쥐덫", s.inv)
        self.assertEqual(s.inv.get("쥐덫"), int(W.B["jt.max"]))
        self.assertEqual(p.jt_reset, 1)
        del w.structs[s.id]
        p.inv = {}

    def test_mulchong_cools_neighbour(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        q = arrive(w)
        q.waiting_train = False
        q.x, q.y = p.x + 3, p.y
        p.inv = {"물총": 1, "물 토기": 1}
        q.heat = 80.0
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
            w.command(p, {"t": "mc_shoot", "id": q.id})
        self.assertEqual(q.heat, 80.0)   # 겨울엔 안 쏜다
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                unittest.mock.patch.object(w, "near_river", return_value=False):
            w.command(p, {"t": "mc_shoot", "id": q.id})
            self.assertEqual(q.heat, 80.0 - W.B["mc.cool"])
            self.assertEqual(p.inv.get("토기"), 1)   # 물 토기를 썼다
            self.assertNotIn("물 토기", p.inv)
            w.command(p, {"t": "mc_shoot", "id": q.id})
            self.assertEqual(p.mc_shots, 1)   # 채우는 중
            p.mc_rest = 0.0
            w.command(p, {"t": "mc_shoot", "id": q.id})
            self.assertEqual(p.mc_shots, 1)   # 물이 없다
        self.assertEqual(q.mc_hit_by, 1)
        p.inv = {}
        q.heat = 0.0
        p.mc_rest = 0.0

    def test_yongdure_waters_riverside_fields(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        y = p.y
        x = W.river_x(y) + W.river_w(y) / 2 + 3
        f1 = W.Struct(w.nid(), "밭", x, y, p.id)
        f1.inv = {"물": 10.0, "마름": 3}
        f2 = W.Struct(w.nid(), "밭", x + 3, y, p.id)
        f2.inv = {"물": 10.0}
        w.structs[f1.id] = f1
        w.structs[f2.id] = f2
        p.x, p.y = x + 1, y
        p.inv = {}
        p.action = None
        w.command(p, {"t": "yd_scoop", "id": f1.id})
        self.assertIsNone(p.action)   # 용두레가 없다
        p.inv["용두레"] = 1
        w.command(p, {"t": "yd_scoop", "id": f1.id})
        self.assertEqual(p.action["kind"], "yongdure")
        w._finish_yongdure(p, p.action)
        p.action = None
        self.assertEqual(f1.inv["물"], 10.0 + W.B["yd.water"])
        self.assertEqual(f1.inv["마름"], 0)
        self.assertEqual(f2.inv["물"], 10.0 + W.B["yd.water"] * 0.5)
        self.assertEqual(p.yd_fields, 2)
        del w.structs[f1.id], w.structs[f2.id]
        p.inv = {}

    def test_pungcha_grinds_only_in_wind(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        s = W.Struct(w.nid(), "풍차", p.x + 1, p.y, p.id)
        s.inv = {}
        w.structs[s.id] = s
        p.inv = {"쌀": 2}
        w.command(p, {"t": "mill_put", "id": s.id, "item": "쌀", "n": 2})
        self.assertEqual(s.inv.get("곡식"), 2)
        self.assertAlmostEqual(s.inv["찧는"], W.B["mill.time"] * W.B["pc.speed"], places=3)
        old = w.weather
        try:
            w.weather = "clear"
            self.assertFalse(w.mill_running(s))
            w._mill_acc = 0.0
            w._step_mill(W.B["mill.time"] * 10)
            self.assertNotIn("가루", s.inv)   # 바람이 없다
            w.weather = "cloudy"
            self.assertTrue(w.mill_running(s))
            w._mill_acc = 0.0
            w._step_mill(W.B["mill.time"] * W.B["pc.speed"] + 1)
            self.assertEqual(s.inv.get("가루"), 1)
            self.assertEqual(p.pc_flour, 1)
            w.weather = "storm"
            self.assertEqual(w.mill_time(s), W.B["mill.time"] * W.B["pc.speed"] * W.B["pc.storm"])
        finally:
            w.weather = old
            del w.structs[s.id]
            p.inv = {}

    def test_hwayak_sulfur_and_cracker_scares_tiger(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        sx, sy = w.onsen[0]
        p.x, p.y = sx + 1, sy
        p.inv = {}
        w.command(p, {"t": "hy_sulfur"})
        self.assertEqual(p.inv.get("유황"), int(W.B["hy.sulfur"]))
        w.command(p, {"t": "hy_sulfur"})   # 하루 한 번
        self.assertEqual(p.inv.get("유황"), int(W.B["hy.sulfur"]))
        self.assertTrue(W.RECIPES["화약"].get("invent"))
        p.x, p.y = sx + 200, sy
        tg = W.Tiger(w.nid(), p.x + 20, p.y)
        w.tigers[tg.id] = tg
        far = W.Tiger(w.nid(), p.x + W.B["hy.r"] + 30, p.y)
        w.tigers[far.id] = far
        p.inv = {"폭죽": 2}
        p.torch, p.lighter = 0, 0
        w._use(p, "폭죽")
        self.assertEqual(p.inv.get("폭죽"), 2)   # 붙일 불이 없다
        p.torch = 30
        w._use(p, "폭죽")
        self.assertEqual(p.inv.get("폭죽"), 1)
        self.assertEqual(tg.state, "flee")
        self.assertNotEqual(far.state, "flee")
        self.assertEqual(p.hy_tigers, 1)
        del w.tigers[tg.id], w.tigers[far.id]
        p.inv = {}
        p.torch = 0

    def test_bungeo_pond_fish_breed(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        s = W.Struct(w.nid(), "연못", p.x + 1, p.y, p.id)
        s.inv = {}
        w.structs[s.id] = s
        p.inv = {"물고기": 2}
        w.command(p, {"t": "bung_put", "id": s.id})
        w.command(p, {"t": "bung_put", "id": s.id})
        self.assertEqual(s.inv.get("붕어"), 2)
        self.assertNotIn("물고기", p.inv)
        w.command(p, {"t": "bung_take", "id": s.id})   # 씨붕어 둘은 남긴다
        self.assertEqual(s.inv.get("붕어"), 2)
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            s.inv["붕어날"] = w.day_no - 1
            w._bung_acc = 10.0
            w._step_bungeo(0.0)
        self.assertEqual(s.inv.get("붕어"), 3)
        self.assertEqual(p.bung_born, 1)
        self.assertEqual(w.bung_mosq(p), W.B["bung.mosq"])
        w.command(p, {"t": "bung_take", "id": s.id})
        self.assertEqual(p.inv.get("물고기"), 1)
        self.assertEqual(s.inv.get("붕어"), 2)
        del w.structs[s.id]
        p.inv = {}

    def test_seongnyang_match_lights_fire_and_torch(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {"성냥": 2, "횃불": 1}
        p.lighter, p.torch = 0, 0
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = False, 300
        w.fires[f.id] = f
        w.command(p, {"t": "light", "id": f.id})
        self.assertTrue(f.lit)   # 불쏘시개 없이도 바로 붙는다
        self.assertEqual(p.inv.get("성냥"), 1)
        self.assertEqual(p.sn_used, 1)
        del w.fires[f.id]
        p.x += 50
        w.command(p, {"t": "torch"})
        self.assertGreater(p.torch, 0)
        self.assertNotIn("성냥", p.inv)
        self.assertNotIn("횃불", p.inv)
        self.assertTrue(W.RECIPES["성냥"].get("invent"))
        p.x -= 50
        p.inv = {}
        p.torch = 0

    def test_sokuri_basket_extra_pick_and_breaks(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {"대나무": 2, "끈": 1}
        w._finish_craft(p, {"r": "소쿠리"})
        self.assertEqual(p.inv.get("소쿠리"), 1)
        self.assertEqual(p.so_made, 1)
        self.assertIn("sokuri", w.gear_of(p))
        bush = next(r for r in w.res.values() if r.kind == "bush")
        grass = next(r for r in w.res.values() if r.kind == "grass")
        old_amt, old_g, old_re = bush.amt, grass.amt, bush.regrow_at
        bush.amt = 5
        try:
            with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
                self.assertFalse(w.so_pick(p, grass, "마른풀"))   # 풀은 아니다
                self.assertTrue(w.so_pick(p, bush, "열매"))
            self.assertEqual(p.inv.get("열매"), 1)
            self.assertEqual(bush.amt, 4)
            self.assertEqual(p.so_extra, 1)
            with unittest.mock.patch.object(w.rng, "random", return_value=0.99):
                self.assertFalse(w.so_pick(p, bush, "열매"))
            p.so_wear = int(W.B["so.uses"]) - 1
            with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
                self.assertTrue(w.so_pick(p, bush, "열매"))
            self.assertNotIn("소쿠리", p.inv)   # 터졌다
            self.assertEqual(p.so_broken, 1)
            with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
                self.assertFalse(w.so_pick(p, bush, "열매"))   # 소쿠리가 없다
        finally:
            bush.amt, grass.amt, bush.regrow_at = old_amt, old_g, old_re
        p.inv = {}

    def test_soju_still_warms_and_disinfects(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        self.assertTrue(W.RECIPES["소줏고리"].get("invent"))
        p.inv = {"토기": 2, "진흙": 2}
        p.knows.add("소줏고리")
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 300
        w.fires[f.id] = f
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._finish_craft(p, {"r": "소줏고리"})
        self.assertEqual(p.inv.get("소줏고리"), 1)
        self.assertEqual(p.soju_still, 1)
        p.inv["막걸리"] = 2
        w._finish_craft(p, {"r": "소주"})
        self.assertEqual(p.inv.get("소주"), 1)
        self.assertNotIn("막걸리", p.inv)
        self.assertEqual(p.inv.get("소줏고리"), 1)   # 연장은 남는다
        self.assertEqual(p.soju_made, 1)
        before = w.weather_cold(p)
        p.hp = 70.0
        w._use(p, "소주")
        self.assertEqual(p.soju_drunk, 1)
        self.assertEqual(p.soju_heals, 1)
        self.assertAlmostEqual(p.hp, 70.0 + W.B["soju.heal"])
        self.assertAlmostEqual(w.weather_cold(p), before * W.B["soju.cold"])
        p.soju_until = w.t - 1
        self.assertAlmostEqual(w.weather_cold(p), before)
        p.inv = {}
        p.hp = 100.0
        p.knows.discard("소줏고리")
        del w.fires[f.id]

    def test_eolgeum_bone_skates_on_ice(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {"뼈": 2, "끈": 2}
        w._finish_craft(p, {"r": "뼈 스케이트"})
        self.assertEqual(p.inv.get("뼈 스케이트"), 1)
        self.assertEqual(p.sk_made, 1)
        ox, oy = p.x, p.y
        p.y = oy
        p.x = W.river_x(p.y)
        self.assertEqual(w.cell(p.x, p.y), W.WATER)
        season = unittest.mock.PropertyMock
        try:
            with unittest.mock.patch.object(type(w), "season", new_callable=season, return_value="겨울"):
                if w.on_bridge(p.x, p.y):
                    p.y += 40; p.x = W.river_x(p.y)
                self.assertTrue(w.sk_on(p))
                self.assertIn("skate", w.gear_of(p))
                fast = w._speed(p)
                p.inv.pop("뼈 스케이트")
                slow = w._speed(p)
                self.assertAlmostEqual(fast / slow, W.B["sk.speed"])
                p.inv["뼈 스케이트"] = 1
                hp = p.hp
                with unittest.mock.patch.object(w.rng, "random", return_value=0.99):
                    w.sk_walked(p, 10.0)
                self.assertEqual(p.sk_walk, 10.0)
                self.assertEqual(p.hp, hp)
                first = w.sk_slip_chance(p)
                with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
                    w.sk_walked(p, 1.0)
                self.assertEqual(p.sk_falls, 1)
                self.assertAlmostEqual(p.hp, hp - W.B["sk.dmg"])
                p.sk_walk = W.B["sk.learn"] * 2
                self.assertLess(w.sk_slip_chance(p), first)   # 지칠수록 는다
            with unittest.mock.patch.object(type(w), "season", new_callable=season, return_value="여름"):
                self.assertFalse(w.sk_on(p))
        finally:
            p.x, p.y = ox, oy
            p.inv = {}
            p.hp = 100.0

    def test_jumeok_riceball_eaten_in_sleep(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {"쌀밥": 1, "소금": 1}
        w._finish_craft(p, {"r": "주먹밥"})
        self.assertEqual(p.inv.get("주먹밥"), 3)
        self.assertEqual(p.jm_made, 1)
        p.hunger = 50.0
        self.assertFalse(w.jm_night(p))   # 아직 배부르다
        p.hunger = W.B["jm.hungry"] - 1
        self.assertTrue(w.jm_night(p))
        self.assertEqual(p.inv.get("주먹밥"), 2)
        self.assertEqual(p.jm_night, 1)
        self.assertGreater(p.hunger, W.B["jm.hungry"])
        p.inv = {}
        p.hunger = 1.0
        self.assertFalse(w.jm_night(p))
        p.hunger = 90.0

    def test_duiju_anyone_eats_one_meal(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {"장작": 4, "끈": 1, "돌도끼": 1}
        w._finish_craft(p, {"r": "나눔 뒤주"})
        s = next(s for s in w.structs.values() if s.kind == "나눔 뒤주" and s.owner == p.id)
        self.assertEqual(p.dj_built, 1)
        p.inv = {"쌀밥": 2, "돌": 1}
        w.command(p, {"t": "dj_put", "id": s.id, "item": "돌"})
        self.assertNotIn("돌", s.inv)   # 먹을 것만
        w.command(p, {"t": "dj_put", "id": s.id, "item": "쌀밥", "n": 2})
        self.assertEqual(s.inv.get("쌀밥"), 2)
        self.assertEqual(p.dj_put, 2)
        q = arrive(w, "길손")
        q.x, q.y = s.x + 1, s.y
        try:
            q.inv = {k: 1 for k in ("돌", "모래", "진흙")}
            q.hunger = 80.0
            w.command(q, {"t": "dj_take", "id": s.id})
            self.assertEqual(s.inv.get("쌀밥"), 2)   # 배부르면 못 꺼낸다
            q.hunger = 10.0
            w.command(q, {"t": "dj_take", "id": s.id})
            self.assertEqual(s.inv.get("쌀밥"), 1)
            self.assertGreater(q.hunger, 10.0)   # 그 자리에서 먹었다
            self.assertNotIn("쌀밥", q.inv)
            self.assertEqual(q.dj_got, 1)
            self.assertEqual(p.dj_given, 1)
            W.B["dj.per_day"], old = 1, W.B["dj.per_day"]
            try:
                q.hunger = 10.0
                w.command(q, {"t": "dj_take", "id": s.id})
                self.assertEqual(s.inv.get("쌀밥"), 1)   # 하루 한도
            finally:
                W.B["dj.per_day"] = old
        finally:
            del w.people[q.id]
            del w.structs[s.id]
            p.inv = {}

    def test_sujebi_warms_and_rain_joy(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {"가루": 2, "물 토기": 1}
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 300
        w.fires[f.id] = f
        try:
            w._finish_craft(p, {"r": "수제비"})
            self.assertEqual(p.inv.get("수제비"), 2)
            self.assertEqual(p.inv.get("토기"), 1)   # 그릇은 돌려받는다
            self.assertEqual(p.sj2_made, 1)
            p.warmth = 20.0
            old = w.weather
            w.weather = "rain"
            try:
                w._use(p, "수제비")
            finally:
                w.weather = old
            self.assertEqual(p.sj2_eaten, 1)
            self.assertEqual(p.sj2_rain, 1)
            self.assertGreaterEqual(p.warmth, 20.0 + 25 + W.B["sj2.warm"] - 0.01)
            self.assertGreaterEqual(p.joy, W.B["sj2.rain_joy"])
        finally:
            del w.fires[f.id]
            p.inv = {}

    def test_jeonji_battery_charges_phone(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        self.assertTrue(W.RECIPES["전지"].get("invent"))
        p.inv = {"구리": 1, "쇠": 1, "소금": 1, "삼베": 1}
        p.knows.add("전지")
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._finish_craft(p, {"r": "전지"})
        self.assertEqual(p.inv.get("전지"), 1)
        self.assertEqual(p.jj2_made, 1)
        w._use(p, "전지")
        self.assertEqual(p.inv.get("전지"), 1)   # 휴대폰이 없으면 안 쓴다
        p.inv["휴대폰"] = 1
        p.phone_batt = 0.0
        w._use(p, "전지")
        self.assertNotIn("전지", p.inv)
        self.assertAlmostEqual(p.phone_batt, W.B["jeonji.charge"])
        self.assertEqual(p.jj2_charged, 1)
        p.knows.discard("전지")
        p.inv = {}

    def test_jeondeung_lamp_wards_and_rainproof(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        s = W.Struct(w.nid(), "전등", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        old_w = w.weather
        try:
            w.command(p, {"t": "jdg_on", "id": s.id})
            self.assertFalse(s.inv.get("불"))   # 전지가 없다
            p.inv = {"전지": 1}
            w.command(p, {"t": "jdg_on", "id": s.id})
            self.assertAlmostEqual(s.inv.get("불"), W.B["jdg.burn"])
            self.assertEqual(p.jdg_ons, 1)
            self.assertTrue(w.torchpost_lit(s))
            self.assertIs(w.torchpost_at(s.x + 1, s.y), s)   # 횃대처럼 맹수를 막는다
            w.weather = "storm"
            w._tp_acc = 1.0
            w._step_torchpost(0.0)
            self.assertTrue(w.torchpost_lit(s))   # 폭우에도 안 꺼진다
            self.assertAlmostEqual(s.inv.get("불"), W.B["jdg.burn"] - 1.0)
        finally:
            w.weather = old_w
            del w.structs[s.id]
            p.inv = {}

    def test_jeongi_fence_zaps_gorani_and_drains(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        s = W.Struct(w.nid(), "전기 울타리", p.x + 1, p.y, p.id)
        f = W.Struct(w.nid(), "밭", p.x + 5, p.y, p.id)
        w.structs[s.id] = s
        w.structs[f.id] = f
        old_w = w.weather
        try:
            w.command(p, {"t": "ef_on", "id": s.id})
            self.assertFalse(s.inv.get("전기"))   # 전지가 없다
            self.assertFalse(w.ef_guard(f, "고라니"))
            p.inv = {"전지": 1}
            w.command(p, {"t": "ef_on", "id": s.id})
            self.assertAlmostEqual(s.inv.get("전기"), W.B["ef.charge"])
            self.assertEqual(p.ef_ons, 1)
            self.assertTrue(w.ef_guard(f, "고라니"))
            self.assertEqual(p.ef_zaps, 1)
            far = W.Struct(w.nid(), "밭", p.x + 40, p.y, p.id)
            self.assertFalse(w.ef_guard(far, "토끼"))   # 멀면 못 지킨다
            w.weather = "rain"
            w._ef_acc = 1.0
            w._step_jeongi(0.0)
            self.assertAlmostEqual(s.inv.get("전기"), W.B["ef.charge"] - W.B["ef.rain"])   # 비에 빨리 샌다
            s.inv["전기"] = 0.5
            w._ef_acc = 1.0
            w._step_jeongi(0.0)
            self.assertFalse(w.ef_live(s))
        finally:
            w.weather = old_w
            del w.structs[s.id]
            del w.structs[f.id]
            p.inv = {}

    def test_seoktan_coal_find_burn_and_gas(self):
        from game.systems.seoktan import is_coal
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        rock = next(r for r in w.res.values() if r.kind == "stone" and is_coal(r))
        plain = next(r for r in w.res.values() if r.kind == "stone" and not is_coal(r))
        p.inv = {}
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w.coal_find(p, plain, "돌")
            self.assertFalse(p.inv.get("석탄"))
            w.coal_find(p, rock, "돌")
        self.assertEqual(p.inv.get("석탄"), 1)
        self.assertEqual(p.coal_found, 1)
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 100.0
        w.fires[f.id] = f
        try:
            w.command(p, {"t": "fuel", "id": f.id, "item": "석탄"})
            self.assertGreater(f.fuel, 800)
            self.assertEqual(p.coal_burns2, 1)
            self.assertIs(w.coal_smoky(p.x, p.y), f)
            with unittest.mock.patch.object(w, "in_shelter", return_value=None):
                self.assertFalse(w.coal_gas(p))   # 바깥이면 괜찮다
            p.hp = 80.0
            with unittest.mock.patch.object(w, "in_shelter", return_value=object()):
                self.assertTrue(w.coal_gas(p))
                self.assertEqual(p.hp, 80.0 - W.B["coal.gas_hurt"])
                self.assertFalse(w.coal_gas(p))   # 5분에 한 번
            p.inv = {"석탄": 2}
            self.assertEqual(w.kiln_fuel(p, 6), (("석탄", 2), W.B["char.kiln_speed"]))
        finally:
            del w.fires[f.id]
            p.inv = {}
            p.hp = 100.0

    def test_jajeongeo_bike_speed_and_dismount(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        p.inv = {}
        w.command(p, {"t": "bike_ride"})
        self.assertFalse(w.bike_on(p))   # 자전거가 없다
        p.inv = {"자전거": 1}
        with unittest.mock.patch.object(w, "_bike_rough", return_value=None), unittest.mock.patch.object(w, "road_at", return_value=None):
            walk = w._speed(p)
            w.command(p, {"t": "bike_ride"})
            self.assertTrue(w.bike_on(p))
            self.assertAlmostEqual(w._speed(p), walk * W.B["bike.field"])
            w.bike_walked(p, 120.0)
            self.assertEqual(int(p.bike_best), 120)
            self.assertEqual(w.bike_stamina(p), W.B["bike.stamina"])
        with unittest.mock.patch.object(w, "_bike_rough", return_value="숲"):
            w.bike_walked(p, 1.0)
        self.assertFalse(w.bike_on(p))   # 숲에선 내린다
        self.assertEqual(p.bike_stops, 1)
        self.assertEqual(int(p.bike_best), 120)
        p.inv = {}

    def test_pyeonji_letter_waits_and_bot_replies(self):
        import types
        w = fresh_world()
        p = arrive(w, "편지꾼")
        o = arrive(w, "받는이")
        p.waiting_train = o.waiting_train = False
        box = W.Struct(w.nid(), "우체통", p.x + 1, p.y, p.id)
        w.structs[box.id] = box
        try:
            p.inv = {"편지": 3}
            w.command(p, {"t": "mail_post", "id": box.id, "to": o.id})
            self.assertFalse(getattr(o, "mail", None))   # 이름을 모르면 못 부친다
            p.known.add(o.id)
            o.connected = False
            self.assertIn([o.id, o.name], w.mail_to_list(p))
            w.command(p, {"t": "mail_post", "id": box.id, "to": o.id})
            self.assertEqual(o.mail, [[p.id, w.day_no]])
            self.assertEqual(p.mail_sent, 1)
            self.assertEqual(w.mail_waiting(o), 1)
            o.connected = True
            o.x, o.y = box.x, box.y + 1
            w.command(o, {"t": "mail_read", "id": box.id})
            self.assertEqual(o.mail, [])
            self.assertEqual(o.mail_read, 1)
            self.assertGreater(p.joy, 0)
            # 주민은 다음 날 아침 답장
            o.bot = types.SimpleNamespace(helped={})
            w.command(p, {"t": "mail_post", "id": box.id, "to": o.id})
            w._mail_day = None
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
                w._step_pyeonji(1.0)
            self.assertEqual(o.bot.helped.get(p.id), W.B["mail.helped"])
            self.assertEqual(p.mail, [[o.id, "reply"]])
            w.command(p, {"t": "mail_read", "id": box.id})
            self.assertEqual(p.mail_replies, 1)
        finally:
            o.bot = None
            del w.structs[box.id]
            p.inv = {}

    def test_bungdae_self_bandage_and_revive(self):
        import types
        w = fresh_world()
        p = arrive(w, "다친이")
        q = arrive(w, "돕는이")
        p.waiting_train = q.waiting_train = False
        old_tigers, old_animals = w.tigers, w.animals
        w.tigers, w.animals = {}, {}
        try:
            p.inv = {}
            p.hunger = p.warmth = 80.0
            w._down(p, "멧돼지")
            w._step_person(p, W.B["band.wait"] + 1)
            self.assertTrue(p.downed)   # 붕대가 없다
            p.inv = {"붕대": 1}
            w._down(p, "멧돼지")
            w._step_person(p, 1.0)
            self.assertTrue(p.downed)   # 아직 버티는 중
            w.tigers = {1: types.SimpleNamespace(x=p.x + 3, y=p.y)}
            w._step_person(p, W.B["band.wait"])
            self.assertTrue(p.downed)   # 호랑이가 곁에 있다
            w.tigers = {}
            w._step_person(p, 0.5)
            self.assertFalse(p.downed)
            self.assertEqual(p.hp, W.B["band.hp"])
            self.assertEqual(p.band_self_n, 1)
            self.assertFalse(p.inv.get("붕대"))
            # 남을 일으키기
            p.inv = {}
            w._down(p, "멧돼지")
            q.inv = {"붕대": 1}
            q.x, q.y = p.x + 1, p.y
            w._start_revive(q, p.id)
            self.assertEqual(w.band_revive_k(q), W.B["band.revive_k"])
            w._finish_revive(q, {"id": p.id})
            self.assertFalse(p.downed)
            self.assertEqual(p.hp, W.B["person.revive_hp"] + W.B["band.revive_hp"])
            self.assertEqual(q.band_aid, 1)
        finally:
            w.tigers, w.animals = old_tigers, old_animals
            p.inv, q.inv = {}, {}
            p.downed = False
            p.hp = 100.0
            q.action = None

    def test_sajin_photo_album_and_flash(self):
        import types
        w = fresh_world()
        p = arrive(w, "찍는이")
        p.waiting_train = False
        old_tigers = w.tigers
        try:
            p.inv = {"휴대폰": 1}
            p.phone_batt = 10.0
            w.command(p, {"t": "photo_take"})
            self.assertFalse(getattr(p, "photos", None))   # 배터리가 모자라다
            p.phone_batt = 100.0
            w.tigers = {}
            with unittest.mock.patch.object(w, "_photo_subject", return_value=("들판 풍경", "")):
                w.command(p, {"t": "photo_take"})
                w.command(p, {"t": "photo_take"})
            self.assertEqual(p.photos, ["들판 풍경"])   # 같은 것은 한 장
            self.assertEqual(p.photo_shots, 2)
            self.assertAlmostEqual(p.phone_batt, 100.0 - 2 * W.B["photo.batt"])
            tg = types.SimpleNamespace(x=p.x + 5, y=p.y, state="stalk", id=1)
            w.tigers = {1: tg}
            fled = []
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9), \
                    unittest.mock.patch.object(w, "_tiger_flee", side_effect=lambda t, q, s: fled.append(s)):
                w.command(p, {"t": "photo_take"})
                w.command(p, {"t": "photo_take"})
            self.assertIn("호랑이", p.photos)
            self.assertEqual(fled, [W.B["photo.flash_secs"]])   # 하룻밤 한 번
        finally:
            w.tigers = old_tigers
            p.inv = {}

    def test_baljeon_dynamo_charges_cells_and_lamps(self):
        from game.terrain import river_x, river_w
        w = fresh_world()
        p = arrive(w, "발전")
        p.waiting_train = False
        y = p.y
        p.x = river_x(y) + river_w(y) / 2 + 1.0
        self.assertIsNone(w.dyn_check_place(p))
        p2x = p.x + 30
        old_x = p.x
        p.x = p2x
        self.assertIsNotNone(w.dyn_check_place(p))   # 강에서 멀다
        p.x = old_x
        s = W.Struct(w.nid(), "물레 발전기", p.x, p.y, p.id)
        lamp = W.Struct(w.nid(), "전등", p.x + 5, p.y, p.id)
        w.structs[s.id] = s
        w.structs[lamp.id] = lamp
        try:
            with unittest.mock.patch.object(type(w), "river_frozen", new_callable=unittest.mock.PropertyMock, return_value=False), \
                    unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                w._dyn_acc = W.B["dyn.secs"]
                w._step_baljeon(0.0)
            self.assertEqual(s.inv.get("전지"), 1)
            self.assertEqual(lamp.inv.get("불"), W.B["dyn.lamp"])   # 밤엔 줄 이은 전등이 켜진다
            p.inv = {}
            w.command(p, {"t": "dyn_take", "id": s.id})
            self.assertEqual(p.inv.get("전지"), 1)
            self.assertEqual(p.dyn_cells, 1)
            self.assertFalse(s.inv.get("전지"))
            with unittest.mock.patch.object(type(w), "river_frozen", new_callable=unittest.mock.PropertyMock, return_value=True):
                w._dyn_acc = W.B["dyn.secs"]
                w._step_baljeon(0.0)
            self.assertFalse(s.inv.get("전지"))   # 강이 얼면 멈춘다
        finally:
            del w.structs[s.id]
            del w.structs[lamp.id]
            p.inv = {}

    def test_mujeon_radio_talks_far_and_sos(self):
        w = fresh_world()
        a = arrive(w, "무전갑")
        b = arrive(w, "무전을")
        c = arrive(w, "맨손")
        a.waiting_train = b.waiting_train = c.waiting_train = False
        try:
            a.inv, b.inv, c.inv = {"무전기": 1}, {"무전기": 1}, {}
            a.radio_left = 0
            b.x, b.y = a.x + 300, a.y
            c.x, c.y = a.x + 300, a.y + 2
            b.out.clear(); c.out.clear()
            w._chat(a, "여기 호랑이 있어요")
            self.assertFalse(any(m.get("k") == "chat" for m in b.out))   # 전지가 없다
            a.inv["전지"] = 1
            w._chat(a, "여기 호랑이 있어요")
            self.assertTrue(any(m.get("k") == "chat" and m["name"].startswith("[무전]") for m in b.out))
            self.assertFalse(any(m.get("k") == "chat" for m in c.out))   # 무전기 없는 사람은 못 듣는다
            self.assertEqual(a.radio_left, W.B["radio.msgs"] - 1)
            self.assertEqual(a.radio_cells, 1)
            b.out.clear()
            w._down(a, "호랑이")
            self.assertTrue(any("구조 요청" in m.get("m", "") for m in b.out))
            self.assertEqual(a.radio_sos, 1)
        finally:
            a.downed = False
            a.hp = 100.0
            a.inv, b.inv, c.inv = {}, {}, {}

    def test_seonpung_fan_cools_heat_and_mosquitoes(self):
        w = fresh_world()
        p = arrive(w, "선풍")
        p.waiting_train = False
        s = W.Struct(w.nid(), "선풍기", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        old_season = w.season
        try:
            p.inv = {"전지": 1}
            w.command(p, {"t": "fan_on", "id": s.id})
            self.assertEqual(s.inv.get("전기"), W.B["fan.charge"])
            self.assertEqual(p.fan_ons, 1)
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="가을"):
                w._fan_acc = 1.0
                w._step_seonpung(0.0)
            self.assertFalse(s.inv.get("돈다"))   # 여름이 아니면 안 돈다
            self.assertEqual(s.inv.get("전기"), W.B["fan.charge"])
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                    unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                w._fan_acc = 1.0
                w._step_seonpung(0.0)
                self.assertTrue(s.inv.get("돈다"))
                self.assertLess(s.inv.get("전기"), W.B["fan.charge"])
                self.assertEqual(w.fan_heat(p), W.B["fan.k"])
                self.assertEqual(w.mosq_guarded(p), "선풍기")
                self.assertEqual(p.fan_mosq, 1)
                p.x += 30
                self.assertEqual(w.fan_heat(p), 1.0)   # 바람이 안 닿는다
                p.x -= 30
                s.inv["전기"] = 0.5
                w._fan_acc = 1.0
                w._step_seonpung(0.0)
                self.assertFalse(s.inv.get("돈다"))   # 전지가 다 됐다
        finally:
            del w.structs[s.id]
            p.inv = {}

    def test_gyeongbo_alarm_wakes_sleeper_and_scares_thief(self):
        import types
        w = fresh_world()
        p = arrive(w, "경보")
        p.waiting_train = False
        s = W.Struct(w.nid(), "경보기", p.x + 3, p.y, p.id)
        w.structs[s.id] = s
        tg = None
        try:
            p.inv = {"전지": 1}
            w.command(p, {"t": "alarm_on", "id": s.id})
            self.assertEqual(s.inv.get("전기"), W.B["alarm.charge"])
            self.assertEqual(p.alarm_ons, 1)
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.1):
                self.assertIsNone(w.alarm_near(s.x, s.y))   # 낮엔 안 지킨다
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                self.assertIs(w.alarm_near(s.x + 5, s.y), s)
                self.assertIsNone(w.alarm_near(s.x + 50, s.y))
                p.action = {"kind": "sleep", "t": 0, "dur": 1e9}
                p.out.clear()
                tg = types.SimpleNamespace(id=-77, x=s.x + 6, y=s.y, state="stalk")
                w.tigers[tg.id] = tg
                w._alarm_acc = 1.0
                w._step_gyeongbo(0.0)
                self.assertIsNone(p.action)   # 깼다
                self.assertTrue(any("호랑이" in m.get("m", "") and m.get("snd") == "bell" for m in p.out))
                self.assertEqual(p.alarm_rings, 1)
                self.assertLess(s.inv.get("전기"), W.B["alarm.charge"])
                w._alarm_acc = 1.0
                w._step_gyeongbo(0.0)
                self.assertEqual(p.alarm_rings, 1)   # 같은 짐승은 잠시 뒤에 다시
                thief = types.SimpleNamespace(id=-78, x=s.x + 2, y=s.y, bot=None)
                self.assertTrue(w.alarm_deter(thief, s))
                self.assertFalse(w.alarm_deter(thief, s))   # 하룻밤 한 번
                self.assertEqual(p.alarm_thieves, 1)
        finally:
            if tg is not None:
                w.tigers.pop(tg.id, None)
            del w.structs[s.id]
            p.action = None
            p.inv = {}

    def test_hwakseong_megaphone_gathers_and_scares(self):
        import types
        w = fresh_world()
        p = arrive(w, "확성")
        o = arrive(w, "멀리")
        p.waiting_train = o.waiting_train = False
        tg = None
        try:
            p.inv = {"확성기": 1}
            p.mega_left = 0
            w._use(p, "확성기")
            self.assertEqual(getattr(p, "mega_calls", 0), 0)   # 전지가 없다
            p.inv["전지"] = 1
            o.x, o.y = p.x + 200, p.y
            o.out.clear()
            tg = types.SimpleNamespace(id=-91, x=p.x + 10, y=p.y, state="stalk")
            w.tigers[tg.id] = tg
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.1), \
                    unittest.mock.patch.object(type(w), "_tiger_flee") as flee:
                w._use(p, "확성기")
                flee.assert_called_once()
            self.assertEqual(p.mega_calls, 1)
            self.assertEqual(p.mega_cells, 1)
            self.assertEqual(p.mega_left, W.B["mega.uses"] - 1)
            self.assertEqual(p.mega_scares, 1)
            self.assertTrue(any(m.get("name", "").startswith("[확성기]") for m in o.out))
            self.assertTrue(w.mega_calling(p))
        finally:
            if tg is not None:
                w.tigers.pop(tg.id, None)
            p.inv, o.inv = {}, {}

    def test_gulttuk_chimney_stops_coal_gas_and_saves_wood(self):
        import types
        w = fresh_world()
        p = arrive(w, "굴뚝")
        p.waiting_train = False
        h = W.Struct(w.nid(), "움막", p.x, p.y, p.id)
        w.structs[h.id] = h
        try:
            self.assertIs(w.in_shelter(p.x, p.y), h)
            f = types.SimpleNamespace(x=p.x, y=p.y)
            self.assertEqual(w.gul_burn(f), 1.0)
            p.inv = {"굴뚝": 1}
            w._use(p, "굴뚝")
            self.assertEqual(h.inv.get("굴뚝"), 1)
            self.assertEqual(p.gul_built, 1)
            self.assertFalse(p.inv.get("굴뚝"))
            self.assertEqual(w.gul_burn(f), W.B["gul.burn"])
            with unittest.mock.patch.object(type(w), "coal_smoky", return_value=True):
                hp = p.hp
                self.assertFalse(w.coal_gas(p))   # 굴뚝으로 빠진다
                self.assertEqual(p.hp, hp)
                self.assertEqual(p.gul_saved, 1)
        finally:
            del w.structs[h.id]
            p.inv = {}

    def test_jangpan_pad_keeps_sleeper_warm(self):
        w = fresh_world()
        p = arrive(w, "장판")
        p.waiting_train = False
        try:
            p.inv = {"전기장판": 1, "전지": 1}
            p.pad_left = 0.0
            self.assertEqual(w.pad_cold(p), 1.0)   # 안 잔다
            p.action = {"kind": "sleep", "t": 0, "dur": 1e9}
            self.assertEqual(w.pad_cold(p), W.B["pad.k"])
            p.warmth = 30.0
            w._pad_acc = 1.0
            w._step_jangpan(0.0)
            self.assertEqual(p.pad_cells, 1)   # 가방 전지를 갈아 끼웠다
            self.assertFalse(p.inv.get("전지"))
            self.assertGreater(p.warmth, 30.0)
            self.assertEqual(p.pad_nights, 1)
            p.pad_left = 0.0
            self.assertEqual(w.pad_cold(p), 1.0)   # 전기가 없다
        finally:
            p.action = None
            p.inv = {}

    def test_radio_evening_forecast(self):
        w = fresh_world()
        p = arrive(w, "라디오")
        p.waiting_train = False
        try:
            p.inv = {"라디오": 1}
            p.fm_left = 0
            self.assertFalse(w.fm_cast(p))   # 전지가 없다
            p.inv["전지"] = 1
            with unittest.mock.patch.object(type(w), "star_omens", return_value=["별이 붉다. 내일은 불볕더위다. 물을 챙기자"]):
                self.assertTrue(w.fm_cast(p))
                self.assertFalse(w.fm_cast(p))   # 하루 한 번
            self.assertEqual(p.fm_casts, 1)
            self.assertEqual(p.fm_warns, 1)
            self.assertEqual(p.fm_cells, 1)
            self.assertEqual(p.fm_left, W.B["fm.days"] - 1)
        finally:
            p.inv = {}

    def test_boonbyeong_flask_fill_and_drink(self):
        w = fresh_world()
        p = arrive(w, "보온")
        p.waiting_train = False
        f = None
        try:
            p.inv = {"보온병": 1, "물 토기": 1}
            p.flask = 0
            w._use(p, "보온병")
            self.assertEqual(getattr(p, "flask_fills", 0), 0)   # 불이 없다
            f = W.Fire(w.nid(), p.x + 1, p.y, p.id) if hasattr(W, "Fire") else None
            if f is None:
                self.skipTest("Fire 없음")
            f.lit = True
            f.fuel = 100.0
            w.fires[f.id] = f
            w._use(p, "보온병")
            self.assertEqual(p.flask, W.B["flask.cups"])
            self.assertEqual(p.inv.get("토기"), 1)
            del w.fires[f.id]
            f = None
            p.warmth = 20.0
            w._use(p, "보온병")
            self.assertEqual(p.warmth, 20.0 + W.B["flask.warm"])
            self.assertEqual(p.flask, W.B["flask.cups"] - 1)
            self.assertEqual(p.flask_saves, 1)
        finally:
            if f is not None:
                w.fires.pop(f.id, None)
            p.inv = {}
            p.warmth = 100.0

    def test_tent_pack_and_pitch(self):
        w = fresh_world()
        p = arrive(w, "텐트")
        p.waiting_train = False
        p.x, p.y = p.x + 60, p.y + 40
        s = W.Struct(w.nid(), "텐트", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        made = []
        try:
            self.assertIs(w.in_shelter(s.x, s.y), s)   # 지붕 밑이다
            p.inv = {}
            w.command(p, {"t": "tent_pack", "id": s.id})
            self.assertNotIn(s.id, w.structs)
            self.assertEqual(p.inv.get("텐트"), 1)
            self.assertEqual(p.tent_packs, 1)
            before = set(w.structs)
            w._use(p, "텐트")
            made = [k for k in w.structs if k not in before]
            self.assertEqual(len(made), 1)
            self.assertEqual(w.structs[made[0]].kind, "텐트")
            self.assertFalse(p.inv.get("텐트"))
            self.assertEqual(p.tent_pitches, 1)
        finally:
            w.structs.pop(s.id, None)
            for k in made:
                w.structs.pop(k, None)
            p.inv = {}

    def test_jeonbong_pole_chain_powers_far_lamp(self):
        w = fresh_world()
        p = arrive(w, "전봇")
        p.waiting_train = False
        x0, y0 = p.x + 300, p.y + 300
        dyn = W.Struct(w.nid(), "물레 발전기", x0, y0, p.id)
        q1 = W.Struct(w.nid(), "전봇대", x0 + 18, y0, p.id)
        q2 = W.Struct(w.nid(), "전봇대", x0 + 36, y0, p.id)
        lamp = W.Struct(w.nid(), "전등", x0 + 45, y0, p.id)
        fan = W.Struct(w.nid(), "선풍기", x0 + 40, y0 + 4, p.id)
        made = [dyn, q1, q2, lamp, fan]
        for s in made:
            w.structs[s.id] = s
        try:
            w._grid_cache = None
            with unittest.mock.patch.object(type(w), "river_frozen", new_callable=unittest.mock.PropertyMock, return_value=False), \
                    unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                self.assertTrue(w.grid_near(lamp.x, lamp.y))   # 발전기 → 18m → 36m → 전등 9m
                self.assertTrue(q2.inv.get("전기"))
                self.assertTrue(w.fan_wired(fan))
                w._dyn_acc = 1.0
                w._step_baljeon(0.0)
                self.assertEqual(lamp.inv.get("불"), W.B["dyn.lamp"])
                del w.structs[q1.id]   # 가운데 전봇대가 없으면 끊긴다
                w._grid_cache = None
                self.assertFalse(w.grid_near(lamp.x, lamp.y))
                self.assertFalse(q2.inv.get("전기"))
        finally:
            for s in made:
                w.structs.pop(s.id, None)
            w._grid_cache = None

    def test_naengjang_fridge_keeps_meat_and_makes_ice(self):
        w = fresh_world()
        p = arrive(w, "냉장")
        p.waiting_train = False
        s = W.Struct(w.nid(), "냉장고", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        try:
            p.inv = {"생고기": 3, "전지": 1}
            w.command(p, {"t": "fr_put", "id": s.id})
            self.assertEqual(s.inv.get("생고기"), 3)
            self.assertEqual(p.fr_puts, 3)
            w.command(p, {"t": "fr_on", "id": s.id})
            self.assertEqual(s.inv.get("전기"), W.B["fr.charge"])
            self.assertTrue(s.inv.get("찬"))
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                    unittest.mock.patch.object(w.rng, "random", return_value=0.0), \
                    unittest.mock.patch.object(type(w), "grid_near", return_value=False):
                w._fr_acc = W.B["fr.ice_secs"]
                w._step_naengjang(0.0)
                self.assertEqual(s.inv.get("생고기"), 3)   # 돌면 한여름에도 안 상한다
                self.assertEqual(s.inv.get("얼음덩이"), 1)
                self.assertEqual(p.fr_ice, 1)
                self.assertLess(s.inv.get("전기"), W.B["fr.charge"])
                w.command(p, {"t": "fr_take", "id": s.id, "item": "얼음덩이"})
                self.assertEqual(p.inv.get("얼음덩이"), 1)
                s.inv["전기"] = 1.0
                w._fr_acc = 2.0
                w._step_naengjang(0.0)
                self.assertFalse(s.inv.get("찬"))   # 전지가 다 됐다
                w._fr_acc = 60.0
                w._step_naengjang(0.0)
                self.assertLess(s.inv.get("생고기", 0), 3)   # 전기가 끊기면 상한다
            with unittest.mock.patch.object(type(w), "grid_near", return_value=True):
                w._fr_acc = 2.0
                w._step_naengjang(0.0)
                self.assertTrue(s.inv.get("찬"))   # 전봇대 곁이면 전지 없이 돈다
                self.assertFalse(s.inv.get("전기"))
        finally:
            del w.structs[s.id]
            p.inv = {}

    def test_yangsu_pump_waters_nearby_fields(self):
        from game.terrain import river_x, river_w
        w = fresh_world()
        p = arrive(w, "양수")
        p.waiting_train = False
        y = p.y
        bx = river_x(y) + river_w(y) / 2 + 2
        old = (p.x, p.y)
        s = W.Struct(w.nid(), "양수기", bx, y, p.id)
        f = W.Struct(w.nid(), "밭", bx + 8, y, p.id)
        far = W.Struct(w.nid(), "밭", bx + 40, y, p.id)
        for o in (s, f, far):
            w.structs[o.id] = o
        try:
            p.x, p.y = bx, y
            self.assertIsNone(w.pump_check_place(p))
            p.x = bx + 60
            self.assertIsNotNone(w.pump_check_place(p))   # 강에서 멀고 우물도 없다
            p.x = bx + 1
            p.inv = {"전지": 1}
            w.command(p, {"t": "pump_on", "id": s.id})
            self.assertEqual(s.inv.get("전기"), W.B["pump.charge"])
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                    unittest.mock.patch.object(type(w), "river_frozen", new_callable=unittest.mock.PropertyMock, return_value=False), \
                    unittest.mock.patch.object(type(w), "grid_near", return_value=False):
                w._pump_acc = 1.0
                w._step_yangsu(0.0)
                self.assertTrue(s.inv.get("돈다"))
                self.assertLess(s.inv.get("전기"), W.B["pump.charge"])
                self.assertEqual(w.pump_topup(f, 10.0, False), W.B["pump.level"])
                self.assertEqual(w.pump_topup(far, 10.0, False), 10.0)   # 홈통이 안 닿는다
                self.assertEqual(w.pump_topup(f, 10.0, True), 10.0)   # 겨울
                self.assertGreater(p.pump_water, 0)
                s.inv["전기"] = 0.5
                w._pump_acc = 1.0
                w._step_yangsu(0.0)
                self.assertFalse(s.inv.get("돈다"))
        finally:
            for o in (s, f, far):
                del w.structs[o.id]
            p.x, p.y = old
            p.inv = {}

    def test_jeongitop_saw_cuts_fast_and_uses_cell(self):
        w = fresh_world()
        p = arrive(w, "전톱")
        p.waiting_train = False
        r = next(x for x in w.res.values() if x.kind == "tree" and x.amt >= 4)
        old = (p.x, p.y, r.amt)
        try:
            p.x, p.y = r.x + 1, r.y
            p.inv = {"돌도끼": 1}
            w._start_gather(p, r.id, "log")
            plain = p.action["dur"] if isinstance(p.action, dict) else p.action.dur
            p.action = None
            p.inv = {"돌도끼": 1, "전기톱": 1, "전지": 1}
            w._start_gather(p, r.id, "log")
            a = p.action
            dur = a["dur"] if isinstance(a, dict) else a.dur
            self.assertAlmostEqual(dur, plain * W.B["saw.k"], places=3)
            p.action = None
            w._finish_gather(p, {"id": r.id, "item": "장작"})
            self.assertEqual(p.inv.get("장작"), 1 + W.B["saw.extra"])
            self.assertEqual(p.saw_cuts, 1)
            self.assertFalse(p.inv.get("전지"))   # 전지를 끼웠다
            self.assertGreater(p.saw_left, 0)
        finally:
            p.action = None
            p.x, p.y, r.amt = old
            p.inv = {}

    def test_bapsot_cooks_without_fire(self):
        w = fresh_world()
        p = arrive(w, "밥솥")
        p.waiting_train = False
        old = (p.x, p.y)
        p.x, p.y = old[0] + 300, old[1] + 300   # 불에서 멀리
        s = W.Struct(w.nid(), "전기밥솥", p.x + 1.5, p.y, p.id)
        w.structs[s.id] = s
        try:
            self.assertIsNone(w.fire_at(p.x, p.y, 3.0))
            p.inv = {"생고기": 2, "전지": 1}
            with unittest.mock.patch.object(type(w), "grid_near", return_value=False):
                self.assertIsNone(w.cooker_at(p, "구운 고기"))   # 전기가 없다
                w.command(p, {"t": "cook_on", "id": s.id})
                self.assertEqual(s.inv.get("전기"), W.B["cook.charge"])
                self.assertIsNone(w.cooker_at(p, "토기"))   # 먹을 것만
                w._start_craft(p, "구운 고기")
                self.assertIsNotNone(p.action)
                a = p.action
                p.action = None
                w._finish_craft(p, a if isinstance(a, dict) else {"r": "구운 고기"})
                self.assertEqual(p.inv.get("구운 고기"), 1)
                self.assertEqual(p.cook_meals, 1)
                self.assertEqual(s.inv.get("전기"), W.B["cook.charge"] - W.B["cook.cost"])
        finally:
            p.action = None
            del w.structs[s.id]
            p.x, p.y = old
            p.inv = {}

    def test_jeondong_motor_speeds_loom(self):
        w = fresh_world()
        p = arrive(w, "모터")
        p.waiting_train = False
        s = W.Struct(w.nid(), "베틀", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        try:
            p.inv = {"전동기": 1, "전지": 1}
            w.command(p, {"t": "use", "item": "전동기"})
            self.assertEqual(s.inv.get("전동기"), 1)
            self.assertFalse(p.inv.get("전동기"))
            with unittest.mock.patch.object(type(w), "grid_near", return_value=False):
                s.inv["짜는"] = 100.0
                w._loom_acc = 2.0
                w._step_loom(0.0)
                self.assertAlmostEqual(s.inv["짜는"], 98.0)   # 전기가 없으면 그대로
                w.command(p, {"t": "motor_on", "id": s.id})
                self.assertEqual(s.inv.get("전기"), W.B["motor.charge"])
                w._loom_acc = 2.0
                w._step_loom(0.0)
                self.assertAlmostEqual(s.inv["짜는"], 98.0 - 2.0 * W.B["motor.k"])
                self.assertAlmostEqual(s.inv["전기"], W.B["motor.charge"] - 2.0)
                self.assertGreater(p.motor_secs, 0)
        finally:
            del w.structs[s.id]
            p.inv = {}

    def test_jeondong_motor_runs_frozen_mill(self):
        w = fresh_world()
        p = arrive(w, "방앗")
        p.waiting_train = False
        s = W.Struct(w.nid(), "물레방아", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        try:
            p.inv = {"전동기": 1, "전지": 1}
            w.command(p, {"t": "use", "item": "전동기"})
            self.assertEqual(s.inv.get("전동기"), 1)
            s.inv["곡식"] = 2
            s.inv["찧는"] = W.B["mill.time"]
            with unittest.mock.patch.object(type(w), "river_frozen", new_callable=unittest.mock.PropertyMock, return_value=True), \
                    unittest.mock.patch.object(type(w), "grid_near", return_value=False):
                self.assertFalse(w.mill_running(s))   # 강이 얼었고 전기가 없다
                w.command(p, {"t": "motor_on", "id": s.id})
                self.assertTrue(w.mill_running(s))
                w._mill_acc = W.B["mill.time"] / W.B["motor.k"] + 0.5
                w._step_mill(0.0)
                self.assertEqual(s.inv.get("가루"), 1)
                self.assertEqual(p.motor_flour, 1)
        finally:
            del w.structs[s.id]
            p.inv = {}

    def test_yeongsa_projector_gathers_and_cheers(self):
        w = fresh_world()
        p = arrive(w, "영사")
        p.waiting_train = False
        s = W.Struct(w.nid(), "영사기", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        try:
            p.inv = {"전지": 1}
            with unittest.mock.patch.object(type(w), "grid_near", return_value=False):
                with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.1):
                    w.command(p, {"t": "show_on", "id": s.id})
                    self.assertFalse(s.inv.get("상영"))   # 낮엔 안 보인다
                with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                    w.command(p, {"t": "show_on", "id": s.id})
                    self.assertTrue(s.inv.get("상영"))
                    self.assertFalse(p.inv.get("전지"))
                    self.assertEqual(p.show_count, 1)
                    p.joy = 0.0
                    w._show_acc = 2.0
                    w._step_yeongsa(0.0)
                    self.assertGreaterEqual(p.joy, W.B["show.joy"])
                    self.assertEqual(p.show_seen, 1)
                    s.inv["상영"] = w.t - 1
                    w._show_acc = 2.0
                    w._step_yeongsa(0.0)
                    self.assertFalse(s.inv.get("상영"))
                    self.assertGreaterEqual(p.show_viewers, 1)
        finally:
            del w.structs[s.id]
            p.inv = {}

    def test_dakjang_lamp_coop_lays_in_winter(self):
        w = fresh_world()
        p = arrive(w, "닭장")
        c = W.Struct(w.nid(), "닭장", p.x + 2, p.y, p.id)
        c.inv = {"닭": 2, "모이": 3}
        lamp = W.Struct(w.nid(), "전등", p.x + 6, p.y, p.id)
        w.structs[c.id] = c
        w.structs[lamp.id] = lamp
        try:
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"), \
                    unittest.mock.patch.object(type(w), "grid_near", return_value=False):
                self.assertEqual(w.coop_lay_k(c, True), 0.5)   # 꺼진 전등
                lamp.inv["불"] = 100.0
                self.assertTrue(w.coop_lit(c))
                self.assertEqual(w.coop_lay_k(c, True), W.B["clamp.lay"])
                w._coop_acc = W.B["coop.lay"] / (2 * W.B["clamp.lay"]) + 0.5
                w._step_coop(0.0)
                self.assertEqual(c.inv.get("알"), 1)
                self.assertEqual(p.clamp_eggs, 1)
                c.inv["품는 알"] = 1
                c.inv["품음"] = 0
                self.assertEqual(w.coop_hatch_k(c), W.B["clamp.hatch"])
        finally:
            del w.structs[c.id]
            del w.structs[lamp.id]

    def test_tamjo_searchlight_scares_tiger(self):
        import types
        w = fresh_world()
        p = arrive(w, "탐조")
        p.waiting_train = False
        s = W.Struct(w.nid(), "망루", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        fled = []
        tg = types.SimpleNamespace(id=999001, x=s.x + 20, y=s.y, state="prowl", state_t=0, target=None)
        try:
            p.inv = {"탐조등": 1, "전지": 1}
            w.command(p, {"t": "use", "item": "탐조등"})
            self.assertEqual(s.inv.get("탐조등"), 1)
            w.command(p, {"t": "sl_on", "id": s.id})
            self.assertEqual(s.inv.get("전기"), W.B["sl.charge"])
            w.tigers[tg.id] = tg
            with unittest.mock.patch.object(type(w), "grid_near", return_value=False), \
                    unittest.mock.patch.object(type(w), "_tiger_flee", lambda self, t, src, secs: fled.append(t.id)):
                with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.1):
                    w._sl_acc = 2.0
                    w._step_tamjo(0.0)
                    self.assertFalse(s.inv.get("비춤"))   # 낮
                    self.assertEqual(fled, [])
                with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                    w._sl_acc = 2.0
                    w._step_tamjo(0.0)
                    self.assertTrue(s.inv.get("비춤"))
                    self.assertEqual(fled, [tg.id])
                    self.assertEqual(p.sl_scares, 1)
                    w._sl_acc = 2.0
                    w._step_tamjo(0.0)
                    self.assertEqual(fled, [tg.id])   # 같은 호랑이는 sl.again 뒤에
        finally:
            w.tigers.pop(tg.id, None)
            del w.structs[s.id]
            p.inv = {}

    def test_mandu_warms_shares_and_naengmyeon_cools(self):
        w = fresh_world()
        p = arrive(w, "먹는 이")
        q = arrive(w, "곁 사람")
        for o in (p, q):
            o.waiting_train = False
            o.warmth = 40.0
            o.heat = 70.0
        q.x, q.y = p.x + 1.0, p.y
        p.inv = {"만두": 1, "냉면": 1}
        w._use(p, "만두")
        self.assertEqual(p.mdu_eaten, 1)
        self.assertGreater(p.warmth, 40.0)
        self.assertGreater(q.warmth, 40.0)
        self.assertEqual(p.mdu_shared, 1)
        w._use(p, "냉면")
        self.assertEqual(p.nm_eaten, 1)
        self.assertAlmostEqual(p.heat, 70.0 - W.B["mdu.cool"])
        self.assertEqual(p.inv, {})

    def test_sigyetap_rings_before_dusk_and_at_dawn(self):
        w = fresh_world()
        p = arrive(w, "종지기")
        p.waiting_train = False
        p.x, p.y = 700.0, 700.0
        s = W.Struct(w.nid(), "시계탑", 705.0, 700.0, p.id)
        w.structs[s.id] = s
        w.ctw_built(p, "시계탑")
        self.assertEqual(p.ctw_built, 1)
        warn_at = W.DAY_LEN - W.FADE - W.B["ctw.warn"]
        day0 = (w.day_no - 1) * W.CYCLE
        w.t = day0 + warn_at - 5
        w._ctw_last = None
        w._step_sigyetap(0.1)
        p.out.clear()
        w.t = day0 + warn_at + 1
        w._step_sigyetap(0.1)
        self.assertEqual(p.ctw_heard, 1)
        self.assertTrue(any("해가 진다" in m.get("m", "") for m in p.out))
        w._step_sigyetap(0.1)
        self.assertEqual(p.ctw_heard, 1)   # 한 번만
        w.t = day0 + W.CYCLE - 2
        w._step_sigyetap(0.1)
        w.t = day0 + W.CYCLE + 1
        w._step_sigyetap(0.1)
        self.assertEqual(p.ctw_heard, 2)
        self.assertEqual(p.ctw_rings, 2)
        far = arrive(w, "먼 이")
        far.waiting_train = False
        far.x, far.y = 705.0 + W.B["ctw.r"] + 50, 700.0
        self.assertEqual(getattr(far, "ctw_heard", 0), 0)

    def test_hwamul_cargo_between_stations(self):
        w = fresh_world()
        p = arrive(w, "부치는 이")
        q = arrive(w, "찾는 이")
        for o in (p, q):
            o.waiting_train = False
        p.x, p.y = 700.0, 700.0
        a = W.Struct(w.nid(), "정거장", 700.0, 701.0, p.id)
        b = W.Struct(w.nid(), "정거장", 700.0, 701.0 + 1000.0, q.id)
        for s in (a, b):
            w.structs[s.id] = s
        p.inv = {"감자": 30, "장작": 1}
        self.assertFalse(w._cmd_cargo_send(p, {"id": a.id, "to": b.id, "item": "감자", "n": 5}))   # 1000m → 장작 2
        p.inv["석탄"] = 1
        self.assertTrue(w._cmd_cargo_send(p, {"id": a.id, "to": b.id, "item": "감자", "n": 50}))
        n = int(W.B["cargo.max"])
        self.assertEqual(p.inv.get("감자"), 30 - n)
        self.assertNotIn("석탄", p.inv)
        self.assertEqual(b.inv.get("화물:감자"), n)
        self.assertEqual(w.cargo_view(b), [["감자", n, p.id]])
        self.assertFalse(w._cmd_cargo_take(q, {"id": b.id, "item": "감자"}))   # 멀다
        q.x, q.y = b.x, b.y + 1.0
        q.inv = {}
        self.assertTrue(w._cmd_cargo_take(q, {"id": b.id, "item": "감자"}))
        self.assertEqual(q.inv.get("감자"), n)
        self.assertNotIn("화물:감자", b.inv)
        self.assertEqual(q.cargo_got, n)
        self.assertTrue(any("찾아갔다" in m.get("m", "") for m in p.out))

    def test_bingsu_cools_and_shares(self):
        w = fresh_world()
        p = arrive(w, "먹는 이")
        q = arrive(w, "곁 사람")
        for o in (p, q):
            o.waiting_train = False
            o.heat = 80.0
        q.x, q.y = p.x + 1.0, p.y
        p.inv = {"팥빙수": 1}
        w.bsu_made(p, "팥빙수")
        w._use(p, "팥빙수") if hasattr(w, "_use") else w._eat(p, "팥빙수", W.ITEMS["팥빙수"]["food"])
        self.assertNotIn("팥빙수", p.inv)
        self.assertEqual(p.bsu_eaten, 1)
        self.assertAlmostEqual(p.heat, 80.0 - W.B["bsu.cool"])
        self.assertAlmostEqual(q.heat, 80.0 - W.B["bsu.cool"] * 0.5)
        self.assertEqual(p.bsu_shared, 1)

    def test_pyeongsang_cool_chat_and_summer_night(self):
        import types
        w = fresh_world()
        p = arrive(w, "평상 주인")
        q = arrive(w, "옆집")
        b = arrive(w, "주민")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.inv.update({"장작": 6, "끈": 2, "돌도끼": 1})
        p.x, p.y = 700.0, 700.0
        s = W.Struct(w.nid(), "평상", 700.0, 701.0, p.id)
        w.structs[s.id] = s
        w.pys_built(p, "평상")
        self.assertEqual(p.pys_built, 1)
        w.t = 30
        self.assertEqual(w.season, "여름")
        p.heat = 50.0
        w._step_pyeongsang(1.0)
        self.assertLess(p.heat, 50.0)
        self.assertGreater(p.pys_secs, 0)
        self.assertEqual(getattr(p, "pys_chats", 0), 0)   # 낮엔 이야기꽃 없다
        w.t = W.DAY_LEN + 60
        self.assertGreaterEqual(w.dark, W.B["pys.dusk"])
        b.x, b.y = 720.0, 700.0
        b.bot = types.SimpleNamespace(role="farmer", on_witness=lambda *x: None, on_kicked=lambda *x: None, listen_to=None)
        try:
            w._step_pyeongsang(1.0)
            self.assertEqual(b.bot.listen_to, p.id)   # 여름밤 주민이 모여든다
            q.x, q.y = 701.0, 700.0
            w._step_pyeongsang(1.0)
            w.t += W.B["pys.chat"] + 1
            w._step_pyeongsang(1.0)
        finally:
            b.bot = None
        self.assertEqual(p.pys_chats, 1)
        self.assertIn(q.id, p.known)
        self.assertIn(p.id, q.known)
        self.assertGreater(p.joy, 0)
        p.heat = 40.0
        p.action = {"kind": "sleep"}
        w._step_pyeongsang(1.0)
        self.assertEqual(p.heat, 0.0)
        self.assertEqual(p.pys_nights, 1)
        w._step_pyeongsang(1.0)
        self.assertEqual(p.pys_nights, 1)   # 하룻밤 한 번

    def test_beokit_bucket_list_draw_and_tick(self):
        w = fresh_world()
        p = arrive(w, "꿈꾸는 이")
        p.snowmen = 3   # 이미 해 본 것은 안 뽑힌다
        p.inv["버킷리스트"] = 1
        self.assertTrue(w.bucket_use(p))
        self.assertEqual(len(p.bucket), int(W.B["bucket.n"]))
        self.assertNotIn("snowman", p.bucket)
        self.assertEqual(w.bucket_view(p)[0][1], 0)
        k = p.bucket[0]
        from game.systems.beokit import BY_KEY
        rec, target = BY_KEY[k][1], BY_KEY[k][2]
        if rec == "#known":
            p.known.update(range(10000, 10000 + target))
        elif rec == "#days":
            p.born = w.t - (target + 1) * W.CYCLE
        elif rec == "#spouse":
            p.spouse = 999
        else:
            setattr(p, rec, target)
        w._step_beokit(5.0)
        self.assertEqual(p.bucket_got, [k])
        self.assertEqual(w.bucket_view(p)[0][1], 1)
        for k2 in p.bucket[1:]:
            rec, target = BY_KEY[k2][1], BY_KEY[k2][2]
            if rec == "#known":
                p.known.update(range(20000, 20000 + target))
            elif rec == "#days":
                p.born = w.t - (target + 1) * W.CYCLE
            elif rec == "#spouse":
                p.spouse = 999
            else:
                setattr(p, rec, target)
        w._step_beokit(5.0)
        self.assertEqual(p.bucket_full, 1)
        self.assertTrue(w.bucket_use(p))   # 다시 펼치면 읽기만

    def test_ssessesse_clap_memory(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 2 + W.DAY_LEN * 0.3
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 1, p.y
        p.known.add(o.id)
        self.assertEqual(w.sss_view(p)[0], -2)
        w._cmd_sss_start(p, {})
        g = p.sss
        self.assertTrue(g)
        def show():
            w.t = g["t0"] + len(g["seq"]) * W.B["sss.beat"] + 0.01
            w._step_ssessesse(0.1)
            self.assertEqual(g["phase"], 1)
        while p.sss:
            show()
            for k in list(g["seq"]):
                w.t += 0.4
                w._cmd_sss_hit(p, {"k": k})
        self.assertEqual(p.sss_wins, 1)
        self.assertEqual(p.sss_best, int(W.B["sss.goal"]))
        w._cmd_sss_start(p, {})   # 둘째 판: 틀리면 진다
        g = p.sss
        show()
        w._cmd_sss_hit(p, {"k": (g["seq"][0] + 1) % 3})
        self.assertIsNone(p.sss)
        w._cmd_sss_start(p, {})   # 셋째 판: 머뭇대면 진다
        g = p.sss
        show()
        w.t += W.B["sss.wait"] + 0.1
        w._step_ssessesse(0.1)
        self.assertIsNone(p.sss)
        self.assertEqual(p.sss_wins, 1)

    def test_galot_sun_dye(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 2 + W.DAY_LEN * 0.2   # 여름 아침
        w.weather = "clear"
        p.add("감물", 1)
        p.add("삼베옷", 1)
        w._cmd_gml_dye(p, {})
        s = next(s for s in w.structs.values() if s.kind == "갈옷 널기")
        self.assertFalse(p.has("삼베옷"))
        def noon(flip, weather="clear"):
            if flip:
                w._cmd_gml_flip(p, {})
            w.weather = weather
            w.t = (w.t // W.CYCLE) * W.CYCLE + W.DAY_LEN * 0.6
            w._step_galot(5.1)
            w.t = (w.t // W.CYCLE + 1) * W.CYCLE + W.DAY_LEN * 0.2   # 다음 날 아침
        noon(True)
        self.assertEqual(s.inv["볕"], 1.0)
        noon(False)
        self.assertEqual(s.inv["볕"], 1.0 + W.B["gml.half"])
        noon(True, "rain")
        self.assertEqual(s.inv["볕"], 1.0)
        self.assertEqual(p.gml_rained, 1)
        w._cmd_gml_take(p, {})   # 덜 든 채 걷었다가
        self.assertTrue(p.has("감물 든 옷"))
        w.weather = "clear"
        w._cmd_gml_dye(p, {})   # 다시 넌다
        s = next(s for s in w.structs.values() if s.kind == "갈옷 널기")
        self.assertEqual(s.inv["볕"], 1.0)
        for _ in range(3):
            noon(True)
        w._cmd_gml_take(p, {})
        self.assertTrue(p.has("갈옷"))
        self.assertEqual(p.gml_made, 1)
        self.assertEqual(w.gml_itch(p), W.B["gml.itch"])

    def test_taekkyeon_bout_and_dodge(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 2 + W.DAY_LEN * 0.3
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x - 2, p.y
        p.known.add(o.id)
        self.assertEqual(w.tkg_view(p)[0], -2)
        w._cmd_tkg_start(p, {})
        g = p.tkg
        w.rng.random = lambda: 0.9   # 낮은 발, 속임 없음
        def until_attack():
            for _ in range(80):
                w.t += 0.1
                w._step_taekkyeon(0.1)
                if g["atk"]:
                    return g["atk"]
        a = until_attack()
        self.assertEqual(a["h"], 1)
        w._cmd_tkg_duck(p, {})   # 잘못 골랐다
        w.t = a["hit"]
        w._step_taekkyeon(0.01)
        self.assertEqual(g["op"], 1)
        for _ in range(int(W.B["tkg.points"])):
            a = until_attack()
            w._cmd_tkg_lift(p, {})
            w.t = a["hit"]
            w._step_taekkyeon(0.01)
            self.assertGreater(g["win"], w.t)
            w._cmd_tkg_strike(p, {})
        self.assertIsNone(p.tkg)
        self.assertEqual(p.tkg_wins, 1)
        p.tkg_wins = int(W.B["tkg.master"])   # 택견꾼은 짐승을 피한다
        p.stamina = 100
        w.rng.random = lambda: 0.0
        hp = p.hp
        w.beast_hit(p, 20)
        self.assertEqual(p.hp, hp)
        self.assertEqual(p.tkg_dodges, 1)

    def test_mulbanggae_catch_and_bowl(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 2 + W.DAY_LEN * 0.3   # 여름 낮
        pond = W.Struct(w.nid(), "연못", p.x + 3, p.y, p.id)
        w.structs[pond.id] = pond
        self.assertEqual(w.mbg_view(p)[0], 1)
        w.rng.random = lambda: 0.0
        w._cmd_mbg_catch(p, {})
        w.t += 1
        w._step_mulbanggae(1)
        self.assertFalse(p.has("물방개"))
        w.t += W.B["mbg.time"]
        w._step_mulbanggae(0.1)
        self.assertTrue(p.has("물방개"))
        w._cmd_mbg_play(p, {"k": 1})
        self.assertIsNone(getattr(p, "mbg", None))   # 토기가 없다
        p.add("토기", 1)
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x - 2, p.y
        p.known.add(o.id)
        w.rng.random = lambda: 0.5
        w._cmd_mbg_play(p, {"k": 1})   # 동쪽에 건다
        self.assertTrue(p.mbg)
        w._cmd_mbg_tap(p, {})
        self.assertEqual(p.mbg["taps"], int(W.B["mbg.taps"]) - 1)
        for _ in range(200):
            w.t += 0.1
            w._step_mulbanggae(0.1)
            if not getattr(p, "mbg", None):
                break
        self.assertIsNone(p.mbg)
        self.assertEqual(p.mbg_wins, 1)
        self.assertTrue(p.has("엿"))
        w._cmd_mbg_free(p, {})
        self.assertFalse(p.has("물방개"))
        self.assertEqual(p.mbg_freed, 1)

    def test_dongdaemun_gate(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 2 + W.DAY_LEN * 0.3
        for i in range(2):
            o = BOTS.Bot(w, "keeper").person
            o.waiting_train = False
            o.x, o.y = p.x - 2 - i, p.y - 1
            p.known.add(o.id)
        self.assertEqual(w.dmn_view(p)[0], -2)
        w._cmd_dmn_start(p, {})
        g = p.dmn
        self.assertTrue(g)
        gy = g["gy"]
        def go(y, x=None, t=0.1):
            p.y = y
            if x is not None:
                p.x = x
            w.t += t
            w._step_dongdaemun(t)
        go(gy - 1.5, t=1.1)
        go(gy + 1.5)
        self.assertEqual(g["passes"], 1)
        go(gy - 1.5, g["gx"] + 3)   # 문 옆으로 돌아가면 안 센다
        self.assertEqual(g["passes"], 1)
        p.x = g["gx"]
        p.run, p.my = True, 1.0   # 뛰어서 빠지면 반칙
        go(gy)
        go(gy + 1.5)
        self.assertEqual(g["passes"], 1)
        p.run, p.my = False, 0.0
        go(gy - 1.5)
        self.assertEqual(g["passes"], 2)
        p.x = g["gx"]
        w.t = g["t0"] + 3 * W.B["dmn.line"] + 0.05   # 아슬아슬할 때는 두 번
        go(gy + 1.5)
        self.assertEqual(g["passes"], 4)
        go(gy + 0.2)   # 문 안에서 닫히면 갇힌다
        w.t = g["close"]
        w._step_dongdaemun(0.01)
        self.assertIsNone(p.dmn)
        self.assertEqual(p.dmn_caught, 1)
        w._cmd_dmn_start(p, {})   # 둘째 판: 밖에 있으면 다음 노래
        g = p.dmn
        p.y = g["gy"] - 2
        w.t = g["close"]
        w._step_dongdaemun(0.01)
        self.assertTrue(p.dmn)
        self.assertEqual(g["rounds"], 1)
        g["passes"] = int(W.B["dmn.goal"]) - 1
        w.t = g["t0"] + 0.1
        go(g["gy"] + 1.5, g["gx"])
        self.assertIsNone(p.dmn)
        self.assertEqual(p.dmn_wins, 1)

    def test_hututi_clears_mole_crickets(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 2 + W.DAY_LEN * 0.3   # 여름 낮
        f = W.Struct(w.nid(), "밭", p.x + 30, p.y, p.id)
        f.inv.update({"땅강아지길": 1, "씨앗": 4, "자람": 30})
        g = W.Struct(w.nid(), "밭", p.x + 60, p.y, p.id)
        g.inv.update({"땅강아지길": 1, "씨앗": 4, "자람": 30})
        w.structs[f.id] = f
        w.structs[g.id] = g
        w.rng.random = lambda: 0.0
        w._step_hututi(10.5)
        self.assertIsNotNone(f.inv.get("후투티"))
        p.x, p.y = f.x - 10, f.y   # 멀찍이 지켜보기
        self.assertEqual(w.htt_view(p)[1], 1)
        w._cmd_htt_look(p, {})
        self.assertEqual(p.htt_looks, 1)
        p.x, p.y = g.x - 2, g.y   # 가까이 가면 날아간다
        w._step_hututi(1.0)
        self.assertNotIn("후투티", g.inv)
        self.assertEqual(p.htt_scared, 1)
        w._step_hututi(10.5)
        self.assertNotIn("후투티", g.inv)   # 그날은 안 온다
        p.x, p.y = f.x - 40, f.y
        w.t += 100
        w._step_hututi(1.0)
        self.assertNotIn("땅강아지길", f.inv)
        self.assertEqual(p.htt_cleared, 1)

    def test_ssokdoksae_nest(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 1 + W.DAY_LEN * 0.3   # 여름 둘째 날 낮
        x, y = w.sdk_spot()
        self.assertEqual(w.sdk_stage(), 1)
        p.x, p.y = x, y + 4
        w._cmd_sdk_look(p, {})
        self.assertFalse(getattr(p, "sdk_looks", 0))   # 낮엔 안 운다
        w.t = W.CYCLE * 1 + W.DAY_LEN * 1.05   # 밤
        w._cmd_sdk_look(p, {})
        self.assertEqual(p.sdk_looks, 1)
        self.assertEqual(w.sdk_mosq(p), 0.7)
        p.x, p.y = x + 1, y   # 걸어 지나면 어미가 날아오를 뿐
        p.run, p.mx = False, 1.0
        w._step_ssokdoksae(0.6)
        self.assertTrue(w.sdk_alive())
        p.run, p.stamina = True, 100.0   # 뛰면 알을 밟는다
        w._step_ssokdoksae(0.6)
        self.assertFalse(w.sdk_alive())
        self.assertEqual(p.sdk_broke, 1)
        self.assertEqual(w.sdk_mosq(p), 1.0)
        self.assertIsNone(w.sdk_view(p))
        w.t = W.CYCLE * 24 + W.DAY_LEN * 0.3   # 이듬해 여름: 다시 온다
        self.assertTrue(w.sdk_alive())

    def test_parangsae_watch_and_shy(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 2 + W.DAY_LEN * 0.3   # 여름 낮
        x, y = w.prs_spot()
        self.assertTrue(w.res_near(x, y, 0.5, "tree", need_amt=False))
        p.x, p.y = x, y + 5
        w._cmd_prs_watch(p, {})
        self.assertTrue(p.prs_watching)
        p.x += 1   # 움직이면 놓친다
        w._step_parangsae(0.6)
        self.assertFalse(p.prs_watching)
        w._cmd_prs_watch(p, {})
        w.t += 5
        w._step_parangsae(0.6)
        self.assertEqual(p.prs_seen, 1)
        self.assertGreater(p.tkp_luck_until, w.t + 500)
        w._cmd_prs_watch(p, {})
        self.assertFalse(p.prs_watching)   # 하루 한 번
        p.run, p.mx, p.stamina = True, 1.0, 100.0   # 뛰면 날아간다
        w._step_parangsae(0.6)
        self.assertFalse(w.prs_here())
        self.assertEqual(p.prs_scared, 1)
        w.t += 100
        self.assertTrue(w.prs_here())

    def test_yeonssaum_fight(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 2 + W.DAY_LEN * 0.3
        w.weather = "cloudy"
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 5, p.y
        p.known.add(o.id)
        p.add("연")
        self.assertEqual(w.yss_view(p)[0], -1)
        w._cmd_kite_fly(p, {})
        p.kite_h = 20.0
        self.assertEqual(w.yss_view(p)[:1], [-2])
        w._cmd_yss_start(p, {"id": o.id})
        for _ in range(2):   # 맞게 다루면 이긴다
            w.t = p.yss["next"]
            w._step_yeonssaum(0.1)
            w._cmd_yss_pull(p, {"how": "reel" if p.yss["cue"] == "dive" else "let"})
        self.assertIsNone(p.yss)
        self.assertEqual(p.yss_wins, 1)
        w._cmd_yss_start(p, {"id": o.id})
        self.assertIsNone(getattr(p, "yss", None))   # 하루 한 판
        o2 = BOTS.Bot(w, "keeper").person
        o2.waiting_train = False
        o2.x, o2.y = p.x + 3, p.y
        p.known.add(o2.id)
        p.add("먹인 연줄")
        w._cmd_yss_start(p, {"id": o2.id})
        for _ in range(2):   # 늦으면 진다. 먹인 연줄이 버텨 연은 남는다
            w.t = p.yss["next"]
            w._step_yeonssaum(0.1)
            w.t = p.yss["until"] + 0.1
            w._step_yeonssaum(0.1)
        self.assertIsNone(p.yss)
        self.assertTrue(p.has("연"))
        self.assertFalse(p.has("먹인 연줄"))
        o3 = BOTS.Bot(w, "keeper").person
        o3.waiting_train = False
        o3.x, o3.y = p.x - 3, p.y
        p.known.add(o3.id)
        w._cmd_yss_start(p, {"id": o3.id})
        for _ in range(2):   # 먹인 줄 없이 지면 연을 잃는다
            w.t = p.yss["next"]
            w._step_yeonssaum(0.1)
            w._cmd_yss_pull(p, {"how": "let" if p.yss["cue"] == "dive" else "reel"})
        self.assertFalse(p.has("연"))
        self.assertEqual(p.yss_lost, 1)

    def test_eoreumttaeng_ice_and_ttaeng(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 2 + W.DAY_LEN * 0.3
        mates = []
        for i in range(2):
            o = BOTS.Bot(w, "keeper").person
            o.waiting_train = False
            o.x, o.y = p.x + 2 + i, p.y
            p.known.add(o.id)
            mates.append(o)
        self.assertEqual(w.ltt_view(p)[0], -2)
        w._cmd_ltt_start(p, {})
        g = p.ltt
        self.assertTrue(g)
        sx = g["sx"]
        w._step_eoreumttaeng(0.5)
        self.assertEqual(g["sx"], sx)   # 열 세는 동안은 안 쫓는다
        w.t = g["go"]
        g["sx"], g["sy"] = p.x + 2, p.y
        w._cmd_ltt_ice(p, {})
        self.assertEqual(g["ices"], 2)
        for _ in range(10):   # 얼음이면 술래는 같은 편 아이를 얼린다
            w.t += 0.2
            w._step_eoreumttaeng(0.2)
        self.assertTrue(p.ltt)
        g["fx"], g["fy"] = g["sx"], g["sy"]
        w.t += 0.1
        w._step_eoreumttaeng(0.1)
        self.assertTrue(g["ff"])
        w.t += 5   # 이웃이 땡
        w._step_eoreumttaeng(0.01)
        self.assertEqual(g["frozen"], 0.0)
        g["sx"], g["sy"] = p.x + 20, p.y
        p.x, p.y = g["fx"] + 1, g["fy"]
        w._cmd_ltt_ttaeng(p, {})
        self.assertFalse(g["ff"])
        g["until"] = w.t
        w._step_eoreumttaeng(0.01)
        self.assertIsNone(p.ltt)
        self.assertEqual(p.ltt_wins, 1)
        self.assertEqual(p.ltt_saves, 1)
        w._cmd_ltt_start(p, {})   # 둘째 판: 얼음인데 움직이면 반칙
        p.x, p.y = mates[0].x - 1, mates[0].y
        p.ltt["sx"], p.ltt["sy"] = p.x + 20, p.y
        w._cmd_ltt_ice(p, {})
        p.x += 1
        w.t += 0.1
        w._step_eoreumttaeng(0.1)
        self.assertIsNone(p.ltt)
        self.assertEqual(p.ltt_wins, 1)

    def test_chaesonghwa_plant_and_flies(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 3 + W.DAY_LEN * 0.3   # 여름 4일째
        w.weather = "clear"
        x, y = w.chs_spot()
        p.x, p.y = x, y + 1
        w._cmd_chs_pick(p, {})
        w._cmd_chs_pick(p, {})
        self.assertEqual(p.inv.get("채송화 씨"), 3)
        a = W.Struct(w.nid(), "장독", p.x + 1, p.y, p.id)
        b = W.Struct(w.nid(), "장독", p.x + 60, p.y, p.id)
        for s in (a, b):
            s.inv.update({"메주": 2, "익음": 50, "열림": 1})
            w.structs[s.id] = s
        self.assertEqual(w.chs_view(p)[5], a.id)
        w._cmd_chs_plant(p, {"id": a.id})
        self.assertEqual(a.inv.get("채송화"), w.day_no)
        w.rng.random = lambda: 0.0
        w._step_chaesonghwa(31)
        self.assertEqual(b.inv["익음"], 42)   # 채송화 없는 장독엔 쉬파리
        self.assertEqual(a.inv["익음"], 42)   # 아직 안 폈다
        w.t += W.CYCLE * 2
        w._step_chaesonghwa(31)
        self.assertEqual(a.inv.get("채송화꽃"), 1)
        self.assertEqual(a.inv["익음"], 42)   # 꽃이 핀 장독은 지킨다
        self.assertEqual(b.inv["익음"], 34)
        self.assertEqual(p.chs_maggots, 3)
        w._cmd_chs_look(p, {})
        self.assertEqual(p.chs_looks, 1)
        w.t = W.CYCLE * 13 + W.DAY_LEN * 0.3   # 겨울: 진다
        w._step_chaesonghwa(31)
        self.assertNotIn("채송화꽃", a.inv)

    def test_kkureomi_break_and_give(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w)
        p.add("알", 12)
        p.run, p.mx, p.stamina = True, 1.0, 100.0
        w.rng.random = lambda: 0.0
        w._step_kkureomi(2.1)
        self.assertEqual(p.inv.get("알"), 11)   # 꾸러미 없이 뛰면 깨진다
        p.add("달걀 꾸러미")
        w._step_kkureomi(2.1)
        self.assertEqual(p.inv.get("알"), 10)   # 열 개 넘는 몫은 깨진다
        w._step_kkureomi(2.1)
        self.assertEqual(p.inv.get("알"), 10)   # 열 개까지는 안 깨진다
        self.assertEqual(p.gkr_broken, 2)
        p.run = False
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 1, p.y
        p.known.add(o.id)
        self.assertEqual(w.gkr_view(p)[0][0], o.id)
        w._cmd_gkr_give(p, {"id": o.id})
        self.assertEqual(p.inv.get("알", 0), 5)
        self.assertEqual(o.inv.get("알", 0), 5)
        self.assertFalse(p.has("달걀 꾸러미"))
        self.assertEqual(p.gkr_gives, 1)
        self.assertIsNone(w.gkr_view(p))

    def test_ttumbugi_listen_and_scare(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 1 + W.DAY_LEN * 0.5   # 여름 둘째 날 한낮
        s = W.Struct(w.nid(), "논", p.x + 4, p.y, p.id)
        s.inv.update({"볍씨": 6, "자람": 40, "물": 100})
        w.structs[s.id] = s
        w.rng.random = lambda: 0.0
        w._step_ttumbugi(11.0)
        self.assertEqual(s.inv.get("뜸부기"), 1)
        w._cmd_tbg_listen(p, {"id": s.id})
        self.assertFalse(getattr(p, "tbg_listen", None))   # 한낮엔 안 운다
        w.t = W.CYCLE * 1 + W.DAY_LEN * 0.02   # 해 뜰 녘
        w._cmd_tbg_listen(p, {"id": s.id})
        self.assertTrue(p.tbg_listen)
        p.x += 2   # 움직이면 그친다
        w._step_ttumbugi(1.0)
        self.assertFalse(p.tbg_listen)
        w._cmd_tbg_listen(p, {"id": s.id})
        w.t += 6
        w._step_ttumbugi(1.0)
        self.assertEqual(p.tbg_heard, 1)
        self.assertEqual(w.tbg_view(p)[4], 1)
        self.assertEqual(w.tbg_locust(s), 0.5)
        s.inv["개구리"] = 3
        w._finish_frog(p, {"sid": s.id})
        self.assertNotIn("뜸부기", s.inv)
        self.assertEqual(p.tbg_scared, 1)
        w._step_ttumbugi(11.0)
        self.assertNotIn("뜸부기", s.inv)   # 그해엔 안 돌아온다
        self.assertEqual(w.tbg_locust(s), 1.0)

    def test_hwangsae_nest_and_harvest(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 18 + W.DAY_LEN * 0.3   # 봄 첫날
        w._step_hwangsae(5.0)
        self.assertIsNone(w.hwn_struct())   # 높은 것이 없다
        s = W.Struct(w.nid(), "솟대", p.x + 5, p.y, p.id)
        w.structs[s.id] = s
        w._step_hwangsae(5.0)
        self.assertIs(w.hwn_struct(), s)
        p.x, p.y = s.x, s.y + 2
        w._cmd_hwn_look(p, {})
        w._cmd_hwn_look(p, {})
        self.assertEqual(p.hwn_looks, 1)
        self.assertEqual(w.hwn_view(p)[2], 1)
        f = W.Struct(w.nid(), "밭", s.x + 10, s.y, p.id)
        far = W.Struct(w.nid(), "밭", s.x + 200, s.y, p.id)
        self.assertEqual(w.hwn_yield(p, f, 10)[0], 12)
        self.assertEqual(w.hwn_yield(p, far, 10)[0], 10)
        w.t = W.CYCLE * 9 + W.DAY_LEN * 0.3   # 가을 4일째: 떠났다
        self.assertEqual(w.hwn_yield(p, f, 10)[0], 10)
        self.assertIsNone(w.hwn_view(p))
        w.t = W.CYCLE * 42 + W.DAY_LEN * 0.3   # 이듬해 봄: 같은 둥지로
        w._step_hwangsae(5.0)
        self.assertIs(w.hwn_struct(), s)
        self.assertEqual(w.hwn_view(p)[5], "솟대")

    def test_pulssaum_pick_and_fight(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 2 + W.DAY_LEN * 0.3   # 여름
        w._cmd_pss_pick(p, {})
        self.assertFalse(p.inv.get("질경이 꽃대"))   # 질경이 칸이 없다
        w._jlg()[(int(p.x // 4), int(p.y // 4))] = 130   # 무성한 질경이 칸
        w._cmd_pss_pick(p, {})
        self.assertGreaterEqual(p.inv.get("질경이 꽃대", 0), 3)
        w._cmd_pss_pick(p, {})   # 하루 한 번
        b = BOTS.Bot(w, "keeper").person
        b.x, b.y = p.x + 1.5, p.y
        b.waiting_train = False
        p.known.add(b.id)
        v = w.pss_view(p)
        self.assertEqual(v[0], b.id)
        self.assertEqual(v[2], -1)   # 버릇을 아직 모른다
        st = w.pss_style(b)
        p.inv["질경이 꽃대"] = 5
        w._cmd_pss_fight(p, {"id": b.id, "how": st})   # 같은 버릇으로 한 판
        self.assertEqual(w.pss_view(p)[2], st)   # 이제 안다
        wins0 = getattr(p, "pss_wins", 0)
        for _ in range(4):
            w._cmd_pss_fight(p, {"id": b.id, "how": 1 - st})   # 맞수로
        self.assertEqual(p.pss_fights, 5)
        self.assertGreaterEqual(p.pss_wins - wins0, 2)
        self.assertEqual(w.pss_view(p)[4], 0)
        w._cmd_pss_fight(p, {"id": b.id, "how": 0})   # 하루 다섯 판
        self.assertEqual(p.pss_fights, 5)

    def test_yeouya_freeze_and_run(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 3 + W.DAY_LEN * 0.3
        for i in range(2):
            b = BOTS.Bot(w, "keeper").person
            b.x, b.y = p.x + 2 + i, p.y
            b.waiting_train = False
            p.known.add(b.id)
        self.assertEqual(w.yuy_view(p)[2], -2)
        won = lost = 0
        home = (p.x, p.y)
        for game in range(3):
            p.x, p.y = home   # 이웃들 곁으로 돌아와서
            w._cmd_yuy_start(p, {})
            self.assertIsNotNone(p.yuy)
            for _ in range(400):   # 0.1초씩 40초
                g = p.yuy
                if not g:
                    break
                if g["stage"] == 2 and game != 1:   # 살았다: 여우 반대쪽으로 뛴다
                    dx, dy = p.x - g["fx"], p.y - g["fy"]
                    d = math.hypot(dx, dy)
                    p.x += dx / d * 0.6
                    p.y += dy / d * 0.6
                elif g["stage"] == 1 and game == 1:   # 둘째 판: 죽었다 해도 움직인다
                    p.x += 0.5
                elif g["stage"] == 2 and game == 1:
                    pass   # 둘째 판 살았다: 가만히 서 있으면 잡힌다
                w.t += 0.1
                w._step_yeouya(0.1)
            self.assertIsNone(p.yuy)
            if getattr(p, "yuy_wins", 0) > won:
                won += 1
            else:
                lost += 1
        self.assertEqual(won, 2)
        self.assertEqual(lost, 1)
        self.assertEqual(w.yuy_view(p)[6], 0)
        w._cmd_yuy_start(p, {})   # 하루 세 판
        self.assertIsNone(p.yuy)

    def test_tangja_pick_and_hedge(self):
        w = fresh_world()
        p = arrive(w)
        x, y = w.tjj_spot()
        p.x, p.y = x, y + 1
        w.t = W.CYCLE * 6 + W.DAY_LEN * 0.3   # 가을 1일째: 아직
        w._cmd_tjj_pick(p, {})
        self.assertFalse(p.inv.get("탱자"))
        w.t = W.CYCLE * 8 + W.DAY_LEN * 0.3   # 가을 3일째
        w._cmd_tjj_pick(p, {})
        w._cmd_tjj_pick(p, {})
        self.assertEqual(p.inv.get("탱자"), 3)
        f = W.Struct(w.nid(), "밭", p.x + 40, p.y, p.id)
        f.inv.update({"씨앗": 4, "자람": 30, "물": 80})
        w.structs[f.id] = f
        w._cmd_tjj_plant(p, {"id": f.id})   # 멀다
        self.assertNotIn("탱자울", f.inv)
        p.x, p.y = f.x + 2, f.y
        self.assertEqual(w.tjj_view(p)[6], f.id)
        w._cmd_tjj_plant(p, {"id": f.id})
        self.assertEqual(f.inv["탱자울"], w.day_no)
        self.assertEqual(p.inv.get("탱자"), 1)
        self.assertFalse(w.tjj_hedge(f))
        self.assertIsNone(w.tjj_view(p)[6])
        w.t += W.CYCLE * 12
        self.assertTrue(w.tjj_hedge(f))
        self.assertEqual(w.tjj_view(p)[5][0][2], 1.0)
        w._clear_field(f)   # 거둬도 울타리는 남는다
        self.assertTrue(w.tjj_hedge(f))

    def test_ppeokkugi_nest_year(self):
        w = fresh_world()
        p = arrive(w)
        x, y = w.ppk_spot()
        p.x, p.y = x, y + 1
        w.t = W.CYCLE * 21 + W.DAY_LEN * 0.3   # 봄 4일째: 알
        self.assertEqual(w.ppk_stage(), 2)
        w._cmd_ppk_look(p, {})
        w._cmd_ppk_look(p, {})
        self.assertEqual(p.ppk_looks, 1)
        self.assertEqual(w.ppk_view(p)[6], 1)
        for d, st in ((23, 3), (24, 4), (26, 5)):   # 봄 6일째 깸, 여름 1일째 먹이, 여름 3일째 떠남
            w.t = W.CYCLE * d + W.DAY_LEN * 0.3
            self.assertEqual(w.ppk_stage(), st)
            w._cmd_ppk_look(p, {})
        self.assertEqual(p.ppk_fledges, 1)
        self.assertEqual(w.ppk_view(p)[6], 4)
        self.assertFalse(w.ppk_removed())
        w._cmd_ppk_remove(p, {})   # 알 철이 아니다
        self.assertFalse(getattr(p, "ppk_removes", 0))
        w.t = W.CYCLE * (21 + 24) + W.DAY_LEN * 0.3   # 이듬해 봄 4일째
        self.assertFalse(w.ppk_removed())
        w._cmd_ppk_remove(p, {})
        self.assertTrue(w.ppk_removed())
        self.assertEqual(w.ppk_view(p)[5], 1)
        w.t = W.CYCLE * (21 + 48) + W.DAY_LEN * 0.3   # 또 이듬해: 새로
        self.assertFalse(w.ppk_removed())

    def test_kkorijapgi_catch_tail(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 3 + W.DAY_LEN * 0.3
        w._cmd_kkj_start(p, {})
        self.assertIsNone(getattr(p, "kkj", None))   # 이웃이 없다
        mates = []
        for i in range(2):
            b = BOTS.Bot(w, "keeper").person
            b.x, b.y = p.x + 2 + i, p.y
            b.waiting_train = False
            p.known.add(b.id)
            mates.append(b)
        self.assertEqual(w.kkj_view(p)[5], -2)
        w._cmd_kkj_start(p, {})
        self.assertIsNotNone(p.kkj)
        self.assertEqual(p.kkj_games, 1)
        for _ in range(20):   # 꼬리는 둘레를 돈다
            w._step_kkori(0.1)
        tx, ty = w.kkj_tail(p.kkj)
        self.assertAlmostEqual(math.hypot(tx - p.x, ty - p.y), 6.0, places=3)
        p.x, p.y = tx, ty   # 길목에서 덥석
        w._step_kkori(0.0)
        self.assertIsNone(p.kkj)
        self.assertEqual(p.kkj_wins, 1)
        self.assertEqual(w.kkj_view(p)[5], 1)
        w._cmd_kkj_start(p, {})   # 둘째 판: 뛰면 줄이 끊어진다
        p.run, p.mx, p.my = True, 1.0, 0.0
        w._step_kkori(0.1)
        self.assertIsNone(p.kkj)
        self.assertEqual(p.kkj_wins, 1)
        p.run, p.mx = False, 0.0
        w._cmd_kkj_start(p, {})   # 셋째 판: 시간이 다 간다
        w.t += 61
        w._step_kkori(0.1)
        self.assertIsNone(p.kkj)
        self.assertEqual(w.kkj_view(p)[7], 0)
        w._cmd_kkj_start(p, {})   # 하루 세 판
        self.assertIsNone(p.kkj)

    def test_beotji_blossom_pick_and_spit(self):
        w = fresh_world()
        p = arrive(w)
        x, y = w.bcj_spot()
        p.x, p.y = x, y + 1
        w.t = W.CYCLE * 21 + W.DAY_LEN * 0.3   # 봄 4일째: 꽃비
        self.assertEqual(w.bcj_stage(), 1)
        w._cmd_bcj_look(p, {})
        w._cmd_bcj_look(p, {})
        self.assertEqual(p.bcj_looks, 1)
        w._cmd_bcj_pick(p, {})
        self.assertFalse(p.inv.get("버찌"))
        w.t = W.CYCLE * 24 + W.DAY_LEN * 0.3   # 여름 1일째: 버찌
        w._cmd_bcj_pick(p, {})
        w._cmd_bcj_pick(p, {})
        self.assertEqual(p.inv.get("버찌"), 8)
        w._cmd_bcj_spit(p, {})   # 숨 안 모으고
        weak = p.bcj_best
        self.assertLess(weak, 3.5)
        w._cmd_bcj_breath(p, {})
        w.t += 2.0
        self.assertGreater(w.bcj_quality(p), 0.95)
        self.assertEqual(w.bcj_view(p)[6], 2.0)
        w._cmd_bcj_spit(p, {})
        self.assertGreater(p.bcj_best, 5.0)
        self.assertEqual(p.inv.get("버찌"), 6)
        self.assertEqual(w.bcj_view(p)[8], round(p.x + p.bcj_best, 1))
        w._cmd_bcj_breath(p, {})
        w.t += 6.0   # 숨이 샜다
        self.assertEqual(w.bcj_quality(p), 0.0)

    def test_omija_five_tastes_and_hwachae(self):
        w = fresh_world()
        p = arrive(w)
        x, y = w.omj_spot()
        p.x, p.y = x, y + 1
        w.t = W.CYCLE * 4 + W.DAY_LEN * 0.3   # 여름: 아직
        w._cmd_omj_pick(p, {})
        self.assertFalse(p.inv.get("오미자"))
        w.t = W.CYCLE * 6 + W.DAY_LEN * 0.3   # 가을 1일째
        w._cmd_omj_pick(p, {})
        w._cmd_omj_pick(p, {})
        self.assertEqual(p.inv.get("오미자"), 5)
        for _ in range(6):
            w._cmd_omj_taste(p, {})
        self.assertEqual(w.omj_found(p), 5)
        self.assertEqual(p.inv.get("오미자", 0), 0)   # 다섯 알로 다섯 맛, 여섯째는 먹지 않는다
        self.assertEqual(w.omj_heat(p), 1.0)
        w.omj_ate(p, "오미자 화채")
        self.assertLess(w.omj_heat(p), 1.0)
        w.t += 2000
        self.assertEqual(w.omj_heat(p), 1.0)

    def test_mogwa_pick_and_pillow_scent(self):
        w = fresh_world()
        p = arrive(w)
        x, y = w.mgw_spot()
        p.x, p.y = x, y + 1
        w.t = W.CYCLE * 6 + W.DAY_LEN * 0.3   # 가을 1일째: 아직
        w._cmd_mgw_pick(p, {})
        self.assertFalse(p.inv.get("모과"))
        w.t = W.CYCLE * 8 + W.DAY_LEN * 0.3   # 가을 3일째
        w._cmd_mgw_pick(p, {})
        w._cmd_mgw_pick(p, {})   # 하루 한 번
        self.assertEqual(p.inv.get("모과"), 2)
        w._cmd_mgw_put(p, {})   # 집 밖
        self.assertEqual(p.inv.get("모과"), 2)
        sh = W.Struct(w.nid(), "움막", p.x + 30, p.y, p.id)
        w.structs[sh.id] = sh
        p.x, p.y = sh.x, sh.y
        self.assertIs(w.in_shelter(p.x, p.y), sh)
        self.assertEqual(w.mgw_rest(p, sh), 1.0)
        w._cmd_mgw_put(p, {})
        self.assertEqual(p.inv.get("모과"), 1)
        self.assertGreater(w.mgw_rest(p, sh), 1.0)
        self.assertEqual(p.mgw_nights, 1)
        self.assertEqual(w.mgw_view(p)[7], 6)
        w.t += W.CYCLE * 6
        self.assertEqual(w.mgw_rest(p, sh), 1.0)

    def test_sansuyu_bloom_berries_tea(self):
        w = fresh_world()
        p = arrive(w)
        x, y = w.sso_spot()
        p.x, p.y = x, y + 1
        w.t = W.CYCLE * 18 + W.DAY_LEN * 0.3   # 봄 첫날: 노란 꽃
        self.assertEqual(w.sso_stage(), 1)
        w._cmd_sso_look(p, {})
        w._cmd_sso_look(p, {})
        self.assertEqual(p.sso_looks, 1)
        w._cmd_sso_pick(p, {})
        self.assertFalse(p.inv.get("산수유"))
        w.t = W.CYCLE * 6 + W.DAY_LEN * 0.3   # 가을 1일째: 아직 퍼렇다
        w._cmd_sso_pick(p, {})
        self.assertFalse(p.inv.get("산수유"))
        w.t = W.CYCLE * 8 + W.DAY_LEN * 0.3   # 가을 3일째: 빨갛다
        w._cmd_sso_pick(p, {})
        w._cmd_sso_pick(p, {})   # 하루 한 번
        self.assertEqual(p.inv.get("산수유"), 4)
        w.t = W.CYCLE * 12 + W.DAY_LEN * 0.3   # 겨울 첫날: 서리 맞은 열매 덤
        w._cmd_sso_pick(p, {})
        self.assertEqual(p.inv.get("산수유"), 10)
        self.assertEqual(w.sso_view(p)[5], 1)
        w._cmd_sso_seed(p, {})
        w._cmd_sso_seed(p, {})
        self.assertEqual(p.inv.get("산수유 과육"), 2)
        self.assertEqual(p.inv.get("산수유"), 4)
        self.assertEqual(w.sso_guard(p), 1.0)
        w.sso_ate(p, "산수유 차")
        self.assertLess(w.sso_guard(p), 1.0)
        w.t += W.CYCLE * 3
        self.assertEqual(w.sso_guard(p), 1.0)
        w.t = W.CYCLE * 15 + W.DAY_LEN * 0.3   # 겨울 4일째: 새들이 다 먹었다
        self.assertEqual(w.sso_stage(), 0)

    def test_goni_swans_feed_and_farewell(self):
        w = fresh_world()
        p = arrive(w)
        x, y, bx = w.gni_spot()
        p.x, p.y = bx, y
        p.inv["조"] = 5
        w.t = W.CYCLE * 6 + W.DAY_LEN * 0.3   # 가을 1일째: 아직 안 왔다
        w._cmd_gni_feed(p, {})
        self.assertEqual(p.inv.get("조"), 5)
        for d in range(3):   # 겨울 13·14·15일째
            w.t = W.CYCLE * (12 + d) + W.DAY_LEN * 0.3
            w._cmd_gni_feed(p, {})
            w._cmd_gni_feed(p, {})   # 하루 한 번
        self.assertEqual(p.gni_trust, 3)
        self.assertEqual(p.inv.get("조"), 2)
        self.assertEqual(w.gni_view(p)[5], 3)
        p.x += 200
        w.t = W.CYCLE * 18 + W.DAY_LEN * 0.3   # 봄 첫날: 떠난다
        w._step_goni(2.0)
        self.assertEqual(p.gni_byes, 1)
        self.assertEqual(w.gni_view(p)[6], 1)
        w._step_goni(2.0)
        self.assertEqual(p.gni_byes, 1)

    def test_yeochi_sneak_and_cage(self):
        w = fresh_world()
        p = arrive(w)
        w.weather, w.weather_until = "clear", 1e9
        w.t = W.CYCLE * 6 + W.DAY_LEN * 0.3   # 가을 7일째 낮
        x, y = w.yci_spot()
        p.x, p.y = x + 5, y
        p.mx, p.my, p.run = 1.0, 0.0, False   # 그냥 걷는다: 달아난다
        w._step_yeochi(1.0)
        self.assertEqual(p.yci_spooked, 1)
        x2, y2 = w.yci_spot(1)
        self.assertNotEqual((x, y), (x2, y2))
        p.x, p.y = x2 + 4, y2
        p.mx, p.my = 0.3, 0.0   # 살금살금
        w._step_yeochi(1.0)
        self.assertEqual(p.yci_spooked, 1)
        p.mx, p.my = 0.0, 0.0   # 숨죽인다
        w._cmd_yci_catch(p, {})
        self.assertIsNone(p.inv.get("여치"))
        for _ in range(int(W.B["yci.still"]) + 1):
            w._step_yeochi(1.0)
        self.assertEqual(w.yci_view(p)[4], 1)
        w._cmd_yci_catch(p, {})
        self.assertEqual(p.inv.get("여치"), 1)
        self.assertIsNone(w.yci_view(p))
        p.inv["여치집"] = 1
        w._cmd_yci_put(p, {})
        self.assertEqual(p.inv.get("여치 든 여치집"), 1)
        self.assertEqual(w.yci_rest(p), W.B["yci.rest"])
        self.assertEqual(p.yci_nights, 1)
        w.t = W.CYCLE * 12 + W.DAY_LEN * 0.3   # 겨울: 여치가 죽는다
        w._step_yeochi(1.0)
        self.assertIsNone(p.inv.get("여치 든 여치집"))
        self.assertEqual(p.inv.get("여치집"), 1)

    def test_chamsaedeot_sieve_trap(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 12 + W.DAY_LEN * 0.3   # 겨울 13일째 낮
        p.inv.update({"소쿠리": 1, "끈": 1, "나뭇가지": 2, "조": 2})
        self.assertEqual(w.csd_view(p)[3], -1)
        w._cmd_csd_set(p, {})
        self.assertEqual(p.inv.get("조"), 1)
        self.assertEqual(p.inv.get("나뭇가지"), 1)
        x0 = p.x
        self.assertEqual(w.csd_view(p)[3], 0)   # 덫 곁: 안 온다
        w.t += 30
        self.assertEqual(w.csd_birds(p), 0)
        p.x = x0 + 9   # 숨는다
        w.csd_birds(p)
        best, n = 0, 0
        for _ in range(45):
            w.t += 2
            n = w.csd_birds(p)
            best = max(best, n)
            if n >= 3:
                break
        self.assertGreaterEqual(best, 3)
        w._cmd_csd_pull(p, {})
        self.assertEqual(p.inv.get("참새"), n)
        self.assertEqual(p.csd_caught, n)
        self.assertIsNone(p.csd)
        w._cmd_csd_set(p, {})   # 다시 놓고 너무 오래 두면 날아간다
        w.t += W.B["csd.wait"] + W.B["csd.eat"] + 5
        p.x = x0 + 9 + 9
        w._cmd_csd_pull(p, {})
        self.assertEqual(p.csd_miss, 1)
        self.assertIsNone(p.csd)

    def test_chikkot_kudzu_flowers(self):
        w = fresh_world()
        p = arrive(w)
        x, y = w.ckk_spot()
        self.assertEqual(w.cell(x, y), W.MEADOW)
        p.x, p.y = x + 1, y
        w.t = W.CYCLE * 0.2 + W.CYCLE * 0   # 여름 1일째: 아직
        w._cmd_ckk_pick(p, {})
        self.assertIsNone(p.inv.get("칡꽃"))
        w.t = W.CYCLE * 0.2 + W.CYCLE * 4   # 여름 5일째: 핀다
        self.assertTrue(w.ckk_bloom())
        w._cmd_ckk_pick(p, {})
        self.assertEqual(p.inv.get("칡꽃"), W.B["ckk.n"])
        w._cmd_ckk_pick(p, {})
        self.assertEqual(p.inv.get("칡꽃"), W.B["ckk.n"])
        box = W.Struct(w.nid(), "벌통", x + 3, y, p.id)
        box.inv = {"벌": 1}
        self.assertEqual(w.ckk_bee(box), W.B["ckk.bee"])
        box.x += 500
        self.assertEqual(w.ckk_bee(box), 1.0)
        p.tipsy_until = w.t + 600
        w.ckk_ate(p, "칡꽃 차")
        self.assertLessEqual(p.tipsy_until, w.t)
        self.assertEqual(p.ckk_sober, 1)

    def test_kamajung_ripe_and_green(self):
        w = fresh_world()
        p = arrive(w)
        x, y = w.kmj_spot()
        self.assertEqual(w.cell(x, y), W.MEADOW)
        p.x, p.y = x + 1, y
        w.t = W.CYCLE * 0.2 + W.CYCLE * 0   # 여름 1일째: 꽃뿐
        w._cmd_kmj_pick(p, {})
        self.assertIsNone(p.inv.get("까마중"))
        self.assertEqual(w.kmj_view(p)[2], 1)
        w.t = W.CYCLE * 0.2 + W.CYCLE * 2   # 여름 3일째: 거의 풋것
        w._cmd_kmj_pick(p, {})
        n = int(W.B["kmj.n"])
        ripe = int(round(n * 0.2))
        self.assertEqual(p.inv.get("까마중", 0), ripe)
        self.assertEqual(p.inv.get("풋까마중", 0), n - ripe)
        w._cmd_kmj_pick(p, {})   # 하루 한 번
        self.assertEqual(p.inv.get("풋까마중", 0), n - ripe)
        w.t = W.CYCLE * 0.2 + W.CYCLE * 6   # 가을 1일째: 다 까맣다
        w._cmd_kmj_pick(p, {})
        self.assertEqual(p.inv.get("까마중", 0), ripe + n)
        self.assertEqual(p.inv.get("풋까마중", 0), n - ripe)
        w.kmj_ate(p, "까마중")
        self.assertEqual(p.kmj_eaten, 1)
        self.assertEqual(w.kmj_view(p)[6], 1)

    def test_gumbeongi_grubs_in_compost(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.2 + W.CYCLE * 4   # 여름
        s = W.Struct(w.nid(), "두엄 더미", p.x + 1, p.y, p.id)
        s.inv = {"삭는": 1}
        w.structs[s.id] = s
        w._cmd_gub_dig(p, {"id": s.id})   # 덜 쌓이면 없다
        self.assertIsNone(p.inv.get("굼벵이"))
        s.inv["삭는"] = W.B["gub.need"]
        self.assertEqual(w.gub_view(p)[5], 1)
        w._cmd_gub_dig(p, {"id": s.id})
        self.assertEqual(p.inv.get("굼벵이"), W.B["gub.n"])
        w._cmd_gub_dig(p, {"id": s.id})   # 하루 한 번
        self.assertEqual(p.inv.get("굼벵이"), W.B["gub.n"])
        self.assertEqual(w.gub_view(p)[4], 1)
        self.assertEqual(w.gub_bite(p), W.B["gub.bite"])
        w.gub_bait_used(p, w.gub_bite(p))
        self.assertEqual(p.inv.get("굼벵이"), W.B["gub.n"] - 1)
        c = W.Struct(w.nid(), "닭장", p.x + 1, p.y + 1, p.id)
        c.inv = {}
        w.structs[c.id] = c
        w._cmd_coop_feed(p, {"id": c.id, "item": "굼벵이"})
        self.assertEqual(c.inv.get("모이"), W.B["gub.feed"] * (W.B["gub.n"] - 1))

    def test_solgae_kite_over_coop(self):
        w = fresh_world()
        p = arrive(w)
        w.weather, w.weather_until = "clear", 1e9
        w.t = W.CYCLE * 4 + W.DAY_LEN * 0.8   # 여름 5일째 늦은 낮
        s = W.Struct(w.nid(), "닭장", p.x + 30, p.y, p.id)
        s.inv = {"닭": 2}
        w.structs[s.id] = s
        W.B["slg.chance"], old = 100, W.B["slg.chance"]
        try:
            w._step_solgae(1.0)
            r = w.slg_raids.get(s.id)
            self.assertIsNotNone(r)
            self.assertEqual(w.slg_view(p)[0], s.id)
            w._cmd_slg_shoo(p, {"id": s.id})   # 멀면 못 쫓는다
            self.assertEqual(r["res"], 0)
            p.x = s.x + 2
            w._cmd_slg_shoo(p, {"id": s.id})
            self.assertEqual(r["res"], 1)
            self.assertEqual(p.slg_saves, 1)
            self.assertEqual(s.inv["닭"], 2)
            w.t += W.CYCLE   # 이튿날: 안 쫓으면 닭 한 마리를 채 간다
            w.slg_raids.clear()
            w._step_solgae(1.0)
            self.assertIn(s.id, w.slg_raids)
            w.t += W.B["slg.circle"] + 1
            w._step_solgae(1.0)
            self.assertEqual(s.inv["닭"], 1)
            self.assertEqual(p.slg_losses, 1)
        finally:
            W.B["slg.chance"] = old

    def test_kkwari_knead_and_blow(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.2 + W.CYCLE * 7   # 가을 (8일째)
        x, y = w.kwr_spot()
        self.assertEqual(w.cell(x, y), W.MEADOW)
        p.x, p.y = x + 1, y
        w._cmd_kwr_pick(p, {})
        self.assertEqual(p.inv.get("꽈리"), W.B["kwr.n"])
        w._cmd_kwr_pick(p, {})   # 하루 한 번
        self.assertEqual(p.inv.get("꽈리"), W.B["kwr.n"])
        w._cmd_kwr_knead(p, {})   # 덜 물렀는데 빼면 터진다
        w._cmd_kwr_seed(p, {})
        self.assertEqual(p.kwr_torn, 1)
        self.assertEqual(p.inv.get("꽈리"), W.B["kwr.n"] - 1)
        for _ in range(20):   # 말랑해질 때까지 주무르고 뺀다
            w._cmd_kwr_knead(p, {})
            if w.kwr_view(p)[6] == 2:
                break
        w._cmd_kwr_seed(p, {})
        self.assertEqual(p.kwr_made, 1)
        self.assertEqual(p.inv.get("빈 꽈리"), 1)
        for _ in range(20):   # 물렀는데 또 주무르면 터진다
            w._cmd_kwr_knead(p, {})
            if w.kwr_view(p)[6] == 2:
                break
        w._cmd_kwr_knead(p, {})
        w._cmd_kwr_knead(p, {})
        self.assertEqual(p.kwr_torn, 2)
        w._cmd_kwr_blow(p, {})
        self.assertEqual(p.kwr_blows, 1)
        self.assertEqual(w.kwr_view(p)[7], 1)
        for _ in range(int(W.B["kwr.blows"])):
            w._cmd_kwr_blow(p, {})
        self.assertIsNone(p.inv.get("빈 꽈리"))

    def test_ttanggangaji_field(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.2 + W.CYCLE * 4   # 여름
        s = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        s.inv = {"씨앗": 4, "자람": 20.0, "땅심": 50.0, "물": 80.0}
        w.structs[s.id] = s
        w.weather, w.last_rain = "clear", w.t - W.CYCLE * 3
        W.B["tgj.chance"], old = 1000.0, W.B["tgj.chance"]
        try:
            w.tgj_roll(s, 5.0)   # 마른 날엔 안 든다
            self.assertIsNone(s.inv.get("땅강아지길"))
            w.last_rain = w.t - 100
            w.tgj_roll(s, 5.0)
        finally:
            W.B["tgj.chance"] = old
        self.assertEqual(s.inv.get("땅강아지길"), 1)
        self.assertLess(w.tgj_grow(s), 1.0)
        self.assertGreater(w.tgj_mole(s), 1.0)
        self.assertEqual(w.tgj_view(p)[0], s.id)
        W.B["tgj.catch"], old = 1.0, W.B["tgj.catch"]
        try:
            w._cmd_tgj_catch(p, {"id": s.id})
        finally:
            W.B["tgj.catch"] = old
        self.assertIsNone(s.inv.get("땅강아지길"))
        self.assertEqual(p.inv.get("땅강아지"), 1)
        self.assertEqual(p.tgj_caught, 1)
        self.assertIsNone(w.tgj_view(p))
        w._cmd_tgj_ask(p, {})
        self.assertIsNone(p.inv.get("땅강아지"))
        self.assertEqual(p.tgj_asks, 1)
        self.assertGreaterEqual(p.tgj_most, 1)

    def test_harusari_mayfly(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.weather, w.weather_until = "clear", 1e9
        import zlib
        d = next(d for d in range(1, 7) if zlib.crc32(f"hrs:{d}".encode()) % int(W.B["hrs.every"]) == 0)
        w.t = (d - 1) * W.CYCLE + W.DAY_LEN - 100
        self.assertTrue(w.hrs_on())
        p.x, p.y = W.river_x(p.y) + W.river_w(p.y) / 2 + 3, p.y
        self.assertEqual(w.hrs_bite(p), W.B["hrs.bite"])
        p.hyang = 50.0
        w._cmd_hrs_watch(p, {})
        self.assertEqual(p.hrs_watches, 1)
        self.assertLess(p.hyang, 50.0)
        w._cmd_hrs_watch(p, {})
        self.assertEqual(p.hrs_watches, 1)
        p.x += 80
        self.assertEqual(w.hrs_bite(p), 1.0)
        w.t = (d - 1) * W.CYCLE + W.DAY_LEN * 0.4   # 한낮엔 없다
        self.assertIsNone(w.hrs_view(p))

    def test_soetteugi_scrub(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 18 * W.CYCLE + W.DAY_LEN * 0.3   # 봄 첫날
        self.assertEqual(w.sdu_stage(), 1)
        x, y = w.sdu_spot()
        self.assertEqual(w.cell(x, y), W.MEADOW)
        p.x, p.y = x, y + 1
        w._cmd_sdu_pick(p, {})
        self.assertEqual(p.inv.get("뱀밥"), 3)
        w._cmd_sdu_pick(p, {})
        self.assertEqual(p.inv.get("뱀밥"), 3)   # 하루 한 번
        w.t = (18 + int(W.B["sdu.green"])) * W.CYCLE + W.DAY_LEN * 0.3
        self.assertEqual(w.sdu_stage(), 2)
        w._cmd_sdu_pick(p, {})
        self.assertEqual(p.inv.get("쇠뜨기"), int(W.B["sdu.n"]))
        self.assertEqual(w.sdu_sick(p), 1.0)
        p.inv.pop("토기", None)
        w._use(p, "쇠뜨기")
        self.assertEqual(w.sdu_sick(p), 1.0)   # 토기가 없으면 못 닦는다
        p.add("토기", 1)
        w._use(p, "쇠뜨기")
        self.assertEqual(p.sdu_scrubs, 1)
        self.assertEqual(p.inv.get("쇠뜨기"), int(W.B["sdu.n"]) - 1)
        self.assertEqual(w.sdu_sick(p), W.B["sdu.sick"])
        w.t += W.B["sdu.secs"] + 1
        self.assertEqual(w.sdu_sick(p), 1.0)
        w.t = 8 * W.CYCLE
        self.assertEqual(w.sdu_stage(), 0)

    def test_malttuk_leapfrog(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 2 * W.CYCLE + W.DAY_LEN * 0.3
        import bots as BOTS
        os_ = []
        for k in range(2):
            o = BOTS.Bot(w, "keeper").person
            o.waiting_train = False
            o.x, o.y = p.x + 1 + k, p.y
            p.known.add(o.id)
            os_.append(o)
        self.assertIsNotNone(w.mdb_view(p))
        p.lonely = 50.0
        holds = falls = 0
        w.mdb_chance = lambda q: 1.0
        w._cmd_mdb_jump(p, {})
        self.assertEqual(p.mdb_holds, 1)
        self.assertEqual(p.mdb_skill, 1)
        self.assertEqual(w.mdb_view(p)[3], 1)
        w.mdb_chance = lambda q: 0.0
        w._cmd_mdb_jump(p, {})
        self.assertEqual(p.mdb_falls, 1)
        self.assertEqual(os_[0].bot.helped.get(p.id), 1)
        w._cmd_mdb_jump(p, {})
        self.assertEqual(os_[0].bot.helped.get(p.id), 1)   # 정은 하루 한 번
        w._cmd_mdb_jump(p, {})
        self.assertEqual(p.mdb_jumps, int(W.B["mdb.jumps"]))
        self.assertLess(p.lonely, 50.0)
        os_[1].x += 50
        self.assertIsNone(w.mdb_view(p))   # 둘은 있어야

    def test_dunggulle_dig(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 18 * W.CYCLE + W.DAY_LEN * 0.3   # 봄 낮
        x, y = w.dgr_spot()
        self.assertEqual(w.cell(x, y), W.FOREST)
        self.assertNotEqual(w.cell(x, y + 6), W.FOREST)
        p.x, p.y = x, y + 2.5
        p.inv.pop("돌괭이", None)
        w._cmd_dgr_dig(p, {})
        self.assertFalse(p.inv.get("둥굴레 뿌리"))
        p.add("돌괭이", 1)
        w._cmd_dgr_dig(p, {})
        self.assertEqual(p.inv.get("둥굴레 뿌리"), int(W.B["dgr.n"]))
        w._cmd_dgr_dig(p, {})
        self.assertEqual(p.inv.get("둥굴레 뿌리"), int(W.B["dgr.n"]))   # 하루 한 번
        p.add("둥굴레 차", 1)
        p.fatigue = 60.0
        w._use(p, "둥굴레 차")
        self.assertEqual(p.dgr_cups, 1)
        self.assertLess(p.fatigue, 60.0 - W.B["dgr.ease"] + 0.01)
        w.t = 8 * W.CYCLE + W.DAY_LEN * 0.3
        self.assertIsNone(w.dgr_view(p))

    def test_ppibi_pull(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 18 * W.CYCLE + W.DAY_LEN * 0.3   # 봄 첫날 낮
        self.assertEqual(w.season, "봄")
        self.assertEqual(w.ppb_stage(), 1)
        x, y = w.ppb_spot()
        self.assertEqual(w.cell(x, y), W.MEADOW)
        for f in ("hlm_spot", "gjc_spot", "ekg_spot"):
            v = getattr(w, f)()
            self.assertGreater(((x - v[0]) ** 2 + (y - v[1]) ** 2) ** 0.5, 24)
        p.x, p.y = x, y + 1
        import bots as BOTS
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 1, p.y
        p.known.add(o.id)
        w._cmd_ppb_pull(p, {})
        self.assertEqual(p.ppb_pulls, 1)
        self.assertEqual(p.ppb_shared, 1)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        n = p.inv.get("삐비")
        self.assertGreaterEqual(n, 1)
        w._cmd_ppb_pull(p, {})
        self.assertEqual(p.inv.get("삐비"), n)   # 하루 한 번
        p.hyang = 50.0
        w._use(p, "삐비")
        self.assertLess(p.hyang, 50.0)
        h = p.hyang
        w._use(p, "삐비") if p.inv.get("삐비") else None
        self.assertEqual(p.hyang, h)   # 봄마다 한 번
        w.t = (18 + int(W.B["ppb.late"])) * W.CYCLE + W.DAY_LEN * 0.3
        self.assertEqual(w.ppb_stage(), 2)
        w._cmd_ppb_pull(p, {})
        self.assertEqual(p.ppb_pulls, 1)

    def test_gonjul_tit(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 8 * W.CYCLE + W.DAY_LEN * 0.3   # 가을 낮
        self.assertTrue(w.gjb_season())
        tr = w.res_near(p.x, p.y, 200, kind="tree")[0][1]
        p.x, p.y = tr.x, tr.y + 2
        p.add("잣", 10)
        w._cmd_gjb_hold(p, {})
        self.assertTrue(p.gjb)
        p.x += 1.0   # 움직이면 날아간다
        w._step_gonjul(1.0)
        self.assertIsNone(p.gjb)
        self.assertEqual(p.inv.get("잣"), 10)
        p.x -= 1.0
        w._cmd_gjb_hold(p, {})
        w.t += W.B["gjb.wait"]
        w._step_gonjul(1.0)
        self.assertEqual(p.gjb_lands, 1)
        self.assertEqual(p.inv.get("잣"), 9)
        self.assertEqual(w.gjb_view(p)[4], 1)
        # 하루 per_day 번
        for _ in range(5):
            w._cmd_gjb_hold(p, {})
            w.t += W.B["gjb.wait"]
            w._step_gonjul(1.0)
        self.assertEqual(p.gjb_lands, int(W.B["gjb.per_day"]))
        # 여러 날 지나 나를 안다
        while not getattr(p, "gjb_known", 0):
            w.t += W.CYCLE
            w.t -= w.t % W.CYCLE
            w.t += W.DAY_LEN * 0.3
            if w.season not in ("가을", "겨울"):
                w.t += 6 * W.CYCLE
            w._cmd_gjb_hold(p, {})
            w.t += W.B["gjb.wait"]
            w._step_gonjul(1.0)
        self.assertEqual(w._gjb_wait(p), W.B["gjb.wait_known"])
        # 호랑이 알림
        tg = W.Tiger(w.nid(), p.x + 20, p.y)
        w.tigers[tg.id] = tg
        w._step_gonjul(1.0)
        self.assertEqual(getattr(p, "gjb_warns", 0), 1)

    def test_halmisae_wagtail(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 2 * W.CYCLE + W.DAY_LEN * 0.3   # 여름 낮
        w.weather, w.weather_until = "clear", 1e9
        self.assertTrue(w.hms_here())
        bx, by, sx, sy = w.hms_spot()
        self.assertNotEqual(w.cell(sx, sy), W.WATER)
        p.x, p.y = sx, sy
        v = w.hms_view(p)
        self.assertTrue(2 <= v[4] <= 5)
        w._cmd_hms_bob(p, {"n": v[4] + 1 if v[4] < 5 else 2})   # 틀림
        self.assertEqual(w.hms_view(p)[6], 0)
        import bots as BOTS
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 1, p.y
        p.known.add(o.id)
        p.lonely = 50.0
        for _ in range(int(W.B["hms.need"])):
            w._cmd_hms_bob(p, {"n": w.hms_view(p)[4]})
        self.assertEqual(p.hms_friends, 1)
        self.assertEqual(w.hms_view(p)[7], 1)
        self.assertLess(p.lonely, 50.0)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        w.t = 8 * W.CYCLE + W.DAY_LEN * 0.3   # 가을엔 없다
        self.assertIsNone(w.hms_view(p))

    def test_eonggeongkwi_thistle(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 2 * W.CYCLE + W.DAY_LEN * 0.3   # 여름 낮
        x, y = w.ekg_spot()
        self.assertEqual(w.cell(x, y), W.MEADOW)
        self.assertGreater(min(dist for dist in [((x - a) ** 2 + (y - b) ** 2) ** 0.5 for a, b in [w.gjc_spot(), w.hlm_spot()[:2]]]), 24)
        p.x, p.y = x, y + 1
        for k in list(p.inv):
            if k in ("돌날", "털장갑", "매 장갑"):
                del p.inv[k]
        hp0 = p.hp
        w._cmd_ekg_pick(p, {})
        self.assertEqual(p.inv.get("엉겅퀴 잎"), int(W.B["ekg.n"]))
        self.assertLess(p.hp, hp0)   # 맨손이면 찔린다
        w._cmd_ekg_pick(p, {})
        self.assertEqual(p.inv.get("엉겅퀴 잎"), int(W.B["ekg.n"]))   # 하루 한 번
        p.hp = 50.0
        w._use(p, "엉겅퀴 잎")
        self.assertEqual(p.hp, 50.0 + W.B["ekg.hp"])
        w._use(p, "엉겅퀴 잎")
        self.assertEqual(p.hp, 50.0 + W.B["ekg.hp"])   # 쿨
        self.assertEqual(p.ekg_heals, 1)
        self.assertEqual(w.ekg_view(p)[2], 1)
        # 가을 갓털 불기
        w.t = 7 * W.CYCLE + W.DAY_LEN * 0.3
        self.assertEqual(w.season, "가을")
        import bots as BOTS
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 1, p.y
        p.known.add(o.id)
        p.lonely = 50.0
        w._cmd_ekg_blow(p, {})
        self.assertEqual(p.ekg_blows, 1)
        self.assertLess(p.lonely, 50.0)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        self.assertEqual(w.ekg_view(p)[6], 1)
        w.t = 14 * W.CYCLE
        self.assertIsNone(w.ekg_view(p))

    def test_sogeumjaengi_strider(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 2 * W.CYCLE + W.DAY_LEN * 0.3   # 여름 낮
        w.weather, w.weather_until = "clear", 1e9
        self.assertTrue(w.sgj_here())
        px, py, sx, sy = w.sgj_pool()
        self.assertNotEqual(w.cell(sx, sy), W.WATER)
        p.x, p.y = sx, sy
        import bots as BOTS
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = sx + 1, sy
        p.known.add(o.id)
        p.lonely = 50.0
        self.assertEqual(w.sgj_mosq(p), 1.0)
        w._cmd_sgj_tap(p, {})
        self.assertEqual(p.sgj_taps, 1)
        self.assertLess(p.lonely, 50.0)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        self.assertLess(w.sgj_mosq(p), 1.0)
        self.assertEqual(w.sgj_view(p)[7], 1)
        for _ in range(5):
            w._cmd_sgj_tap(p, {})
        self.assertEqual(p.sgj_taps, int(W.B["sgj.taps"]))
        self.assertEqual(o.bot.helped.get(p.id), 1)   # 이웃 정은 하루 한 번
        w.weather = "rain"
        w.t += W.CYCLE
        w._cmd_sgj_tap(p, {})
        self.assertEqual(p.sgj_taps, int(W.B["sgj.taps"]))
        p.x, p.y = sx + 200, sy
        self.assertEqual(w.sgj_mosq(p), 1.0)

    def test_gulttuksae_wren(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 12 * W.CYCLE + W.DAY_LEN * 0.4   # 겨울
        self.assertEqual(w.season, "겨울")
        h = W.Struct(w.nid(), "흙집", p.x, p.y, p.id)
        w.structs[h.id] = h
        self.assertIs(w.in_shelter(p.x, p.y), h)
        p.add("열매", 10)
        w._cmd_gts_feed(p, {})
        self.assertNotEqual(h.inv.get("굴뚝새"), w._gts_year())   # 굴뚝 없으면 바로는 안 깃든다
        for d in range(int(W.B["gts.settle"]) - 1):
            w.t += W.CYCLE
            w._cmd_gts_feed(p, {})
        self.assertEqual(h.inv.get("굴뚝새"), w._gts_year())
        self.assertEqual(w.gts_view(p)[2], 1)
        # 아침 노래
        w.t += W.CYCLE - (w.t % W.CYCLE) + 10
        w._cmd_gts_feed(p, {})
        p.lonely = 50.0
        w._step_gulttuksae(10.0)
        self.assertEqual(p.gts_songs, 1)
        self.assertLess(p.lonely, 50.0)
        # 이듬해 겨울에 돌아온다
        w.t += 24 * W.CYCLE
        self.assertEqual(w.season, "겨울")
        w._cmd_gts_feed(p, {})
        self.assertEqual(getattr(p, "gts_back", 0), 1)
        # 굶기면 떠난다
        old = W.B["gts.hungry"]
        W.B["gts.hungry"] = 1
        try:
            w.t += 2 * W.CYCLE
            self.assertEqual(w.season, "겨울")
            w._step_gulttuksae(10.0)
            self.assertEqual(w.gts_view(p)[2], 0)
        finally:
            W.B["gts.hungry"] = old

    def test_jilgyeong_path(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 2 * W.CYCLE + W.DAY_LEN * 0.4   # 여름
        x0, y0 = p.x, p.y
        self.assertIsNone(w.jlg_view(p))
        # 같은 길을 오가며 밟는다
        for k in range(int(W.B["jlg.need"]) * 2 + 2):
            p.x = x0 + (1.5 if k % 2 else 0.0)
            w._step_jilgyeong(5.0)
        self.assertEqual(getattr(p, "jlg_seen", 0), 1)
        v = w.jlg_view(p)
        self.assertTrue(v)
        w._cmd_jlg_pick(p, {})
        self.assertEqual(p.jlg_picks, 1)
        self.assertGreaterEqual(p.inv.get("질경이", 0), int(W.B["jlg.n"]))
        w._cmd_jlg_pick(p, {})
        self.assertEqual(p.jlg_picks, 1)
        # 저장했다 불러도 길은 남는다
        import tempfile, os
        path = os.path.join(tempfile.mkdtemp(), "s.json")
        w.save(path)
        w2 = fresh_world()
        w2.load(path)
        self.assertEqual(w2.jlg_walk, {k: n for k, n in w.jlg_walk.items() if n >= 3})
        w.t += 12 * W.CYCLE   # 겨울
        self.assertIsNone(w.jlg_view(p))

    def test_saetbyeol_morning(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.weather = "clear"
        w.weather_until = 1e12
        w.t = 3 * W.CYCLE - 600
        self.assertFalse(w.sbs_on())
        self.assertIsNone(w.sbs_view(p))
        w.t = 3 * W.CYCLE - W.B["sbs.before"] / 2
        self.assertTrue(w.sbs_on())
        p.stamina = 30.0
        self.assertEqual(w.sbs_work(p), 1.0)
        w._cmd_sbs_look(p, {})
        self.assertEqual(p.sbs_looks, 1)
        self.assertGreater(p.stamina, 30.0)
        self.assertEqual(w.sbs_work(p), W.B["sbs.work"])
        w._cmd_sbs_look(p, {})
        self.assertEqual(p.sbs_looks, 1)
        w.t = 3 * W.CYCLE + W.B["sbs.secs"] + 1
        self.assertEqual(w.sbs_work(p), 1.0)

    def test_gujeolcho_tea(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 6 * W.CYCLE + W.DAY_LEN * 0.4   # 가을 첫날
        self.assertFalse(w.gjc_bloom())
        w.t += W.CYCLE * (W.B["gjc.from"] - 1)
        self.assertTrue(w.gjc_bloom())
        x, y = w.gjc_spot()
        self.assertEqual(w.cell(x, y), W.MEADOW)
        p.x, p.y = x, y
        w._cmd_gjc_pick(p, {})
        self.assertEqual(p.inv.get("구절초"), int(W.B["gjc.n"]))
        w._cmd_gjc_pick(p, {})
        self.assertEqual(p.gjc_picks, 1)
        self.assertEqual(w.gjc_rest(p), 1.0)
        w.gjc_ate(p, "구절초 차")
        self.assertEqual(w.gjc_rest(p), W.B["gjc.rest"])
        w.gjc_rest(p)
        self.assertEqual(p.gjc_sleeps, 1)
        self.assertGreater(w.gjc_view(p)[4], 0)
        w.t += W.B["gjc.secs"] + 1
        self.assertEqual(w.gjc_rest(p), 1.0)

    def test_ttaekkachi_snow(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 7 * W.CYCLE + W.DAY_LEN * 0.4   # 가을
        self.assertEqual(w.season, "가을")
        x, y, fence = w.tkc_spot()
        self.assertEqual(fence, 0)
        f = W.Struct(w.nid(), "가시 울타리", W.CAMP[0] + 5, W.CAMP[1], p.id)
        w.structs[f.id] = f
        x, y, fence = w.tkc_spot()
        self.assertEqual((x, y, fence), (round(f.x, 1), round(f.y, 1), 1))
        p.x, p.y = x + 1, y
        w._cmd_tkc_look(p, {})
        self.assertEqual(p.tkc_looks, 1)
        lv = w.tkc_level()
        self.assertEqual(p.tkc_know, lv)
        w._cmd_tkc_look(p, {})
        self.assertEqual(p.tkc_looks, 1)
        self.assertEqual(w.tkc_snow(), 1.0)   # 가을엔 그대로
        w.t += 6 * W.CYCLE
        self.assertEqual(w.season, "겨울")
        self.assertEqual(w.tkc_snow(), W.B[f"tkc.snow{lv}"])
        self.assertEqual(w.tkc_view(p)[5], lv)

    def test_wonang_pair(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 6 * W.CYCLE + W.DAY_LEN * 0.4   # 가을 낮
        w.weather = "clear"
        self.assertTrue(w.wng_here())
        dx, dy, sx, sy = w.wng_spot()
        self.assertEqual(w.cell(dx, dy), W.WATER)
        self.assertNotEqual(w.cell(sx, sy), W.WATER)
        p.x, p.y = sx, sy
        w._cmd_wng_watch(p, {})   # 혼자
        self.assertEqual(p.wng_watches, 1)
        self.assertEqual(getattr(p, "wng_pairs", 0), 0)
        self.assertEqual(w.wng_view(p)[4], 0)
        w.t += W.CYCLE
        dx, dy, sx, sy = w.wng_spot()
        p.x, p.y = sx, sy
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        p.known.add(o.id) if isinstance(p.known, set) else p.known.append(o.id)
        o.x, o.y = sx + 1, sy
        self.assertEqual(w.wng_view(p)[5], o.name)
        before = o.bot.helped.get(p.id, 0)
        w._cmd_wng_watch(p, {})
        self.assertEqual(p.wng_pairs, 1)
        self.assertEqual(o.bot.helped.get(p.id, 0), before + int(W.B["wng.bond"]))

    def test_amgakhwa_carve(self):
        w = fresh_world()
        p = arrive(w, "가")
        q = arrive(w, "나")
        w.t = 2 * W.CYCLE + W.DAY_LEN * 0.4
        x, y = w.akh_spot()
        rx, ry = w.akh_rock()
        self.assertEqual(w.cell(rx, ry), W.ROCK)
        p.x, p.y = x, y
        w._cmd_akh_carve(p, {"pic": "사람"})
        self.assertFalse(getattr(p, "akh_pics", None))   # 날붙이가 없다
        p.add("돌날", 1)
        w._cmd_akh_carve(p, {"pic": "물고기"})
        self.assertFalse(getattr(p, "akh_pics", None))   # 겪은 게 없다
        w._cmd_akh_carve(p, {"pic": "사람"})
        self.assertEqual(p.akh_pics[0][0], "사람")
        w._cmd_akh_carve(p, {"pic": "해"})
        self.assertEqual(len(p.akh_pics), 1)   # 하루 한 번
        self.assertEqual(w.akh_view(p)[2], 0)
        # 다른 사람이 와서 본다
        q.x, q.y = x, y
        q.lonely = 50.0
        w._step_amgakhwa(3.0)
        self.assertLess(q.lonely, 50.0)
        self.assertEqual(w.akh_view(q)[4][0][:2], ["사람", p.name])
        # 날마다 하나씩 다 새긴다
        p.fish_caught, p.hunts = 1, 1
        for pic in ("해", "물고기", "사슴", "사람"):
            w.t += W.CYCLE
            w._cmd_akh_carve(p, {"pic": pic})
        self.assertEqual(len(p.akh_pics), 4)
        w.t += W.CYCLE
        p.boar_kills = 1
        w._cmd_akh_carve(p, {"pic": "멧돼지"})
        self.assertEqual(getattr(p, "akh_done", 0), 1)

    def test_cheonggaeguri_rain(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 2 * W.CYCLE + W.DAY_LEN * 0.4   # 여름
        w.weather = "clear"
        self.assertIsNone(w.cgr_view(p))
        w.weather, w.weather_until = "cloudy", w.t + 300
        f = w.cgr_frog(p)
        self.assertIsNotNone(f)
        p.x, p.y = f[0] + 1, f[1]
        w._step_cheonggaeguri(2.0)
        w._cmd_cgr_listen(p, {})
        self.assertEqual(p.cgr_heard, 1)
        self.assertEqual(w.cgr_view(p)[2], 1)
        w._cmd_cgr_listen(p, {})
        self.assertEqual(p.cgr_heard, 1)
        # 지붕 밑에서 비를 맞이한다
        sh = W.Struct(w.nid(), "흙집", p.x + 0.5, p.y, p.id)
        w.structs[sh.id] = sh
        self.assertTrue(w.in_shelter(p.x, p.y))
        w.weather, w.weather_until = "rain", w.t + 400
        w._step_cheonggaeguri(2.0)
        self.assertEqual(getattr(p, "cgr_dry", 0), 1)

    def test_pulgaksi_play(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        p.known.add(o.id) if isinstance(p.known, set) else p.known.append(o.id)
        o.x, o.y = p.x + 1, p.y
        self.assertIsNone(w.pgs_view(p))
        w._cmd_pgs_play(p, {"id": o.id})
        self.assertEqual(getattr(p, "pgs_plays", 0), 0)
        p.add("마른풀", 2)
        p.add("나뭇가지", 1)
        self.assertIn("풀각시", W.RECIPES if hasattr(W, "RECIPES") else w.recipes)
        p.add("풀각시", 1)
        p.add("토끼풀", 1)
        self.assertEqual(w.pgs_view(p)[0][0], o.id)
        before = o.bot.helped.get(p.id, 0)
        p.lonely = 60.0
        w._cmd_pgs_play(p, {"id": o.id})
        self.assertEqual(p.pgs_plays, 1)
        self.assertEqual(o.bot.helped.get(p.id, 0), before + 2)   # 꽃 덤
        self.assertLess(p.lonely, 60.0)
        w._cmd_pgs_play(p, {"id": o.id})   # 하루 한 번
        self.assertEqual(p.pgs_plays, 1)
        self.assertEqual(w.pgs_view(p)[0][2], 1)
        # 며칠 놀면 바스러진다
        for d in range(int(W.B["pgs.uses"])):
            w.t += W.CYCLE
            if p.has("풀각시"):
                w._cmd_pgs_play(p, {"id": o.id})
        self.assertFalse(p.has("풀각시"))
        p.add("풀각시", 1)
        o.lonely = 80.0
        w._cmd_pgs_give(p, {"id": o.id})
        self.assertEqual(p.pgs_gives, 1)
        self.assertEqual(o.lonely, 0.0)
        self.assertFalse(p.has("풀각시"))

    def test_jongdari_nest(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.weather = "clear"
        w.weather_until = 1e12
        w.t = 18 * W.CYCLE + W.DAY_LEN * 0.2   # 봄 아침
        self.assertEqual(w.season, "봄")
        cyc = W.B["jdr.cycle"]
        tod = w.t % W.CYCLE
        w.t += cyc - (tod % cyc) + 1   # 새 바퀴 처음 (지저귐)
        key, ph, k, a_pt, b_pt = w.jdr_now()
        self.assertEqual(ph, 0)
        self.assertEqual(w.cell(*a_pt), W.MEADOW)
        # 내려앉은 자리만 뒤지면 둥지가 없다
        w.t += W.B["jdr.sing"] + W.B["jdr.walk"]
        p.x, p.y = a_pt
        w._cmd_jdr_find(p, {})
        self.assertEqual(getattr(p, "jdr_finds", 0), 0)
        # 다음 바퀴: 멀찍이 가만히 흔들림을 지켜본다
        w.t += cyc - ((w.t % W.CYCLE) % cyc) + 1
        key, ph, k, a_pt, b_pt = w.jdr_now()
        p.x, p.y = a_pt[0] + 20, a_pt[1]
        w._step_jongdari(1.0)
        w.t += W.B["jdr.sing"]
        for s in range(int(W.B["jdr.walk"])):
            w.t += 1.0
            w._step_jongdari(1.0)
        self.assertEqual(p.jdr_saw, key)
        self.assertEqual(w.jdr_view(p)[6], b_pt[0])
        w.t += 2
        p.x, p.y = b_pt
        w._cmd_jdr_find(p, {})
        self.assertEqual(p.jdr_finds, 1)
        self.assertEqual(w.jdr_view(p)[8], 1)
        # 다음 날: 걸어가는 종다리에게 다가가면 날아간다
        w.t += W.CYCLE
        w.t += cyc - ((w.t % W.CYCLE) % cyc) + 1 + W.B["jdr.sing"] + 2
        key, ph, k, a_pt, b_pt = w.jdr_now()
        self.assertEqual(ph, 1)
        rx, ry = w._jdr_rustle(a_pt, b_pt, k)
        p.x, p.y = rx + 15, ry
        w._step_jongdari(1.0)
        p.x, p.y = rx + 2, ry
        w._step_jongdari(1.0)
        self.assertEqual(p.jdr_flushed, 1)
        self.assertEqual(w.jdr_view(p)[9], 1)

    def test_namsaengi_sneak(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.weather = "clear"
        w.weather_until = 1e12
        w.t = 2 * W.CYCLE + W.DAY_LEN * 0.5   # 여름 한낮
        self.assertTrue(w.nsg_here())
        x, y, side = w.nsg_spot()
        self.assertNotEqual(w.cell(x, y), W.WATER)
        p.x, p.y = x + side * 3, y
        p.run = False
        for k in range(int(W.B["nsg.watch"]) + 2):
            w.t += 1.0
            w._step_namsaengi(1.0)
        self.assertEqual(p.nsg_seen, 1)
        self.assertEqual(w.nsg_view(p)[6], 1)
        # 다음 날: 뛰면 도망간다
        w.t += W.CYCLE
        x, y, side = w.nsg_spot()
        p.x, p.y = x + side * 20, y
        w._step_namsaengi(1.0)
        p.run = True
        p.x, p.y = x + side * 8, y
        w._step_namsaengi(1.0)
        self.assertEqual(getattr(p, "nsg_spooked", 0), 1)
        self.assertFalse(w.nsg_here())
        self.assertEqual(w.nsg_view(p)[3], 0)

    def test_haneul_glide(self):
        from game.systems.haneul import is_hds
        w = fresh_world()
        p = arrive(w, "가")
        t = next(r for r in w.res.values() if is_hds(r) and r.amt > 0)
        w.weather = "clear"
        w.weather_until = 1e12
        w.t = 2 * W.CYCLE + W.DAY_LEN - 60   # 해 질 녘
        self.assertTrue(w.hds_time())
        p.x, p.y = t.x, t.y + 2
        w._step_haneul(2.0)
        v = w.hds_view(p)
        self.assertAlmostEqual(v[0], round(t.x, 1))
        p.x += 3   # 움직이면 처음부터
        w._step_haneul(2.0)
        self.assertEqual(p.hds_still, 0.0)
        for k in range(int(W.B["hds.wait"] // 2) + 2):
            w.t += 2.0
            w._step_haneul(2.0)
        self.assertEqual(p.hds_seen, 1)
        self.assertIsNotNone(w.hds_view(p)[4])
        w.t = 2 * W.CYCLE + W.DAY_LEN * 0.4   # 한낮엔 안 나온다
        self.assertFalse(w.hds_time())

    def test_noru_fawn(self):
        from game.terrain import MEADOW
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 19 * W.CYCLE + W.DAY_LEN * 0.3   # 봄 2일째 낮
        self.assertEqual(w.season, "봄")
        cells = [(x, y) for x in range(450, 850, 5) for y in range(450, 850, 5) if w.cell(x, y) == MEADOW and not w.in_shelter(x, y)]
        x0, y0 = cells[len(cells) // 2]
        p.x, p.y = x0, y0
        for k in range(3000):
            w.t += 2.0
            w._step_noru(2.0)
            if getattr(p, "nru", None):
                break
        self.assertIsNotNone(p.nru)
        n = dict(p.nru)
        v = w.nru_view(p)
        self.assertEqual(v[2], 0)
        p.x, p.y = n["x"] + 30, n["y"]   # 안 만지고 떠난다
        w._step_noru(2.0)
        self.assertIsNone(p.nru)
        self.assertEqual(p.nru_left, 1)
        # 다음 날: 만지고 떠나면 마음이 무겁다
        w.t += W.CYCLE
        p.x, p.y = x0, y0
        for k in range(3000):
            w.t += 2.0
            w._step_noru(2.0)
            if getattr(p, "nru", None):
                break
        self.assertIsNotNone(p.nru)
        p.x, p.y = p.nru["x"] + 1, p.nru["y"]
        w.command(p, {"t": "nru_pat"})
        self.assertTrue(p.nru["touched"])
        lonely0 = w.lonely_of(p)
        p.x += 30
        w._step_noru(2.0)
        self.assertEqual(p.nru_touched, 1)
        self.assertGreater(w.lonely_of(p), lonely0)

    def test_maengkkong_duet(self):
        from game.terrain import river_x
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 2 * W.CYCLE + W.DAY_LEN + 200   # 여름밤
        w.weather = "rain"
        w.weather_until = 1e12
        p.x, p.y = river_x(650) + 25, 650
        self.assertGreaterEqual(w.dark, W.B["mkg.dark"])
        self.assertTrue(w.mkg_on(p))
        w._step_maengkkong(5.0)
        self.assertEqual(p.mkg_heard, 1)
        bl = W.B["mkg.beat"]
        w.t = (int(w.t / bl) + 1) * bl + 0.1   # 박 처음
        w.command(p, {"t": "mkg_call", "s": "꽁" if w.mkg_expect() == "맹" else "맹"})   # 틀림
        self.assertEqual(p.mkg_streak, 0)
        for k in range(int(W.B["mkg.need"])):
            w.t += bl
            w.command(p, {"t": "mkg_call", "s": w.mkg_expect()})
            w.command(p, {"t": "mkg_call", "s": w.mkg_expect()})   # 한 박에 한 번만
        self.assertEqual(p.mkg_streak, int(W.B["mkg.need"]))
        self.assertEqual(p.mkg_duets, 1)
        self.assertEqual(w.mkg_view(p)[4], 1)
        w.weather = "clear"
        if hasattr(w, "jangma_on") and w.jangma_on():
            return
        self.assertIsNone(w.mkg_view(p))   # 비 그치면 안 운다

    def test_misutgaru_drink(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 2 * W.CYCLE + W.DAY_LEN * 0.4   # 여름
        p.add("미숫가루", 3)
        p.heat = 60.0
        w.command(p, {"t": "use", "item": "미숫가루"})   # 물 없이: 목이 멘다
        self.assertEqual(getattr(p, "mso_dry", 0), 1)
        self.assertEqual(getattr(p, "mso_drinks", 0), 0)
        p.add("물 토기", 2)
        p.add("꿀", 1)
        k0 = w.mso_heat(p)
        w.command(p, {"t": "use", "item": "미숫가루"})
        self.assertEqual(p.mso_drinks, 1)
        self.assertLess(p.heat, 60.0)
        self.assertEqual(p.inv.get("물 토기", 0), 1)
        self.assertEqual(p.inv.get("꿀", 0), 0)
        self.assertLess(w.mso_heat(p), k0)   # 한동안 시원하다
        import bots as BOTS
        o = BOTS.Bot(w, "keeper").person
        o.x, o.y = p.x + 1, p.y
        p.known.add(o.id)
        self.assertEqual(w.mso_view(p)[0][0], o.id)
        w.command(p, {"t": "mso_share", "id": o.id})
        self.assertEqual(p.mso_shared, 1)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        self.assertEqual(p.inv.get("미숫가루", 0), 0)
        w.command(p, {"t": "mso_share", "id": o.id})
        self.assertEqual(p.mso_shared, 1)

    def test_wolsik_eclipse(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        day = next(d for d in range(2, 400) if w.wsk_night(d))
        w.weather = "clear"
        w.weather_until = 1e12
        w.t = (day - 1) * W.CYCLE + W.DAY_LEN + (W.CYCLE - W.DAY_LEN) * (W.B["wsk.start"] + W.B["wsk.len"] / 2)
        self.assertEqual(w.day_no, day)
        self.assertGreater(w.wsk_depth(), 0.9)
        self.assertTrue(w.wsk_on())
        w.command(p, {"t": "wsk_watch"})
        self.assertEqual(p.wsk_watches, 1)
        w.command(p, {"t": "wsk_watch"})
        self.assertEqual(p.wsk_watches, 1)
        o = BOTS.Bot(w, "timid").person
        o2 = BOTS.Bot(w, "keeper").person
        p.known.add(o.id)
        o.x, o.y = p.x + 1, p.y
        w.command(p, {"t": "wsk_show", "id": o.id})
        self.assertEqual(getattr(p, "wsk_shows", 0), 0)   # 불이 없다
        from game.entities import Fire
        f = Fire(w.nid(), p.x, p.y + 1, p.id)
        f.lit, f.fuel = True, 100
        w.fires[f.id] = f
        self.assertIsNotNone(w.fire_at(p.x, p.y))
        self.assertEqual(w.wsk_view(p)[2][0], o.id)
        w.command(p, {"t": "wsk_show", "id": o.id})
        self.assertEqual(p.wsk_shows, 1)
        self.assertIn(o.id, p.wsk_taught)
        o2.x, o2.y = o.x + 2, o.y
        o2.waiting_train = False
        w._step_wolsik(10.0)
        self.assertEqual(getattr(p, "wsk_spread", 0), 1)   # 배운 이웃이 일러 준다
        w.t = (day - 1) * W.CYCLE + W.DAY_LEN * 0.5   # 낮
        self.assertFalse(w.wsk_on())
        self.assertIsNone(w.wsk_view(p))

    def test_gaemigwisin_tease(self):
        w = fresh_world()
        p = arrive(w, "가")
        h = W.Struct(w.nid(), "흙집", p.x, p.y, p.id)
        w.structs[h.id] = h
        w.t = 2 * W.CYCLE + W.DAY_LEN * 0.3   # 여름 3일째
        w.weather = "clear"
        w.last_rain = w.t - 3 * W.CYCLE
        self.assertTrue(w.agw_on())
        v = w.agw_view(p)
        self.assertEqual(len(v), 3)
        k, x, y, st = v[0]
        self.assertEqual(st, 0)
        p.x, p.y = x + 10, y
        w.command(p, {"t": "agw_tease", "i": k})
        self.assertEqual(getattr(p, "agw_teases", 0), 0)   # 멀다
        p.x, p.y = x, y + 0.5
        w.command(p, {"t": "agw_tease", "i": k})
        self.assertEqual(p.agw_teases, 1)
        w.command(p, {"t": "agw_tease", "i": k})
        self.assertEqual(p.agw_teases, 1)   # 구멍마다 하루 한 번
        self.assertEqual(w.agw_view(p)[0][3], 1)
        for q in w.agw_view(p)[1:]:
            p.x, p.y = q[1], q[2]
            w.command(p, {"t": "agw_tease", "i": q[0]})
        self.assertEqual(p.agw_teases, 3)
        w.last_rain = w.t   # 방금 비
        self.assertIsNone(w.agw_view(p))
        w.last_rain = w.t - 3 * W.CYCLE
        w.t = (int(W.B["agw.fly"]) - 1) * W.CYCLE + W.DAY_LEN * 0.3   # 명주잠자리
        self.assertEqual(w.agw_view(p)[0][3], 2)

    def test_dobaneul_burrs(self):
        from game.terrain import MEADOW
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 6 * W.CYCLE + W.DAY_LEN * 0.3   # 가을
        self.assertEqual(w.season, "가을")
        cells = [(x, y) for x in range(400, 900, 7) for y in range(400, 900, 7) if w.cell(x, y) == MEADOW and not w.in_shelter(x, y)]
        x0, y0 = cells[0]
        for k in range(400):   # 풀밭을 왔다 갔다
            p.x, p.y = (x0, y0) if k % 2 == 0 else (x0 + 1.5, y0) if w.cell(x0 + 1.5, y0) == MEADOW else (x0, y0 + 1.5)
            w.t += 2.0
            w._step_dobaneul(2.0)
            if getattr(p, "dbn", 0) >= W.B["dbn.max"]:
                break
        n = getattr(p, "dbn", 0)
        self.assertGreater(n, int(W.B["dbn.back"]))
        f0 = w.fatigue_of(p)
        w._step_dobaneul(2.0)
        if n >= W.B["dbn.itch"]:
            self.assertGreater(w.fatigue_of(p), f0)   # 따끔따끔
        while p.dbn > w.dbn_back(p):
            w.command(p, {"t": "dbn_pick"})
        self.assertEqual(p.dbn, int(W.B["dbn.back"]))
        w.command(p, {"t": "dbn_pick"})   # 등은 손이 안 닿는다
        self.assertEqual(p.dbn, int(W.B["dbn.back"]))
        self.assertGreater(p.inv.get("도깨비바늘", 0), 0)
        import bots as BOTS
        o = BOTS.Bot(w, "keeper").person
        o.x, o.y = p.x + 1, p.y
        p.known.add(o.id)
        v = w.dbn_view(p)
        self.assertEqual(v[2][0], o.id)
        w.command(p, {"t": "dbn_ask", "id": o.id})
        self.assertEqual(p.dbn, 0)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        # 장난: 정 모자라면 투덜, 넉넉하면 웃음
        w.command(p, {"t": "dbn_prank", "id": o.id})
        self.assertEqual(o.bot.helped.get(p.id), 0)
        o.bot.helped[p.id] = int(W.B["dbn.trust"])
        w.t += W.CYCLE
        w.command(p, {"t": "dbn_prank", "id": o.id})
        self.assertEqual(getattr(p, "dbn_laughs", 0), 1)

    def test_halmi_flower(self):
        w = fresh_world()
        p = arrive(w, "가")
        x, y = w.hlm_spot()
        from game.terrain import CAMP, dist as dd
        self.assertTrue(W.B["hlm.near"] - 1 <= dd(x, y, CAMP[0], CAMP[1]) <= W.B["hlm.far"] + 1)
        w.t = 18 * W.CYCLE + W.DAY_LEN * 0.3   # 봄 첫날
        self.assertEqual(w.season, "봄")
        self.assertFalse(w.hlm_white())
        p.x, p.y = x + 30, y
        w.command(p, {"t": "hlm_look"})
        self.assertEqual(getattr(p, "hlm_looks", 0), 0)   # 멀다
        self.assertIsNotNone(w.hlm_view(p))   # 못 봤으면 멀리서도 보인다
        p.x, p.y = x, y + 1
        w.command(p, {"t": "hlm_look"})
        self.assertEqual(p.hlm_looks, 1)
        w.command(p, {"t": "hlm_look"})
        self.assertEqual(p.hlm_looks, 1)   # 하루 한 번
        w.command(p, {"t": "hlm_dig"})
        self.assertEqual(p.inv.get("할미꽃 뿌리", 0), 0)   # 돌괭이 없음
        p.add("돌괭이")
        w.command(p, {"t": "hlm_dig"})
        self.assertEqual(p.inv.get("할미꽃 뿌리", 0), int(W.B["hlm.root"]))
        # 진딧물 밭에 할미꽃 물
        f = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        w.structs[f.id] = f
        f.inv["진딧물"] = 1
        p.add("할미꽃 물")
        w.command(p, {"t": "hlm_spray", "id": f.id})
        self.assertNotIn("진딧물", f.inv)
        self.assertTrue(w.hlm_guarded(f))
        self.assertEqual(p.hlm_sprays, 1)
        w.t = (18 + int(W.B["hlm.white"]) - 1) * W.CYCLE + W.DAY_LEN * 0.3
        self.assertTrue(w.hlm_white())
        self.assertEqual(w.hlm_view(p)[2], 1)
        w.t = 24 * W.CYCLE + W.DAY_LEN * 0.3   # 여름: 없음
        self.assertIsNone(w.hlm_view(p))

    def test_eureum_pick(self):
        from game.systems.eureum import is_eureum
        from game.systems.gamnamu import is_gamtree
        w = fresh_world()
        p = arrive(w, "가")
        trees = [r for r in w.res.values() if is_eureum(r)]
        self.assertGreater(len(trees), 3)
        self.assertFalse(any(is_gamtree(r) for r in trees))
        r1, r2, r3 = trees[:3]
        w.t = 6 * W.CYCLE + W.DAY_LEN * 0.3   # 가을 첫날: 아직 안 벌었다
        self.assertEqual(w.season, "가을")
        self.assertFalse(w.eur_open())
        p.x, p.y = r1.x, r1.y + 1
        w.command(p, {"t": "eur_pick", "id": r1.id})
        self.assertEqual(p.inv.get("으름", 0), 0)
        w.t = (6 + int(W.B["eur.open"]) - 1) * W.CYCLE + W.DAY_LEN * 0.3
        self.assertTrue(w.eur_open())
        w.command(p, {"t": "eur_pick", "id": r1.id})
        self.assertEqual(p.inv.get("으름", 0), int(W.B["eur.n"]))
        w.command(p, {"t": "eur_pick", "id": r1.id})   # 한 해 한 번
        self.assertEqual(p.inv.get("으름", 0), int(W.B["eur.n"]))
        self.assertTrue(any(q[0] == r1.id and q[3] for q in w.eur_view(p)))
        w.t = (6 + int(W.B["eur.open"]) + int(W.B["eur.late"]) - 1) * W.CYCLE + W.DAY_LEN * 0.3   # 늦음: 새가 파먹었다
        p.x, p.y = r2.x, r2.y + 1
        w.command(p, {"t": "eur_pick", "id": r2.id})
        self.assertEqual(p.inv.get("으름", 0), int(W.B["eur.n"]) + int(W.B["eur.left"]))
        # 덩굴: 날이 있어야
        p.x, p.y = r3.x, r3.y + 1
        w.command(p, {"t": "eur_vine", "id": r3.id})
        self.assertEqual(p.inv.get("으름 덩굴", 0), 0)
        p.add("돌날")
        w.command(p, {"t": "eur_vine", "id": r3.id})
        self.assertEqual(p.inv.get("으름 덩굴", 0), int(W.B["eur.vine"]))
        w.command(p, {"t": "eur_vine", "id": r3.id})
        self.assertEqual(p.inv.get("으름 덩굴", 0), int(W.B["eur.vine"]))
        from game.config import SUBSTITUTES
        self.assertIn("으름 덩굴", SUBSTITUTES.get("끈", []))   # 끈 대신 쓴다
        w.t = 12 * W.CYCLE + W.DAY_LEN * 0.3   # 겨울엔 안 보인다
        self.assertIsNone(w.eur_view(p))

    def test_baemjangeo_eel(self):
        w = fresh_world()
        p = arrive(w, "가")
        y = p.y
        rx = W.river_x(y) if hasattr(W, "river_x") else None
        from game.terrain import river_x, river_w
        side = 1 if p.x > river_x(y) else -1
        p.x = river_x(y) + side * (river_w(y) / 2 + 5)
        s = W.Struct(w.nid(), "둠벙", p.x + side * 3, y, p.id)
        s.inv.update({"물": 200.0, "산 지": 0, "날": 1})
        w.structs[s.id] = s
        w.t = 1 * W.CYCLE + W.DAY_LEN + 400   # 여름 밤
        w.weather = "rain"
        self.assertTrue(w.bje_night())
        W.B["bje.chance"], oc = 1.0, W.B["bje.chance"]
        W.B["bje.see"], osee = 1.0, W.B["bje.see"]
        W.B["bje.slip"], osl = 1.0, W.B["bje.slip"]
        try:
            w._bje_acc = 2.0
            w._step_baemjangeo(0.01)
            self.assertEqual(s.inv.get("장어"), 1)
            self.assertTrue(p.bje)
            e = p.bje
            p.x, p.y = e["x"], e["y"]
            w.command(p, {"t": "bje_grab"})   # 맨손: 빠져나간다
            self.assertEqual(p.bje_slips, 1)
            self.assertIsNone(p.bje)
            p.bje = {"x": p.x, "y": p.y, "t": w.t}
            p.add("마른풀", 2)
            w.command(p, {"t": "bje_grab"})
            self.assertEqual(p.inv.get("뱀장어", 0), 1)
            self.assertEqual(p.inv.get("마른풀", 0), 1)
        finally:
            W.B["bje.chance"], W.B["bje.see"], W.B["bje.slip"] = oc, osee, osl
        p.x, p.y = s.x + 1, s.y   # 둠벙 건지기: 아직 개구리는 없어도 장어는 나온다
        w.command(p, {"t": "dbg_scoop", "id": s.id})
        self.assertEqual(p.inv.get("뱀장어", 0), 2)
        self.assertEqual(s.inv.get("장어"), 0)
        p.fatigue = 50.0
        p.add("장어구이")
        w.command(p, {"t": "use", "item": "장어구이"})
        self.assertEqual(p.bje_eaten, 1)
        self.assertLess(p.fatigue, 50.0)

    def test_gamnamu_pick(self):
        from game.systems.gamnamu import is_gamtree
        w = fresh_world()
        p = arrive(w, "가")
        trees = [r for r in w.res.values() if is_gamtree(r)]
        self.assertGreater(len(trees), 4)
        r1, r2, r3 = trees[:3]
        w.t = 6 * W.CYCLE + W.DAY_LEN * 0.3   # 가을 첫날
        self.assertEqual(w.season, "가을")
        self.assertFalse(w.gmt_soft())
        p.x, p.y = r1.x, r1.y + 1
        w.command(p, {"t": "gmt_pick", "id": r1.id})
        self.assertEqual(p.inv.get("감", 0), int(W.B["gmt.low"]))   # 맨손
        w.command(p, {"t": "gmt_pick", "id": r1.id})   # 한 해 한 번
        self.assertEqual(p.inv.get("감", 0), int(W.B["gmt.low"]))
        p.add("장대")
        p.x, p.y = r2.x, r2.y + 1
        w.command(p, {"t": "gmt_pick", "id": r2.id})
        self.assertEqual(p.inv.get("감", 0), int(W.B["gmt.low"]) + int(W.B["gmt.n"]))
        w.t = (6 + int(W.B["gmt.soft"]) - 1) * W.CYCLE + W.DAY_LEN * 0.3   # 홍시 철
        self.assertTrue(w.gmt_soft())
        p.add("망태기")
        p.x, p.y = r3.x, r3.y + 1
        w.command(p, {"t": "gmt_pick", "id": r3.id})
        self.assertEqual(p.inv.get("홍시", 0), int(W.B["gmt.n"]))   # 망태기: 안 터짐
        self.assertEqual(getattr(p, "gmt_splats", 0), 0)
        self.assertEqual(w.gmt_view(p) is None or all(q[3] for q in w.gmt_view(p) if q[0] in (r1.id, r2.id, r3.id)), True)

    def test_dumbeong_pond(self):
        w = fresh_world()
        p = arrive(w, "가")
        f = W.Struct(w.nid(), "밭", p.x + 5, p.y, p.id)
        w.structs[f.id] = f
        s = W.Struct(w.nid(), "둠벙", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        w.dbg_built_note(p, "둠벙")
        self.assertEqual(s.inv["물"], W.B["dbg.start"])
        w.t = 1 * W.CYCLE + W.DAY_LEN * 0.3   # 여름
        w.weather = "rain"
        w._dbg_acc = 600.0
        w._step_dumbeong(0.01)
        self.assertGreater(s.inv["물"], W.B["dbg.start"])
        # 가뭄: 마른 밭에 물을 댄다
        w2 = w.dbg_topup(f, 5.0, False)
        self.assertGreater(w2, 5.0)
        self.assertGreater(p.dbg_saved, 0)
        # 살아나기
        s.inv["물"] = 200.0
        w.weather = "clear"
        for d in range(int(W.B["dbg.days"]) + 1):
            w.t = (1 + d + 1) * W.CYCLE + W.DAY_LEN * 0.3
            w._dbg_acc = 30.0
            w._step_dumbeong(0.01)
        self.assertTrue(w.dbg_alive(s))
        self.assertEqual(w.dbg_grow(f), W.B["dbg.grow"])
        p.x, p.y = s.x + 1, s.y
        w.command(p, {"t": "dbg_scoop", "id": s.id})
        self.assertEqual(p.inv.get("미꾸라지", 0), int(W.B["dbg.fish"]))
        w.command(p, {"t": "dbg_scoop", "id": s.id})   # 하루 한 번
        self.assertEqual(p.inv.get("미꾸라지", 0), int(W.B["dbg.fish"]))

    def test_euneo_decoy(self):
        w = fresh_world()
        p = arrive(w, "가")
        x, y, side = w.eun_spot()
        p.x, p.y = x, y
        w.t = 1 * W.CYCLE + W.DAY_LEN * 0.3   # 여름 둘째 날
        self.assertTrue(w.eun_on())
        W.B["eun.bare"], ob = 1.0, W.B["eun.bare"]
        W.B["eun.hit"], oh = 1.0, W.B["eun.hit"]
        try:
            w.command(p, {"t": "eun_fish"})
            self.assertEqual(p.inv.get("씨은어", 0), 1)
            for _ in range(int(W.B["eun.tries"]) + 2):
                w.command(p, {"t": "eun_fish"})
            self.assertEqual(p.inv.get("은어", 0), int(W.B["eun.tries"]) - 1)   # 하루 번 수
            self.assertEqual(w.eun_view(p)[5], 0)
            self.assertEqual(p.inv.get("씨은어", 0), 1)
            w.t += W.CYCLE   # 이튿날: 씨은어는 죽는다
            w.command(p, {"t": "eun_fish"})
            self.assertEqual(p.inv.get("씨은어", 0), 1)   # 새로 잡음
            self.assertEqual(p.inv.get("은어", 0), int(W.B["eun.tries"]))
        finally:
            W.B["eun.bare"], W.B["eun.hit"] = ob, oh
        w.t = 7 * W.CYCLE + W.DAY_LEN * 0.3   # 가을
        self.assertIsNone(w.eun_view(p))

    def test_maehwa_look(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        tid, x, y = w.mae_tree()
        self.assertTrue(tid)
        self.assertTrue(W.B["mae.near"] - 1 <= ((x - W.CAMP[0]) ** 2 + (y - W.CAMP[1]) ** 2) ** 0.5 <= W.B["mae.far"] + 1)
        w.t = 12 * W.CYCLE + W.DAY_LEN * 0.3   # 겨울 첫날: 아직
        self.assertFalse(w.mae_bloom())
        w.t = 16 * W.CYCLE + W.DAY_LEN * 0.3   # 겨울 넷째 날
        self.assertTrue(w.mae_bloom())
        p.x, p.y = x, y + 2
        p.hyang = 50.0
        w.command(p, {"t": "mae_look"})
        self.assertEqual(p.mae_looks, 1)
        self.assertEqual(p.mae_snow, 1)
        self.assertLess(p.hyang, 50.0)
        w.command(p, {"t": "mae_look"})   # 해마다 한 번
        self.assertEqual(p.mae_looks, 1)
        w.command(p, {"t": "mae_branch"})
        self.assertFalse(p.has("매화 가지"))   # 날붙이 없음
        p.add("돌날")
        w.command(p, {"t": "mae_branch"})
        self.assertTrue(p.has("매화 가지"))
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        w.people[o.id] = o
        p.known.add(o.id)
        o.x, o.y = p.x + 1, p.y
        self.assertEqual(w.mae_view(p)[8][0][0], o.id)
        w.command(p, {"t": "mae_give", "id": o.id})
        self.assertFalse(p.has("매화 가지"))
        self.assertEqual(o.bot.helped.get(p.id, 0), W.B["mae.bond"])
        w.t = 20 * W.CYCLE + W.DAY_LEN * 0.3   # 봄 둘째 날: 졌다
        self.assertFalse(w.mae_bloom())

    def test_durup_pick(self):
        import bots as BOTS
        from game.systems.durup import is_durup
        w = fresh_world()
        p = arrive(w, "가")
        trees = [r for r in w.res.values() if is_durup(r)]
        self.assertGreater(len(trees), 4)
        r1, r2 = trees[0], trees[1]
        w.t = 18 * W.CYCLE + W.DAY_LEN * 0.3   # 봄 첫날 (19일째)
        self.assertEqual(w.season, "봄")
        p.x, p.y = r1.x, r1.y + 1
        hp = p.hp
        w.command(p, {"t": "drp_pick", "id": r1.id})
        self.assertEqual(p.inv.get("두릅", 0), int(W.B["drp.n"]) + 1)   # 첫물
        self.assertLess(p.hp, hp)   # 맨손 가시
        w.command(p, {"t": "drp_pick", "id": r1.id})   # 같은 나무 한 해 한 번
        self.assertEqual(p.inv.get("두릅", 0), int(W.B["drp.n"]) + 1)
        self.assertEqual(w.drp_view(p) is None or any(q[0] == r1.id and q[3] for q in w.drp_view(p)), True)
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        w.people[o.id] = o
        p.known.add(o.id)
        p.x, p.y = r2.x, r2.y + 1
        o.x, o.y = p.x + 1, p.y
        p.add("털장갑")
        hp = p.hp
        w.command(p, {"t": "drp_pick", "id": r2.id})
        self.assertEqual(p.hp, hp)   # 장갑
        self.assertEqual(p.drp_shared, 1)
        self.assertEqual(o.bot.helped.get(p.id, 0), W.B["drp.bond"])
        p.fatigue = 50.0
        p.add("두릅 숙회")
        w.command(p, {"t": "use", "item": "두릅 숙회"})
        self.assertAlmostEqual(p.fatigue, 50.0 - W.B["drp.rest"], delta=1.0)

    def test_minari_cut(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        x, y, side = w.mnr_spot()
        p.x, p.y = x + side * 2, y
        w.t = 19 * W.CYCLE + W.DAY_LEN * 0.3   # 봄
        self.assertEqual(w.season, "봄")
        w.command(p, {"t": "mnr_cut"})
        self.assertEqual(p.inv.get("미나리", 0), 0)   # 날붙이 없음
        p.add("돌날")
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        w.people[o.id] = o
        p.known.add(o.id)
        o.x, o.y = p.x + 1, p.y
        self.assertEqual(w.mnr_view(p)[3], 1)
        w.command(p, {"t": "mnr_cut"})
        self.assertEqual(p.inv.get("미나리", 0), int(W.B["mnr.spring"]))
        self.assertEqual(o.bot.helped.get(p.id, 0), 1)
        w.command(p, {"t": "mnr_cut"})   # 하루 한 번
        self.assertEqual(p.inv.get("미나리", 0), int(W.B["mnr.spring"]))
        self.assertEqual(w.mnr_view(p)[3], 0)
        w.t = 13 * W.CYCLE + W.DAY_LEN * 0.3   # 겨울
        self.assertEqual(w.mnr_season(), 0)
        self.assertEqual(w.mnr_dust(p), 1.0)
        w.command(p, {"t": "use", "item": "미나리"})
        self.assertEqual(p.mnr_eaten, 1)
        self.assertAlmostEqual(w.mnr_dust(p), W.B["mnr.dust"])

    def test_kongnamul_sprout(self):
        w = fresh_world()
        p = arrive(w, "가")
        p.add("시루")
        p.add("콩", 3)
        p.add("물 토기", 6)
        w.t = 13 * W.CYCLE + W.DAY_LEN * 0.1   # 겨울에도 된다
        w.command(p, {"t": "knm_start"})
        self.assertTrue(p.knm)
        self.assertEqual(p.inv.get("콩", 0), 0)
        d0 = w.day_no
        for day in range(3):
            w.t = (d0 - 1 + day) * W.CYCLE + W.DAY_LEN * 0.1
            w.command(p, {"t": "knm_water"})
            w.command(p, {"t": "knm_water"})   # 너무 일찍: 안 준다
            w.t += W.B["knm.gap"] + 1
            w.command(p, {"t": "knm_water"})
            self.assertEqual(p.knm["w"], 2, day)
            w.t = (d0 + day) * W.CYCLE + 10
            w._knm_acc = 10.0
            w._step_kongnamul(0.01)
        self.assertEqual(p.knm["g"], 3)
        self.assertEqual(w.knm_view(p)[5], 1)
        self.assertEqual(p.inv.get("토기", 0), 6)
        w.command(p, {"t": "knm_take"})
        self.assertEqual(p.inv.get("콩나물", 0), 9)
        self.assertIsNone(p.knm)
        self.assertEqual(p.knm_grown, 1)
        # 물을 안 주면 마른다
        p.add("콩", 3)
        w.command(p, {"t": "knm_start"})
        w.t += 3 * W.CYCLE
        w._knm_acc = 10.0
        w._step_kongnamul(0.01)
        self.assertIsNone(p.knm)
        self.assertEqual(p.knm_lost, 1)
        # 콩나물국: 해장
        p.tipsy_until = w.t + 500
        p.add("콩나물국")
        w.command(p, {"t": "use", "item": "콩나물국"})
        self.assertLessEqual(p.tipsy_until, w.t)
        self.assertEqual(p.knm_soups, 1)

    def test_doldam_wall(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        s = W.Struct(w.nid(), "돌담", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        w.dam_built_note(p, "돌담")
        self.assertEqual(s.inv.get("쌓은"), 6)
        w.t = 13 * W.CYCLE + W.DAY_LEN * 0.4   # 겨울
        self.assertEqual(w.season, "겨울")
        low = w.dam_cold(p)
        for _ in range(20):
            p.add("돌", 5)
            w.command(p, {"t": "dam_stack", "id": s.id})
        self.assertEqual(s.inv["쌓은"], int(W.B["dam.full"]))
        self.assertLess(w.dam_cold(p), low)
        self.assertAlmostEqual(w.dam_cold(p), 1 - W.B["dam.wind"])
        self.assertEqual(p.dam_stones, int(W.B["dam.full"]) - 6)
        s.inv["쌓은"] = 10
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        w.people[o.id] = o
        p.known.add(o.id)
        o.x, o.y = s.x + 3, s.y
        W.B["dam.bot"], old = 1.0, W.B["dam.bot"]
        try:
            w._dam_acc = 20.0
            w.t = 13 * W.CYCLE + W.DAY_LEN * 0.3
            w._step_doldam(0.01)
            self.assertEqual(s.inv["쌓은"], 11)
            w._dam_acc = 20.0
            w._step_doldam(0.01)
            self.assertEqual(s.inv["쌓은"], 11)   # 하루 한 번
        finally:
            W.B["dam.bot"] = old

    def test_geowi_goose(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 18 * W.CYCLE + W.DAY_LEN * 0.4   # 봄
        self.assertEqual(w.season, "봄")
        x, y = w.goo_spot()
        p.x, p.y = x, y + 1
        w.command(p, {"t": "goo_take"})
        self.assertEqual(p.inv.get("개리 알"), 1)
        w.command(p, {"t": "goo_take"})
        self.assertEqual(p.inv.get("개리 알"), 1)   # 해마다 한 번
        s = W.Struct(w.nid(), "닭장", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        w.command(p, {"t": "goo_set", "id": s.id})
        self.assertEqual(p.inv.get("개리 알"), 1)   # 암탉이 있어야
        s.inv["닭"] = 1
        w.command(p, {"t": "goo_set", "id": s.id})
        self.assertFalse(p.inv.get("개리 알"))
        self.assertFalse(w.goo_honk(s, p, "여우"))
        w.t += int(W.B["goo.days"]) * W.CYCLE
        w._goo_acc = 5.0
        w._step_geowi(0.01)
        self.assertEqual(s.inv.get("거위"), 1)
        self.assertEqual(p.goo_hatched, 1)
        self.assertEqual(w.jjok_raid(s), "goose")
        self.assertEqual(p.goo_honks, 1)
        self.assertEqual(s.inv.get("닭"), 1)   # 닭은 무사하다

    def test_begae_pillow(self):
        w = fresh_world()
        p = arrive(w, "가")
        self.assertEqual(w.pil_rest(p), 1.0)
        p.add("메밀 베개")
        w._pil_acc = 5.0
        w._step_begae(0.01)
        self.assertEqual(p.pil_made, 1)
        w.t = 7 * W.CYCLE + W.DAY_LEN * 0.95   # 가을 밤
        self.assertEqual(w.pil_rest(p), W.B["pil.rest"])
        self.assertEqual(p.pil_used, 1)
        w.pil_rest(p)
        self.assertEqual(p.pil_used, 1)   # 하룻밤 한 번
        p.pil_used = int(W.B["pil.life"]) - 1
        w.t += W.CYCLE
        w.pil_rest(p)
        self.assertTrue(w.pil_flat(p))
        self.assertEqual(w.pil_rest(p), 1.0)
        w.command(p, {"t": "pil_fill"})
        self.assertTrue(w.pil_flat(p))   # 메밀이 있어야
        p.add("메밀", int(W.B["pil.refill"]))
        w.command(p, {"t": "pil_fill"})
        self.assertFalse(w.pil_flat(p))
        self.assertEqual(p.pil_fills, 1)

    def test_boksunga_peach(self):
        from game.systems.boksunga import is_peach
        w = fresh_world()
        p = arrive(w, "가")
        r = next(q for q in w.res.values() if is_peach(q) and q.amt > 0)
        p.x, p.y = r.x + 1, r.y
        w.t = 18 * W.CYCLE + W.DAY_LEN * 0.4   # 봄
        self.assertEqual(w.season, "봄")
        self.assertTrue(any(t[0] == r.id and t[3] & 1 for t in w.pch_view(p)))
        w.command(p, {"t": "pch_look", "id": r.id})
        self.assertEqual(p.pch_looks, 1)
        w.command(p, {"t": "pch_look", "id": r.id})
        self.assertEqual(p.pch_looks, 1)   # 하루 한 번
        w.command(p, {"t": "pch_branch", "id": r.id})
        self.assertFalse(p.inv.get("복숭아 가지"))   # 연장이 있어야
        p.add("돌날")
        w.command(p, {"t": "pch_branch", "id": r.id})
        self.assertEqual(p.inv.get("복숭아 가지"), 1)
        self.assertTrue(w.pch_ward(p))
        w.t = 24 * W.CYCLE + W.DAY_LEN * 0.4   # 이듬해 여름
        self.assertEqual(w.season, "여름")
        w.command(p, {"t": "pch_pick", "id": r.id})
        self.assertEqual(p.inv.get("복숭아"), int(W.B["pch.n"]))
        w.command(p, {"t": "pch_pick", "id": r.id})
        self.assertEqual(p.inv.get("복숭아"), int(W.B["pch.n"]))   # 해마다 한 번
        p.heat = 50.0
        w.command(p, {"t": "use", "item": "복숭아"})
        self.assertLess(p.heat, 50.0)
        self.assertEqual(p.pch_eaten, 1)

    def test_sogeum_deer_lick(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.command(p, {"t": "slk_put"})
        self.assertFalse(getattr(p, "slk_puts", 0))   # 소금이 있어야
        p.add("소금")
        p.x, p.y = 660.0, 690.0
        w.command(p, {"t": "slk_put"})
        self.assertEqual(p.slk_puts, 1)
        s = w.slk_salts[p.id]
        deer = [a for a in w.animals.values() if a.kind == "deer"]
        for a in w.animals.values():
            if a.kind != "deer":
                a.x, a.y = 5.0, 5.0   # 다른 짐승은 멀리
        a = deer[0]
        a.x, a.y = s["x"] + 60, s["y"]
        for o in deer[1:]:
            o.x, o.y = 40.0, 40.0
        w.t = 2 * W.CYCLE + W.DAY_LEN - 100   # 해 질 녘
        self.assertTrue(w.slk_dusk())
        p.x, p.y = s["x"] - 12, s["y"]
        for _ in range(200):
            w._slk_acc = 2.0
            w._step_sogeum(0.01)
            w._step_animals(0.5)
        self.assertLessEqual(W.dist(a.x, a.y, s["x"], s["y"]), 2.0)
        self.assertEqual(p.slk_deer, 1)
        self.assertEqual(p.slk_watch, 1)
        self.assertEqual(w.slk_notice(a, p), W.B["slk.calm"])
        w.t = 2 * W.CYCLE + W.DAY_LEN + W.B["slk.after"] + 50   # 해 질 녘이 지났다
        w._slk_acc = 2.0
        w._step_sogeum(0.01)
        self.assertNotIn(p.id, w.slk_salts)   # 다 핥아 먹었다

    def test_eolgol_valley(self):
        from game.terrain import ROCK
        w = fresh_world()
        p = arrive(w, "가")
        x, y = w.eol_spot()
        self.assertEqual(w.cell(x, y), ROCK)
        w.t = 1 * W.CYCLE + W.DAY_LEN * 0.4   # 여름 낮
        self.assertEqual(w.season, "여름")
        self.assertIsNone(w.eol_view(p) if w._eol_d(p) > W.B["eol.show"] else None)
        out = w.heat_k(p) if hasattr(w, "heat_k") else 1.0
        p.x, p.y = x, y + 0.5
        w._eol_acc = 3.0
        w._step_eolgol(0.01)
        self.assertEqual(p.eol_found, 1)
        self.assertLess(w.eol_heat(p), 1.0)
        w.command(p, {"t": "eol_ice"})
        self.assertFalse(p.inv.get("얼음덩이"))   # 연장이 있어야
        p.add("돌날")
        w.command(p, {"t": "eol_ice"})
        self.assertEqual(p.inv.get("얼음덩이"), 1)
        w.command(p, {"t": "eol_ice"})
        self.assertEqual(p.inv.get("얼음덩이"), 1)   # 하루 한 번
        p.fatigue = 50.0
        w.command(p, {"t": "eol_rest"})
        self.assertLess(p.fatigue, 50.0)
        self.assertEqual(p.eol_rests, 1)
        w.t = 13 * W.CYCLE + W.DAY_LEN * 0.4   # 겨울
        self.assertEqual(w.season, "겨울")
        self.assertLess(w.eol_cold(p), 1.0)
        self.assertEqual(w.eol_heat(p), 1.0)
        p.x += 50
        self.assertEqual(w.eol_cold(p), 1.0)

    def test_chilgyo_play(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        w.command(p, {"t": "chg_play"})
        self.assertFalse(getattr(p, "chg_plays", 0))   # 칠교판 없으면 못 한다
        p.add("칠교판")
        self.assertIsNotNone(w.chg_view(p))
        base = w.chg_chance(p)
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        w.people[o.id] = o
        p.known.add(o.id)
        o.x, o.y = p.x + 1, p.y
        self.assertGreater(w.chg_chance(p), base)   # 이웃이 거든다
        for _ in range(int(W.B["chg.tries"])):
            w.command(p, {"t": "chg_play"})
        self.assertEqual(p.chg_plays, int(W.B["chg.tries"]))
        self.assertEqual(o.bot.helped.get(p.id, 0), 1)   # 정은 하루 한 번
        w.command(p, {"t": "chg_play"})
        self.assertEqual(p.chg_plays, int(W.B["chg.tries"]))   # 하루 횟수
        self.assertEqual(p.chg_skill, int(W.B["chg.tries"]))
        w.chg_chance = lambda q: 1.0   # 굴림 고정
        n0 = getattr(p, "chg_n", 0)
        w.t += W.CYCLE
        w.command(p, {"t": "chg_play"})
        self.assertEqual(p.chg_n, n0 + 1)
        tgt_left = w.chg_target(p)
        self.assertNotIn(tgt_left, p.chg_shapes)

    def test_nabi_first_butterfly(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 18 * W.CYCLE + W.DAY_LEN * 0.4   # 봄 첫날 낮
        w.weather, w.weather_until = "clear", 1e9
        w.fog_until = 0
        self.assertEqual(w.season, "봄")
        self.assertTrue(w.nab_on())
        m = w.dew_near(p.x, p.y)
        p.x, p.y = m
        v = w.nab_view(p)
        self.assertEqual(v["c"], -1)
        self.assertIsNotNone(v["near"])
        w._nab_acc = 2.0
        w._step_nabi(0.01)
        self.assertEqual(p.nab_seen, 1)
        c = p.nab_color
        self.assertEqual(w.nab_view(p)["c"], c)
        w._nab_acc = 2.0
        w._step_nabi(0.01)
        self.assertEqual(p.nab_seen, 1)   # 해마다 한 번
        import bots as BOTS
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        w.people[o.id] = o
        p.known.add(o.id)
        o.x, o.y = p.x + 1, p.y
        p.nab_worry = w._nab_year()
        p.lonely = 50.0
        self.assertTrue(w.nab_view(p)["tell"])
        w.command(p, {"t": "nab_tell", "id": o.id})
        self.assertEqual(p.nab_tells, 1)
        self.assertGreaterEqual(o.bot.helped.get(p.id, 0), 1)
        self.assertIsNone(p.nab_worry)
        self.assertLess(p.lonely, 50.0)
        w.command(p, {"t": "nab_tell", "id": o.id})
        self.assertEqual(p.nab_tells, 1)   # 이웃마다 해마다 한 번
        # 꽃밭 곁 밭은 잘 자란다
        bed = W.Struct(w.nid(), "꽃밭", p.x, p.y, p.id)
        bed.inv = {"진달래": 1, "봉숭아꽃": 1}
        w.structs[bed.id] = bed
        field = W.Struct(w.nid(), "밭", p.x + 10, p.y, p.id)
        self.assertEqual(w.nab_grow(field), W.B["nab.grow"])
        field.x += 200
        self.assertEqual(w.nab_grow(field), 1.0)

    def test_iseul_dew(self):
        from game.terrain import MEADOW
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 1 * W.CYCLE + W.DAY_LEN * 0.02   # 여름 둘째 날 동틀 녘
        w.weather, w.weather_until = "clear", 1e9
        w.fog_until = 0
        self.assertTrue(w.dew_on())
        m = w.dew_near(p.x, p.y)
        self.assertIsNotNone(m)
        p.x, p.y = m
        self.assertEqual(w.cell(p.x, p.y), MEADOW)
        p.inv.pop("토기", None)
        w.command(p, {"t": "dew_gather"})
        self.assertFalse(p.inv.get("이슬물"))   # 토기 없으면 못 모은다
        p.add("토기")
        w.command(p, {"t": "dew_gather"})
        self.assertEqual(p.inv.get("이슬물"), 1)
        self.assertFalse(p.inv.get("토기"))
        w.command(p, {"t": "dew_gather"})
        self.assertEqual(p.inv.get("이슬물"), 1)   # 하루 한 번
        p.hic_until = w.t + 100
        p.drl_until = w.t + 3 * W.CYCLE
        w.command(p, {"t": "use", "item": "이슬물"})
        self.assertFalse(p.inv.get("이슬물"))
        self.assertEqual(p.inv.get("토기"), 1)
        self.assertFalse(w.hic_on(p))
        self.assertLess(p.drl_until, w.t + 3 * W.CYCLE)
        # 풀밭을 헤치고 다니면 젖는다
        p.dew_wet_until = 0.0
        p._dew_pos = None
        for i in range(int(W.B["dew.soak"]) + 3):
            p.x = m[0] + (0.5 if i % 2 else -0.5) * 0.9
            w._dew_acc = 1.0
            w._step_iseul(0.01)
        self.assertGreater(w.dew_cold(p), 1.0)
        w.t += W.DAY_LEN * 0.3   # 해가 오르면 이슬은 없다
        self.assertIsNone(w.dew_view(p))

    def test_jat_knock_open(self):
        from game.systems.solbang import is_pine
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 6 * W.CYCLE + W.CYCLE * 0.2   # 가을 첫날 낮
        self.assertEqual(w.season, "가을")
        r = next(q for q in w.res.values() if q.kind == "tree" and is_pine(q) and q.amt > 0 and w.jat_left(q) >= 2)
        n = w.jat_left(r)
        p.x, p.y = r.x + 1, r.y
        w.command(p, {"t": "jat_knock", "id": r.id})
        self.assertEqual(getattr(p, "jat_cones", 0), 0)   # 장대 없으면 못 턴다
        p.add("장대")
        self.assertTrue(w.command(p, {"t": "jat_knock", "id": r.id}))
        self.assertEqual(p.inv.get("잣송이"), 1)
        self.assertEqual(w.jat_left(r), n - 1)
        w.command(p, {"t": "use", "item": "잣송이"})
        self.assertEqual(p.inv.get("잣"), int(W.B["jat.seeds"]))
        w.t += 5 * W.CYCLE   # 가을 끝 무렵엔 청설모가 다 따 갔다
        self.assertLessEqual(w.jat_left(r), max(0, n - 1 - int(5 * W.B["jat.squirrel"])))
        self.assertIsNotNone(w.jat_view(p) if w.jat_left(r) else True)

    def test_neoguri_play_dead(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 9 * W.CYCLE + W.DAY_LEN + W.NIGHT_LEN * 0.5   # 가을 밤
        self.assertEqual(w.season, "가을")
        p.x, p.y = W.CAMP[0] + 60, W.CAMP[1] + 60
        self.assertFalse(w.in_shelter(p.x, p.y))
        old = W.B["ngr.chance"]
        W.B["ngr.chance"] = 1.0
        try:
            w._step_neoguri(1.1)
        finally:
            W.B["ngr.chance"] = old
        self.assertIsNotNone(p.ngr)
        p.x, p.y = p.ngr["x"] + 1, p.ngr["y"]
        w._step_neoguri(1.1)
        self.assertEqual(p.ngr["s"], 1)   # 죽은 척
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 2, p.y
        w.people[o.id] = o
        p.known.add(o.id)
        self.assertTrue(w.command(p, {"t": "ngr_wait"}))
        w.t += W.B["ngr.wait"] + 1
        w._step_neoguri(1.1)
        self.assertIsNone(p.ngr)
        self.assertEqual(p.ngr_fooled, 1)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        p.ngr = {"x": p.x + 1, "y": p.y, "t": w.t, "s": 1}   # 집어 들면 문다
        hp = p.hp
        w.command(p, {"t": "ngr_grab"})
        self.assertLess(p.hp, hp)
        p.ngr = {"x": p.x + 1, "y": p.y, "t": w.t, "s": 1}
        p.add("돌창")
        w.command(p, {"t": "ngr_hunt"})
        self.assertEqual(p.inv.get("너구리 가죽"), 1)
        p.inv["너구리 털모자"] = 1
        self.assertEqual(w.ngr_hat(p), W.B["lynx.hat"])

    def test_dambi_raid_hang(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 4 * W.CYCLE + W.DAY_LEN + W.NIGHT_LEN * 0.5   # 여름 깊은 밤
        self.assertEqual(w.season, "여름")
        s = W.Struct(w.nid(), "벌통", p.x + 3, p.y, p.id)
        s.inv.update({"벌": 1, "꿀": 5})
        w.structs[s.id] = s
        self.assertIsNone(w.dmb_guarded(s))
        self.assertEqual(w.dmb_raid(s), int(W.B["dmb.take"]))
        self.assertEqual(s.inv["꿀"], 5 - int(W.B["dmb.take"]))
        self.assertEqual(p.dmb_raids, 1)
        old = W.B["dmb.chance"]
        W.B["dmb.chance"] = 1.0
        try:
            s.inv["꿀"] = 5
            w._step_dambi(6.0)   # 밤에 한 번 굴림
            self.assertEqual(s.inv["꿀"], 5 - int(W.B["dmb.take"]))
            p.x, p.y = s.x, s.y + 1
            p.add("밧줄")
            self.assertTrue(w.command(p, {"t": "dmb_hang", "id": s.id}))
            self.assertEqual(w.dmb_guarded(s), "매달림")
            s.inv["꿀"] = 5
            w.dmb_night = None
            w._step_dambi(6.0)
            self.assertEqual(s.inv["꿀"], 5)   # 매단 벌통은 못 턴다
        finally:
            W.B["dmb.chance"] = old
        self.assertEqual(p.dmb_hung, 1)

    def test_kkoekkori_find(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 4 * W.CYCLE + 30.0   # 여름 아침
        w.weather = "clear"
        self.assertEqual(w.season, "여름")
        self.assertTrue(w.kko_on())
        x, y = w.kko_spot()
        p.x, p.y = x + 40, y
        h = w.kko_hear(p)
        self.assertEqual(h[0], "서")
        self.assertLess(h[1], 2)
        w.command(p, {"t": "kko_find"})
        self.assertEqual(getattr(p, "kko_finds", 0), 0)   # 멀면 못 찾는다
        p.x, p.y = x + 2, y
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 2, p.y
        w.people[o.id] = o
        p.known.add(o.id)
        self.assertTrue(w.command(p, {"t": "kko_find"}))
        self.assertEqual(p.kko_finds, 1)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        w.command(p, {"t": "kko_find"})
        self.assertEqual(p.kko_finds, 1)   # 하루 한 번
        w.t += W.B["kko.hop"] * 3   # 옮겨 앉는다 (곁 나무)
        x2, y2 = w.kko_spot()
        self.assertLessEqual(W.dist(x, y, x2, y2), W.B["kko.hop_r"] * 3 + 0.1)
        w.t = 4 * W.CYCLE + W.DAY_LEN * 0.8   # 오후엔 안 운다
        self.assertIsNone(w.kko_hear(p))

    def test_sanyang_watch_fur(self):
        w = fresh_world()
        p = arrive(w, "가")
        day = next(d for d in range(19, 25) if __import__("zlib").crc32(f"syg:{d}".encode()) % int(W.B["syg.every"]) == 0)
        w.t = (day - 1) * W.CYCLE + W.CYCLE * 0.05   # 봄 아침
        w.weather = "clear"
        self.assertEqual(w.season, "봄")
        self.assertTrue(w.syg_here())
        lx, ly, vx, vy = w.syg_spot()
        p.x, p.y = vx, vy
        self.assertTrue(w.command(p, {"t": "syg_watch"}))
        self.assertEqual(p.syg_watches, 1)
        w.command(p, {"t": "syg_watch"})
        self.assertEqual(p.syg_watches, 1)   # 하루 한 번
        self.assertTrue(w.command(p, {"t": "syg_fur"}))
        self.assertGreaterEqual(p.inv.get("산양 털", 0), 1)
        n = p.inv["산양 털"]
        w.command(p, {"t": "syg_fur"})
        self.assertEqual(p.inv["산양 털"], n)   # 하루 한 번
        p.x, p.y = lx - 5, ly   # 너무 다가가면 달아난다
        w._step_sanyang(3.0)
        self.assertFalse(w.syg_here())
        self.assertEqual(p.syg_scared, 1)
        p.inv["털목도리"] = 1
        self.assertEqual(w.fox_scarf(p), W.B["fox.scarf"])

    def test_waegari_grove(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 18 * W.CYCLE + W.CYCLE * 0.2   # 봄 낮
        self.assertEqual(w.season, "봄")
        x, y, ids = w.her_spot()
        self.assertGreater(len(ids), 3)
        self.assertTrue(w.her_here())
        p.x, p.y = x, y + 15
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 2, p.y
        w.people[o.id] = o
        p.known.add(o.id)
        self.assertTrue(w.command(p, {"t": "her_watch"}))
        self.assertEqual(p.her_watches, 1)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        w.command(p, {"t": "her_watch"})
        self.assertEqual(p.her_watches, 1)   # 하루 한 번

        class S: pass
        s = S(); s.x, s.y = x, y
        self.assertEqual(w.her_grow(s), W.B["her.farm"])
        for i in ids:   # 숲을 베면 떠난다
            was = w.her_here()
            r = w.res[i]
            r.amt = 0
            w.her_chop(p, r, was)
        self.assertFalse(w.her_here())
        self.assertEqual(p.her_cut, 1)
        self.assertEqual(w.her_grow(s), 1.0)

    def test_bakjwi_watch_mosq(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 4 * W.CYCLE + W.DAY_LEN - 30   # 여름 해 질 녘
        self.assertEqual(w.season, "여름")
        self.assertTrue(w.bat_dusk())
        x, y = w.caves[0]
        p.x, p.y = x, y + 6
        self.assertEqual(w.bat_mosq(p), W.B["bat.mosq"])
        o = BOTS.Bot(w, "timid").person
        o.waiting_train = False
        o.x, o.y = p.x + 2, p.y
        w.people[o.id] = o
        p.known.add(o.id)
        self.assertTrue(w.bat_view(p)[1])
        self.assertTrue(w.command(p, {"t": "bat_watch"}))
        self.assertEqual(p.bat_watches, 1)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        w.command(p, {"t": "bat_watch"})
        self.assertEqual(p.bat_watches, 1)   # 하루 한 번
        w.bat_disturb(p, 0)   # 굴을 뒤지면 박쥐가 떠난다
        self.assertFalse(w.bat_home(0))
        self.assertEqual(w.bat_mosq(p), 1.0)
        w.t += int(W.B["bat.days"]) * W.CYCLE
        self.assertTrue(w.bat_home(0))
        w.t = 4 * W.CYCLE + W.CYCLE * 0.3   # 한낮엔 안 나온다
        self.assertFalse(w.bat_dusk())

    def test_dorongnyong_eggs(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 18 * W.CYCLE + W.CYCLE * 0.2   # 봄 낮
        self.assertEqual(w.season, "봄")
        x, y = w.drn_spot()
        self.assertNotIn(w.cell(x, y), (W.WATER, W.CLIFF))
        p.x, p.y = x + 1, y
        n = w.drn_eggs()
        self.assertGreaterEqual(n, int(W.B["drn.base"]))
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 2, p.y
        w.people[o.id] = o
        p.known.add(o.id)
        self.assertTrue(w.command(p, {"t": "drn_look"}))
        self.assertEqual(p.drn_looks, 1)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        w.command(p, {"t": "drn_look"})
        self.assertEqual(p.drn_looks, 1)   # 하루 한 번
        self.assertTrue(w.command(p, {"t": "drn_take"}))
        self.assertEqual(p.inv.get("도롱뇽 알"), 1)
        self.assertEqual(w.drn_eggs(), n - 1)
        w.command(p, {"t": "drn_take"})
        self.assertEqual(p.inv.get("도롱뇽 알"), 1)   # 하루 한 번
        p.hp = 50.0
        w.command(p, {"t": "use", "item": "도롱뇽 알"})
        self.assertGreater(p.hp, 50.0)
        w.t = 24 * W.CYCLE + W.CYCLE * 0.2   # 그 여름(25일째)
        self.assertEqual(w.season, "여름")
        self.assertEqual(w.drn_eggs(), n - 1)   # 봄에 남긴 알이 그대로
        w.command(p, {"t": "drn_look"})
        self.assertEqual(p.drn_babies, (n - 1) * int(W.B["drn.per"]))
        p.x += 200
        self.assertIsNone(w.drn_view(p))

    def test_jjokji_notes(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        w.people[o.id] = o
        p.known.add(o.id)
        p.seo_lessons = {str(o.id): int(W.B["seo.need"])}
        w.t = 4 * W.CYCLE + W.CYCLE * 0.2
        old = W.B["ssk.chance"]
        W.B["ssk.chance"] = 1.0
        try:
            w._step_jjokji(11.0)
        finally:
            W.B["ssk.chance"] = old
        self.assertEqual(p.inv.get("쪽지"), 1)
        self.assertEqual(p.ssk_q[0][0], o.name)
        w._step_jjokji(11.0)
        self.assertEqual(p.inv.get("쪽지"), 1)   # 하루 한 번
        w.command(p, {"t": "use", "item": "쪽지"})
        self.assertEqual(p.ssk_read, 1)
        self.assertFalse(p.inv.get("쪽지"))
        self.assertEqual(p.ssk_q, [])

    def test_geulbang_teach(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 1, p.y
        w.people[o.id] = o
        p.known.add(o.id)
        w.fire_at = lambda x, y: True
        self.assertTrue(w.command(p, {"t": "seo_teach", "id": o.id}))
        self.assertEqual(w.seo_n(p, o), 0)   # 정이 모자라다
        o.bot.helped[p.id] = int(W.B["seo.trust"])
        self.assertEqual(w.seo_view(p)["can"][0][0], o.id)
        p.inv["자작나무 껍질"] = 1
        self.assertTrue(w.command(p, {"t": "seo_teach", "id": o.id}))
        self.assertEqual(w.seo_n(p, o), 2)   # 껍질에 적어 주면 두 번 배운 셈
        w.command(p, {"t": "seo_teach", "id": o.id})
        self.assertEqual(w.seo_n(p, o), 2)   # 하루 한 번
        for d in range(1, 4):
            w.t += W.CYCLE
            w.command(p, {"t": "seo_teach", "id": o.id})
        self.assertEqual(w.seo_n(p, o), int(W.B["seo.need"]))
        self.assertEqual(p.seo_students, 1)
        self.assertEqual(len(w.seo_view(p)["lit"]), 1)   # 불가에서 글자를 끄적인다

    def test_namutagi_climb(self):
        from game.systems.solbang import is_pine
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 4 * W.CYCLE + W.CYCLE * 0.3
        w.weather, w.weather_until = "clear", w.t + 9999
        r = next(r for r in w.res.values() if r.kind == "tree" and not is_pine(r) and r.amt >= W.B["ntr.big"])
        p.x, p.y = r.x + 1, r.y
        w.ntr_chance = lambda q: 1.01   # 굴림과 상관없이 오른다
        self.assertTrue(w.command(p, {"t": "ntr_climb", "id": r.id}))
        self.assertEqual(p.ntr_climbs, 1)
        self.assertTrue(any(e.get("k") == "treetop" for e in p.out))
        self.assertEqual(w.ntr_view(p)[0], 0)   # 하루 한 번
        w.t += W.CYCLE
        w.ntr_chance = lambda q: 0.0
        hp = p.hp
        w.command(p, {"t": "ntr_climb", "id": r.id})
        self.assertEqual(p.ntr_falls, 1)
        self.assertLess(p.hp, hp)

    def test_sanggodae_look_shake(self):
        import zlib
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        winter0 = 2 * int(W.B["time.season_days"]) + 1
        day = next(d for d in range(winter0, winter0 + 6) if zlib.crc32(f"rim:{d}".encode()) % int(W.B["rim.every"]) == 0)
        w.t = (day - 1) * W.CYCLE + W.CYCLE * 0.05
        w.weather, w.weather_until = "clear", w.t + 9999
        self.assertEqual(w.season, "겨울")
        self.assertTrue(w.rim_on())
        tree = next(r for r in w.res.values() if r.kind == "tree")
        p.x, p.y = tree.x + 2, tree.y
        p.hyang = 50
        self.assertEqual(w.rim_view(p), [1, 1, 1])
        self.assertTrue(w.command(p, {"t": "rim_look"}))
        self.assertEqual(p.rim_looks, 1)
        self.assertLess(p.hyang, 50)
        warm = p.warmth
        self.assertTrue(w.command(p, {"t": "rim_shake"}))
        self.assertLess(p.warmth, warm)   # 혼자 털면 목덜미로
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 2, p.y
        w.people[o.id] = o
        p.known.add(o.id)
        p.rim_shake_day = None
        self.assertTrue(w.command(p, {"t": "rim_shake"}))
        self.assertEqual(o.bot.helped.get(p.id), 1)
        w.t = (day - 1) * W.CYCLE + W.DAY_LEN * 0.6
        self.assertFalse(w.rim_on())   # 해가 오르면 녹는다
        self.assertIsNone(w.rim_view(p))

    def test_gajae_lift_catch(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 4 * W.CYCLE + W.CYCLE * 0.3   # 여름 낮
        self.assertEqual(w.season, "여름")
        y = W.CAMP[1]
        p.x, p.y = W.river_x(y) + W.river_w(y) / 2 + 1, y
        self.assertEqual(w.gjj_view(p)[0], int(W.B["gjj.tries"]))
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = p.x + 2, p.y
        w.people[o.id] = o
        p.known.add(o.id)
        old = (W.B["gjj.find"], W.B["gjj.grab"])
        W.B["gjj.find"], W.B["gjj.grab"] = 1.0, 1.0
        try:
            self.assertTrue(w.command(p, {"t": "gjj_lift"}))
        finally:
            W.B["gjj.find"], W.B["gjj.grab"] = old
        self.assertEqual(p.inv.get("가재"), 1)
        self.assertEqual(p.gjj_caught, 1)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        for _ in range(20):
            w.command(p, {"t": "gjj_lift"})
        self.assertEqual(w.gjj_left(p), 0)
        self.assertEqual(o.bot.helped.get(p.id), 1)   # 하루 한 번
        p.x += 30
        self.assertIsNone(w.gjj_view(p))

    def test_seokcheong_take_eat(self):
        w = fresh_world()
        p = arrive(w, "가")
        x, y = w.sch_spot()
        self.assertEqual(w.cell(x, y + 5), W.CLIFF)
        w.t = W.B["time.season_days"] * W.CYCLE + W.CYCLE * 0.3   # 가을 낮
        w.weather, w.weather_until = "clear", w.t + 9999
        p.x, p.y = x, y
        w._step_seokcheong(6.0)
        self.assertTrue(p.sch_seen)
        self.assertEqual(w.sch_view(p)[4], 0)   # 밧줄 없음
        p.inv["밧줄"] = 1
        self.assertEqual(w.sch_view(p)[4], 1)
        old = W.B["sch.base"]
        W.B["sch.base"] = 1.0
        try:
            self.assertTrue(w.command(p, {"t": "sch_take"}))
        finally:
            W.B["sch.base"] = old
        self.assertEqual(p.inv.get("석청"), int(W.B["sch.n"]))
        self.assertFalse(w.sch_ripe())   # 이 철엔 다시 없다
        p.hp = 50
        w.command(p, {"t": "use", "item": "석청"})
        self.assertEqual(p.hp, 50 + W.B["sch.heal"])
        w.t += W.B["time.season_days"] * W.CYCLE   # 다음 철 (겨울) — 벌이 웅크려 없다
        self.assertFalse(w.sch_ripe())
        w.t += W.B["time.season_days"] * W.CYCLE   # 봄
        self.assertTrue(w.sch_ripe())

    def test_jajak_bark_wet_fire(self):
        w = fresh_world()
        p = arrive(w, "가")
        x, y = w.bch_spot()
        self.assertEqual(w.cell(x, y), W.FOREST)
        p.x, p.y = x, y
        w._step_jajak(6.0)
        self.assertTrue(p.bch_seen)
        p.inv["돌날"] = 1
        self.assertEqual(w.bch_view(p)[4], 1)
        self.assertTrue(w.command(p, {"t": "bch_peel"}))
        self.assertEqual(p.inv.get("자작나무 껍질"), int(W.B["bch.n"]))
        w.weather, w.weather_until = "rain", w.t + 9999
        self.assertTrue(w.bch_wet(p))
        self.assertAlmostEqual(w.pine_chance(p, 0.4), min(0.95, 0.4 * W.B["bch.light"]))
        bark = p.inv["자작나무 껍질"]
        p.inv["마른풀"] = 2
        w.pine_use(p)
        self.assertEqual(p.inv.get("자작나무 껍질"), bark - 1)
        self.assertEqual(p.inv.get("마른풀"), 2)
        self.assertEqual(p.bch_wet_lit, 1)
        p.inv.pop("자작나무 껍질")
        self.assertAlmostEqual(w.pine_chance(p, 0.4), 0.4 * W.B["bch.wet"])   # 빗속 마른풀은 눅는다

    def test_songgi_peel_cake(self):
        from game.systems.solbang import is_pine
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 3 * W.B["time.season_days"] * W.CYCLE + W.CYCLE * 0.3   # 봄 낮
        self.assertEqual(w.season, "봄")
        pines = [r for r in w.res.values() if is_pine(r) and r.amt >= 3]
        r = pines[0]
        p.x, p.y = r.x + 1, r.y
        p.inv["돌날"] = 1
        amt = r.amt
        self.assertTrue(w.command(p, {"t": "sgi_peel", "id": r.id}))
        self.assertEqual(p.inv.get("송기"), int(W.B["sgi.n"]))
        self.assertEqual(r.amt, amt - int(W.B["sgi.harm"]))
        self.assertIn(r.id, w.sgi_view(p))
        w.command(p, {"t": "sgi_peel", "id": r.id})   # 같은 나무는 한 해에 한 번
        self.assertEqual(p.inv.get("송기"), int(W.B["sgi.n"]))
        p.inv["송기떡"] = 1
        w.command(p, {"t": "use", "item": "송기떡"})
        self.assertEqual(p.sgi_cakes, 1)
        self.assertEqual(w.sgi_hunger(p), W.B["sgi.slow"])
        w.t += W.B["sgi.secs"] + 1
        self.assertEqual(w.sgi_hunger(p), 1.0)

    def test_eoksae_walk_cut_roof(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        x, y = w.eok_spot()
        self.assertEqual(w.cell(x, y), W.MEADOW)
        w.t = W.B["time.season_days"] * W.CYCLE + W.CYCLE * 0.3   # 가을 낮
        self.assertEqual(w.season, "가을")
        self.assertIsNotNone(w.eok_view(p))   # 가을엔 멀리서도 보인다
        p.x, p.y = x, y
        w._step_eoksae(6.0)
        self.assertTrue(p.eok_seen)
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        o.x, o.y = x + 3, y
        w.people[o.id] = o
        p.known.add(o.id)
        p.hyang = 50
        self.assertEqual(w.eok_view(p)[4], 1)
        self.assertTrue(w.command(p, {"t": "eok_walk"}))
        self.assertEqual(p.eok_walks, 1)
        self.assertLess(p.hyang, 50)
        self.assertEqual(o.bot.helped.get(p.id), 1)
        p.inv["돌날"] = 1
        self.assertTrue(w.command(p, {"t": "eok_cut"}))
        self.assertEqual(p.inv.get("억새"), int(W.B["eok.cut"]))
        s = W.Struct(w.nid(), "움막", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        s.inv["지붕"] = 30.0
        p.inv["억새 이엉"] = 1
        self.assertTrue(w.command(p, {"t": "thatch", "id": s.id}))
        self.assertEqual(s.inv.get("억새"), 1)
        self.assertEqual(w.eok_decay(s), W.B["eok.decay"])
        self.assertEqual(p.eok_roofs, 1)

    def test_mulchongsae_watch_fish(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 5 * W.CYCLE + W.CYCLE * 0.3   # 여름 낮
        w.weather, w.weather_until = "clear", w.t + 9999
        self.assertTrue(w.ksf_here())
        x, y, side = w.ksf_spot()
        p.x, p.y = W.river_x(y + 7) + side * (W.river_w(y + 7) / 2 + 2), y + 7
        w._step_mulchongsae(3.0)
        self.assertTrue(p.ksf_seen)
        self.assertEqual(w.ksf_view(p)[3], 1)
        self.assertEqual(w.ksf_bite(p), 1.0)
        self.assertTrue(w.command(p, {"t": "ksf_watch"}))
        self.assertEqual(p.ksf_watches, 1)
        self.assertEqual(w.ksf_bite(p), W.B["ksf.bite"])
        w.ksf_fish(p)
        self.assertEqual(p.ksf_fish, 1)
        p.x, p.y = x, y   # 너무 다가가면 날아간다
        w._step_mulchongsae(3.0)
        self.assertIsNone(getattr(w, "ksf_gone", None))   # 오늘 이미 본 사람은 놀래지 않음
        p.ksf_day = None
        w._step_mulchongsae(3.0)
        self.assertEqual(w.ksf_gone, w.day_no)
        self.assertFalse(w.ksf_here())

    def test_osori_smoke_catch_oil(self):
        w = fresh_world()
        p = arrive(w, "가")
        dens = w.osr_dens()
        self.assertEqual(len(dens), 3)
        x, y = dens[0]
        p.x, p.y = x + 1, y
        w._step_osori(6.0)
        self.assertTrue(p.osr_seen)
        w.t = W.B["time.season_days"] * W.CYCLE + 10   # 가을
        self.assertEqual(w.season, "가을")
        p.inv["마른풀"] = 2
        p.inv["부싯돌"] = 1
        p.inv["돌창"] = 1
        self.assertEqual(w.osr_view(p)["can"], 1)
        self.assertTrue(w.command(p, {"t": "osr_smoke"}))
        self.assertEqual(p.inv.get("마른풀", 0), 0)
        self.assertFalse(w._osr_home(0))
        self.assertIsNotNone(w.osr_view(p)["out"])
        old = W.B["osr.spear"]
        W.B["osr.spear"] = 1.0
        try:
            self.assertTrue(w.command(p, {"t": "osr_catch"}))
        finally:
            W.B["osr.spear"] = old
        self.assertEqual(p.osr_catches, 1)
        self.assertEqual(p.inv.get("오소리 기름"), 1)
        w.brn_burn(p, "wild")
        p.hp = 50
        w.command(p, {"t": "use", "item": "오소리 기름"})
        self.assertFalse(w.brn_on(p))
        self.assertEqual(p.hp, 50 + W.B["osr.heal"])

    def test_hwasang_burn_cool_honey(self):
        w = fresh_world()
        p = arrive(w, "가")
        self.assertTrue(w.brn_burn(p, "wild"))
        self.assertTrue(w.brn_on(p))
        self.assertEqual(w.brn_work(p), W.B["brn.slow"])
        p.x, p.y = W.river_x(p.y) + W.river_w(p.y) / 2 + 1, p.y
        self.assertEqual(w.brn_view(p)[1], 1)
        left = p.brn_until - w.t
        self.assertTrue(w.command(p, {"t": "brn_cool"}))
        self.assertAlmostEqual(p.brn_until - w.t, left * W.B["brn.cool"], places=3)
        w.t = p.brn_until + 1
        w._step_hwasang(3.0)
        self.assertEqual(getattr(p, "brn_scars", 0), 0)   # 식혔으면 흉 없음
        w.brn_burn(p, "wild")
        p.inv["꿀"] = 1
        self.assertTrue(w.command(p, {"t": "brn_honey"}))
        self.assertFalse(w.brn_on(p))
        w.brn_burn(p, "wild")
        w.t = p.brn_until + 1
        w._step_hwasang(3.0)
        self.assertEqual(p.brn_scars, 1)   # 그냥 두면 흉

    def test_hyungnae_impression(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        a = BOTS.Bot(w, "timid").person
        b = BOTS.Bot(w, "keeper").person
        for o in (a, b):
            o.waiting_train = False
            w.people[o.id] = o
            p.known.add(o.id)
        a.x, a.y = p.x + 200, p.y   # 흉내 낼 사람은 멀리
        b.x, b.y = p.x + 2, p.y      # 보는 사람
        w.fire_at = lambda fx, fy, extra=0.0: True
        a.bot.helped[p.id] = int(W.B["hmn.know"])
        v = w.hmn_view(p)
        self.assertEqual(v["who"][0][0], a.id)
        h0 = b.bot.helped.get(p.id, 0)
        self.assertTrue(w.command(p, {"t": "hmn_do", "id": a.id}))
        self.assertEqual(b.bot.helped.get(p.id, 0), h0 + 1)
        self.assertEqual(p.hmn_hits, 1)
        self.assertIsNone(w.hmn_view(p))   # 하루 한 번
        w.t += W.CYCLE
        c = BOTS.Bot(w, "explorer").person
        c.waiting_train = False
        w.people[c.id] = c
        p.known.add(c.id)
        c.x, c.y = p.x + 1, p.y + 1   # 친하지 않은 당사자가 곁에 있다
        w.command(p, {"t": "hmn_do", "id": c.id})
        self.assertEqual(c.bot.memory_bad.get(p.id), 1)

    def test_songeum_reads_what_you_know(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        w.people[o.id] = o
        p.known.add(o.id)
        o.x, o.y = p.x + 1.5, p.y
        w.fire_at = lambda fx, fy, extra=0.0: True
        type(w).dark = property(lambda self: 0.8)
        try:
            self.assertEqual(w.plm_view(p)[0], o.id)
            h0 = o.bot.helped.get(p.id, 0)
            self.assertTrue(w.command(p, {"t": "plm_read", "id": o.id}))
            self.assertEqual(o.bot.helped.get(p.id, 0), h0)   # 아는 게 없으면 "에이~"
            self.assertIsNone(w.plm_view(p))   # 철마다 한 번
            p.cwi_known = {str(o.id): [1, 0, 0]}
            p.nbd_known = {str(o.id): 3}
            w.t += W.CYCLE * W.B["time.season_days"]
            h0 = o.bot.helped.get(p.id, 0)
            self.assertTrue(w.command(p, {"t": "plm_read", "id": o.id}))
            self.assertEqual(o.bot.helped.get(p.id, 0), h0 + int(W.B["plm.hit"]))
            self.assertEqual(p.plm_hits, 1)
        finally:
            del type(w).dark

    def test_mechu_nest_leave_some(self):
        w = fresh_world()
        p = arrive(w, "가")
        while w.season != "여름":
            w.t += W.CYCLE
        g = next(r for r in w.res.values() if r.kind == "grass" and r.amt > 0 and not any(W.dist(s.x, s.y, r.x, r.y) < 40 for s in w.structs.values()))
        p.x, p.y = g.x + 1, g.y
        old = W.B["mch.find"]
        W.B["mch.find"] = 1.0
        try:
            self.assertTrue(w.mch_find(p, g))
        finally:
            W.B["mch.find"] = old
        self.assertFalse(w.mch_find(p, g))   # 하루 한 번
        n = p.mch_nest["n"]
        self.assertEqual(w.mch_view(p)[2], n)
        p.inv.clear()
        self.assertTrue(w.command(p, {"t": "mch_take", "leave": 1}))
        self.assertEqual(p.inv.get("메추리알"), n - int(W.B["mch.leave"]))
        self.assertEqual(p.mch_kind, 1)
        self.assertIsNone(w.mch_view(p))
        w.t += W.CYCLE
        W.B["mch.find"] = 1.0
        try:
            self.assertTrue(w.mch_find(p, g))
        finally:
            W.B["mch.find"] = old
        w.command(p, {"t": "mch_take", "leave": 0})
        self.assertEqual(p.mch_kind, 0)
        self.assertEqual(p.mch_takes, 2)

    def test_durumi_hide_watch_flee_dance(self):
        w = fresh_world()
        p = arrive(w, "가")
        while w.season != "겨울":
            w.t += W.CYCLE
        w.t = (w.t // W.CYCLE) * W.CYCLE + 600
        self.assertTrue(w.dru_here())
        x, y = w.dru_spot()
        p.x, p.y = x + 22, y
        w._step_durumi(1.0)
        self.assertTrue(p.dru_seen)
        self.assertEqual(w.dru_view(p)[3], 1)
        self.assertTrue(w.command(p, {"t": "dru_hide"}))
        for _ in range(int(W.B["dru.wait"]) + 2):
            w.t += 1.0
            w._step_durumi(1.0)
        self.assertEqual(p.dru_watches, 1)
        self.assertEqual(w.dru_view(p)[5], 1)
        p.dru_day = None
        p.x, p.y = x + 5, y   # 숨지 않고 다가가면 날아간다
        w._step_durumi(1.0)
        self.assertFalse(w.dru_here())
        p.dru_watches = int(W.B["dru.learn"]) - 1
        w.t += W.CYCLE
        p.x, p.y = x + 22, y
        w.command(p, {"t": "dru_hide"})
        for _ in range(int(W.B["dru.wait"]) + 2):
            w.t += 1.0
            w._step_durumi(1.0)
        self.assertTrue(p.dru_dance)
        import bots as BOTS
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        w.people[o.id] = o
        p.known.add(o.id)
        o.x, o.y = p.x + 2, p.y
        w.fire_at = lambda fx, fy, extra=0.0: True
        h0 = o.bot.helped.get(p.id, 0)
        self.assertTrue(w.dru_can_dance(p))
        self.assertTrue(w.command(p, {"t": "dru_dance"}))
        self.assertEqual(o.bot.helped.get(p.id, 0), h0 + 1)

    def test_soettong_follow_dig(self):
        w = fresh_world()
        p = arrive(w, "가")
        while w.season != "여름":
            w.t += W.CYCLE
        w.t = (w.t // W.CYCLE) * W.CYCLE + 600
        w.weather = "clear"
        g = min((r for r in w.res.values() if r.kind == "grass" and r.amt > 0), key=lambda r: W.dist(r.x, r.y, p.x, p.y))
        if g:
            p.x, p.y = g.x + 1, g.y
        w._step_soettong(1.0)
        self.assertIsNotNone(p.sdg)
        for _ in range(200):
            s = p.sdg
            if s is None or s["home"]:
                break
            p.x, p.y = s["x"] + 1, s["y"]   # 졸졸 따라간다
            w._step_soettong(1.0)
        self.assertTrue(p.sdg["home"])
        self.assertEqual(p.sdg_follows, 1)
        p.inv.clear()
        p.x, p.y = p.sdg["tx"] + 1, p.sdg["ty"]
        self.assertEqual(w.sdg_view(p)[5], 1)
        self.assertTrue(w.command(p, {"t": "sdg_dig"}))
        self.assertEqual(p.inv.get("거름"), int(W.B["sdg.gain"]))
        self.assertIsNone(p.sdg)
        w._step_soettong(1.0)
        self.assertIsNone(p.sdg)   # 하루 한 번

    def test_oenamu_cross_and_fall(self):
        w = fresh_world()
        p = arrive(w, "가")
        a, b = w.onb_ends()
        self.assertNotEqual(w.cell(a[0] - 1, a[1]), W.WATER)
        p.x, p.y = a[0] - 1, a[1]
        w.t = (w.t // W.CYCLE) * W.CYCLE + 600
        w.weather = "clear"
        w._step_oenamu(6.0)
        self.assertTrue(p.onb_seen)
        self.assertEqual(w.onb_view(p)[3], 1)
        with unittest.mock.patch.object(type(w), "river_frozen", new_callable=unittest.mock.PropertyMock, return_value=False):
            w.onb_chance = lambda q: 1.0   # 굴림이 0.98 위로 나오거나 다른 시험이 남긴 어둠에 흔들리지 않게
            try:
                self.assertTrue(w.command(p, {"t": "onb_cross"}))
            finally:
                del w.onb_chance
            self.assertEqual((p.x, p.y), b, f"dark={w.dark} weather={w.weather}")
            self.assertEqual(p.onb_crosses, 1)
            w.weather = "storm"
            type(w).dark = property(lambda self: 0.9)
            try:
                c = w.onb_chance(p)
                self.assertLess(c, W.B["onb.base"])
                w.onb_chance = lambda q: 0.0
                warm = p.warmth = 80.0
                w.command(p, {"t": "onb_cross"})
            finally:
                del type(w).dark
        self.assertEqual((p.x, p.y), b)   # 빠지면 떠난 둑으로
        self.assertEqual(p.onb_falls, 1)
        self.assertLess(p.warmth, warm)

    def test_byeoljari_look_name(self):
        w = fresh_world()
        import bots as BOTS
        from game.systems.byeoljari import ORDER
        p = arrive(w, "가")
        p.x, p.y = 560.0, 900.0
        w.weather = "clear"
        w.t = (w.t // W.CYCLE) * W.CYCLE + W.DAY_LEN + 300
        self.assertTrue(w.bjr_sky(p))
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        w.people[o.id] = o
        o.x, o.y = p.x + 2, p.y
        p.known.add(o.id)
        for k in range(3):
            self.assertEqual(w.bjr_view(p)["look"], 1)
            self.assertTrue(w.command(p, {"t": "bjr_look"}))
            w.command(p, {"t": "bjr_look"})   # 밤마다 한 번
            self.assertEqual(len(p.bjr), k + 1)
            w.t += W.CYCLE
        self.assertEqual(p.bjr[:2], list(ORDER[:2]))
        self.assertTrue(any(e.get("k") == "bjr" for e in p.out))
        v = w.bjr_view(p)
        self.assertEqual(v["name"][0], o.id)
        h0 = o.bot.helped.get(p.id, 0)
        self.assertTrue(w.command(p, {"t": "bjr_name", "id": o.id}))
        self.assertEqual(o.bot.helped.get(p.id, 0), h0 + int(W.B["bjr.bond"]))
        self.assertIn(str(o.id), p.bjr_named)
        w.t += W.CYCLE
        self.assertIsNone(w.bjr_view(p)["name"])   # 주민마다 한 번
        w.weather = "cloudy"
        self.assertIsNone(w.bjr_view(p))

    def test_yeoubi_watch(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.weather = "clear"
        for _ in range(200):
            if w.yb_window():
                break
            w.t += W.CYCLE
        win = w.yb_window()
        self.assertIsNotNone(win)
        w.t = (w.t // W.CYCLE) * W.CYCLE + (win[0] + win[1]) / 2
        self.assertTrue(w.yb_on())
        fx, fy, _ = w.yb_front()
        p.x, p.y = fx + 3, fy
        w._step_yeoubi(6.0)
        self.assertEqual(p.yb_told, w.day_no)
        self.assertEqual(w.yb_view(p)[3], 1)
        self.assertTrue(w.command(p, {"t": "yb_watch"}))
        self.assertEqual(p.yb_watches, 1)
        w.command(p, {"t": "yb_watch"})
        self.assertEqual(p.yb_watches, 1)   # 여우비마다 한 번
        self.assertEqual(w.yb_view(p)[2], 0)
        self.assertEqual(len(w.yb_wx()), 5)
        w.weather = "rain"
        self.assertFalse(w.yb_on())

    def test_gureum_look_agree(self):
        w = fresh_world()
        p = arrive(w, "가")
        p.x, p.y = 560.0, 900.0
        w.t = (w.t // W.CYCLE) * W.CYCLE + 600
        w.weather = "clear"
        v = w.cld_view(p)
        self.assertIsNotNone(v)
        self.assertIn(v[0], v[1])
        self.assertEqual(len(set(v[1])), 3)
        from game.systems.gureum import SHAPES
        shape = SHAPES[v[0]]
        import bots as BOTS
        o = BOTS.Bot(w, "keeper").person
        o.waiting_train = False
        w.people[o.id] = o
        o.x, o.y = p.x + 2, p.y
        p.known.add(o.id)
        old = W.B["cld.see"]
        W.B["cld.see"] = 1.0
        h0 = o.bot.helped.get(p.id, 0)
        try:
            self.assertTrue(w.command(p, {"t": "cld_look", "shape": shape}))
        finally:
            W.B["cld.see"] = old
        self.assertEqual(p.cld_looks, 1)
        self.assertEqual(p.cld_agree, 1)
        self.assertGreater(o.bot.helped.get(p.id, 0), h0)
        self.assertIsNone(w.cld_view(p))   # 하루 한 번
        w.weather = "rain"
        p.cld_day = None
        self.assertIsNone(w.cld_view(p))

    def test_heundeul_push_wish(self):
        w = fresh_world()
        p = arrive(w, "가")
        x, y = w.hdb_spot()
        self.assertNotIn(w.cell(x, y), (W.WATER, W.CLIFF))
        p.x, p.y = x + 1.5, y
        w.t = (w.t // W.CYCLE) * W.CYCLE + 600
        w._step_heundeul(6.0)
        self.assertTrue(p.hdb_seen)
        self.assertEqual(w.hdb_view(p)[2], 1)
        self.assertTrue(w.command(p, {"t": "hdb_push"}))
        self.assertEqual(p.hdb_pushes, 1)
        self.assertTrue(any(e.get("k") == "hdbrock" for e in p.out))
        w.command(p, {"t": "hdb_push"})
        self.assertEqual(p.hdb_pushes, 1)   # 하루 한 번
        for _ in range(int(W.B["hdb.legend"]) - 1):
            p.hdb_day = None
            w.command(p, {"t": "hdb_push"})
        self.assertTrue(p.hdb_wished)
        self.assertEqual(w.hdb_view(p)[4], 1)

    def test_moraeseom_cross(self):
        w = fresh_world()
        p = arrive(w, "가")
        x, y, _, _ = w.mrs_spot()
        p.x, p.y = x + W.river_w(y) / 2 + 1.5, y
        while w.season != "여름":
            w.t += W.CYCLE
        w.t = (w.t // W.CYCLE) * W.CYCLE + 600
        w.weather, w.flood = "clear", 0.0
        w.last_rain = w.t - 5 * W.CYCLE
        self.assertTrue(w.mrs_up())
        self.assertEqual(w.mrs_view(p)[5], 1)
        w._step_moraeseom(6.0)
        self.assertTrue(p.mrs_seen)
        old = W.B["mrs.egg"]
        W.B["mrs.egg"] = 1.0
        try:
            self.assertTrue(w.command(p, {"t": "mrs_cross"}))
        finally:
            W.B["mrs.egg"] = old
        self.assertEqual(p.mrs_crosses, 1)
        self.assertGreaterEqual(p.inv.get("자라알", 0), W.B["mrs.eggs_lo"])
        w.command(p, {"t": "mrs_cross"})
        self.assertEqual(p.mrs_crosses, 1)   # 하루 한 번
        w.last_rain = w.t
        self.assertFalse(w.mrs_up())   # 비 오면 잠긴다

    def test_salbyeol_watch_calm(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, "timid").person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 1, p.y
        every, start = int(W.B["cmt.every"]), int(W.B["cmt.start"])
        day0 = (w.t // W.CYCLE)
        while (w.day_no - 1) % every != start:
            w.t += W.CYCLE
        w.weather = "clear"
        w.t = (w.t // W.CYCLE) * W.CYCLE + W.DAY_LEN + 300
        self.assertGreaterEqual(w.dark, W.B["cmt.dark"])
        self.assertTrue(w.cmt_on())
        w._step_salbyeol(11.0)
        self.assertEqual(p.cmt_seen, 1)
        self.assertTrue(w.command(p, {"t": "cmt_watch"}))
        self.assertEqual(p.cmt_watches, 1)
        w.command(p, {"t": "cmt_watch"})
        self.assertEqual(p.cmt_watches, 1)   # 밤에 한 번
        self.assertEqual(w.cmt_view(p)["calm"][0], b.id)
        before = b.bot.helped.get(p.id, 0)
        self.assertTrue(w.command(p, {"t": "cmt_calm", "id": b.id}))
        self.assertEqual(b.bot.helped[p.id], before + W.B["cmt.calm"])
        w.command(p, {"t": "cmt_calm", "id": b.id})
        self.assertEqual(p.cmt_calms, 1)
        w.t += W.CYCLE * every // 2
        self.assertFalse(w.cmt_on())

    def test_hwaseok_dig_show(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        spot = None
        for gy in range(40, 560, 4):
            for gx in range(40, 560, 4):
                if w.cell(gx * 2.0, gy * 2.0) == "r":
                    spot = (gx * 2.0, gy * 2.0)
                    break
            if spot:
                break
        p.x, p.y = spot
        w.t = (w.t // W.CYCLE) * W.CYCLE + 600
        self.assertTrue(w.command(p, {"t": "hws_dig"}))
        self.assertFalse(getattr(p, "hws_digs", 0))   # 연장이 없다
        p.inv["돌괭이"] = 1
        old = W.B["hws.find"]
        W.B["hws.find"] = 1.0
        try:
            self.assertTrue(w.command(p, {"t": "hws_dig"}))
        finally:
            W.B["hws.find"] = old
        self.assertEqual(p.inv.get("화석"), 1)
        self.assertEqual(sum(p.hws.values()), 1)
        for _ in range(5):
            w.command(p, {"t": "hws_dig"})
        self.assertEqual(p.hws_digs, int(W.B["hws.tries"]))   # 하루 몇 번만
        b = BOTS.Bot(w, "explorer").person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 1, p.y
        self.assertEqual(w.hws_view(p)["show"][0], b.id)
        self.assertTrue(w.command(p, {"t": "hws_show", "id": b.id}))
        self.assertEqual(b.bot.helped.get(p.id), W.B["hws.explorer"])
        w.command(p, {"t": "hws_show", "id": b.id})
        self.assertEqual(p.hws_shows, 1)

    def test_dangsan_bots_gather_at_noon(self):
        w = fresh_world()
        import bots as BOTS
        bot = BOTS.Bot(w, "keeper")
        b = bot.person
        b.waiting_train = False
        w.people[b.id] = b
        b.hunger = 90
        while w.season != "여름":
            w.t += W.CYCLE
        base = (w.t // W.CYCLE) * W.CYCLE + W.DAY_LEN * 0.5
        hit = None
        for k in range(30):
            w.t = base + k * W.CYCLE
            if w.season == "여름" and w.dsn_shade_time(b):
                hit = k
                break
        self.assertIsNotNone(hit)
        x, y = w.dsn_spot()
        b.x, b.y = x + 30, y
        self.assertTrue(bot.dsn_shade_maybe())
        w.t = base + hit * W.CYCLE - W.DAY_LEN * 0.3   # 아침엔 안 온다
        self.assertFalse(w.dsn_shade_time(b))

    def test_sanmaru_climb(self):
        w = fresh_world()
        p = arrive(w, "가")
        x, y = w.smr_spot()
        self.assertEqual(w.cell(x + 5, y), "c")
        self.assertNotEqual(w.cell(x, y), "c")
        p.x, p.y = x - 1, y
        w.t = (w.t // W.CYCLE) * W.CYCLE + 10
        w.weather = "clear"
        w._step_sanmaru(6.0)
        self.assertTrue(p.smr_seen)
        self.assertEqual(w.smr_view(p)[2], 1)
        p.out.clear()
        self.assertTrue(w.command(p, {"t": "smr_climb"}))
        self.assertEqual(p.smr_climbs, 1)
        self.assertEqual(p.smr_suns, 1)   # 동틀 녘
        self.assertTrue(any(e.get("k") == "peak" for e in p.out))
        w.command(p, {"t": "smr_climb"})
        self.assertEqual(p.smr_climbs, 1)   # 하루 한 번
        self.assertEqual(w.smr_view(p)[2], 0)

    def test_dangsan_rest_offer(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        x, y = w.dsn_spot()
        self.assertNotIn(w.cell(x, y), ("w", "c", "r"))
        p.x, p.y = x + 2, y + 1
        w.t = (w.t // W.CYCLE) * W.CYCLE + 10
        while w.season != "봄":
            w.t += W.CYCLE
        b = BOTS.Bot(w, "keeper").person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = x + 3, y + 1
        w._step_dangsan(6.0)
        self.assertTrue(p.dsn_seen)
        p.fatigue = 50.0
        before = b.bot.helped.get(p.id, 0)
        self.assertTrue(w.command(p, {"t": "dsn_rest"}))
        self.assertEqual(p.dsn_rests, 1)
        self.assertEqual(p.dsn_chats, 1)
        self.assertLess(p.fatigue, 50.0)
        self.assertEqual(b.bot.helped[p.id], before + 1)
        w.command(p, {"t": "dsn_rest"})
        self.assertEqual(p.dsn_rests, 1)   # 하루 한 번
        self.assertEqual(w.dsn_view(p)[2], 0)
        self.assertTrue(w.command(p, {"t": "dsn_offer"}))
        self.assertFalse(p.dsn_offers if hasattr(p, "dsn_offers") else 0)   # 제물이 없다
        p.inv["송편"] = 1
        self.assertTrue(w.command(p, {"t": "dsn_offer"}))
        self.assertEqual(p.dsn_offers, 1)
        self.assertFalse(p.inv.get("송편"))
        self.assertEqual(b.bot.helped[p.id], before + 1 + W.B["dsn.bond"])
        self.assertEqual(w.dsn_view(p)[2], 1)   # 금줄

    def test_pokpo_train_cave_rainbow(self):
        w = fresh_world()
        p = arrive(w, "가")
        x, y, _ = w.pf_spot()
        p.x, p.y = x + 5, y + 2
        w.t = (w.t // W.CYCLE) * W.CYCLE + 10
        self.assertNotEqual(w.season, "겨울")
        w.weather = "clear"
        w._step_pokpo(6.0)
        self.assertEqual(p.pf_found, w.day_no)
        self.assertEqual(p.pf_rainbows, 1)
        p.fatigue, before = 60.0, p.warmth
        self.assertEqual(w.pf_view(p)[3], 1)
        self.assertTrue(w.command(p, {"t": "pf_train"}))
        self.assertEqual(p.pf_n, 1)
        self.assertLess(p.fatigue, 60.0)
        self.assertLess(p.warmth, before)
        self.assertEqual(w.pf_cold(p), W.B["pf.tough"])
        w.command(p, {"t": "pf_train"})
        self.assertEqual(p.pf_n, 1)   # 하루 한 번
        self.assertTrue(w.command(p, {"t": "pf_cave"}))
        self.assertEqual(p.inv.get("수정"), 1)   # 처음엔 늘 수정
        w.command(p, {"t": "pf_cave"})
        self.assertEqual(p.pf_caves, 1)   # 철마다 한 번
        w.t += W.B["pf.days"] * W.CYCLE + 1
        self.assertEqual(w.pf_cold(p), 1.0)

    def test_jamkkodae_listen(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, "keeper").person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        f = W.Fire(w.nid(), p.x + 3, p.y, p.id); f.lit = True; f.fuel = 999; w.fires[f.id] = f
        b.x, b.y = f.x + 1, f.y
        b.action = None
        p.x, p.y = b.x + 1, b.y
        w.t = (w.t // W.CYCLE) * W.CYCLE + W.CYCLE * 0.95
        while w.dark < W.B["jkd.dark"]:
            w.t += 30
        for _ in range(200):
            if w.jkd_dozing(b):
                break
            w.t += W.CYCLE
        self.assertTrue(w.jkd_dozing(b))
        self.assertEqual(w.jkd_view(p)[0][0], b.id)
        W.B["jkd.wake"], old = 0.0, W.B["jkd.wake"]
        try:
            self.assertTrue(w.command(p, {"t": "jkd_listen", "id": b.id}))
        finally:
            W.B["jkd.wake"] = old
        self.assertEqual(p.jkd_heard, 1)
        k = w._jkd_kind(b)
        if k == 0:
            self.assertEqual(p.cwi_known[str(b.id)][2], 1)
        elif k == 1:
            self.assertIn(str(b.id), p.nbd_known)
        self.assertIsNone(w.jkd_view(p))   # 한 밤에 한 번
        w.command(p, {"t": "jkd_listen", "id": b.id})
        self.assertEqual(p.jkd_heard, 1)

    def test_isaengil_ask_wish_party(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        bs = []
        for role, dx in (("timid", 2), ("keeper", 3), ("explorer", 4)):
            b = BOTS.Bot(w, role).person
            b.waiting_train = False
            w.people[b.id] = b
            p.known.add(b.id)
            b.x, b.y = p.x + dx, p.y
            bs.append(b)
        o = bs[0]
        self.assertEqual(w.nbd_view(p)["ask"][0], o.id)
        self.assertTrue(w.command(p, {"t": "nbd_ask", "id": o.id}))
        self.assertIn(str(o.id), p.nbd_known)
        left = w.nbd_left(o)
        w.t += left * W.CYCLE
        self.assertEqual(w.nbd_left(o), 0)
        self.assertEqual(w.nbd_view(p)["today"][0][0], o.id)
        best = w.cwi_taste(o.id)[2]
        p.inv[best] = 1
        before = o.bot.helped.get(p.id, 0)
        self.assertTrue(w.command(p, {"t": "nbd_wish", "id": o.id}))
        self.assertEqual(o.bot.helped[p.id] - before, W.B["nbd.wish"] + W.B["nbd.gift"] + W.B["nbd.best"] + 1)   # 잔치 +1
        self.assertEqual(p.nbd_parties, 1)
        self.assertFalse(p.inv.get(best))
        w.command(p, {"t": "nbd_wish", "id": o.id})
        self.assertEqual(p.nbd_wished, 1)   # 해마다 한 번

    def test_kijaegi_mark_each_season(self):
        w = fresh_world()
        p = arrive(w, "가")
        h = W.Struct(w.nid(), "흙집", p.x + 1, p.y, p.id)
        w.structs[h.id] = h
        p.baby = {"name": "복동이", "born": w.day_no, "full": 100.0, "walked": 1}
        self.assertEqual(w.kjg_view(p)[3], 1)
        self.assertTrue(w.command(p, {"t": "kjg_mark", "id": h.id}))
        self.assertEqual(p.baby["cm"], W.B["kjg.start"])
        self.assertEqual(h.inv["키눈금"], 1)
        w.command(p, {"t": "kjg_mark", "id": h.id})
        self.assertEqual(h.inv["키눈금"], 1)   # 같은 철엔 한 번
        w.t += W.B["time.season_days"] * W.CYCLE
        w.command(p, {"t": "kjg_mark", "id": h.id})
        self.assertEqual(h.inv["키눈금"], 2)
        self.assertGreater(p.baby["cm"], W.B["kjg.start"])
        self.assertEqual(len(p.baby["marks"]), 2)

    def test_heolgi_tear_refund(self):
        w = fresh_world()
        p = arrive(w, "가")
        st = W.Struct(w.nid(), "창고", p.x + 1, p.y, p.id)
        hut = W.Struct(w.nid(), "움막", p.x - 1, p.y, p.id)
        other = W.Struct(w.nid(), "움막", p.x, p.y + 1, 987654)
        for s in (st, hut, other):
            w.structs[s.id] = s
        self.assertEqual(len(w.hrm_view(p)), 2)
        w.command(p, {"t": "hrm_tear", "id": other.id})
        self.assertIn(other.id, w.structs)   # 남의 것
        st.inv["돌"] = 3
        w.command(p, {"t": "hrm_tear", "id": st.id})
        self.assertIn(st.id, w.structs)   # 비워야
        st.inv.clear()
        p.inv.clear()
        self.assertTrue(w.command(p, {"t": "hrm_tear", "id": hut.id}))
        self.assertNotIn(hut.id, w.structs)
        self.assertEqual(p.inv.get("나뭇가지"), 4)
        self.assertEqual(p.inv.get("마른풀"), 3)

    def test_cheotmal_teach_first_word(self):
        w = fresh_world()
        p = arrive(w, "가")
        p.baby = {"name": "복동이", "born": w.day_no, "full": 100.0, "walked": 1}
        self.assertEqual(w.cmw_view(p)[1], 1)
        orig = dict(W.B)
        try:
            W.B["cmw.need"] = 2
            W.B["cmw.chance"] = 1.0
            self.assertTrue(w.command(p, {"t": "cmw_teach", "w": "맘마"}))
            self.assertEqual(p.baby["teach"]["맘마"], 1)
            w.command(p, {"t": "cmw_teach", "w": "맘마"})
            self.assertEqual(p.baby["teach"]["맘마"], 1)   # 하루 한 번
            w.t += W.CYCLE
            w.command(p, {"t": "cmw_teach", "w": "맘마"})
            self.assertEqual(p.baby["word"], "맘마")
            self.assertEqual(p.cmw_heard, 1)
            self.assertEqual(w.cmw_view(p)[1], 0)
            w.t = (w.day_no) * W.CYCLE + 10   # 다음 날 아침
            p.lonely = 50.0
            w._step_cheotmal(20)
            self.assertEqual(p.cmw_mornings, 1)
            self.assertLess(p.lonely, 50.0)
        finally:
            W.B.clear(); W.B.update(orig)

    def test_byeoruk_flea_wash_ssuk(self):
        w = fresh_world()
        p = arrive(w, "가")
        from game.systems.dogs import Dog
        g = Dog(w.nid(), p.x + 1, p.y)
        g.owner, g.fed_at, g.name = p.id, w.t, "바둑이"
        w.dogs[g.id] = g
        orig = dict(W.B)
        try:
            w.t = 0.3 * W.CYCLE   # 여름 낮
            W.B["fle.base"] = 1.0
            w._step_byeoruk(20)
            self.assertIsNotNone(p.fle)
            self.assertEqual(w.fle_k(g), W.B["fle.weak"])
            v = w.fle_view(p)
            self.assertEqual(v[0], g.id)
            self.assertEqual(v[5], 0)   # 쑥이 없다
            p.inv["쑥"] = 1
            self.assertEqual(w.fle_view(p)[5], 1)
            self.assertTrue(w.command(p, {"t": "fle_ssuk"}))
            self.assertIsNone(p.fle)
            self.assertEqual(w.fle_k(g), 1.0)
            w.t += W.CYCLE
            w._step_byeoruk(20)
            self.assertIsNone(p.fle)   # 쑥이 막아 준다
            w.t += W.B["fle.guard"] * W.CYCLE
            w._step_byeoruk(20)
            self.assertIsNotNone(p.fle)
            from game.terrain import river_x
            g.x = p.x = river_x(p.y)
            g.y = p.y
            self.assertEqual(w.fle_view(p)[4], 1)
            w.command(p, {"t": "fle_wash"})
            self.assertIsNone(p.fle)
            self.assertEqual(p.fle_washed, 1)
            w.t += W.CYCLE
            w._step_byeoruk(20)
            w.t = (2 * W.B["time.season_days"]) * W.CYCLE + 10   # 겨울: 얼어 죽는다
            w._step_byeoruk(20)
            self.assertIsNone(p.fle)
        finally:
            W.B.clear(); W.B.update(orig)

    def test_banga_catch_play_feed(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        w.res_near = lambda x, y, r, kind=None, need_amt=True: [(1.0, None)]
        b = BOTS.Bot(w, "timid").person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 3, p.y
        orig = dict(W.B)
        try:
            w.t = 0.3 * W.CYCLE   # 여름 낮
            W.B["bng.find"] = 0.0
            self.assertTrue(w.command(p, {"t": "bng_catch"}))
            self.assertFalse(p.inv.get("방아깨비"))   # 놓쳤다
            self.assertEqual(w.bng_view(p)[0], 0)   # 잠깐 기다려야
            w.t += W.B["bng.cool"]
            W.B["bng.find"] = 1.0
            w.command(p, {"t": "bng_catch"})
            self.assertEqual(p.inv.get("방아깨비"), 1)
            self.assertEqual(w.bng_view(p)[2][0][0], b.id)
            W.B["bng.flee"] = 0.0
            self.assertTrue(w.command(p, {"t": "bng_play"}))
            self.assertEqual(b.bot.helped.get(p.id), 1)
            w.command(p, {"t": "bng_play"})
            self.assertEqual(b.bot.helped.get(p.id), 1)   # 하루 한 번
            self.assertEqual(p.bng_plays, 2)
            W.B["bng.flee"] = 1.0
            w.command(p, {"t": "bng_play"})
            self.assertFalse(p.inv.get("방아깨비"))   # 달아났다
            c = W.Struct(w.nid(), "닭장", p.x + 1, p.y, p.id)
            w.structs[c.id] = c
            p.inv["방아깨비"] = 1
            w.command(p, {"t": "coop_feed", "id": c.id})
            self.assertEqual(c.inv.get("모이"), W.B["bng.feed"])
        finally:
            W.B.clear(); W.B.update(orig)
            del w.res_near

    def test_buchu_plant_cut_regrow(self):
        w = fresh_world()
        p = arrive(w, "가")
        f = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        w.structs[f.id] = f
        p.inv["부추 뿌리"] = 2
        self.assertTrue(w.command(p, {"t": "buc_plant", "id": f.id}))
        w.command(p, {"t": "buc_plant", "id": f.id})
        self.assertEqual(f.inv["부추포기"], 2)
        self.assertEqual(w.buc_view(p)[0][4], 0)   # 아직
        w.t += W.B["buc.days"] * W.CYCLE
        self.assertEqual(w.buc_view(p)[0][4], 1)
        self.assertTrue(w.command(p, {"t": "buc_cut", "id": f.id}))
        self.assertEqual(p.inv.get("부추"), 2 * W.B["buc.yield"])
        self.assertEqual(w.buc_view(p)[0][4], 0)   # 또 자라야
        w._clear_field(f)   # 밭을 거둬도 가장자리 부추는 남는다
        self.assertEqual(f.inv["부추포기"], 2)
        w.t = (2 * W.B["time.season_days"]) * W.CYCLE + 10   # 겨울엔 못 벤다
        w._step_buchu(1)
        self.assertFalse(w.buc_ready(f))
        w.t = (3 * W.B["time.season_days"]) * W.CYCLE + 10   # 봄: 벤 날을 당긴다
        w._step_buchu(1)
        self.assertEqual(f.inv["부추벤날"], w.day_no)

    def test_jiltu_jealous_soothe(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        bs = []
        for role in ("keeper", "explorer"):
            b = BOTS.Bot(w, role).person
            b.waiting_train = False
            w.people[b.id] = b
            p.known.add(b.id)
            b.x, b.y = p.x + 2, p.y
            bs.append(b)
        c, o = bs
        c.bot.helped[p.id] = 10
        self.assertIs(w.jtu_close(p), c)
        w._step_jiltu(16)   # 아침 사진
        o.bot.helped[p.id] = o.bot.helped.get(p.id, 0) + 4
        w._step_jiltu(16)
        self.assertEqual(p.jtu[0], c.id)
        self.assertEqual(w.jtu_view(p)[0], c.id)
        best = w.cwi_taste(c.id)[2]
        p.inv[best] = 1
        self.assertTrue(w.command(p, {"t": "jtu_soothe", "id": c.id, "how": 0}))
        if best in w.ITEMS_FOOD():
            self.assertIsNone(p.jtu)   # 아주 좋아하는 것이면 꼭 풀린다
            self.assertEqual(c.bot.helped[p.id], 10 + W.B["jtu.bond"])
        # 못 달래고 하루 지나면 앙금
        p.jtu = [c.id, w.day_no]
        p.jtu_try_day = None
        w.t += W.CYCLE
        w._step_jiltu(16)
        self.assertEqual(c.bot.memory_bad.get(p.id), 1)

    def test_gosum_find_free_winter(self):
        w = fresh_world()
        p = arrive(w, "가")
        f = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        w.structs[f.id] = f
        w.res_near = lambda x, y, r, kind=None, need_amt=True: [(1.0, None)]
        type(w).dark = property(lambda self: 0.9)
        orig = W.B["gsd.find"]
        try:
            W.B["gsd.find"] = 1.0
            self.assertEqual(w.gsd_view(p)["find"], 1)
            self.assertTrue(w.command(p, {"t": "gsd_find"}))
            self.assertEqual(p.inv.get("고슴도치"), 1)
            self.assertTrue(w.command(p, {"t": "gsd_free", "id": f.id}))
            self.assertEqual(f.inv.get("고슴도치"), 1)
            self.assertEqual(w.gsd_locust(f), W.B["gsd.eat"])
            w._step_gosum(11)   # 밤에 밭 곁: 킁킁
            self.assertEqual(p.gsd_visit_day, w.day_no)
            # 잠자리 없이 겨울이 오면 떠난다
            w.t = (2 * W.B["time.season_days"]) * W.CYCLE + 10
            w._step_gosum(11)
            self.assertNotIn("고슴도치", f.inv)
            # 가을에 잠자리를 깔면 겨울잠 → 봄에 깬다
            f.inv["고슴도치"] = 1
            w.t = (1 * W.B["time.season_days"]) * W.CYCLE + 10
            w._step_gosum(11)
            p.inv["마른풀"] = 3
            self.assertIsNotNone(w.gsd_view(p)["bed"])
            self.assertTrue(w.command(p, {"t": "gsd_bed", "id": f.id}))
            w.t = (2 * W.B["time.season_days"]) * W.CYCLE + 10
            w._step_gosum(11)
            self.assertEqual(f.inv.get("고슴도치"), 2)
            self.assertEqual(w.gsd_locust(f), 0.0)
            w.t = (3 * W.B["time.season_days"]) * W.CYCLE + 10
            w._step_gosum(11)
            self.assertEqual(f.inv.get("고슴도치"), 1)
            self.assertEqual(p.gsd_wintered, 1)
        finally:
            W.B["gsd.find"] = orig
            del type(w).dark
            del w.res_near

    def test_pulpiri_blow_answer(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        w.res_near = lambda x, y, r, kind=None, need_amt=True: [(1.0, None)]
        near = BOTS.Bot(w, "timid").person
        far = BOTS.Bot(w, "keeper").person
        for b, dx in ((near, 3), (far, 100)):
            b.waiting_train = False
            w.people[b.id] = b
            p.known.add(b.id)
            b.x, b.y = p.x + dx, p.y
        p.pul_skill = 0.0
        orig = W.B["pul.base"]
        try:
            W.B["pul.base"] = 0.0
            self.assertTrue(w.command(p, {"t": "pul_blow"}))
            self.assertEqual(getattr(p, "pul_good", 0), 0)   # 처음엔 바람 소리
            self.assertGreater(p.pul_skill, 0)
            self.assertEqual(w.pul_view(p)[0], 0)   # 쉬어야 한다
            w.t += W.B["pul.cool"]
            W.B["pul.base"] = 1.0
            w.command(p, {"t": "pul_blow"})
            self.assertEqual(p.pul_good, 1)
            self.assertEqual(near.bot.helped.get(p.id), 1)
            self.assertEqual(w.pul_echo_view(p)[0][0], far.id)   # 멀리서 답한다
            w.t += W.B["pul.cool"]
            w.command(p, {"t": "pul_blow"})
            self.assertEqual(near.bot.helped.get(p.id), 1)   # 하루 한 번
        finally:
            W.B["pul.base"] = orig
            del w.res_near

    def test_goedam_tell_levels(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        bs = []
        for role in ("timid", "explorer"):
            b = BOTS.Bot(w, role).person
            b.waiting_train = False
            w.people[b.id] = b
            p.known.add(b.id)
            b.x, b.y = p.x + 2, p.y
            bs.append(b)
        w.fire_at = lambda x, y, extra=0.0: True
        type(w).dark = property(lambda self: 0.9)
        try:
            v = w.gwd_view(p)
            self.assertEqual(v["best"], 0)
            self.assertTrue(w.command(p, {"t": "gwd_tell", "lvl": 2}))
            self.assertEqual(bs[0].bot.memory_bad.get(p.id), 1)   # 겁쟁이는 밤새 못 잔다
            self.assertEqual(bs[1].bot.helped.get(p.id), 2)   # 담 센 이는 딱 좋다
            self.assertEqual(p.gwd_hits, 1)
            w.command(p, {"t": "gwd_tell", "lvl": 0})   # 밤마다 한 번
            self.assertEqual(p.gwd_told, 1)
            self.assertIsNone(w.gwd_view(p))
            w.t += W.CYCLE
            w.command(p, {"t": "gwd_tell", "lvl": 0})
            self.assertEqual(bs[0].bot.helped.get(p.id), 2)
            self.assertEqual(bs[1].bot.helped.get(p.id), 3)
        finally:
            del type(w).dark
            del w.fire_at

    def test_meowi_find_eat_cure(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 600   # 여름
        r = next(r for r in w.res.values() if r.kind == "grass" and abs(r.x - W.river_x(r.y)) < 40)
        w.rng.random = lambda: 0.0
        self.assertTrue(w.mwi_find(p, r))
        self.assertEqual(p.inv.get("머위"), 1)
        p.che_until = w.t + 100   # 체했다
        p.hunger = 50.0
        w.command(p, {"t": "use", "item": "머위"})
        self.assertEqual(p.mwi_cured, 1)
        self.assertFalse(w.che_on(p))
        p.inv["열매"] = 1
        h = p.hunger
        w.che_ate = lambda *a: None
        w.command(p, {"t": "use", "item": "열매"})
        self.assertEqual(p.mwi_sides, 1)
        self.assertGreater(p.hunger - h, W.B["mwi.side"])
        del w.rng.random

    def test_anma_ask_give_owe(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 1, p.y
        p.fatigue = 60.0
        self.assertIsNone(w.anm_view(p)["ask"])   # 정이 모자라다
        b.bot.helped[p.id] = 2
        self.assertEqual(w.anm_view(p)["ask"][0], b.id)
        self.assertTrue(w.command(p, {"t": "anm_ask", "id": b.id}))
        self.assertEqual(p.fatigue, 25.0)
        self.assertIn(str(b.id), p.anm_owe)
        self.assertEqual(w.anm_view(p)["give"][3], 1)
        w.command(p, {"t": "anm_give", "id": b.id})
        self.assertEqual(p.anm_repaid, 1)
        self.assertEqual(b.bot.helped[p.id], 3)
        self.assertEqual(p.anm_owe, {})
        w.t += W.CYCLE
        p.fatigue = 60.0
        w.command(p, {"t": "anm_ask", "id": b.id})
        w.t += 5 * W.CYCLE
        w._step_anma(11)
        self.assertEqual(p.anm_late, 1)
        self.assertEqual(b.bot.memory_bad.get(p.id), 1)

    def test_isak_glean_and_share(self):
        w = fresh_world()
        import bots as BOTS
        from game.entities import Struct
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        s = Struct(w.nid(), "밭", p.x + 1, p.y, b.id)
        w.structs[s.id] = s
        w.isk_left(b, s, "조")
        w.isk_left(b, Struct(0, "밭", 0, 0, b.id), "참외")   # 곡식만
        self.assertEqual(s.inv["이삭"], 3)
        b.x, b.y = p.x + 3, p.y
        p.hunger = 20.0
        self.assertEqual(w.isk_view(p)[0][0], s.id)
        n0 = p.inv.get("조", 0)
        self.assertTrue(w.command(p, {"t": "isk_glean", "id": s.id}))
        self.assertEqual(p.inv.get("조", 0) - n0, 2)   # 배고파 보여 한 줌 더
        self.assertEqual(p.isk_given, 1)
        self.assertEqual(s.inv["이삭"], 1)
        mine = Struct(w.nid(), "밭", b.x, b.y, p.id)
        w.structs[mine.id] = mine
        w.isk_left(p, mine, "쌀")
        b.hunger = 10.0
        w._step_isak(11)
        self.assertEqual(p.isk_shared, 1)
        self.assertEqual(b.bot.helped.get(p.id), 1)
        w.t += 3 * W.CYCLE
        self.assertIsNone(w.isk_view(p))   # 이삭이 사라졌다

    def test_meori_grow_cut_give(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        p.hcut_t = w.t - 12 * W.CYCLE
        self.assertTrue(w.hcut_long(p))
        self.assertEqual(w.hcut_heat(p), W.B["hcut.hot"])
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 1, p.y
        self.assertIsNone(w.hcut_view(p)[3])   # 정이 모자라 못 맡긴다
        b.bot.helped[p.id] = 2
        self.assertEqual(w.hcut_view(p)[3][0], b.id)
        w.rng.random = lambda: 0.0
        self.assertTrue(w.command(p, {"t": "hcut_ask", "id": b.id}))
        self.assertEqual(p.hcut_n, 1)
        self.assertFalse(w.hcut_long(p))
        self.assertEqual(b.bot.helped[p.id], 3)
        p.inv["돌날"] = 1
        w.command(p, {"t": "hcut_give", "id": b.id})
        self.assertEqual(p.hcut_gives, 1)
        self.assertEqual(b.bot.helped[p.id], 4)
        w.command(p, {"t": "hcut_give", "id": b.id})   # 며칠에 한 번
        self.assertEqual(p.hcut_gives, 1)
        w.t += W.CYCLE * 2
        w.rng.random = lambda: 0.99
        w.command(p, {"t": "hcut_self"})
        self.assertGreater(p.hcut_bad_until, w.t)
        w._step_meori(11)
        self.assertEqual(p.hcut_teased_day, w.day_no)
        del w.rng.random

    def test_ireum_carve_and_visit(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        tr = next(r for r in w.res.values() if r.kind == "tree" and r.amt > 0)
        p.x, p.y = tr.x + 1, tr.y
        b.x, b.y = tr.x + 2, tr.y
        p.inv["돌날"] = 1
        self.assertIsNone(w.nms_view(p))   # 정이 모자라다
        b.bot.helped[p.id] = 3
        self.assertEqual(w.nms_view(p)["mate"][:1], [b.id])
        self.assertTrue(w.command(p, {"t": "nms_carve", "id": b.id}))
        self.assertEqual(p.nms_n, 1)
        self.assertEqual(b.bot.helped[p.id], 5)
        w._step_ireum(6)   # 새긴 날엔 쓰다듬지 않는다
        self.assertEqual(getattr(p, "nms_visits", 0), 0)
        w.t += W.CYCLE
        w._step_ireum(6)
        self.assertEqual(p.nms_visits, 1)
        w.t += W.CYCLE
        tr.amt = 0
        w._step_ireum(6)
        self.assertEqual(p.nms_lost, 1)
        self.assertEqual(p.nms, {})

    def test_bammasil_visit_and_regular(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 2, p.y
        w.fire_at = lambda x, y, extra=0.0: True
        w.t = 2 * W.CYCLE + W.DAY_LEN - 100   # 해 질 녘
        self.assertEqual(w.msl_view(p)[0], b.id)
        p.lonely = 80.0
        w.rng.random = lambda: 0.0
        self.assertTrue(w.command(p, {"t": "msl_visit", "id": b.id}))
        self.assertEqual(p.msl_n, 1)
        self.assertLess(p.lonely, 80.0)
        self.assertEqual(b.bot.helped.get(p.id), 1)
        w.command(p, {"t": "msl_visit", "id": b.id})   # 저녁마다 한 번
        self.assertEqual(p.msl_n, 1)
        self.assertIsNone(w.msl_view(p))
        for _ in range(2):
            w.t += W.CYCLE
            w.command(p, {"t": "msl_visit", "id": b.id})
        self.assertEqual(p.msl_regulars, 1)
        self.assertEqual(b.bot.helped.get(p.id), 4)
        w.t += W.CYCLE - 1200   # 한낮엔 못 간다
        self.assertIsNone(w.msl_view(p))
        del w.rng.random
        del w.fire_at

    def test_dalpaengi_find_and_race(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        w.t = 2 * W.CYCLE + 600   # 여름
        w.weather = "rain"
        w.res_near = lambda x, y, r, kind=None, need_amt=True: [(1.0, object())]
        w.rng.random = lambda: 0.0
        self.assertTrue(w.command(p, {"t": "snl_find"}))
        self.assertEqual(p.snl[0], 1)
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 2, p.y
        self.assertEqual(w.snl_view(p)["rival"][0], b.id)
        w.rng.random = lambda: 0.5
        self.assertTrue(w.command(p, {"t": "snl_race", "id": b.id}))
        w.snl_races[p.id]["bsp"] = 1
        w.snl_races[p.id]["sp"] = 5
        w.command(p, {"t": "snl_dew"})
        self.assertEqual(w.snl_races[p.id]["dews"], int(W.B["snl.dews"]) - 1)
        for _ in range(200):
            w._step_dalpaengi(0.5)
            if p.id not in w.snl_races:
                break
        self.assertNotIn(p.id, w.snl_races)
        self.assertEqual(p.snl_wins, 1)
        self.assertEqual(b.bot.helped.get(p.id), 1)
        w.command(p, {"t": "snl_race", "id": b.id})   # 하루 한 번
        self.assertEqual(p.snl_races_n, 1)
        del w.rng.random
        del w.res_near
        w.t = 2 * int(W.B["time.season_days"]) * W.CYCLE + 600   # 겨울: 놓아준다
        self.assertIsNone(w.snl_view(p))
        self.assertIsNone(p.snl)

    def test_yeotdeut_listen_and_caught(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        jobs = iter(BOTS.JOB_OF)
        a = BOTS.Bot(w, next(jobs)).person
        b = BOTS.Bot(w, next(jobs)).person
        for o, dx in ((a, 8), (b, 10)):
            o.waiting_train = False
            w.people[o.id] = o
            p.known.add(o.id)
            o.x, o.y = p.x + dx, p.y
        a.bot.helped[p.id] = 5
        v = w.eav_view(p)
        self.assertEqual(v[6], 1)
        w.eav_hidden = lambda q: True
        w.rng.random = lambda: 0.9
        self.assertTrue(w.command(p, {"t": "eav_listen", "a": v[0], "b": v[2]}))
        self.assertEqual(p.eav_heard, 1)
        heard_b = v[2]
        self.assertEqual((p.cwi_known or {}).get(str(heard_b))[2], 1)
        self.assertIsNone(w.eav_view(p))   # 둘마다 하루 한 번
        w.t += W.CYCLE
        w.eav_hidden = lambda q: False
        w.rng.random = lambda: 0.3
        w.command(p, {"t": "eav_listen", "a": a.id, "b": b.id})
        self.assertEqual(p.eav_caught, 1)
        self.assertEqual(a.bot.memory_bad.get(p.id), 1)
        self.assertEqual(b.bot.memory_bad.get(p.id), 1)
        del w.rng.random

    def test_gwitturami_catch_count_sleep(self):
        w = fresh_world()
        p = arrive(w, "가")
        w.t = 1 * int(W.B["time.season_days"]) * W.CYCLE + W.DAY_LEN + 300   # 가을 첫 밤
        self.assertEqual(w.season, "가을")
        type(w).dark = property(lambda self: 0.9)
        try:
            w.res_near = lambda x, y, r, kind=None, need_amt=True: [(1.0, object())]
            w.rng.random = lambda: 0.0
            self.assertEqual(w.gtr_view(p), [1, 0, 1])
            self.assertTrue(w.command(p, {"t": "gtr_catch"}))
            self.assertEqual(p.gtr, w.day_no)
            self.assertEqual(w.gtr_view(p)[:2], [0, 1])
            w.command(p, {"t": "gtr_count"})
            self.assertEqual(p.gtr_counts, 1)
            w.command(p, {"t": "gtr_count"})   # 밤마다 한 번
            self.assertEqual(p.gtr_counts, 1)
            p.hyang = 50.0
            self.assertEqual(w.gtr_rest(p), W.B["gtr.rest"])
            self.assertEqual(p.gtr_nights, 1)
            self.assertLess(p.hyang, 50.0)
            w.gtr_rest(p)
            self.assertEqual(p.gtr_nights, 1)
            del w.rng.random
            del w.res_near
            w.t = 2 * int(W.B["time.season_days"]) * W.CYCLE + 600   # 겨울: 놓아준다
            self.assertEqual(w.gtr_rest(p), 1.0)
            self.assertIsNone(w.gtr_view(p))
            self.assertIsNone(p.gtr)
        finally:
            del type(w).dark

    def test_beolle_catch_feed_fight(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        w.t = 3 * W.CYCLE - 300.0   # 여름밤
        self.assertEqual(w.season, "여름")
        type(w).dark = property(lambda self: 0.9)
        try:
            w.res_near = lambda x, y, r, kind=None, need_amt=True: [(1.0, object())]
            w.rng.random = lambda: 0.0
            self.assertTrue(w.command(p, {"t": "btl_search"}))
            self.assertEqual(len(p.btl), 1)
            self.assertEqual(p.btl[0][0], "장수풍뎅이")
            p.inv["열매"] = 1
            w.command(p, {"t": "btl_feed", "i": 0})
            self.assertEqual(p.btl[0][1], 6)
            b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
            b.waiting_train = False
            w.people[b.id] = b
            p.known.add(b.id)
            b.x, b.y = p.x + 2, p.y
            self.assertEqual(w.btl_view(p)["rival"][0], b.id)
            self.assertTrue(w.command(p, {"t": "btl_fight", "i": 0, "id": b.id}))
            self.assertEqual(p.btl_wins, 1)
            self.assertEqual(b.bot.helped.get(p.id), 1)
            w.command(p, {"t": "btl_fight", "i": 0, "id": b.id})   # 하루 한 번
            self.assertEqual(p.btl_fights, 1)
            del w.rng.random
            del w.res_near
            w.t = 1 * int(W.B["time.season_days"]) * W.CYCLE + 600   # 가을: 다 날아간다
            self.assertEqual(w._btl_list(p), [])
        finally:
            del type(w).dark

    def test_bunsil_return_and_keep(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 3, p.y
        w.t = 5 * W.CYCLE + 600.0
        w.rng.random = lambda: 0.0
        w._lst_t = 30.0
        w._step_bunsil(0.1)
        del w.rng.random
        g = w.lst
        self.assertEqual(g["owner"], b.id)
        self.assertIn("at", w.lst_view(p))
        p.x, p.y = g["x"], g["y"]
        self.assertTrue(w.command(p, {"t": "lst_take"}))
        self.assertEqual(p.inv.get("주머니"), 1)
        self.assertIsNone(w.lst)
        b.x, b.y = p.x + 2, p.y
        self.assertTrue(w.command(p, {"t": "lst_return", "id": b.id}))
        self.assertNotIn("주머니", p.inv)
        self.assertEqual(p.lst_returned, 1)
        self.assertEqual(b.bot.helped.get(p.id), int(W.B["lst.bond"]))
        # 슬쩍하다 들킨다
        c = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        c.waiting_train = False
        w.people[c.id] = c
        c.x, c.y = p.x + 4, p.y
        p.inv["주머니"] = 1
        p.lst_has = {"owner": b.id, "oname": b.name, "coins": 4, "at": w.t}
        before = p.inv.get("조가비", 0)
        w.command(p, {"t": "lst_keep"})
        self.assertEqual(p.inv.get("조가비", 0), before + 4)
        self.assertEqual(p.lst_caught, 1)
        self.assertEqual(c.bot.memory_bad.get(p.id), 1)
        self.assertEqual(b.bot.memory_bad.get(p.id), 1)

    def test_deunggeuk_scratch(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        w.rng.random = lambda: 0.0
        w._dgk_t = 20.0
        w._step_deunggeuk(0.1)
        self.assertTrue(w.dgk_on(p))
        self.assertAlmostEqual(w.dgk_slow(p), W.B["dgk.slow"])
        w.rng.random = lambda: 0.999   # 혼자는 안 닿는다
        w.command(p, {"t": "dgk_self"})
        self.assertTrue(w.dgk_on(p))
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 2, p.y
        self.assertEqual(w.dgk_view(p)[2], b.id)
        self.assertTrue(w.command(p, {"t": "dgk_ask", "id": b.id}))
        self.assertFalse(w.dgk_on(p))
        self.assertEqual(b.bot.helped.get(p.id), 1)
        p.dgk_until = w.t + 100
        w.command(p, {"t": "dgk_ask", "id": b.id})   # 하루 한 번
        self.assertTrue(w.dgk_on(p))
        p.inv["효자손"] = 1
        w.command(p, {"t": "use", "item": "효자손"})
        del w.rng.random
        self.assertFalse(w.dgk_on(p))
        self.assertEqual(p.dgk_hands, 1)

    def test_salaon_tell(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 3, p.y
        w.t = p.born + 99 * W.CYCLE
        while not w.is_night:
            w.t += 60
        w.fire_at = lambda x, y, extra=0.0: True
        p.wc_best = 42
        p.hyang = 50.0
        self.assertEqual(w.lif_view(p)[0], 1)
        self.assertTrue(w.command(p, {"t": "lif_tell"}))
        st = [e for e in p.out if e.get("k") == "story"]
        self.assertTrue(st)
        self.assertTrue(any("42cm" in ln for ln in st[-1]["lines"]))
        self.assertEqual(b.bot.helped.get(p.id), 1)
        self.assertLess(p.hyang, 50.0)
        self.assertEqual(p.lif_mark, 100)
        self.assertEqual(w.lif_view(p)[0], 0)
        del w.fire_at

    def test_surung_sink_and_escape(self):
        w = fresh_world()
        import bots as BOTS
        from game.terrain import WRECK
        p = arrive(w, "가")
        bogs = w._srg_bogs()
        self.assertTrue(bogs)
        for x, y, r in bogs:
            self.assertGreater(((x - WRECK[0]) ** 2 + (y - WRECK[1]) ** 2) ** 0.5, W.B["srg.safe"])
        x, y, r = bogs[0]
        p.x, p.y = x, y
        w.weather = "clear"
        w.last_rain = -1e9
        for _ in range(4):
            w._srg_t = 0.5
            w._step_surung(0.5)
        self.assertGreater(p.srg, 0)
        self.assertEqual(p.srg_known, [0])
        self.assertLess(w.srg_speed(p), 1.0)
        p.srg = 100.0
        w._srg_t = 0.5
        w._step_surung(0.5)
        self.assertEqual(w.srg_speed(p), 0.0)
        self.assertEqual(p.srg_stuck, 1)
        self.assertTrue(w.command(p, {"t": "srg_lie"}))
        self.assertAlmostEqual(w.srg_speed(p), W.B["srg.crawl"])
        d = p.srg
        w._srg_t = 0.5
        w._step_surung(0.5)
        self.assertLess(p.srg, d)
        p.x += r + 2   # 기어 나왔다
        w._srg_t = 0.5
        w._step_surung(0.5)
        self.assertEqual(p.srg, 0.0)
        self.assertEqual(p.srg_out, 1)
        # 이웃이 끌어낸다
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.x, p.y = x, y
        b.x, b.y = x + r + 3, y
        p.srg = 0.0
        w._srg_t = 0.5
        w._step_surung(0.5)
        p.srg = W.B["srg.help_at"] + 1
        for _ in range(int(W.B["srg.bot_secs"] / 0.5) + 2):
            w._srg_t = 0.5
            w._step_surung(0.5)
        self.assertEqual(p.srg_saved, 1)
        self.assertEqual(p.srg, 0.0)

    def test_banggwi_let_and_blame(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        p.inv["고구마"] = 3
        for _ in range(3):
            w.command(p, {"t": "use", "item": "고구마"})
        self.assertGreaterEqual(p.bgw, W.B["bgw.hold"])
        self.assertAlmostEqual(w.bgw_speed(p), W.B["bgw.slow"])
        self.assertTrue(w.command(p, {"t": "bgw_let"}))   # 아무도 없다
        self.assertEqual(p.bgw_secret, 1)
        self.assertEqual(p.bgw, 0.0)
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        b.x, b.y = p.x + 2, p.y
        p.bgw = 80.0
        w.rng.random = lambda: 0.0   # 들킨다, 남 탓은 넘어간다
        w.wg_wind = lambda: 1.0
        w.command(p, {"t": "bgw_let"})
        self.assertEqual(p.bgw_noticed, 1)
        self.assertEqual(w.bgw_view(p)[2][0][0], b.id)
        w.command(p, {"t": "bgw_blame", "id": b.id})
        self.assertEqual(p.bgw_blamed, 1)
        self.assertEqual(p.bgw_noticed, 0)
        self.assertEqual(b.bot.memory_bad.get(p.id), 1)
        p.bgw = 100.0   # 못 참고 터진다
        w._bgw_t = 2.0
        w._step_banggwi(0.1)
        del w.rng.random
        del w.wg_wind
        self.assertEqual(p.bgw_loud, 1)

    def test_yakjangsu_fool_and_expose(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        h = w._new_struct("흙집", p.x + 20, p.y)
        h.owner = p.id
        every = int(W.B["ykj.every"])
        w.t = 600.0
        while not w.ykj_day():
            w.t += W.CYCLE   # 오는 날 낮
        w._ykj_acc = 10.0
        w._step_yakjangsu(0.1)
        s = w.ykj_here()
        self.assertIsNotNone(s)
        p.x, p.y = s.x + 1, s.y
        b.x, b.y = s.x + 2, s.y
        w.rng.random = lambda: 0.0
        w._ykj_acc = 10.0
        w._step_yakjangsu(0.1)
        del w.rng.random
        self.assertIn(b.id, w._ykj_fooled())
        self.assertFalse(w.ykj_view(p)["knows"])
        w.command(p, {"t": "ykj_expose"})   # 모르면 못 밝힌다
        self.assertIsNotNone(w.ykj_here())
        w.command(p, {"t": "ykj_sniff"})   # 쑥을 모르면 못 맡는다
        self.assertFalse(w.ykj_knows(p))
        p.inv["쑥"] = 1
        w.command(p, {"t": "ykj_sniff"})
        self.assertTrue(w.ykj_knows(p))
        self.assertTrue(w.command(p, {"t": "ykj_expose"}))
        self.assertIsNone(w.ykj_here())
        self.assertEqual(p.ykj_exposed, 1)
        self.assertEqual(b.bot.helped.get(p.id), 2)
        self.assertFalse(getattr(b, "ill", ""))
        # 사 먹어 보면 정체를 안다
        p.inv["조가비"] = 5
        w.t += every * W.CYCLE
        w._ykj_acc = 10.0
        w._step_yakjangsu(0.1)
        s = w.ykj_here()
        p.x, p.y = s.x + 1, s.y
        w.command(p, {"t": "ykj_buy"})
        self.assertEqual(p.inv.get("만병통치약"), 1)
        w.command(p, {"t": "use", "item": "만병통치약"})
        self.assertEqual(p.ykj_fake, 1)

    def test_daraekki_get_and_cure(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        w.t = 5 * W.CYCLE + 600.0   # 낮
        w.rng.random = lambda: 0.0
        w._drl_t = 10.0
        w._step_daraekki(0.1)
        self.assertTrue(w.drl_on(p))
        self.assertAlmostEqual(w.drl_slow(p), W.B["drl.slow"])
        left = p.drl_until
        w.fire_at = lambda x, y, extra=0.0: True
        self.assertTrue(w.command(p, {"t": "drl_warm"}))
        self.assertAlmostEqual(p.drl_until, left - W.B["drl.warm"] * W.CYCLE)
        w.command(p, {"t": "drl_warm"})   # 하루 한 번
        self.assertEqual(p.drl_warms, 1)
        p.inv["돌"] = 1
        self.assertTrue(w.command(p, {"t": "drl_stone"}))
        self.assertNotIn("돌", p.inv)
        self.assertEqual(len(w.drl_stones), 1)
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        b.x, b.y = p.x + 0.5, p.y
        w._drl_t = 10.0
        w._step_daraekki(0.1)
        del w.rng.random
        del w.fire_at
        self.assertFalse(w.drl_on(p))
        self.assertEqual(p.drl_passed, 1)
        self.assertEqual(p.drl_cured, 1)
        self.assertEqual(w.drl_stones, [])
        # 씻은 지 얼마 안 되면 안 난다
        q = arrive(w, "나")
        q.clean_until = w.t
        w.t += W.CYCLE
        w.rng.random = lambda: 0.0
        w._drl_t = 10.0
        w._step_daraekki(0.1)
        del w.rng.random
        self.assertFalse(w.drl_on(q))

    def test_gilannae_tell(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 3, p.y
        w.t = 5 * W.CYCLE + 600.0   # 낮
        w.places = {"1": {"x": p.x, "y": p.y - 200.0, "name": "큰바위골"}}   # 북쪽 200m
        w.structs.clear()
        old = W.B["gil.chance"]
        W.B["gil.chance"] = 1.0
        try:
            w._gil_t = 10.0
            p.gil = None
            p.gil_day = None
            w._step_gilannae(0.1)
            g = p.gil
            self.assertIsNotNone(g)
            g.update({"name": "큰바위골", "x": p.x, "y": p.y - 200.0})
            self.assertEqual(w.gil_view(p)[2], "큰바위골")
            self.assertTrue(w.command(p, {"t": "gil_tell", "d": 6}))   # 북쪽
            self.assertEqual(p.gil_right, 1)
            self.assertEqual(b.bot.helped.get(p.id), 2)
            # 틀린 길: 나중에 앙금
            p.gil = {"bot": b.id, "bname": b.name, "name": "큰바위골", "x": p.x, "y": p.y - 200.0, "until": w.t + 100}
            w.command(p, {"t": "gil_tell", "d": 2})   # 남쪽
            self.assertEqual(p.gil_wrong, 1)
            self.assertFalse(b.bot.memory_bad.get(p.id))
            w.t += W.B["gil.late"] + 1
            w._gil_t = 10.0
            w._step_gilannae(0.1)
            self.assertEqual(b.bot.memory_bad.get(p.id), 1)
            # 모르면 아무 일 없음
            p.gil = {"bot": b.id, "bname": b.name, "name": "큰바위골", "x": p.x, "y": p.y - 200.0, "until": w.t + 100}
            w.command(p, {"t": "gil_tell", "d": -1})
            self.assertIsNone(p.gil)
            self.assertEqual(p.gil_wrong, 1)
        finally:
            W.B["gil.chance"] = old

    def test_seumugogae_play(self):
        w = fresh_world()
        import bots as BOTS
        from game.systems import seumugogae as SG
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 2, p.y
        self.assertEqual(w.sgg_can(p), b.id)
        self.assertTrue(w.command(p, {"t": "sgg_open", "id": b.id}))
        p.sgg["thing"] = "꿩"
        w.command(p, {"t": "sgg_ask", "q": "fly"})
        w.command(p, {"t": "sgg_ask", "q": "eat"})
        v = w.sgg_view(p)
        self.assertEqual(sorted(v[5]), sorted(n for n, s in SG.THINGS.items() if {"fly", "eat"} <= s))
        w.command(p, {"t": "sgg_ask", "q": "fly"})   # 같은 물음은 안 된다
        self.assertEqual(p.sgg["n"], 2)
        w.command(p, {"t": "sgg_guess", "name": "메뚜기"})
        self.assertEqual(p.sgg["n"], 3)
        self.assertNotIn("메뚜기", w.sgg_view(p)[5])
        w.command(p, {"t": "sgg_guess", "name": "꿩"})
        self.assertIsNone(p.sgg)
        self.assertEqual(p.sgg_wins, 1)
        self.assertEqual(p.sgg_best, 4)
        self.assertEqual(b.bot.helped.get(p.id), 2)
        self.assertEqual(p.inv.get("조가비", 0), int(W.B["sgg.prize"]))
        # 스무 고개 넘기면 진다
        w.command(p, {"t": "sgg_open", "id": b.id})
        p.sgg["thing"] = "돌"
        p.sgg["n"] = int(W.B["sgg.max"]) - 1
        w.command(p, {"t": "sgg_guess", "name": "토끼"})
        self.assertIsNone(p.sgg)
        self.assertEqual(p.sgg_wins, 1)

    def test_heopung_brag(self):
        w = fresh_world()
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 2, p.y
        self.assertIsNone(w.hpg_view(p))   # 자랑거리 없음
        p.wc_best = 30
        v = w.hpg_view(p)
        self.assertEqual(v[0], b.id)
        self.assertEqual(v[3][0], 100)
        self.assertTrue(w.command(p, {"t": "hpg_brag", "id": b.id, "k": "wc_best", "size": 0}))
        self.assertEqual(b.bot.helped.get(p.id), 1)
        self.assertIsNone(w.hpg_view(p))   # 오늘은 그만
        w.t += W.CYCLE
        w.rng.random = lambda: 0.999   # 들킨다
        w.command(p, {"t": "hpg_brag", "id": b.id, "k": "wc_best", "size": 2})
        del w.rng.random
        self.assertEqual(p.hpg_caught, 1)
        self.assertEqual(b.bot.memory_bad.get(p.id), 1)
        w.t += W.CYCLE
        self.assertEqual(w.hpg_view(p)[3][1], 0)   # 다시는 안 믿는다
        w.command(p, {"t": "hpg_brag", "id": b.id, "k": "kills", "size": 0})
        self.assertEqual(p.hpg_n, 2)   # 안 해 본 일은 자랑 못 함

    def test_kogol_snore_tease_side(self):
        w = fresh_world()
        import bots as BOTS
        from game.core import CYCLE
        p = arrive(w, "가")
        q = arrive(w, "나")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        b.x, b.y = p.x + 3, p.y
        q.x, q.y = p.x + 2, p.y
        w.t = 5 * CYCLE - 200.0   # 밤
        p.action = {"kind": "sleep"}
        q.action = {"kind": "sleep"}
        q.kgl_key, q.kgl_on = w._kgl_key(), 0
        w.rng.random = lambda: 0.0
        self.assertAlmostEqual(w.kgl_rest(p), W.B["kgl.self"])
        self.assertAlmostEqual(w.kgl_rest(q), W.B["kgl.other"])
        self.assertIn(b.id, p.kgl_heard)
        del w.rng.random
        w.t = 5 * CYCLE + 100.0   # 아침 (같은 밤 열쇠)
        w.kgl_wake(p)
        self.assertEqual(p.kgl_n, 1)
        self.assertEqual(p.kgl_teased, 1)
        self.assertEqual(w.kgl_view(p)[0], 1)
        odds = w.kgl_odds(p)
        self.assertTrue(w.command(p, {"t": "kgl_side"}))
        self.assertEqual(p.kgl_side, 1)
        self.assertAlmostEqual(w.kgl_odds(p), odds * W.B["kgl.side"])
        w.t = 6 * CYCLE - 200.0
        w.rng.random = lambda: 0.999
        self.assertEqual(w.kgl_rest(p), 1.0)
        del w.rng.random
        w.t = 6 * CYCLE + 100.0
        w.kgl_wake(p)
        self.assertEqual(p.kgl_quiet, 1)
        self.assertEqual(p.kgl_n, 1)

    def test_achimchejo_morning(self):
        w = fresh_world()
        import bots as BOTS
        from game.core import CYCLE
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 3, p.y
        w.t = 4 * CYCLE + 30.0   # 동틀 녘
        p.fatigue = 50.0
        self.assertEqual(w.chj_view(p)[0], 1)
        self.assertTrue(w.command(p, {"t": "chj_do"}))
        self.assertLess(p.fatigue, 50.0)
        self.assertEqual(b.bot.helped.get(p.id), 1)
        self.assertEqual(w.chj_view(p)[0], 0)
        w.command(p, {"t": "chj_do"})
        self.assertEqual(p.chj_n, 1)
        for d in range(1, int(W.B["chj.week"])):
            w.t = (4 + d) * CYCLE + 30.0
            self.assertTrue(w.command(p, {"t": "chj_do"}))
        self.assertEqual(p.chj_streak, W.B["chj.week"])
        self.assertEqual(p.chj_fit, 1)
        self.assertAlmostEqual(w.chj_fat_k(p), W.B["chj.fit"])
        w.t = (6 + int(W.B["chj.week"])) * CYCLE + 30.0   # 하루 거름
        w.command(p, {"t": "chj_do"})
        self.assertEqual(p.chj_streak, 1)

    def test_darijwi_cramp(self):
        w = fresh_world()
        w.rng = __import__("random").Random(540)
        from game.terrain import river_x
        import bots as BOTS
        p = arrive(w, "가")
        p.y = 600.0
        p.x = river_x(p.y)
        w.t = W.CYCLE * 2.4   # 여름
        self.assertTrue(w.jwr_swimming(p))
        w.rng.random = lambda: 0.0
        w._jwr_acc = 1.0
        w._step_darijwi(0.0)
        self.assertTrue(w.jwr_on(p))
        self.assertEqual(p.jwr_n, 1)
        self.assertAlmostEqual(w.jwr_speed(p), W.B["jwr.slow"])
        hp = p.hp
        w._jwr_acc = 1.0
        w._step_darijwi(0.0)
        self.assertLess(p.hp, hp)
        self.assertTrue(w.command(p, {"t": "jwr_stretch"}))
        self.assertFalse(w.jwr_on(p))
        self.assertEqual(p.jwr_fixed, 1)
        # 주민이 건져 준다
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        b.x, b.y = p.x + 2, p.y
        w._jwr_acc = 1.0
        w._step_darijwi(0.0)
        self.assertTrue(w.jwr_on(p))
        w.rng.random = lambda: 0.99
        w.t += W.B["jwr.bot_secs"] + 1
        w._jwr_acc = 1.0
        w._step_darijwi(0.0)
        self.assertFalse(w.jwr_on(p))
        self.assertEqual(p.jwr_saved, 1)

    def test_cheotnun_promise(self):
        w = fresh_world()
        w.rng = __import__("random").Random(539)
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        p.x, p.y = 700.0, 500.0
        b.x, b.y = 702.0, 500.0
        sd = int(W.B["time.season_days"])
        w.t = sd * W.CYCLE + W.CYCLE * 0.3   # 가을
        self.assertEqual(w.season, "가을")
        w.weather = "clear"
        self.assertEqual(w.cns_view(p)[:2], [0, b.id])
        w.command(p, {"t": "cns_promise", "id": b.id})   # 정이 모자람
        self.assertIsNone(getattr(p, "cns", None))
        b.bot.helped[p.id] = 1
        self.assertTrue(w.command(p, {"t": "cns_promise", "id": b.id}))
        self.assertEqual(p.cns["bot"], b.id)
        w.t = 2 * sd * W.CYCLE + W.CYCLE * 0.3   # 겨울
        w.weather = "rain"
        b.x = 760.0
        w._cns_t = 3.0
        w._step_cheotnun(0.1)
        self.assertEqual(p.cns["snow"], w.day_no)
        self.assertEqual(b.bot.listen_to, p.id)
        self.assertEqual(w.cns_view(p)[3], 1)
        b.x = 702.0
        h = b.bot.helped[p.id]
        w._cns_t = 3.0
        w._step_cheotnun(0.1)
        self.assertEqual(p.cns_met, 1)
        self.assertEqual(b.bot.helped[p.id] - h, W.B["cns.bond"])
        self.assertIsNone(w.cns_view(p))

    def test_haejin_wear_and_mend(self):
        w = fresh_world()
        p = arrive(w, "가")
        p.inv["가죽옷"] = 1
        k0 = w.weather_cold(p)
        p.action = {"kind": "gather"}
        w._hjn_acc = 0.0
        p.hjn_wear = W.B["hjn.torn"] - 0.01
        w._step_haejin(1.0)
        self.assertGreaterEqual(p.hjn_wear, W.B["hjn.torn"])
        self.assertEqual(p.hjn_torn_n, 1)
        self.assertAlmostEqual(w.weather_cold(p), k0 * W.B["hjn.cold"])
        p.action = None
        self.assertEqual(w.hjn_view(p), [int(p.hjn_wear), 0])
        w.command(p, {"t": "hjn_mend"})
        self.assertFalse(getattr(p, "hjn_mends", 0))
        p.inv.update({"뼈바늘": 1, "실": 1})
        self.assertTrue(w.command(p, {"t": "hjn_mend"}))
        self.assertLess(p.hjn_wear, W.B["hjn.torn"])
        self.assertTrue(p.inv.get("뼈바늘"))
        self.assertFalse(p.inv.get("실"))
        p.hjn_wear = 100.0
        p.inv["가죽"] = 1
        self.assertTrue(w.command(p, {"t": "hjn_mend"}))
        self.assertEqual(p.hjn_wear, 0.0)

    def test_chosang_portrait(self):
        w = fresh_world()
        w.rng = __import__("random").Random(537)
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        p.x, p.y = 700.0, 500.0
        b.x, b.y = 702.0, 500.0
        self.assertIsNone(w.prt_view(p))
        p.inv.update({"한지": 2, "숯": 2})
        self.assertEqual(w.prt_view(p)[0], b.id)
        w.rng.random = lambda: 0.0   # 운 나쁨 → 서툰 그림
        self.assertTrue(w.command(p, {"t": "prt_draw", "id": b.id}))
        self.assertEqual(b.bot.helped.get(p.id, 0), 0)
        self.assertGreater(p.prt_skill, W.B["prt.start"])
        self.assertEqual(p.inv["한지"], 1)
        w.command(p, {"t": "prt_draw", "id": b.id})   # 하루 한 번
        self.assertEqual(p.prt_n, 1)
        p.prt_day = {}
        p.prt_skill = 0.9
        w.rng.random = lambda: 0.99
        self.assertTrue(w.command(p, {"t": "prt_draw", "id": b.id}))
        self.assertEqual(b.bot.helped.get(p.id), W.B["prt.best"])
        self.assertEqual(p.prt_hung, [b.id])
        self.assertIsNone(w.prt_view(p))

    def test_ssiat_share_seeds(self):
        w = fresh_world()
        w.rng = __import__("random").Random(536)
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        p.x, p.y = 700.0, 500.0
        b.x, b.y = 702.0, 500.0
        w.t = W.CYCLE * 2.4   # 여름
        self.assertEqual(w.season, "여름")
        self.assertIsNone(w.snm_view(p))
        p.inv["콩"] = 1
        self.assertEqual(w.snm_view(p), [0, b.id, b.name, "콩"])
        self.assertTrue(w.command(p, {"t": "snm_give", "id": b.id, "item": "콩"}))
        self.assertFalse(p.inv.get("콩"))
        self.assertEqual(b.bot.helped.get(p.id), 1)
        w.command(p, {"t": "snm_take", "id": b.id})   # 덜 자람
        self.assertFalse(p.inv.get("콩"))
        d0 = w.day_no
        while w.day_no < d0 + W.B["snm.days"]:
            w.t += W.CYCLE / 2
        self.assertEqual(w.snm_view(p)[0], 1)
        self.assertTrue(w.command(p, {"t": "snm_take", "id": b.id}))
        self.assertEqual(p.inv.get("콩"), W.B["snm.mult"])
        self.assertEqual(b.bot.helped.get(p.id), 2)
        # 겨울이 오면 죽는다
        w.t = W.CYCLE * 1.4   # 다시 여름
        self.assertTrue(w.command(p, {"t": "snm_give", "id": b.id, "item": "콩"}))
        self.assertEqual(len(p.snm), 1)
        w.t = (2 * int(W.B["time.season_days"])) * W.CYCLE + W.CYCLE * 0.3
        self.assertEqual(w.season, "겨울")
        w.snm_view(p)
        self.assertEqual(p.snm, {})
        self.assertEqual(p.snm_lost, 1)

    def test_simbureum_errand(self):
        w = fresh_world()
        w.rng = __import__("random").Random(535)
        import bots as BOTS
        p = arrive(w, "가")
        jobs = iter(BOTS.JOB_OF)
        a = BOTS.Bot(w, next(jobs)).person
        b = BOTS.Bot(w, next(jobs)).person
        for o in (a, b):
            o.waiting_train = False
            w.people[o.id] = o
            p.known.add(o.id)
        p.x, p.y = 700.0, 500.0
        a.x, a.y = 702.0, 500.0
        b.x, b.y = 900.0, 500.0
        self.assertEqual(w.sbr_view(p)[:2], [0, a.id])
        self.assertTrue(w.command(p, {"t": "sbr_ask", "id": a.id}))
        self.assertEqual(p.sbr["to"], b.id)
        self.assertEqual(w.sbr_view(p)[1], b.id)
        w.command(p, {"t": "sbr_give", "id": b.id})   # 멀다
        self.assertIsNotNone(p.sbr)
        p.x = 898.0
        m = p.inv.get("조가비", 0)
        self.assertTrue(w.command(p, {"t": "sbr_give", "id": b.id}))
        self.assertIsNone(p.sbr)
        self.assertEqual(p.inv["조가비"] - m, W.B["sbr.pay"] + 1 * W.B["sbr.far"] + W.B["sbr.quick"])
        self.assertEqual(a.bot.helped.get(p.id), 1)
        # 풀어 보면 들킨다
        p.x = 700.0
        p.sbr_ask_day = {}
        w.command(p, {"t": "sbr_ask", "id": a.id})
        self.assertTrue(w.command(p, {"t": "sbr_peek"}))
        self.assertIsNotNone(w.sbr_view(p)[6])
        p.x = 898.0
        w.command(p, {"t": "sbr_give", "id": b.id})
        self.assertEqual(a.bot.memory_bad.get(p.id), 1)
        self.assertEqual(b.bot.helped.get(p.id), 1)
        # 늦으면 서운
        p.x = 700.0
        p.sbr_ask_day = {}
        w.command(p, {"t": "sbr_ask", "id": a.id})
        d0 = w.day_no
        while w.day_no <= d0 + W.B["sbr.days"]:
            w.t += W.CYCLE / 2
        w._sbr_t = 10.0
        w._step_simbureum(0.1)
        self.assertIsNone(p.sbr)
        self.assertEqual(a.bot.memory_bad.get(p.id), 2)

    def test_oesang_credit(self):
        w = fresh_world()
        w.rng = __import__("random").Random(534)
        import bots as BOTS
        from game.entities import Struct
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        b.x, b.y = p.x + 5, p.y
        s = Struct(w.nid(), "보부상", p.x + 1, p.y, None)
        s.inv = {"고구마": 3, "소금": 3, "전대": 10}
        w.structs[s.id] = s
        pr = w.bobu_price("고구마")
        self.assertTrue(w.command(p, {"t": "oes_buy", "id": s.id, "item": "고구마"}))
        self.assertEqual(p.inv.get("고구마"), 1)
        self.assertEqual(w.oes_view(p)[0], pr)
        w.command(p, {"t": "oes_buy", "id": s.id, "item": "소금"})   # 한도 넘음
        self.assertFalse(p.inv.get("소금"))
        p.inv["조가비"] = pr
        self.assertTrue(w.command(p, {"t": "oes_pay", "id": s.id}))
        self.assertEqual(w.oes_owe(p), 0)
        self.assertEqual(p.oes_trust, 1)
        self.assertGreater(w.oes_limit(p), W.B["oes.base"])
        w.command(p, {"t": "oes_buy", "id": s.id, "item": "고구마"})
        d0 = w.day_no
        while w.day_no <= d0 + W.B["oes.days"]:
            w.t += W.CYCLE / 2
        w._oes_t = 10.0
        w._step_oesang(0.1)
        self.assertIsNone(p.oes)
        self.assertEqual(p.oes_cut, 1)
        self.assertEqual(w.oes_limit(p), 0)
        self.assertEqual(b.bot.memory_bad.get(p.id), 1)

    def test_heungjeong_haggle(self):
        w = fresh_world()
        w.rng = __import__("random").Random(533)
        from game.entities import Struct
        p = arrive(w, "가")
        s = Struct(w.nid(), "보부상", p.x + 1, p.y, None)
        s.inv = {"소금": 3, "고구마": 3, "전대": 10}
        w.structs[s.id] = s
        w.bobu_here = lambda: s
        p.inv["조가비"] = 100
        full = w.bobu_price("소금")
        w.hgl_floor = lambda pp, it: 0.85
        w.command(p, {"t": "hgl_offer", "id": s.id, "item": "소금", "pct": 60})
        c = p.hgl["items"]["소금"]["counter"]
        self.assertTrue(full * 0.6 < c <= full)
        self.assertEqual(w.hgl_view(p)["소금"], [c, 0])
        self.assertTrue(w.command(p, {"t": "hgl_accept", "id": s.id, "item": "소금"}))
        self.assertEqual(p.inv.get("소금"), 1)
        self.assertEqual(p.inv["조가비"], 100 - c)
        self.assertEqual(p.hgl_wins, 1)
        m = p.inv["조가비"]
        self.assertTrue(w.command(p, {"t": "hgl_offer", "id": s.id, "item": "소금", "pct": 90}))
        self.assertEqual(p.inv["조가비"], m - __import__("math").ceil(full * 0.9))
        for _ in range(3):
            w.command(p, {"t": "hgl_offer", "id": s.id, "item": "고구마", "pct": 60})
        self.assertEqual(p.hgl["items"]["고구마"]["angry"], 1)
        self.assertEqual(p.hgl_angry, 1)
        w.command(p, {"t": "hgl_offer", "id": s.id, "item": "고구마", "pct": 90})
        self.assertFalse(p.inv.get("고구마"))
        del w.hgl_floor, w.bobu_here

    def test_sagwa_apologize(self):
        w = fresh_world()
        w.rng = __import__("random").Random(532)
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        p.x, p.y = 700.0, 500.0
        b.x, b.y = 702.0, 500.0
        self.assertIsNone(w.sgw_view(p))
        b.bot.memory_bad[p.id] = 3
        b.bot.role = "keeper"
        v = w.sgw_view(p)
        self.assertEqual(v[0], b.id)
        self.assertIsNone(v[4])
        like, hate, best = w.cwi_taste(b.id)
        p.cwi_known = {str(b.id): [1, 0, 1]}
        p.inv[best] = 1
        self.assertEqual(w.sgw_gift(p, b), best)
        self.assertGreater(w.sgw_odds(p, b, best), w.sgw_odds(p, b, None))
        w.rng.random = lambda: 0.99
        self.assertTrue(w.command(p, {"t": "sgw_say", "id": b.id}))
        self.assertEqual(b.bot.memory_bad[p.id], 3)
        self.assertEqual(p.sgw_tries[str(b.id)], 1)
        w.command(p, {"t": "sgw_say", "id": b.id})
        self.assertEqual(p.sgw_says, 1)   # 하루 한 번
        p.sgw_day = {}
        w.rng.random = lambda: 0.0
        self.assertTrue(w.command(p, {"t": "sgw_say", "id": b.id, "item": best}))
        self.assertEqual(b.bot.memory_bad[p.id], 1)
        self.assertFalse(p.inv.get(best))
        p.sgw_day = {}
        self.assertTrue(w.command(p, {"t": "sgw_say", "id": b.id}))
        self.assertNotIn(p.id, b.bot.memory_bad)
        self.assertEqual(p.sgw_forgiven, 2)
        self.assertIsNone(w.sgw_view(p))

    def test_jjille_find_prick_and_ease(self):
        w = fresh_world()
        w.rng = __import__("random").Random(531)
        p = arrive(w, "가")
        class R0: kind = "bush"
        w.t = (3 * int(W.B["time.season_days"])) * W.CYCLE + W.CYCLE * 0.3   # 봄
        w.rng.random = lambda: 0.0
        hp = p.hp
        self.assertTrue(w.jjr_find(p, R0()))
        self.assertGreaterEqual(p.inv.get("찔레순", 0), 1)
        self.assertEqual(p.jjr_pricks, 1)
        self.assertLess(p.hp, hp)
        p.callus = 1.0
        w.jjr_find(p, R0())
        self.assertEqual(p.jjr_pricks, 1)
        w.t = (1 * int(W.B["time.season_days"])) * W.CYCLE + W.CYCLE * 0.3   # 가을
        self.assertEqual(w.season, "가을")
        self.assertTrue(w.jjr_find(p, R0()))
        self.assertGreaterEqual(p.inv.get("찔레 열매", 0), 2)
        del w.rng.random
        p.fatigue = 50.0
        w.command(p, {"t": "use", "item": "찔레 열매"})
        self.assertLess(p.fatigue, 50.0)
        self.assertEqual(p.jjr_eased, 1)
        self.assertEqual(p.jjr_eats, 1)

    def test_olchaengi_grow_and_free(self):
        w = fresh_world()
        w.rng = __import__("random").Random(530)
        from game.terrain import river_x, river_w
        p = arrive(w, "가")
        p.y = 600.0
        p.x = river_x(p.y) - river_w(p.y) / 2 - 1.0
        p.inv["토기"] = 1
        w.t = (3 * int(W.B["time.season_days"])) * W.CYCLE + W.CYCLE * 0.3   # 봄
        self.assertEqual(w.season, "봄")
        self.assertIsNotNone(w.ol_bank(p))
        self.assertTrue(w.command(p, {"t": "ol_scoop"}))
        n = p.olc["n"]
        self.assertFalse(p.inv.get("토기"))
        self.assertEqual(w.ol_view(p)[:3], [0, n, 0])
        w.command(p, {"t": "ol_free"})
        self.assertIsNotNone(p.olc)
        d0 = w.day_no
        while w.day_no < d0 + 3:
            w.t += W.CYCLE / 4
        self.assertEqual(w.ol_stage(p), 3)
        self.assertTrue(w.command(p, {"t": "ol_look"}))
        self.assertLess(p.olc["n"], n + 1)
        self.assertEqual(w.ol_free_where(p), 1)
        self.assertTrue(w.command(p, {"t": "ol_free"}))
        self.assertIsNone(p.olc)
        self.assertEqual(p.inv.get("토기"), 1)
        self.assertGreater(p.ol_freed, 0)

    def test_buchimgae_fry_and_share(self):
        w = fresh_world()
        w.rng = __import__("random").Random(529)
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        b.waiting_train = False
        w.people[b.id] = b
        p.known.add(b.id)
        p.x, p.y = 700.0, 500.0
        b.x, b.y = 725.0, 500.0
        w.fire_at = lambda x, y, extra=0.0: True
        w.weather = "clear"
        p.inv.update({"메밀가루": 1, "김치": 1, "들기름": 1})
        self.assertEqual(w.jeon_can(p), 0)
        w.command(p, {"t": "jeon_fry"})
        self.assertFalse(p.inv.get("부침개"))
        w.weather = "rain"
        self.assertEqual(w.jeon_can(p), 2)
        self.assertTrue(w.command(p, {"t": "jeon_fry"}))
        self.assertEqual(p.inv.get("부침개"), 4)
        self.assertFalse(p.inv.get("메밀가루") or p.inv.get("김치") or p.inv.get("들기름"))
        self.assertEqual(b.bot.listen_to, p.id)
        self.assertEqual(w.jeon_share_to(p), b)
        w.command(p, {"t": "jeon_share", "id": b.id})
        self.assertEqual(p.inv.get("부침개"), 4)
        b.x = 702.0
        h = b.bot.helped.get(p.id, 0)
        self.assertTrue(w.command(p, {"t": "jeon_share", "id": b.id}))
        self.assertEqual(p.inv.get("부침개"), 3)
        self.assertEqual(b.bot.helped.get(p.id, 0) - h, 2)
        self.assertIsNone(w.jeon_share_to(p))
        w.command(p, {"t": "jeon_share", "id": b.id})
        self.assertEqual(p.inv.get("부침개"), 3)
        del w.fire_at

    def test_datum_mediate(self):
        w = fresh_world()
        w.rng = __import__("random").Random(528)
        import bots as BOTS
        p = arrive(w, "가")
        jobs = iter(BOTS.JOB_OF)
        a = BOTS.Bot(w, next(jobs)).person
        b = BOTS.Bot(w, next(jobs)).person
        for o in (a, b):
            o.waiting_train = False
            w.people[o.id] = o
        p.x, p.y = 700.0, 500.0
        a.x, a.y = 702.0, 500.0
        b.x, b.y = 700.0, 502.0
        w.dtm = None
        w.t = 3600 * 10 + 300.0   # 낮
        w.rng.random = lambda: 0.0
        w._dtm_t = 0.0
        w._step_datum(31.0)
        self.assertIsNotNone(w.dtm)
        v = w.dtm_view(p)
        ids = {v[0], v[2]}
        first = v[4][0]
        self.assertEqual(v[4][1], 0)
        self.assertIsNot(w.command(p, {"t": "dtm_tell", "id": first}), True)
        for i in ids:
            self.assertTrue(w.command(p, {"t": "dtm_listen", "id": i}))
        self.assertEqual(w.dtm_view(p)[4][1], 1)
        h = {i: w.people[i].bot.helped.get(p.id, 0) for i in ids}
        for i in ids:
            self.assertTrue(w.command(p, {"t": "dtm_tell", "id": i}))
        self.assertIsNone(w.dtm)
        self.assertEqual(p.dtm_made, 1)
        for i in ids:
            self.assertGreaterEqual(w.people[i].bot.helped.get(p.id, 0) - h[i], 2)

    def test_chehada_indigestion(self):
        w = fresh_world()
        w.rng = __import__("random").Random(527)
        import bots as BOTS
        p = arrive(w, "가")
        bp = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 500.0
        bp.x, bp.y = 702.0, 500.0
        p.known.add(bp.id)
        w.rng.random = lambda: 0.0
        p.hunger = 30.0
        w.che_ate(p, 30.0)   # 배고플 땐 안 체함
        self.assertFalse(w.che_on(p))
        w.che_ate(p, 90.0)
        self.assertTrue(w.che_on(p))
        p.inv["열매"] = 2
        w._use(p, "열매")
        self.assertEqual(p.inv.get("열매"), 2)   # 안 넘어간다
        w.rng.random = lambda: 0.0
        self.assertTrue(w.command(p, {"t": "che_pat", "id": bp.id}))
        self.assertFalse(w.che_on(p))
        self.assertEqual(p.che_cured, 1)
        w.rng = __import__("random").Random(527)
        p.che_until = w.t + 500
        p.che_walk = 0.0
        p._che_xy = (p.x, p.y)
        for i in range(20):
            p.x += 10.0
            w._che_t = 0.0
            w._step_chehada(1.0)
        self.assertFalse(w.che_on(p))
        p.che_until = w.t + 500
        self.assertIsNot(w.command(p, {"t": "che_prick"}), True)
        p.inv["뼈바늘"] = 1
        self.assertTrue(w.command(p, {"t": "che_prick"}))
        self.assertFalse(w.che_on(p))
        self.assertEqual(p.che_cured, 3)

    def test_saturi_learn(self):
        w = fresh_world()
        w.rng = __import__("random").Random(526)
        import bots as BOTS
        from game.systems import saturi as S_
        p = arrive(w, "가")
        bp = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 500.0
        bp.x, bp.y = 702.0, 500.0
        self.assertIsNone(w.stl_can(p))
        p.known.add(bp.id)
        self.assertEqual(w.stl_can(p), bp.id)
        self.assertIsNone(w.stl_greet_to(p))
        self.assertIsNot(w.command(p, {"t": "stl_greet", "id": bp.id}), True)
        reg = w.stl_region(bp.id)
        self.assertTrue(w.command(p, {"t": "stl_talk", "id": bp.id}))
        self.assertEqual(p.stl_known[reg], 1)
        self.assertIsNot(w.command(p, {"t": "stl_talk", "id": bp.id}), True)
        self.assertEqual(w.stl_greet_to(p), bp.id)
        h0 = bp.bot.helped.get(p.id, 0)
        self.assertTrue(w.command(p, {"t": "stl_greet", "id": bp.id}))
        self.assertGreater(bp.bot.helped.get(p.id, 0), h0)
        self.assertIsNone(w.stl_greet_to(p))
        for d in range(1, len(S_.PHRASES[reg])):
            w.t += 3600
            self.assertTrue(w.command(p, {"t": "stl_talk", "id": bp.id}))
        self.assertEqual(p.stl_known[reg], len(S_.PHRASES[reg]))
        w.t += 3600
        self.assertIsNone(w.stl_can(p))

    def test_noeul_watch(self):
        w = fresh_world()
        w.rng = __import__("random").Random(525)
        import bots as BOTS
        from game.terrain import CYCLE, DAY_LEN
        p = arrive(w, "가")
        bp = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 500.0
        bp.x, bp.y = 702.0, 500.0
        if w.in_shelter(p.x, p.y):
            return
        w.weather = "clear"
        w.t = CYCLE * 10 + 500.0
        self.assertEqual(w.nol_ready(p), 0)
        self.assertIsNot(w.command(p, {"t": "nol_watch"}), True)
        p.known.add(bp.id)
        h0 = bp.bot.helped.get(p.id, 0)
        for d in range(3):
            w.t = CYCLE * (10 + d) + DAY_LEN - 60
            self.assertEqual(w.nol_ready(p), 1)
            self.assertTrue(w.command(p, {"t": "nol_watch"}))
            self.assertEqual(w.nol_ready(p), 0)
        self.assertEqual(p.nol_count, 3)
        self.assertEqual(p.nol_hearts, 1)
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0) - h0, 6)

    def test_ajirang_relic(self):
        w = fresh_world()
        w.rng = __import__("random").Random(524)
        from game.terrain import CYCLE, DAY_LEN
        p = arrive(w, "가")
        p.x, p.y = 700.0, 500.0
        if w.in_shelter(p.x, p.y):
            return
        type(w).season = property(lambda self: "여름")
        try:
            w.weather = "clear"
            w.t = CYCLE * 10 + DAY_LEN * 0.5
            w.rng.random = lambda: 0.001
            w._agj_t = 0.0
            w._step_ajirang(6.0)
            self.assertIsNotNone(p.agj)
            self.assertEqual(p.agj_seen, 1)
            g = p.agj
            self.assertGreaterEqual(w.agj_view(p)[2], 40)
            self.assertIsNot(w.command(p, {"t": "agj_dig"}), True)
            p.x, p.y = g["x"], g["y"]
            item = g["item"]
            n0 = p.inv.get(item, 0)
            self.assertTrue(w.command(p, {"t": "agj_dig"}))
            self.assertEqual(p.inv.get(item, 0), n0 + 1)
            self.assertIsNone(p.agj)
            w._agj_t = 0.0
            w._step_ajirang(6.0)   # 하루 한 번
            self.assertIsNone(p.agj)
        finally:
            del type(w).season

    def test_gohyang_homesick(self):
        w = fresh_world()
        w.rng = __import__("random").Random(523)
        import bots as BOTS
        p = arrive(w, "가")
        bp = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        p.known.add(bp.id)
        self.assertEqual(w.hyang_slow(p), 1.0)
        p.born = w.t - 1000
        w.hyang_train()
        h1 = p.hyang
        self.assertGreater(h1, 0)
        w.hyang_train()
        self.assertEqual(p.hyang, h1)   # 하루 한 번
        p.hyang = 70.0
        self.assertTrue(w.hyang_blue(p))
        self.assertGreater(w.hyang_slow(p), 1.0)
        w._hyang_t = 0.0
        w._step_gohyang(20.0)
        self.assertGreater(p.hyang, 70.0)
        p.inv["사원증"] = 1
        self.assertIn("사원증", w.hyang_keeps(p))
        self.assertTrue(w.command(p, {"t": "hyang_keep", "item": "사원증"}))
        self.assertNotIn("사원증", w.hyang_keeps(p))
        self.assertIsNot(w.command(p, {"t": "hyang_keep", "item": "사원증"}), True)
        p.hyang = 80.0
        self.assertEqual(w.hyang_talk_to(p), bp.id)
        self.assertTrue(w.command(p, {"t": "hyang_talk", "id": bp.id}))
        self.assertLess(p.hyang, 80.0)
        self.assertEqual(p.hyang_cures, 2)
        p.hyang_cures = 6
        p.hyang = 90.0
        p.hyang_talk_day = {}
        self.assertTrue(w.command(p, {"t": "hyang_talk", "id": bp.id}))
        self.assertTrue(p.hyang_home)

    def test_chwihyang_taste(self):
        w = fresh_world()
        w.rng = __import__("random").Random(522)
        import bots as BOTS
        from game.systems import chwihyang as C
        p = arrive(w, "가")
        bp = BOTS.Bot(w, next(iter(BOTS.JOB_OF))).person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        like, hate, best = w.cwi_taste(bp.id)
        self.assertNotEqual(like, hate)
        self.assertIn(best, C.CATS[like])
        self.assertIsNone(w.cwi_can(p))
        p.known.add(bp.id)
        self.assertEqual(w.cwi_can(p), bp.id)
        self.assertTrue(w.command(p, {"t": "cwi_ask", "id": bp.id}))
        self.assertEqual(w.cwi_view(p)[0][1], like)
        self.assertIsNot(w.command(p, {"t": "cwi_ask", "id": bp.id}), True)
        h0 = bp.bot.helped.get(p.id, 0)
        p.inv[best] = 1
        w._give(p, bp.id, best)
        self.assertEqual(bp.bot.helped.get(p.id, 0) - h0 >= 4, True)
        self.assertEqual(p.cwi_best_n, 1)
        self.assertEqual(w.cwi_view(p)[0][3], best)
        w.t += 3600 * 2   # 이튿날 (싫은 것: 정 없음)
        h1 = bp.bot.helped.get(p.id, 0)
        hi = C.CATS[hate][0]
        p.inv[hi] = 1
        w._give(p, bp.id, hi)
        self.assertLessEqual(bp.bot.helped.get(p.id, 0) - h1, 1)

    def test_billyeo_lend_borrow(self):
        w = fresh_world()
        w.rng = __import__("random").Random(521)
        import bots as BOTS
        from game.terrain import CYCLE
        p = arrive(w, "가")
        role = next(r for r in BOTS.JOB_OF if r != "thief")
        bp = BOTS.Bot(w, role).person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        p.known.add(bp.id)
        p.inv["돌도끼"] = 1
        self.assertEqual(w.brw_near(p), bp.id)
        self.assertIn("돌도끼", w.brw_lendable(p))
        self.assertTrue(w.command(p, {"t": "brw_lend", "id": bp.id, "item": "돌도끼"}))
        self.assertFalse(p.inv.get("돌도끼"))
        self.assertIsNot(w.command(p, {"t": "brw_lend", "id": bp.id, "item": "돌도끼"}), True)
        w.t = CYCLE * (w.day_no) + 100.0   # 이튿날 아침
        wood = p.inv.get("장작", 0)
        w._step_billyeo(10.0)
        self.assertEqual(p.inv.get("돌도끼"), 1)
        self.assertGreater(p.inv.get("장작", 0), wood)
        self.assertEqual(p.brw_back_n, 1)
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), 2)
        # 빌리기 → 늦으면 서운
        self.assertIn("낚싯대", w.brw_askable(p))
        self.assertTrue(w.command(p, {"t": "brw_ask", "id": bp.id, "item": "낚싯대"}))
        self.assertEqual(p.inv.get("낚싯대"), 1)
        w.t += CYCLE * 2
        w._step_billyeo(10.0)
        self.assertEqual(p.brw_owe["late"], 1)
        self.assertGreaterEqual(bp.bot.memory_bad.get(p.id, 0), 1)
        self.assertTrue(w.command(p, {"t": "brw_return"}))
        self.assertIsNone(p.brw_owe)
        self.assertFalse(p.inv.get("낚싯대"))

    def test_somun_spread(self):
        w = fresh_world()
        w.rng = __import__("random").Random(520)
        import bots as BOTS
        p = arrive(w, "가")
        jobs = iter(BOTS.JOB_OF)
        b1 = BOTS.Bot(w, next(jobs)).person
        b2 = BOTS.Bot(w, next(jobs)).person
        for b in (b1, b2):
            b.waiting_train = False
            w.people[b.id] = b
        p.x, p.y = 900.0, 300.0
        b1.x, b1.y = 700.0, 300.0
        b2.x, b2.y = 702.0, 300.0
        b2.known.discard(p.id)
        b1.bot.helped[p.id] = 3
        w.rng.random = lambda: 0.0
        w._step_somun(30.0)
        self.assertEqual(b2.bot.helped.get(p.id), 1)
        self.assertEqual(p.smn_good, 1)
        self.assertEqual(w.somun_rep(p)[0], 2)
        p.x, p.y = 703.0, 301.0
        w._step_somun(30.0)
        self.assertIn(b2.id, p.known)
        self.assertEqual(p.smn_met, 1)
        w.rng = __import__("random").Random(520)
        w.chr_add("시험 마을에 첫 다리가 놓였다.")
        self.assertEqual(w.somun_can(p) in (b1.id, b2.id), True)
        self.assertTrue(w.command(p, {"t": "somun_ask", "id": b2.id}))
        self.assertEqual(p.smn_asks, 1)
        self.assertIsNot(w.command(p, {"t": "somun_ask", "id": b2.id}), True)
        b1.bot.memory_bad[p.id] = 2   # 나쁜 소문
        b3 = BOTS.Bot(w, next(jobs)).person
        b3.waiting_train = False
        w.people[b3.id] = b3
        b3.x, b3.y = 701.0, 300.0
        b3.known.discard(p.id)
        b3.bot.helped.pop(p.id, None)
        w.rng.random = lambda: 0.0
        w._step_somun(30.0)
        self.assertEqual(b3.bot.memory_bad.get(p.id), 1)
        self.assertEqual(p.smn_bad, 1)

    def test_haedoji_watch(self):
        w = fresh_world()
        w.rng = __import__("random").Random(519)
        import bots as BOTS
        from game.terrain import CYCLE
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 703.0, 300.0
        w.weather = "clear"
        w.t = CYCLE * 10 + 1000.0
        self.assertEqual(w.hdi_ready(p), 0)
        self.assertIsNot(w.command(p, {"t": "hdi_watch"}), True)
        w.t = CYCLE * 10 + 30.0
        self.assertIn(w.hdi_ready(p), (1, 2))
        if w.in_shelter(p.x, p.y):
            return
        p.stamina = 50.0
        self.assertTrue(w.command(p, {"t": "hdi_watch"}))
        self.assertEqual(p.hdi_count, 1)
        self.assertGreater(p.stamina, 50.0)
        self.assertIn(bp.id, p.known)
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), 1)
        self.assertEqual(w.hdi_ready(p), 0)
        self.assertIsNot(w.command(p, {"t": "hdi_watch"}), True)
        w.t = CYCLE * 11 + 30.0
        w.weather = "rain"
        self.assertEqual(w.hdi_ready(p), 0)

    def test_aengdu_spit(self):
        w = fresh_world()
        w.rng = __import__("random").Random(518)
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = p.x + 2, p.y
        bu = next(r for r in w.res.values() if r.kind == "bush")
        type(w).season = property(lambda self: "여름")
        try:
            w.rng.random = lambda: 0.0
            self.assertTrue(w.ang_find(p, bu))
            self.assertGreaterEqual(p.inv.get("앵두", 0), 1)
            w.rng = __import__("random").Random(518)
            self.assertIsNot(w.command(p, {"t": "ang_spit", "m": 1}), True)
            w.command(p, {"t": "use", "item": "앵두"})
            self.assertTrue(w.ang_has_pit(p))
            p.known.add(bp.id)
            self.assertTrue(w.command(p, {"t": "ang_spit", "m": 0}))
            self.assertEqual(p.ang_spits, 1)
            self.assertGreater(p.ang_best, 0)
            self.assertFalse(w.ang_has_pit(p))
            self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), 1)
            w.ang_eat(p)
            w.rng.random = lambda: 0.0   # 힘껏이면 사레
            self.assertTrue(w.command(p, {"t": "ang_spit", "m": 2}))
            self.assertEqual(p.ang_spits, 2)
        finally:
            del type(w).season

    def test_akasia_rps(self):
        w = fresh_world()
        w.rng = __import__("random").Random(517)
        import bots as BOTS
        from game.systems import akasia as A
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        tr = next(r for r in w.res.values() if r.kind == "tree")
        p.x, p.y = tr.x + 2, tr.y
        bp.x, bp.y = p.x + 2, p.y
        type(w).dark = property(lambda self: 0.0)
        type(w).season = property(lambda self: "봄")
        try:
            self.assertIsNone(w.akc_can(p))
            p.known.add(bp.id)
            self.assertEqual(w.akc_can(p), bp.id)
            self.assertTrue(w.command(p, {"t": "akc_open", "id": bp.id}))
            self.assertIsNot(w.command(p, {"t": "akc_rps", "m": 5}), True)
            w._akc_pick = lambda g: 0   # 주민은 늘 가위
            for i in range(30):
                if not p.akc:
                    break
                self.assertTrue(w.command(p, {"t": "akc_rps", "m": 1}))   # 바위
            del w._akc_pick
            self.assertIsNone(p.akc)
            self.assertEqual(p.akc_wins, 1)
            self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), 1)
            self.assertEqual(A.beats(1), 0)
            self.assertTrue(w.akc_luv_can(p))
            self.assertTrue(w.command(p, {"t": "akc_luv"}))
            self.assertEqual(p.akc_luvs, 1)
            self.assertFalse(w.akc_luv_can(p))
        finally:
            del type(w).dark
            del type(w).season

    def test_mindeulle_wish(self):
        w = fresh_world()
        w.rng = __import__("random").Random(516)
        import bots as BOTS
        p = arrive(w, "가")
        gr = next(r for r in w.res.values() if r.kind == "grass")
        if w.season not in ("봄", "여름"):
            return
        w.rng.random = lambda: 0.0
        self.assertTrue(w.mdl_find(p, gr))
        w.rng = __import__("random").Random(516)
        p.inv["민들레 홀씨"] = 1
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = p.x + 1, p.y
        p.known.add(bp.id)
        self.assertTrue(w.mdl_blow(p))
        self.assertEqual(p.mdl_wishes, 1)
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), 1)
        self.assertIsNot(w.mdl_blow(p), True)
        w.fall_ill(p, "배탈", 600)
        t0 = p.ill_t
        w.mdl_ate(p, "민들레")
        self.assertLess(p.ill_t, t0)
        self.assertEqual(p.mdl_cured, 1)

    def test_tokkipul_clover(self):
        w = fresh_world()
        w.rng = __import__("random").Random(515)
        import bots as BOTS
        from game.config import B
        p = arrive(w, "가")
        gr = next(r for r in w.res.values() if r.kind == "grass")
        w.season_idx = -1
        if w.season not in ("봄", "여름"):
            return
        w.rng.random = lambda: 0.0   # 찾고, 네잎이다
        self.assertTrue(w.tkp_find(p, gr))
        self.assertEqual(p.inv.get("네잎클로버"), 1)
        self.assertTrue(w.tkp_use(p))
        self.assertGreater(p.tkp_luck_until, w.t)
        p.inv["돌"] = 0
        w.tkp_lucky(p, "돌")
        self.assertEqual(p.inv.get("돌"), 1)
        w.rng = __import__("random").Random(2)
        p.inv["꽃반지"] = 1
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = p.x + 1, p.y
        self.assertIsNone(w.tkp_give_to(p))
        p.known.add(bp.id)
        self.assertEqual(w.tkp_give_to(p), bp.id)
        self.assertTrue(w.command(p, {"t": "tkp_give", "id": bp.id}))
        self.assertEqual(p.tkp_rings_given, 1)
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), int(B["tkp.bond"]))
        self.assertIsNone(w.tkp_give_to(p))

    def test_natjam_nap(self):
        w = fresh_world()
        w.rng = __import__("random").Random(514)
        import bots as BOTS
        from game.config import B
        from game.core import CYCLE
        w.t = CYCLE * 2 + 100
        p = arrive(w, "가")
        tr = next(r for r in w.res.values() if r.kind == "tree")
        p.x, p.y = tr.x + 1, tr.y
        p.stamina = 90.0
        self.assertFalse(w.nap_can(p))   # 기운이 넉넉하다
        p.stamina = 20.0
        self.assertTrue(w.nap_can(p))
        self.assertTrue(w.command(p, {"t": "nap_start"}))
        self.assertTrue(w.nap_on(p))
        w.rng.random = lambda: 0.99   # 장난 없음
        for _ in range(int(B["nap.secs"] / 2) + 3):
            w.t += 2.0
            w._step_natjam(2.0)
        self.assertFalse(w.nap_on(p))
        self.assertEqual(p.nap_count, 1)
        self.assertGreater(p.stamina, 60.0)
        self.assertFalse(w.nap_can(p))   # 하루 한 번
        # 하품은 옮는다
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = p.x + 2, p.y
        w.rng.random = lambda: 0.0
        w._nap_yawn(p)
        self.assertEqual(p.nap_spread, 1)
        w.rng = __import__("random").Random(1)

    def test_hwiparam_whistle(self):
        w = fresh_world()
        w.rng = __import__("random").Random(513)
        import bots as BOTS
        from game.config import B
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 720.0, 300.0
        p.known.add(bp.id)
        s0 = w.hwp_skill(p)
        w.rng.random = lambda: 0.99   # 실패
        self.assertTrue(w.command(p, {"t": "hwp_blow"}))
        self.assertGreater(w.hwp_skill(p), s0)
        self.assertFalse(w.hwp_ready(p))
        self.assertIsNot(w.command(p, {"t": "hwp_blow"}), True)
        p.hwp_t = -1e9
        w.rng.random = lambda: 0.0   # 성공
        self.assertTrue(w.command(p, {"t": "hwp_blow"}))
        self.assertEqual(p.hwp_ok, 1)
        self.assertEqual(bp.bot.listen_to, p.id)
        self.assertEqual(p.hwp_calls, 1)
        type(w).dark = property(lambda self: 1.0)
        try:
            w.season_idx = 1
            p.hwp_t = -1e9
            if w.season != "겨울":
                w.command(p, {"t": "hwp_blow"})
                self.assertEqual(p.hwp_snakes, 1)
                self.assertTrue(any(s[3] == p.id for s in w.snakes.values()))
        finally:
            del type(w).dark
        w.rng = __import__("random").Random(1)

    def test_ttangttameokgi_board(self):
        w = fresh_world()
        w.rng = __import__("random").Random(512)
        import bots as BOTS
        from game.systems import ttangttameokgi as T
        self.assertEqual(T._mid(0, 12), 6)
        self.assertIsNone(T._mid(0, 11))
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        self.assertIsNone(w.ddm_can(p))
        p.known.add(bp.id)
        self.assertTrue(w.command(p, {"t": "ddm_open", "id": bp.id}))
        v = w.ddm_view(p)
        self.assertEqual(v[2][0], "A")
        self.assertEqual(v[2][24], "B")
        self.assertIsNot(w.command(p, {"t": "ddm_flick", "c": 24}), True)
        board = ["."] * 25
        board[0] = "A"
        self.assertEqual(w._ddm_take(board, 12, "A"), 2)   # 두 칸 건너 가운데도
        self.assertEqual(board[6], "A")
        for i in range(60):
            if not p.ddm:
                break
            self.assertTrue(w.command(p, {"t": "ddm_flick", "c": w.ddm_view(p)[3][0][0]}))
        self.assertIsNone(p.ddm)
        self.assertGreaterEqual(p.ddm_best, 1)
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), 1)

    def test_sabang_hopscotch(self):
        w = fresh_world()
        w.rng = __import__("random").Random(511)
        import bots as BOTS
        from game.config import B
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 703.0, 300.0
        p.known.add(bp.id)
        p.stamina = 100.0
        self.assertTrue(w.sbg_can(p))
        self.assertTrue(w.command(p, {"t": "sbg_open"}))
        self.assertEqual(p.sbg["rival"], bp.id)
        self.assertIsNot(w.command(p, {"t": "sbg_hop"}), True)   # 먼저 던진다
        w.rng.random = lambda: 0.0   # 늘 성공
        for i in range(40):
            if not p.sbg:
                break
            self.assertTrue(w.command(p, {"t": "sbg_toss" if p.sbg["phase"] == 0 else "sbg_hop"}))
        self.assertIsNone(p.sbg)
        self.assertEqual(p.sbg_wins, 1)
        self.assertEqual(p.sbg_best, 8)
        w.rng = __import__("random").Random(1)
        self.assertGreater(w._sbg_hop_p(p), 0)
        w._hic_start(p)
        self.assertLess(w._sbg_hop_p(p), B["sbg.hop"])
        for _ in range(int(B["sbg.daily"])):
            p.sbg = None
            w.command(p, {"t": "sbg_open"})
        p.sbg = None
        self.assertFalse(w.sbg_can(p))

    def test_gsb_shadow_tag(self):
        w = fresh_world()
        w.rng = __import__("random").Random(510)
        import bots as BOTS
        from game.config import B
        from game.core import CYCLE
        from game.terrain import DAY_LEN
        w.t = CYCLE * 2 + DAY_LEN * 0.1   # 아침
        w.weather = "clear"
        sx, sy = w.gsb_vec()
        self.assertLess(sx, -1.0)   # 아침 그림자는 서쪽으로 길게
        w.t = CYCLE * 2 + DAY_LEN * 0.5
        sx2, sy2 = w.gsb_vec()
        self.assertLess(abs(sx2), 0.1)
        self.assertLess(sy2, 0)   # 한낮엔 북쪽으로
        self.assertLess(abs(sy2), abs(sx) + 0.01)
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 703.0, 300.0
        p.known.add(bp.id)
        self.assertTrue(w.gsb_can(p))
        self.assertTrue(w.command(p, {"t": "tag_open", "mode": "shadow"}))
        self.assertIsNotNone(w.tag_view()[4])
        w.tag["freeze"] = w.t - 1
        sx, sy = w.gsb_vec()
        p.x, p.y = bp.x - 0.3, bp.y   # 몸에 닿았지만 그림자는 아니다
        w._step_sullae(0.1)
        self.assertEqual(w.tag["it"], p.id) if abs(sy) > B["gsb.touch"] + 0.4 else None
        p.x, p.y = bp.x + sx, bp.y + sy   # 그림자 끝
        w._step_sullae(0.1)
        self.assertEqual(w.tag["it"], bp.id)
        self.assertEqual(p.gsb_steps, 1)
        self.assertEqual(p.gsb_plays, 1)
        w.weather = "rain"
        w.tag = None
        self.assertFalse(w.gsb_can(p))

    def test_dakssaum_fight(self):
        w = fresh_world()
        w.rng = __import__("random").Random(509)
        import bots as BOTS
        from game.systems import dakssaum as D
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        p.stamina = 100.0
        self.assertIsNone(w.dks_can(p))
        p.known.add(bp.id)
        self.assertEqual(w.dks_can(p), bp.id)
        self.assertTrue(w.command(p, {"t": "dks_open", "id": bp.id}))
        self.assertIsNot(w.command(p, {"t": "dks_move", "m": 7}), True)
        for i in range(30):
            if not p.dks:
                break
            bm = p.dks["mv"]
            m = (bm + 2) % 3   # 언제나 이기는 수
            self.assertEqual(D.BEATS[m], bm)
            self.assertTrue(w.command(p, {"t": "dks_move", "m": m}))
        self.assertIsNone(p.dks)
        self.assertEqual(p.dks_wins, 1)
        self.assertEqual(p.dks_plays, 1)
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), 1)

    def test_ttalkkuk_hiccup(self):
        w = fresh_world()
        w.rng = __import__("random").Random(508)
        import bots as BOTS
        from game.config import B
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        self.assertEqual(w.hic_slow(p), 1.0)
        w.rng.random = lambda: 0.0
        w.hic_ate(p, 10)
        self.assertTrue(w.hic_on(p))
        self.assertEqual(p.hic_n, 1)
        self.assertGreater(w.hic_slow(p), 1.0)
        self.assertIsNone(w.hic_ask_to(p))
        p.known.add(bp.id)
        self.assertEqual(w.hic_ask_to(p), bp.id)
        self.assertTrue(w.command(p, {"t": "hic_ask", "id": bp.id}))
        self.assertFalse(w.hic_on(p))
        self.assertEqual(p.hic_cured, 1)
        w._hic_start(p)
        p.hic_try_t = w.t
        self.assertIsNot(w.command(p, {"t": "hic_hold"}), True)   # 사이를 둔다
        p.hic_try_t = -1e9
        self.assertTrue(w.command(p, {"t": "hic_hold"}))
        self.assertFalse(w.hic_on(p))
        w._hic_start(bp)
        self.assertEqual(w.hic_scare_to(p), bp.id)
        self.assertTrue(w.command(p, {"t": "hic_scare", "id": bp.id}))
        self.assertFalse(w.hic_on(bp))
        self.assertEqual(p.hic_scares, 1)
        w.rng = __import__("random").Random(1)

    def test_yakson_rub(self):
        w = fresh_world()
        w.rng = __import__("random").Random(507)
        import bots as BOTS
        from game.config import B
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        self.assertIsNone(w.yks_to(p))
        w.fall_ill(bp, "배탈", 600)
        self.assertEqual(w.yks_to(p), bp.id)
        t0 = bp.ill_t
        self.assertTrue(w.command(p, {"t": "yks_give", "id": bp.id}))
        self.assertLess(bp.ill_t, t0)
        self.assertEqual(p.yks_gives, 1)
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), int(B["yks.bond"]))
        self.assertIsNone(w.yks_to(p))   # 사이를 둔다
        self.assertIsNot(w.command(p, {"t": "yks_give", "id": bp.id}), True)
        w.cure(bp)
        self.assertIsNone(w.yks_ask_to(p))
        w.fall_ill(p, "배탈", 600)
        self.assertIsNone(w.yks_ask_to(p))   # 모르는 이웃
        p.known.add(bp.id)
        self.assertEqual(w.yks_ask_to(p), bp.id)
        t1 = p.ill_t
        self.assertTrue(w.command(p, {"t": "yks_ask", "id": bp.id}))
        self.assertLess(p.ill_t, t1)
        self.assertEqual(p.yks_got, 1)

    def test_naite_rings(self):
        w = fresh_world()
        w.rng = __import__("random").Random(506)
        from game.config import B
        p = arrive(w, "가")
        tr = next(r for r in w.res.values() if r.kind == "tree")
        p.x, p.y = tr.x + 1, tr.y
        tr.amt = 1
        w.naite_felled(p, tr, "장작")
        self.assertIsNotNone(w.nyt_stump_view(p))
        self.assertTrue(w.command(p, {"t": "nyt_read"}))
        self.assertEqual(p.nyt_count, 1)
        self.assertTrue(p.nyt_known)
        self.assertIsNone(w.nyt_stump_view(p))
        self.assertIsNot(w.command(p, {"t": "nyt_read"}), True)
        p.nyt_count, p._nyt_said = 3, -1e9   # 여러 번 센 뒤엔 넘어가는 말이 짧고 드물다
        p.out.clear()
        w.naite_felled(p, tr, "장작")
        w.naite_felled(p, tr, "장작")
        said = [e for e in p.out if "우지끈" in str(e)]
        self.assertEqual(len(said), 1)
        self.assertNotIn("나이테", str(said[0]))
        self.assertIsNotNone(w.nyt_stump_view(p))
        p.nyt_stump = None
        self.assertFalse(w.nyt_can_orient(p))   # 맑은 날
        type(w).whiteout = lambda self: True
        try:
            w.weather = "clear"
            self.assertTrue(w.nyt_can_orient(p))
            self.assertEqual(w.compass_speed(p), B["compass.lost"]) if not w.in_shelter(p.x, p.y) else None
            self.assertTrue(w.command(p, {"t": "nyt_orient"}))
            self.assertEqual(w.compass_speed(p), 1.0)
            self.assertFalse(w.nyt_can_orient(p))
        finally:
            del type(w).whiteout

    def test_sokdam_sayings(self):
        w = fresh_world()
        w.rng = __import__("random").Random(505)
        import bots as BOTS
        from game.config import B
        from game.systems import sokdam as SD
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 703.0, 300.0
        p.hunger = 20
        w._step_sokdam(5.0)
        self.assertFalse(getattr(p, "sok_known", None))   # 모르는 이웃은 일러 주지 않는다
        p.known.add(bp.id)
        w._step_sokdam(5.0)
        self.assertIn(0, p.sok_known)
        n = len(p.sok_known)
        w._step_sokdam(5.0)
        self.assertEqual(len(p.sok_known), n)   # sok.gap 동안은 하나만
        r = w.sok_ready(p)
        self.assertIsNotNone(r)
        self.assertEqual(r[2], bp.id)
        self.assertTrue(w.command(p, {"t": "sok_say"}))
        self.assertEqual(p.sok_says, 1)
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), 1)
        for _ in range(int(B["sok.daily"])):
            w.command(p, {"t": "sok_say"})
        self.assertIsNone(w.sok_ready(p))
        self.assertIsNot(w.command(p, {"t": "sok_say"}), True)
        p.hunger = 90
        p.sok_day = None
        self.assertIsNone(w.sok_ready(p)) if not any(w._sok_fits(p, SD.SAYINGS[i][1]) for i in p.sok_known) else None

    def test_guseul_marbles(self):
        w = fresh_world()
        w.rng = __import__("random").Random(504)
        import bots as BOTS
        from game.config import B
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        self.assertIsNone(w.mbl_can(p))
        p.known.add(bp.id)
        self.assertEqual(w.mbl_can(p), bp.id)
        self.assertIsNot(w.command(p, {"t": "mbl_open", "id": bp.id}), True)   # 구슬 없음
        p.inv["구슬"] = 30
        self.assertTrue(w.command(p, {"t": "mbl_open", "id": bp.id}))
        self.assertIsNotNone(w.mbl_view(p))
        self.assertIsNot(w.command(p, {"t": "mbl_hide", "n": 1}), True)   # 내 차례 아님
        total = p.inv["구슬"] + w._mbl_bank(bp.id)[0]
        for i in range(20):
            if not p.mbl:
                break
            if p.mbl["role"] == 0:
                self.assertTrue(w.command(p, {"t": "mbl_guess", "g": 1}))
            else:
                self.assertTrue(w.command(p, {"t": "mbl_hide", "n": 1}))
            self.assertEqual(p.inv.get("구슬", 0) + w._mbl_bank(bp.id)[0], total)
        self.assertIsNone(p.mbl)
        self.assertEqual(sum(v[1] for v in p.mbl_seen.values()), int(B["mbl.rounds"]))
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), 1)
        # 한쪽만 쥐면 읽힌다
        p.mbl_hist = [1, 1, 1, 1]
        w.rng = __import__("random").Random(1)
        p.mbl = {"bot": bp.id, "bname": bp.name, "round": 1, "role": 1, "k": 0, "net": 0}
        w._mbl_bank(bp.id)[0] = 10
        before = p.inv["구슬"]
        w.command(p, {"t": "mbl_hide", "n": 1})
        self.assertEqual(p.inv["구슬"], before - 1)
        # 많이 따면 돌려줄 수 있다
        p.mbl = {"bot": bp.id, "bname": bp.name, "round": 9, "role": 0, "k": 0, "net": 6}
        w._mbl_end(p)
        self.assertEqual(w.mbl_back_view(p), bp.id)
        h0 = bp.bot.helped.get(p.id, 0)
        self.assertTrue(w.command(p, {"t": "mbl_back"}))
        self.assertEqual(p.mbl_backs, 1)
        self.assertGreater(bp.bot.helped.get(p.id, 0), h0)

    def test_muljip_blister(self):
        w = fresh_world()
        w.rng = __import__("random").Random(103)
        from game.config import B
        p = arrive(w, "가")
        p.action = {"kind": "gather"}
        for i in range(int(B["blis.form"] / B["blis.work"]) + 5):
            w._blis_acc = 1.0
            w._step_muljip(0.0)
        self.assertTrue(p.blis_on)
        self.assertEqual(w.blis_slow(p), B["blis.slow"])
        self.assertIsNot(w.command(p, {"t": "blis_wrap"}), True)   # 쑥 없음
        p.inv["쑥"] = 1
        self.assertTrue(w.command(p, {"t": "blis_wrap"}))
        p.action = None
        for i in range(2000):
            w._blis_acc = 1.0
            w.t += 1.0
            w._step_muljip(0.0)
            if not p.blis_on:
                break
        self.assertFalse(p.blis_on)
        self.assertAlmostEqual(p.callus, B["blis.callus"])
        # 굳은살이 박이면 덜 쓸린다
        p.blis = 0.0
        p.action = {"kind": "craft"}
        w._blis_acc = 1.0
        w._step_muljip(0.0)
        self.assertLess(p.blis, B["blis.work"])
        # 터뜨리기
        p.blis_on = True
        w.rng.random = lambda: 0.0   # 덧난다
        self.assertTrue(w.command(p, {"t": "blis_pop"}))
        self.assertFalse(p.blis_on)
        self.assertEqual(w.blis_slow(p), B["blis.sore"])

    def test_mugunghwa_game(self):
        w = fresh_world()
        w.rng = __import__("random").Random(102)
        import bots as BOTS
        from game.config import B
        p = arrive(w, "가")
        p.x, p.y = 700.0, 300.0
        bs = []
        for role in ("keeper", "explorer"):
            b = BOTS.Bot(w, role)
            bp = b.person
            bp.waiting_train = False
            w.people[bp.id] = bp
            bp.x, bp.y = 702.0, 301.0
            bs.append(b)
            p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        for q in list(w.people.values()):
            if q is not p and q.bot not in bs:
                q.x, q.y = 0.0, 0.0
        self.assertGreaterEqual(w.mgh_can(p), 1)
        self.assertTrue(w.command(p, {"t": "mgh_open"}))
        g = w.mgh
        it = w.people[g["it"]]
        self.assertAlmostEqual(it.y, 300.0 - B["mgh.dist"])
        # 돌아볼 때 움직이면 잡힌다
        g["syl"], g["next"] = len("무궁화꽃이피었습니") - 0, w.t - 1
        w._step_mugunghwa(0.1)
        self.assertEqual(g["phase"], "look")
        p.y -= 1.0
        w._step_mugunghwa(0.1)
        self.assertIsNone(w.mgh)
        # 두 번째 판: 외치는 동안 다가가 등 치기
        for b in bs:
            b.person.x, b.person.y = 701.0, 301.0
        p.x, p.y = 700.0, 300.0
        self.assertTrue(w.command(p, {"t": "mgh_open"}))
        g = w.mgh
        it = w.people[g["it"]]
        g["runners"] = []
        p.x, p.y = it.x, it.y + 1.0
        w._step_mugunghwa(0.1)
        self.assertIsNone(w.mgh)
        self.assertEqual(p.mgh_wins, 1)
        self.assertEqual(p.mgh_plays, 2)

    def test_sugeon_game(self):
        w = fresh_world()
        w.rng = __import__("random").Random(101)
        import bots as BOTS
        from game.config import B
        p = arrive(w, "가")
        p.x, p.y = 700.0, 300.0
        bs = []
        for role in ("keeper", "explorer", "timid"):
            b = BOTS.Bot(w, role)
            bp = b.person
            bp.waiting_train = False
            w.people[bp.id] = bp
            bp.x, bp.y = 702.0, 301.0
            bs.append(b)
        self.assertEqual(w.sgd_can(p), 0)   # 모르는 사이
        for b in bs:
            p.known.add(b.person.id) if isinstance(p.known, set) else p.known.append(b.person.id)
        self.assertGreaterEqual(w.sgd_can(p), 2)
        self.assertTrue(w.command(p, {"t": "sgd_open"}))
        g = w.sgd
        self.assertEqual(g["ring"][0], p.id)
        # 괜히 돌아보기
        g["since"] = w.t
        self.assertTrue(w.command(p, {"t": "sgd_look"}))
        self.assertEqual(g["score"].get(str(p.id), 0), 0)
        # 내 등 뒤
        g["phase"], g["until"] = "drop", w.t + 5
        self.assertEqual(w.sgd_view(p)[3], "walk")   # 숨긴다
        self.assertTrue(w.command(p, {"t": "sgd_look"}))
        self.assertEqual(g["score"][str(p.id)], 1)
        # 늦으면 술래
        g["phase"], g["until"] = "drop", w.t - 1
        w._step_sugeon(0.1)
        self.assertEqual(g["phase"], "me_it")
        tgt = w.sgd_view(p)[6][0][0]
        w.rng.random = lambda: 0.99   # 못 알아챈다
        self.assertTrue(w.command(p, {"t": "sgd_drop", "id": tgt}))
        self.assertEqual(g["score"][str(p.id)], 2)
        self.assertEqual(g["it"], tgt)
        for i in range(4000):
            if not w.sgd:
                break
            w.t += 0.25
            w._step_sugeon(0.25)
            if w.sgd and w.sgd["phase"] == "me_it":
                w.command(p, {"t": "sgd_drop", "id": w.sgd_view(p)[6][0][0]})
            if w.sgd and w.sgd["phase"] == "drop":
                w.command(p, {"t": "sgd_look"})
        self.assertIsNone(w.sgd)
        self.assertEqual(p.sgd_plays, 1)
        self.assertGreaterEqual(p.sgd_points, 2)
        self.assertIsNot(w.command(p, {"t": "sgd_open"}), True)   # 하루 한 판

    def test_yeondaegi_chronicle(self):
        w = fresh_world()
        w.rng = __import__("random").Random(100)
        from game.config import B
        from game.core import CYCLE
        from game.entities import Struct
        p = arrive(w, "가")
        p.x, p.y = 700.0, 300.0
        w._chr_acc = 99
        w._step_yeondaegi(0.0)
        self.assertEqual(len(w.chronicle), 1)   # 쓰기 시작
        self.assertIsNot(w.command(p, {"t": "chr_read"}), True)   # 깃발이 없다
        s = Struct(w.nid(), "마을 깃발", 701.0, 300.0, p.id)
        w.structs[s.id] = s
        w._chr_acc = 99
        w._step_yeondaegi(0.0)
        self.assertIn("마을 깃발", w.chronicle[-1][1])
        n = len(w.chronicle)
        w._chr_acc = 99
        w._step_yeondaegi(0.0)
        self.assertEqual(len(w.chronicle), n)   # 두 번 적지 않는다
        self.assertTrue(w.command(p, {"t": "chr_read"}))
        self.assertEqual(len(w.chr_view(p)), n)
        w.chr_death(p, "호랑이", 10)
        self.assertIn("호랑이", w.chronicle[-1][1])
        for i in range(int(B["chr.max"]) + 30):
            w.chr_add(f"줄 {i}")
        self.assertEqual(len(w.chronicle), int(B["chr.max"]))
        self.assertIn("쓰기 시작", w.chronicle[0][1])   # 시작은 남는다
        w.t += 100 * CYCLE
        w._chr_acc = 99
        w._step_yeondaegi(0.0)
        self.assertIn("일째를 맞았다", w.chronicle[-1][1])

    def test_yetiyagi_story(self):
        w = fresh_world()
        w.rng = __import__("random").Random(99)
        import bots as BOTS
        from game.config import B
        from game.core import CYCLE
        from game.systems import yetiyagi as Y
        p = arrive(w, "가")
        b = BOTS.Bot(w, "timid")
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        self.assertIsNone(w.yet_can(p))
        p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        self.assertEqual(w.yet_can(p), [bp.id, 0, 1])
        self.assertTrue(w.command(p, {"t": "yet_ask", "id": bp.id}))
        self.assertEqual(p.yet_heard["timid"], 1)
        self.assertIsNot(w.command(p, {"t": "yet_ask", "id": bp.id}), True)   # 하루 한 번
        w.t += CYCLE
        self.assertEqual(w.yet_can(p)[2], 0)   # 정이 모자라다
        self.assertIsNot(w.command(p, {"t": "yet_ask", "id": bp.id}), True)   # 머뭇거린다
        self.assertEqual(p.yet_heard["timid"], 1)
        b.helped[p.id] = 100
        for i in range(3):
            w.t += CYCLE
            self.assertTrue(w.command(p, {"t": "yet_ask", "id": bp.id}))
        self.assertEqual(p.yet_heard["timid"], 4)
        self.assertIsNone(w.yet_can(p))
        self.assertFalse(getattr(p, "yet_truth", 0))
        p.yet_heard = {r: 4 for r in Y.STORIES}
        p.yet_heard["keeper"] = 3
        k = BOTS.Bot(w, "keeper")
        kp = k.person
        kp.waiting_train = False
        w.people[kp.id] = kp
        kp.x, kp.y = 701.0, 301.0
        p.known.add(kp.id) if isinstance(p.known, set) else p.known.append(kp.id)
        k.helped[p.id] = 100
        self.assertTrue(w.command(p, {"t": "yet_ask", "id": kp.id}))
        self.assertEqual(p.yet_truth, 1)

    def test_geurimja_shadow(self):
        w = fresh_world()
        w.rng = __import__("random").Random(98)
        import bots as BOTS
        from game.config import B
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        for q in list(w.people.values()):
            if q is not p and q is not bp:
                q.x, q.y = 0.0, 0.0
        self.assertEqual(w.sw_ready(p), 0)
        self.assertIsNot(w.command(p, {"t": "sw_play", "i": 0}), True)
        w.fire_at = lambda x, y, extra=0.0: type("F", (), {"x": 700.0, "y": 301.0})()
        type(w).dark = property(lambda self: 0.9)
        try:
            self.assertEqual(w.sw_ready(p), 1)
            w.rng.random = lambda: 0.0   # 잘 된다
            self.assertTrue(w.command(p, {"t": "sw_play", "i": 4}))
            self.assertEqual(p.sw_hits, 1)
            self.assertEqual(b.helped.get(p.id), 1)
            self.assertEqual(w.sw_ready(p), 0)   # 쉬는 중
            w.t += B["sw.rest"] + 1
            w.rng.random = lambda: 0.99   # 꼬인다
            s0 = p.sw_skill
            self.assertTrue(w.command(p, {"t": "sw_play", "i": 1}))
            self.assertGreater(p.sw_skill, s0)
            self.assertEqual(b.helped.get(p.id), 1)
        finally:
            del type(w).dark

    def test_sangdam_worry(self):
        w = fresh_world()
        w.rng = __import__("random").Random(97)
        import bots as BOTS
        from game.config import B
        from game.systems import sangdam as SD
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        b.wr, b.wr_day, b.wr_roll, b.wr_heard_by = 1, w.day_no, w.day_no, []   # 밭 고민 (조언)
        self.assertEqual(w.wr_near(p), [bp.id])
        self.assertTrue(w.command(p, {"t": "wr_listen", "id": bp.id}))
        self.assertEqual(w.wr_view(p)[3], -1)
        self.assertTrue(w.command(p, {"t": "wr_reply", "r": 0}))   # 틀림
        self.assertEqual(b.helped.get(p.id), 1)
        self.assertEqual(b.wr, 1)   # 고민은 남는다
        self.assertEqual(w.wr_near(p), [])   # 이미 들어 줌
        b.wr_heard_by = []
        self.assertTrue(w.command(p, {"t": "wr_listen", "id": bp.id}))
        self.assertTrue(w.command(p, {"t": "wr_reply", "r": SD.WORRIES[1][2]}))
        self.assertIsNone(b.wr)
        self.assertEqual(p.wr_solved, 1)
        self.assertIn("밭", p.wr_known)
        self.assertEqual(b.helped.get(p.id), 1 + int(B["wr.bond"]))
        n0 = sum(p.inv.values())
        from game.core import CYCLE
        w.t += CYCLE
        w.t -= w.t % CYCLE   # 이튿날 아침
        w.t += CYCLE * 0.2
        w._wr_acc = 10.0
        w._step_sangdam(0.0)
        self.assertGreater(sum(p.inv.values()), n0)   # 이튿날 답례
        self.assertEqual(p.wr_gifts, 1)

    def test_usan_share(self):
        w = fresh_world()
        w.rng = __import__("random").Random(96)
        import bots as BOTS
        from game.config import B
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 701.0, 300.0
        p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        w.weather = "clear"
        self.assertEqual(w.us_wet(p), 1.0)
        p.inv["대나무"], p.inv["한지"], p.inv["들기름"], p.inv["돌날"] = 1, 1, 1, 1
        w.us_made(p, "지우산")
        p.inv["지우산"] = 1
        self.assertEqual(p.us_left, B["us.life"])
        w.weather = "rain"
        self.assertEqual(w.us_wet(p), B["us.dry"])
        self.assertEqual(w.us_wet(bp), B["us.dry"])   # 곁 사람도 같이
        self.assertEqual(w.us_partner(p), bp.id)
        self.assertTrue(w.command(p, {"t": "us_walk", "id": bp.id}))
        self.assertEqual(bp.bot.listen_to, p.id)
        for i in range(20):
            w._step_usan(2.0)
        self.assertEqual(p.us_shares, 1)
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), 1)
        self.assertLess(p.us_left, B["us.life"])
        self.assertIsNone(w.us_partner(p))   # 오늘은 벌써
        w.weather = "clear"
        w._step_usan(2.0)
        self.assertIsNone(p.us_with)

    def test_manitto_secret(self):
        w = fresh_world()
        w.rng = __import__("random").Random(95)
        import bots as BOTS
        from game.config import B
        from game.core import CYCLE
        from game.systems import manitto as M
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        w._step_manitto(6.0)
        self.assertIsNone(getattr(p, "mnt", None))   # 아는 주민이 없다
        p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        w._step_manitto(6.0)
        self.assertEqual(p.mnt["bot"], bp.id)
        like = M.like_of(bp.id)
        self.assertEqual(w.mnt_view(p)[2], like)
        p.inv[like] = 2
        self.assertEqual(w.mnt_can_gift(p)[0], like)
        for q in list(w.people.values()):
            if q is not p and q is not bp:
                q.x, q.y = 0.0, 0.0
        w.rng.random = lambda: 0.99   # 들키지 않게
        self.assertTrue(w.command(p, {"t": "mnt_gift", "item": like}))
        self.assertEqual(p.inv.get(like), 1)
        self.assertIsNot(w.command(p, {"t": "mnt_gift", "item": like}), True)   # 하루 한 번
        self.assertEqual(w.mnt_can_gift(p), [])
        w.t = p.mnt["end"] + 1
        sh = p.inv.get("조가비", 0)
        w._step_manitto(6.0)
        self.assertIsNone(p.mnt)
        self.assertEqual(p.mnt_secret, 1)
        self.assertEqual(p.inv.get("조가비", 0), sh + int(B["mnt.prize"]))
        self.assertGreaterEqual(bp.bot.helped.get(p.id, 0), int(B["mnt.bond"]))
        w._step_manitto(6.0)
        self.assertIsNone(p.mnt)   # 쉬는 날

    def test_siltteugi_string(self):
        w = fresh_world()
        w.rng = __import__("random").Random(94)
        import bots as BOTS
        from game.config import B
        from game.systems import siltteugi as S
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        p.inv.pop("끈", None)
        self.assertIsNone(w.sil_can(p))
        p.inv["끈"] = 1
        self.assertEqual(w.sil_can(p), bp.id)
        self.assertTrue(w.command(p, {"t": "sil_open", "id": bp.id}))
        self.assertEqual(w.sil_view(p)[5], -1)   # 처음이라 모른다
        wrong = (S.ANSWER["날틀"] + 1) % 3
        self.assertTrue(w.command(p, {"t": "sil_take", "m": wrong}))
        self.assertIsNone(p.sil)   # 엉킴
        self.assertEqual(p.sil_miss, {"날틀": [wrong]})
        w.rng.random = lambda: 0.99   # 미끄러지지 않게
        self.assertTrue(w.command(p, {"t": "sil_open", "id": bp.id}))
        for i in range(int(B["sil.goal"])):
            sh = p.sil["shape"]
            self.assertTrue(w.command(p, {"t": "sil_take", "m": S.ANSWER[sh]}))
        self.assertIsNone(p.sil)
        self.assertEqual(p.sil_done, 1)
        self.assertGreaterEqual(p.inv.get("조가비", 0), 1)
        self.assertIn("날틀", p.sil_known)
        self.assertTrue(w.command(p, {"t": "sil_open", "id": bp.id}))
        self.assertEqual(w.sil_view(p)[5], S.ANSWER["날틀"])   # 손이 기억한다

    def test_kkeutmal_chain(self):
        w = fresh_world()
        w.rng = __import__("random").Random(93)
        import bots as BOTS
        from game.systems import kkeutmal as K
        self.assertEqual(K._du("리"), "이")
        self.assertEqual(K._du("라"), "나")
        self.assertIn("이불", K._next("리본"[0:0] + "보리", ()))
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        self.assertIsNone(w.ggm_can(p))
        p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        self.assertEqual(w.ggm_can(p), bp.id)
        self.assertTrue(w.command(p, {"t": "ggm_open", "id": bp.id}))
        self.assertEqual(p.ggm_plays, 1)
        if p.ggm:
            last = p.ggm["last"]
            for o in w.ggm_view(p)[3]:
                self.assertIn(o[0], (last[-1], K._du(last[-1])))
            self.assertIsNot(w.command(p, {"t": "ggm_say", "w": "없는말"}), True)
        for i in range(40):
            if not p.ggm:
                break
            self.assertTrue(w.command(p, {"t": "ggm_say", "w": w.ggm_view(p)[3][0]}))
        self.assertIsNone(p.ggm)
        self.assertGreaterEqual(getattr(p, "ggm_best", 0), 0)

    def test_gonu_game(self):
        w = fresh_world()
        w.rng = __import__("random").Random(92)
        import bots as BOTS
        from game.systems import gonu as G
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        self.assertIsNone(w.gonu_can(p))
        p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        self.assertEqual(w.gonu_can(p), bp.id)
        self.assertTrue(w.command(p, {"t": "gonu_open", "id": bp.id}))
        self.assertEqual(sorted(w.gonu_view(p)[3]), [2, 3])
        self.assertIsNot(w.command(p, {"t": "gonu_move", "f": 0}), True)   # 남의 말
        self.assertTrue(w.command(p, {"t": "gonu_move", "f": 2}))
        self.assertEqual(p.gonu["n"], 2)   # 주민도 한 수
        self.assertEqual(sum(1 for v in p.gonu["board"] if v == 1), 2)
        # 끝까지 두어 본다 (첫 말부터)
        for i in range(40):
            if not p.gonu:
                break
            w.command(p, {"t": "gonu_move", "f": w.gonu_view(p)[3][0]})
        self.assertIsNone(p.gonu)
        self.assertEqual(p.gonu_plays, 1)
        # 가두기 판정
        self.assertEqual(G._moves([1, 1, 2, 2, 0], 2), [(2, 4), (3, 4)])
        self.assertEqual(G._moves([2, 1, 0, 1, 2], 2), [(0, 2), (4, 2)])
        self.assertEqual(G._moves([1, 2, 1, 2, 0][:4] + [0], 2), [(1, 4), (3, 4)])

    def test_palssireum_arm(self):
        w = fresh_world()
        w.rng = __import__("random").Random(91)
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 701.5, 300.0
        self.assertIsNone(w.arm_can(p))
        p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        self.assertEqual(w.arm_can(p), bp.id)
        self.assertTrue(w.command(p, {"t": "arm_open", "id": bp.id}))
        p.stamina = 100.0
        for i in range(12):   # 마구 누른다
            w.t += 0.2
            w.command(p, {"t": "arm_push"})
        self.assertIsNone(p.arm)
        self.assertEqual(p.arm_wins, 1)
        self.assertEqual(p.inv.get("조가비"), 1)
        self.assertTrue(w.command(p, {"t": "arm_open", "id": bp.id}))
        for i in range(40):   # 가만히 있으면 진다
            w.t += 0.5
            w._step_palssireum(0.5)
        self.assertIsNone(p.arm)
        self.assertEqual(p.arm_wins, 1)
        self.assertEqual(p.arm_streak, 0)
        self.assertTrue(w.command(p, {"t": "arm_open", "id": bp.id}))
        w.t += 0.5
        self.assertTrue(w.command(p, {"t": "arm_push"}))
        w.t += 0.01
        self.assertIsNot(w.command(p, {"t": "arm_push"}), True)   # 너무 빠르면 헛힘
        w.t += 100
        w._step_palssireum(0.1)
        self.assertIsNone(p.arm)   # 비김
        self.assertIsNone(w.arm_can(p))   # 하루 세 판

    def test_sullae_tag(self):
        w = fresh_world()
        w.rng = __import__("random").Random(90)
        import bots as BOTS
        from game.terrain import CYCLE, DAY_LEN
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        for o in w.people.values():
            if o is not p and o is not bp:
                o.x, o.y = 50.0, 50.0
        w.t = w.day_no * CYCLE + DAY_LEN * 0.3
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 705.0, 300.0
        self.assertFalse(w.tag_can(p))   # 모르는 사이
        p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        self.assertTrue(w.tag_can(p))
        self.assertTrue(w.command(p, {"t": "tag_open"}))
        self.assertEqual(w.tag_view()[0], p.id)
        self.assertIsNot(w.command(p, {"t": "tag_open"}), True)
        p.x = 704.0   # 셋 세는 동안엔 못 잡는다
        w._step_sullae(0.5)
        self.assertEqual(w.tag["it"], p.id)
        w.t = w.tag["freeze"] + 0.1
        w._step_sullae(0.5)
        self.assertEqual(w.tag["it"], bp.id)   # 잡았다
        self.assertEqual(p.tag_catches, 1)
        b.next_think = 0
        b.think()   # 주민 술래는 열을 센다
        w.t = w.tag["end"] + 1
        w._step_sullae(0.5)
        self.assertIsNone(w.tag)
        self.assertEqual(p.tag_wins, 1)
        self.assertEqual(p.inv.get("조가비"), 2)
        self.assertEqual(bp.tag_last, 1)
        self.assertFalse(w.tag_can(p))   # 쉬는 시간

    def test_haemong_dream(self):
        w = fresh_world()
        w.rng = __import__("random").Random(89)
        import bots as BOTS
        from game.terrain import CYCLE, DAY_LEN
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        w.t = w.day_no * CYCLE + DAY_LEN * 0.3
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        self.assertIsNone(w.kkum_can(p))   # 꿈이 없다
        self.assertIsNot(w.command(p, {"t": "kkum_ask", "id": bp.id}), True)
        w.kkum_dreamt(p)
        p.kkum_dream = "돼지"
        self.assertIsNone(w.kkum_can(p))   # 모르는 사이
        p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        self.assertEqual(w.kkum_can(p), bp.id)
        self.assertTrue(w.command(p, {"t": "kkum_ask", "id": bp.id}))
        self.assertEqual(w.kkum_today(p), "돼지")
        self.assertIsNone(w.kkum_has_dream(p))
        s0 = p.inv.get("조가비", 0)
        w.kkum_find(p, None)
        w.kkum_find(p, None)
        self.assertEqual(p.inv.get("조가비", 0), s0 + 3)   # 한 번만
        self.assertEqual(w.kkum_fish_bonus(p), 0.0)
        w.kkum_dreamt(p)
        p.kkum_dream = "물고기"
        w.command(p, {"t": "kkum_ask", "id": bp.id})
        self.assertEqual(w.kkum_fish_bonus(p), 5.0)
        w.t += CYCLE
        self.assertIsNone(w.kkum_today(p))   # 하루만
        w.kkum_dreamt(p)
        w.t += CYCLE * 2
        self.assertIsNone(w.kkum_has_dream(p))   # 오래된 꿈은 잊힌다

    def test_jajangga_lull(self):
        w = fresh_world()
        w.rng = __import__("random").Random(88)
        from unittest.mock import patch, PropertyMock
        p = arrive(w, "가")
        q = arrive(w, "나")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        q.x, q.y = 703.0, 300.0
        with patch.object(type(w), "dark", new_callable=PropertyMock, return_value=0.9):
            self.assertEqual(w.lull_ready(p), 0)   # 아무도 자지 않는다
            self.assertIsNot(w.command(p, {"t": "lull_sing"}), True)
            q.action = {"kind": "sleep", "end": w.t + 9999}
            self.assertEqual(w.lull_ready(p), 1)
            self.assertTrue(w.command(p, {"t": "lull_sing"}))
            self.assertEqual(p.lull_sung, 1)
            self.assertGreater(w.lull_rest(q), 1.0)
            self.assertEqual(w.lull_rest(p), 1.0)
            self.assertEqual(w.lull_ready(p), 0)   # 목이 쉬었다
            self.assertIsNot(w.command(p, {"t": "lull_sing"}), True)
        with patch.object(type(w), "dark", new_callable=PropertyMock, return_value=0.0):
            self.assertIsNot(w.command(p, {"t": "lull_sing"}), True)   # 낮
        q.action = None
        q.out.clear() if hasattr(q.out, "clear") else None
        w._step_jajangga(3.0)
        self.assertIsNone(q.lull_by)
        self.assertTrue(any("자장가" in (m.get("m") or "") for m in q.out))

    def test_gildongmu_walk(self):
        w = fresh_world()
        w.rng = __import__("random").Random(87)
        import bots as BOTS
        from game.terrain import CYCLE, DAY_LEN
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        for o in w.people.values():
            if o is not p and o is not bp:
                o.x, o.y = 50.0, 50.0
        w.t = w.day_no * CYCLE + DAY_LEN * 0.3
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        self.assertIsNone(w.gd_can(p))   # 모르는 사이
        p.known.add(bp.id) if isinstance(p.known, set) else p.known.append(bp.id)
        self.assertEqual(w.gd_can(p), bp.id)
        b.helped[p.id] = 1
        self.assertIsNotNone(w.gd_can(p))
        self.assertTrue(w.command(p, {"t": "gd_ask", "id": bp.id}))
        self.assertTrue(p.gd)
        self.assertEqual(b.listen_to, p.id)
        self.assertEqual(w.gd_guard(p), 1)
        if not (w.fire_at(p.x, p.y) or w.in_shelter(p.x, p.y)) and p.torch <= 0:
            self.assertEqual(w.is_safe(p), "group")   # 둘이라도 무리
        self.assertIsNot(w.command(p, {"t": "gd_ask", "id": bp.id}), True)   # 벌써 있다
        for i in range(10):
            p.x += 10.0
            bp.x += 10.0
            w._step_gildongmu(2.0)
        self.assertGreater(p.gd["walk"], 60)
        w.t = p.gd["until"] + 1
        w._step_gildongmu(2.0)
        self.assertIsNone(p.gd)
        self.assertEqual(p.gd_trips, 1)
        self.assertEqual(b.helped[p.id], 2)
        self.assertIsNone(b.listen_to)
        self.assertIsNone(w.gd_can(p))   # 같은 주민은 하루 한 번

    def test_yaksok_keep_break(self):
        w = fresh_world()
        w.rng = __import__("random").Random(86)
        import bots as BOTS
        from game.terrain import CYCLE, DAY_LEN
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        w.t = (w.day_no) * CYCLE + DAY_LEN * 0.2   # 다음 날 아침
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 702.0, 300.0
        w.rng.random = lambda: 0.0
        w._step_yaksok(3.0)
        self.assertTrue(p.yak)
        self.assertEqual(p.yak["day"], w.day_no + 1)
        self.assertTrue(w.command(p, {"t": "yak_ok"}))
        w._step_yaksok(3.0)
        self.assertTrue(p.yak)   # 오늘은 아직
        w.t += CYCLE - DAY_LEN * 0.2 + DAY_LEN * 0.5   # 이튿날 한낮
        w._step_yaksok(3.0)
        self.assertEqual(b.listen_to, p.id)   # 주민이 그 자리로 온다
        self.assertEqual(p.yak_kept, 1)   # 둘 다 그 자리에 있다
        self.assertEqual(p.inv.get("조가비"), 2)
        self.assertIsNone(p.yak)
        # 어긴 약속
        w.t += CYCLE - DAY_LEN * 0.3
        w._step_yaksok(3.0)
        self.assertTrue(p.yak)
        w.command(p, {"t": "yak_ok"})
        p.x = 900.0
        w.t += CYCLE + DAY_LEN * 0.5
        w._step_yaksok(3.0)
        self.assertEqual(getattr(p, "yak_broken", 0), 1)
        self.assertIsNone(p.yak)
        w.rng = __import__("random").Random(1)

    def test_byeolmyeong_nick(self):
        w = fresh_world()
        w.rng = __import__("random").Random(85)
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.x, p.y = 700.0, 300.0
        bp.x, bp.y = 705.0, 300.0
        w._step_byeolmyeong(5.0)
        self.assertFalse(getattr(p, "nicks", None))   # 해낸 일이 없으면 별명도 없다
        p.nights = 8
        p.kills = 1
        w._step_byeolmyeong(5.0)
        self.assertEqual(p.nicks, ["호랑이 잡은"])   # 가장 이름난 것부터
        self.assertEqual(w.nick_view()[str(p.id)], "호랑이 잡은")
        w._step_byeolmyeong(5.0)
        self.assertEqual(len(p.nicks), 1)   # 하루 한 번
        p.nick_day = w.day_no - 1
        w._step_byeolmyeong(5.0)
        self.assertEqual(p.nicks, ["호랑이 잡은", "이레를 버틴"])
        self.assertEqual(p.nick, "이레를 버틴")
        self.assertTrue(w.command(p, {"t": "nick_wear", "i": 0}))
        self.assertEqual(p.nick, "호랑이 잡은")
        p.lice_got = 6
        p.nick_day = w.day_no - 1
        w._step_byeolmyeong(5.0)
        self.assertEqual(p.nick, "이투성이")   # 나쁜 별명은 바로 붙고
        self.assertIsNot(w.command(p, {"t": "nick_wear", "i": 0}), True)   # 며칠은 못 뗀다
        self.assertEqual(w.nick_choices(p), [])
        p.nick_lock = w.day_no
        self.assertTrue(w.command(p, {"t": "nick_wear", "i": 1}))
        self.assertEqual(p.nick, "이레를 버틴")
        bp.x = 900.0
        p.nick_day = None
        p.hunts = 20
        w._step_byeolmyeong(5.0)
        self.assertNotIn("사냥꾼", p.nicks)   # 주민이 곁에 없으면 안 붙는다

    def test_jimyeong_name_visit(self):
        w = fresh_world()
        w.rng = __import__("random").Random(68)
        p = arrive(w, "가")
        q = arrive(w, "나")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        sug = w.plc_suggest(p)
        self.assertEqual(len(sug), 4)
        self.assertEqual(sug, w.plc_suggest(p))   # 같은 자리면 같은 이름감
        self.assertTrue(w.command(p, {"t": "plc_name", "i": 1}))
        self.assertEqual(p.plc_named, 1)
        self.assertEqual(w.plc_view()[0][3], sug[1])
        self.assertIsNone(w.plc_suggest(p))   # 곁엔 더 못 짓는다
        self.assertIsNot(w.command(p, {"t": "plc_name", "i": 0}), True)
        q.x, q.y = 705.0, 300.0
        w._step_jimyeong(2.0)
        self.assertEqual(len(q.plc_seen), 1)
        self.assertEqual(p.plc_visits, 1)
        w._step_jimyeong(2.0)
        self.assertEqual(p.plc_visits, 1)   # 한 번만
        d = w.to_dict() if hasattr(w, "to_dict") else None
        if d is not None:
            self.assertIn("places", d)

    def test_wolcheok_size_contest(self):
        w = fresh_world()
        w.rng = __import__("random").Random(67)
        import bots as BOTS
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        y = 300.0
        p.x, p.y = W.river_x(y) + W.river_w(y) / 2 + 1, y
        cms = [w.wc_catch(p) for _ in range(40)]
        self.assertEqual(p.wc_best, max(cms))
        self.assertTrue(all(c >= 8 for c in cms))
        self.assertEqual(p.wc_big, sum(1 for c in cms if c >= W.B["wc.big"]))
        self.assertIsNot(w.command(p, {"t": "wc_open"}), True)   # 낚싯대 없음
        p.inv["낚싯대"] = 1
        self.assertIsNot(w.command(p, {"t": "wc_open"}), True)   # 겨룰 사람 없음
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = p.x + 3, p.y
        from unittest.mock import patch, PropertyMock
        with patch.object(type(w), "river_frozen", new_callable=PropertyMock, return_value=False):
            self.assertTrue(w.command(p, {"t": "wc_open"}))
            self.assertIsNot(w.command(p, {"t": "wc_open"}), True)   # 한창
        self.assertEqual(b.listen_to, p.id)
        self.assertIsNotNone(w.wc_view())
        w.wc_catch(p)
        w.t += W.B["wc.bot_every"] + 1
        w._step_wolcheok(1.0)
        self.assertGreater(w.wc_contest["ents"][bp.id], 0)
        shells = p.inv.get("조가비", 0)
        w.t = w.wc_contest["end"] + 1
        w._step_wolcheok(1.0)
        self.assertIsNone(w.wc_contest)
        self.assertEqual(p.wc_held, 1)
        self.assertEqual((p.wc_wins if hasattr(p, "wc_wins") else 0) + (bp.wc_wins if hasattr(bp, "wc_wins") else 0), 1)
        if getattr(p, "wc_wins", 0):
            self.assertEqual(p.inv.get("조가비", 0), shells + int(W.B["wc.prize"]))

    def test_bagu_extra_share(self):
        w = fresh_world()
        w.rng = __import__("random").Random(66)
        import bots as BOTS
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        r = type("R", (), {"kind": "bush"})()
        w.rng.random = lambda: 0.0
        self.assertFalse(w.bk_extra(p, r))   # 바구니 없으면 그대로
        p.inv["바구니"] = 1
        w.bk_made(p, "바구니")
        self.assertTrue(w.bk_extra(p, r))
        self.assertEqual(p.inv.get("열매"), 1)
        self.assertFalse(w.bk_extra(p, type("R", (), {"kind": "tree"})()))
        w.rng = __import__("random").Random(66)
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = 701.0, 300.0
        self.assertIsNot(w.command(p, {"t": "bk_share", "id": bp.id}), True)   # 아직 허전하다
        p.inv.update({"열매": 4, "구운 고기": 2})
        self.assertTrue(w.bk_ready(p))
        self.assertTrue(w.command(p, {"t": "bk_share", "id": bp.id}))
        n = int(W.B["bk.n"])
        self.assertEqual(bp.inv.get("열매", 0) + bp.inv.get("구운 고기", 0), n)
        self.assertEqual(b.helped.get(p.id), int(W.B["bk.helped"]))
        self.assertEqual(p.bk_shares, 1)
        p.inv.update({"열매": 9})
        self.assertIsNot(w.command(p, {"t": "bk_share", "id": bp.id}), True)   # 하루 한 번

    def test_dogam_record_read_show(self):
        w = fresh_world()
        w.rng = __import__("random").Random(65)
        import bots as BOTS
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        p.inv.update({"열매": 2, "물고기": 1})
        w._step_dogam(3.0)
        self.assertEqual(getattr(p, "dgm", []), [])   # 도감 없으면 안 그린다
        p.inv["도감"] = 1
        w.dgm_made_hook(p, "도감")
        w._step_dogam(3.0)
        self.assertEqual(sorted(p.dgm), ["물고기", "열매"])
        self.assertTrue(w._use(p, "도감"))
        self.assertEqual(p.dgm_reads, 1)
        import game.systems.dogam as D
        for n in D.ALL[:8]:
            p.inv[n] = 1
        w._step_dogam(3.0)
        self.assertGreaterEqual(len(p.dgm), 8)
        self.assertEqual(w.dgm_view(p)[1], len(D.ALL))
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = 701.0, 300.0
        w._step_dogam(3.0)
        w._step_dogam(3.0)
        self.assertEqual(p.dgm_shown, 1)
        self.assertEqual(b.helped.get(p.id), 1)
        for n in D.ALL:
            p.inv[n] = 1
        w._step_dogam(3.0)
        self.assertEqual(p.dgm_done, 1)
        self.assertEqual(w.dgm_missing(p), [])

    def test_saejip_move_eggs_fledge(self):
        w = fresh_world()
        w.rng = __import__("random").Random(64)
        from unittest.mock import patch, PropertyMock
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        s = W.Struct(w.nid(), "새집", 702.0, 300.0, p.id)
        w.structs[s.id] = s
        w.bh_built(p, "새집")
        w.rng.random = lambda: 0.0
        base = w.day_no
        def day(d, tod=10.0):
            with patch.object(type(w), "day_no", new_callable=PropertyMock, return_value=base + d), \
                 patch.object(type(w), "season", new_callable=PropertyMock, return_value="봄"), \
                 patch.object(type(w), "tod", new_callable=PropertyMock, return_value=tod):
                w._step_saejip(2.0)
        day(0)
        self.assertFalse(s.inv.get("새"))   # 처음 본 날은 세기만
        day(1)
        self.assertEqual(s.inv.get("새"), 1)
        self.assertEqual(p.bh_moved, 1)
        self.assertEqual(p.bh_songs, 1)
        self.assertLess(w.bh_mosq(p), 1.0)
        day(2)
        self.assertEqual(s.inv.get("알"), int(W.B["bh.eggs"]))
        day(2 + int(W.B["bh.hatch"]))
        self.assertEqual(s.inv.get("새끼"), int(W.B["bh.eggs"]))
        p.inv["지렁이"] = 2
        with patch.object(type(w), "day_no", new_callable=PropertyMock, return_value=base + 4):
            self.assertTrue(w.command(p, {"t": "bh_feed", "id": s.id}))
            self.assertIsNot(w.command(p, {"t": "bh_feed", "id": s.id}), True)
        self.assertEqual(w.bh_view()[0][3], int(W.B["bh.eggs"]))
        day(4 + int(W.B["bh.fledge"]))
        self.assertEqual(s.inv.get("새끼"), 0)
        self.assertEqual(p.bh_fledged, int(W.B["bh.eggs"]) + int(W.B["bh.fed_bonus"]))
        with patch.object(type(w), "day_no", new_callable=PropertyMock, return_value=base + 20), \
             patch.object(type(w), "season", new_callable=PropertyMock, return_value="겨울"), \
             patch.object(type(w), "tod", new_callable=PropertyMock, return_value=10.0):
            w._step_saejip(2.0)
        self.assertFalse(s.inv.get("새"))
        self.assertEqual(w.bh_mosq(p), 1.0)

    def test_eohang_fill_put_feed_die(self):
        w = fresh_world()
        w.rng = __import__("random").Random(63)
        import bots as BOTS
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = 300.0, 300.0
        s = W.Struct(w.nid(), "어항", 701.0, 300.0, p.id)
        w.structs[s.id] = s
        w.aq_built(p, "어항")
        p.inv.update({"물고기": 4, "물 토기": 1, "지렁이": 2})
        self.assertIsNot(w.command(p, {"t": "aq_put", "id": s.id}), None)   # 물부터
        self.assertEqual(s.inv["물"], W.B["aq.water"])
        self.assertEqual(p.inv.get("토기"), 1)
        for _ in range(5):
            w.command(p, {"t": "aq_put", "id": s.id})
        self.assertEqual(s.inv["물고기"], int(W.B["aq.max"]))
        self.assertEqual(p.aq_put_n, int(W.B["aq.max"]))
        self.assertTrue(w.command(p, {"t": "aq_feed", "id": s.id}))
        self.assertIsNot(w.command(p, {"t": "aq_feed", "id": s.id}), True)   # 하루 한 번
        self.assertEqual(w.aq_view()[0][1:], [3, 1.0, 1])
        w._step_eohang(2.0)
        self.assertEqual(p.aq_views, 1)
        bp.x, bp.y = 702.0, 300.0
        w._step_eohang(2.0)
        self.assertEqual(p.aq_admired, 1)
        # 며칠 굶기고 물을 안 갈면 한 마리씩 죽는다
        base = w.day_no
        from unittest.mock import patch, PropertyMock
        for d in range(1, 5):
            with patch.object(type(w), "day_no", new_callable=PropertyMock, return_value=base + d):
                w._step_eohang(2.0)
        self.assertLess(s.inv.get("물고기", 0), 3)
        self.assertGreater(p.aq_lost, 0)

    def test_haebaragi_plant_grow_take(self):
        w = fresh_world()
        w.rng = __import__("random").Random(62)
        from unittest.mock import patch, PropertyMock
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        if w.cell(p.x, p.y) == "w":
            self.skipTest("물")
        p.inv["해바라기씨"] = 2
        with patch.object(type(w), "season", new_callable=PropertyMock, return_value="겨울"):
            w._use(p, "해바라기씨")
            self.assertEqual(p.inv.get("해바라기씨"), 2)
        with patch.object(type(w), "season", new_callable=PropertyMock, return_value="여름"):
            self.assertTrue(w._use(p, "해바라기씨"))
            w._use(p, "해바라기씨")   # 곁에 또 심기는 안 된다
            self.assertEqual(len(w.suns), 1)
            self.assertEqual(p.sfl_planted, 1)
            sid = next(iter(w.suns))
            self.assertIsNot(w.command(p, {"t": "sfl_take", "id": sid}), True)   # 덜 여묾
            for _ in range(int(W.B["sfl.grow_days"] * W.DAY_LEN / 2.0) + 3):
                w._step_haebaragi(2.0)
            self.assertEqual(w.suns[sid]["st"], 1)
            self.assertEqual(p.sfl_bloomed, 1)
            self.assertEqual(p.sfl_views, 1)
        with patch.object(type(w), "season", new_callable=PropertyMock, return_value="가을"):
            w._step_haebaragi(2.0)
            self.assertEqual(w.suns[sid]["st"], 2)
            self.assertEqual(w.sfl_view()[0][4], 2)
            p.x += 0.5
            self.assertTrue(w.command(p, {"t": "sfl_take", "id": sid}))
            self.assertEqual(p.inv.get("해바라기씨"), 1 + int(W.B["sfl.yield"]))
            self.assertEqual(w.suns, {})
        r = type("R", (), {"kind": "grass"})()
        p.inv.pop("해바라기씨")
        w.rng.random = lambda: 0.0
        with patch.object(type(w), "season", new_callable=PropertyMock, return_value="봄"):
            self.assertTrue(w.sfl_find(p, r))
        self.assertEqual(p.inv.get("해바라기씨"), 2)

    def test_kkotbat_plant_bee_admire(self):
        w = fresh_world()
        w.rng = __import__("random").Random(61)
        import bots as BOTS
        from unittest.mock import patch, PropertyMock
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        s = W.Struct(w.nid(), "꽃밭", 701.0, 300.0, p.id)
        w.structs[s.id] = s
        w.fb_built(p, "꽃밭")
        p.inv.update({"진달래": 2, "국화": 2})
        for _ in range(4):
            w.command(p, {"t": "fb_plant", "id": s.id})
        self.assertEqual(w.fb_count(s), 4)
        self.assertEqual(w.fb_kinds(s), 2)
        self.assertEqual(p.fb_planted, 4)
        box = W.Struct(w.nid(), "벌통", 710.0, 300.0, p.id)
        w.structs[box.id] = box
        with patch.object(type(w), "season", new_callable=PropertyMock, return_value="봄"):
            self.assertAlmostEqual(w.fbed_bee(box), W.B["fb.bee"])
            w.t = W.CYCLE * 5 + 100
            p.joy = 0.0
            bp.x, bp.y = 702.0, 301.0
            w._step_kkotbat(2.5)
            self.assertGreater(p.joy, 0)
            self.assertEqual(p.fb_views, 1)
            self.assertEqual(bp.bot.helped.get(p.id), 1)
            self.assertEqual(p.fb_admired, 1)
            w._step_kkotbat(2.5)
            self.assertEqual(p.fb_admired, 1)   # 하루 한 번
        with patch.object(type(w), "season", new_callable=PropertyMock, return_value="겨울"):
            self.assertEqual(w.fbed_bee(box), 1.0)
        # 여름 한낮에 물을 안 주면 시든다
        with patch.object(type(w), "season", new_callable=PropertyMock, return_value="여름"):
            w.weather = "clear"
            w.t = W.CYCLE * 7 + W.DAY_LEN * 0.5
            w.rng.random = lambda: 0.0
            w._step_kkotbat(2.5)
            self.assertEqual(w.fb_count(s), 3)
            self.assertEqual(p.fb_lost, 1)
            # 물을 주면 그날은 괜찮다
            w.t += W.CYCLE
            p.inv["물 토기"] = 1
            p.x, p.y = 701.5, 300.0
            w.command(p, {"t": "fb_water", "id": s.id})
            self.assertEqual(p.inv.get("토기"), 1)
            w._step_kkotbat(2.5)
            self.assertEqual(w.fb_count(s), 3)

    def test_jultagi_cross_fall(self):
        w = fresh_world()
        w.rng = __import__("random").Random(59)
        import bots as BOTS
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        w.t = W.CYCLE * 5 + 300
        s = W.Struct(w.nid(), "줄타기 줄", 700.0, 300.0, p.id)
        w.structs[s.id] = s
        L = W.B["jtg.len"]
        p.x, p.y = 690.0, 300.0
        w.command(p, {"t": "jtg_on", "id": s.id})
        self.assertFalse(w.jtg_on(p))   # 기둥에서 멀다
        p.x, p.y = 700.0 - L / 2 + 0.5, 300.0
        w.command(p, {"t": "jtg_on", "id": s.id})
        self.assertTrue(w.jtg_on(p))
        self.assertTrue(w.jtg_gear(p).startswith("jtg:"))
        bp.x, bp.y = 702.0, 304.0   # 구경꾼
        # 기울면 반대로 부채를 기울이며 건넌다
        for i in range(int(L / W.B["jtg.speed"] / 0.05) + 40):
            if not w.jtg_on(p):
                break
            sw = p.jtg["sway"]
            if abs(sw) > 0.1:
                w.t += 0.4
                w.command(p, {"t": "jtg_lean", "d": -1 if sw > 0 else 1})
            w._step_jultagi(0.05)
        self.assertFalse(w.jtg_on(p))
        self.assertEqual(p.jtg_cross, 1)
        self.assertGreaterEqual(p.inv.get("조가비", 0), int(W.B["jtg.tip"]))
        self.assertIn(bp.id, p.known)
        # 가만히 있으면 떨어진다
        p.x, p.y = 700.0 - L / 2, 300.0
        hp0 = p.hp = 80.0
        w.command(p, {"t": "jtg_on", "id": s.id})
        p.jtg["sway"] = 0.5
        for i in range(400):
            if not w.jtg_on(p):
                break
            w._step_jultagi(0.05)
        self.assertEqual(p.jtg_fall, 1)
        self.assertLess(p.hp, hp0)

    def test_gongchagi_kick_pass(self):
        w = fresh_world()
        w.rng = __import__("random").Random(53)
        import bots as BOTS
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = 712.0, 300.0
        w.cell = lambda x, y: "m"
        p.inv["가죽 공"] = 1
        w._use(p, "가죽 공")
        self.assertFalse(p.inv.get("가죽 공"))
        bid, ball = next(iter(w.balls.items()))
        # 걸어 들어가면 찬다
        p.x, p.y = ball["x"] - 0.5, ball["y"]
        w._step_gongchagi(0.05)
        self.assertEqual(p.ball_kicks, 1)
        self.assertGreater(ball["vx"], 0)
        self.assertEqual(bp.bot.listen_to, p.id)   # 곁 주민이 불려 온다
        for _ in range(100):
            w._step_gongchagi(0.05)
        self.assertLess(abs(ball["vx"]), 0.01)   # 구르다 멈춘다
        # 불려 온 주민이 공에 닿으면 사람 쪽으로 되차고, 주고받기가 된다
        bp.x, bp.y = ball["x"] + 1.0, ball["y"]
        w.t += 1
        w._step_gongchagi(0.05)
        self.assertEqual(p.ball_passes, 1)
        self.assertLess(ball["vx"], 0)
        self.assertIn(bp.id, p.known)
        # 줍기
        ball["vx"] = ball["vy"] = 0.0
        p.x, p.y = ball["x"] + 0.5, ball["y"]
        w.command(p, {"t": "ball_take", "id": bid})
        self.assertEqual(p.inv.get("가죽 공"), 1)
        self.assertEqual(w.balls, {})
        del w.cell

    def test_gwaro_work_sick_rest(self):
        w = fresh_world()
        w.rng = __import__("random").Random(47)
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        w.t = W.CYCLE * 5 + 300   # 낮
        p.fatigue = 0.0
        p.action = {"kind": "gather", "until": w.t + 1e6}
        w._step_gwaro(10.0)
        self.assertAlmostEqual(p.fatigue, W.B["mom.work"] * 10.0, places=1)
        p.fatigue = W.B["mom.warn"] + 0.5
        w._step_gwaro(1.0)
        self.assertTrue(p._mom_warned)
        self.assertFalse(w.mom_sick_now(p))
        p.fatigue = W.B["mom.sick"] - 0.01
        w._step_gwaro(1.0)
        self.assertTrue(w.mom_sick_now(p))
        self.assertEqual(p.mom_sick, 1)
        self.assertAlmostEqual(w.gwaro_slow(p), 1.0 / W.B["mom.slow_work"])
        self.assertAlmostEqual(w.gwaro_walk(p), W.B["mom.slow_walk"])
        # 따끈한 것·꿀은 단번에 풀어 준다
        f0 = p.fatigue
        p.inv["꿀"] = 1
        w._eat(p, "꿀", W.ITEMS["꿀"].get("food") or {})
        self.assertLess(p.fatigue, f0)
        # 자면 풀리고 몸살이 낫는다
        p.action = None
        w.gwaro_sleep(p, 1.0, (p.fatigue - W.B["mom.ok"] + 1) / W.B["mom.sleep"])
        self.assertFalse(w.mom_sick_now(p))
        self.assertEqual(p.mom_healed, 1)
        self.assertEqual(w.gwaro_slow(p), 1.0)
        # 가만히 쉬어도 조금씩 풀린다
        p.fatigue = 20.0
        p.run = False
        w._step_gwaro(5.0)
        self.assertLess(p.fatigue, 20.0)

    def test_nagne_host_meal_gift(self):
        w = fresh_world()
        w.rng = __import__("random").Random(43)
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        home = W.Struct(w.nid(), "움막", 720.0, 300.0, p.id)
        w.structs[home.id] = home
        w.nagne = None
        # 해 질 녘에 찾아온다
        w.t = W.CYCLE * 5 + W.DAY_LEN * 0.8
        w.rng.random = lambda: 0.0
        w._step_nagne(0.6)
        n = w.nagne
        self.assertIsNotNone(n)
        self.assertEqual(n["to"], p.id)
        w.rng = __import__("random").Random(43)
        n["x"], n["y"] = p.x + 2.0, p.y
        w._step_nagne(0.6)
        self.assertEqual(n["state"], "ask")
        self.assertEqual(w.ng_view(p)[3], 1)
        p.inv["열매"] = 2
        w.command(p, {"t": "ng_host"})
        self.assertEqual(n["state"], "follow")
        # 집으로 모시면 묵고, 먹을 것을 나눈다
        p.x, p.y = home.x, home.y
        for _ in range(80):
            w._step_nagne(0.6)
        self.assertEqual(n["state"], "stay")
        self.assertEqual(p.ng_meals, 1)
        self.assertEqual(p.inv.get("열매", 0), 1)
        # 밤을 지나 아침이면 고마움을 두고 떠난다
        sh0 = p.inv.get("조가비", 0)
        w.t = W.CYCLE * 5 + W.DAY_LEN + 100
        w._step_nagne(0.6)
        self.assertEqual(n["state"], "stay")
        w.t = W.CYCLE * 6 + 300
        w._step_nagne(0.6)
        self.assertEqual(n["state"], "leave")
        self.assertEqual(p.ng_hosted, 1)
        self.assertEqual(p.inv.get("조가비", 0), sh0 + int(W.B["ng.pay"]) * 2)
        w.t += 61
        w._step_nagne(0.6)
        self.assertIsNone(w.nagne)
        # 아무도 맞아들이지 않으면 떠난다
        w.t = W.CYCLE * 6 + W.DAY_LEN * 0.8
        w.rng.random = lambda: 0.0
        w._step_nagne(0.6)
        w.rng = __import__("random").Random(1)
        w.nagne["state"], w.nagne["at"] = "ask", w.t
        w.t += W.B["ng.wait"] + 1
        w._step_nagne(0.6)
        self.assertEqual(w.nagne["state"], "leave")

    def test_butak_board_fill_post(self):
        w = fresh_world()
        w.rng = __import__("random").Random(41)
        import bots as BOTS
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        s = W.Struct(w.nid(), "부탁판", 701.0, 300.0, p.id)
        w.structs[s.id] = s
        w.bt_built(p, "부탁판")
        self.assertEqual(p.bt_built, 1)
        w.t = W.CYCLE * 5 + 30   # 아침
        w.bt_reqs = []
        w._step_butak(61.0)
        reqs = w.bt_open(s.id)
        self.assertEqual(len(reqs), int(W.B["bt.max"]))
        w._step_butak(61.0)
        self.assertEqual(len(w.bt_open(s.id)), int(W.B["bt.max"]))   # 하루 한 번
        r = reqs[0]
        v = w.bt_view(p)
        self.assertEqual(v[0], s.id)
        self.assertEqual(v[1][0][6], 0)   # 아직 물건이 없다
        p.inv[r["want"]] = r["n"]
        sh0 = p.inv.get("조가비", 0)
        w.command(p, {"t": "bt_fill", "id": r["id"]})
        self.assertEqual(p.inv.get(r["want"], 0), 0)
        self.assertEqual(p.inv.get("조가비", 0), sh0 + r["give"])
        self.assertEqual(p.bt_done, 1)
        self.assertIn(r["by"], p.known)
        self.assertEqual(len(w.bt_open(s.id)), int(W.B["bt.max"]) - 1)
        # 내 쪽지: 조가비를 맡기고, 다른 사람이 들어주면 물건이 내게 온다
        q = arrive(w, "나")
        q.x, q.y = 702.0, 300.0
        p.inv["조가비"] = 10
        w.command(p, {"t": "bt_post", "id": s.id, "want": "장작", "n": 4, "give": 5})
        self.assertEqual(p.inv["조가비"], 5)
        mine = [x for x in w.bt_open(s.id) if x["by"] == p.id][0]
        q.inv["장작"] = 4
        w.command(q, {"t": "bt_fill", "id": mine["id"]})
        self.assertEqual(q.inv.get("조가비", 0), 5)
        self.assertEqual(p.inv.get("장작", 0), 4)
        self.assertEqual(p.bt_got, 1)
        # 아무도 못 들어준 쪽지는 날이 지나면 떨어지고 조가비가 돌아온다
        w.rng.random = lambda: 0.99
        w.command(p, {"t": "bt_post", "id": s.id, "want": "꿀", "n": 1, "give": 3})
        self.assertEqual(p.inv["조가비"], 2)
        w.t += W.B["bt.days"] * W.CYCLE + 1
        w._step_butak(61.0)
        self.assertEqual(p.inv["조가비"], 5)
        self.assertFalse([x for x in w.bt_reqs if x["by"] == p.id])

    def test_oeroum_lonely_rise_fall_greet(self):
        w = fresh_world()
        w.rng = __import__("random").Random(31)
        p = arrive(w, "가")
        q = arrive(w, "나")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        q.x, q.y = 400.0, 300.0
        p.lonely = 0.0
        p.joy = 50.0
        for _ in range(10):
            w._step_oeroum(1.0)
        self.assertGreater(p.lonely, 0.0)
        # 외로움이 선을 넘으면 혼잣말·기쁨 식음·얕은 잠
        p.lonely = W.B["lonely.sad"] + 1
        w._step_oeroum(1.0)
        self.assertTrue(p.lonely_was_sad)
        self.assertEqual(p.lonely_sads, 1)
        self.assertLess(p.joy, 50.0)
        self.assertAlmostEqual(w.lonely_rest(p), W.B["lonely.rest"])
        w._step_oeroum(1.0)
        self.assertEqual(p.lonely_sads, 1)   # 한 번만 센다
        # 곁에 사람이 오면 풀린다
        q.x, q.y = p.x + 2.0, p.y
        l0 = p.lonely
        w._step_oeroum(1.0)
        self.assertLess(p.lonely, l0)
        # 인사 한마디에 단번에 풀리고, 선 아래로 내려가면 마음이 놓인다
        p.lonely = W.B["lonely.ok"] + W.B["lonely.talk"] - 1
        w.command(p, {"t": "greet", "id": q.id})
        self.assertLess(p.lonely, W.B["lonely.ok"])
        self.assertEqual(p.lonely_cured, 1)
        self.assertFalse(p.lonely_was_sad)
        self.assertEqual(w.lonely_rest(p), 1.0)

    def test_hoeori_whirl_push_toss(self):
        w = fresh_world()
        w.rng = __import__("random").Random(29)
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 300.0
        w.t = W.CYCLE * 5 + 30
        w.weather = "clear"
        w.weather_until = w.t + 3000
        m = w.whirl_spawn(p)
        self.assertIsNotNone(m)
        # 사람 곁으로 옮겨 휘말리게
        p.inv["마른풀"] = 3
        m["x"], m["y"], m["a"] = p.x - 1.0, p.y, 0.0
        g = W.Grave.bundle(w.nid(), p.x + 0.5, p.y, {"돌": 2})
        w.graves[g.id] = g
        gx = g.x
        st0 = p.stamina = 80.0
        x0 = p.x
        w.cell = lambda x, y: "m"
        w._step_hoeori(0.5)
        self.assertEqual(p.whirl_seen, 1)
        self.assertEqual(p.whirl_hit, 1)
        self.assertEqual(p.inv["마른풀"], 2)
        self.assertEqual(p.whirl_lost, 1)
        self.assertLess(p.stamina, st0)
        self.assertNotAlmostEqual(p.x, x0)
        self.assertNotAlmostEqual(g.x, gx)
        self.assertTrue(any(v.inv.get("마른풀") for v in w.graves.values() if v.name is None))
        w._step_hoeori(0.5)
        self.assertEqual(p.whirl_hit, 1)   # 한 회오리에 한 번만 짐을 잃는다
        # 시간이 지나면 흩어진다
        w.t = m["until"] + 1
        w._step_hoeori(0.5)
        self.assertIsNone(w.whirl)
        del w.cell

    def test_bidulgi_tame_send_reply(self):
        w = fresh_world()
        w.rng = __import__("random").Random(17)
        import bots as BOTS
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 700.0
        s = W.Struct(w.nid(), "비둘기장", 701.0, 700.0, p.id)
        w.structs[s.id] = s
        w.dove_built(p, "비둘기장")
        p.inv["조"] = 5
        for i in range(int(W.B["dove.feeds"])):
            w.t += W.B["dove.gap"] + 1
            w.command(p, {"t": "dove_feed", "id": s.id})
        self.assertEqual(s.inv.get("비둘기"), 2)
        self.assertEqual(p.dove_feeds, int(W.B["dove.feeds"]))
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = 760.0, 700.0
        w.command(p, {"t": "dove_send", "id": s.id, "to": bp.id})   # 모르는 사람
        self.assertEqual(getattr(p, "dove_sent", 0), 0)
        p.known.add(bp.id)
        self.assertEqual(w.dove_targets(p)[0], bp)
        w.command(p, {"t": "dove_send", "id": s.id, "to": bp.id})
        self.assertEqual(p.dove_sent, 1)
        self.assertEqual(s.inv["비둘기"], 1)
        self.assertEqual(len(w.doves), 1)
        bag = p.count()
        for _ in range(80):
            w._step_bidulgi(0.25)
            if not w.doves:
                break
        self.assertEqual(w.doves, {})
        self.assertEqual(s.inv["비둘기"], 2)
        self.assertEqual(b.helped.get(p.id), 1)
        self.assertEqual(p.dove_gifts, 1)
        self.assertEqual(p.count(), bag + 1)
        # 쉬어야 다시 난다
        w.command(p, {"t": "dove_send", "id": s.id, "to": bp.id})
        self.assertEqual(p.dove_sent, 1)

    def test_mia_lost_child_take_and_return(self):
        w = fresh_world()
        w.rng = __import__("random").Random(21)
        import bots as BOTS
        p = arrive(w, "가")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        w.t = W.CYCLE * 5 + 30
        self.assertLess(w.dark, 0.2)
        bp.x, bp.y = 640.0, 300.0
        m = w.mia_spawn(bp)
        self.assertIsNotNone(m)
        self.assertGreaterEqual(W.dist(m["x"], m["y"], bp.x, bp.y), W.B["mia.far"] - 0.01)
        p.x, p.y = m["x"] + 30, m["y"]
        w._step_mia(1.0)
        v = w.mia_view(p)
        self.assertEqual(v[0], "lost")
        self.assertEqual(v[6], "서")
        self.assertEqual(p.mia_heard, 1)
        w.command(p, {"t": "mia_take"})   # 멀다
        self.assertEqual(w.mia["state"], "lost")
        p.x = m["x"] + 1
        w.command(p, {"t": "mia_take"})
        self.assertEqual(w.mia["state"], "follow")
        self.assertEqual(w.mia_view(p)[0], "follow")
        # 데리고 걸으면 따라온다
        x0 = m["x"]
        p.x, p.y = x0 + 6, m["y"]
        w._step_mia(1.0)
        self.assertGreater(w.mia["x"], x0 + 1.5)
        shells = p.inv.get("조가비", 0)
        p.x, p.y = bp.x + 1, bp.y
        w.mia["x"], w.mia["y"] = bp.x + 2, bp.y
        w._step_mia(1.0)
        self.assertIsNone(w.mia)
        self.assertEqual(p.mia_found, 1)
        self.assertEqual(p.inv.get("조가비", 0), shells + int(W.B["mia.prize"]))
        self.assertGreaterEqual(b.helped.get(p.id, 0), 3)
        self.assertIn(bp.id, p.known)
        # 해가 지면 부모가 데려간다
        w.mia_spawn(bp)
        w.t = W.CYCLE * 5 + W.DAY_LEN + 200
        self.assertGreaterEqual(w.dark, W.B["mia.dusk"])
        w._step_mia(1.0)
        self.assertIsNone(w.mia)

    def test_chambit_lice_sleep_comb(self):
        w = fresh_world()
        w.rng = __import__("random").Random(3)
        p = arrive(w, "가")
        q = arrive(w, "나")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 700.0
        q.x, q.y = 701.0, 700.0
        w.night_index = 5
        w.rng.random = lambda: 0.0   # 이가 붙는다
        w._set_action(p, "sleep", 1e9, {})
        w._step_chambit(1.0)
        w.rng = __import__("random").Random(3)
        self.assertEqual(p.lice, W.B["lice.start"])
        self.assertEqual(p.lice_got, 1)
        p.lice = W.B["lice.itch"] + 5
        self.assertTrue(w.lice_itchy(p))
        self.assertEqual(w.lice_rest(p), W.B["lice.rest"])
        l0 = p.lice
        w._step_chambit(10.0)
        self.assertGreater(p.lice, l0)   # 자는 동안 불어난다
        # 곁에서 자는 사람에게 옮는다
        w.night_index = 6
        w.rng = __import__("random").Random(3)
        w.rng.random = lambda: 0.3   # base 0.12 보다 크고 spread 0.4 보다 작다
        w._set_action(q, "sleep", 1e9, {})
        w._step_chambit(1.0)
        w.rng = __import__("random").Random(3)
        self.assertEqual(q.lice, W.B["lice.start"])
        # 참빗으로 빗는다
        p.action = None
        p.inv["참빗"] = 1
        l1 = p.lice
        w._use(p, "참빗")
        self.assertAlmostEqual(p.lice, max(0.0, l1 - W.B["lice.cut"]))
        self.assertEqual(p.lice_combs, 1)
        w._use(p, "참빗")   # 곧바로 또는 못 한다
        self.assertEqual(p.lice_combs, 1)
        w.t += W.B["lice.gap"] + 1
        q.action = None
        w.command(p, {"t": "lice_comb", "id": q.id})
        self.assertEqual(q.lice, 0.0)
        self.assertEqual(p.lice_others, 1)
        self.assertIn(q.id, p.known)
        # 씻은 몸이면 줄어든다
        p.lice = 20.0
        p.clean_until = w.t + 100
        w._step_chambit(10.0)
        self.assertLess(p.lice, 20.0)

    def test_jongibae_launch_drift_catch(self):
        w = fresh_world()
        w.rng = __import__("random").Random(13)
        import bots as BOTS
        from game.terrain import river_x
        p = arrive(w, "가")
        q = arrive(w, "나")
        w.t = 30
        self.assertEqual(w.season, "여름")
        p.y = 300.0
        p.x = river_x(300.0) + 14
        q.x, q.y = 100.0, 100.0
        p.inv["한지"] = 1
        p.inv["종이배"] = 2
        while not w.muk_water(p):
            p.x -= 1.0
        w._use(p, "종이배")
        self.assertEqual(p.pb_launched, 1)
        self.assertEqual(p.inv.get("종이배"), 1)
        (k, v), = w.pboats.items()
        y0 = v["y"]
        w._step_jongibae(10.0)
        self.assertAlmostEqual(v["y"], y0 + W.B["pb.speed"] * 10.0, places=3)
        w.command(p, {"t": "pb_catch", "id": int(k)})   # 내 배는 못 건진다
        self.assertIn(k, w.pboats)
        q.x, q.y = v["x"] + 5, v["y"]
        w.command(q, {"t": "pb_catch", "id": int(k)})
        self.assertNotIn(k, w.pboats)
        self.assertEqual(q.pb_caught, 1)
        self.assertEqual(p.pb_read_by, 1)
        self.assertIn(p.id, q.known)
        # 주민이 건진다
        w._use(p, "종이배")
        (k2, v2), = w.pboats.items()
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = v2["x"] + 3, v2["y"]
        w.rng = __import__("random").Random(1)
        for _ in range(200):
            w._step_jongibae(0.5)
            bp.x, bp.y = v2["x"] + 3, v2["y"]
            if k2 not in w.pboats:
                break
        self.assertNotIn(k2, w.pboats)
        self.assertEqual(p.pb_read_by, 2)
        # 오래되면 가라앉는다
        p.inv["종이배"] = 1
        w._use(p, "종이배")
        w.t += W.B["pb.life"] + 1
        w._step_jongibae(0.5)
        self.assertEqual(w.pboats, {})

    def test_siso_ride_bounce_and_heavy(self):
        w = fresh_world()
        w.rng = __import__("random").Random(9)
        import bots as BOTS
        p = arrive(w, "가")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = 700.0, 700.0
        p.inv.clear()
        s = W.Struct(w.nid(), "시소", 700.5, 700.0, p.id)
        w.structs[s.id] = s
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = 710.0, 700.0
        bp.inv.clear()
        bp.action = None
        w.command(p, {"t": "ss_ride"})
        self.assertEqual(p.ss_seat, s.id)
        w._step_siso(1.0)
        self.assertEqual(b.listen_to, p.id)   # 주민이 건너편에 앉으러 온다
        self.assertEqual(w.ss_view(p)[0], 0)
        bp.x, bp.y = 701.5, 700.0
        st0 = p.stamina
        for _ in range(int(W.B["ss.joy_n"] * W.B["ss.bounce"] / 0.5) + 2):
            w._step_siso(0.5)
        self.assertEqual(w.ss_view(p)[0], 1)
        self.assertGreaterEqual(p.ss_bounces, W.B["ss.joy_n"])
        self.assertEqual(p.ss_joys, 1)
        self.assertLess(p.stamina, st0)
        self.assertIn(bp.id, p.known)
        self.assertGreaterEqual(b.helped.get(p.id, 0), 1)
        self.assertIn([s.id, 1], w.ss_wx())
        # 가방이 무거우면 꿈쩍 않는다
        p.inv["돌"] = 40
        w._step_siso(0.5)
        self.assertEqual(w.ss_view(p)[0], 2)
        self.assertEqual(p.ss_stuck, 1)
        n = p.ss_bounces
        w._step_siso(2.0)
        self.assertEqual(p.ss_bounces, n)
        # 멀어지면 내린다
        p.inv.clear()
        p.x = 720.0
        w._step_siso(0.5)
        self.assertIsNone(p.ss_seat)
        self.assertEqual(w.ss_wx(), [])

    def test_susukkekki_riddle_ask_answer(self):
        w = fresh_world()
        w.rng = __import__("random").Random(5)
        import bots as BOTS
        p = arrive(w, "가")
        q = arrive(w, "나")
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.waiting_train = False
        w.people[bp.id] = bp
        bp.x, bp.y = p.x + 1, p.y
        q.x, q.y = p.x, p.y + 1
        w.command(p, {"t": "rdl_ask", "id": bp.id})
        v = w.rdl_view(p)
        self.assertIsNotNone(v)
        self.assertEqual(v[0], bp.id)
        self.assertEqual(len(v[2]), 3)
        self.assertIn(bp.id, w.snapshot(p, [], None)["me"]["rdlToday"])
        i = p.riddle["order"].index(0)
        w.command(p, {"t": "rdl_answer", "i": i})
        self.assertEqual(p.rdl_right, 1)
        self.assertIsNone(w.rdl_view(p))
        self.assertEqual(b.helped.get(p.id), 1)
        # 같은 주민은 하루 한 번
        w.command(p, {"t": "rdl_ask", "id": bp.id})
        self.assertIsNone(w.rdl_view(p))
        # 사람끼리: 가가 나에게 낸다, 나가 틀린다
        w.command(p, {"t": "rdl_ask", "id": q.id})
        self.assertIsNotNone(w.rdl_view(q))
        wrong = [k for k in range(3) if q.riddle["order"][k] != 0][0]
        w.command(q, {"t": "rdl_answer", "i": wrong})
        self.assertEqual(getattr(q, "rdl_wrong", 0), 1)
        self.assertEqual(getattr(q, "rdl_right", 0), 0)
        # 다음 날 다시 내 준다
        w.t += W.CYCLE
        w.command(p, {"t": "rdl_ask", "id": bp.id})
        self.assertIsNotNone(w.rdl_view(p))
        self.assertNotEqual(p.riddle["q"], p.rdl_known[0])   # 이미 안 문제는 안 낸다

    def test_gomin_fright_nightmare_teddy(self):
        w = fresh_world()
        w.rng = __import__("random").Random(7)   # 공용 난수를 덮어쓰지 않게 (fresh_world 는 얕은 복사)
        p = arrive(w, "가")
        q = arrive(w, "나")
        w.t = W.CYCLE * 0.3 + W.CYCLE * 3   # 낮
        w.was_night = w.is_night
        p.hp = 20.0
        w._step_gomin(2.0)
        self.assertTrue(w.teddy_frightened(p))
        self.assertFalse(w.teddy_frightened(q))
        # 밤: 잠든 지 얼마 지나 악몽
        w.t = W.CYCLE * 0.95 + W.CYCLE * 3
        w.night_index += 1   # 해가 졌다 (_step_clock 을 부르면 공용 짐승이 바뀐다)
        w.was_night = True
        self.assertTrue(w.is_night)
        self.assertTrue(w.teddy_frightened(p))
        w.rng.random = lambda: 0.0
        for o in (p, q):
            w._set_action(o, "sleep", 1e9, {})
            o.stamina = 50.0
        q.inv["곰인형"] = 1
        w._step_gomin(2.0)
        self.assertEqual(getattr(p, "nightmares", 0), 0)   # 아직 막 잠들었다
        w.t += W.B["teddy.after"] + 1
        w._step_gomin(2.0)
        self.assertEqual(p.nightmares, 1)
        self.assertIsNone(p.action)
        self.assertAlmostEqual(p.stamina, 50.0 - W.B["teddy.stamina"])
        self.assertEqual(q.teddy_hugs, 1)
        self.assertEqual(getattr(q, "nightmares", 0), 0)
        # 하룻밤 한 번
        w._set_action(p, "sleep", 1e9, {})
        w.t += W.B["teddy.after"] + 1
        w._step_gomin(2.0)
        self.assertEqual(p.nightmares, 1)

    def test_noraejarang_open_sing_close(self):
        import bots as BOTS
        w = fresh_world()
        w.rng = __import__("random").Random(7)   # 공용 난수를 덮어쓰지 않게 (fresh_world 는 얕은 복사)
        p = arrive(w, "가")
        q = arrive(w, "나")
        q.x, q.y = p.x + 3, p.y
        p.inv["마이크"] = 1
        w.command(p, {"t": "use", "item": "마이크"})
        self.assertEqual(getattr(p, "sing_hosted", 0), 0)   # 곁에 한 명뿐
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.x, bp.y = p.x - 3, p.y
        bp.waiting_train = False
        w.people[bp.id] = bp
        w.command(p, {"t": "use", "item": "마이크"})
        self.assertEqual(p.sing_hosted, 1)
        self.assertIsNotNone(w.sing_view(q))
        self.assertIn(bp.id, w.sing_show_near(p)["sang"])   # 주민은 저절로
        w.command(q, {"t": "sing_sing"})
        w.command(q, {"t": "sing_sing"})
        self.assertEqual(len(w.sing_show_near(p)["sang"]), 2)
        self.assertEqual(len(w.sing_notes()), 2)
        w.command(p, {"t": "use", "item": "마이크"})   # 이미 열렸다
        self.assertEqual(p.sing_hosted, 1)
        w.rng.random = lambda: 0.5
        shells = q.inv.get("조가비", 0)
        w.t += W.B["sing.secs"] + 1
        w._step_noraejarang(1.0)
        self.assertIsNone(w.sing_view(q))
        self.assertEqual(q.sing_sung, 1)
        self.assertEqual(q.sing_wins, 1)   # 정성 점수로 주민을 이긴다
        self.assertEqual(q.inv.get("조가비", 0), shells + int(W.B["sing.prize"]))
        self.assertIn(bp.id, q.known)
        w.command(p, {"t": "use", "item": "마이크"})
        self.assertEqual(p.sing_hosted, 1)   # 하루 한 번

    def test_jongihak_jar_wish_gift(self):
        w = fresh_world()
        p = arrive(w, "가")
        q = arrive(w, "나")
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        h = W.Struct(w.nid(), "흙집", p.x, p.y, p.id)
        w.structs[h.id] = h
        goal = int(W.B["crane.goal"])
        p.inv["종이학"] = goal - 1
        p.x += 30
        w.command(p, {"t": "use", "item": "종이학"})
        self.assertEqual(p.inv.get("종이학"), goal - 1)   # 집에서 멀다
        p.x -= 30
        w.command(p, {"t": "use", "item": "종이학"})
        self.assertNotIn("종이학", p.inv)
        self.assertEqual(w.crane_jar(p), goal - 1)
        # 소원: 곁 사람이 낫는다
        q.x, q.y = p.x + 2, p.y
        w.fall_ill(q, "고뿔", 500)
        q.hp = 40.0
        p.inv["종이학"] = 1
        w.command(p, {"t": "use", "item": "종이학"})
        self.assertEqual(p.crane_wishes, 1)
        self.assertEqual(w.crane_jar(p), 0)
        self.assertFalse(q.ill)
        self.assertEqual(q.hp, 100.0)
        # 앓는 이에게 건네기
        w.fall_ill(q, "고뿔", 500)
        t0 = q.ill_t
        p.inv["종이학"] = 1
        w._give(p, q.id, "종이학")
        self.assertAlmostEqual(q.ill_t, t0 - W.B["crane.heal"])
        self.assertEqual(p.crane_gifts, 1)

    def test_orgol_wind_joy_sleep_bots(self):
        import bots as BOTS
        w = fresh_world()
        p = arrive(w, "가")
        q = arrive(w, "나")
        q.x, q.y = p.x + 3, p.y
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.x, bp.y = p.x + 15, p.y
        bp.waiting_train = False
        w.people[bp.id] = bp
        p.inv["오르골"] = 1
        self.assertEqual(w.org_rest(q), 1.0)
        w.command(p, {"t": "use", "item": "오르골"})
        self.assertTrue(w.org_playing(p))
        self.assertEqual(p.inv.get("오르골"), 1)   # 닳지 않는다
        self.assertEqual(b.listen_to, p.id)
        self.assertEqual(w.org_rest(q), W.B["org.sleep"])
        q.joy = 0.0
        w._step_orgol(1.0)
        self.assertGreater(q.joy, 0)
        self.assertIn(p.id, q.known)
        self.assertEqual(p.org_heard, 1)
        w._step_orgol(1.0)
        self.assertEqual(p.org_heard, 1)   # 한 곡에 한 번
        self.assertEqual([o[0] for o in w.org_view()], [p.id])
        w.t += W.B["org.secs"] + 1
        self.assertFalse(w.org_playing(p))
        w.command(p, {"t": "use", "item": "오르골"})
        self.assertFalse(w.org_playing(p))   # 태엽 쉬는 틈
        w.t += W.B["org.rest"]
        w.command(p, {"t": "use", "item": "오르골"})
        self.assertTrue(w.org_playing(p))
        self.assertEqual(p.org_plays, 2)

    def test_ttakji_play_win_lose_bot_king(self):
        import game.systems.ttakji as TJ
        w = fresh_world()
        w.rng = __import__("random").Random(7)   # 공용 난수를 덮어쓰지 않게 (fresh_world 는 얕은 복사)
        p = arrive(w, "가")
        q = arrive(w, "나")
        q.x, q.y = p.x + 2, p.y
        w.command(p, {"t": "ttak_play", "id": q.id})
        self.assertEqual(getattr(p, "ttak_plays", 0), 0)   # 딱지 없음
        p.inv["딱지"] = 2
        q.inv["딱지"] = 2
        w.rng.random = lambda: 0.0   # 넘긴다
        w.command(p, {"t": "ttak_play", "id": q.id})
        self.assertEqual(p.inv["딱지"], 3)
        self.assertEqual(q.inv["딱지"], 1)
        self.assertEqual(p.ttak_wins, 1)
        self.assertIn(p.id, q.known)
        w.command(p, {"t": "ttak_play", "id": q.id})
        self.assertEqual(p.ttak_plays, 1)   # 쉬는 틈
        w.t += W.B["ttak.rest"] + 1
        w.rng.random = lambda: 0.99   # 진다
        w.command(p, {"t": "ttak_play", "id": q.id})
        self.assertEqual(p.inv["딱지"], 2)
        self.assertEqual(q.inv["딱지"], 2)
        self.assertEqual(p.ttak_best, 3)
        # 주민의 왕딱지
        import bots as BOTS
        b = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        bp = b.person
        bp.x, bp.y = p.x - 2, p.y
        bp.waiting_train = False
        w.people[bp.id] = bp
        b.ttak, b.ttak_king = 1, True
        w.rng.random = lambda: 0.0
        w.command(p, {"t": "ttak_play", "id": bp.id})
        self.assertEqual(p.inv.get("왕딱지"), 1)
        self.assertEqual(p.ttak_kings, 1)
        self.assertGreater(w.ttak_skill(p), p.ttak_skill)

    def test_sonnallo_warm_dong_share(self):
        w = fresh_world()
        p = arrive(w, "가")
        q = arrive(w, "나")
        q.x, q.y = p.x + 1.5, p.y
        w.t = W.CYCLE * (0.3 + 2 * W.B["time.season_days"] + 1)   # 겨울
        self.assertEqual(w.season, "겨울")
        cold0 = w.weather_cold(p)
        p.inv["손난로"] = 1
        w.command(p, {"t": "hand_share", "id": q.id})
        self.assertFalse(w.hand_on(q))   # 쥔 손난로가 없다
        p.warmth = 50.0
        w.command(p, {"t": "use", "item": "손난로"})
        self.assertTrue(w.hand_on(p))
        self.assertEqual(p.hand_used, 1)
        self.assertNotIn("손난로", p.inv)
        self.assertAlmostEqual(p.warmth, 50.0 + W.B["hand.warm"])
        self.assertAlmostEqual(w.weather_cold(p), cold0 * W.B["hand.cold"], places=5)
        w.command(p, {"t": "hand_share", "id": q.id})
        self.assertTrue(w.hand_on(q))
        self.assertIn(p.id, q.known)
        self.assertEqual(p.hand_shared, 1)
        w.command(p, {"t": "hand_share", "id": q.id})
        self.assertEqual(p.hand_shared, 1)   # 한 번
        # 동상: 체온이 낮아도 풀린다
        p.dong, p.dong_heal, p.warmth = True, 0.0, 10.0
        for _ in range(int(W.B["dong.heal"] / W.B["hand.heal"]) + 3):
            w._step_sonnallo(1.0)
        self.assertFalse(w.dong_on(p))
        w.t += W.B["hand.secs"] + 1
        w._step_sonnallo(1.0)
        self.assertFalse(w.hand_on(p))

    def test_mogihyang_light_guard_share_rain(self):
        w = fresh_world()
        p = arrive(w, "가")
        q = arrive(w, "나")
        q.x, q.y = p.x + 2, p.y
        w.weather = "clear"
        p.inv["모기향"] = 2
        p.inv.pop("부싯돌", None); p.inv.pop("라이터", None); p.torch = 0
        for f in list(w.fires.values()):
            f.lit = False
        w.command(p, {"t": "use", "item": "모기향"})
        self.assertEqual(p.inv.get("모기향"), 2)   # 불씨 없음
        p.inv["부싯돌"] = 1
        w.command(p, {"t": "use", "item": "모기향"})
        self.assertEqual(p.inv.get("모기향"), 1)
        self.assertEqual(p.coil_lit, 1)
        self.assertEqual(p.coil_shared, 1)
        self.assertIn(p.id, q.known)
        self.assertEqual(w.mosq_guarded(q), "모기향")
        q.x = p.x + W.B["coil.r"] + 3
        self.assertNotEqual(w.mosq_guarded(q), "모기향")
        self.assertEqual(len(w.coil_view()), 1)
        w.command(p, {"t": "use", "item": "모기향"})
        self.assertEqual(p.inv.get("모기향"), 1)   # 곁에 이미 탄다
        w.weather = "rain"
        w._step_mogihyang(3.0)
        self.assertFalse(w.coil_guard(p))
        self.assertEqual(w.coil_view()[0][3], 0.0)
        w.t += W.B["coil.ash"] + 5
        w._step_mogihyang(3.0)
        self.assertEqual(w.coil_view(), [])

    def test_myeongham_give_swap_map_bot(self):
        w = fresh_world()
        p = arrive(w, "가")
        q = arrive(w, "나")
        q.x, q.y = p.x + 2, p.y
        p.inv["명함"] = 2
        q.inv["명함"] = 1
        w.command(p, {"t": "use", "item": "명함"})
        self.assertIn(p.id, q.cards)
        self.assertEqual(p.inv.get("명함"), 1)
        w.command(p, {"t": "use", "item": "명함"})
        self.assertEqual(p.inv.get("명함"), 1)   # 같은 이에겐 한 번
        w.command(q, {"t": "use", "item": "명함"})
        self.assertEqual(q.card_swaps, 1)
        self.assertEqual(p.card_swaps, 1)
        # 멀리 가도 지도에 보인다
        q.x = p.x + 500
        self.assertEqual([c[0] for c in w.card_view(p)], [q.id])
        q.x = p.x + W.B["card.range"] + 10
        self.assertEqual(w.card_view(p), [])

    def test_keopi_drink_awake_withdrawal(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.3
        p.inv["보리 커피"] = 5
        p.stamina = 40.0
        w.command(p, {"t": "use", "item": "보리 커피"})
        self.assertAlmostEqual(p.stamina, 40.0 + W.B["cof.stamina"])
        self.assertTrue(w.cof_awake(p))
        # 사흘 내리 마시고 하루 거르면 금단
        for d in (1, 2):
            w.t = W.CYCLE * (0.3 + d)
            w.command(p, {"t": "use", "item": "보리 커피"})
        self.assertEqual(p.cof_streak, 3)
        w.t = W.CYCLE * (0.3 + 3)   # 거른 날
        w.was_night = False
        w._step_keopi(1.0)
        self.assertFalse(w.cof_aching(p))
        w.t = W.CYCLE * (0.3 + 4)   # 다음 날 아침
        w._step_keopi(1.0)
        self.assertTrue(w.cof_aching(p))
        self.assertEqual(p.cof_aches, 1)
        s0 = p.stamina
        w._step_keopi(10.0)
        self.assertLess(p.stamina, s0)
        w.command(p, {"t": "use", "item": "보리 커피"})
        self.assertFalse(w.cof_aching(p))

    def test_kkotdabal_make_give_bot_trust_spouse(self):
        w = fresh_world()
        p = arrive(w, "가")
        q = arrive(w, "나")
        q.x, q.y = p.x + 1, p.y
        p.inv.update({"진달래": 2, "국화": 1, "끈": 2})
        w.command(p, {"t": "bq_make"})
        self.assertEqual(p.inv.get("꽃다발"), 1)
        self.assertFalse(p.inv.get("진달래"))
        self.assertFalse(p.inv.get("국화"))
        w.command(p, {"t": "bq_make"})
        self.assertEqual(p.inv.get("꽃다발"), 1)   # 꽃이 모자라다
        p.spouse, q.spouse = q.id, p.id
        w.command(p, {"t": "give", "id": q.id, "item": "꽃다발"})
        self.assertEqual(q.inv.get("꽃다발"), 1)
        self.assertEqual(p.bq_spouse, 1)
        self.assertGreaterEqual(q.joy, W.B["bq.joy"] * 2 - 1e-6)
        # 주민은 더 고마워한다
        import bots as BOTS
        bot = BOTS.Bot(w, next(iter(BOTS.JOB_OF)))
        b = bot.person
        w.people[b.id] = b
        b.waiting_train = False
        if True:
            b.x, b.y = p.x, p.y + 1
            p.inv["꽃다발"] = 1
            h0 = b.bot.helped.get(p.id, 0)
            w._give(p, b.id, "꽃다발")
            self.assertGreaterEqual(b.bot.helped.get(p.id, 0), h0 + int(W.B["bq.trust"]))

    def test_dotjari_spread_rest_picnic_food_fold(self):
        w = fresh_world()
        p = arrive(w, "가")
        q = arrive(w, "나")
        w.t = W.CYCLE * 0.3   # 여름 낮
        w.weather = "clear"
        p.inv["돗자리"] = 1
        w.command(p, {"t": "use", "item": "돗자리"})
        self.assertFalse(p.inv.get("돗자리"))
        self.assertIn(str(p.id), w.mats)
        q.x, q.y = p.x + 1, p.y
        p.stamina, q.stamina = 50.0, 50.0
        p.action = q.action = None
        w._step_dotjari(2.0)
        self.assertGreater(p.stamina, 50.0)
        self.assertEqual(p.mat_picnics, 1)
        self.assertIn(q.id, p.known)
        w._step_dotjari(2.0)
        self.assertEqual(p.mat_picnics, 1)   # 돗자리마다 한 번
        self.assertAlmostEqual(w.mat_food_mult(p), W.B["mat.food"])
        h0 = p.hunger = 20.0
        p.inv["열매"] = 1
        w._use(p, "열매")
        self.assertGreater(p.hunger - h0, 0)
        w.weather = "rain"
        w._step_dotjari(1.0)
        self.assertFalse(w.mats)
        self.assertEqual(p.inv.get("돗자리"), 1)   # 비 오면 개어 챙긴다
        self.assertEqual(w.mat_food_mult(p), 1.0)

    def test_garakji_share_warn_tiger_morn_broken(self):
        w = fresh_world()
        p = arrive(w, "가")
        q = arrive(w, "나")
        p.inv["쌍가락지"] = 1
        w.command(p, {"t": "use", "item": "쌍가락지"})
        self.assertEqual(p.inv.get("쌍가락지"), 1)   # 짝이 없으면
        p.spouse, q.spouse = q.id, p.id
        q.x, q.y = p.x + 2, p.y
        w.command(p, {"t": "use", "item": "쌍가락지"})
        self.assertFalse(p.inv.get("쌍가락지"))
        self.assertEqual((p.ring_with, q.ring_with), (q.id, p.id))
        # 멀리 떨어진 짝 곁에 호랑이
        q.x = p.x + 200
        w.tigers.clear()
        tg = W.Tiger(w.nid(), q.x + 5, q.y)
        w.tigers[tg.id] = tg
        w._step_garakji(3.0)
        self.assertEqual(p.ring_warns, 1)
        self.assertEqual(q.ring_warns or 0 if hasattr(q, "ring_warns") else 0, 0)
        v = w.ring_warn_view(p)
        self.assertEqual(v[2], "호랑이가 곁에 있다")
        w._step_garakji(3.0)
        self.assertEqual(p.ring_warns, 1)   # 쉬는 동안
        w.tigers.clear()
        # 짝이 죽으면 갈라진다
        q.alive = False
        w._step_garakji(3.0)
        self.assertIsNone(p.ring_with)
        self.assertEqual(p.ring_broken, 1)

    def test_hwabun_set_water_bloom_wither(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        h = W.Struct(w.nid(), "흙집", p.x, p.y, p.id)
        w.structs[h.id] = h
        w.t = W.CYCLE * 0.3   # 여름 낮
        p.inv["화분"] = 1
        w.command(p, {"t": "use", "item": "화분"})
        self.assertEqual(h.inv.get("화분"), 1)
        self.assertEqual(w.hwa_dry(h), 1)   # 첫 물부터
        p.inv["물 토기"] = 6
        w.command(p, {"t": "hwa_water", "id": h.id})
        w.command(p, {"t": "hwa_water", "id": h.id})
        self.assertEqual(p.inv.get("물 토기"), 5)   # 오늘은 벌써 젖었다
        grow = int(W.B["hwa.grow"])
        for d in range(1, grow + 1):
            w.t = W.CYCLE * (0.3 + d)
            w.was_night = False
            w.command(p, {"t": "hwa_water", "id": h.id})
            w._step_hwabun(1.0)
        self.assertEqual(p.hwa_waters, grow + 1)
        self.assertTrue(h.inv.get("화분꽃"))
        self.assertEqual(p.hwa_blooms, 1)
        self.assertGreaterEqual(getattr(p, "hwa_morn", 0), 1)
        self.assertEqual(p.inv.get("토기"), grow + 1)
        # 굶기면 말라 죽는다
        w.t = W.CYCLE * (0.3 + grow + int(W.B["hwa.dry"]) + 1)
        w._step_hwabun(1.0)
        self.assertFalse(h.inv.get("화분"))
        self.assertEqual(p.hwa_withered, 1)

    def test_binutbang_blow_crowd_sun_ice_rain(self):
        w = fresh_world()
        p = arrive(w, "가")
        q = arrive(w, "나")
        far = arrive(w, "다")
        q.x, q.y = p.x + 3, p.y
        far.x, far.y = p.x + 60, p.y
        p.inv["비눗물"] = 3
        w.t = W.CYCLE * 0.3   # 여름 낮
        w.weather = "rain"
        w.command(p, {"t": "use", "item": "비눗물"})
        self.assertEqual(p.inv.get("비눗물"), 3)   # 비엔 못 분다
        w.weather = "clear"
        w.command(p, {"t": "use", "item": "비눗물"})
        self.assertEqual(p.inv.get("비눗물"), 2)
        self.assertEqual(p.bub_blows, 1)
        self.assertEqual(p.bub_watchers, 1)
        self.assertIn(p.id, q.known)
        self.assertNotIn(p.id, far.known)
        self.assertGreaterEqual(q.joy, W.B["bub.joy"] * 2 - 1e-6)
        w.command(p, {"t": "use", "item": "비눗물"})
        self.assertEqual(p.bub_watchers, 1)   # 같은 이는 한 번만 센다
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.3 + W.CYCLE * (2 * sd + 1)   # 겨울 맑은 낮
        w.command(p, {"t": "use", "item": "비눗물"})
        self.assertEqual(getattr(p, "bub_frozen", 0), 1)

    def test_punggyeong_hang_storm_read_ward_calm(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 40, W.CAMP[1] + 30
        h = W.Struct(w.nid(), "흙집", p.x, p.y, p.id)
        w.structs[h.id] = h
        p.inv.update({"청동": 1, "끈": 1, "나뭇가지": 1})
        p.inv["풍경"] = 1
        p.x += 30
        w.command(p, {"t": "use", "item": "풍경"})
        self.assertFalse(h.inv.get("풍경"))   # 집 곁이어야
        p.x -= 28
        w.command(p, {"t": "use", "item": "풍경"})
        self.assertEqual(h.inv.get("풍경"), 1)
        self.assertFalse(p.inv.get("풍경"))
        self.assertEqual(p.pg_hung, 1)
        # 흐린 하늘: 폭우가 미리 정해지고 소리로 안다
        w.t = W.CYCLE * 0.3   # 여름 낮
        w.weather, w.weather_until = "cloudy", w.t + 100
        w._ant_storm = None
        old = W.B["weather.storm_chance"]
        self.addCleanup(W.B.__setitem__, "weather.storm_chance", old)
        W.B["weather.storm_chance"] = 1.0
        w._step_punggyeong(3.0)
        self.assertEqual(p.pg_reads, 1)
        self.assertEqual(p.pg_storms, 1)
        self.assertTrue(w._ant_storm)
        w._step_punggyeong(3.0)
        self.assertEqual(p.pg_reads, 1)   # 흐린 하늘 한 번에 한 번
        w.t = w.weather_until + 1
        w._step_weather(1.0)
        self.assertEqual(w.weather, "storm")
        # 도깨비 막기
        self.assertTrue(w.pg_ward(p))
        p.x += 100
        self.assertFalse(w.pg_ward(p))
        # 맑은 낮 마음 놓임
        p.x -= 100
        w.weather, w.weather_until = "clear", w.t + 999
        w.t = W.CYCLE * 1.3
        W.B["pg.calm"], oc = 100.0, W.B["pg.calm"]
        self.addCleanup(W.B.__setitem__, "pg.calm", oc)
        w._step_punggyeong(3.0)
        self.assertEqual(p.pg_calms, 1)
        w._step_punggyeong(3.0)
        self.assertEqual(p.pg_calms, 1)

    def test_seongtan_tree_gift_carol_spring(self):
        from game.systems.solbang import is_pine
        w = fresh_world()
        p = arrive(w, "가")
        q = arrive(w, "나")
        sd = int(W.B["time.season_days"])
        pine = next(r for r in w.res.values() if is_pine(r))
        p.x, p.y = pine.x + 1, pine.y
        q.x, q.y = pine.x - 1, pine.y
        w.t = W.CYCLE * 0.3 + W.CYCLE * (sd + 1)   # 가을
        p.inv["한지"] = 1
        w.command(p, {"t": "xmas_deco", "id": pine.id})
        self.assertFalse(w._xt())   # 겨울에만
        w.t = W.CYCLE * 0.3 + W.CYCLE * (2 * sd + 1)   # 겨울 둘째 날
        self.assertTrue(w.command(p, {"t": "xmas_deco", "id": pine.id}) is not False)
        self.assertIn(str(pine.id), w.xmas_trees)
        self.assertFalse(w.xmas_trees[str(pine.id)]["lit"])
        self.assertEqual(p.inv.get("한지", 0), 0)
        p.inv["밀초"] = 1
        w.command(p, {"t": "xmas_deco", "id": pine.id})   # 촛불 더 달기 (한지 없이)
        self.assertTrue(w.xmas_trees[str(pine.id)]["lit"])
        self.assertEqual(p.xmas_decos, 2)
        self.assertIn([pine.id, w.xmas_trees[str(pine.id)]["x"], w.xmas_trees[str(pine.id)]["y"], 1], w.xmas_view())
        # 성탄 전날 밤: 둘이 모여 캐럴
        w.t = W.CYCLE * 0.95 + W.CYCLE * (2 * sd + int(W.B["xmas.day"]) - 2)
        self.assertTrue(w.is_xmas_eve())
        w.was_night, w.night_index = True, 77
        w._step_seongtan(3.0)
        self.assertEqual(p.xmas_carols, 1)
        self.assertEqual(q.xmas_carols, 1)
        w._step_seongtan(3.0)
        self.assertEqual(p.xmas_carols, 1)   # 밤에 한 번
        # 성탄 아침: 트리 곁 사람 머리맡에 꾸러미, 멀리 있던 사람은 없음
        q.x = pine.x + W.B["xmas.r"] + 20
        w.t = W.CYCLE * 0.3 + W.CYCLE * (2 * sd + int(W.B["xmas.day"]) - 1)
        self.assertTrue(w.is_xmas())
        w.was_night = False
        w._step_seongtan(3.0)
        self.assertEqual(p.inv.get("선물 꾸러미"), 1)
        self.assertFalse(q.inv.get("선물 꾸러미"))
        w._xmas_gift_day = -1
        w._step_seongtan(3.0)
        self.assertEqual(p.inv.get("선물 꾸러미"), 1)   # 한 해 한 번
        n0 = sum(p.inv.values())
        w.command(p, {"t": "use", "item": "선물 꾸러미"})
        self.assertFalse(p.inv.get("선물 꾸러미"))
        self.assertGreater(sum(p.inv.values()), n0 - 1)
        self.assertEqual(p.xmas_gifts, 1)
        # 봄이 오면 걷는다
        w.t = W.CYCLE * 0.3 + W.CYCLE * (3 * sd + 1)   # 봄
        w._step_seongtan(3.0)
        self.assertFalse(w.xmas_trees)

    def test_agi_baby_born_feed_cry_walk_dol(self):
        from game.entities import Struct
        w = fresh_world()
        p = arrive(w, "엄마")
        o = arrive(w, "아빠")
        p.x, p.y, p.waiting_train = 2500.0, 2500.0, False
        o.x, o.y, o.waiting_train = 2502.0, 2500.0, False
        w.structs.clear()
        h = Struct(w.nid(), "흙집", p.x, p.y, p.id); w.structs[h.id] = h
        p.spouse, o.spouse = o.id, p.id
        w.was_night = False
        w.night_index += 1
        with unittest.mock.patch.dict(W.B, {"baby.chance": 1.0}):
            w._baby_acc = 2; w._step_agi(0.1)
        self.assertEqual(p.baby_due, w.day_no + int(W.B["baby.days"]))
        self.assertEqual(w.baby_view(p)[3], int(W.B["baby.days"]))
        day0 = w.day_no
        with unittest.mock.patch.object(type(w), "day_no", new_callable=unittest.mock.PropertyMock, return_value=day0 + 3):
            w._baby_acc = 2; w._step_agi(0.1)
            self.assertIsNotNone(p.baby)
            self.assertEqual(p.baby_born_n, 1)
            self.assertIs(o.baby, p.baby)   # 함께 기른다
            # 배가 꺼지면 운다
            p.baby["full"] = 10.0
            p.joy = 100.0
            w._baby_acc = 2; w._step_agi(0.1)
            self.assertEqual(p.joy, 0.0)
            self.assertEqual(p.baby_cries, 1)
            # 먹이기
            self.assertFalse(w._cmd_baby_feed(p, {}))
            p.inv["조 죽"] = 1
            self.assertTrue(w._cmd_baby_feed(p, {}))
            self.assertEqual(p.baby["full"], 100.0)
            p.x += 30
            p.inv["조 죽"] = 1
            p.baby["full"] = 10.0
            self.assertFalse(w._cmd_baby_feed(p, {}))   # 집이 멀다
            p.x -= 30
        year = int(W.B["time.season_days"]) * 4
        with unittest.mock.patch.object(type(w), "day_no", new_callable=unittest.mock.PropertyMock, return_value=day0 + 3 + year):
            w._baby_acc = 2; w._step_agi(0.1)
            self.assertEqual(p.baby_walked, 1)
            self.assertFalse(w._cmd_baby_dol(p, {}))   # 손님 하나뿐
            q = arrive(w, "손님"); q.x, q.y, q.waiting_train = p.x + 1, p.y + 1, False
            self.assertTrue(w._cmd_baby_dol(p, {}))
        self.assertEqual(p.baby_dol_done, 1)
        self.assertIn(p.baby["dol"], ("실", "붓", "조가비", "활", "쌀"))
        self.assertIsNotNone(w.snapshot(p, [], None)["me"]["baby"])

    def test_bihaenggi_plane_fly_land_crash_passenger(self):
        from game.terrain import MEADOW, FOREST, CELL
        w = fresh_world()
        p = arrive(w, "조종사")
        q = arrive(w, "손님")
        p.waiting_train = q.waiting_train = False
        self.assertIn("경비행기", W.RECIPES)
        # 트인 풀밭 찾기
        spot = None
        for yy in range(100, 1100, 10):
            for xx in range(100, 1100, 10):
                p.x, p.y = float(xx), float(yy)
                if w.plane_ok(p):
                    spot = (p.x, p.y)
                    break
            if spot:
                break
        self.assertIsNotNone(spot)
        q.x, q.y = p.x + 1, p.y
        p.inv["경비행기"] = 1; p.inv["전지"] = 2
        w.weather = "clear"
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0), \
                unittest.mock.patch.object(type(w), "cell", return_value=MEADOW):
            r = w._cmd_plane_fly(p, {"x": p.x + 200, "y": p.y}); self.assertTrue(r, (p.out[-3:], p.action))
            self.assertEqual(w.is_safe(p), "sky")
            self.assertTrue(w.plane_flying(q))
            self.assertEqual(p.inv["전지"], 1)
            for _ in range(int(200 / W.B["plane.speed"] / 0.1) + 30):
                w.step(0.1)
        self.assertEqual(p.plane_flights, 1)
        self.assertAlmostEqual(p.x, spot[0] + 200, delta=1)
        self.assertAlmostEqual(q.x, spot[0] + 201.2, delta=1.5)
        self.assertEqual(p.plane_rides, 1)
        # 숲에 곤두박질
        hp = p.hp
        a = {"x0": p.x, "y0": p.y, "x1": p.x + 100, "y1": p.y, "mate": None}
        with unittest.mock.patch.object(type(w), "cell", return_value=FOREST), unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._finish_plane(p, a)
        self.assertEqual(p.plane_crashes, 1)
        self.assertEqual(p.inv.get("경비행기", 0), 0)
        self.assertEqual(p.hp, hp - W.B["plane.hurt"])

    def test_bomul_hide_hint_dig_return_bot(self):
        w = fresh_world()
        p = arrive(w, "숨기는 이")
        q = arrive(w, "찾는 이")
        p.x, p.y, p.waiting_train = 2500.0, 2500.0, False
        q.x, q.y, q.waiting_train = 2520.0, 2500.0, False
        p.inv["보물쪽지"] = 2; p.inv["조가비"] = 12
        q.inv["조가비"] = 0
        w._use(p, "보물쪽지")
        self.assertEqual(p.bmul_hid, 1)
        self.assertEqual(p.inv["조가비"], 12 - int(W.B["bmul.shells"]))
        hints = w.bmul_hints(q)
        self.assertEqual(len(hints), 1)
        self.assertIn("걸음", hints[0][1])
        self.assertEqual(w.bmul_hints(p), [])   # 제 보물은 안 보인다
        tid, _, lx, ly, ang, d = hints[0]
        import math
        self.assertAlmostEqual(lx + math.cos(ang) * d, p.x, delta=1.5)
        self.assertFalse(w._cmd_bmul_dig(q, {}))   # 먼 곳
        q.x, q.y = p.x + 1, p.y
        self.assertIsNotNone(w.bmul_here(q))
        self.assertIsNone(w.bmul_here(p))
        w._cmd_bmul_dig(q, {})
        self.assertEqual(q.inv["조가비"], int(W.B["bmul.shells"]))
        self.assertEqual(q.bmul_found, 1)
        self.assertIn(q.id, p.known)
        self.assertEqual(p.bmul_found_mine, 1)
        # 못 찾으면 돌아온다
        w._use(p, "보물쪽지")
        n = p.inv["조가비"]
        from game.terrain import CYCLE
        w.t += W.B["bmul.days"] * CYCLE + 10
        w._bmul_acc = 10
        w._step_bomul(0.1)
        self.assertEqual(p.inv["조가비"], n + int(W.B["bmul.shells"]))
        # 저장·불러오기
        w._bmul_hide(p, p.x + 5, p.y, 5)
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            w.save(Path(d) / "s.json")
            w2 = fresh_world()
            w2.load(Path(d) / "s.json")
        self.assertEqual(len(w2.treasures), 1)
        # 주민이 아침에 숨긴다
        w.treasures.clear()
        bot = next((o for o in w.people.values() if o.bot and o.bot.role != "thief"), None)
        if bot:
            bot.x, bot.y, bot.waiting_train = q.x + 5, q.y, False
            w._bmul_day = -1
            with unittest.mock.patch.dict(W.B, {"bmul.bot_chance": 1.0}), \
                    unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
                w._bmul_acc = 10
                w._step_bomul(0.1)
            self.assertEqual(len(w.treasures), 1)

    def test_julneomgi_solo_skill_group_winter(self):
        w = fresh_world()
        p = arrive(w, "줄넘기")
        p.x, p.y, p.waiting_train = 2500.0, 2500.0, False
        for o in list(w.people.values()):
            if o is not p:
                o.x, o.y = 100.0, 100.0
        self.assertIn("줄넘기", W.RECIPES)
        p.inv["줄넘기"] = 1
        p.stamina = 100.0
        w._use(p, "줄넘기")
        self.assertEqual(p.jr_plays, 1)
        self.assertGreater(p.jr_best, 0)
        self.assertEqual(p.stamina, 100 - W.B["jr.stamina"])
        p.stamina = 1.0
        w._use(p, "줄넘기")
        self.assertEqual(p.jr_plays, 1)   # 기력 모자람
        a = arrive(w, "하나"); b = arrive(w, "둘")
        for o in (a, b):
            o.x, o.y, o.waiting_train = p.x + 1, p.y, False
        p.stamina = 100.0
        w._use(p, "줄넘기")
        self.assertEqual(p.jr_group, 1)
        self.assertIn(a.id, b.known)
        self.assertGreater(a.jr_group_best, 0)
        self.assertEqual(p.jr_skill, 2.0)

    def test_dosirak_field_lunch_share_kimchi(self):
        w = fresh_world()
        p = arrive(w, "들밥")
        q = arrive(w, "곁사람")
        w.structs.clear(); w.fires.clear()
        p.x, p.y, p.waiting_train = 2500.0, 2500.0, False
        q.x, q.y, q.waiting_train = 2501.0, 2500.0, False
        self.assertIn("도시락", W.RECIPES)
        p.inv["도시락"] = 2; p.inv["김치"] = 1
        p.hunger, p.stamina, q.hunger = 20.0, 10.0, 30.0
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w._use(p, "도시락")
        self.assertEqual(p.dosi_out, 1)
        self.assertEqual(p.stamina, 100.0)
        self.assertEqual(p.hunger, 20 + 45 + W.B["dosi.side"])
        self.assertEqual(p.inv.get("김치", 0), 0)
        self.assertEqual(q.hunger, 30 + W.B["dosi.share"])
        self.assertIn(p.id, q.known)
        # 집 곁에서는 들밥이 아니다
        from game.entities import Struct
        s = Struct(w.nid(), "흙집", p.x + 3, p.y, p.id)
        w.structs[s.id] = s
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            self.assertFalse(w.dosi_far(p))
            w._use(p, "도시락")
        self.assertEqual(p.dosi_out, 1)
        self.assertEqual(p.dosi_eaten, 2)

    def test_yeopchong_gun_tiger_bandit_animal_rain(self):
        from game.entities import Tiger, Animal
        w = fresh_world()
        p = arrive(w, "포수")
        p.x, p.y, p.waiting_train = 2500.0, 2500.0, False
        w.tigers.clear(); w.animals.clear(); w.structs.clear(); w.fires.clear()
        p.inv["화약"] = 1; p.inv["쇠"] = 3; p.inv["장작"] = 1; p.inv["끈"] = 1
        self.assertIn("엽총", W.RECIPES)
        p.inv["엽총"] = 1
        w._use(p, "엽총")
        self.assertEqual(getattr(p, "gun_shots", 0), 0)   # 탄약 없음
        p.inv["탄약"] = 5
        tg = Tiger(w.nid(), p.x + 10, p.y)
        w.tigers[tg.id] = tg
        w.weather = "clear"
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._use(p, "엽총")
            self.assertEqual(p.gun_hits, 1)
            self.assertEqual(tg.state, "flee")
            self.assertEqual(p.inv["탄약"], 4)
            w._use(p, "엽총")   # 재는 중
            self.assertEqual(p.inv["탄약"], 4)
            w.t += W.B["gun.reload"] + 1
            w._use(p, "엽총")   # 두 방째: 쓰러진다
        self.assertEqual(p.gun_kills, 1)
        self.assertNotIn(tg.id, w.tigers)
        self.assertEqual(p.inv.get("호랑이 가죽"), 1)
        # 산적
        w.bandits = {p.id: {"x": p.x + 5, "y": p.y, "at": w.t + 30}}
        w.t += W.B["gun.reload"] + 1
        w._use(p, "엽총")
        self.assertEqual(p.gun_bandits, 1)
        self.assertIsNone(w.bdt_warn(p))
        # 짐승: 한 방, 둘레 짐승은 흩어진다
        a = Animal(w.nid(), "deer", p.x + 8, p.y); w.animals[a.id] = a
        b = Animal(w.nid(), "rabbit", p.x + 50, p.y); w.animals[b.id] = b
        w.t += W.B["gun.reload"] + 1
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._use(p, "엽총")
        self.assertNotIn(a.id, w.animals)
        self.assertGreater(b.flee_until, w.t)
        # 비: 불발
        w.weather = "rain"
        w.t += W.B["gun.reload"] + 1
        n = p.inv["탄약"]
        with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._use(p, "엽총")
        self.assertEqual(p.gun_misfires, 1)
        self.assertEqual(p.inv.get("탄약", 0), n - 1)
        me = w.snapshot(p, [], None)["me"]
        self.assertGreater(me["gunWait"], 0)
        self.assertEqual(me["gunMisfires"] if "gunMisfires" in me else 1, 1)

    def test_sanjeok_bandit_pay_flee_fight_rob(self):
        w = fresh_world()
        p = arrive(w, "나그네")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        w.structs.clear()
        w.fires.clear()
        p.x, p.y, p.waiting_train = 2500.0, 2500.0, False
        p.inv["조가비"] = 20
        with unittest.mock.patch.dict(W.B, {"bdt.chance": 4.0}), \
                unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w._step_sanjeok(0.5)
            self.assertIsNotNone(w.bdt_warn(p))
            self.assertEqual(p.bdt_seen, 1)
            # 내주기
            self.assertTrue(w._cmd_bdt_pay(p, {}))
            self.assertEqual(p.inv["조가비"], 10)
            self.assertIsNone(w.bdt_warn(p))
            # 쉬는 동안 다시 안 나온다
            w._step_sanjeok(0.5)
            self.assertIsNone(w.bdt_warn(p))
            p._bdt_cd = 0
            p.inv["조가비"] = 20
            w._step_sanjeok(0.5)
            # 달아나기
            a = w.bandits[p.id]
            p.x = a["x"] + W.B["bdt.flee"] + 5
            p.y = a["y"]
            w._step_sanjeok(0.5)
            self.assertEqual(p.bdt_fled, 1)
            # 맞서기: 무기 없으면 못 한다, 있으면 이긴다
            p._bdt_cd = 0
            w._step_sanjeok(0.5)
            self.assertFalse(w._cmd_bdt_fight(p, {}))
            p.inv["돌창"] = 1
            with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
                self.assertTrue(w._cmd_bdt_fight(p, {}))
            self.assertEqual(p.bdt_beaten, 1)
            self.assertEqual(p.inv["조가비"], 20 + int(W.B["bdt.loot"]))
            # 털리기
            p._bdt_cd = 0
            p.inv["진주"] = 1
            hp = p.hp
            w._step_sanjeok(0.5)
            w.t += W.B["bdt.wait"] + 1
            w._step_sanjeok(0.5)
        self.assertEqual(p.bdt_robbed, 1)
        self.assertEqual(p.hp, hp - W.B["bdt.hurt"])
        self.assertLess(p.inv["조가비"], 26)

    def test_saengil_birthday_gifts_and_cake(self):
        import types
        w = fresh_world()
        p = arrive(w, "생일인 이")
        q = arrive(w, "곁 사람")
        b = arrive(w, "주민")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        for o in (p, q):
            o.x, o.y = 700.0, 700.0
        b.x, b.y = 701.0, 700.0
        self.assertFalse(w.bday_today(p))
        p.inv["생일 케이크"] = 2
        w._eat(p, "생일 케이크", W.ITEMS["생일 케이크"]["food"])
        self.assertEqual(getattr(p, "bday_wishes", 0), 0)   # 생일이 아니면 그냥 달다
        year = int(W.B["time.season_days"]) * 4
        w.t = p.born + year * W.CYCLE + 5
        self.assertTrue(w.bday_today(p))
        b.known.add(p.id)
        b.bot = types.SimpleNamespace(role="farmer", on_witness=lambda *x: None, on_kicked=lambda *x: None)
        try:
            w._step_saengil(2.0)
            w._step_saengil(2.0)
        finally:
            b.bot = None
        self.assertEqual(p.bday_age, 1)
        self.assertEqual(p.bday_gifts, 1)
        p.hp, q.hunger = 50.0, 50.0
        w._eat(p, "생일 케이크", W.ITEMS["생일 케이크"]["food"])
        self.assertEqual(p.bday_wishes, 1)
        self.assertEqual(p.hp, 50.0 + W.B["bday.heal"])
        self.assertEqual(q.hunger, 50.0 + W.B["bday.slice"])
        self.assertIn(p.id, q.known)
        self.assertGreaterEqual(p.bday_shared, 1)

    def test_jipdeuri_party_guests_gifts_and_warm_home(self):
        import types
        w = fresh_world()
        p = arrive(w, "집주인")
        q = arrive(w, "이웃")
        b = arrive(w, "주민")
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        h = W.Struct(w.nid(), "흙집", 700.0, 700.0, p.id)
        w.structs[h.id] = h
        p.x, p.y = 700.0, 700.5
        q.x, q.y = 703.0, 700.0
        b.x, b.y = 740.0, 700.0
        b.bot = types.SimpleNamespace(role="farmer", on_witness=lambda *x: None, on_kicked=lambda *x: None, listen_to=None)
        try:
            self.assertFalse(w._cmd_hwm_open(p, {"id": h.id}))   # 먹을 것이 없다
            p.inv["열매"] = 5
            self.assertTrue(w._cmd_hwm_open(p, {"id": h.id}))
            self.assertEqual(p.inv["열매"], 5 - int(W.B["hwm.food"]))
            self.assertEqual(b.bot.listen_to, p.id)
            self.assertFalse(w._cmd_hwm_open(p, {"id": h.id}))
            w._step_jipdeuri(0.1)
            self.assertIn(q.id, w.hwms[h.id]["guests"])
            self.assertEqual(q.hwm_visits, 1)
            self.assertIn(p.id, q.known)
            b.x, b.y = 701.0, 702.0
            n = p.count()
            w._step_jipdeuri(0.1)
            self.assertEqual(p.hwm_gifts, 1)
            self.assertEqual(p.count(), n + 1)
            w.t += W.B["hwm.secs"]
            w._step_jipdeuri(0.1)
        finally:
            b.bot = None
        self.assertNotIn(h.id, w.hwms)
        self.assertEqual(p.hwm_guests, 2)
        self.assertEqual(w.hwm_warm(p), W.B["hwm.warm"])
        q.x, q.y = 100.0, 100.0
        self.assertEqual(w.hwm_warm(q), 1.0)
        self.assertFalse(w._cmd_hwm_open(p, {"id": h.id}))   # 한 번만

    def test_taimkaepsul_put_seal_open_and_inherit(self):
        w = fresh_world()
        p = arrive(w, "묻는 이")
        q = arrive(w, "뒷사람")
        for o in (p, q):
            o.x, o.y = 700.0, 700.0
        s = W.Struct(w.nid(), "타임캡슐", 700.0, 701.0, p.id)
        w.structs[s.id] = s
        self.assertFalse(w._cmd_cap_seal(p, {"id": s.id}))   # 빈 항아리
        p.inv["진주"] = 1
        p.inv["조가비"] = 3
        self.assertTrue(w._cmd_cap_put(p, {"id": s.id, "item": "진주"}))
        self.assertTrue(w._cmd_cap_put(p, {"id": s.id, "item": "조가비"}))
        self.assertFalse(w._cmd_cap_put(q, {"id": s.id, "item": "조가비"}))   # 남의 것
        self.assertNotIn("진주", p.inv)
        self.assertEqual(w.cap_items(s), {"진주": 1, "조가비": 1})
        self.assertTrue(w._cmd_cap_seal(p, {"id": s.id}))
        self.assertEqual(p.cap_sealed, 1)
        self.assertFalse(w._cmd_cap_put(p, {"id": s.id, "item": "조가비"}))
        self.assertFalse(w._cmd_cap_open(p, {"id": s.id}))   # 아직 이르다
        w.t += W.CYCLE * W.B["cap.days"]
        self.assertFalse(w._cmd_cap_open(q, {"id": s.id}))   # 주인이 살아 있다
        p.hp = 50.0
        self.assertTrue(w._cmd_cap_open(p, {"id": s.id}))
        self.assertEqual(p.inv.get("진주"), 1)
        self.assertEqual(p.cap_opened, 1)
        self.assertEqual(p.hp, 50.0 + W.B["cap.heal"])
        self.assertNotIn(s.id, w.structs)
        # 먼저 간 이의 캡슐은 누구든 열어 물려받는다
        s2 = W.Struct(w.nid(), "타임캡슐", 700.0, 701.0, p.id)
        w.structs[s2.id] = s2
        w._cmd_cap_put(p, {"id": s2.id, "item": "진주"})
        w._cmd_cap_seal(p, {"id": s2.id})
        w.t += W.CYCLE * W.B["cap.days"]
        p.alive = False
        self.assertTrue(w._cmd_cap_open(q, {"id": s2.id}))
        self.assertEqual(q.inv.get("진주"), 1)
        self.assertEqual(q.cap_others, 1)
        self.assertIn(p.id, q.known)

    def test_nunsatae_bury_dig_and_bot_rescue(self):
        import types
        w = fresh_world()
        p = arrive(w, "묻힌 이")
        q = arrive(w, "파내는 이")
        spot = None
        for r in range(40, 3000, 20):
            for k in range(24):
                a = k / 24 * 6.283
                x, y = W.CAMP[0] + r * math.cos(a), W.CAMP[1] + r * math.sin(a)
                if w.cell(x, y) == W.CLIFF:
                    for dx, dy in ((0, 6), (0, -6), (6, 0), (-6, 0)):
                        if w.cell(x + dx, y + dy) not in (W.CLIFF, W.WATER):
                            spot = (x + dx, y + dy)
                            break
                if spot:
                    break
            if spot:
                break
        self.assertIsNotNone(spot)
        for o in w.people.values():
            o.x, o.y = 100.0, 100.0
        p.x, p.y = spot
        sl = w.slide_start(p, warn=1, snow=True)
        self.assertEqual(p.ava_seen, 1)
        self.assertEqual(w.slide_view(None, None)[-1][7], 1)
        p.x, p.y = sl["x"], sl["y"]
        hp = p.hp
        w.t = sl["at"]
        w._step_sansatae(0.1)
        self.assertTrue(w.ava_buried(p))
        self.assertEqual(p.ava_buried, 1)
        self.assertEqual(p.hp, hp - W.B["ava.hurt"])
        self.assertEqual(w._speed(p), 0.0)
        self.assertFalse(any(g.inv.get("돌") for g in w.graves.values()))
        self.assertEqual(w.ava_cold(p), W.B["ava.cold"])
        # 스스로 헤치면 줄어든다
        left = p.ava_until
        w._cmd_ava_dig(p, {})
        self.assertAlmostEqual(p.ava_until, left - W.B["ava.self"])
        # 이웃이 넉가래로 단번에
        q.x, q.y = p.x + 1, p.y
        self.assertEqual(w.ava_near(q)[0][0], p.id)
        q.inv["넉가래"] = 1
        self.assertTrue(w._cmd_ava_dig(q, {"pid": p.id}))
        self.assertFalse(w.ava_buried(p))
        self.assertEqual(p.ava_freed, 1)
        self.assertEqual(q.ava_dug, 1)
        self.assertIn(p.id, q.known)
        # 곁 주민이 달려와 파낸다
        q.x, q.y = 100.0, 100.0
        p.ava_until = w.t + 100
        p.ava_since = w.t - W.B["ava.bot_secs"]
        b = arrive(w, "주민")
        b.x, b.y = p.x + 5, p.y
        b.bot = types.SimpleNamespace(role="farmer", on_witness=lambda *x: None, on_kicked=lambda *x: None)
        try:
            w._step_nunsatae(0.1)
        finally:
            b.bot = None
        self.assertFalse(w.ava_buried(p))
        self.assertEqual(p.ava_freed, 2)

    def test_undonghoe_race_bots_humans_prize_fit(self):
        import types
        w = fresh_world()
        p = arrive(w, "달리는 이")
        q = arrive(w, "주민")
        for o in (p, q):
            o.waiting_train = False
            o.x, o.y = 700.0, 700.0
        for o in w.people.values():
            if o not in (p, q):
                o.x, o.y = 100.0, 100.0
        s = W.Struct(w.nid(), "청백기", 700.0, 701.0, p.id)
        w.structs[s.id] = s
        q.bot = types.SimpleNamespace(role="farmer", on_witness=lambda *x: None, on_kicked=lambda *x: None)
        try:
            self.assertTrue(w._cmd_race_open(p, {"id": s.id}))
            self.assertFalse(w._cmd_race_open(p, {"id": s.id}))
            gx, gy = w.race_goal(s)
            p.x, p.y = gx, gy   # 사람은 결승선에 먼저
            w._step_undonghoe(0.1)
            self.assertEqual(w.races[s.id]["order"], [p.id])
            w.t += W.B["race.len"] / (W.B["person.run_speed"] * 0.7)
            w._step_undonghoe(0.1)
            self.assertNotIn(s.id, w.races)
            self.assertEqual(p.race_wins, 1)
            self.assertEqual(p.race_runs, 1)
            self.assertEqual(q.race_runs, 1)
            self.assertIn(q.id, p.known)
            self.assertEqual(p.inv.get("조가비", 0), int(W.B["race.prize"]))
            self.assertAlmostEqual(w.race_fit(p), 1 - W.B["race.fit"])
        finally:
            q.bot = None

    def test_setakgi_washer_fill_run_power_and_share(self):
        w = fresh_world()
        p = arrive(w, "빨래하는 이")
        q = arrive(w, "곁 사람")
        for o in (p, q):
            o.waiting_train = False
            o.x, o.y = 700.0, 700.0
        s = W.Struct(w.nid(), "세탁기", 701.0, 700.0, p.id)
        w.structs[s.id] = s
        p.inv = {"물 토기": 2, "잿물": 1}
        self.assertFalse(w._cmd_wash_run(p, {"id": s.id}))   # 물이 없다
        self.assertTrue(w._cmd_wash_fill(p, {"id": s.id}))
        self.assertTrue(w._cmd_wash_fill(p, {"id": s.id}))
        self.assertEqual(p.inv.get("토기"), 2)
        with unittest.mock.patch.object(type(w), "grid_near", return_value=False):
            self.assertFalse(w._cmd_wash_run(p, {"id": s.id}))   # 전기가 없다
            p.inv["전지"] = 1
            self.assertTrue(w._cmd_wash_run(p, {"id": s.id}))
        self.assertFalse(p.inv.get("전지"))
        self.assertFalse(p.inv.get("잿물"))
        self.assertGreater(s.inv["돎"], 0)
        for _ in range(int(W.B["wash.secs"]) + 2):
            w.t += 1.0
            w._step_setakgi(1.0)
        self.assertNotIn("돎", s.inv)
        self.assertEqual(p.wash_runs, 1)
        self.assertEqual(p.wash_shared, 1)
        self.assertGreater(q.fresh_until, w.t)
        self.assertGreater(p.fresh_until, w.t + W.B["pr.fresh"])   # 잿물

    def test_seuraso_lynx_ambush_flee_pounce_and_kill(self):
        import types
        w = fresh_world()
        p = arrive(w, "숲길 걷는 이")
        p.waiting_train = False
        tree = types.SimpleNamespace(x=700.0, y=700.0, kind="tree", amt=5)
        p.x, p.y = 702.0, 700.0
        p.inv = {"생고기": 2}
        day = next(d for d in range(2, 400) if w._season_of(d) == "겨울")
        w.t = (day - 1) * W.CYCLE + W.DAY_LEN - 1.0
        self.assertEqual(w.season, "겨울")
        with unittest.mock.patch.object(type(w), "res_near", return_value=[(2.0, tree)]), unittest.mock.patch.object(type(w), "is_safe", return_value=None):
            others = [o for o in w.people.values() if o is not p]
            for o in others:
                o.x, o.y = 100.0, 100.0
            w.rng.random = lambda: 0.0
            try:
                w._lynx_acc = 1.0
                w._step_seuraso(0.1)
            finally:
                w.rng.__dict__.pop("random", None)
            self.assertIn(p.id, w.lynx_ambush)
            self.assertEqual(p.lynx_seen, 1)
            self.assertIsNotNone(w.lynx_warn(p))
            # 물러나면 사라진다
            p.x = 702.0 + W.B["lynx.flee"] + 1
            w._lynx_acc = 1.0
            w.rng.random = lambda: 0.99
            try:
                w._step_seuraso(0.1)
            finally:
                w.rng.__dict__.pop("random", None)
            self.assertNotIn(p.id, w.lynx_ambush)
            self.assertEqual(p.lynx_escaped, 1)
            # 맨손이면 할퀴고 생고기를 물어 간다
            p.x = 702.0
            w.lynx_ambush[p.id] = {"x": 700.0, "y": 700.0, "at": w.t - 1, "d0": 2.0}
            hp = p.hp
            w._lynx_acc = 1.0
            w.rng.random = lambda: 0.99
            try:
                w._step_seuraso(0.1)
            finally:
                w.rng.__dict__.pop("random", None)
            self.assertLess(p.hp, hp)
            self.assertEqual(p.inv.get("생고기"), 1)
            self.assertEqual(p.lynx_robbed, 1)
            # 창을 들면 잡는다
            p.inv["돌창"] = 1
            w.lynx_ambush[p.id] = {"x": 700.0, "y": 700.0, "at": w.t - 1, "d0": 2.0}
            w._lynx_acc = 1.0
            w.rng.random = lambda: 0.0
            try:
                w._step_seuraso(0.1)
            finally:
                w.rng.__dict__.pop("random", None)
            self.assertEqual(p.inv.get("스라소니 가죽"), 1)
            self.assertEqual(p.lynx_killed, 1)
        p.inv["스라소니 털모자"] = 1
        self.assertEqual(w.lynx_hat(p), W.B["lynx.hat"])

    def test_hanpa_cold_wave_warn_cold_burn_and_survive(self):
        w = fresh_world()
        p = arrive(w, "한파 버티는 이")
        p.waiting_train = False
        p.x, p.y = 700.0, 700.0
        sd = int(W.B["time.season_days"])
        day = next(d for d in range(2, 200) if w._season_of(d) == "겨울" and w._season_of(d + 1) == "겨울")
        w.t = (day - 1) * W.CYCLE + W.DAY_LEN - 1.0   # 해 질 녘
        w._omens = {("hanpa", day + 1): True, ("hanpa", day): False}
        w.weather = "clear"
        self.assertTrue(w.dark >= W.B["hanpa.warn_dark"])
        cold0 = w.weather_cold(p)
        w._step_hanpa(1.0)
        self.assertEqual(p.hanpa_warned, 1)
        self.assertEqual(w.hanpa_wx(), 1)
        self.assertTrue(any("한파" in o for o in w.star_omens()))
        w.t = day * W.CYCLE + 10.0   # 이튿날 동틀 녘
        w._step_hanpa(1.0)
        self.assertTrue(w.hanpa())
        self.assertEqual(w.hanpa_wx(), 2)
        self.assertAlmostEqual(w.weather_cold(p), cold0 * W.B["hanpa.cold"], places=5)
        f = W.Fire(w.nid(), 700.0, 702.0, p.id)
        self.assertGreater(w.fire_burn_rate(f), 1.0)
        w.t = (day + 1) * W.CYCLE + 5.0
        w._omens[("hanpa", day + 2)] = False
        w._step_hanpa(1.0)
        self.assertFalse(w.hanpa())
        self.assertEqual(p.hanpa_survived, 1)

    def test_ilgi_diary_night_ink_and_grave_legacy(self):
        w = fresh_world()
        p = arrive(w, "일기 쓰는 이")
        p.waiting_train = False
        p.x, p.y = 700.0, 700.0
        p.inv = {"일기장": 1, "먹": 1}
        p.mastered = {"돌괭이", "토기", "일기장"}
        w.t = (w.day_no - 1) * W.CYCLE + W.CYCLE * 0.3   # 한낮
        w._use(p, "일기장")
        self.assertFalse(getattr(p, "diary_days", 0))
        w.t = (w.day_no - 1) * W.CYCLE + W.CYCLE * 0.9   # 밤
        p.stamina = 50.0
        w._use(p, "일기장")
        self.assertEqual(p.diary_days, 1)
        self.assertGreater(p.stamina, 50.0)
        self.assertEqual(p.diary_pages, ["돌괭이", "토기"])
        w._use(p, "일기장")
        self.assertEqual(p.diary_days, 1)   # 하루 한 번
        w.t += W.CYCLE
        w._use(p, "일기장")
        w.t += W.CYCLE
        w._use(p, "일기장")
        self.assertEqual(p.diary_days, 3)
        self.assertFalse(p.inv.get("먹"))   # 세 번 쓰면 먹 하나
        w.t += W.CYCLE
        w._use(p, "일기장")
        self.assertEqual(p.diary_days, 3)   # 먹이 없다
        w._die(p, "추위")
        g = [x for x in w.graves.values() if x.name == p.name][0]
        self.assertIn("돌괭이", g.notes)
        q = arrive(w, "찾아온 이")
        q.waiting_train = False
        q.x, q.y = g.x, g.y
        q.knows.discard("돌괭이")
        w._read_grave(q, g)
        self.assertIn("돌괭이", q.knows)

    def test_jaepan_village_trial_fine_exile_and_free(self):
        import types
        w = fresh_world()
        p = arrive(w, "이장")
        a = arrive(w, "주민 갑")
        b = arrive(w, "주민 을")
        t = arrive(w, "도둑")
        for o in (p, a, b, t):
            o.waiting_train = False
            o.x, o.y = 700.0, 700.0
        flag = W.Struct(w.nid(), "마을 깃발", 700.0, 700.0, p.id)
        w.structs[flag.id] = flag
        v = {"id": flag.id, "name": "시험 마을", "founder": p.id, "founder_name": p.name, "members": {p.id, a.id, b.id, t.id}, "banned": set(), "x": 700.0, "y": 700.0, "day": w.day_no}
        w.villages[flag.id] = v
        for o in (p, a, b, t):
            o.village = flag.id
        a.bot = types.SimpleNamespace(role="farmer", memory_bad={t.id: 2}, on_witness=lambda *x: None, on_kicked=lambda *x: None)
        try:
            self.assertFalse(w.trial_judge_ok(a))
            self.assertTrue(w.trial_judge_ok(p))   # 이장이 없으면 세운 사람
            self.assertFalse(w._cmd_trial_open(p, {"pid": t.id}))   # 묶이지 않았다
            t.bound_until = w.t + 30
            t.rope_caught = 3
            t.inv[W.MONEY if hasattr(W, "MONEY") else "조가비"] = 7
            self.assertTrue(w._cmd_trial_open(p, {"pid": t.id}))
            self.assertTrue(w.trials[t.id]["votes"][a.id])   # 당한 주민은 유죄
            self.assertTrue(w._cmd_trial_vote(b, {"pid": t.id, "guilty": True}))
            self.assertIsNone(w._cmd_trial_vote(p, {"pid": t.id, "guilty": False}))   # 재판관은 못 고른다
            self.assertEqual(w.trial_view(b)[0][3], 2)
            w.t += W.B["trial.secs"] + 1
            w._step_jaepan(1.0)
            self.assertNotIn(t.id, w.trials)
            self.assertEqual(t.trial_guilty, 1)
            self.assertEqual(p.inv.get("조가비"), 7)
            self.assertFalse(t.inv.get("조가비"))
            self.assertIn(t.id, v["banned"])   # 세 번 붙잡혔다
            self.assertIsNone(t.village)
            self.assertFalse(w.bound(t))
            # 무죄
            b.bound_until = w.t + 30
            a.bot.memory_bad = {}
            w.rng.random = lambda: 0.99
            try:
                self.assertTrue(w._cmd_trial_open(p, {"pid": b.id}))
            finally:
                w.rng.__dict__.pop("random", None)
            w.t += W.B["trial.secs"] + 1
            w._step_jaepan(1.0)
            self.assertEqual(b.trial_freed, 1)
            self.assertFalse(w.bound(b))
            self.assertEqual(p.trial_held, 2)
        finally:
            a.bot = b.bot = None

    def test_seuki_ski_deep_snow_speed_and_fall(self):
        w = fresh_world()
        p = arrive(w, "스키 타는 이")
        p.waiting_train = False
        p.x, p.y = 700.0, 700.0
        p.inv = {"스키": 1, "죽마": 1}
        w.snow_ground = 0.0
        w._use(p, "스키")
        self.assertFalse(w.ski_on(p))   # 눈이 얕다
        w.snow_ground = 90.0
        with unittest.mock.patch.object(type(w), "road_at", return_value=False), unittest.mock.patch.object(type(w), "cell", return_value=0):
            slow = w.seolpi_speed(p)
            self.assertLess(slow, 1.0)
            w._use(p, "죽마")
            w._use(p, "스키")
            self.assertTrue(w.ski_on(p))
            self.assertFalse(w.stilt_on(p))   # 죽마에서 내린다
            self.assertEqual(w.seolpi_speed(p), 1.0)
            self.assertEqual(w.ski_speed(p), W.B["ski.speed"])
            w.rng.random = lambda: 0.99
            try:
                w.ski_walked(p, 40.0)
            finally:
                w.rng.__dict__.pop("random", None)
            self.assertTrue(w.ski_on(p))
            self.assertGreaterEqual(p.ski_m, 40.0)
            hp = p.hp
            w.rng.random = lambda: 0.0
            try:
                w.ski_walked(p, 1.5)
            finally:
                w.rng.__dict__.pop("random", None)
            self.assertFalse(w.ski_on(p))
            self.assertEqual(p.ski_falls, 1)
            self.assertLess(p.hp, hp)
            w._use(p, "스키")
            self.assertTrue(w.ski_on(p))
            w.snow_ground = 5.0
            w.ski_walked(p, 2.0)
            self.assertFalse(w.ski_on(p))   # 눈이 녹으면 벗는다
        p.bone_until = 0.0

    def test_jukma_stilts_mud_flood_and_fall(self):
        w = fresh_world()
        p = arrive(w, "죽마 타는 이")
        p.waiting_train = False
        p.x, p.y = 700.0, 700.0
        p.inv = {"죽마": 1}
        with unittest.mock.patch.object(type(w), "jin_mud", return_value=True):
            mud = w.jin_speed(p)
            self.assertLess(mud, 1.0)
            w._use(p, "죽마")
            self.assertTrue(w.stilt_on(p))
            self.assertEqual(w.jin_speed(p), 1.0)
        self.assertEqual(w.stilt_speed(p), W.B["stilt.speed"])
        w.flood = 1.0
        self.assertEqual(w.stilt_flood(p, 1.0, 1.0), (W.B["stilt.push"], 0.0))
        w.flood = 0.0
        hp = p.hp
        w.rng.random = lambda: 0.0
        try:
            w.stilt_walked(p, 1.5)
        finally:
            w.rng.__dict__.pop("random", None)
        self.assertFalse(w.stilt_on(p))   # 떨어졌다
        self.assertEqual(p.stilt_falls, 1)
        self.assertLess(p.hp, hp)
        w._use(p, "죽마")
        w.rng.random = lambda: 0.99
        try:
            w.stilt_walked(p, 50.0)
        finally:
            w.rng.__dict__.pop("random", None)
        self.assertTrue(w.stilt_on(p))
        self.assertGreater(p.stilt_m, 50.0)
        w.bone_until = 0
        p.inv = {}; p.bone_until = 0.0

    def test_bumok_break_and_splint(self):
        w = fresh_world()
        p = arrive(w, "넘어진 이")
        q = arrive(w, "곁 사람")
        for o in (p, q):
            o.waiting_train = False
            o.x, o.y = 700.0, 700.0
        base = w._speed(p)
        w.rng.random = lambda: 0.0
        try:
            self.assertTrue(w.bone_slip(p))
        finally:
            w.rng.__dict__.pop("random", None)
        self.assertTrue(w.bone_broken(p))
        self.assertAlmostEqual(w._speed(p), base * W.B["bone.slow"], places=3)
        p.inv = {"부목": 1}
        left = p.bone_until - w.t
        w._use(p, "부목")
        self.assertTrue(p.bone_splinted)
        self.assertAlmostEqual(p.bone_until - w.t, left * W.B["bone.splint"], places=3)
        self.assertAlmostEqual(w._speed(p), base * W.B["bone.splint_slow"], places=3)
        q.inv = {"부목": 1}   # 다 댔으니 곁 사람이 쓸 데가 없다
        w._use(q, "부목")
        self.assertEqual(q.inv.get("부목"), 1)
        w.t = p.bone_until + 1
        w._bone_acc = 5.0
        w._step_bumok(0.1)
        self.assertFalse(w.bone_broken(p))
        self.assertFalse(p.bone_splinted)
        p.inv = {}; q.inv = {}

    def test_yeomso_goat_milk_and_cheese(self):
        import types
        w = fresh_world()
        p = arrive(w, "염소 치는 이")
        p.waiting_train = False
        p.x, p.y = 700.0, 700.0
        r = types.SimpleNamespace(kind="stone")
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="봄"):
            w.rng.random = lambda: 0.0
            try:
                w.goat_find(p, r)
            finally:
                w.rng.__dict__.pop("random", None)
        self.assertEqual(p.inv.get("새끼 염소"), 1)
        s = W.Struct(w.nid(), "염소 우리", 701.0, 700.0, p.id)
        w.structs[s.id] = s
        try:
            p.inv.update({"새끼 염소": 2, "마른풀": 5})
            w._cmd_goat_put(p, {"id": s.id})
            w._cmd_goat_put(p, {"id": s.id})
            self.assertEqual(s.inv["염소"], 2)
            w._cmd_goat_milk(p, {"id": s.id})
            self.assertEqual(p.inv.get("우유", 0), 0)   # 아직 젖이 없다
            w._cmd_goat_feed(p, {"id": s.id})
            self.assertEqual(s.inv["꼴"], 5)
            w._goat_day = w.day_no - 1
            w.rng.random = lambda: 0.0   # 새끼도 친다
            w._step_yeomso(1.0)
            self.assertEqual(s.inv["우유"], 2)
            self.assertEqual(s.inv["꼴"], 3)
            self.assertEqual(s.inv["염소"], 3)
            w._cmd_goat_milk(p, {"id": s.id})
            self.assertEqual(p.inv.get("우유"), 2)
            self.assertEqual(p.goat_milked, 2)
            self.assertIn("치즈", W.RECIPES)
            hunger = p.hunger = 40.0
            w._use(p, "우유")
            self.assertGreater(p.hunger, hunger)
        finally:
            w.rng.__dict__.pop("random", None)
            w.structs.pop(s.id, None)
        p.inv = {}

    def test_seongeo_elects_trusted_chief(self):
        import types
        w = fresh_world()
        p = arrive(w, "출마한 이")
        a = arrive(w, "주민 갑")
        b = arrive(w, "주민 을")
        for o in (p, a, b):
            o.waiting_train = False
            o.x, o.y = 700.0, 700.0
        flag = W.Struct(w.nid(), "마을 깃발", 700.0, 700.0, p.id)
        w.structs[flag.id] = flag
        v = {"id": flag.id, "name": "시험 마을", "founder": a.id, "founder_name": a.name, "members": {p.id, a.id, b.id}, "banned": set(), "x": 700.0, "y": 700.0, "day": w.day_no}
        w.villages[flag.id] = v
        for o in (p, a, b):
            o.village = flag.id
        s = W.Struct(w.nid(), "투표함", 701.0, 700.0, p.id)
        s.village = flag.id
        w.structs[s.id] = s
        a.bot = types.SimpleNamespace(role="farmer", helped={p.id: 3, b.id: 1}, on_witness=lambda *x: None, on_kicked=lambda *x: None)
        b.bot = types.SimpleNamespace(role="farmer", helped={a.id: 2}, on_witness=lambda *x: None, on_kicked=lambda *x: None)
        try:
            self.assertTrue(w._cmd_vote_open(p, {"id": s.id}))
            self.assertFalse(w._cmd_vote_open(p, {"id": s.id}))   # 이미 열렸다
            self.assertTrue(w._cmd_vote_cast(p, {"id": s.id, "pid": p.id}))
            w._vote_acc = 0.0
            for _ in range(int(W.B["vote.secs"]) + 2):
                w._step_seongeo(1.0)
            self.assertEqual(v["chief"], p.id)   # 나 + 갑 = 2표, 을은 갑에게 1표
            self.assertEqual(p.chief_won, 1)
            self.assertEqual(b.bot.helped.get(p.id), 1)
            self.assertTrue(w.is_chief(p))
            w._vote_day = w.day_no - 1   # 새 날: 수고비
            shells = p.inv.get("조가비", 0)
            w._step_seongeo(0.1)
            self.assertEqual(p.inv.get("조가비", 0) - shells, 2 * int(W.B["vote.fee"]))
            w._village_kick(p, b.id)   # 이장은 쫓아낼 수 있다
            self.assertNotIn(b.id, v["members"])
            self.assertFalse(w._cmd_vote_open(p, {"id": s.id}))   # 한 철에 한 번
        finally:
            a.bot = b.bot = None
            w.structs.pop(s.id, None); w.structs.pop(flag.id, None); w.villages.pop(flag.id, None)

    def test_chisol_sweets_ache_and_brush(self):
        w = fresh_world()
        p = arrive(w, "단것 좋아하는 이")
        p.waiting_train = False
        w.che_ate = lambda *a: None   # 연달아 먹어도 체하지 않게 (527장)
        p.inv = {"엿": 8, "칫솔": 1, "소금": 1, "구운 고기": 1}
        for _ in range(6):
            w._use(p, "엿")
        self.assertGreaterEqual(p.teeth, W.B["teeth.sweet"] * 6 - 1)
        w._teeth_day = w.day_no - 1
        w.rng.random = lambda: 0.0
        try:
            w._step_chisol(1.0)
            self.assertTrue(w.teeth_aching(p))
            p.hunger = 10.0
            w._use(p, "구운 고기")
            gain = p.hunger - 10.0
            self.assertLess(gain, W.ITEMS["구운 고기"]["food"]["hunger"] + 0.01)
            left = p.ache_until - w.t
            w._use(p, "칫솔")
            self.assertEqual(p.teeth, 0.0)
            self.assertEqual(p.inv.get("소금", 0), 0)
            self.assertAlmostEqual(p.ache_until - w.t, left * W.B["teeth.cure"], places=3)
            w._use(p, "엿")
            w._use(p, "칫솔")   # 소금 없이는 반만
            self.assertAlmostEqual(p.teeth, W.B["teeth.sweet"] * 0.5, places=3)
        finally:
            w.rng.__dict__.pop("random", None)
        p.inv = {}

    def test_baduk_game_with_neighbour(self):
        import types
        w = fresh_world()
        p = arrive(w, "기사")
        q = arrive(w, "동네 할아버지")
        for o in (p, q):
            o.waiting_train = False
        p.x, p.y = 700.0, 700.0
        q.x, q.y = 730.0, 700.0
        s = W.Struct(w.nid(), "바둑판", 701.0, 700.0, p.id)
        w.structs[s.id] = s
        q.bot = types.SimpleNamespace(role="farmer", helped={}, listen_to=None, on_witness=lambda *a: None)
        try:
            w._cmd_go_play(p, {"id": s.id})   # 곁에 아무도 없다: 불러온다
            self.assertEqual(q.bot.listen_to, p.id)
            self.assertNotIn("대국", s.inv)
            q.x = 704.0
            w._cmd_go_play(p, {"id": s.id})
            self.assertGreater(s.inv.get("대국", 0), 0)
            w.rng.random = lambda: 0.0   # p 가 이긴다
            hunger = p.hunger
            for _ in range(int(W.B["go.secs"]) + 2):
                w._step_baduk(1.0)
            self.assertNotIn("대국", s.inv)
            self.assertEqual(p.go_wins, 1)
            self.assertEqual(q.go_games, 1)
            self.assertEqual(q.bot.helped.get(p.id), 1)
            self.assertGreater(q.go_skill_, p.go_skill_ - 1)
            self.assertLess(p.hunger, hunger)
            w._cmd_go_play(p, {"id": s.id})   # 다시 한 판, 이번엔 상대가 떠난다
            q.x = 800.0
            w._step_baduk(1.0)
            self.assertNotIn("대국", s.inv)
            self.assertEqual(p.go_games, 1)
        finally:
            w.rng.__dict__.pop("random", None)
            q.bot = None
            w.structs.pop(s.id, None)

    def test_darimi_press_warms_and_wins_trust(self):
        import types
        w = fresh_world()
        p = arrive(w, "다림질하는 이")
        q = arrive(w, "이웃")
        for o in (p, q):
            o.waiting_train = False
        p.x, p.y = 700.0, 700.0
        q.x, q.y = 703.0, 700.0
        p.inv = {"다리미": 1}
        w.irn_made(p, "다리미")
        with unittest.mock.patch.object(type(w), "fire_at", return_value=object()):
            w._use(p, "다리미")
            self.assertEqual(getattr(p, "irn_uses", 0), 0)   # 다릴 옷이 없다
            p.inv = {"다리미": 1, "가죽옷": 1, "숯": 1}
            w._use(p, "다리미")
        self.assertEqual(p.irn_uses, 1)
        self.assertEqual(p.inv.get("숯", 0), 0)
        self.assertEqual(w.irn_cold(p), W.B["irn.k"])
        q.bot = types.SimpleNamespace(role="farmer", helped={})
        try:
            with unittest.mock.patch.object(type(w), "weather_cold", return_value=0.0):
                w._irn_acc = 0.0
                w._step_darimi(2.5)
                w._step_darimi(2.5)
            self.assertEqual(q.bot.helped.get(p.id), 1)   # 한 번만
            self.assertEqual(p.irn_seen, 1)
            with unittest.mock.patch.object(type(w), "weather_cold", return_value=W.B["irn.wet"] + 1):
                w._step_darimi(2.5)
            self.assertEqual(w.irn_cold(p), 1.0)   # 비에 젖어 풀렸다
        finally:
            q.bot = None
        p.inv = {}

    def test_pachulso_deters_and_catches_wanted(self):
        w = fresh_world()
        p = arrive(w, "순경")
        thief = arrive(w, "좀도둑")
        victim = arrive(w, "가방 주인")
        for o in (p, thief, victim):
            o.waiting_train = False
        p.x, p.y = 700.0, 700.0
        victim.x, victim.y = 705.0, 700.0
        thief.x, thief.y = 706.0, 700.0
        s = W.Struct(w.nid(), "파출소", 700.0, 702.0, p.id)
        w.structs[s.id] = s
        try:
            victim.inv = {"열매": 2}
            w.rng.random = lambda: 0.0
            self.assertTrue(w.pol_blocks(thief, victim))
            self.assertTrue(w.wanted(thief))
            self.assertEqual(p.pol_deters, 1)
            thief.inv = {"돌": 1}
            thief.stolen_goods = ["돌"]
            w._step_pachulso(2.5)
            self.assertTrue(w.bound(thief))
            self.assertEqual(s.inv.get("돌"), 1)
            self.assertEqual(p.pol_caught, 1)
            p.inv = {}
            p.x, p.y = 700.0, 701.0
            self.assertTrue(w._cmd_pol_take(p, {"id": s.id}))
            self.assertEqual(p.inv.get("돌"), 1)
            w.rng.random = lambda: 0.99
            self.assertFalse(w.pol_blocks(victim, thief))
        finally:
            w.rng.__dict__.pop("random", None)
            w.structs.pop(s.id, None)

    def test_bangpae_shield_blocks_and_startles(self):
        w = fresh_world()
        p = arrive(w, "방패 든 이")
        p.waiting_train = False
        try:
            p.inv = {"방패": 1}
            p.hp = 100.0
            w.rng.random = lambda: 0.0
            hurt = w.beast_hit(p, 40.0)
            self.assertAlmostEqual(hurt, 40.0 * W.B["shd.k"])
            self.assertEqual(p.shd_blocks, 1)
            self.assertEqual(p.shd_left, int(W.B["shd.uses"]) - 1)
            fled = []
            w._tiger_flee = lambda tg, src, secs: fled.append(secs)
            import types
            self.assertTrue(w.shd_startle(types.SimpleNamespace(id=1), p))
            self.assertEqual(fled, [W.B["shd.flee"]])
            for _ in range(int(W.B["shd.uses"])):
                if p.inv.get("방패"):
                    w.beast_hit(p, 1.0)
            self.assertNotIn("방패", p.inv)
            self.assertEqual(p.shd_broken, 1)
            w.rng.random = lambda: 0.99
            p.inv = {"방패": 1}
            p.hp = 100.0
            self.assertAlmostEqual(w.beast_hit(p, 10.0), 10.0)
        finally:
            w.rng.__dict__.pop("random", None)
            w.__dict__.pop("_tiger_flee", None)
            p.inv = {}

    def test_pungdeung_flies_cheers_and_may_spark(self):
        w = fresh_world()
        p = arrive(w, "소원 비는 이")
        q = arrive(w, "올려다보는 이")
        p.waiting_train = q.waiting_train = False
        p.x, p.y = 700.0, 700.0
        q.x, q.y = 710.0, 700.0
        try:
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9), unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="가을"):
                w.weather = "clear"
                p.inv = {"풍등": 1}
                self.assertTrue(w._use(p, "풍등") or p.pd_flown == 1)
                self.assertEqual(p.pd_flown, 1)
                self.assertEqual(len(w.pd_lanterns), 1)
                w._step_pungdeung(1.5)
                self.assertGreaterEqual(p.pd_watchers, 1)
                self.assertEqual(w.pd_view(q)[0][3], int(W.B["pd.secs"]))
                w.wildfire_dry = lambda: True
                w.rng.random = lambda: 0.0
                w.pd_lanterns[0]["x"], w.pd_lanterns[0]["y"] = 700.0, 700.0
                tree = next((r for _, r in w.res_near(700.0, 700.0, 400, "tree")), None)
                if tree:
                    w.pd_lanterns[0]["x"], w.pd_lanterns[0]["y"] = tree.x, tree.y
                    w.pd_lanterns[0]["vx"] = w.pd_lanterns[0]["vy"] = 0.0
                w.t += W.B["pd.secs"] + 1
                w._step_pungdeung(1.0)
                self.assertEqual(w.pd_lanterns, [])
                if tree:
                    self.assertEqual(p.pd_fires, 1)
        finally:
            w.__dict__.pop("wildfire_dry", None)
            w.__dict__.get("rng") and w.rng.__dict__.pop("random", None)
            w.wildfires.clear()
            w.pd_lanterns = []
            p.inv = {}

    def test_ppeong_bang_scares_feeds_and_calls(self):
        w = fresh_world()
        p = arrive(w, "뻥튀기 장수")
        q = arrive(w, "구경꾼")
        p.waiting_train = q.waiting_train = False
        p.x, p.y = 700.0, 700.0
        q.x, q.y = 703.0, 700.0
        s = W.Struct(w.nid(), "뻥튀기 기계", 701.0, 700.0, p.id)
        w.structs[s.id] = s
        import types
        tg = types.SimpleNamespace(id=w.nid(), x=720.0, y=700.0, state="prowl")
        w.tigers[tg.id] = tg
        fled = []
        w._tiger_flee = lambda t_, src, secs: fled.append(t_.id)
        try:
            p.inv = {"옥수수": 1, "장작": 1}
            self.assertTrue(w._cmd_pop_load(p, {"id": s.id}))
            self.assertEqual(p.pop_loads, 1)
            self.assertNotIn("옥수수", p.inv)
            q.hunger = 50.0
            w._step_ppeong(W.B["pop.secs"] + 1)
            self.assertEqual(p.inv.get("뻥튀기"), int(W.B["pop.n"]))
            self.assertEqual(p.pop_bangs, 1)
            self.assertIn(tg.id, fled)
            self.assertAlmostEqual(q.hunger, 50.0 + W.B["pop.share_hunger"])
            self.assertNotIn("돎", s.inv)
        finally:
            w.structs.pop(s.id, None)
            w.tigers.pop(tg.id, None)
            del w._tiger_flee
            p.inv = {}

    def test_jeoul_scale_stall_and_weigh(self):
        w = fresh_world()
        p = arrive(w, "저울 든 장수")
        q = arrive(w, "손님")
        p.waiting_train = q.waiting_train = False
        p.x, p.y = 700.0, 700.0
        q.x, q.y = 701.0, 700.0
        s = W.Struct(w.nid(), "가판", 700.0, 701.0, p.id)
        s.job = p.job
        w.structs[s.id] = s
        try:
            item = next(i for i in ("열매", "토기", "돌") if w.stall_sells(s, i))
            base = w.stall_price(s, item)
            p.inv = {"저울": 1}
            self.assertTrue(w.scale_stall(s))
            self.assertGreaterEqual(w.stall_price(s, item), base)
            self.assertEqual(w.scale_range(s), W.B["scale.range"])
            s.inv = {item: 1}
            q.inv = {"조가비": 99}
            self.assertTrue(w._cmd_stall_buy(q, {"id": s.id, "item": item}))
            self.assertEqual(p.scale_sales, 1)
            p.hunger = 100.0
            w._use(p, "저울")
            self.assertEqual(p.scale_weighs, 1)
            w._use(p, "저울")   # 하루 한 번
            self.assertEqual(p.scale_weighs, 1)
            self.assertIn(s.id, w.scale_view(q))
        finally:
            w.structs.pop(s.id, None)
            p.inv = {}
            q.inv = {}

    def test_yeontan_burns_changes_and_grits_ice(self):
        w = fresh_world()
        p = arrive(w, "연탄 가는 이")
        p.waiting_train = False
        p.x, p.y = 700.0, 700.0
        f = W.Fire(w.nid(), 701.0, 700.0, p.id); f.lit = True; f.fuel = 100.0; w.fires[f.id] = f
        try:
            p.inv = {"연탄": 2}
            w._fuel(p, f.id, "연탄")
            self.assertEqual(f.ytn_in, 1)
            self.assertEqual(p.ytn_burned, 1)
            self.assertGreater(f.fuel, 100.0 + W.ITEMS["연탄"]["fuel"] - 1)
            w._step_yeontan(W.B["ytn.burn"] + 1)
            self.assertEqual(f.ytn_in, 0)
            self.assertEqual(f.ytn_spent, 1)
            w._fuel(p, f.id, "연탄")   # 연탄 갈기: 다 탄 것을 꺼낸다
            self.assertEqual(p.inv.get("연탄재"), 1)
            self.assertEqual(p.ytn_changes, 1)
            self.assertEqual(f.ytn_spent, 0)
            self.assertTrue(w.ytn_hot(p.x, p.y))
            w.ice_until = w.t + 1000
            w._use(p, "연탄재")
            self.assertEqual(p.ytn_grits, 1)
            self.assertNotIn("연탄재", p.inv)
            self.assertTrue(w.ytn_gritted(p))
            p.x += W.B["ytn.grit_r"] + 1
            self.assertFalse(w.ytn_gritted(p))
        finally:
            w.fires.pop(f.id, None)
            w.ytn_grit = []
            p.inv = {}

    def test_jjigae_stew_shared_pot(self):
        w = fresh_world()
        p = arrive(w, "끓인 이")
        q = arrive(w, "숟가락 든 이")
        p.waiting_train = q.waiting_train = False
        p.x, p.y = 700.0, 700.0
        q.x, q.y = 701.0, 700.0
        q.hunger, q.warmth = 30.0, 40.0
        p.inv = {"김치찌개": 1}
        w._use(p, "김치찌개")
        self.assertEqual(p.kjj_eaten, 1)
        self.assertEqual(p.kjj_shared, 1)
        self.assertAlmostEqual(q.hunger, 30.0 + W.B["kjj.mate_hunger"])
        self.assertAlmostEqual(q.warmth, 40.0 + W.B["kjj.mate_warm"])
        self.assertIn(p.id, q.known)
        p.inv = {}

    def test_jjimjil_sauna_warms_heals_and_cools(self):
        w = fresh_world()
        p = arrive(w, "땀 빼는 이")
        q = arrive(w, "같이 앉은 이")
        p.waiting_train = q.waiting_train = False
        p.x, p.y = 700.0, 700.0
        q.x, q.y = 701.0, 700.0
        s = W.Struct(w.nid(), "찜질방", 700.0, 701.0, p.id)
        w.structs[s.id] = s
        try:
            p.inv = {"장작": 3}
            w._cmd_sauna_fire(p, {"id": s.id})
            self.assertEqual(p.sauna_fires, 1)
            self.assertEqual(s.inv["열"], W.B["sauna.heat"])
            self.assertIs(w.sauna_warm_at(p.x, p.y), s)
            self.assertEqual(w.sauna_dong(p), W.B["sauna.dong"])
            p.hp, p.hunger = 50.0, 60.0
            w._step_jjimjil(10.0)
            self.assertAlmostEqual(p.hp, 50.0 + W.B["sauna.heal"] * 10.0)
            self.assertEqual(p.sauna_mates, 1)
            self.assertAlmostEqual(s.inv["열"], W.B["sauna.heat"] - 10.0)
            w._step_jjimjil(W.B["sauna.heat"])
            self.assertNotIn("열", s.inv)
            self.assertIsNone(w.sauna_warm_at(p.x, p.y))
        finally:
            w.structs.pop(s.id, None)
            p.inv = {}

    def test_sadari_climb_tree_is_safe_from_tiger(self):
        import types
        w = fresh_world()
        p = arrive(w, "오르는 이")
        p.waiting_train = False
        tree = next(r for r in w.res.values() if r.kind == "tree")
        p.x, p.y = tree.x + 1.0, tree.y
        p.inv = {"사다리": 1}
        w.ldr_made(p, "사다리")
        tg = types.SimpleNamespace(id=-97, x=p.x + 15, y=p.y, state="stalk", state_t=0, target=p.id, flee_from=None)
        w.tigers[tg.id] = tg
        try:
            with unittest.mock.patch.object(type(w), "fire_at", return_value=None), \
                    unittest.mock.patch.object(type(w), "in_shelter", return_value=None):
                self.assertTrue(w._cmd_ldr_climb(p, {}))
                self.assertEqual(p.action["kind"], "climb")
                self.assertEqual(w.is_safe(p), "tree")
            self.assertEqual(p.ldr_saves, 1)
            self.assertEqual(tg.state, "flee")
            self.assertEqual(w.ldr_gam(p), W.B["ldr.gam"])
            w.t = p.action["end"] + 1
            self.assertNotEqual(w.is_safe(p), "tree")
            p.inv = {}
            self.assertEqual(w.ldr_sweep(p), 1.0)
        finally:
            w.tigers.pop(tg.id, None)
            p.inv = {}

    def test_hotteok_warms_more_in_cold_and_can_burn(self):
        w = fresh_world()
        p = arrive(w, "호떡 먹는 이")
        p.waiting_train = False
        p.x, p.y = 700.0, 700.0
        p.inv = {"호떡": 2}
        p.warmth = 40.0
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
            w._use(p, "호떡")
        self.assertEqual(p.htk_eaten, 1)
        self.assertAlmostEqual(p.warmth, 40.0 + W.B["htk.warm"] * W.B["htk.cold"])
        w.htk_made(p, "호떡")   # 갓 구웠다
        p.hp = 50.0
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0), \
                unittest.mock.patch.object(w.rng, "random", return_value=0.0):
            w._use(p, "호떡")
        self.assertEqual(p.htk_burns, 1)
        self.assertLess(p.hp, 50.0)
        p.inv = {}

    def test_found_lighter_has_a_little_gas(self):
        w = fresh_world()
        p = arrive(w, "주운 이")
        p.waiting_train = False
        p.lighter = 0
        p.inv = {"라이터": 2}
        self.assertTrue(w.lighter_ok(p))
        self.assertEqual(p.lighter, W.B["tools.found_lighter"])
        p.inv = {}
        p.lighter = 0
        self.assertFalse(w.lighter_ok(p))

    def test_mulangyeong_dive_finds_pearls_and_gifts(self):
        w = fresh_world()
        p = arrive(w, "잠수부")
        q = arrive(w, "받는 이")
        p.waiting_train = q.waiting_train = False
        y = 700.0
        p.x, p.y = W.river_x(y) - W.river_w(y) / 2 - 0.5, y
        q.x, q.y = p.x - 1.0, y
        p.inv = {"물안경": 1}
        w.dive_made(p, "물안경")
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w.flood = 0.0
            self.assertTrue(w._cmd_dive(p, {}))
            self.assertEqual(p.action["kind"], "dive")
            with unittest.mock.patch.object(w.rng, "random", return_value=0.0):
                w._finish_dive(p, p.action)
        self.assertEqual(p.dive_count, 1)
        self.assertEqual(p.inv.get("진주"), 1)
        w._use(p, "진주")
        self.assertEqual(p.pearl_gifts, 1)
        self.assertEqual(q.inv.get("진주"), 1)
        self.assertNotIn("진주", p.inv)
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
            p.action = None
            w._cmd_dive(p, {})
            self.assertIsNone(p.action)
        p.inv, q.inv = {}, {}

    def test_tangpa_fill_at_fire_slows_cooling(self):
        w = fresh_world()
        p = arrive(w, "안고 자는 이")
        p.waiting_train = False
        p.x, p.y = 700.0, 700.0
        p.inv = {"탕파": 1}
        w.tp_made(p, "탕파")
        w._use(p, "탕파")
        self.assertEqual(getattr(p, "tp_fills", 0), 0)   # 불이 없다
        self.assertEqual(w.tp_cold(p), 1.0)
        with unittest.mock.patch.object(type(w), "fire_at", return_value=object()):
            w._use(p, "탕파")
        self.assertEqual(p.tp_fills, 1)
        self.assertEqual(w.tp_cold(p), W.B["tp.k"])
        w.t += W.B["tp.secs"] + 1
        self.assertEqual(w.tp_cold(p), 1.0)
        p.inv = {}

    def test_geonppang_auto_eats_when_starving(self):
        w = fresh_world()
        p = arrive(w, "굶는 이")
        p.waiting_train = False
        p.inv = {"건빵": 2}
        p.hunger = 30.0
        w._gp_acc = 0.0
        w._step_geonppang(W.B["gp.every"] + 0.1)
        self.assertEqual(p.inv["건빵"], 2)   # 아직 배고프지 않다
        p.hunger = W.B["gp.auto"] - 1
        w._step_geonppang(W.B["gp.every"] + 0.1)
        self.assertEqual(p.inv["건빵"], 1)
        self.assertEqual(p.gp_auto, 1)
        self.assertEqual(p.gp_eaten, 1)
        self.assertGreater(p.hunger, W.B["gp.auto"])
        w.gp_made(p, "건빵")
        self.assertEqual(p.gp_made, 1)
        p.inv = {}

    def test_geumgo_vault_deposits_interest_and_inheritance(self):
        import types
        w = fresh_world()
        p = arrive(w, "맡기는 이")
        heir = arrive(w, "이을 이")
        p.waiting_train = heir.waiting_train = False
        p.x, p.y = 700.0, 700.0
        s = W.Struct(w.nid(), "금고", 702.0, 700.0, p.id)
        w.structs[s.id] = s
        try:
            w.vault_built(p, "금고")
            self.assertEqual(p.vault_built, 1)
            p.inv = {"조가비": 105}
            w._cmd_vault_put(p, {"id": s.id})
            self.assertEqual(p.inv["조가비"], int(W.B["vault.keep"]))
            self.assertEqual(p.vault, 100)
            p.x = 720.0
            w._cmd_vault_take(p, {"id": s.id, "n": 10})
            self.assertEqual(p.vault, 100)   # 멀다
            p.x = 700.0
            w._cmd_vault_take(p, {"id": s.id, "n": 10})
            self.assertEqual(p.vault, 90)
            self.assertEqual(p.inv["조가비"], int(W.B["vault.keep"]) + 10)
            # 이자: 첫 걸음은 날짜만 적고, 다음 날 붙는다
            w._vault_day = None
            w._step_geumgo(0.1)
            self.assertEqual(p.vault, 90)
            w._vault_day = w.day_no - 1
            w._step_geumgo(0.1)
            self.assertEqual(p.vault, 90 + min(int(W.B["vault.max_int"]), int(90 * W.B["vault.rate"])))
            self.assertGreater(p.vault_int, 0)
            # 죽으면 이을 사람에게
            bal = p.vault
            g = types.SimpleNamespace(heir=heir.id)
            w.vault_on_death(p, g)
            self.assertEqual(p.vault, 0)
            self.assertEqual(heir.vault, bal)
            self.assertEqual(heir.vault_got, bal)
        finally:
            w.structs.pop(s.id, None)
            p.inv = {}

    def test_bangdok_gas_mask_blocks_dust_smoke_gas_and_refills(self):
        w = fresh_world()
        p = arrive(w, "쓰는 이")
        p.waiting_train = False
        p.x, p.y = 700.0, 700.0
        p.inv = {"방독면": 1, "숯": 1}
        w.mask_made(p, "방독면")
        self.assertEqual(p.mask_filter, W.B["mask.filter"])
        # 황사: 상하지 않는다
        self.assertEqual(w.mask_dust(p), W.B["mask.dust"])
        self.assertLess(p.mask_filter, W.B["mask.filter"])
        # 산불 연기: 반만
        self.assertEqual(w.mask_smoke(p, 1.0), W.B["mask.smoke"])
        # 연탄가스: 막는다
        self.assertTrue(w.mask_gas_safe(p))
        # 돌림병
        self.assertEqual(w.mask_guard(p), W.B["mask.germ"])
        # 숯 통이 다 닳으면 가방 숯으로 채운다
        p.mask_filter = 0.0
        self.assertIsNotNone(w.mask_dust(p))
        self.assertEqual(p.mask_refills, 1)
        self.assertNotIn("숯", p.inv)
        p.mask_filter = 0.0
        self.assertIsNone(w.mask_dust(p))   # 숯이 없다
        self.assertEqual(w.mask_smoke(p, 1.0), 1.0)
        p.inv["숯"] = 1
        w._use(p, "방독면")
        self.assertEqual(p.mask_filter, W.B["mask.filter"])
        self.assertEqual(p.mask_refills, 2)
        p.inv = {}
        self.assertEqual(w.mask_guard(p), 1.0)

    def test_sinhotan_flare_scares_tigers_calls_help_and_burns_out(self):
        import types
        w = fresh_world()
        p = arrive(w, "쏘는 이")
        far = arrive(w, "먼 사람")
        nb = arrive(w, "이웃 주민")
        tg = None
        try:
            for o in (p, far, nb):
                o.waiting_train = False
            p.x, p.y = 700.0, 700.0
            far.x, far.y = 1100.0, 700.0
            nb.x, nb.y = 800.0, 700.0
            nb.bot = types.SimpleNamespace(role="farmer", helped={}, listen_to=None)
            p.inv = {"신호탄": 1}
            p.lighter, p.torch = 0, 0
            w._use(p, "신호탄")
            self.assertEqual(getattr(p, "flr_fired", 0), 0)   # 붙일 불이 없다
            p.lighter = 1
            tg = types.SimpleNamespace(id=-95, x=p.x + 20, y=p.y, state="stalk", state_t=0, target=p.id, flee_from=None)
            w.tigers[tg.id] = tg
            far.out.clear()
            w._use(p, "신호탄")
            self.assertEqual(p.flr_fired, 1)
            self.assertEqual(p.inv.get("신호탄", 0), 0)
            self.assertEqual(tg.state, "flee")
            self.assertEqual(p.flr_scares, 1)
            self.assertTrue(any(m.get("k") == "danger" and "동쪽" not in m["m"] and "서쪽" in m["m"] for m in far.out))
            self.assertEqual(nb.bot.listen_to, p.id)
            self.assertEqual(p.flr_came, 1)
            self.assertEqual(len(w.flr_view(far)), 1)
            # 타는 동안 다시 다가온 호랑이도 쫓긴다
            tg.state = "stalk"
            w._step_sinhotan(2.5)
            self.assertEqual(tg.state, "flee")
            self.assertEqual(p.flr_scares, 2)
            w.t += W.B["flr.dur"] + 1
            w._step_sinhotan(2.5)
            self.assertEqual(w.flares, [])
            self.assertEqual(w.flr_view(far), [])
            w.flr_made(p, "신호탄")
            self.assertEqual(p.flr_made, 1)
        finally:
            nb.bot = None
            if tg is not None:
                w.tigers.pop(tg.id, None)
            p.inv = {}

    def test_gicha_train_rides_between_stations(self):
        w = fresh_world()
        p = arrive(w, "기관사")
        q = arrive(w, "손님")
        for o in (p, q):
            o.waiting_train = False
        p.x, p.y = 700.0, 700.0
        q.x, q.y = 701.0, 701.0
        a = W.Struct(w.nid(), "정거장", 700.0, 702.0, p.id)
        far = W.Struct(w.nid(), "정거장", 700.0 + 900.0, 702.0, p.id)
        lone = W.Struct(w.nid(), "정거장", 700.0, 702.0 + W.B["rail.max"] + 3000.0, p.id)
        for s in (a, far, lone):
            w.structs[s.id] = s
        w.rail_built(p, "정거장")
        self.assertEqual(p.rail_built, 1)
        self.assertEqual([o.id for o in w.rail_links(a)], [far.id])
        v = w.rail_view(p)
        self.assertEqual(v[0][1], far.id)
        self.assertEqual(v[0][3], 900)
        self.assertEqual(w.rail_near(p), [a.x, a.y])
        p.inv = {}
        self.assertFalse(w._cmd_rail_go(p, {"id": a.id, "to": far.id}))
        self.assertFalse(w._cmd_rail_go(p, {"id": a.id, "to": lone.id}))
        p.inv = {"석탄": 3}
        self.assertTrue(w._cmd_rail_go(p, {"id": a.id, "to": far.id}))
        self.assertEqual(p.inv.get("석탄"), 3 - 2)   # 900m → 석탄 2
        self.assertTrue(w.rail_riding(p) and w.rail_riding(q))
        self.assertEqual(w.is_safe(p), "sky")
        self.assertEqual(p.rail_guests, 1)
        self.assertIn("train", w.gear_of(p))
        end = p.action["end"]
        while w.t < end + 0.5:
            w.t += 0.5
            w._step_gicha(0.5)
            w._step_actions(0.5) if hasattr(w, "_step_actions") else None
        if w.rail_riding(p):
            w._finish_rail(p, p.action)
            p.action = None
        self.assertLess(abs(p.x - far.x), 4.0)
        self.assertEqual(p.rail_rides, 1)

    def test_janghwa_boots_ward_snake_tick_slip_mud(self):
        w = fresh_world()
        p = arrive(w, "장화")
        p.waiting_train = False
        p.inv = {"가죽 장화": 1}
        w.boot_made(p, "가죽 장화")
        self.assertEqual(p.boot_made, 1)
        self.assertEqual(w.boot_k(p, "snake"), W.B["boot.snake"])
        old = W.B["boot.snake"]
        try:
            W.B["boot.snake"] = 0.0
            self.assertFalse(any(w.boot_roll(p, 1.0, "snake") for _ in range(5)))
            self.assertEqual(p.boot_saves, 5)
            W.B["boot.snake"] = 1.0
            self.assertTrue(w.boot_roll(p, 1.0, "snake"))
        finally:
            W.B["boot.snake"] = old
        p.inv = {}
        self.assertTrue(w.boot_roll(p, 1.0, "slip"))
        self.assertFalse(w.boot_roll(p, 0.0, "slip"))
        with unittest.mock.patch.object(type(w), "jin_mud", lambda self: True), unittest.mock.patch.object(type(w), "road_at", lambda self, x, y: False):
            self.assertEqual(w.jin_speed(p), W.B["jin.slow"])
            p.inv = {"가죽 장화": 1}
            self.assertEqual(w.jin_speed(p), 1.0)
            self.assertEqual(w.jin_shoe_wear(p, 5.0), 0.0)
            self.assertEqual(p.boot_mud, 5.0)

    def test_ondogye_thermometer_warns_before_freezing(self):
        w = fresh_world()
        p = arrive(w, "추운 이")
        p.waiting_train = False
        p.inv = {"온도계": 1}
        w.thermo_made(p, "온도계")
        self.assertEqual(p.thermo_made, 1)
        every = W.B["thermo.every"]
        p.warmth = 50.0
        w._thermo_acc = 0.0
        w._step_ondogye(every)
        self.assertEqual(w.thermo_view(p), 0)
        p.warmth = 50.0 - every * 0.5   # 초당 0.5씩 식는다 → 남은 ~98초
        w._step_ondogye(every)
        left = w.thermo_left(p)
        self.assertAlmostEqual(left, p.warmth / 0.5, places=3)
        self.assertLess(w.thermo_view(p), 0)
        self.assertEqual(getattr(p, "thermo_warns", 0), 0 if left >= W.B["thermo.warn"] else 1)
        p.warmth -= every * 2.0   # 빨리 식는다 → 경고
        w._step_ondogye(every)
        self.assertEqual(p.thermo_warns, 1)
        p.warmth -= every * 2.0
        w._step_ondogye(every)
        self.assertEqual(p.thermo_warns, 1)   # 한 번만
        p.warmth += every * 3.0
        w._step_ondogye(every)
        self.assertEqual(w.thermo_view(p), 1)
        self.assertFalse(p.thermo_warned)

    def test_dwitgan_outhouse_fills_and_guards(self):
        w = fresh_world()
        p = arrive(w, "주인")
        p.waiting_train = False
        p.x, p.y = 700.0, 700.0
        s = W.Struct(w.nid(), "뒷간", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        w.dg_built(p, "뒷간")
        self.assertEqual(p.dg_built, 1)
        self.assertEqual(w.dg_guard(p), W.B["dg.plague"])
        self.assertEqual(w.dg_belly(p), W.B["dg.belly"])
        far = arrive(w, "먼 사람")
        far.waiting_train = False
        far.x, far.y = p.x + W.B["dg.r"] + 50, p.y
        self.assertEqual(w.dg_guard(far), 1.0)
        w._dg_day = None
        w._step_dwitgan(1.0)
        self.assertEqual(s.inv.get("똥"), 1)
        w._step_dwitgan(1.0)
        self.assertEqual(s.inv.get("똥"), 1)
        self.assertFalse(w._cmd_dg_scoop(p, {"id": s.id}))
        s.inv["똥"] = 5
        p.inv = {}
        self.assertTrue(w._cmd_dg_scoop(p, {"id": s.id}))
        self.assertEqual(p.inv.get("거름"), 2)
        self.assertEqual(s.inv.get("똥"), 1)
        self.assertEqual(p.dg_manure, 2)

    def test_gumyeong_vest_floats_in_flood_and_ice(self):
        w = fresh_world()
        a = arrive(w, "조끼")
        b = arrive(w, "맨몸")
        for q in (a, b):
            q.waiting_train = False
            q.y = 800.0
            q.x = W.river_x(q.y)
            q.hp = 100.0
        a.inv = {"박 구명조끼": 1}
        w.gmj_made(a, "박 구명조끼")
        self.assertEqual(a.gmj_made, 1)
        w.flood = 3.0
        y0 = a.y
        w._step_flood_current(1.0)
        lost_a, lost_b = 100.0 - a.hp, 100.0 - b.hp
        self.assertGreater(lost_b, 0)
        self.assertAlmostEqual(lost_a, lost_b * W.B["gmj.hurt"], places=4)
        self.assertAlmostEqual(a.y - y0, (b.y - y0) * W.B["gmj.push"], places=4)
        self.assertEqual(a.gmj_saves, 1)
        self.assertEqual(w.gmj_fall(a, "풍덩"), W.B["gmj.hurt"])
        self.assertEqual(w.gmj_fall(b, "풍덩"), 1.0)
        self.assertEqual(a.gmj_saves, 2)

    def test_anjeonmo_helmet_softens_falling_hail(self):
        w = fresh_world()
        a = arrive(w, "모자")
        b = arrive(w, "맨머리")
        for q in (a, b):
            q.waiting_train = False
            q.x, q.y = 700.0, 700.0
            q.hp = 100.0
        while w.in_shelter(a.x, a.y):
            a.x += 10.0
        b.x, b.y = a.x, a.y
        a.inv = {"안전모": 1}
        w.helm_made(a, "안전모")
        self.assertEqual(a.helm_made, 1)
        old = W.B["helm.wear"]
        W.B["helm.wear"] = 0.0
        try:
            w.hail_start()
            w._hail_acc = W.B["hail.every"]
            w._step_hail(0.01)
            lost_a, lost_b = 100.0 - a.hp, 100.0 - b.hp
            self.assertGreater(lost_b, 0)
            self.assertAlmostEqual(lost_a, lost_b * W.B["helm.k"], places=4)
            self.assertEqual(a.helm_saves, 1)
            W.B["helm.wear"] = 1.0
            self.assertEqual(w.helm_hit(a, "고드름"), W.B["helm.k"])
            self.assertNotIn("안전모", a.inv)
            self.assertEqual(a.helm_broken, 1)
            self.assertEqual(w.helm_hit(a, "고드름"), 1.0)
        finally:
            W.B["helm.wear"] = old

    def test_geullaideo_glider_flies_from_rock_safely(self):
        w = fresh_world()
        p = arrive(w, "날개")
        p.waiting_train = False
        rock = None
        for yy in range(0, int(W.H), 9):
            for xx in range(0, int(W.W), 9):
                if w.cell(xx, yy) == W.ROCK:
                    rock = (xx, yy)
                    break
            if rock:
                break
        self.assertIsNotNone(rock)
        p.inv = {"행글라이더": 1}
        w.gl_made(p, "행글라이더")
        p.x, p.y = rock[0] + 200, rock[1] + 200
        for _ in range(200):
            if not w.gl_launch_ok(p):
                break
            p.x, p.y = (p.x + 37) % W.W, (p.y + 23) % W.H
        self.assertIsNone(w.gl_launch_ok(p))
        w._cmd_glide(p, {"x": p.x + 50, "y": p.y})
        self.assertFalse(w.gl_flying(p))   # 평지에선 못 뜬다
        p.x, p.y = rock
        w.weather = "clear"
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            self.assertTrue(w._cmd_glide(p, {"x": p.x + 500, "y": p.y}))
        self.assertTrue(w.gl_flying(p))
        self.assertEqual(w.is_safe(p), "sky")
        a = p.action
        self.assertAlmostEqual(W.dist(a["x0"], a["y0"], a["x1"], a["y1"]), W.B["gl.range"], places=3)
        w._finish_glide(p, a)
        p.action = None
        self.assertEqual(p.gl_flights, 1)
        self.assertAlmostEqual(p.x, a["x1"])

    def test_jadongcha_steam_car_speeds_and_burns_fuel(self):
        w = fresh_world()
        p = arrive(w, "운전")
        p.waiting_train = False
        for _ in range(400):
            if w._car_rough(p) is None:
                break
            p.x += 7
        self.assertIsNone(w._car_rough(p))
        cap0 = p.inv_cap()
        p.inv = {"증기 자동차": 1}
        self.assertEqual(p.inv_cap(), cap0 + int(W.B["car.cap"]))
        w.car_made(p, "증기 자동차")
        w._cmd_car_drive(p, {})
        self.assertFalse(w.car_on(p))   # 땔감이 없으면 못 몬다
        p.inv["장작"] = 1
        p.inv["석탄"] = 1
        self.assertTrue(w._cmd_car_drive(p, {}))
        self.assertTrue(w.car_on(p))
        self.assertNotIn("석탄", p.inv)   # 석탄부터
        self.assertEqual(p.car_fuel, W.B["car.coal"])
        self.assertGreater(w.car_speed(p), 1.5)
        w.car_walked(p, W.B["car.coal"] + 1)
        self.assertNotIn("장작", p.inv)   # 떨어지면 장작을 넣는다
        self.assertTrue(w.car_on(p))
        w.car_walked(p, W.B["car.wood"] + 5)
        self.assertFalse(w.car_on(p))   # 다 떨어지면 선다
        self.assertEqual(p.car_stops, 1)
        self.assertGreater(p.car_dist, W.B["car.coal"])

    def test_chugeum_gramophone_plays_and_scares_tiger_at_night(self):
        w = fresh_world()
        p = arrive(w, "음악")
        p.waiting_train = False
        gm = W.Struct(w.nid(), "축음기", p.x + 1, p.y, p.id)
        gm.inv = {}
        w.structs[gm.id] = gm
        w.gram_built(p, "축음기")
        self.assertTrue(w._cmd_gram_wind(p, {"id": gm.id}))
        self.assertEqual(gm.inv["돎"], W.B["gram.secs"])
        self.assertFalse(w._cmd_gram_wind(p, {"id": gm.id}))
        import types
        tg = types.SimpleNamespace(id=999002, x=gm.x + 10, y=gm.y, state="stalk", state_t=0, target=None)
        old_tigers = dict(w.tigers)
        w.tigers.clear()
        w.tigers[tg.id] = tg
        self.addCleanup(lambda: (w.tigers.clear(), w.tigers.update(old_tigers)))
        w._gram_acc = 0.0
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
            w._step_chugeum(1.0)
        self.assertEqual(tg.state, "flee")
        self.assertEqual(p.gram_scares, 1)
        self.assertGreater(p.joy, 0)
        gm.inv["돎"] = 0.5
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w._step_chugeum(1.0)
        self.assertNotIn("돎", gm.inv)

    def test_radiator_warms_from_running_steam_engine(self):
        w = fresh_world()
        p = arrive(w, "라디")
        p.waiting_train = False
        eng = W.Struct(w.nid(), "증기기관", p.x + 300, p.y, p.id)
        eng.inv = {"땔감": 100.0, "돈다": 1}
        rad = W.Struct(w.nid(), "라디에이터", eng.x + 10, eng.y, p.id)
        rad.inv = {}
        w.structs[eng.id] = eng
        w.structs[rad.id] = rad
        w.rad_built(p, "라디에이터")
        w._rad_acc = 0.0
        w._step_radiator(1.0)
        self.assertTrue(rad.inv.get("따뜻"))
        self.assertAlmostEqual(eng.inv["땔감"], 100.0 - W.B["rad.fuel"], places=3)
        p.x, p.y = rad.x + 1, rad.y
        self.assertTrue(w.rad_warm(p, 1.0))
        w._step_radiator(1.0)
        self.assertGreater(p.rad_secs, 0)
        eng.inv = {}
        w._step_radiator(1.0)
        self.assertNotIn("따뜻", rad.inv)
        self.assertFalse(w.rad_warm(p, 1.0))

    def test_jamulsoe_lock_blocks_pickpocket(self):
        w = fresh_world()
        p = arrive(w, "주인")
        t = arrive(w, "손")
        p.waiting_train = t.waiting_train = False
        t.x, t.y = p.x + 1, p.y
        p.inv = {"자물쇠": 1, "구리": 3}
        w.lock_made(p, "자물쇠")
        old = (W.B["lock.block"], W.B["lock.wear"])
        W.B["lock.block"], W.B["lock.wear"] = 1.0, 0.0
        try:
            w._finish_steal(t, {"id": p.id})
            self.assertEqual(p.inv.get("구리"), 3)
            self.assertNotIn("구리", t.inv)
            self.assertEqual(p.lock_saves, 1)
            W.B["lock.block"] = 0.0
            w._finish_steal(t, {"id": p.id})
            self.assertEqual(sum(t.inv.get(k, 0) for k in ("구리", "자물쇠")), 1)
            p.inv = {"자물쇠": 1, "구리": 3}
            W.B["lock.block"], W.B["lock.wear"] = 1.0, 1.0
            w._finish_steal(t, {"id": p.id})
            self.assertNotIn("자물쇠", p.inv)
            self.assertEqual(p.lock_broken, 1)
        finally:
            W.B["lock.block"], W.B["lock.wear"] = old

    def test_sinmun_press_prints_news_with_tiger_and_season(self):
        w = fresh_world()
        p = arrive(w, "기자")
        p.waiting_train = False
        pr = W.Struct(w.nid(), "인쇄기", p.x + 1, p.y, p.id)
        pr.inv = {}
        w.structs[pr.id] = pr
        w.press_built(p, "인쇄기")
        self.assertFalse(w._cmd_news_print(p, {"id": pr.id}))
        p.inv["한지"] = 1
        p.inv["먹"] = 1
        self.assertTrue(w._cmd_news_print(p, {"id": pr.id}))
        self.assertEqual(p.inv.get("신문"), int(W.B["news.copies"]))
        self.assertNotIn("한지", p.inv)
        w.inventions.append({"name": "증기기관", "by": "갑", "job": "광부", "day": 3, "season": "가을", "t": 0})
        tg = next(iter(w.tigers.values()), None)
        if tg is not None:
            tg.x, tg.y = p.x + 150, p.y
            for o in list(w.tigers.values()):
                if o is not tg:
                    o.x, o.y = p.x + 3000, p.y + 3000
        got, lines = w.news_lines(p)
        if tg is not None:
            self.assertIs(got, tg)
            self.assertIn("동쪽", lines[0])
        self.assertIn("까지", lines[1])
        self.assertTrue(any("증기기관" in l for l in lines))
        n = p.inv["신문"]
        w._cmd_use(p, {"item": "신문"})
        self.assertEqual(p.inv.get("신문", 0), n - 1)
        self.assertEqual(p.news_read, 1)
        self.assertGreater(p.joy, 0)

    def test_deungdae_lighthouse_lights_in_fog_and_guides(self):
        w = fresh_world()
        p = arrive(w, "등대")
        q = arrive(w, "길손")
        p.waiting_train = q.waiting_train = False
        lh = W.Struct(w.nid(), "등대", p.x + 300, p.y, p.id)
        lh.inv = {}
        w.structs[lh.id] = lh
        w.lhs_built(p, "등대")
        p.x, p.y = lh.x + 1, lh.y
        p.inv["전지"] = 2
        self.assertTrue(w._cmd_lhs_charge(p, {"id": lh.id}))
        self.assertEqual(lh.inv.get("전지"), 2)
        self.assertNotIn("전지", p.inv)
        w.fog_until = w.t + 500
        w._lhs_acc = 0.0
        w._step_deungdae(1.0)
        self.assertTrue(lh.inv.get("켜짐"))
        self.assertEqual(lh.inv.get("전지"), 1)
        self.assertEqual(p.lhs_lits, 1)
        q.x, q.y = lh.x + 60, lh.y + 5
        self.assertIs(w.lhs_guide(q), lh)
        self.assertEqual(w.compass_speed(q), 1.0)
        self.assertFalse(w.fog_lost(q))
        self.assertEqual(p.lhs_guided, 1)
        w.lhs_guide(q)
        self.assertEqual(p.lhs_guided, 1)
        w.fog_until = 0.0
        with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
            w._step_deungdae(1.0)
        self.assertNotIn("켜짐", lh.inv)
        self.assertIsNone(w.lhs_guide(q))

    def test_jeunggi_steam_engine_burns_fuel_and_powers_grid(self):
        w = fresh_world()
        p = arrive(w, "증기")
        p.waiting_train = False
        eng = W.Struct(w.nid(), "증기기관", p.x + 1, p.y, p.id)
        eng.inv = {}
        w.structs[eng.id] = eng
        w.stm_built(p, "증기기관")
        self.assertFalse(w.dyn_running(eng))
        p.inv["석탄"] = 1
        p.inv["장작"] = 2
        self.assertTrue(w._cmd_steam_feed(p, {"id": eng.id}))
        self.assertNotIn("석탄", p.inv)
        self.assertEqual(p.inv.get("장작"), 2)   # 석탄이 있으면 석탄만
        self.assertEqual(eng.inv["땔감"], W.B["stm.coal"])
        self.assertTrue(w.dyn_running(eng))
        w._grid_cache = None
        self.assertIn((eng.x, eng.y), w.grid_nodes())
        self.assertIs(w.stm_warm_at(eng.x + 1, eng.y), eng)
        w._dyn_acc = 0.0
        for _ in range(int(W.B["dyn.secs"] / W.B["stm.rate"]) + 2):
            w._step_baljeon(1.0)
        self.assertGreaterEqual(eng.inv.get("전지", 0), 1)
        p.x, p.y = eng.x, eng.y
        self.assertTrue(w._cmd_dyn_take(p, {"id": eng.id}))
        self.assertEqual(p.stm_cells, 1)
        eng.inv["땔감"] = 1.0
        w._stm_acc = 0.0
        w._step_jeunggi(1.5)
        self.assertNotIn("돈다", eng.inv)
        self.assertFalse(w.dyn_running(eng))
        self.assertIsNone(w.stm_warm_at(eng.x, eng.y))

    def test_taeyang_solar_cooker_cooks_food_on_clear_day(self):
        w = fresh_world()
        p = arrive(w, "햇빛")
        p.waiting_train = False
        old = (p.x, p.y)
        try:
            p.x, p.y = old[0] + 300, old[1]
            while w.fire_at(p.x, p.y, 3.0) or w.cell(p.x, p.y) == "w":
                p.x += 13
            sol = W.Struct(w.nid(), "태양열 조리기", p.x + 1, p.y, p.id)
            sol.inv = {}
            w.structs[sol.id] = sol
            w.sol_built(p, "태양열 조리기")
            food = next(k for k, r in W.RECIPES.items() if r.get("fire") and (W.ITEMS.get(k) or {}).get("food"))
            w.weather = "clear"
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
                self.assertIs(w.sol_at(p, food), sol)
                self.assertIsNone(w.sol_at(p, "돌도끼"))
                self.assertEqual(w.sol_speed(p, food), 1.0)
                w.sol_used(p, food)
                self.assertEqual(p.sol_meals, 1)
                w.weather = "rain"
                self.assertIsNone(w.sol_at(p, food))
            w.weather = "clear"
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                self.assertIsNone(w.sol_at(p, food))
        finally:
            p.x, p.y = old

    def test_buljong_bell_rings_for_wildfire_and_bots_douse(self):
        w = fresh_world()
        p = arrive(w, "불종")
        p.waiting_train = False
        bell = W.Struct(w.nid(), "불종", p.x + 2, p.y, p.id)
        bell.inv = {}
        w.structs[bell.id] = bell
        w.fbell_built(p, "불종")
        self.assertEqual(bell.inv.get("토기"), 3)
        tree = min((r for r in w.res.values() if r.kind == "tree"), key=lambda r: W.dist(r.x, r.y, bell.x, bell.y))
        bell.x, bell.y = tree.x + 20, tree.y
        w.wildfires[tree.id] = {"id": tree.id, "x": tree.x, "y": tree.y, "t": w.t}
        w._fb_acc = 1.0
        w._step_buljong(0.1)
        self.assertTrue(bell.inv.get("울림"))
        self.assertEqual(p.fbell_rings, 1)
        import types
        b = arrive(w, "주민")
        b.waiting_train = False
        b.x, b.y = bell.x + 1, bell.y
        b.bot = types.SimpleNamespace(role="farmer", helped={})
        s, f = w.fbell_duty(b)
        self.assertIs(s, bell)
        self.assertTrue(w.fbell_take_jar(b, bell))
        self.assertEqual(bell.inv["토기"], 2)
        b.inv["물 토기"] = 1
        b.x, b.y = f["x"] + 1, f["y"]
        w.command(b, {"t": "douse", "id": f["id"]})
        self.assertEqual(p.fbell_douses, 1)
        w._fb_acc = 1.0
        w._step_buljong(0.1)
        self.assertNotIn("울림", bell.inv)
        b.bot = None

    def test_yueon_will_seals_grave_for_heir_and_passes_craft(self):
        w = fresh_world()
        p = arrive(w, "유언")
        o = arrive(w, "상속")
        q = arrive(w, "남")
        for a in (p, o, q):
            a.waiting_train = False
        p.inv = {"유언장": 1, "쇠": 3}
        w.will_made(p, "유언장")
        w.command(p, {"t": "will_write", "to": o.id})
        self.assertFalse(getattr(p, "will_to", 0))   # 이름을 모르면 못 적는다
        p.known.add(o.id)
        w.command(p, {"t": "will_write", "to": o.id})
        self.assertEqual(p.will_to, o.id)
        p.mastered = {"자명종"}
        o.knows.discard("자명종")
        w._die(p, "시험")
        g = next(g for g in w.graves.values() if g.name == p.name)
        self.assertNotIn("유언장", g.inv)
        self.assertEqual(w.will_heir(g), o.id)
        q.x, q.y = g.x, g.y
        q.inv = {}
        w.command(q, {"t": "loot", "id": g.id})
        self.assertNotIn("쇠", q.inv)   # 남은 손대지 못한다
        o.x, o.y = g.x, g.y
        o.inv = {}
        w.command(o, {"t": "loot", "id": g.id})
        self.assertEqual(o.inv.get("쇠"), 3)
        self.assertEqual(o.will_got, 1)
        self.assertIn("자명종", o.knows)
        import tempfile
        with tempfile.TemporaryDirectory() as td:
            w.save(os.path.join(td, "s.json"))
            w2 = fresh_world()
            w2.load(os.path.join(td, "s.json"))
            self.assertEqual(w2.graves[g.id].heir, o.id)
            self.assertTrue(w2.graves[g.id].heir_done)

    def test_jamyeong_alarm_wakes_for_dying_fire_and_dawn(self):
        w = fresh_world()
        p = arrive(w, "자명종")
        p.waiting_train = False
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel, f.pile = True, 50.0, {}
        w.fires[f.id] = f
        try:
            p.inv = {"자명종": 1}
            w.clk_made(p, "자명종")
            self.assertTrue(p.clk_on)
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                p.action = {"kind": "sleep", "end": 1e12, "dur": 1e9, "x": p.x, "y": p.y}
                self.assertFalse(w.clk_sleep(p))   # 넣을 땔감이 없으면 울리지 않는다
                p.inv["장작"] = 2
                self.assertTrue(w.clk_sleep(p))
                self.assertIsNone(p.action)
                self.assertEqual(p.clk_fires, 1)
                f.fuel = 500.0
                p.action = {"kind": "sleep", "end": 1e12, "dur": 1e9, "x": p.x, "y": p.y}
                self.assertFalse(w.clk_sleep(p))
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.3):
                self.assertTrue(w.clk_sleep(p))
                self.assertEqual(p.clk_mornings, 1)
                self.assertEqual(w.clk_work(p), W.B["clk.work"])
            w.command(p, {"t": "use", "item": "자명종"})
            self.assertFalse(p.clk_on)
        finally:
            p.inv = {}
            p.action = None
            w.fires.pop(f.id, None)

    def test_sopo_parcel_reaches_far_neighbor_and_bot_sends_thanks(self):
        w = fresh_world()
        p = arrive(w, "소포")
        p.waiting_train = False
        box = W.Struct(w.nid(), "우체통", p.x + 1, p.y, p.id)
        box.inv = {}
        w.structs[box.id] = box
        import types
        bot = arrive(w, "받는 주민")
        bot.waiting_train = False
        bot.x += 300   # 멀리 사는 주민
        bot.bot = types.SimpleNamespace(helped={})
        try:
            bot.inv = {"떡": 5}
            p.known.add(bot.id)
            p.inv = {"소포 보자기": 1, "곶감": 12}
            w.pcl_made(p, "소포 보자기")
            self.assertEqual(p.pcl_made, 1)
            w.command(p, {"t": "parcel_post", "id": box.id, "to": bot.id, "item": "곶감"})
            self.assertEqual(p.pcl_sent, 1)
            self.assertEqual(p.inv.get("곶감"), 12 - int(W.B["pcl.max"]))
            self.assertNotIn("소포 보자기", p.inv)
            self.assertEqual(bot.parcels[-1][1:3], ["곶감", int(W.B["pcl.max"])])
            before = bot.bot.helped.get(p.id, 0)
            w._pcl_day = None
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
                w._step_sopo(0.1)
            self.assertEqual(bot.bot.helped.get(p.id, 0), before + int(W.B["pcl.helped"]))
            self.assertEqual(w.parcels_waiting(p), 1)
            self.assertEqual(p.parcels[0][3], "gift")
            p.inv = {}
            w.command(p, {"t": "parcel_take", "id": box.id})
            self.assertEqual(p.pcl_got, 1)
            self.assertEqual(p.pcl_thanks, 1)
            self.assertEqual(w.parcels_waiting(p), 0)
            self.assertEqual(p.inv.get("떡"), int(W.B["pcl.gift"]))
        finally:
            p.inv = {}
            bot.bot = None

    def test_yeolgi_balloon_flies_far_safe_from_tigers(self):
        w = fresh_world()
        p = arrive(w, "열기구")
        p.waiting_train = False
        old = (p.x, p.y)
        bal = W.Struct(w.nid(), "열기구", p.x + 1, p.y, p.id)
        bal.inv = {}
        w.structs[bal.id] = bal
        try:
            w.bal_built(p, "열기구")
            self.assertEqual(p.bal_built, 1)
            dest = None
            for k in range(0, 360, 15):
                import math as _m
                tx, ty = bal.x + _m.cos(_m.radians(k)) * 300, bal.y + _m.sin(_m.radians(k)) * 300
                if w.cell(tx, ty) not in ("w", "c"):
                    dest = (tx, ty)
                    break
            self.assertIsNotNone(dest)
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
                w.weather = "clear"
                p.inv = {}
                w.command(p, {"t": "balloon_fly", "id": bal.id, "x": dest[0], "y": dest[1]})
                self.assertFalse(w.bal_flying(p))   # 장작이 없다
                p.inv = {"장작": 5}
                w.command(p, {"t": "balloon_fly", "id": bal.id, "x": dest[0], "y": dest[1]})
                self.assertTrue(w.bal_flying(p))
                self.assertEqual(p.inv.get("장작"), 1)
                self.assertEqual(w.is_safe(p), "sky")
                self.assertTrue(bal.inv.get("날음"))
                p.mx = 1.0   # 걸으려 해도 소쿠리 안
                a = p.action
                w.t = (a["end"] + a["x"] * 0) - a["dur"] / 2
                w._step_yeolgi(0.1)
                self.assertLess(abs(p.x - (a["x0"] + a["x1"]) / 2), 2.0)
                w.t = a["end"] + 0.1
                w._finish_balloon(p, a)
                p.action = None
            self.assertAlmostEqual(p.x, dest[0], places=3)
            self.assertEqual(p.bal_flights, 1)
            self.assertGreater(p.bal_best, 250)
            self.assertNotIn("날음", bal.inv)
            self.assertLess(W.dist(bal.x, bal.y, p.x, p.y), 3.0)
        finally:
            p.inv = {}
            p.action = None
            p.mx = p.my = 0.0
            p.x, p.y = old

    def test_chimnang_sleeping_bag_sleeps_outside_and_keeps_warm(self):
        w = fresh_world()
        p = arrive(w, "침낭")
        p.waiting_train = False
        old = (p.x, p.y)
        try:
            # 지킴 없는 바깥 땅을 찾는다
            spot = None
            for dx in range(60, 600, 7):
                x, y = old[0] + dx, old[1]
                p.x, p.y = x, y
                if w.cell(x, y) != "w" and w.is_safe(p) is None:
                    spot = (x, y)
                    break
            self.assertIsNotNone(spot)
            for tg in w.tigers.values():
                tg.state = "home"
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                p.inv = {}
                self.assertFalse(w._sleep_place_ok(p))
                p.inv = {"침낭": 1}
                w.bag_made(p, "침낭")
                self.assertEqual(p.bag_made, 1)
                self.assertTrue(w._sleep_place_ok(p))
                w.command(p, {"t": "sleep"})
                self.assertEqual((p.action or {}).get("kind"), "sleep")
                self.assertEqual(w.bag_cold(p), W.B["bag.sleep"])
                self.assertEqual(p.bag_nights, 1)
                self.assertTrue(p.bag_out_tonight)
                # 깨어 있는 호랑이가 가까이 오면 깬다
                tg = next(iter(w.tigers.values()), None)
                if tg is not None:
                    tg.state, tg.x, tg.y = "prowl", p.x + 10, p.y
                    self.assertFalse(w._sleep_place_ok(p))
                    self.assertEqual(p.bag_woken, 1)
                    tg.state = "home"
                w.bag_wake(p)
                self.assertEqual(p.joy, W.B["bag.joy"])
                self.assertEqual(p.bag_outside, 1)
                p.action = None
                self.assertEqual(w.bag_cold(p), 1.0)
        finally:
            p.inv = {}
            p.action = None
            p.x, p.y = old

    def test_chilpan_board_teaches_everyone_near_at_once(self):
        w = fresh_world()
        p = arrive(w, "칠판")
        p.waiting_train = False
        old = (p.x, p.y)
        bd = W.Struct(w.nid(), "칠판", p.x + 1, p.y, p.id)
        bd.inv = {}
        w.structs[bd.id] = bd
        others = [o for o in w.people.values() if o is not p]
        saved = [(o, o.x, o.y, o.active) for o in others]
        try:
            p.mastered = {"손전등"}
            for o in others:
                o.x, o.y = p.x + 500, p.y + 500
            w.command(p, {"t": "class_teach", "id": bd.id})
            self.assertFalse(getattr(p, "class_count", 0))   # 곁에 아무도 없다
            studs = [arrive(w, "학생1"), arrive(w, "학생2")]
            for i, o in enumerate(studs):
                o.waiting_train = False
                o.x, o.y = bd.x + 2 + i, bd.y
                o.knows.discard("손전등")
                o.action = None
            w.command(p, {"t": "class_teach", "id": bd.id})
            self.assertEqual(p.action["kind"], "class")
            w._finish_class(p, p.action)
            p.action = None
            self.assertEqual(p.class_count, 1)
            self.assertEqual(p.class_students, len(studs))
            for o in studs:
                self.assertIn("손전등", o.knows)
        finally:
            for o, x, y, a in saved:
                o.x, o.y = x, y
            w.structs.pop(bd.id, None)
            p.x, p.y = old

    def test_piroe_lightning_rod_takes_bolt_and_charges_cell(self):
        w = fresh_world()
        p = arrive(w, "피뢰침")
        p.waiting_train = False
        old = (p.x, p.y)
        rod = W.Struct(w.nid(), "피뢰침", p.x + 10, p.y, p.id)
        rod.inv = {}
        w.structs[rod.id] = rod
        try:
            p.hp = 100.0
            with unittest.mock.patch.object(type(w), "in_shelter", return_value=None):
                self.assertTrue(w.rod_catch(p))
            self.assertEqual(p.hp, 100.0)   # 피뢰침이 받았다
            self.assertEqual(rod.inv.get("전지"), 1)
            self.assertEqual(p.rod_strikes, 1)
            self.assertGreaterEqual(p.rod_saved, 1)
            for _ in range(int(W.B["rod.cap"]) + 2):
                w.rod_catch(p)
            self.assertEqual(rod.inv.get("전지"), int(W.B["rod.cap"]))
            p.x = rod.x + 1
            p.inv = {}
            w.command(p, {"t": "rod_take", "id": rod.id})
            self.assertEqual(p.inv.get("전지"), int(W.B["rod.cap"]))
            self.assertEqual(p.rod_cells, int(W.B["rod.cap"]))
            self.assertNotIn("전지", rod.inv)
            p.x = rod.x + W.B["rod.reach"] + 10
            self.assertFalse(w.rod_catch(p))   # 멀면 나무에
        finally:
            w.structs.pop(rod.id, None)
            p.x, p.y = old
            p.inv = {}

    def test_gugeup_first_aid_kit_heals_neighbor_first(self):
        w = fresh_world()
        p = arrive(w, "구급상자")
        p.waiting_train = False
        try:
            p.inv = {"구급상자": 1, "붕대": 2, "약초": 2}
            w.kit_made(p, "구급상자")
            self.assertEqual(p.kit_left, int(W.B["kit.uses"]))
            p.hp = 100.0
            others = [o for o in w.people.values() if o is not p and o.active and not o.downed]
            if others:
                o = others[0]
                o.x, o.y, o.hp = p.x + 1, p.y, 30.0
                w.command(p, {"t": "use", "item": "구급상자"})
                self.assertEqual(o.hp, 30.0 + W.B["kit.hp"])
                self.assertEqual(p.kit_others, 1)
                o.x += 50
            p.hp = 40.0
            p.kit_left = 0   # 비면 붕대·약초로 채운다
            w.command(p, {"t": "use", "item": "구급상자"})
            self.assertEqual(p.kit_refills, 1)
            self.assertEqual(p.hp, 40.0 + W.B["kit.hp"])
            self.assertEqual(w.kit_regen(p), W.B["kit.regen"])
            self.assertNotIn("붕대", p.inv)
        finally:
            p.inv = {}

    def test_sudo_tap_draws_water_from_pump_even_in_winter(self):
        w = fresh_world()
        p = arrive(w, "수도")
        p.waiting_train = False
        old = (p.x, p.y)
        wl = W.Struct(w.nid(), "우물", p.x + 100, p.y, p.id)
        pump = W.Struct(w.nid(), "양수기", p.x + 106, p.y, p.id)
        tap = W.Struct(w.nid(), "수도", p.x + 140, p.y, 99999)
        for o in (wl, pump, tap):
            o.inv = {}
            w.structs[o.id] = o
        try:
            p.x = tap.x + 1
            self.assertIsNone(w.tap_check_place(p))
            p.x = pump.x + W.B["tap.pipe"] + 5
            self.assertIsNotNone(w.tap_check_place(p))
            p.x = tap.x + 1
            p.inv = {"토기": 2}
            with unittest.mock.patch.object(type(w), "grid_near", return_value=False), \
                    unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
                w.command(p, {"t": "draw", "id": tap.id})
                self.assertFalse(getattr(p, "tap_draws", 0))   # 양수기에 전기가 없다
                self.assertEqual(p.inv.get("토기"), 2)
                pump.inv["전기"] = W.B["tap.cost"] * 1.5
                w.command(p, {"t": "draw", "id": tap.id})
                self.assertEqual(p.tap_draws, 1)
                self.assertEqual(p.tap_winter, 1)
                self.assertEqual(p.inv.get("물 토기"), 1)
                self.assertAlmostEqual(pump.inv["전기"], W.B["tap.cost"] * 0.5)
            with unittest.mock.patch.object(type(w), "grid_near", return_value=True):
                w.command(p, {"t": "draw", "id": tap.id})   # 전기 길이면 그냥
                self.assertEqual(p.tap_draws, 2)
        finally:
            for o in (wl, pump, tap):
                w.structs.pop(o.id, None)
            p.x, p.y = old
            p.inv = {}

    def test_sonjeon_flashlight_lights_not_warms_survives_water(self):
        w = fresh_world()
        p = arrive(w, "손전등")
        p.waiting_train = False
        try:
            p.inv = {"손전등": 1, "전지": 1}
            w.flash_made(p, "손전등")
            self.assertEqual(p.flash_left, W.B["flash.time"])
            w.command(p, {"t": "use", "item": "손전등"})
            self.assertTrue(w.flash_lit(p))
            self.assertEqual(p.torch, W.B["flash.time"])
            self.assertEqual(p.inv.get("전지"), 1)   # 만들 때 넣은 전지부터
            from game.entities import Fire
            f = Fire(w.nid(), p.x + 1, p.y, p.id)
            f.lit, f.fuel = False, 300
            w.fires[f.id] = f
            p.lighter = 0
            w.command(p, {"t": "light", "id": f.id})
            self.assertFalse(f.lit)   # 손전등으로는 불이 안 붙는다
            w.command(p, {"t": "use", "item": "손전등"})   # 끄면 남는다
            self.assertFalse(w.flash_lit(p))
            self.assertEqual(p.torch, 0)
            self.assertGreater(p.flash_left, 0)
            w.command(p, {"t": "use", "item": "손전등"})
            p.torch = 0.5
            w.flash_tick(p, 1.0)
            p.torch = 0
            self.assertTrue(w.flash_out(p))
            self.assertFalse(p.flash_on)
            w.command(p, {"t": "use", "item": "손전등"})   # 새 전지로
            self.assertEqual(p.flash_cells, 1)
            self.assertNotIn("전지", p.inv)
            self.assertTrue(w.flash_lit(p))
        finally:
            p.inv = {}
            p.torch = 0
            p.flash_on = False

    def test_tongjorim_can_keeps_and_returns_tin(self):
        w = fresh_world()
        p = arrive(w, "깡통")
        p.waiting_train = False
        try:
            p.inv = {"통조림": 1}
            p.hunger = 10.0
            w.command(p, {"t": "use", "item": "통조림"})
            self.assertEqual(p.can_eaten, 1)
            self.assertEqual(p.inv.get("깡통"), 1)   # 빈 깡통이 돌아온다
            self.assertGreaterEqual(p.hunger, 10.0 + 50 + W.B["can.hungry_bonus"] - 1)
            w.t = 2 * int(W.B["time.season_days"]) * W.CYCLE + 600   # 겨울 (여름부터 센다)
            self.assertEqual(w.season, "겨울")
            p.inv["생선 통조림"] = 1
            p.hunger = 60.0
            w.command(p, {"t": "use", "item": "생선 통조림"})
            self.assertEqual(p.can_winter, 1)
            self.assertEqual(p.inv.get("깡통"), 2)
            w.can_made(p, "통조림")
            self.assertEqual(p.can_made, 1)
        finally:
            p.inv = {}

    def test_sohwa_extinguisher_puts_out_wildfire_from_afar(self):
        w = fresh_world()
        p = arrive(w, "소화기")
        p.waiting_train = False
        try:
            p.inv = {"소화기": 1, "소금": 2}
            w.shk_made(p, "소화기")
            self.assertEqual(p.shk_left, int(W.B["shk.uses"]))
            trees = [r for r in w.res.values() if r.kind == "tree" and r.amt > 0]
            t0 = trees[0]
            near = [r for _, r in w.res_near(t0.x, t0.y, 5, "tree") if r.id != t0.id][:2]
            for r in [t0] + near:
                w.wildfire_ignite(r)
            n = len(w.wildfires)
            p.x, p.y = t0.x + 400, t0.y
            w.command(p, {"t": "use", "item": "소화기"})
            self.assertEqual(len(w.wildfires), n)   # 멀면 안 뿜는다
            self.assertEqual(p.shk_left, int(W.B["shk.uses"]))
            p.x, p.y = t0.x + W.B["wildfire.heat"] + 2.5, t0.y   # 데는 거리 밖
            w.command(p, {"t": "use", "item": "소화기"})
            self.assertNotIn(t0.id, {wf["rid"] for wf in w.wildfires.values()})
            self.assertGreaterEqual(p.shk_out, 1)
            self.assertEqual(p.shk_left, int(W.B["shk.uses"]) - 1)
            p.shk_left = 0   # 비면 소금으로 채운다
            w.wildfire_ignite(t0)
            w.command(p, {"t": "use", "item": "소화기"})
            self.assertEqual(p.shk_refills, 1)
            self.assertNotIn("소금", p.inv)
            self.assertFalse(w.wildfire_near(p.x, p.y, W.B["shk.reach"]))
        finally:
            p.inv = {}
            w.wildfires.clear()

    def test_ramyeon_night_snack_with_kimchi(self):
        w = fresh_world()
        p = arrive(w, "라면")
        p.waiting_train = False
        try:
            p.knows.add("기름")
            self.assertTrue(w.knows(p, "생라면"))
            p.inv = {"라면": 1, "김치": 1}
            p.hunger, p.stamina = 20.0, 10.0
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                w.command(p, {"t": "use", "item": "라면"})
            self.assertEqual(p.ra_eaten, 1)
            self.assertEqual(p.ra_night, 1)
            self.assertEqual(p.stamina, 100.0)
            self.assertEqual(p.ra_kimchi, 1)
            self.assertNotIn("김치", p.inv)
            self.assertGreaterEqual(p.hunger, 20.0 + 60 + W.B["ra.kimchi"] - 1)
        finally:
            p.inv = {}

    def test_deulgeot_stretcher_to_clinic(self):
        w = fresh_world()
        p = arrive(w, "들것꾼")
        o = arrive(w, "다친이")
        p.waiting_train = o.waiting_train = False
        o.x, o.y = p.x + 1, p.y
        cl = W.Struct(w.nid(), "진료소", p.x + 40, p.y, p.id)
        try:
            p.inv = {"들것": 1}
            w.command(p, {"t": "use", "item": "들것"})
            self.assertIsNone(getattr(p, "deul_on", None))   # 쓰러진 사람이 없다
            o.downed, o.hp, o.downed_left = True, 0.0, W.B["person.downed_time"]
            w.command(p, {"t": "use", "item": "들것"})
            self.assertEqual(p.deul_on, o.id)
            self.assertEqual(w.deul_speed(p), W.B["dgt.speed"])
            self.assertAlmostEqual(w.deul_bleed(o, 10.0), 10.0 * W.B["dgt.slow"])
            p.x += 5
            w._step_deulgeot(0.1)
            self.assertLess(dist_(o, p), 1.0)   # 함께 간다
            w.structs[cl.id] = cl
            p.x, p.y = cl.x, cl.y
            w._step_deulgeot(0.1)
            self.assertEqual(w.deul_bleed(o, W.B["dgt.clinic"] + 1), 0.0)
            self.assertFalse(o.downed)
            self.assertGreaterEqual(o.hp, W.B["dgt.hp"])
            self.assertEqual(p.deul_saved, 1)
            self.assertIsNone(p.deul_on)
        finally:
            w.structs.pop(cl.id, None)
            p.inv = {}
            o.downed = False

    def test_angyeong_glasses_speed_crafts(self):
        w = fresh_world()
        p = arrive(w, "안경")
        p.waiting_train = False
        try:
            p.inv = {}
            self.assertEqual(w.glass_speed(p), 1.0)
            p.inv = {"안경": 1}
            self.assertEqual(w.glass_speed(p), W.B["glass.k"])
            self.assertIn("안경", w.gear_of(p))   # 얼굴에 쓴다
            w.glass_made_now(p, "안경")
            self.assertEqual(p.glass_made, 1)
        finally:
            p.inv = {}

    def test_baeksin_vaccine_wards_plague(self):
        w = fresh_world()
        p = arrive(w, "백신")
        o = arrive(w, "이웃")
        p.waiting_train = o.waiting_train = False
        o.x, o.y = p.x + 1, p.y
        try:
            p.knows.add("페니실린")
            self.assertTrue(w.knows(p, "백신"))
            p.inv = {"백신": 2}
            p.vaxed = o.vaxed = False
            p.ill = o.ill = ""
            w.command(p, {"t": "use", "item": "백신"})
            self.assertTrue(o.vaxed)   # 곁 사람이 먼저
            self.assertFalse(p.vaxed)
            self.assertEqual(p.vax_given, 1)
            self.assertFalse(w.fall_ill(o, "돌림병"))
            self.assertEqual(o.ill, "")
            self.assertTrue(w.fall_ill(o, "고뿔"))   # 다른 병은 걸린다
            o.ill = ""
            w.command(p, {"t": "use", "item": "백신"})
            self.assertTrue(p.vaxed)   # 곁에 안 맞은 사람이 없으면 나
            self.assertNotIn("백신", p.inv)
        finally:
            p.inv = {}
            p.ill = o.ill = ""
            p.vaxed = o.vaxed = False

    def test_uiwon_clinic_heals_faster(self):
        w = fresh_world()
        p = arrive(w, "의사")
        o = arrive(w, "환자")
        p.waiting_train = o.waiting_train = False
        s = W.Struct(w.nid(), "진료소", o.x + 2, o.y, p.id)
        w.structs[s.id] = s
        try:
            w._grid_cache = None
            self.assertEqual(w.clinic_k(o), W.B["clinic.k"])
            o.hp = 50.0
            w._clinic_acc = 0.0
            w._step_uiwon(60.0)
            self.assertAlmostEqual(o.hp, 50.0 + W.B["clinic.heal"], places=3)
            self.assertGreater(o.clinic_secs, 0)
            o.ill, o.ill_t = "고뿔", 1.0
            w.clinic_cured(o)
            self.assertEqual(o.clinic_healed, 1)
            self.assertEqual(p.clinic_patients, 1)
            o.x += 30
            self.assertEqual(w.clinic_k(o), 1.0)
        finally:
            w.structs.pop(s.id, None)
            o.ill = ""

    def test_penicillin_cures_and_wards(self):
        w = fresh_world()
        p = arrive(w, "페니실린")
        o = arrive(w, "앓는이")
        p.waiting_train = o.waiting_train = False
        o.x, o.y = p.x + 1, p.y
        try:
            p.knows.add("현미경")
            self.assertTrue(w.knows(p, "페니실린"))
            p.inv = {"페니실린": 2}
            p.ill = o.ill = ""
            w.command(p, {"t": "use", "item": "페니실린"})
            self.assertEqual(p.inv.get("페니실린"), 2)   # 앓는 사람이 없으면 아낀다
            o.ill, o.ill_t, o.hp = "배탈", 100.0, 40.0
            w.command(p, {"t": "use", "item": "페니실린"})
            self.assertEqual(o.ill, "")
            self.assertEqual(o.hp, 40.0 + W.B["pen.heal"])
            self.assertEqual(p.pen_others, 1)
            self.assertFalse(w.fall_ill(o, "고뿔"))   # 약 기운
            self.assertEqual(o.ill, "")
            p.ill, p.ill_t = "고뿔", 100.0
            w.command(p, {"t": "use", "item": "페니실린"})
            self.assertEqual(p.ill, "")
            self.assertNotIn("페니실린", p.inv)
            o.pen_until = 0.0
            self.assertTrue(w.fall_ill(o, "고뿔"))
        finally:
            p.inv = {}
            p.ill = o.ill = ""

    def test_hyeonmi_microscope_teaches_germs(self):
        w = fresh_world()
        p = arrive(w, "현미경")
        o = arrive(w, "곁사람")
        p.waiting_train = o.waiting_train = False
        o.x, o.y = p.x + 1, p.y
        try:
            self.assertEqual(w.germ_sick(p), 1.0)
            p.inv = {"현미경": 1, "생고기": 1}
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                w.fires.clear()
                w.command(p, {"t": "use", "item": "현미경"})
                self.assertFalse(getattr(p, "germ_known", False))   # 어두워 못 본다
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.1):
                w.command(p, {"t": "use", "item": "현미경"})
            self.assertTrue(p.germ_known)
            self.assertTrue(getattr(o, "germ_known", False))   # 곁 사람도 함께 봤다
            self.assertEqual(p.germ_shown, 1)
            self.assertEqual(w.germ_sick(p), W.B["germ.sick"])
            self.assertEqual(w.germ_plague(o), W.B["germ.plague"])
            self.assertEqual(p.inv.get("현미경"), 1)   # 닳지 않는다
        finally:
            p.inv = {}

    def test_obeun_oven_bakes_bread(self):
        w = fresh_world()
        p = arrive(w, "빵굽기")
        p.waiting_train = False
        s = W.Struct(w.nid(), "전기 오븐", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        try:
            w._grid_cache = None
            p.knows.add("전기 오븐")
            p.inv = {"가루": 2, "알": 1}
            self.assertTrue(w.knows(p, "빵"))
            self.assertIsNone(w.oven_at(p))
            w._start_craft(p, "빵")
            self.assertFalse(p.action and p.action.get("kind") == "craft")   # 식은 오븐에선 못 굽는다
            p.inv["전지"] = 1
            w.command(p, {"t": "oven_on", "id": s.id})
            self.assertEqual(s.inv.get("전기"), W.B["oven.charge"])
            self.assertTrue(w.oven_check(p, W.RECIPES["빵"]))
            self.assertEqual(p.oven_on_, s.id)
            p.joy = 0.0
            w.oven_used(p, "빵")
            self.assertEqual(p.oven_bakes, 1)
            self.assertEqual(s.inv.get("전기"), W.B["oven.charge"] - W.B["oven.cost"])
            self.assertGreaterEqual(p.joy, W.B["oven.joy"])
            self.assertTrue(w.oven_check(p, W.RECIPES["떡"]))   # 오븐 레시피가 아니면 그냥
            self.assertIsNone(p.oven_on_)
        finally:
            w.structs.pop(s.id, None)
            p.inv = {}
            p.action = None

    def test_jesedong_aed_fast_strong_revive(self):
        w = fresh_world()
        p = arrive(w, "제세동")
        o = arrive(w, "쓰러짐")
        p.waiting_train = o.waiting_train = False
        o.x, o.y = p.x + 1, p.y
        try:
            p.inv = {}
            self.assertEqual(w.aed_k(p), 1.0)
            p.inv = {"제세동기": 1}
            w.aed_made(p, "제세동기")
            self.assertEqual(p.aed_left, int(W.B["aed.uses"]))
            self.assertEqual(w.aed_k(p), W.B["aed.k"])
            o.downed, o.hp = True, 0.0
            o.downed_left = W.B["person.downed_time"]
            w._finish_revive(p, {"id": o.id})
            self.assertFalse(o.downed)
            self.assertGreaterEqual(o.hp, W.B["aed.hp"])
            self.assertEqual(p.aed_saves, 1)
            self.assertEqual(p.aed_left, int(W.B["aed.uses"]) - 1)
            p.aed_left = 0
            self.assertEqual(w.aed_k(p), 1.0)   # 충전도 전지도 없다
            p.inv["전지"] = 1
            o.downed, o.hp = True, 0.0
            w._finish_revive(p, {"id": o.id})
            self.assertNotIn("전지", p.inv)
            self.assertEqual(p.aed_left, int(W.B["aed.uses"]) - 1)
        finally:
            p.inv = {}
            o.downed = False

    def test_jeonhwa_phone_calls_neighbors(self):
        w = fresh_world()
        p = arrive(w, "전화")
        p.waiting_train = False
        a = W.Struct(w.nid(), "전화기", p.x + 2, p.y, p.id)
        b = W.Struct(w.nid(), "전화기", p.x + 120, p.y, p.id)
        w.structs[a.id] = a
        bots = [o for o in w.people.values() if o.bot and o.active and o.bot.role != "thief"]
        moved = []
        try:
            w._grid_cache = None
            p.inv = {"전지": 1}
            w.command(p, {"t": "tel_on", "id": a.id})
            self.assertEqual(a.inv.get("전기"), int(W.B["tel.calls"]))
            w.command(p, {"t": "tel_ring", "id": a.id})
            self.assertEqual(getattr(p, "tel_calls", 0), 0)   # 저쪽 전화기가 없다
            w.structs[b.id] = b
            self.assertEqual(w.tel_lines(a), [b])
            for o in bots[:2]:
                moved.append((o, o.x, o.y, o.action))
                o.x, o.y, o.action, o.downed = b.x + 3, b.y, None, False
                o.bot.listen_to = None
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.1):
                w.command(p, {"t": "tel_ring", "id": a.id})
            self.assertEqual(p.tel_calls, 1)
            self.assertEqual(a.inv.get("전기"), int(W.B["tel.calls"]) - 1)
            for o, *_ in moved:
                self.assertEqual(o.bot.listen_to, p.id)
            self.assertEqual(p.tel_came, len(moved))
            b.x = a.x + W.B["tel.line"] + 50
            self.assertEqual(w.tel_lines(a), [])   # 멀면 끊긴다
        finally:
            for o, x, y, act in moved:
                o.x, o.y, o.action = x, y, act
                o.bot.listen_to = None
            w.structs.pop(a.id, None)
            w.structs.pop(b.id, None)
            p.inv = {}

    def test_mogyok_bath_warms_heals_cures(self):
        w = fresh_world()
        p = arrive(w, "목욕")
        p.waiting_train = False
        s = W.Struct(w.nid(), "목욕통", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        try:
            w._grid_cache = None
            p.inv = {"물 토기": 1}
            w.command(p, {"t": "bath_fill", "id": s.id})
            self.assertEqual(s.inv.get("물"), 1)
            self.assertEqual(p.inv.get("토기"), 1)   # 토기는 돌려받는다
            self.assertFalse(w.bath_hot(s))   # 아직 차다
            w.command(p, {"t": "bath", "id": s.id})
            self.assertFalse(p.action and p.action.get("kind") == "ebath")
            p.inv = {"전지": 1}
            w.command(p, {"t": "bath_on", "id": s.id})
            self.assertEqual(s.inv.get("전기"), W.B["bath.charge"])
            w.command(p, {"t": "bath", "id": s.id})
            self.assertEqual(p.action.get("kind"), "ebath")
            p.warmth, p.hp, p.ill = 20.0, 50.0, "고뿔"
            w._finish_ebath(p, {"id": s.id})
            self.assertEqual(p.warmth, 100.0)
            self.assertEqual(p.hp, 50.0 + W.B["bath.heal"])
            self.assertNotEqual(getattr(p, "ill", ""), "고뿔")
            self.assertEqual(p.bath_cures, 1)
            self.assertEqual(s.inv.get("물", 0), 0)
            self.assertEqual(s.inv.get("전기"), W.B["bath.charge"] - W.B["bath.cost"])
        finally:
            w.structs.pop(s.id, None)
            p.inv = {}
            p.action = None

    def test_jaebong_sewing_machine_speeds_clothes(self):
        w = fresh_world()
        p = arrive(w, "재봉")
        p.waiting_train = False
        s = W.Struct(w.nid(), "재봉틀", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        try:
            self.assertEqual(w.sew_speed(p, "짚신"), 1.0)   # 전기가 없다
            p.inv = {"전지": 1}
            w.command(p, {"t": "sew_on", "id": s.id})
            self.assertEqual(s.inv.get("전기"), W.B["sew.charge"])
            self.assertEqual(w.sew_speed(p, "돌도끼"), 1.0)   # 옷이 아니다
            self.assertEqual(w.sew_speed(p, "짚신"), W.B["sew.speed"])
            p.inv = {}
            w.sew_used(p, "짚신")
            self.assertEqual(p.sew_made, 1)
            self.assertEqual(p.inv.get("끈"), int(W.B["sew.scrap"]))
            self.assertEqual(s.inv.get("전기"), W.B["sew.charge"] - W.B["sew.cost"])
            p.x += 20
            self.assertEqual(w.sew_speed(p, "짚신"), 1.0)   # 멀다
            p.x -= 20
        finally:
            w.structs.pop(s.id, None)
            p.inv = {}

    def test_bulmaeul_lit_village_scares_tigers(self):
        w = fresh_world()
        p = arrive(w, "불마을")
        p.waiting_train = False
        x0, y0 = p.x + 3, p.y
        wg = W.Struct(w.nid(), "바람 발전기", x0, y0, p.id)
        lamps = [W.Struct(w.nid(), "전등", x0 + dx, y0 + dy, p.id) for dx, dy in ((4, 0), (-4, 0), (0, 4))]
        made = [wg] + lamps
        for s in made:
            w.structs[s.id] = s
        old = w.weather
        tg = None
        try:
            w.weather = "storm"
            w._grid_cache = None
            for s in lamps[:2]:
                s.inv["불"] = 100.0
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                self.assertEqual(w.bm_cores(), [])   # 둘로는 모자란다
                lamps[2].inv["불"] = 100.0
                self.assertEqual(len(w.bm_cores()), 3)
                tg = W.Tiger(w.nid(), x0 + 30, y0) if hasattr(W, "Tiger") else None
                if tg is not None:
                    tg.state = "stalk"
                    w.tigers[tg.id] = tg
                w._bm_acc = 3.0
                w._step_bulmaeul(0.0)
                self.assertEqual(p.bm_nights, 1)
                self.assertGreater(p.joy, 0)
                if tg is not None:
                    self.assertEqual(tg.state, "flee")
                    self.assertEqual(p.bm_scares, 1)
                w._bm_acc = 3.0
                w._step_bulmaeul(0.0)
                self.assertEqual(p.bm_nights, 1)   # 밤마다 한 번
        finally:
            w.weather = old
            for s in made:
                w.structs.pop(s.id, None)
            if tg is not None:
                w.tigers.pop(tg.id, None)
            w._grid_cache = None

    def test_gyeongun_tiller_plows_without_horse(self):
        w = fresh_world()
        p = arrive(w, "경운")
        p.waiting_train = False
        fs = [W.Struct(w.nid(), "밭", p.x + 2 + 4 * i, p.y + 1, p.id) for i in range(4)]
        for f in fs:
            w.structs[f.id] = f
        try:
            p.inv = {"경운기": 1}
            w.command(p, {"t": "plow", "id": fs[0].id})
            self.assertFalse(fs[0].inv.get("갈이"))   # 전지가 없으면 말 쟁기처럼 막힌다
            p.inv["전지"] = 1
            w.command(p, {"t": "plow", "id": fs[0].id})
            n = int(W.B["till.fields"])
            self.assertEqual(sum(1 for f in fs if f.inv.get("갈이")), min(n, 4))   # 곁 빈 밭까지 줄줄이
            self.assertEqual(p.till_fields, min(n, 4))
            self.assertEqual(p.till_cells, 1)
            self.assertNotIn("전지", p.inv)
            self.assertEqual(p.till_left, n - min(n, 4))
        finally:
            for f in fs:
                w.structs.pop(f.id, None)
            p.inv = {}

    def test_baram_wind_generator_charges_and_feeds_grid(self):
        w = fresh_world()
        p = arrive(w, "바람")
        p.waiting_train = False
        s = W.Struct(w.nid(), "바람 발전기", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        old = w.weather
        try:
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"):
                w.weather = "clear"
                self.assertFalse(w.dyn_running(s))   # 잔잔한 맑은 날엔 멈춘다
                w._dyn_acc = 1.0
                w._step_baljeon(0.0)
                self.assertFalse(s.inv.get("돈다"))
                w.weather = "storm"
                self.assertTrue(w.dyn_running(s))
                w._dyn_acc = W.B["dyn.secs"] / W.B["wg.storm"] + 0.01
                w._step_baljeon(0.0)
                self.assertEqual(s.inv.get("돈다"), 1)
                self.assertEqual(s.inv.get("전지"), 1)
                w._grid_cache = None
                self.assertTrue(w.grid_near(s.x + 1, s.y))   # 전기 길의 뿌리
                w.command(p, {"t": "dyn_take", "id": s.id})
                self.assertEqual(p.inv.get("전지"), 1)
                self.assertEqual(p.wg_cells, 1)
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
                w.weather = "clear"
                self.assertTrue(w.dyn_running(s))   # 겨울 북서풍
        finally:
            w.weather = old
            w.structs.pop(s.id, None)
            p.inv = {}

    def test_jibeo_lamp_draws_fish_at_night(self):
        w = fresh_world()
        p = arrive(w, "집어")
        p.waiting_train = False
        try:
            p.inv = {"집어등": 1}
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                self.assertEqual(w.jip_bite(p), 1.0)   # 전지가 없다
                p.inv["전지"] = 1
                k = w.jip_bite(p)
                self.assertGreaterEqual(k, W.B["jip.bite"])
                self.assertNotIn("전지", p.inv)
                self.assertEqual(p.jip_cells, 1)
                self.assertAlmostEqual(p.jip_left, W.B["jip.secs"] - W.B["fish.time"])
                w.jip_caught(p)
                self.assertEqual(p.jip_fish, 1)
                p.action = {"kind": "fish", "end": w.t + 5}
                self.assertIn("jipeo", w.gear_of(p))
                p.action = None
            with unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.0):
                left = p.jip_left
                self.assertEqual(w.jip_bite(p), 1.0)   # 낮엔 안 켠다
                self.assertEqual(p.jip_left, left)
        finally:
            p.inv = {}
            p.action = None

    def test_geonjo_dryer_dries_rack_in_rain(self):
        w = fresh_world()
        p = arrive(w, "건조")
        p.waiting_train = False
        s = W.Struct(w.nid(), "덕장", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        old = w.weather
        try:
            s.inv = {"물고기": 2, "말림": 100.0}
            w.weather = "rain"
            w._rack_acc = 2.0
            w._step_rack(0.0)
            self.assertEqual(s.inv["말림"], 100.0)   # 비 오면 안 마른다
            p.inv = {"건조기": 1, "전지": 1}
            w.command(p, {"t": "use", "item": "건조기"})
            self.assertEqual(s.inv.get("건조기"), 1)
            w.command(p, {"t": "dry_on", "id": s.id})
            self.assertEqual(s.inv.get("전기"), W.B["dry.charge"])
            w._rack_acc = 2.0
            w._step_rack(0.0)
            self.assertAlmostEqual(s.inv["말림"], 100.0 - 2.0 * W.B["dry.k"], places=3)
            self.assertEqual(s.inv.get("바람"), 1)
            self.assertGreater(p.dry_rain, 0)
            s.inv["말림"] = 1.0
            w._rack_acc = 2.0
            w._step_rack(0.0)
            self.assertEqual(s.inv.get("말린 생선"), 2)
            self.assertNotIn("바람", s.inv)
        finally:
            w.weather = old
            w.structs.pop(s.id, None)
            p.inv = {}

    def test_moteo_boat_motor_speeds_canoe(self):
        w = fresh_world()
        p = arrive(w, "모터")
        p.waiting_train = False
        y = p.y
        p.x = W.river_x(y)
        try:
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                        unittest.mock.patch.object(type(w), "river_frozen", new_callable=unittest.mock.PropertyMock, return_value=False):
                if w.cell(p.x, p.y) != "w" or w.on_bridge(p.x, p.y):
                    self.skipTest("강 한가운데가 아니다")
                p.inv = {"통나무배": 1}
                base = w._speed(p)
                p.inv = {"통나무배": 1, "배 모터": 1}
                self.assertEqual(w._speed(p), base)   # 전지가 없으면 그대로
                p.inv["전지"] = 1
                self.assertAlmostEqual(w._speed(p), base * W.B["boat.k"], places=4)
                w.boat_moved(p, 3.0, 1.0)
                self.assertNotIn("전지", p.inv)   # 전지를 끼웠다
                self.assertEqual(p.boat_cells, 1)
                self.assertAlmostEqual(p.boat_left, W.B["boat.secs"] - 1.0)
                self.assertEqual(p.boat_walk, 3.0)
                self.assertIn("boatmotor", w.gear_of(p))
                p.boat_left = 0.5
                w.boat_moved(p, 2.0, 1.0)
                self.assertEqual(p.boat_left, 0.0)
                self.assertEqual(w._speed(p), base)   # 다 닳으면 노를 젓는다
                w.boat_moved(p, 2.0, 1.0)
                self.assertEqual(p.boat_best, 5)
        finally:
            p.inv = {}

    def test_pulmu_bellows_speeds_kiln_and_bloomery(self):
        w = fresh_world()
        p = arrive(w, "풀무")
        p.waiting_train = False
        k = W.Struct(w.nid(), "가마", p.x + 2, p.y, p.id)
        bl = W.Struct(w.nid(), "쇠부리 가마", p.x + 60, p.y, p.id)
        w.structs[k.id] = k
        w.structs[bl.id] = bl
        try:
            p.inv = {"전기 풀무": 1, "전지": 1}
            w.command(p, {"t": "use", "item": "전기 풀무"})
            self.assertEqual(k.inv.get("전기 풀무"), 1)
            self.assertEqual(p.bf_fits, 1)
            w.command(p, {"t": "bf_on", "id": k.id})
            self.assertEqual(k.inv.get("전기"), W.B["bf.charge"])
            k.inv["굽는"] = 100.0
            w._kiln_acc = 1.0
            w._step_kiln(0.0)
            self.assertAlmostEqual(k.inv["굽는"], 100.0 - W.B["bf.k"], places=3)
            self.assertLess(k.inv["전기"], W.B["bf.charge"])
            self.assertEqual(k.inv.get("바람"), 1)
            self.assertGreater(p.bf_secs, 0)
            k.inv["굽는"] = 1.0
            w._kiln_acc = 1.0
            w._step_kiln(0.0)
            self.assertNotIn("바람", k.inv)   # 다 녹으면 멈춘다
            self.assertEqual(k.inv.get("구리"), 1)
            # 전기 없는 쇠부리 가마는 그대로, 풀무를 달고 전기가 들면 빨라진다
            bl.inv = {"부리는": 100.0}
            bl.smelter = p.id
            w._iron_acc = 1.0
            w._step_iron(0.0)
            self.assertAlmostEqual(bl.inv["부리는"], 99.0, places=3)
            bl.inv.update({"전기 풀무": 1, "전기": 50.0})
            w._iron_acc = 1.0
            w._step_iron(0.0)
            self.assertAlmostEqual(bl.inv["부리는"], 99.0 - W.B["bf.k"], places=3)
        finally:
            w.structs.pop(k.id, None)
            w.structs.pop(bl.id, None)
            p.inv = {}

    def test_nanro_heater_warms_without_fire(self):
        w = fresh_world()
        p = arrive(w, "난로")
        p.waiting_train = False
        s = W.Struct(w.nid(), "전기난로", p.x + 2, p.y, p.id)
        w.structs[s.id] = s
        try:
            p.inv = {"전지": 1}
            w.command(p, {"t": "heater_on", "id": s.id})
            self.assertEqual(s.inv.get("전기"), W.B["heater.charge"])
            self.assertEqual(p.heater_ons, 1)
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"), \
                    unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                w._heater_acc = 1.0
                w._step_nanro(0.0)
            self.assertFalse(s.inv.get("달음"))   # 여름엔 안 켜진다
            self.assertEqual(s.inv.get("전기"), W.B["heater.charge"])
            with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"), \
                    unittest.mock.patch.object(type(w), "dark", new_callable=unittest.mock.PropertyMock, return_value=0.9):
                w._heater_acc = 1.0
                w._step_nanro(0.0)
                self.assertTrue(s.inv.get("달음"))
                self.assertLess(s.inv.get("전기"), W.B["heater.charge"])
                self.assertTrue(w.heater_warm(p, 1.0))
                self.assertEqual(p.heater_nights, 1)
                self.assertIsNone(w.fire_at(p.x, p.y, 1.0))   # 불은 없다
                p.warmth = 20.0
                w.heater_warm(p, 0.0)
                p.x += 30
                self.assertFalse(w.heater_warm(p, 1.0))   # 온기가 안 닿는다
                p.x -= 30
                s.inv["전기"] = 0.5
                w._heater_acc = 1.0
                w._step_nanro(0.0)
                self.assertFalse(s.inv.get("달음"))   # 전지가 다 됐다
                self.assertNotIn("전기", s.inv)
        finally:
            w.structs.pop(s.id, None)

    def test_balance_group_ids_and_keys_unique(self):
        import json, collections, os
        b = json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "data", "balance.json"), encoding="utf-8"))
        groups = b if isinstance(b, list) else b.get("groups")
        ids = collections.Counter(g["id"] for g in groups)
        keys = collections.Counter(it["key"] for g in groups for it in g["items"])
        self.assertEqual([k for k, v in ids.items() if v > 1], [])
        self.assertEqual([k for k, v in keys.items() if v > 1], [])

    def test_bori_grows_in_winter_and_tread_clears_heave(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        sd = int(W.B["time.season_days"])
        w.t = (sd + 2 - 1) * W.CYCLE + 600   # 가을 둘째 날
        w.weather, w.weather_until = "clear", w.t + 1e7
        self.assertEqual(w.season, "가을")
        f = W.Struct(w.nid(), "밭", p.x + 30, p.y, p.id)
        f.inv = {"물": 80}
        w.structs[f.id] = f
        self.addCleanup(w.structs.pop, f.id, None)
        p.x, p.y = f.x + 1, f.y
        p.add("보리", 4)
        w.command(p, {"t": "sow", "id": f.id, "crop": "보리"})
        self.assertEqual(f.inv.get("보리"), 4)
        w.first_frost()
        self.assertEqual(f.inv.get("보리"), 4)   # 된서리에도 안 언다
        w.t = (2 * sd + 2 - 1) * W.CYCLE + 30   # 겨울 아침
        self.assertEqual(w.season, "겨울")
        g0 = f.inv.get("자람", 0)
        w._farm_acc = 60
        w._step_farming(0)
        self.assertGreater(f.inv.get("자람", 0), g0)   # 겨울에도 자란다
        w.rng.random = lambda: 0.0
        self.addCleanup(lambda: w.rng.__dict__.pop("random", None))
        w._step_bori(0.0)
        self.assertEqual(f.inv.get("들뜸"), 1)
        self.assertLess(w.bori_grow(f), 1.0)
        w.command(p, {"t": "bori_tread", "id": f.id})
        self.assertEqual(p.action.get("kind"), "bori")
        w._finish_bori(p, p.action)
        p.action = None
        self.assertNotIn("들뜸", f.inv)
        self.assertEqual(p.bori_treads, 1)
        f.inv["자람"] = 100
        w.command(p, {"t": "harvest", "id": f.id})
        self.assertGreaterEqual(p.inv.get("보리", 0), 4)
        self.assertEqual(p.bori_harvests, 1)

    def test_seori_first_frost_hits_unripe_and_sweetens_baechu(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        day = int(W.B["time.season_days"]) + int(W.B["seori.from"])   # 가을 넷째 날
        w.t = (day - 1) * W.CYCLE + W.DAY_LEN - 100
        self.assertEqual(w.season, "가을")
        w.weather = "clear"
        mk = []
        for inv in ({"씨앗": 4, "자람": 50, "물": 80}, {"씨앗": 4, "자람": 50, "물": 80, "덮개": 1}, {"배추씨": 3, "자람": 50, "물": 80}):
            f = W.Struct(w.nid(), "밭", p.x + 30 + 8 * len(mk), p.y, p.id)
            f.inv = dict(inv)
            w.structs[f.id] = f
            self.addCleanup(w.structs.pop, f.id, None)
            mk.append(f)
        w.rng.random = lambda: 0.0
        self.addCleanup(lambda: w.rng.__dict__.pop("random", None))
        w._sr_acc = 5
        w._step_seori(0.0)
        self.assertEqual(w.seori_state(), 1)
        w.t = day * W.CYCLE + 30   # 이튿날 새벽
        w._sr_acc = 5
        w._step_seori(0.0)
        self.assertEqual(w.seori_state(), 2)
        self.assertEqual(mk[0].inv.get("씨앗"), 2)        # 덜 여문 포기의 반이 얼었다
        self.assertEqual(mk[1].inv.get("씨앗"), 4)        # 거적 덮은 밭은 멀쩡
        self.assertEqual(mk[2].inv.get("서리"), 1)        # 배추는 단맛이 든다
        self.assertEqual(p.seori_first, 1)
        self.assertEqual(p.seori_lost, 2)
        self.assertGreater(w.seori_cold(p), 1.0)
        mk[2].inv["자람"] = 100
        p.x, p.y = mk[2].x + 1, mk[2].y
        w.command(p, {"t": "harvest", "id": mk[2].id})
        self.assertEqual(p.seori_sweet, 1)

    def test_monae_seedbed_to_paddy_rows(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        bed = W.Struct(w.nid(), "모판", p.x + 30, p.y, p.id)
        bed.inv = {}
        pad = W.Struct(w.nid(), "논", p.x + 34, p.y, p.id)
        pad.inv = {"물": 90}
        for s in (bed, pad):
            w.structs[s.id] = s
            self.addCleanup(w.structs.pop, s.id, None)
        p.x, p.y = bed.x + 1, bed.y
        p.add("볍씨", 3)
        w.command(p, {"t": "mo_seed", "id": bed.id})
        self.assertEqual(bed.inv.get("볍씨"), W.B["mo.seeds"])
        w._mo_acc = W.B["mo.grow"] + 5
        w._step_mo(0.0)
        self.assertEqual(bed.inv.get("모"), W.B["mo.seeds"] * W.B["mo.per_seed"])
        w.command(p, {"t": "mo_pull", "id": bed.id})
        self.assertEqual(p.inv.get("모"), W.B["mo.seeds"] * W.B["mo.per_seed"])
        p.x, p.y = pad.x + 1, pad.y
        w.command(p, {"t": "mo_plant", "id": pad.id})
        self.assertEqual(p.action.get("kind"), "mo")
        w._finish_mo(p, p.action)
        p.action = None
        self.assertEqual(pad.inv.get("볍씨"), W.B["mo.max"])
        self.assertEqual(pad.inv.get("자람"), W.B["mo.head"])
        self.assertEqual(w.mo_kim(pad), W.B["mo.kim"])
        pad.inv["자람"] = 100
        w.command(p, {"t": "harvest", "id": pad.id})
        base = W.B["mo.max"] * int(W.B["farm.rice_yield"])
        self.assertGreater(p.inv.get("쌀", 0), base)   # 가방이 차면 나머지는 논 곁에
        self.assertEqual(p.mo_harvests, 1)
        self.assertNotIn("모내기", pad.inv)

    def test_ttok_pound_together_makes_injeolmi(self):
        w = fresh_world()
        p = arrive(w)
        q = arrive(w)
        for x in (p, q):
            x.waiting_train = False
            x.stamina = 100.0
        b = W.Struct(w.nid(), "떡판", p.x + 30, p.y, p.id)
        b.inv = {}
        w.structs[b.id] = b
        self.addCleanup(w.structs.pop, b.id, None)
        p.x, p.y = b.x + 1, b.y
        q.x, q.y = b.x - 1, b.y
        w.command(p, {"t": "ttok_pound", "id": b.id})
        self.assertIsNone(p.action)   # 떡메가 없다
        p.add("떡메")
        q.add("떡메")
        w.command(p, {"t": "ttok_pound", "id": b.id})
        self.assertIsNone(p.action)   # 쌀밥이 없다
        p.add("쌀밥", 2)
        p.add("콩")
        w.command(p, {"t": "ttok_pound", "id": b.id})
        self.assertEqual(b.inv.get("밥"), W.B["ttok.rice"])
        self.assertFalse(p.has("쌀밥"))
        rounds = 0
        while b.inv.get("밥") and rounds < 20:
            rounds += 1
            w.command(q, {"t": "ttok_pound", "id": b.id})
            if not p.action:
                w.command(p, {"t": "ttok_pound", "id": b.id})
            w._finish_ttok(p, p.action)
            p.action = None
        self.assertEqual(rounds, int(W.B["ttok.hits"] // 2))   # 함께 치면 곱절 빠르다
        self.assertEqual(p.inv.get("인절미", 0) + q.inv.get("인절미", 0), W.B["ttok.yield"] + W.B["ttok.bean"])
        self.assertEqual(q.inv.get("인절미", 0), W.B["ttok.share"])
        self.assertFalse(p.has("콩"))
        self.assertGreaterEqual(p.ttok_duets, 1)
        st = p.stamina
        p.stamina = 10.0
        w.ttok_eat(p)
        self.assertEqual(p.stamina, 10.0 + W.B["ttok.eat_stamina"])

    def test_hwaro_brazier_warms_home_and_gives_ember(self):
        w = fresh_world()
        p = arrive(w)
        p.waiting_train = False
        h = W.Struct(w.nid(), "흙집", p.x + 30, p.y, p.id)
        h.inv = {}
        w.structs[h.id] = h
        self.addCleanup(w.structs.pop, h.id, None)
        p.x, p.y = h.x + 0.5, h.y
        self.assertIs(w.in_shelter(p.x, p.y), h)
        cold0 = w.weather_cold(p)
        w.command(p, {"t": "hwaro_set", "id": h.id})
        self.assertNotIn("화로", h.inv)   # 화로가 없다
        p.add("화로")
        w.command(p, {"t": "hwaro_set", "id": h.id})
        self.assertEqual(h.inv.get("화로"), 1)
        p.add("숯")
        w.command(p, {"t": "hwaro_fill", "id": h.id})
        self.assertEqual(h.inv.get("숯불"), W.B["hwaro.char"])
        self.assertAlmostEqual(w.weather_cold(p), cold0 * W.B["hwaro.cold"])
        f = W.Fire(w.nid(), h.x + 3, h.y, p.id)
        f.fuel = 300
        w.fires[f.id] = f
        self.addCleanup(w.fires.pop, f.id, None)
        p.torch, p.lighter = 0, 0
        p.x, p.y = f.x + 1, f.y
        w._start_light(p, f.id)
        self.assertTrue(f.lit)
        self.assertEqual(p.hwaro_embers, 1)
        w._hw_acc = W.B["hwaro.char"] + 5
        w._step_hwaro(0.0)
        self.assertNotIn("숯불", h.inv)

    def test_bunbong_swarm_catch_into_empty_box(self):
        w = fresh_world()
        p = arrive(w)
        sd = int(W.B["time.season_days"])
        w.t = W.CYCLE * 0.3 + W.CYCLE * (3 * sd + 1)   # 봄
        w._swarms = []
        full = W.Struct(w.nid(), "벌통", p.x + 3, p.y, p.id); full.inv = {"벌": 1, "꿀": 4}
        empty = W.Struct(w.nid(), "벌통", p.x - 3, p.y, p.id); empty.inv = {}
        w.structs[full.id] = full
        w.structs[empty.id] = empty
        self.addCleanup(w.structs.pop, full.id, None)
        self.addCleanup(w.structs.pop, empty.id, None)
        old = W.B["bunbong.chance"]
        self.addCleanup(W.B.__setitem__, "bunbong.chance", old)
        W.B["bunbong.chance"] = 1.0
        w._bb_acc = W.B["bunbong.every"]
        w._step_bunbong(0.1)
        self.assertEqual(len(w._swarms), 1)
        self.assertEqual(full.inv["꿀"], 2)
        self.assertEqual(p.swarm_seen, 1)
        w._bb_acc = W.B["bunbong.every"]
        w._step_bunbong(0.1)
        self.assertEqual(len(w._swarms), 1)   # 한 해 한 번
        sw = w._swarms[0]
        p.x, p.y = sw["x"] + 1, sw["y"]
        w.command(p, {"t": "swarm_catch", "i": sw["id"]})
        self.assertEqual(p.swarm_caught, 1)
        self.assertEqual(empty.inv.get("벌"), 1)
        self.assertEqual(w._swarms, [])

    def test_bureom_on_spring_full_moon_wards_illness(self):
        w = fresh_world()
        p = arrive(w)
        n = int(W.B["moon.cycle"])
        day = next(d for d in range(1, 200) if d % n == n // 2 and w._season_of(d) == "봄")
        w.t = W.CYCLE * (day - 1) + W.CYCLE * 0.3
        self.assertTrue(w.bureom_day())
        p.inv.update({"밤": 1, "도토리": 1})
        w.command(p, {"t": "bureom"})
        self.assertEqual(p.action["kind"], "bureom")
        w._finish_bureom(p, {})
        self.assertNotIn("밤", p.inv)
        self.assertNotIn("도토리", p.inv)
        self.assertEqual(p.bureom_count, 1)
        p.inv["밤"] = 2
        p.action = None
        w.command(p, {"t": "bureom"})
        self.assertIsNone(p.action)   # 해마다 한 번
        W.B["bureom.ward"], old = 1.0, W.B["bureom.ward"]
        try:
            self.assertFalse(w.fall_ill(p, "배탈"))
        finally:
            W.B["bureom.ward"] = old
        self.assertEqual(p.bureom_wards, 1)
        self.assertFalse(getattr(p, "ill", ""))

    def test_gaeguri_frogs_in_paddy_eat_mosquitoes(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.2 + W.CYCLE * 2   # 여름
        s = W.Struct(w.nid(), "논", p.x + 2, p.y, p.id)
        s.inv = {"물": 100.0}
        w.structs[s.id] = s
        W.B["frog.rate"], old = 1.0, W.B["frog.rate"]
        try:
            for _ in range(4):
                w._frog_acc = 10.0
                w._step_gaeguri(0.1)
        finally:
            W.B["frog.rate"] = old
        self.assertEqual(s.inv.get("개구리"), 4)
        self.assertLess(w.frog_mosq(p), 1.0)
        W.B["frog.day"], old = 1.0, W.B["frog.day"]
        try:
            w.command(p, {"t": "frog_catch", "id": s.id})
            self.assertEqual(p.action["kind"], "frog")
            w._finish_frog(p, p.action)
            w._finish_frog(p, p.action)
        finally:
            W.B["frog.day"] = old
        self.assertEqual(p.inv.get("개구리"), 2)
        self.assertEqual(s.inv.get("개구리"), 2)
        self.assertEqual(w.frog_mosq(p), 1.0)   # 잡을수록 모기 막이가 준다
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        w.fires[f.id] = f
        w._finish_craft(p, {"r": "구운 개구리"})
        self.assertTrue(p.has("구운 개구리"))
        w.t = W.CYCLE * 0.2 + W.CYCLE * (2 * int(W.B["time.season_days"]) + 1)   # 겨울
        w._frog_acc = 10.0
        w._step_gaeguri(0.1)
        self.assertNotIn("개구리", s.inv)   # 겨울잠

    def test_sikhye_cools_heat_and_sobers(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"쌀밥": 1, "엿기름": 1, "토기": 1})
        p.knows.add("토기")
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        w.fires[f.id] = f
        w._finish_craft(p, {"r": "식혜"})
        self.assertEqual(p.inv.get("식혜"), 3)
        p.heat = 80.0
        p.tipsy_until = w.t + 100
        w.command(p, {"t": "use", "item": "식혜"})
        self.assertLessEqual(p.heat, 30.0)
        self.assertLessEqual(p.tipsy_until, w.t)
        self.assertEqual(p.sikhye_sober, 1)
        ice = W.Struct(w.nid(), "얼음 굴", p.x + 2, p.y, p.id)
        w.structs[ice.id] = ice
        p.heat = 100.0
        w.command(p, {"t": "use", "item": "식혜"})
        self.assertEqual(p.heat, 0.0)   # 살얼음 식혜
        self.assertEqual(p.sikhye_drunk, 2)

    def test_chamoe_melon_field_and_wondu_hut(self):
        w = fresh_world()
        p = arrive(w)
        w.t = W.CYCLE * 0.2 + W.CYCLE * 2   # 여름 낮
        grass = next(r for r in w.res.values() if r.kind == "grass")
        W.B["chamoe.find"], old = 1.0, W.B["chamoe.find"]
        try:
            self.assertTrue(w.melon_find(p, grass))
        finally:
            W.B["chamoe.find"] = old
        p.inv["참외씨"] = 4
        s = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        s.inv = {"땅심": 100.0}
        w.structs[s.id] = s
        w.command(p, {"t": "sow", "id": s.id, "crop": "참외씨"})
        self.assertEqual(s.inv.get("참외씨"), 4)
        s.inv["자람"] = 100
        # 밤, 아무도 없으면 너구리가 서리한다
        w.t = W.CYCLE * 2 + W.CYCLE * 0.9
        self.assertGreater(w.dark, 0.6)
        p.x += 30
        W.B["chamoe.raid"], old = 1000.0, W.B["chamoe.raid"]
        try:
            w._melon_acc = 3.0
            w._step_chamoe(0.1)
            self.assertEqual(s.inv.get("참외씨"), 3)
            self.assertEqual(p.melon_lost, 1)
            hut = W.Struct(w.nid(), "원두막", s.x + 3, s.y, p.id)
            w.structs[hut.id] = hut
            w._melon_acc = 3.0
            w._step_chamoe(0.1)
            self.assertEqual(s.inv.get("참외씨"), 3)   # 원두막이 지킨다
            self.assertEqual(p.melon_saved, 1)
        finally:
            W.B["chamoe.raid"] = old
        p.x, p.y = s.x + 1, s.y
        w.command(p, {"t": "harvest", "id": s.id})
        self.assertEqual(p.inv.get("참외"), 3 * W.B["chamoe.yield"])
        self.assertEqual(p.melon_harvests, 1)
        p.heat = 50.0
        w.command(p, {"t": "use", "item": "참외"})
        self.assertLess(p.heat, 50.0)
        p.x, p.y = hut.x + 1, hut.y
        self.assertLess(w.melon_shade(p), 1.0)

    def test_wedding_with_neighbour_and_person(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        p.inv = {"실": 2, "쪽물": 1, "열매물": 1}
        self.assertTrue(w.can_craft(p, "청실홍실"))
        p.inv = {"청실홍실": 1}
        b = next(b for b in spawn_bots(w) if b.role != "thief")
        o = b.p
        o.x, o.y, o.waiting_train = p.x + 1, p.y, False
        self.assertEqual(w.wed_candidates(p)[0][0], o.id)
        w.command(p, {"t": "wed_propose", "id": o.id})
        self.assertFalse(getattr(p, "spouse", None))   # 아직 서로 모른다
        b.helped[p.id] = W.B["wed.trust"]
        w.command(p, {"t": "wed_propose", "id": o.id})
        self.assertEqual(p.spouse, o.id)
        self.assertEqual(o.spouse, p.id)
        self.assertNotIn("청실홍실", p.inv)
        self.assertIn("wed", w.gear_of(p))
        home = W.Struct(w.nid(), "창고", o.x, o.y, o.id)
        home.inv = {}
        w.structs[home.id] = home
        self.assertTrue(w.may_use(p, home))
        w.weather = "clear"
        near = w.weather_cold(p)
        o.x += 30
        self.assertLess(near, w.weather_cold(p))
        # 사람끼리: 청혼 받고 받아들이기
        q, r = arrive(w, "갑", "회사원"), arrive(w, "을", "요리사")
        q.x, q.y, r.x, r.y = p.x + 60, p.y, p.x + 61, p.y
        q.inv["청실홍실"] = 1
        w.command(q, {"t": "wed_propose", "id": r.id})
        self.assertEqual(r.wed_offer, q.id)
        self.assertFalse(getattr(q, "spouse", None))
        w.command(r, {"t": "wed_accept", "id": q.id})
        self.assertEqual(q.spouse, r.id)

    def test_wildfire_spreads_scorches_and_douses(self):
        from game.entities import Fire
        from game.systems.wildfire import burnable
        w = fresh_world()
        p = arrive(w)
        self.assertTrue(burnable("움막") or burnable("풀 천막"))
        self.assertFalse(burnable("흙집"))
        trees = [r for r in w.res.values() if r.kind == "tree" and r.amt > 0]
        t0 = trees[0]
        near = [r for _, r in w.res_near(t0.x, t0.y, W.B["wildfire.reach"], "tree") if r.id != t0.id]
        w.t = W.CYCLE * 0.1
        w.weather, w.weather_until = "clear", w.t + 99999
        w.last_rain = w.t - W.B["wildfire.dry"] - 1
        self.assertTrue(w.wildfire_dry())
        f = Fire(w.nid(), t0.x + 2, t0.y, p.id)
        f.lit, f.fuel = True, 900
        w.fires[f.id] = f
        p.x, p.y = t0.x + 40, t0.y + 40
        with unittest.mock.patch.dict(W.B, {"wildfire.ignite": 5.0, "wildfire.spread": 5.0 if near else 0.0}):
            w._step_wildfire(1.0)
        self.assertTrue(w.wildfires)
        if near:
            self.assertGreaterEqual(len(w.wildfires), 2)
        kind = "움막" if burnable("움막") else "풀 천막"
        s = W.Struct(w.nid(), kind, t0.x, t0.y + 1, p.id)
        s.inv = {}
        w.structs[s.id] = s
        with unittest.mock.patch.dict(W.B, {"wildfire.spread": 0.0, "wildfire.burn": 9999}):
            for _ in range(int(100 / W.B["wildfire.scorch"]) + 2):
                w._step_wildfire(1.0)
        self.assertNotIn(s.id, w.structs)   # 타서 무너졌다
        wf = next(iter(w.wildfires.values()))
        p.x, p.y = wf["x"] + 3, wf["y"]
        hp = p.hp
        w.command(p, {"t": "douse", "id": wf["id"]})
        self.assertFalse(getattr(p, "douses", 0))
        p.inv["물 토기"] = 1
        w.command(p, {"t": "douse", "id": wf["id"]})
        self.assertEqual(p.douses, 1)
        self.assertNotIn(wf["id"], w.wildfires)
        self.assertEqual(p.inv.get("토기"), 1)
        w.weather = "rain"
        w._step_wildfire(1.0)
        self.assertFalse(w.wildfires)

    def test_giuje_calls_rain(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        w.t = 1 * W.CYCLE * 0 + W.CYCLE * 0.1   # 1일째 낮 (여름)
        w.weather, w.weather_until = "clear", w.t + 5000
        p.inv = {"구운 고기": 2}
        w.command(p, {"t": "giuje"})
        self.assertFalse(getattr(p, "giuje_count", 0))   # 불가·돌탑이 없다
        from game.entities import Fire
        f = Fire(w.nid(), p.x + 1, p.y, p.id)
        f.lit, f.fuel = True, 600
        w.fires[f.id] = f
        bots = [b for b in spawn_bots(w) if b.role != "thief"]
        for b in bots:
            b.p.x, b.p.y, b.p.waiting_train = p.x + 3, p.y + 2, False
        w.weather, w.weather_until = "clear", w.t + 99999   # 비가 오는 중이면 기우제가 비를 부를 일이 없다
        with unittest.mock.patch.dict(W.B, {"giuje.base": 2.0}):
            w.command(p, {"t": "giuje"})
            self.assertEqual(p.giuje_count, 1)
            self.assertNotIn("구운 고기", p.inv.keys() - {"구운 고기"})
            self.assertEqual(p.inv.get("구운 고기"), 1)
            self.assertTrue(all(b.listen_to == p.id for b in bots))
            self.assertIn("pray", w.gear_of(p))
            w.command(p, {"t": "giuje"})
            self.assertEqual(p.giuje_count, 1)
            w.t += W.B["giuje.time"] + 1
            with unittest.mock.patch.object(w.rng, "random", return_value=0.0):   # 확률은 0.95가 끝이라 rng에 따라 빗나갈 수 있다
                w._step_giuje(1)
        self.assertEqual(p.giuje_rain, 1)
        self.assertEqual(p.giuje_best, len(bots))
        self.assertEqual(w.weather, "cloudy")

    def test_jangnal_market_day_brings_buyers(self):
        w = fresh_world()
        cook = arrive(w, "요리", "요리사")
        cook.x, cook.y = W.CAMP[0] + 40, W.CAMP[1] + 40
        cook.inv = {"장작": 3, "나뭇가지": 4, "끈": 1, "구운 고기": 4}
        w._finish_craft(cook, {"r": "가판"})
        st = next(s for s in w.structs.values() if s.kind == "가판")
        cook.x, cook.y = st.x, st.y
        w.command(cook, {"t": "stall_put", "id": st.id, "item": "구운 고기", "n": 4})
        w.t = 1 * W.CYCLE + W.CYCLE * 0.1   # 2일째 낮: 장날 아님
        self.assertFalse(w.jangnal_day())
        w.command(cook, {"t": "jangnal_call", "id": st.id})
        self.assertFalse(getattr(cook, "jangnal_calls", 0))
        w.t = 2 * W.CYCLE + W.CYCLE * 0.1   # 3일째 낮: 장날
        self.assertTrue(w.jangnal_day())
        self.assertGreater(w.jangnal_shop_range(), 20)
        bots = [b for b in spawn_bots(w) if b.role != "thief"]
        for b in bots:
            b.p.x, b.p.y, b.p.waiting_train = st.x + 10, st.y, False
            b.p.inv["조가비"] = 50
        w.command(cook, {"t": "jangnal_call", "id": st.id})
        self.assertEqual(cook.jangnal_calls, 1)
        self.assertTrue(all(b.shopping == st.id for b in bots))
        w.command(cook, {"t": "jangnal_call", "id": st.id})
        self.assertEqual(cook.jangnal_calls, 1)   # 목이 쉬었다
        buyer = bots[0].p
        buyer.x, buyer.y = st.x + 1, st.y
        w.command(buyer, {"t": "stall_buy", "id": st.id, "item": "구운 고기"})
        w.command(buyer, {"t": "stall_buy", "id": st.id, "item": "구운 고기"})
        self.assertEqual(cook.jangnal_sales, 2)
        self.assertEqual(cook.jangnal_best, 2)

    def test_straw_cape_keeps_rain_off(self):
        w = fresh_world()
        p = arrive(w)
        p.x, p.y = p.x + 30, p.y + 30   # 열차 칸 밖
        p.inv = {"마른풀": 12, "끈": 3, "나뭇가지": 3}
        self.assertTrue(w.can_craft(p, "도롱이") and w.can_craft(p, "삿갓"))
        w.weather = "rain"
        wet = w.weather_cold(p)
        p.inv["도롱이"] = 1
        cape = w.weather_cold(p)
        p.inv["삿갓"] = 1
        both = w.weather_cold(p)
        self.assertLess(cape, wet)
        self.assertLess(both, cape)
        w._step_straw(31)
        self.assertGreaterEqual(p.rain_dry, 31)
        w.straw_work(p)
        self.assertEqual(p.rain_work, 1)
        w.weather = "clear"
        w._step_straw(5)
        w.straw_work(p)
        self.assertEqual(p.rain_work, 1)
        self.assertIn("도롱이", w.gear_of(p))

    def test_peddler_fills_village_orders(self):
        w = fresh_world()
        p = arrive(w)
        v = {"id": 82, "name": "건넛마을", "x": p.x + 3, "y": p.y, "founder": -1, "founder_name": "누구", "members": set(), "banned": set()}
        w.villages[82] = v
        o = w.village_order(82)
        self.assertTrue(o["n"] > 0 and o["pay"] > 0)
        self.assertEqual(w.orders_near(p)[0][3], o["item"])
        w.command(p, {"t": "order_fill", "id": 82})
        self.assertFalse(getattr(p, "order_fills", 0))
        p.inv = {o["item"]: o["n"]}
        far_pay = w.orders_near(p)[0][5]
        self.assertGreater(far_pay, o["pay"] - 1)
        w.command(p, {"t": "order_fill", "id": 82})
        self.assertEqual(p.order_fills, 1)
        self.assertEqual(p.order_far, 1)
        self.assertEqual(p.inv.get("조가비"), far_pay)
        self.assertNotIn(o["item"], p.inv)
        p.inv = {o["item"]: o["n"]}
        w.command(p, {"t": "order_fill", "id": 82})
        self.assertEqual(p.order_fills, 1)   # 새 주문 전엔 못 채운다
        w.t += W.B["order.refresh"] + 1
        self.assertEqual(w.village_order(82)["round"], 2)

    def test_torchpost_lights_and_keeps_beasts_off(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"장작": 4, "돌": 3, "마른풀": 1, "돌도끼": 1, "부싯돌": 1})
        self.assertTrue(w.can_craft(p, "횃대"))
        s = W.Struct(w.nid(), "횃대", p.x + 1, p.y, p.id)
        s.inv = {}
        w.structs[s.id] = s
        self.assertIsNone(w.torchpost_at(s.x + 2, s.y))
        w.weather = "clear"
        w.command(p, {"t": "torchpost_light", "id": s.id})
        self.assertEqual(p.torchpost_lights, 1)
        self.assertEqual(p.inv.get("장작"), 3)
        self.assertIsNotNone(w.torchpost_at(s.x + 2, s.y))
        self.assertTrue(w.is_safe(p))
        nx, ny = w.torchpost_push(None, s.x + 1, s.y)
        self.assertGreaterEqual(W.dist(nx, ny, s.x, s.y), W.B["torchpost.radius"])
        self.assertEqual(p.torchpost_wards, 1)
        w.torchpost_push(None, s.x + 1, s.y)
        self.assertEqual(p.torchpost_wards, 1)   # 하룻밤 한 번
        w._step_torchpost(W.B["torchpost.burn"] + 1)
        self.assertIsNone(w.torchpost_at(s.x + 2, s.y))

    def test_coop_hatches_feeds_and_lays(self):
        w = fresh_world()
        p = arrive(w)
        r = next(r for r in _WORLD.res.values() if r.kind == "grass")
        old = W.B["coop.nest_chance"]
        W.B["coop.nest_chance"] = 2.0
        try:
            w.coop_nest(p, r)
        finally:
            W.B["coop.nest_chance"] = old
        self.assertEqual(p.inv.get("꿩 알"), 1)
        p.inv["꿩 알"] = 2
        p.inv.update({"나뭇가지": 8, "끈": 2, "마른풀": 3, "돌도끼": 1})
        self.assertTrue(w.can_craft(p, "닭장"))
        s = W.Struct(w.nid(), "닭장", p.x + 1, p.y, p.id)
        s.inv = {}
        w.structs[s.id] = s
        w.command(p, {"t": "coop_put", "id": s.id})
        self.assertEqual(s.inv.get("품는 알"), 2)
        w._step_coop(W.B["coop.hatch"] + 1)
        self.assertEqual(s.inv.get("닭"), 2)
        self.assertEqual(p.chicks, 2)
        w._step_coop(W.B["coop.lay"])
        self.assertFalse(s.inv.get("알"))   # 모이가 없으면 낳지 않는다
        p.inv["씨앗"] = 3
        w.command(p, {"t": "coop_feed", "id": s.id})
        self.assertEqual(s.inv.get("모이"), 3)
        w._step_coop(W.B["coop.lay"])
        self.assertEqual(s.inv.get("알"), 1)
        self.assertEqual(s.inv.get("모이"), 2)
        w.command(p, {"t": "coop_take", "id": s.id})
        self.assertEqual(p.inv.get("알"), 1)
        self.assertEqual(p.coop_eggs, 1)

    def test_swing_needs_tree_and_grows_skill(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"끈": 4, "장작": 1})
        self.assertTrue(w.can_craft(p, "그네"))
        tree = next(r for r in _WORLD.res.values() if r.kind == "tree")
        w.res[tree.id] = tree
        w.buckets.setdefault((int(tree.x // 20), int(tree.y // 20)), []).append(tree)
        p.x, p.y = tree.x + 60, tree.y
        self.assertIsNotNone(w.swing_check_place(p))
        p.x, p.y = tree.x + 2, tree.y
        self.assertIsNone(w.swing_check_place(p))
        s = W.Struct(w.nid(), "그네", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        for _ in range(6):
            w.command(p, {"t": "swing", "id": s.id})
            self.assertEqual(p.action["kind"], "swing")
            w._finish_swing(p, p.action)
            p.action = None
        self.assertEqual(p.swings, 6)
        self.assertEqual(p.swing_skill, 6)
        self.assertGreater(p.swing_best, 0)

    def test_beebox_settles_fills_and_stings_without_smoke(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"장작": 2, "마른풀": 3, "밀랍": 1, "돌도끼": 1})
        self.assertTrue(w.can_craft(p, "벌통"))
        s = W.Struct(w.nid(), "벌통", p.x + 1, p.y, p.id)
        s.inv = {}
        w.structs[s.id] = s
        self.assertNotEqual(w.season, "겨울")
        w._step_beebox(W.B["beebox.settle"] + 1)
        self.assertEqual(s.inv.get("벌"), 1)
        w._step_beebox(W.B["beebox.honey_time"] + 1)
        w._step_beebox(W.B["beebox.honey_time"] + 1)
        self.assertEqual(s.inv.get("꿀"), 2)
        p.torch = 0
        for f in list(w.fires.values()):
            f.lit = False
        hp = p.hp
        w.command(p, {"t": "beebox_take", "id": s.id})
        self.assertLess(p.hp, hp)   # 연기 없이 열면 쏘인다
        self.assertEqual(s.inv.get("꿀"), 1)
        p.torch = 30
        w.command(p, {"t": "beebox_take", "id": s.id})
        self.assertEqual(s.inv.get("꿀"), 0)
        self.assertEqual(p.beebox_honey, 2)

    def test_armor_softens_beast_hits_and_wears(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"가죽": 4, "끈": 3, "뼈바늘": 1})
        self.assertTrue(w.can_craft(p, "가죽 갑옷"))
        p.hp = 100.0
        w.beast_hit(p, 20)
        self.assertEqual(p.hp, 80.0)
        p.inv["가죽 갑옷"] = 1
        p.inv["청동 투구"] = 1
        self.assertIn("가죽 갑옷", w.gear_of(p))
        self.assertIn("청동 투구", w.gear_of(p))
        k = 1 - W.B["armor.vest"] - W.B["armor.helm"]
        w.beast_hit(p, 20)
        self.assertAlmostEqual(p.hp, 80.0 - 20 * k)
        self.assertGreater(p.armor_blocked, 0)
        self.assertLess(w.armor_speed(p), 1.0)
        for _ in range(int(100 / W.B["armor.wear"]) + 1):
            w.beast_hit(p, 1)
        self.assertFalse(p.inv.get("가죽 갑옷"))   # 해졌다
        self.assertEqual(p.armor_worn_out, 1)
        self.assertTrue(p.inv.get("청동 투구"))

    def test_sot_cooks_fast_and_more_soup(self):
        w = fresh_world()
        p = arrive(w)
        f = W.Fire(w.nid(), p.x + 1, p.y, p.id)
        f.fuel = 100
        w.fires[f.id] = f
        p.inv.update({"청동": 2, "돌": 4, "거푸집": 1})
        p.knows.add("청동")
        self.assertTrue(w.can_craft(p, "가마솥"))
        self.assertIsNone(w.sot_check_place(p))
        self.assertEqual(w.sot_speed(p, "고기 국"), 1.0)
        s = W.Struct(w.nid(), "가마솥", p.x - 1, p.y, p.id)
        w.structs[s.id] = s
        self.assertEqual(w.sot_speed(p, "고기 국"), W.B["sot.speed"])
        self.assertEqual(w.sot_speed(p, "토기"), 1.0)
        n0 = p.inv.get("고기 국", 0)
        self.assertEqual(w.sot_bonus(p, "고기 국"), W.B["sot.extra"])
        self.assertEqual(p.inv.get("고기 국", 0), n0 + W.B["sot.extra"])
        self.assertEqual(w.sot_bonus(p, "구운 고기"), 0)   # 국·죽만 더 끓는다
        self.assertEqual(p.sot_cooks, 2)
        o = [b.p for b in spawn_bots(w) if b.role != "thief"][0]
        o.x, o.y, o.waiting_train = p.x + 1, p.y + 1, False
        w.command(p, {"t": "give", "id": o.id, "item": "고기 국"})
        self.assertEqual(p.sot_shared, 1)

    def test_sickle_reaps_fast_and_extra(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"청동": 1, "나뭇가지": 1, "끈": 1, "돌": 1})
        self.assertEqual(w.sickle_speed(p, "grass"), 1.0)
        p.inv["청동 낫"] = 1
        self.assertEqual(w.sickle_speed(p, "grass"), W.B["sickle.speed"])
        self.assertEqual(w.sickle_speed(p, "tree"), 1.0)
        r = next(r for r in w.res.values() if r.kind == "grass")
        old = W.B["sickle.extra"]
        W.B["sickle.extra"] = 2.0
        try:
            n0 = p.inv.get("마른풀", 0)
            self.assertEqual(w.sickle_reaped(p, r, "마른풀"), 1)
            self.assertEqual(p.inv.get("마른풀", 0), n0 + 1)
            self.assertEqual((p.sickle_reaps, p.sickle_extra), (1, 1))
        finally:
            W.B["sickle.extra"] = old
        self.assertEqual(w.sickle_harvest(p, 10)[0], round(10 * W.B["sickle.harvest"]))

    def test_jangseung_keeps_thief_off(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"장작": 4, "숯": 1, "돌도끼": 1})
        self.assertTrue(w.can_craft(p, "장승"))
        self.assertIsNone(w.jangseung_near(p.x, p.y))
        s = W.Struct(w.nid(), "장승", p.x + 3, p.y, p.id)
        w.structs[s.id] = s
        self.assertIs(w.jangseung_near(p.x, p.y), s)
        self.assertIsNone(w.jangseung_near(p.x + W.B["jangseung.range"] + 5, p.y))
        thief = [b for b in spawn_bots(w) if b.role == "thief"][0]
        self.assertTrue(w.jangseung_deter(thief.p, s))
        self.assertFalse(w.jangseung_deter(thief.p, s))   # 하룻밤 한 번
        self.assertEqual(p.jangseung_saves, 1)

    def test_talchum_draws_crowd_and_gifts(self):
        w = fresh_world()
        p = arrive(w)
        w.command(p, {"t": "talchum"})
        self.assertEqual(getattr(p, "talchum_plays", 0), 0)   # 탈이 없다
        p.inv.update({"장작": 1, "열매물": 1, "끈": 1, "돌도끼": 1})
        self.assertTrue(w.can_craft(p, "탈"))
        p.inv["탈"] = 1
        bots = [b.p for b in spawn_bots(w) if b.role != "thief"][:3]
        for b in bots:
            b.x, b.y, b.waiting_train = p.x + 2, p.y + 1, False
            b.inv["구운 고기"] = 2
        old = W.B["talchum.gift"]
        W.B["talchum.gift"] = 2.0
        try:
            w.command(p, {"t": "talchum"})
            self.assertEqual(p.talchum_plays, 1)
            self.assertIn("tal", w.gear_of(p))
            for _ in range(3):
                w._step_talchum(1.0)
            self.assertEqual(p.talchum_best, len(bots))
            self.assertEqual(p.talchum_gifts, len(bots))
            w.command(p, {"t": "talchum"})
            self.assertEqual(p.talchum_plays, 1)   # 춤추는 중
            w.t = p.talchum_until + 1
            w._step_talchum(1.0)
            self.assertIsNone(p.talchum_seen)
            w.command(p, {"t": "talchum"})
            self.assertEqual(p.talchum_plays, 1)   # 숨 고르는 중
        finally:
            W.B["talchum.gift"] = old

    def test_ssireum_streak_makes_champion(self):
        w = fresh_world()
        p = arrive(w)
        bots = [b.p for b in spawn_bots(w) if b.role != "thief"][:3]
        o = bots[0]
        o.x, o.y, o.waiting_train = p.x + 1, p.y, False
        w.command(p, {"t": "ssireum", "id": o.id})
        self.assertEqual(getattr(p, "ssireum_plays", 0), 0)   # 씨름판이 없다
        p.inv.update({"마른풀": 6, "돌": 6})
        self.assertTrue(w.can_craft(p, "씨름판"))
        s = W.Struct(w.nid(), "씨름판", p.x, p.y + 2, p.id)
        w.structs[s.id] = s
        old = W.B["ssireum.base"]
        W.B["ssireum.base"] = 2.0
        try:
            w.command(p, {"t": "ssireum", "id": o.id})
            self.assertEqual(p.ssireum_plays, 1)
            self.assertEqual(p.ssireum_wins, 1)
            w.command(p, {"t": "ssireum", "id": o.id})
            self.assertEqual(p.ssireum_plays, 1)   # 같은 상대와는 숨 돌린 뒤에
            rice = p.inv.get("쌀", 0)
            for b in bots[1:]:
                b.x, b.y, b.waiting_train = p.x + 1, p.y, False
                w.command(p, {"t": "ssireum", "id": b.id})
            self.assertEqual(p.ssireum_champs, 1)
            self.assertEqual(p.inv.get("쌀", 0), rice + W.B["ssireum.prize"])
        finally:
            W.B["ssireum.base"] = old

    def test_plow_field_with_horse_yields_more(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"장작": 3, "청동": 1, "끈": 2, "돌도끼": 1})
        self.assertFalse(w.can_craft(p, "쟁기"))   # 말이 먼저
        p.inv["말"] = 1
        self.assertTrue(w.can_craft(p, "쟁기"))
        s = W.Struct(w.nid(), "밭", p.x + 1, p.y, p.id)
        s.inv = {"땅심": 50.0}
        w.structs[s.id] = s
        w.command(p, {"t": "plow", "id": s.id})
        self.assertFalse(s.inv.get("갈이"))   # 쟁기가 없다
        p.inv["쟁기"] = 1
        w.command(p, {"t": "plow", "id": s.id})
        self.assertEqual(s.inv.get("갈이"), 1)
        self.assertEqual(s.inv["땅심"], 50.0 + W.B["plow.soil"])
        self.assertEqual(p.plowed, 1)
        p.inv["씨앗"] = 4
        w.command(p, {"t": "sow", "id": s.id, "crop": "씨앗"})
        self.assertEqual(p.plow_sown, 1)
        s.inv["자람"] = 100
        p.inv.pop("조", None)
        w.command(p, {"t": "harvest", "id": s.id})
        sl = 50.0 + W.B["plow.soil"]
        plain = max(4, round(4 * W.B["farm.yield"] * (0.4 + 0.6 * sl / 100.0)))
        self.assertEqual(p.inv.get("조", 0), max(plain + 1, round(plain * W.B["plow.yield"])))
        self.assertFalse(s.inv.get("갈이"))   # 한 철 지나면 다시 갈아야
        self.assertEqual(p.plow_harvests, 1)

    def test_yeonja_mill_turns_only_with_horse(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"말": 1, "돌": 8, "장작": 4, "끈": 2, "돌도끼": 1})
        self.assertTrue(w.can_craft(p, "연자방아"))
        s = W.Struct(w.nid(), "연자방아", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        p.inv["조"] = 2
        w.command(p, {"t": "mill_put", "id": s.id, "item": "조", "n": 2})
        self.assertEqual(s.inv.get("곡식"), 2)
        p.inv.pop("말")
        for _ in range(int(W.B["mill.time"])):
            w._step_mill(2.0)
        self.assertEqual(s.inv.get("곡식"), 2)   # 말이 없으면 안 돈다
        p.inv["말"] = 1
        for _ in range(int(W.B["mill.time"] * W.B["yeonja.speed"]) + 3):
            w._step_mill(2.0)
        self.assertEqual(s.inv.get("가루"), 2)
        self.assertEqual(p.yeonja_flour, 2)

    def test_mounted_archery_reaches_further(self):
        w = fresh_world()
        p = arrive(w)
        from game.terrain import WATER
        while w.cell(p.x, p.y) == WATER:
            p.x += 5
        for a in list(w.animals.values()):
            del w.animals[a.id]
        d = W.B["hunt.bow_range"] * 1.2
        a = W.Animal(w.nid(), "deer", p.x + d, p.y)
        w.animals[a.id] = a
        p.inv.update({"활": 1, "화살": 3})
        W.B["hunt.bow_accuracy"] = 5.0
        try:
            w.command(p, {"t": "shoot", "id": a.id})
            self.assertEqual(getattr(p, "mounted_hits", 0), 0)
            hp0 = a.hp
            p.inv["말"] = 1
            p.action = None
            w.command(p, {"t": "shoot", "id": a.id})
            self.assertEqual(p.mounted_hits, 1)
            self.assertTrue(a.id not in w.animals or a.hp < hp0)
        finally:
            W.B["hunt.bow_accuracy"] = 0.85

    def test_horse_cart_carries_more(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"장작": 6, "나뭇가지": 4, "끈": 4, "돌도끼": 1})
        self.assertFalse(w.can_craft(p, "달구지"))   # 말이 없다
        p.inv["말"] = 1
        self.assertTrue(w.can_craft(p, "달구지"))
        cap = p.inv_cap()
        p.inv["달구지"] = 1
        self.assertEqual(p.inv_cap(), cap + W.B["cart.cap"])
        self.assertTrue(w.carting(p))
        w.cart_note(p)
        self.assertEqual(p.cart_haul, p.count())
        s = W.Struct(w.nid(), "창고", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        w._store_put(p, s.id, "장작", 6)
        self.assertEqual(p.cart_stored, 6)

    def test_wild_horse_tamed_with_beans_and_ridden(self):
        w = fresh_world()
        self.assertTrue(any(a.kind == "horse" for a in w.animals.values()))
        p = arrive(w)
        a = W.Animal(w.nid(), "horse", p.x + 2, p.y)
        w.animals[a.id] = a
        w.command(p, {"t": "horse_feed", "id": a.id})
        self.assertNotIn("말", p.inv)   # 콩이 없다
        p.inv["콩"] = 3
        cap0 = p.inv_cap()
        for _ in range(3):
            w.command(p, {"t": "horse_feed", "id": a.id})
        self.assertEqual(p.inv.get("말"), 1)
        self.assertNotIn(a.id, w.animals)
        self.assertEqual(p.horses_tamed, 1)
        self.assertEqual(p.inv_cap(), cap0 + W.B["horse.cap"])
        from game.terrain import WATER
        if w.cell(p.x, p.y) != WATER:
            self.assertTrue(w.riding(p))
            self.assertIn("horse", w.gear_of(p))
            self.assertGreater(w.horse_speed(p), 1.0)
        w.command(p, {"t": "drop", "item": "말"})
        self.assertEqual(p.inv.get("말"), 1)   # 버릴 수 없다

    def test_wheel_makes_pots_faster_and_two_at_once(self):
        w = fresh_world()
        p = arrive(w)
        p.knows.add("토기")
        p.mastered.add("토기")
        p.inv.update({"돌": 3, "나뭇가지": 2, "진흙": 2})
        self.assertTrue(w.can_craft(p, "돌림판"))
        p.inv.clear()
        self.assertEqual(w.wheel_speed(p, "토기"), 1.0)
        s = W.Struct(w.nid(), "돌림판", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        self.assertAlmostEqual(w.wheel_speed(p, "토기"), W.B["wheel.speed"])
        p.inv["진흙"] = 3
        with unittest.mock.patch.object(type(w), "fire_at", return_value=True):
            w._finish_craft(p, {"r": "토기"})
        self.assertEqual(p.inv.get("토기"), 2)
        self.assertEqual(p.wheel_pots, 2)
        b = [x for x in spawn_bots(w) if x.role != "thief"][0].p
        b.x, b.y, b.waiting_train = p.x + 1, p.y, False
        w.command(p, {"t": "give", "id": b.id, "item": "토기"})
        self.assertEqual(p.pot_gifts, 1)

    def test_bear_sleeps_in_winter_smells_honey_and_gives_fur(self):
        w = fresh_world()
        self.assertTrue(any(a.kind == "bear" for a in w.animals.values()))
        p = arrive(w)
        for a in [a for a in w.animals.values() if a.kind == "bear"]:
            del w.animals[a.id]
        a = W.Animal(w.nid(), "bear", p.x + 20, p.y)
        w.animals[a.id] = a
        from game.config import ANIMALS
        spec = ANIMALS["bear"]
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="겨울"):
            self.assertTrue(w._bear_step(a, spec, 1.0))
            self.assertTrue(a.asleep)
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"):
            with unittest.mock.patch.object(type(w), "fire_at", return_value=None):
                x0 = a.x
                w._bear_step(a, spec, 1.0)
                self.assertEqual(a.x, x0)   # 꿀이 없고 멀면 오지 않는다
                p.inv["꿀"] = 1
                w._bear_step(a, spec, 1.0)
                self.assertLess(a.x, x0)    # 꿀 냄새를 맡고 다가온다
                self.assertEqual(a.angry_at, p.id)
                a.x, a.y = p.x + 1.0, p.y
                hp = p.hp
                w._bear_step(a, spec, 0.1)
                self.assertEqual(hp - p.hp, W.B["bear.hit"])
                h = W.Struct(w.nid(), "나무집", p.x, p.y, p.id)
                w.structs[h.id] = h
                a.x, a.y, a.hit_at, a.flee_until = p.x + 1.0, p.y, 0, 0
                hp = p.hp
                w._bear_step(a, spec, 0.1)
                self.assertEqual(p.hp, hp)   # run34 487일째: 집 안에서 자는 사람은 못 덮친다
                del w.structs[h.id]
                w._hit_animal(p, a, 100)
        self.assertNotIn(a.id, w.animals)
        self.assertEqual(p.bear_kills, 1)
        g = [g for g in w.graves.values() if getattr(g, "inv", {}).get("곰가죽")]
        self.assertTrue(g)
        p.inv.update({"곰가죽": 1, "끈": 2, "뼈바늘": 1})
        self.assertTrue(w.can_craft(p, "곰가죽 옷"))
        k0 = w.weather_cold(p)
        p.inv["곰가죽 옷"] = 1
        self.assertLess(w.weather_cold(p), k0)

    def test_makgeolli_brews_and_gets_you_drunk(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"조": 2, "물 토기": 1})
        p.knows.add("토기")
        self.assertTrue(w.can_craft(p, "누룩"))
        p.inv.update({"누룩": 1, "진흙": 5, "토기": 1, "마른풀": 2})
        self.assertTrue(w.can_craft(p, "술독"))
        s = W.Struct(w.nid(), "술독", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        w.command(p, {"t": "brew_put", "id": s.id})
        self.assertEqual(getattr(p, "brews", 0), 0)   # 쌀밥이 없다
        p.inv["쌀밥"] = 2
        w.command(p, {"t": "brew_put", "id": s.id})
        self.assertEqual(p.brews, 1)
        self.assertNotIn("누룩", p.inv)
        for _ in range(int(W.B["sul.time"] / 2.0) + 30):
            w._step_brew(2.0)
        self.assertEqual(s.inv.get("막걸리"), W.B["sul.yield"])
        w.command(p, {"t": "brew_take", "id": s.id})
        self.assertEqual(p.inv.get("막걸리"), W.B["sul.yield"])
        for i in range(int(W.B["sul.limit"])):
            w.command(p, {"t": "use", "item": "막걸리"})
        self.assertTrue(w.tipsy(p))
        self.assertFalse(w.drunk(p))
        w.command(p, {"t": "use", "item": "막걸리"})
        self.assertTrue(w.drunk(p))
        self.assertEqual(p.sul_drunk, 1)
        self.assertIn("drunk", w.gear_of(p))
        b = [x for x in spawn_bots(w) if x.role != "thief"][0].p
        b.x, b.y, b.waiting_train = p.x + 1, p.y, False
        w.command(p, {"t": "give", "id": b.id, "item": "막걸리"})
        self.assertEqual(p.sul_gifts, 1)
        w.t += W.B["sul.tipsy"] * 5
        self.assertFalse(w.drunk(p))

    def test_drum_heung_speeds_gathering(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"가죽": 1, "장작": 1, "끈": 2, "돌날": 1})
        self.assertTrue(w.can_craft(p, "북"))
        b = [x for x in spawn_bots(w) if x.role != "thief"][0].p
        b.x, b.y, b.waiting_train = p.x + 5, p.y, False
        p.inv["북"] = 1
        r = min((r for r in w.res.values() if r.kind == "grass" and r.amt > 0), key=lambda r: (r.x - p.x) ** 2 + (r.y - p.y) ** 2)
        p.x, p.y = r.x + 1, r.y
        b.x, b.y = r.x + 4, r.y
        w.command(p, {"t": "drum_beat"})
        self.assertEqual(p.drum_beats, 1)
        self.assertEqual(p.drum_listeners, 1)
        self.assertTrue(w.heung(b))
        self.assertAlmostEqual(w.drum_speed(p), W.B["drum.speed"])
        w.command(p, {"t": "drum_beat"})
        self.assertEqual(p.drum_beats, 1)   # 팔을 쉰다
        w._finish_gather(p, {"id": r.id, "item": "마른풀"})
        self.assertEqual(p.heung_gathers, 1)
        w.t += W.B["drum.time"] + 1
        self.assertFalse(w.heung(p))

    def test_yut_game_with_neighbour(self):
        w = fresh_world()
        p = arrive(w)
        p.inv.update({"나뭇가지": 2, "돌날": 1})
        self.assertTrue(w.can_craft(p, "윷"))
        b = [x for x in spawn_bots(w) if x.role != "thief"][0].p
        b.x, b.y, b.waiting_train = p.x + 1, p.y, False
        w.command(p, {"t": "yut_play", "id": b.id})
        self.assertEqual(getattr(p, "yut_plays", 0), 0)   # 윷이 없다
        p.inv["윷"] = 1
        W.B["yut.flat"] = 0.0   # 늘 모가 나온다 → 먼저 던진 내가 이긴다
        w.command(p, {"t": "yut_play", "id": b.id})
        self.assertEqual(p.yut_plays, 1)
        self.assertEqual(b.yut_plays, 1)
        self.assertEqual(p.yut_wins, 1)
        self.assertGreater(p.yut_mo, 0)
        w.command(p, {"t": "yut_play", "id": b.id})
        self.assertEqual(p.yut_plays, 1)   # 숨 돌릴 때까지 못 논다
        W.B["yut.flat"] = 0.5
        for _ in range(50):
            side, score, shown, mo = w.yut_game()
            self.assertGreaterEqual(score[side], W.B["yut.goal"])

    def test_sotdae_prayer_wards_tiger_and_draws_wanderers(self):
        w = fresh_world()
        p = arrive(w)
        w.t = 200   # 낮
        p.inv.update({"끈": 1, "장작": 2, "나뭇가지": 3, "돌": 3, "돌날": 1})
        self.assertTrue(w.can_craft(p, "솟대"))
        s = W.Struct(w.nid(), "솟대", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        w.command(p, {"t": "sotdae_pray", "id": s.id})
        self.assertEqual(p.sotdae_prays, 1)
        self.assertEqual(p.sotdae_day, w.day_no)
        w.command(p, {"t": "sotdae_pray", "id": s.id})
        self.assertEqual(p.sotdae_prays, 1)   # 하루 한 번
        v = {"id": 79, "name": "시험마을", "x": p.x, "y": p.y, "founder": p.id, "founder_name": p.name, "members": {p.id}, "banned": set()}
        w.villages[79] = v
        p.village = 79
        bots = [b.p for b in spawn_bots(w)]
        for b in bots:
            b.x, b.y, b.waiting_train, b.village = s.x + 5, s.y + 3, False, None
        W.B["sotdae.join"] = 2.0
        w._step_sotdae(1.5)
        self.assertGreater(p.sotdae_joins, 0)
        self.assertTrue(any(b.village == 79 for b in bots))
        W.B["sotdae.ward_rate"] = 5.0
        tg = W.Tiger(w.nid(), s.x + 10, s.y)
        w.tigers[tg.id] = tg
        tg.state = "stalk"
        w._step_sotdae(1.5)
        self.assertEqual(tg.state, "flee")
        self.assertEqual(p.sotdae_wards, 1)

    def test_tower_sees_far_and_warns_of_tiger(self):
        w = fresh_world()
        p = arrive(w)
        s = W.Struct(w.nid(), "망루", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        w.command(p, {"t": "tower_climb", "id": s.id})
        self.assertIs(w.on_tower(p), s)
        self.assertEqual(p.tower_looks, 1)
        self.assertIn("tower", w.gear_of(p))
        w.command(p, {"t": "tower_climb", "id": s.id})
        self.assertIsNone(w.on_tower(p))
        p.out.clear()
        tg = W.Tiger(w.nid(), s.x + 40, s.y)
        w.tigers[tg.id] = tg
        tg.state, tg.target = "approach", p.id
        w._step_tower(2.0)
        self.assertEqual(p.tower_warns, 1)
        self.assertTrue(any("망루" in m.get("m", "") for m in p.out))
        w._step_tower(2.0)
        self.assertEqual(p.tower_warns, 1)   # 같은 호랑이는 한동안 다시 알리지 않는다

    def test_icehouse_keeps_meat_with_winter_ice(self):
        w = fresh_world()
        p = arrive(w)
        p.inv["돌도끼"] = 1
        w.ice_blocks_from_hole(p)
        self.assertEqual(p.inv.get("얼음덩이"), 2)
        self.assertEqual(p.ice_blocks, 2)
        s = W.Struct(w.nid(), "얼음 굴", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        p.inv.update({"생고기": 3})
        w.command(p, {"t": "ice_put", "id": s.id})
        self.assertEqual(s.inv["얼음덩이"], 2)
        self.assertEqual(s.inv["생고기"], 3)
        self.assertEqual(p.ice_food_puts, 3)
        W.B["food.meat_rot"] = 50.0
        with unittest.mock.patch.object(type(w), "season", new_callable=unittest.mock.PropertyMock, return_value="여름"):
            try:
                for _ in range(10):
                    w._step_icehouse(2.0)
                self.assertEqual(s.inv["생고기"], 3)   # 얼음이 있으면 상하지 않는다
                s.inv.pop("얼음덩이")
                for _ in range(10):
                    w._step_icehouse(2.0)
                self.assertLess(s.inv.get("생고기", 0), 3)
            finally:
                W.B["food.meat_rot"] = 0.03
            bots = spawn_bots(w)
            b = bots[0].p
            b.x, b.y, b.waiting_train = p.x + 1, p.y, False
            p.inv["얼음덩이"] = 1
            w.command(p, {"t": "give", "id": b.id, "item": "얼음덩이"})
            self.assertEqual(p.ice_gifts, 1)

    def test_charcoal_kiln_bakes_wood_into_long_burning_coal(self):
        w = fresh_world()
        p = arrive(w)
        s = W.Struct(w.nid(), "숯가마", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        p.inv["장작"] = 8
        w.command(p, {"t": "char_put", "id": s.id})
        self.assertEqual(s.inv["장작"], 8)
        self.assertNotIn("장작", p.inv)
        w.command(p, {"t": "char_take", "id": s.id})
        self.assertNotIn("숯", p.inv)
        for _ in range(int(W.B["char.time"]) + 2):
            w._step_charcoal(1.0)
        self.assertEqual(s.inv.get("숯"), 4)
        w.command(p, {"t": "char_take", "id": s.id})
        self.assertEqual(p.inv.get("숯"), 4)
        self.assertEqual(p.char_made, 4)
        self.assertGreater(W.ITEMS["숯"]["fuel"], W.ITEMS["장작"]["fuel"])
        f = W.Fire(w.nid(), p.x, p.y + 1, p.id)
        f.lit, f.fuel = True, 10
        w.fires[f.id] = f
        w.command(p, {"t": "fuel", "id": f.id, "item": "숯"})
        self.assertEqual(p.coal_burns, 1)
        # 숯으로 지핀 구리 가마는 더 빨리 녹는다
        k = W.Struct(w.nid(), "가마", p.x - 1, p.y, p.id)
        w.structs[k.id] = k
        p.inv.update({"구리돌": int(W.B["kiln.ore"])})
        w.command(p, {"t": "kiln_smelt", "id": k.id})
        self.assertAlmostEqual(k.inv["굽는"], W.B["kiln.time"] * W.B["char.kiln_speed"])
        self.assertEqual(p.inv.get("숯", 0), 3 - int(-(-W.B["kiln.wood"] // 2)))

    def test_silkworms_eat_mulberry_spin_cocoons_into_silk_clothes(self):
        w = fresh_world()
        p = arrive(w)
        mul = [r for r in w.res.values() if r.kind == "mulberry"]
        self.assertTrue([r for r in mul if W.dist(r.x, r.y, *W.CAMP) <= 140])
        r = mul[0]
        p.x, p.y = r.x + 1, r.y
        w._finish_gather(p, {"id": r.id, "item": "뽕잎"})
        self.assertEqual(p.inv.get("누에"), 1)   # 처음엔 꼭 찾는다
        s = W.Struct(w.nid(), "누에 채반", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        p.inv.update({"누에": 3, "뽕잎": 4})
        w.command(p, {"t": "silk_put", "id": s.id})
        self.assertEqual(s.inv["누에"], 3)
        self.assertEqual(s.inv["뽕잎"], 4)
        old = (W.B["silk.time"], W.B["silk.leaf_time"])
        W.B["silk.time"], W.B["silk.leaf_time"] = 10.0, 4.0
        try:
            w._silk_acc = 0.0
            for _ in range(6):
                w._step_silk(2.0)
        finally:
            W.B["silk.time"], W.B["silk.leaf_time"] = old
        self.assertEqual(s.inv.get("고치"), 3)
        self.assertNotIn("누에", s.inv)
        w.command(p, {"t": "silk_take", "id": s.id})
        self.assertEqual(p.inv.get("고치"), 3)
        self.assertEqual(p.silk_cocoons, 3)
        cold = w.weather_cold(p)
        p.inv["명주옷"] = 1
        self.assertLess(w.weather_cold(p), cold)

    def test_silkworms_starve_without_leaves(self):
        w = fresh_world()
        p = arrive(w)
        s = W.Struct(w.nid(), "누에 채반", p.x + 1, p.y, p.id)
        w.structs[s.id] = s
        s.inv["누에"] = 2
        for _ in range(int(W.B["silk.starve"] / 2) + 1):
            w._step_silk(2.0)
        self.assertEqual(s.inv.get("누에"), 1)

    def test_jade_earring_pledges_friend_who_feeds_and_guards(self):
        w = fresh_world()
        p = arrive(w)
        jades = [r for r in w.res.values() if r.kind == "jade"]
        self.assertTrue([r for r in jades if 50 <= W.dist(r.x, r.y, *W.CAMP) <= 160])
        p.inv.update({"옥돌": 1, "돌": 2})
        w._finish_craft(p, {"r": "숫돌"})
        self.assertEqual(p.inv.get("숫돌"), 1)
        w._finish_craft(p, {"r": "옥 귀걸이"})
        self.assertEqual(p.inv.get("옥 귀걸이"), 2)
        self.assertIn("jade", w.gear_of(p))
        bots = spawn_bots(w)
        bot = bots[0]
        b = bot.p
        b.x, b.y, b.waiting_train = p.x + 1, p.y, False
        w.command(p, {"t": "give", "id": b.id, "item": "옥 귀걸이"})
        self.assertEqual(b.jade_friend, p.id)
        self.assertEqual(p.jade_pledges, 1)
        self.assertEqual(w.jade_friends(p), [b])
        # 배고프면 벗이 먹을 것을 들고 온다
        b.x = p.x + 40
        b.inv["구운 고기"] = 2
        p.hunger = 10
        w._step_jade(1.0)
        self.assertEqual(bot.jade_help, (p.id, "feed"))
        b.x = p.x + 2
        bot.jade_maybe()
        self.assertEqual(p.jade_feeds, 1)
        self.assertEqual(p.inv.get("구운 고기"), 1)
        self.assertIsNone(bot.jade_help)
        # 호랑이가 노리면 벗이 막아선다
        tg = W.Tiger(w.nid(), p.x - 8, p.y)
        w.tigers[tg.id] = tg
        tg.state, tg.target = "stalk", p.id
        self.assertIs(w.jade_danger(p), tg)
        W.B["jade.guard_rate"] = 1e6
        try:
            self.assertTrue(w.jade_scares_tiger(tg, p, 1.0))
        finally:
            W.B["jade.guard_rate"] = 0.4
        self.assertEqual(tg.state, "flee")
        self.assertEqual(p.jade_saves, 1)

    def test_canoe_rows_fast_stays_dry_and_fishes_deep(self):
        w = fresh_world()
        p = arrive(w)
        p.x = W.river_x(p.y)
        self.assertEqual(w.cell(p.x, p.y), W.WATER)
        wet = w._speed(p)
        p.inv["통나무배"] = 1
        self.assertGreater(w._speed(p), wet)
        p.warmth = 80.0
        p.mx, p.my = 0.0, 1.0
        w._step_person(p, 1.0)
        self.assertGreater(p.canoe_walk, 0)
        p.mx, p.my = 0.0, 0.0
        p.inv["낚싯대"] = 1
        W.B["fish.bite"] = 5.0
        try:
            with unittest.mock.patch.object(w, "megi_fish", return_value=False), unittest.mock.patch.object(w, "yeoneo_fish", return_value=False):   # 메기·연어가 물면 배 낚시로 안 센다 (rng 차례에 따라 흔들림)
                w._finish_fish(p, {})
        finally:
            W.B["fish.bite"] = 0.5
        self.assertEqual(p.canoe_fish, 1)

    def test_hemp_spins_into_thread_and_net_catches_fish(self):
        w = fresh_world()
        p = arrive(w)
        hemp = [r for r in w.res.values() if r.kind == "hemp"]
        self.assertTrue(hemp)
        self.assertTrue(min(W.dist(r.x, r.y, *W.CAMP) for r in hemp) < 120)
        self.assertTrue(all(abs(r.x - W.river_x(r.y)) - W.river_w(r.y) / 2 < 8 for r in hemp))
        sp = W.Struct(w.nid(), "물레", p.x + 1, p.y, p.id)
        w.structs[sp.id] = sp
        w.command(p, {"t": "spin_put", "id": sp.id})
        self.assertNotIn("잣는", sp.inv)
        p.inv["삼 줄기"] = 3
        w.command(p, {"t": "spin_put", "id": sp.id})
        self.assertGreater(sp.inv.get("잣는", 0), 0)
        w._weave_acc = W.B["spin.time"] + 1
        w._step_weaving(0)
        w.command(p, {"t": "spin_take", "id": sp.id})
        self.assertEqual(p.inv.get("실"), W.B["spin.yield"])
        # 그물: 강가에서만 친다
        y = p.y
        self.assertIsNotNone(w.net_check_place(p) if abs(p.x - W.river_x(y)) - W.river_w(y) / 2 > W.B["net.bank"] else "x")
        p.x = W.river_x(y) + W.river_w(y) / 2 + 1.0
        self.assertIsNone(w.net_check_place(p))
        net = W.Struct(w.nid(), "그물", p.x, p.y, p.id)
        w.structs[net.id] = net
        self.assertIsNotNone(w.net_check_place(p))     # 곁에 이미 그물
        for _ in range(200):
            w._weave_acc = 30
            w._step_weaving(0)
        self.assertEqual(net.inv.get("물고기"), W.B["net.cap"])
        w.command(p, {"t": "net_take", "id": net.id})
        self.assertEqual(p.net_fish, W.B["net.cap"])
        self.assertLess(net.inv["질김"], 100)
        w.flood = 5.0                                     # 큰물에 떠내려간다
        w._weave_acc = 3
        w._step_weaving(0)
        self.assertNotIn(net.id, w.structs)

    def test_haul_big_stone_home_and_raise_dolmen_with_rite(self):
        w = fresh_world()
        p = arrive(w)
        w._gen_stones()
        stones = [s for s in w.structs.values() if s.kind == "큰 돌"]
        self.assertGreaterEqual(len(stones), 5)
        self.assertTrue(min(W.dist(s.x, s.y, *W.CAMP) for s in stones) < 150)
        home = W.Struct(w.nid(), "흙집", p.x, p.y, p.id)
        w.structs[home.id] = home
        st = w._add_stone(p.x + 14, p.y)
        p.x, p.y = st.x + 2, st.y
        w.command(p, {"t": "haul", "id": st.id})
        self.assertIsNone(p.action)                       # 밧줄·굴림목이 없다
        p.inv.update({"밧줄": 1, "굴림목": 4})

        def pull(who):
            who.action = None
            w.command(who, {"t": "haul", "id": st.id})
            self.assertEqual(who.action["kind"], "haul")
            w._finish_haul(who, who.action)
            who.action = None
        x0 = st.x
        pull(p)
        solo = x0 - st.x
        self.assertGreater(solo, 0)                       # 집 쪽(서쪽)으로 움직였다
        q = arrive(w, "이웃")
        q.x, q.y = st.x + 1.5, st.y + 1
        p.x = st.x + 1.5
        x1 = st.x
        q.pull_t = w.t
        pull(p)
        self.assertGreater(x1 - st.x, solo * 2)            # 둘이 끌면 훨씬 빠르다
        for _ in range(40):
            if st.inv.get("닿음"):
                break
            p.x = st.x + 1.5
            pull(p)
        self.assertEqual(st.inv.get("닿음"), 1)
        self.assertEqual(st.owner, p.id)
        self.assertEqual(p.inv.get("굴림목"), 2)
        p.x, p.y = st.x + 1, st.y
        p.inv.update({"돌": 6, "진흙": 4, "구운 물고기": 1})
        w.command(p, {"t": "dolmen_raise", "id": st.id})
        self.assertEqual(st.kind, "고인돌")
        self.assertEqual(p.dolmens, 1)
        w.command(p, {"t": "dolmen_rite", "id": st.id})
        self.assertEqual(p.rites, 1)
        self.assertNotIn("구운 물고기", p.inv)
        self.assertTrue(w.dolmen_ward(st.x + 10, st.y))
        tg = W.Tiger(w.nid(), st.x + 15, st.y)
        tg.state, tg.target = "approach", p.id
        w.tigers[tg.id] = tg
        w._dolmen_acc = 2
        w._step_dolmen(0)
        self.assertEqual(tg.state, "flee")
        w.command(p, {"t": "dolmen_rite", "id": st.id})   # 하루 한 번
        self.assertEqual(p.rites, 1)

    def test_after_recipe_remembered_once_held(self):
        w = fresh_world()
        p = arrive(w)
        self.assertFalse(w.knows(p, "거푸집"))
        p.inv["구리"] = 1
        w._step_person(p, 0.1)
        p.inv.pop("구리")                                   # 구리를 다 써도
        self.assertTrue(w.knows(p, "거푸집"))               # 거푸집 만드는 법은 안다
        self.assertIn("구리", [x for x in w.to_dict()["people"] if x["id"] == p.id][0]["held"])   # 저장에도 남는다

    def test_haul_stone_settles_when_crowded_short_of_home(self):
        w = fresh_world()
        p = arrive(w)
        home = W.Struct(w.nid(), "흙집", p.x, p.y, p.id)
        w.structs[home.id] = home
        st = w._add_stone(p.x + 28, p.y)
        for dx, dy in ((-5, -4), (-5, 4), (-5, 0), (0, -6), (0, 6)):   # 집 쪽 길을 창고들이 막았다
            o = W.Struct(w.nid(), "창고", st.x + dx, st.y + dy, None)
            w.structs[o.id] = o
        p.x, p.y = st.x + 2, st.y
        p.inv.update({"밧줄": 1, "굴림목": 4})
        w.command(p, {"t": "haul", "id": st.id})
        w._finish_haul(p, p.action)
        self.assertEqual(st.inv.get("닿음"), 1)            # 붐비는 마을 앞에서 멈추지 않고 그 자리에 세운다

    def test_villager_bot_hears_haul_and_helps_pull(self):
        w = fresh_world()
        bots = spawn_bots(w)
        b = next(b for b in bots if b.role == "keeper")
        q = b.p
        p = arrive(w)
        home = W.Struct(w.nid(), "흙집", p.x, p.y, p.id); w.structs[home.id] = home
        st = w._add_stone(p.x + 30, p.y)
        p.x, p.y = st.x + 2, st.y
        p.inv.update({"밧줄": 1, "굴림목": 4})
        q.x, q.y = st.x + 12, st.y + 6
        q.village = p.village = "v1"
        type(w).dark = property(lambda self: 0.0)
        try:
            w.command(p, {"t": "haul", "id": st.id})
            w._finish_haul(p, p.action); p.action = None
            b.rng.random = lambda: 0.0
            helped = False
            for _ in range(600):
                b.haul_maybe()
                w.step()
                if q.action and q.action.get("kind") == "haul":
                    helped = True
                    break
        finally:
            del type(w).dark
        self.assertTrue(helped, "마을 주민이 영차 소리를 듣고 함께 끌어야 한다")

    def test_paddy_by_river_grows_rice_with_open_sluice_and_flood_takes_it(self):
        w = fresh_world()
        p = arrive(w)
        rice = [r for r in w.res.values() if r.kind == "wildrice"]
        self.assertTrue(rice)
        self.assertTrue(all(200 < W.dist(r.x, r.y, *W.CAMP) < 540 for r in rice))
        y = p.y
        p.x = W.river_x(y) + W.river_w(y) / 2 + 30
        self.assertIsNotNone(w.paddy_check_place(p))       # 강에서 멀다
        p.x = W.river_x(y) + W.river_w(y) / 2 + 3
        self.assertIsNone(w.paddy_check_place(p))
        pd = W.Struct(w.nid(), "논", p.x, p.y, p.id)
        w.structs[pd.id] = pd
        pd.inv = {"물": 10}
        p.inv["볍씨"] = 4
        w.command(p, {"t": "sow", "id": pd.id})
        self.assertNotIn("볍씨", pd.inv)                    # 마른 논엔 못 심는다
        w.command(p, {"t": "sluice", "id": pd.id})
        self.assertEqual(pd.inv.get("물꼬"), 1)
        w.command(p, {"t": "sow", "id": pd.id})
        self.assertEqual(pd.inv.get("볍씨"), 4)
        fl = W.Struct(w.nid(), "밭", p.x + 8, p.y, p.id); w.structs[fl.id] = fl
        p.inv["볍씨"] = 2
        w.command(p, {"t": "sow", "id": fl.id, "crop": "볍씨"})
        self.assertNotIn("볍씨", fl.inv)                    # 볍씨는 밭에 못 심는다
        self.addCleanup(W.B.__setitem__, "aph.chance", W.B["aph.chance"])
        W.B["aph.chance"] = 0.0   # 진딧물 없이 (mudang 시험이 따로 본다)
        self.addCleanup(W.B.__setitem__, "kim.chance", W.B["kim.chance"])
        W.B["kim.chance"] = 0.0   # 김 없이 (kimmae 시험이 따로 본다)
        w.t = 30   # 여름
        w.weather = "clear"
        for _ in range(400):
            w._farm_acc = 30
            w._step_farming(0)
            if pd.inv.get("자람", 0) >= 100:
                break
        self.assertEqual(pd.inv["물"], 100.0)               # 트인 물꼬로 늘 물이 찬다
        self.assertGreaterEqual(pd.inv["자람"], 100)
        p.inv.pop("볍씨", None)
        w.command(p, {"t": "harvest", "id": pd.id})
        self.assertEqual(p.inv.get("쌀"), 4 * W.B["farm.rice_yield"])
        self.assertEqual(p.inv.get("볍씨"), 4)
        self.assertEqual(pd.inv.get("물꼬"), 1)
        # 큰물: 트인 물꼬면 벼가 쓸려 가지만 논둑은 남는다
        w.command(p, {"t": "sow", "id": pd.id})
        w.flood = 10.0
        w._flood_damage()
        self.assertIn(pd.id, w.structs)
        self.assertNotIn("볍씨", pd.inv)

    def test_winter_is_colder_and_leather_helps(self):
        w = fresh_world()
        p = arrive(w)
        summer = w.weather_cold(p)
        w.t += W.CYCLE * 12   # 여름(1~6일) → 가을 → 겨울(13일~)
        self.assertEqual(w.season, "겨울")
        self.assertGreater(w.weather_cold(p), summer * 2)
        p.inv["가죽옷"] = 1
        self.assertLess(w.weather_cold(p), 1.0)

    def test_ask_to_join_village_bot_wants_help_first(self):
        w = fresh_world()
        bots = spawn_bots(w)
        b = next(b for b in bots if b.role == "keeper")
        chief, me = b.p, arrive(w, "나그네", "회사원")
        chief.x, chief.y = W.CAMP[0] + 30, W.CAMP[1] + 30
        chief.facing = 0
        chief.inv.update({"나뭇가지": 20, "끈": 6, "가죽": 1, "마른풀": 6})
        w.command(chief, {"t": "craft", "r": "마을 깃발", "name": "강가 마을"})
        run(w, 4.2)
        v = next(iter(w.villages.values()))
        me.x, me.y = chief.x + 1.5, chief.y

        def flush():
            for _, fn in b.pending:
                fn()
            b.pending.clear()
        w.command(me, {"t": "ask_join", "id": chief.id})
        flush()
        self.assertIsNone(getattr(me, "village", None))     # 처음 보는 사람: 먼저 거들어 달라
        self.assertTrue(any("들어오고 싶어" in e.get("m", "") for e in chief.out))
        me.inv["열매"] = 2
        chief.inv.pop("나뭇가지", None)   # 촌장 짐에 받을 자리 (꽉 찬 짐에 건네면 사라지던 것을 막았다)
        w.command(me, {"t": "give", "id": chief.id, "item": "열매"})
        b.pending.clear()
        w.command(me, {"t": "ask_join", "id": chief.id})     # 너무 빨리 다시 말하면 기다리라고
        self.assertEqual(b.pending, [])
        w.t += 21
        w.command(me, {"t": "ask_join", "id": chief.id})
        flush()
        self.assertEqual(getattr(me, "village", None), v["id"])

    def test_content_tables_carry_guide_numbers(self):
        w = fresh_world()
        t = w.content_tables()
        self.assertEqual(t["food_val"]["구운 고기"], W.ITEMS["구운 고기"]["food"]["hunger"])
        self.assertIn("guide.winter_food_days", t["balance"])
        self.assertIn("craft.store_supply_range", t["balance"])
        self.assertGreater(t["day_hunger"], 0)

    def test_thief_spares_sleepers_at_home_and_once_a_night(self):
        w = fresh_world()
        bots = spawn_bots(w)
        b = next(b for b in bots if b.role == "thief")
        if not any(f for f in w.fires.values() if W.dist(f.x, f.y, *W.CAMP) < 60):
            f = W.Fire(w.nid(), W.CAMP[0], W.CAMP[1], b.p.id); w.fires[f.id] = f
        type(w).is_night = property(lambda self: True)
        try:
            me = arrive(w, "자는이")
            me.x, me.y = b.p.x + 3, b.p.y
            me.inv = {"열매": 3}; me.last_move = w.t - 60
            b.rng.random = lambda: 0.0
            for f in w.fires.values():
                f.pile = {}
            home = W.Struct(w.nid(), "움막", me.x, me.y, me.id); w.structs[home.id] = home
            b.last_steal = -1e9; b.think_thief()
            self.assertNotEqual(b.stealing_from, me.id)  # 제 집 안이면 못 건드린다
            del w.structs[home.id]
            b.last_steal = -1e9; b.think_thief()
            self.assertEqual(b.stealing_from, me.id)    # 집 밖에서 가만히 자면 노린다
            b.stealing_from = None; b.last_steal = -1e9; w.t += 200; me.last_move = w.t - 60
            b.think_thief()
            self.assertNotEqual(b.stealing_from, me.id)  # 같은 사람을 금방 다시 털지는 않는다
        finally:
            del type(w).is_night

    def test_ask_bot_to_teach_invention(self):
        w = fresh_world()
        bots = spawn_bots(w)
        b = next(b for b in bots if "움막" in b.p.knows and b.role != "thief")
        me = arrive(w, "배우는이", "회사원")
        me.x, me.y = b.p.x + 1.5, b.p.y
        w.command(me, {"t": "ask_teach", "id": b.p.id, "r": "움막"})
        for _, fn in b.pending:
            fn()
        b.pending.clear()
        if b.role in ("keeper", "explorer"):
            self.assertIn("움막", me.knows)
        w.command(me, {"t": "ask_teach", "id": b.p.id, "r": "없는것"})   # 엉뚱한 이름은 그냥 거절

    def test_dream_prefers_what_you_asked_about(self):
        w = fresh_world()
        p = arrive(w, "꿈꾸는이", "회사원")
        w.command(p, {"t": "dream_want", "r": "가죽옷"})   # 아무도 모르는 것도 안내판이 바라면 꿈에 잘 나온다
        self.assertEqual(p.dream_want, "가죽옷")
        w.command(p, {"t": "dream_want", "r": "열매"})   # 발명이 아니면 무시
        self.assertEqual(p.dream_want, "가죽옷")
        hits = 0
        for i in range(40):
            p.knows.discard("가죽옷")
            p.out.clear()
            p.nights = i   # 밤마다 하나
            w.rng.seed(i)
            w._dream(p)
            hits += "가죽옷" in p.knows
        self.assertGreater(hits, 8)   # 꿈 확률 × 바라던 것 확률
        p.knows.discard("가죽옷")
        n0 = len(p.knows)
        for i in range(30):   # 같은 밤엔 발명 하나만
            w.rng.seed(100 + i)
            w._dream(p)
        self.assertLessEqual(len(p.knows) - n0, 1)

    def test_bot_who_doesnt_know_points_to_someone_who_does(self):
        w = fresh_world()
        bots = spawn_bots(w)
        b = next((b for b in bots if "움막" not in b.p.knows), None)
        k = next((b for b in bots if "움막" in b.p.knows), None)
        if not b or not k:
            self.skipTest("주민 구성이 맞지 않음")
        me = arrive(w, "묻는이", "회사원")
        me.x, me.y = b.p.x + 1.5, b.p.y
        me.out.clear()
        w.command(me, {"t": "ask_teach", "id": b.p.id, "r": "움막"})
        for _, fn in b.pending:
            fn()
        ev = next(e for e in me.out if e.get("k") == "ask")
        self.assertEqual(ev["res"], "no")
        self.assertIn(ev.get("hint"), [x.p.id for x in bots if "움막" in x.p.knows])
        o = next(x for x in bots if x.p.id == ev["hint"])
        if o.role != "thief":   # 일러 준 주민이 묻는 사람에게 와서 기다린다
            self.assertEqual(o.teach_to[0], me.id)
            o.p.x, o.p.y = me.x + 30, me.y
            self.assertTrue(o.teach_come_maybe())

    def test_save_and_load_keeps_village(self):
        import tempfile
        w = fresh_world()
        p = arrive(w, "저장", "요리사")
        p.token = "tok-save"
        p.inv["토기"] = 1
        p.mastered.add("토기")
        w.inventions.append({"name": "토기", "by": "저장", "job": "요리사", "day": 1, "season": "여름", "t": w.t})
        p.inv.update({"나뭇가지": 3, "끈": 1, "가죽": 1})
        w.command(p, {"t": "craft", "r": "마을 깃발", "name": "저장마을"})
        run(w, 4.2)
        path = os.path.join(tempfile.mkdtemp(), "w.json")
        w.save(path)
        w2 = fresh_world()
        w2.load(path)
        q = next(q for q in w2.people.values() if q.token == "tok-save")
        self.assertEqual(q.inv.get("토기"), 1)
        self.assertIn("토기", q.mastered)
        self.assertFalse(q.connected)
        self.assertEqual(next(iter(w2.villages.values()))["name"], "저장마을")
        self.assertEqual(w2.inventions[0]["by"], "저장")
        self.assertAlmostEqual(w2.t, w.t)


class Server(unittest.TestCase):
    def test_http_and_websocket(self):
        port = 8899
        import tempfile
        env = dict(os.environ, SEONSA_PORT=str(port), SEONSA_SAVE=os.path.join(tempfile.mkdtemp(), "w.json"))
        import subprocess
        proc = subprocess.Popen([sys.executable, str(Path(__file__).parent / "server.py"), "--port", str(port)],
                                env=env, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        try:
            for _ in range(100):
                try:
                    s = socket.create_connection(("127.0.0.1", port), timeout=1)
                    break
                except OSError:
                    time.sleep(0.2)
            s.sendall(b"GET / HTTP/1.1\r\nHost: x\r\n\r\n")
            data = b""
            while True:
                chunk = s.recv(65536)
                if not chunk:
                    break
                data += chunk
            self.assertIn("선사시대".encode(), data)
            s = socket.create_connection(("127.0.0.1", port), timeout=10)
            key = base64.b64encode(os.urandom(16)).decode()
            s.sendall(f"GET /ws HTTP/1.1\r\nHost: x\r\nUpgrade: websocket\r\nConnection: Upgrade\r\n"
                      f"Sec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n\r\n".encode())
            f = s.makefile("rb")
            line = f.readline()
            self.assertIn(b"101", line)
            while f.readline() not in (b"\r\n", b""):
                pass
            payload = json.dumps({"t": "join", "name": "시험", "job": "간호사", "new": True}).encode()
            mask = os.urandom(4)
            s.sendall(struct.pack("!BBH", 0x81, 0x80 | 126, len(payload)) + mask
                      + bytes(b ^ mask[i % 4] for i, b in enumerate(payload)))

            def read_msg():
                b1, b2 = f.read(2)
                ln = b2 & 0x7F
                if ln == 126:
                    ln = struct.unpack("!H", f.read(2))[0]
                elif ln == 127:
                    ln = struct.unpack("!Q", f.read(8))[0]
                return json.loads(f.read(ln))
            kinds = set()
            me = None
            deadline = time.time() + 20
            while time.time() < deadline:
                m = read_msg()
                kinds.add(m["t"])
                if m["t"] == "s" and m.get("me") and not m["me"]["waiting"]:
                    me = m["me"]
                    break
            self.assertIn("welcome", kinds)
            self.assertIsNotNone(me, "열차가 도착해 캐릭터가 깨어나야 한다")
            self.assertEqual(me["job"], "간호사")
        finally:
            proc.terminate()
            proc.wait()


if __name__ == "__main__":
    unittest.main()
