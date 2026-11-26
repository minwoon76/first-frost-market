"""Exercise a live local server with independent resident sessions."""
import json
import os
import sqlite3
import subprocess
import sys
import tempfile
import time
import unittest
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from urllib.error import HTTPError
from urllib.request import Request, urlopen


class VillageTest(unittest.TestCase):
    def setUp(self):
        temporary = tempfile.TemporaryDirectory()
        self.addCleanup(temporary.cleanup)
        self.db = Path(temporary.name) / "village.sqlite"
        with sqlite3.connect(self.db) as db:
            db.executescript("""
            CREATE TABLE player(token TEXT PRIMARY KEY,name TEXT,x INTEGER,y INTEGER,bag TEXT,cook_xp INTEGER DEFAULT 0);
            CREATE TABLE offer(id INTEGER PRIMARY KEY AUTOINCREMENT,owner TEXT,item TEXT,price TEXT);
            INSERT INTO player VALUES ('legacy','기존 주민',2,1,'{"정성 보존식":1}',2);
            INSERT INTO offer(owner,item,price) VALUES ('legacy','원정 보존식','나무');
            """)
        self.start_server()

    def start_server(self):
        process = subprocess.Popen(
            [sys.executable, str(Path(__file__).with_name("server.py"))],
            stdout=subprocess.PIPE, stderr=subprocess.DEVNULL, text=True,
            env={**os.environ, "FROST_DB": str(self.db), "FROST_PORT": "0"},
        )
        self.addCleanup(self.stop_server, process)
        self.process = process
        self.url = process.stdout.readline().strip().split()[-1]

    @staticmethod
    def stop_server(process):
        if process.poll() is None:
            process.terminate()
        process.wait(timeout=5)
        process.stdout.close()

    def send(self, command, token=None, expected=200, **fields):
        request = Request(self.url + "action", json.dumps(dict(command=command, token=token, **fields)).encode())
        try:
            response = urlopen(request, timeout=5)
        except HTTPError as error:
            response = error
        with response:
            result = json.load(response)
            self.assertEqual(response.status, expected, result)
            return result

    def move(self, token, *places):
        for place in places:
            self.send("move", token, place=place)

    def finish_craft(self, token, method):
        started = self.send("craft", token, method=method)
        self.assertGreater(started["craft_job"]["remaining_ms"], 0)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (token,))
        return self.send("collect_craft", token)

    def test_craft_survives_restart_and_collects_once(self):
        token = self.send("join", name="요리 주민")["token"]
        for place in ("숲", "물가"):
            self.move(token, place)
            self.send("gather", token)
        self.move(token, "장터", "모닥불")
        started = self.send("craft", token, method="quick")
        self.assertEqual(started["player"]["cook_xp"], 0)
        self.assertNotIn("원정 보존식", started["player"]["bag"])
        self.send("craft", token, method="quick", expected=400)
        self.send("collect_craft", token, expected=400)
        self.stop_server(self.process)
        self.start_server()
        pending = self.send("status", token)
        self.assertEqual(pending["craft_job"]["item"], "원정 보존식")
        self.assertEqual(pending["player"]["bag"]["생선"], 0)
        time.sleep(pending["craft_job"]["remaining_ms"] / 1000 + 0.05)
        collected = self.send("collect_craft", token)
        self.assertEqual(collected["player"]["quality"]["원정 보존식"], [55])
        self.assertEqual(collected["player"]["cook_xp"], 1)
        self.send("collect_craft", token, expected=400)
        self.assertIsNone(self.send("status", token)["craft_job"])

    def test_shared_weather_and_survival(self):
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        explorer = self.send("join", name="탐험 주민")
        other = self.send("join", name="다른 주민")
        self.assertEqual(explorer["world"], other["world"])
        self.assertEqual(explorer["world"]["weather"], "폭설")
        token = explorer["token"]
        self.move(token, "숲")
        self.send("gather", token)
        self.send("warm_up", token, expected=400)
        self.move(token, "물가")
        self.send("gather", token)
        fed = self.send("eat", token, item="생선")["player"]
        self.assertEqual((fed["hunger"], fed["warmth"], fed["bag"]["생선"]), (100, 82, 0))
        self.move(token, "가죽집")
        self.send("gather", token)
        self.send("gather", token)
        self.move(token, "재봉 작업대")
        self.finish_craft(token, "boots")
        equipped = self.send("equip", token, item="방한화")["player"]
        self.assertEqual(equipped["bag"]["방한화"], 0)
        self.move(token, "장터")
        cold = self.send("status", token)["player"]
        self.assertEqual(cold["warmth"], equipped["warmth"] - 6)
        self.move(token, "모닥불")
        warmed = self.send("warm_up", token)["player"]
        self.assertEqual(warmed["warmth"], 92)
        self.assertEqual(warmed["bag"]["나무"], 0)
        self.stop_server(self.process)
        self.start_server()
        resumed = self.send("status", token)
        self.assertEqual(resumed["player"], warmed)
        self.assertEqual(resumed["world"], explorer["world"])

    def test_mountain_route_closes_without_trapping_residents(self):
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        token = self.send("join", name="산행 주민")["token"]
        self.send("move", token, place="능선", expected=400)
        self.move(token, "숲")
        self.send("gather", token)
        self.move(token, "물가", "가죽집", "산길 어귀", "능선", "밤나무 골짜기")
        gathered = self.send("gather", token)
        self.assertEqual(gathered["resource"], "산밤")
        self.assertEqual(gathered["player"]["bag"]["산밤"], 1)
        self.assertEqual(self.send("eat", token, item="산밤")["player"]["hunger"], 100)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        snowed_in = self.send("status", token)
        self.assertIsNone(snowed_in["resource"])
        self.assertIn("능선", snowed_in["destinations"])
        self.send("gather", token, expected=400)
        self.move(token, "능선")
        snowy_ridge = self.send("status", token)
        self.assertEqual(snowy_ridge["player"]["warmth"], 88)
        self.assertNotIn("밤나무 골짜기", snowy_ridge["destinations"])
        self.send("move", token, place="밤나무 골짜기", expected=400)
        self.move(token, "산속 쉼터")
        warmed = self.send("warm_up", token)
        self.assertEqual(warmed["player"]["warmth"], 100)
        self.assertEqual(warmed["player"]["bag"]["나무"], 0)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", token)["place"], "산속 쉼터")

    def test_snowy_mountain_firewood_and_return(self):
        first, second = [
            self.send("join", name=name)["token"] for name in ("첫 산행 주민", "둘째 산행 주민")
        ]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        for token in (first, second):
            self.move(token, "숲", "물가", "가죽집", "산길 어귀", "능선", "산속 쉼터", "산기슭 고목")
        status = self.send("status", first)
        self.assertEqual(status["resource"], "나무")
        self.assertNotIn("밤나무 골짜기", status["destinations"])
        self.send("move", first, place="밤나무 골짜기", expected=400)
        chopped = self.send("gather", first)
        self.assertGreater(chopped["regrow_seconds"], 85)
        self.assertEqual(self.send("gather", first)["resource_stock"], 0)
        self.send("gather", second, expected=400)
        self.move(first, "산속 쉼터")
        self.send("warm_up", first)
        warmed = self.send("warm_up", first)
        self.assertEqual(warmed["player"]["warmth"], 93)
        self.move(first, "능선", "산길 어귀", "가죽집", "물가", "숲", "집")
        self.assertGreater(self.send("status", first)["player"]["warmth"], 0)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", second)["resource_stock"], 0)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=? WHERE place='산기슭 고목'", (int(time.time()),))
        restored = self.send("gather", second)
        self.assertEqual(restored["player"]["bag"]["나무"], 1)
        self.assertEqual(restored["resource_stock"], 0)
        self.assertGreater(restored["regrow_seconds"], 85)

    def test_mountain_shelter_cooks_chestnuts_after_hunger_recovery(self):
        hiker = self.send("join", name="산밤 채집 주민")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
            db.execute("UPDATE player SET hunger=14 WHERE token=?", (hiker,))
        self.move(hiker, "숲", "물가", "가죽집", "산길 어귀", "능선", "밤나무 골짜기")
        for _ in range(2):
            self.send("gather", hiker)
        self.move(hiker, "산기슭 고목")
        wood = self.send("gather", hiker)
        self.assertEqual(wood["player"]["hunger"], 0)
        self.move(hiker, "산속 쉼터")
        self.assertIn("회복", self.send("craft", hiker, method="chestnut", expected=400)["error"])
        self.assertEqual(self.send("eat", hiker, item="산밤")["player"]["hunger"], 20)
        self.assertIn("모닥불", self.send("craft", hiker, method="stew", expected=400)["error"])
        cooked = self.finish_craft(hiker, "chestnut")["player"]
        self.assertEqual(cooked["quality"]["산밤 보존식"], [80])
        self.assertEqual(cooked["bag"]["나무"], 0)
        self.move(hiker, "능선", "산길 어귀", "가죽집", "물가", "숲", "집")
        returned = self.send("eat", hiker, item="산밤 보존식")["player"]
        self.assertEqual(returned["hunger"], 48)

    def test_shared_harvest_and_chestnut_commission(self):
        first, second = [self.send("join", name=name)["token"] for name in ("채집 주민", "주문 주민")]
        for token in (first, second):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "가죽집", "산길 어귀", "능선", "밤나무 골짜기")
        self.assertEqual(self.send("gather", first)["resource_stock"], 1)

        def gather_last(token):
            request = Request(self.url + "action", json.dumps(
                dict(command="gather", token=token)).encode())
            try:
                with urlopen(request, timeout=5) as response:
                    return response.status
            except HTTPError as error:
                with error:
                    return error.code

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(gather_last, (first, second))), [200, 400])
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", second)["resource_stock"], 0)
        self.send("gather", second, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?",
                       (int(time.time()) - 1, "밤나무 골짜기"))
        self.assertEqual(self.send("status", second)["resource_stock"], 1)
        self.assertEqual(self.send("gather", second)["resource_stock"], 0)

        for token in (first, second):
            self.move(token, "능선", "산길 어귀", "가죽집", "재봉 작업대", "장터")
        order = self.send("post_order", second, item="산밤 보존식", reward="산밤",
                          quantity=1, minimum=80, minutes=30, request_id="chestnut")
        number = order["orders"][0]["id"]
        self.send("accept_order", first, id=number)
        self.move(first, "모닥불")
        cooked = self.finish_craft(first, "chestnut")["player"]
        self.assertEqual(cooked["quality"]["산밤 보존식"], [80])
        self.assertEqual(cooked["cook_xp"], 1)
        self.assertEqual(cooked["bag"]["나무"], 0)
        self.move(first, "장터")
        delivered = self.send("deliver_order", first, id=number)
        self.assertEqual(delivered["orders"][0]["status"], "completed")
        self.assertEqual(delivered["player"]["bag"]["산밤"], cooked["bag"]["산밤"] + 1)
        customer = self.send("status", second)["player"]
        self.assertEqual(customer["quality"]["산밤 보존식"], [80])
        fed = self.send("eat", second, item="산밤 보존식")["player"]
        self.assertEqual(fed["hunger"], min(100, customer["hunger"] + 40))
        self.assertEqual(fed["bag"]["산밤 보존식"], 0)

    def test_tidal_flat_access_footwear_and_shell_trade(self):
        maker, buyer = [self.send("join", name=name)["token"] for name in ("갯벌 주민", "맨발 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
            db.execute("UPDATE player SET bag=? WHERE token=?",
                       (json.dumps({"나무": 1, "가죽": 1, "방한화": 1}), maker))
            db.execute("UPDATE player SET bag=? WHERE token=?", (json.dumps({"나무": 1}), buyer))
        self.move(maker, "숲", "물가", "장터", "재봉 작업대")
        worked = self.finish_craft(maker, "draining")
        self.assertEqual(worked["player"]["quality"]["갯벌화"], [90])
        equipped = self.send("equip", maker, item="갯벌화")
        self.assertEqual(equipped["player"]["footwear_quality"], 90)
        self.move(maker, "장터", "모닥불", "갈대 둑")
        self.move(buyer, "숲", "모닥불", "갈대 둑")
        for token, warmth in ((maker, 99), (buyer, 94)):
            entered = self.send("move", token, place="갯벌")
            self.assertEqual(entered["world"]["tide"], "썰물")
            self.assertEqual(entered["player"]["warmth"], warmth)
        self.assertEqual(self.send("gather", maker)["resource_stock"], 3)
        self.assertEqual(self.send("status", buyer)["resource_stock"], 3)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 125,))
        self.stop_server(self.process)
        self.start_server()
        resumed = self.send("status", maker)
        self.assertEqual(resumed["world"]["tide"], "밀물")
        self.assertEqual(resumed["place"], "갯벌")
        self.assertEqual(resumed["shelter_route"], ["갈대 둑", "모닥불"])
        self.assertEqual(resumed["player"]["footwear_quality"], 90)
        self.assertIsNone(resumed["resource"])
        self.send("gather", maker, expected=400)
        for token in (maker, buyer):
            self.move(token, "갈대 둑")
            self.send("move", token, place="갯벌", expected=400)
            self.move(token, "모닥불", "장터")
        swapped = self.send("equip", maker, item="방한화")
        self.assertEqual(swapped["player"]["bag"]["갯벌화"], 0)
        pair, = swapped["player"]["stowed_footwear"]
        self.assertEqual((pair["item"], pair["quality"], pair["condition"]), ("갯벌화", 90, 90))
        self.send("equip", buyer, pair_id=pair["id"], expected=400)
        put_back = self.send("equip", maker, pair_id=pair["id"])["player"]
        self.assertEqual((put_back["footwear_condition"], put_back["footwear_quality"]), (90, 90))
        self.assertEqual(put_back["stowed_footwear"], [])
        self.send("repair_footwear", maker, expected=400)
        self.move(maker, "재봉 작업대")
        self.send("repair_footwear", maker, expected=400)
        self.move(maker, "가죽집")
        self.send("gather", maker)
        self.move(maker, "재봉 작업대")
        repaired = self.send("repair_footwear", maker)["player"]
        self.assertEqual((repaired["footwear_condition"], repaired["footwear_quality"], repaired["bag"]["가죽"]),
                         (100, 90, 0))
        self.send("repair_footwear", maker, expected=400)
        self.move(maker, "장터")
        offer = self.send("offer", maker, item="조개", price="나무")
        purchased = self.send("buy", buyer, id=next(row["id"] for row in offer["offers"] if row["mine"]))
        self.assertEqual(purchased["player"]["bag"]["조개"], 1)

    def test_north_river_clay_and_rain_escape(self):
        digger, buyer = [self.send("join", name=name)["token"] for name in ("강둑 주민", "교역 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        self.move(digger, "숲", "물가", "북쪽 강둑", "진흙터")
        mined = self.send("gather", digger)
        self.assertEqual((mined["resource"], mined["resource_stock"]), ("점토", 3))
        self.assertGreater(mined["regrow_seconds"], 40)
        self.move(buyer, "숲")
        self.send("gather", buyer)
        self.move(buyer, "물가", "북쪽 강둑")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 905,))
        self.send("move", buyer, place="진흙터", expected=400)
        guide = self.send("status", buyer, harvest_target="진흙터")["harvest_route"]
        self.assertEqual(guide["route_reopens_at"], now + 895)
        self.assertEqual(guide["reopening"], {"weather": "첫서리", "stock": 4})
        self.send("gather", digger, expected=400)
        self.assertIn("북쪽 강둑", self.send("status", digger)["destinations"])
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", digger)["place"], "진흙터")
        self.move(digger, "북쪽 강둑")
        for token in (digger, buyer):
            self.move(token, "물가", "장터")
        listed = self.send("offer", digger, item="점토", price="나무")
        offer = next(row["id"] for row in listed["offers"] if row["mine"])
        bought = self.send("buy", buyer, id=offer)
        self.assertEqual(bought["player"]["bag"]["점토"], 1)
        self.assertEqual(bought["trade_receipts"][0]["item"], "점토")

    def test_basket_harvest_shared_last_item_never_overdraws(self):
        first, second = [self.send("join", name=name)["token"] for name in ("채집 주민", "목공 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (first, second):
            self.move(token, "숲")
            self.send("gather_basket", token, expected=400)
            for _ in range(2):
                self.send("gather", token)
            self.move(token, "집", "서쪽 오솔길", "목공 작업대")
            self.finish_craft(token, "wood_basket")
            self.move(token, "곡식밭")
        for stock in (4, 2):
            gathered = self.send("gather_basket", first)
            self.assertEqual(gathered["resource_stock"], stock)
            self.assertEqual(gathered["basket_capacity"], 2)
        self.assertEqual(self.send("gather", first)["player"]["bag"]["곡식"], 5)

        def gather_last(token):
            request = Request(self.url + "action", json.dumps(
                dict(command="gather_basket", token=token)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(gather_last, (first, second))), [200, 400])
        self.stop_server(self.process)
        self.start_server()
        views = [self.send("status", token) for token in (first, second)]
        self.assertTrue(all(view["resource_stock"] == 0 for view in views))
        self.move(first, "집")
        remote = next(row for row in self.send("status", first)["harvest_conditions"] if row["item"] == "곡식")
        self.assertEqual((remote["stock"], remote["capacity"]), (0, 6))
        self.assertGreater(remote["regrow_at"], int(time.time()))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=? WHERE place='곡식밭'", (int(time.time()) - 30,))
        remote = next(row for row in self.send("status", first)["harvest_conditions"] if row["item"] == "곡식")
        self.assertEqual(remote["stock"], 2)
        self.assertEqual(self.send("status", second)["resource_stock"], 2)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT stock FROM resource_stock WHERE place='곡식밭'").fetchone(), (0,))
        self.assertEqual(sum(view["player"]["bag"].get("곡식", 0) for view in views), 6)
        self.assertTrue(all(view["player"]["bag"]["나무 바구니"] == 1 for view in views))

    def test_mixed_harvest_tools_share_last_remote_stock(self):
        basket, pack = [self.send("join", name=name)["token"] for name in ("바구니 주민", "원정 주민")]
        site = "마른 가지터"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
            for token, gear, quality in ((basket, "나무 바구니", 80), (pack, "가죽 원정 가방", 85)):
                db.execute("UPDATE player SET bag=?,quality=? WHERE token=?",
                           (json.dumps({gear: 1}), json.dumps({gear: [quality]}), token))
        for token in (basket, pack):
            self.move(token, "서쪽 오솔길", "소나무 숲", "서쪽 바람막이", site)

        def gather(call):
            token, command = call
            request = Request(self.url + "action", json.dumps(dict(command=command, token=token)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        for remaining in (1, 3):
            with sqlite3.connect(self.db) as db:
                db.execute("INSERT OR REPLACE INTO resource_stock VALUES (?,?,?)",
                           (site, remaining, int(time.time()) + 75))
            before = sum(self.send("status", token)["player"]["bag"].get("나무", 0) for token in (basket, pack))
            with ThreadPoolExecutor(max_workers=2) as pool:
                results = list(pool.map(gather, ((basket, "gather_basket"), (pack, "gather_pack"))))
            self.assertIn(200, results)
            if remaining == 1:
                self.assertEqual(sorted(results), [200, 400])
            after = [self.send("status", token) for token in (basket, pack)]
            self.assertTrue(all(view["resource_stock"] == 0 for view in after))
            self.assertEqual(sum(view["player"]["bag"].get("나무", 0) for view in after) - before, remaining)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(sum(self.send("status", token)["player"]["bag"].get("나무", 0)
                             for token in (basket, pack)), 4)

    def test_woodworking_basket_station_and_commission(self):
        carpenter, buyer = [self.send("join", name=name)["token"] for name in ("목수 주민", "채집 주민")]
        self.assertEqual(self.send("status", "legacy")["player"]["woodwork_xp"], 0)
        self.move(buyer, "숲")
        self.send("gather", buyer)
        self.move(buyer, "물가", "장터")
        posted = self.send("post_order", buyer, item="나무 바구니", reward="나무",
                           quantity=1, minimum=80, minutes=30, request_id="wood-basket")
        number = posted["orders"][0]["id"]
        self.assertEqual(posted["order_recipes"]["나무 바구니"][0]["places"], ["목공 작업대"])
        self.move(carpenter, "숲")
        for _ in range(2):
            self.send("gather", carpenter)
        self.send("craft", carpenter, method="wood_basket", expected=400)
        self.move(carpenter, "집", "서쪽 오솔길", "목공 작업대")
        item = self.finish_craft(carpenter, "wood_basket")["player"]
        self.assertEqual((item["woodwork_xp"], item["pottery_xp"], item["sew_xp"]), (1, 0, 0))
        self.assertEqual(item["quality"]["나무 바구니"], [80])
        self.move(carpenter, "곡식밭", "모닥불", "장터")
        self.send("accept_order", carpenter, id=number)
        self.send("deliver_order", carpenter, id=number)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", buyer)["player"]["quality"]["나무 바구니"], [80])
        self.assertEqual(self.send("status", carpenter)["player"]["woodwork_xp"], 1)

    def test_pottery_yields_orderable_pot_after_restart(self):
        potter, buyer = [self.send("join", name=name)["token"] for name in ("도공 주민", "요리 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.assertEqual(self.send("status", "legacy")["player"]["pottery_xp"], 0)
        self.move(buyer, "곡식밭")
        self.send("gather", buyer)
        self.move(buyer, "집", "숲")
        self.send("gather", buyer)
        self.send("gather", buyer)
        self.move(buyer, "물가")
        self.send("gather", buyer)
        self.move(buyer, "장터", "모닥불")
        self.assertIn("토기 냄비", self.send("craft", buyer, method="pot_stew", expected=400)["error"])
        self.move(buyer, "장터")
        order = self.send("post_order", buyer, item="토기 냄비", reward="나무",
                          quantity=1, minimum=80, minutes=30, request_id="clay-pot")
        number = order["orders"][0]["id"]
        self.move(potter, "숲")
        self.send("gather", potter)
        self.move(potter, "물가", "장터")
        self.send("accept_order", potter, id=number)
        self.send("craft", potter, method="clay_pot", expected=400)
        self.move(potter, "물가", "북쪽 강둑", "진흙터")
        for _ in range(2):
            self.send("gather", potter)
        self.move(potter, "북쪽 강둑", "가마")
        started = self.send("craft", potter, method="clay_pot")
        self.assertEqual(started["craft_job"]["item"], "토기 냄비")
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", potter)["craft_job"]["item"], "토기 냄비")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (potter,))
        pot = self.send("collect_craft", potter)["player"]
        self.assertEqual((pot["pottery_xp"], pot["cook_xp"], pot["sew_xp"]), (1, 0, 0))
        self.assertEqual(pot["quality"]["토기 냄비"], [80])
        self.send("collect_craft", potter, expected=400)
        self.move(potter, "가죽집", "재봉 작업대", "장터")
        self.send("deliver_order", potter, id=number)
        view = self.send("status", buyer)
        self.assertEqual(view["player"]["quality"]["토기 냄비"], [80])
        self.assertEqual(view["order_recipes"]["토기 냄비"][0]["places"], ["가마"])
        self.assertEqual(view["order_recipes"]["토기 스튜"][0]["tools"], ["토기 냄비"])
        self.move(buyer, "모닥불")
        cooked = self.finish_craft(buyer, "pot_stew")["player"]
        self.assertEqual(cooked["quality"]["토기 스튜"], [90])
        self.assertEqual(cooked["quality"]["토기 냄비"], [80])
        self.assertEqual((cooked["cook_xp"], cooked["pottery_xp"]), (2, 0))
        self.assertEqual(self.send("eat", buyer, item="토기 스튜")["player"]["hunger"], 100)

    def test_western_pine_forest_collection_trade_and_return(self):
        gatherer, buyer = [self.send("join", name=name)["token"] for name in ("숲 주민", "장터 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        initial = self.send("status", gatherer)
        self.assertEqual(next(row["x"] for row in initial["map"] if row["name"] == "소나무 숲"), -2)
        self.send("move", gatherer, place="소나무 숲", expected=400)
        for token in (gatherer, buyer):
            self.move(token, "서쪽 오솔길", "소나무 숲")
        gathered = self.send("gather", gatherer)
        self.assertEqual(gathered["resource_stock"], 2)
        self.assertGreater(gathered["regrow_seconds"], 55)
        self.assertEqual(self.send("status", buyer)["resource_stock"], 2)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        self.stop_server(self.process)
        self.start_server()
        for token in (gatherer, buyer):
            self.assertEqual(self.send("status", token)["place"], "소나무 숲")
            self.send("gather", token, expected=400)
            self.move(token, "서쪽 오솔길", "집", "숲")
            self.send("gather", token)
            self.move(token, "물가", "장터")
        offered = self.send("offer", gatherer, item="송진", price="나무")
        offer = next(row["id"] for row in offered["offers"] if row["mine"])
        bought = self.send("buy", buyer, id=offer)
        self.assertEqual(bought["player"]["bag"]["송진"], 1)
        posted = self.send("post_order", buyer, item="갯벌화", reward="송진",
                           quantity=1, minimum=80, minutes=30, request_id="resin")
        self.assertEqual(posted["player"]["bag"]["송진"], 0)
        cancelled = self.send("cancel_order", buyer, id=posted["orders"][0]["id"])
        self.assertEqual(cancelled["player"]["bag"]["송진"], 1)

    def test_resin_waterproof_shoes_commission_and_tidal_effect(self):
        maker, buyer = [self.send("join", name=name)["token"] for name in ("방수 장인", "갯벌 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(maker, "서쪽 오솔길", "소나무 숲")
        self.send("gather", maker)
        self.move(maker, "서쪽 오솔길", "집", "숲")
        for _ in range(2):
            self.send("gather", maker)
        self.move(maker, "물가", "가죽집")
        for _ in range(2):
            self.send("gather", maker)
        self.move(maker, "재봉 작업대")
        self.assertIn("숙련", self.send("craft", maker, method="waterproof", expected=400)["error"])
        self.finish_craft(maker, "closed")
        self.finish_craft(maker, "draining")
        waterproof = self.finish_craft(maker, "waterproof")["player"]
        self.assertEqual(waterproof["bag"]["송진"], 0)
        self.assertEqual(waterproof["quality"]["갯벌화"], [90])
        self.assertEqual(waterproof["quality"]["방수 갯벌화"], [90])
        self.move(buyer, "숲")
        self.send("gather", buyer)
        self.move(buyer, "물가", "장터")
        posted = self.send("post_order", buyer, item="방수 갯벌화", reward="나무",
                           quantity=1, minimum=90, minutes=30, request_id="waterproof")
        number = posted["orders"][0]["id"]
        self.move(maker, "장터")
        self.send("accept_order", maker, id=number)
        self.send("deliver_order", maker, id=number)
        self.send("equip", buyer, item="방수 갯벌화")
        self.send("equip", maker, item="갯벌화")
        self.stop_server(self.process)
        self.start_server()
        for token, expected in ((maker, 99), (buyer, 100)):
            self.move(token, "모닥불", "갈대 둑")
            turned = self.send("move", token, place="갯벌")
            self.assertEqual(turned["player"]["warmth"], expected)
        self.assertEqual(self.send("status", buyer)["player"]["footwear_quality"], 90)

    def test_mountain_and_lowland_supply_one_commission(self):
        cook, trader = [self.send("join", name=name)["token"] for name in ("산길 요리사", "갯벌 상인")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(cook, "숲")
        for _ in range(2):
            self.send("gather", cook)
        self.move(cook, "물가", "가죽집", "산길 어귀", "능선", "밤나무 골짜기")
        self.send("gather", cook)
        self.move(cook, "능선", "산길 어귀", "가죽집", "재봉 작업대", "장터", "모닥불")
        failed = self.send("craft", cook, method="trail_shell", expected=400)
        self.assertIn("조개", failed["error"])
        self.assertEqual(self.send("status", cook)["player"]["bag"], {"나무": 2, "산밤": 1})
        self.move(trader, "숲", "물가")
        self.send("gather", trader)
        self.move(trader, "장터", "모닥불", "갈대 둑", "갯벌")
        self.send("gather", trader)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 125,))
        self.send("gather", trader, expected=400)
        self.move(trader, "갈대 둑", "모닥불", "장터")
        market = self.send("status", trader)
        method, = market["order_recipes"]["산밤 조개찜"]
        self.assertEqual((method["quality"], method["places"], method["seconds"]), (90, ["모닥불"], 6))
        self.assertEqual(method["materials"], {"산밤": 1, "조개": 1, "나무": 1})
        self.assertFalse(next(row for row in market["harvest_conditions"] if row["item"] == "조개")["open"])
        self.assertEqual([recipe["quality"] for recipe in market["order_recipes"]["갯벌화"]], [55, 90])
        offered = self.send("offer", trader, item="조개", price="나무")
        offer = next(row["id"] for row in offered["offers"] if row["mine"])
        order = self.send("post_order", trader, item="산밤 조개찜", reward="생선",
                          quantity=1, minimum=90, minutes=30, request_id="cross-region")
        number = order["orders"][0]["id"]
        self.move(cook, "장터")
        self.send("buy", cook, id=offer)
        self.send("accept_order", cook, id=number)
        self.move(cook, "모닥불")
        dish = self.finish_craft(cook, "trail_shell")["player"]
        self.assertEqual(dish["quality"]["산밤 조개찜"], [90])
        self.assertEqual(dish["cook_xp"], 2)
        self.assertTrue(all(dish["bag"][item] == 0 for item in ("나무", "산밤", "조개")))
        self.move(cook, "장터")
        paid = self.send("deliver_order", cook, id=number)
        self.assertEqual(paid["player"]["bag"]["생선"], 1)
        self.assertEqual(paid["orders"][0]["status"], "completed")
        self.stop_server(self.process)
        self.start_server()
        received = self.send("status", trader)["player"]
        self.assertEqual(received["quality"]["산밤 조개찜"], [90])
        self.assertEqual(self.send("eat", trader, item="산밤 조개찜")["player"]["hunger"], 100)

    def test_tidal_flat_to_quality_soup_commission(self):
        cook, buyer = [self.send("join", name=name)["token"] for name in ("조개 요리사", "장터 주문자")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(buyer, "숲")
        self.send("gather", buyer)
        self.move(buyer, "물가", "장터")
        order = self.send("post_order", buyer, item="조개탕", reward="나무",
                          quantity=1, minimum=80, minutes=30, request_id="shell-soup")
        number = order["orders"][0]["id"]
        self.move(cook, "숲")
        self.send("gather", cook)
        self.send("gather", cook)
        self.move(cook, "물가", "장터")
        accepted = self.send("accept_order", cook, id=number)["orders"][0]
        self.move(cook, "모닥불", "갈대 둑")
        now = int(time.time())
        trip = {"item": "조개탕", "station": "모닥불", "method_index": 1,
                "order_id": number, "assignment": accepted["assignment"]}
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 125,))
            db.execute("UPDATE commission SET deadline=? WHERE id=?", (now + 60, number))
            bag = json.loads(db.execute("SELECT bag FROM player WHERE token=?", (cook,)).fetchone()[0])
            bag["생선"] = 1
            db.execute("UPDATE player SET bag=?,hunger=1 WHERE token=?", (json.dumps(bag), cook))
        closed = self.send("status", cook, harvest_target="갯벌", recipe_trip=trip)["harvest_route"]
        self.assertIsNone(closed["route"])
        self.assertEqual(closed["route_reopens_at"], now + 115)
        self.assertEqual(closed["reopening"], {"tide": "썰물", "stock": 4})
        self.assertEqual(closed["reopening_route"]["route"], ["갯벌"])
        self.assertTrue(closed["reopening_misses_deadline"])
        self.assertEqual(closed["reopening_route"]["arrival"]["hunger"], 0)
        self.assertEqual(closed["reopening_route"]["recovery"], [{"command": "eat", "item": "생선"}])
        self.assertEqual(closed["reopening_route"]["shelter_detour"], ["모닥불"])
        manual = self.send("status", cook, harvest_target="갯벌")["harvest_route"]
        self.assertEqual(manual["reopening_route"]["recovery"], closed["reopening_route"]["recovery"])
        recovered = self.send("eat", cook, item="생선", harvest_target="갯벌", recipe_trip=trip)["harvest_route"]
        self.assertNotIn("recovery", recovered["reopening_route"])
        self.assertNotIn("shelter_detour", recovered["reopening_route"])
        self.send("move", cook, place="갯벌", expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 245,))
            db.execute("UPDATE commission SET deadline=? WHERE id=?", (now + 1800, number))
        open_guide = self.send("status", cook, harvest_target="갯벌", recipe_trip=trip)["harvest_route"]
        self.assertEqual(open_guide["stock"], closed["reopening"]["stock"])
        self.assertNotIn("reopening_misses_deadline", open_guide)
        self.move(cook, *open_guide["route"])
        arrival = self.send("status", cook)["player"]
        self.assertEqual(recovered["reopening_route"]["arrival"], {stat: arrival[stat] for stat in ("warmth", "hunger")})
        for _ in range(3):
            self.send("gather", cook)
        self.move(cook, "갈대 둑", "모닥불")
        self.send("craft", cook, method="shell_simmer", expected=400)
        first = self.finish_craft(cook, "shell_quick")["player"]
        self.assertEqual(first["quality"]["조개탕"], [55])
        self.assertEqual(first["cook_xp"], 1)
        self.assertEqual(first["bag"]["나무"], 1)
        self.assertEqual(first["bag"]["조개"], 2)
        self.move(cook, "장터")
        low = self.send("status", cook)["orders"][0]
        self.assertEqual((low["held_quantity"], low["eligible_quantity"]), (1, 0))
        self.assertIsNone(self.send("status", buyer)["orders"][0]["eligible_quantity"])
        self.send("deliver_order", cook, id=number, expected=400)
        self.move(cook, "모닥불")
        cooked = self.finish_craft(cook, "shell_simmer")["player"]
        self.assertEqual(cooked["quality"]["조개탕"], [55, 90])
        self.assertEqual(cooked["cook_xp"], 3)
        self.assertEqual(cooked["bag"]["나무"], 0)
        self.assertEqual(cooked["bag"]["조개"], 0)
        self.move(cook, "장터")
        done = self.send("deliver_order", cook, id=number)
        self.assertEqual(done["orders"][0]["status"], "completed")
        self.assertEqual(done["player"]["quality"]["조개탕"], [55])
        self.assertEqual(done["player"]["bag"]["나무"], 1)
        self.send("deliver_order", cook, id=number, expected=400)
        self.stop_server(self.process)
        self.start_server()
        customer = self.send("status", buyer)["player"]
        self.assertEqual(customer["quality"]["조개탕"], [90])
        fed = self.send("eat", buyer, item="조개탕")["player"]
        self.assertEqual(fed["hunger"], min(100, customer["hunger"] + 45))
        self.assertEqual(fed["bag"]["조개탕"], 0)

    def test_seasonal_grain_and_village_stew(self):
        cook, buyer = [self.send("join", name=name)["token"] for name in ("요리 주민", "구매 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(cook, "곡식밭")
        harvest = self.send("gather", cook)
        self.assertEqual(harvest["resource_stock"], 5)
        self.move(buyer, "곡식밭")
        self.assertEqual(self.send("status", buyer)["resource_stock"], 5)
        self.send("gather", buyer)
        self.move(buyer, "모닥불", "장터")
        order = self.send("post_order", buyer, item="마을 스튜", reward="곡식",
                          quantity=1, minimum=65, minutes=30, request_id="village-stew")
        number = order["orders"][0]["id"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1800,))
        closed = self.send("status", cook)
        self.assertEqual(closed["world"]["weather"], "첫서리")
        self.assertIsNone(closed["resource"])
        self.send("gather", cook, expected=400)
        self.move(cook, "집", "숲")
        self.send("gather", cook)
        self.move(cook, "물가")
        self.send("gather", cook)
        self.move(cook, "장터")
        self.send("accept_order", cook, id=number)
        self.move(cook, "모닥불")
        self.assertEqual(self.finish_craft(cook, "stew")["player"]["quality"]["마을 스튜"], [65])
        self.move(cook, "장터")
        paid = self.send("deliver_order", cook, id=number)
        self.assertEqual(paid["player"]["bag"]["곡식"], 1)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", buyer)["player"]["quality"]["마을 스튜"], [65])
        self.assertEqual(self.send("eat", buyer, item="마을 스튜")["player"]["hunger"], 100)

    def test_porridge_unlock_and_commission_without_fish(self):
        cook, buyer = [self.send("join", name=name)["token"] for name in ("곡식 요리사", "마을 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(buyer, "숲", "물가", "장터")
        self.move(cook, "곡식밭")
        for _ in range(2):
            self.send("gather", cook)
        self.move(cook, "집", "숲")
        for _ in range(4):
            self.send("gather", cook)
        self.move(cook, "모닥불")
        rejected = self.send("craft", cook, method="porridge", expected=400)
        self.assertIn("숙련도", rejected["error"])
        self.move(cook, "장터", "물가")
        for _ in range(3):
            self.send("gather", cook)
        self.move(cook, "장터", "모닥불")
        for _ in range(3):
            self.finish_craft(cook, "quick")
        self.move(buyer, "물가", "숲")
        self.send("gather", buyer)
        self.move(buyer, "물가", "장터")
        order = self.send("post_order", buyer, item="곡식죽", reward="나무",
                          quantity=1, minimum=85, minutes=30, request_id="porridge")
        number = order["orders"][0]["id"]
        cooked = self.finish_craft(cook, "porridge")["player"]
        self.assertEqual(cooked["cook_xp"], 5)
        self.assertEqual(cooked["bag"]["생선"], 0)
        self.assertEqual(cooked["bag"]["곡식"], 0)
        self.move(cook, "장터")
        accepted = self.send("accept_order", cook, id=number)["orders"][0]
        self.assertEqual((accepted["held_quantity"], accepted["eligible_quantity"]), (1, 1))
        listed = self.send("offer", cook, item="곡식죽", price="나무")
        self.assertEqual(listed["orders"][0]["eligible_quantity"], 0)
        self.assertEqual(listed["orders"][0]["held_quantity"], 0)
        self.send("deliver_order", cook, id=number, expected=400)
        returned = self.send("cancel", cook, id=next(row["id"] for row in listed["offers"] if row["mine"]))
        self.assertEqual(returned["orders"][0]["eligible_quantity"], 1)
        self.send("deliver_order", cook, id=number)
        customer = self.send("status", buyer)["player"]
        self.assertEqual(customer["quality"]["곡식죽"], [85])
        self.assertEqual(self.send("eat", buyer, item="곡식죽")["player"]["hunger"], 100)

    def test_shared_forecast_and_harvest_conditions(self):
        first, second = [self.send("join", name=name)["token"] for name in ("지도 주민", "조수 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 1925,))
        before = self.send("status", first)
        self.assertEqual(before["world"], self.send("status", second)["world"])
        self.assertEqual(before["world"]["next_weather"], "폭설")
        self.assertEqual(before["world"]["weather_changes_at"], now + 775)
        self.assertEqual(before["world"]["next_tide"], "밀물")
        self.assertEqual(before["world"]["tide_changes_at"], now + 115)
        harvest = {row["place"]: row["open"] for row in before["harvest_conditions"]}
        self.assertFalse(harvest["곡식밭"])
        self.assertTrue(harvest["밤나무 골짜기"])
        self.assertTrue(harvest["갯벌"])
        changes = {row["place"]: row["changes_at"] for row in before["harvest_conditions"]}
        self.assertEqual(changes["곡식밭"], now + 1675)
        self.assertEqual(changes["밤나무 골짜기"], now + 775)
        self.assertEqual(changes["진흙터"], now + 2575)
        self.assertEqual(changes["갯벌"], now + 115)
        self.assertIsNone(changes["숲"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2770,))
        after = self.send("status", second)
        self.assertEqual(after["world"]["weather"], "폭설")
        self.assertEqual(after["world"]["tide"], "밀물")
        self.assertEqual(after["world"]["next_weather"], "가을")
        harvest = {row["place"]: row["open"] for row in after["harvest_conditions"]}
        self.assertFalse(harvest["곡식밭"])
        self.assertFalse(harvest["밤나무 골짜기"])
        self.assertFalse(harvest["갯벌"])
        self.assertTrue(harvest["숲"])
        changes = {row["place"]: row["changes_at"] for row in after["harvest_conditions"]}
        self.assertEqual(changes["곡식밭"], now + 830)
        self.assertEqual(changes["갯벌"], now + 110)

    def test_order_history_cursor_keeps_active_orders_and_private_history(self):
        owner, maker, observer = [
            self.send("join", name=name)["token"] for name in ("구매 주민", "제작 주민", "제삼자")
        ]
        with sqlite3.connect(self.db) as db:
            for index in range(25):
                buyer, crafter = (owner, maker) if index % 2 else (maker, owner)
                db.execute("""
                    INSERT INTO commission(owner,maker,item,quantity,minimum,reward,deadline,status)
                    VALUES (?,?,'곡식죽',1,85,'나무',0,'completed')
                """, (buyer, crafter))
            db.execute("""
                INSERT INTO commission(owner,item,quantity,minimum,reward,deadline)
                VALUES (?,'마을 스튜',1,65,'나무',?)
            """, (observer, int(time.time()) + 60))
        first = self.send("status", owner)
        self.assertEqual([row["id"] for row in first["orders"]], list(range(26, 5, -1)))
        self.assertEqual(first["history_next"], 6)
        with sqlite3.connect(self.db) as db:
            db.execute("""
                INSERT INTO commission(owner,maker,item,quantity,minimum,reward,deadline,status)
                VALUES (?,?,'곡식죽',1,85,'나무',0,'completed')
            """, (owner, maker))
        for token in (owner, maker):
            older = self.send("status", token, history_before=first["history_next"])
            self.assertEqual([row["id"] for row in older["orders"]], [26, 5, 4, 3, 2, 1])
            self.assertEqual(older["history_before"], 6)
            self.assertIsNone(older["history_next"])
            self.assertEqual(self.send("status", token)["orders"][0]["id"], 27)
        self.assertEqual([row["id"] for row in self.send("status", observer)["orders"]], [26])
        self.send("status", owner, history_before=-1, expected=400)

    def test_shared_meal_contribution_and_claim_survive_restart(self):
        cook, guest = [self.send("join", name=name)["token"] for name in ("공동 요리사", "마을 손님")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.send("eat_meal", guest, expected=400)
        self.move(cook, "곡식밭")
        self.send("gather", cook)
        self.move(cook, "집", "숲")
        self.send("gather", cook)
        self.move(cook, "물가")
        self.send("gather", cook)
        self.move(cook, "장터", "모닥불")
        self.finish_craft(cook, "stew")
        self.move(guest, "곡식밭", "모닥불")
        self.send("eat_meal", guest, expected=400)
        donated = self.send("donate_meal", cook)
        self.assertEqual(donated["player"]["bag"]["마을 스튜"], 0)
        self.assertEqual(donated["community_meal"]["portions"], 2)
        self.assertEqual(donated["community_meal"]["prepared"], 2)
        self.assertEqual(donated["community_meal"]["diners"], 0)
        self.assertEqual(self.send("status", guest)["community_meal"]["portions"], 2)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET hunger=50 WHERE token=?", (guest,))
        def claim():
            request = Request(self.url + "action", json.dumps(
                dict(command="eat_meal", token=guest)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            pending = [pool.submit(claim) for _ in range(2)]
            self.assertEqual(sorted(job.result() for job in pending), [200, 400])
        self.stop_server(self.process)
        self.start_server()
        resumed = self.send("status", guest)
        self.assertEqual(resumed["player"]["hunger"], 80)
        self.assertTrue(resumed["community_meal"]["claimed"])
        self.assertEqual(resumed["community_meal"]["portions"], 1)
        self.assertEqual(resumed["community_meal"]["prepared"], 2)
        self.assertEqual(resumed["community_meal"]["diners"], 1)
        self.assertEqual(self.send("status", cook)["community_meal"]["diners"], 1)
        self.send("eat_meal", guest, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 900,))
        tomorrow = self.send("status", guest)["community_meal"]
        self.assertFalse(tomorrow["claimed"])
        self.assertEqual(tomorrow["portions"], 0)
        self.assertEqual((tomorrow["prepared"], tomorrow["diners"]), (0, 0))

    def test_pot_stew_and_village_stew_share_meal_capacity(self):
        cook, guest = [self.send("join", name=name)["token"] for name in ("가마 요리사", "식사 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
            db.execute("UPDATE player SET bag=?, quality=? WHERE token=?", (
                json.dumps({"토기 스튜": 4, "마을 스튜": 1}),
                json.dumps({"토기 스튜": [90] * 4, "마을 스튜": [65]}), cook,
            ))
        for token in (cook, guest):
            self.move(token, "곡식밭", "모닥불")
        self.send("donate_meal", cook, item=["토기 스튜"], expected=400)
        for expected in (3, 6, 9):
            view = self.send("donate_meal", cook, item="토기 스튜")
            self.assertEqual(view["community_meal"]["portions"], expected)
        self.send("donate_meal", cook)
        self.send("donate_meal", cook, item="토기 스튜", expected=400)
        status = self.send("status", cook)
        self.assertEqual(status["player"]["bag"]["토기 스튜"], 1)
        self.assertEqual(status["community_meal"]["portions"], 11)
        ate = self.send("eat_meal", guest)
        self.assertEqual((ate["community_meal"]["prepared"], ate["community_meal"]["diners"]), (11, 1))
        self.assertEqual(ate["community_meal"]["portions"], 10)

    def test_shared_firewood_last_piece_and_daily_reset(self):
        donor, first, second = [
            self.send("join", name=name)["token"] for name in ("땔감 주민", "산행 주민", "채집 주민")
        ]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        self.move(donor, "숲")
        self.send("gather", donor)
        self.move(donor, "모닥불")
        self.send("donate_firewood", donor, expected=400)
        self.assertIsNone(self.send("status", donor)["community_fire"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 1805,))
        for token in (first, second):
            self.move(token, "숲", "모닥불")
        self.assertEqual(self.send("donate_firewood", donor)["community_fire"]["wood"], 1)
        self.assertEqual(self.send("status", donor)["player"]["bag"]["나무"], 0)
        with sqlite3.connect(self.db) as db:
            db.executemany("UPDATE player SET warmth=40 WHERE token=?", [(first,), (second,)])
        def claim(token):
            request = Request(self.url + "action", json.dumps(
                dict(command="use_shared_fire", token=token)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(claim, (first, second))), [200, 400])
        self.stop_server(self.process)
        self.start_server()
        views = [self.send("status", token) for token in (first, second)]
        self.assertEqual(sorted(view["player"]["warmth"] for view in views), [40, 75])
        self.assertTrue(all(view["community_fire"]["wood"] == 0 for view in views))
        winner = (first, second)[next(i for i, view in enumerate(views) if view["community_fire"]["used"])]
        self.assertIn("이미", self.send("use_shared_fire", winner, expected=400)["error"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        tomorrow = self.send("status", winner)["community_fire"]
        self.assertFalse(tomorrow["used"])
        self.assertEqual(tomorrow["wood"], 0)

    def test_regional_firewood_migrates_village_stock_and_keeps_sites_independent(self):
        donor, walker = [self.send("join", name=name)["token"] for name in ("서쪽 주민", "대피 주민")]
        self.move(walker, "숲", "모닥불")
        self.move(donor, "숲")
        self.send("gather", donor)
        self.move(donor, "집", "서쪽 오솔길", "소나무 숲", "서쪽 바람막이")
        self.stop_server(self.process)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
            db.execute("CREATE TABLE village_firewood(day INTEGER PRIMARY KEY, wood INTEGER NOT NULL)")
            db.execute("CREATE TABLE firewood_use(day INTEGER, token TEXT, PRIMARY KEY(day,token))")
            db.execute("INSERT INTO village_firewood VALUES (3,2)")
            db.execute("INSERT INTO firewood_use VALUES (3,?)", (walker,))
        self.start_server()

        central = self.send("status", walker)["community_fire"]
        self.assertEqual((central["wood"], central["used"]), (2, True))
        self.assertEqual(self.send("status", donor)["community_fire"]["wood"], 0)
        self.assertEqual(self.send("donate_firewood", donor)["community_fire"]["wood"], 1)
        self.move(walker, "곡식밭", "목공 작업대", "서쪽 바람막이")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET warmth=0 WHERE token=?", (walker,))
        west = self.send("status", walker)
        self.assertFalse(west["community_fire"]["used"])
        self.assertEqual(west["survival_hint"]["command"], "use_shared_fire")
        warmed = self.send("use_shared_fire", walker)
        self.assertEqual(warmed["player"]["warmth"], 35)
        self.assertEqual(warmed["community_fire"]["wood"], 0)
        self.send("use_shared_fire", walker, expected=400)
        self.stop_server(self.process)
        self.start_server()
        self.assertTrue(self.send("status", walker)["community_fire"]["used"])
        self.move(walker, "목공 작업대", "곡식밭", "모닥불")
        self.assertEqual(self.send("status", walker)["community_fire"], central)

    def test_trade_receipt_once_with_both_qualities_and_private_parties(self):
        seller, buyer, observer = [
            self.send("join", name=name)["token"] for name in ("판매 주민", "구매 주민", "다른 주민")
        ]
        for token in (seller, buyer, observer):
            self.move(token, "숲", "물가", "장터")
        with sqlite3.connect(self.db) as db:
            db.executemany("UPDATE player SET bag=?,quality=? WHERE token=?", [
                (json.dumps({"갯벌화": 1}), json.dumps({"갯벌화": [90]}), seller),
                (json.dumps({"곡식죽": 1}), json.dumps({"곡식죽": [85]}), buyer),
            ])
        posted = self.send("offer", seller, item="갯벌화", price="곡식죽")
        offer_id = next(row["id"] for row in posted["offers"] if row["mine"])

        def buy():
            request = Request(self.url + "action", json.dumps(
                dict(command="buy", token=buyer, id=offer_id)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            attempts = [pool.submit(buy) for _ in range(2)]
            self.assertEqual(sorted(attempt.result() for attempt in attempts), [200, 400])
        self.stop_server(self.process)
        self.start_server()
        for token, other, sold in ((seller, "구매 주민", True), (buyer, "판매 주민", False)):
            view = self.send("status", token)
            receipt, = view["trade_receipts"]
            self.assertEqual((receipt["other"], receipt["sold"]), (other, sold))
            self.assertEqual((receipt["item_quality"], receipt["price_quality"]), (90, 85))
            self.assertGreater(receipt["completed_at"], 0)
        self.assertEqual(self.send("status", observer)["trade_receipts"], [])

    def test_compact_map_status_keeps_complete_payload(self):
        token = self.send("join", name="응답 확인 주민")["token"]
        request = Request(self.url + "action", json.dumps(dict(command="status", token=token)).encode())
        with urlopen(request, timeout=5) as response:
            raw = response.read()
            self.assertEqual(int(response.headers["Content-Length"]), len(raw))
        view = json.loads(raw)
        self.assertEqual(view["player"]["name"], "응답 확인 주민")
        self.assertEqual(view["place"], "집")
        self.assertTrue(any(row["place"] == "진흙터" for row in view["harvest_conditions"]))
        self.assertLess(len(raw), len(json.dumps(view, ensure_ascii=False).encode()))

    def test_warehouse_deposits_are_shared_and_persistent(self):
        first, second = [self.send("join", name=name)["token"] for name in ("기여 주민", "창고 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(first, "숲")
        for _ in range(2):
            self.send("gather", first)
        self.send("warehouse_deposit", first, item="나무", quantity=1, expected=400)
        self.move(first, "물가", "장터", "공동 창고")
        self.move(second, "숲", "물가", "장터", "공동 창고")
        self.send("warehouse_deposit", first, item="나무", quantity=True, expected=400)
        self.send("warehouse_deposit", first, item="나무", quantity=3, expected=400)
        self.send("warehouse_deposit", first, item="토기 스튜", quantity=1, expected=400)
        def deposit():
            return self.send("warehouse_deposit", first, item="나무", quantity=2, request_id="deposit-first")

        with ThreadPoolExecutor(max_workers=2) as pool:
            attempts = [pool.submit(deposit) for _ in range(2)]
            for attempt in attempts:
                self.assertEqual(attempt.result()["player"]["bag"]["나무"], 0)
        stored = self.send("status", first)
        self.assertEqual(stored["warehouse"]["stock"]["나무"], 2)
        self.assertEqual(self.send("status", second)["warehouse"]["stock"]["나무"], 2)
        self.stop_server(self.process)
        self.start_server()
        replay = self.send("warehouse_deposit", first, item="나무", quantity=2, request_id="deposit-first")
        self.assertEqual(replay["warehouse"]["stock"]["나무"], 2)
        self.send("warehouse_deposit", first, item="나무", quantity=1, request_id="deposit-first", expected=400)
        with sqlite3.connect(self.db) as db:
            rows = db.execute("SELECT resident,item,change FROM warehouse_entry").fetchall()
        self.assertEqual(rows, [(first, "나무", 2)])

    def test_warehouse_roles_and_competing_withdrawals(self):
        manager, first, second = [
            self.send("join", name=name)["token"] for name in ("관리 주민", "담당 주민", "교대 주민")
        ]
        self.move(manager, "숲")
        self.send("gather", manager)
        self.move(manager, "물가", "장터", "공동 창고")
        for token in (first, second):
            self.move(token, "숲", "물가", "장터", "공동 창고")

        def public_id(token):
            return self.send("status", token)["warehouse"]["resident_id"]

        manager_id, first_id, second_id = map(public_id, (manager, first, second))
        self.assertNotEqual(manager_id, manager)
        self.send("warehouse_permission", first, resident_id=first_id, enabled=True, expected=400)
        self.send("warehouse_withdraw", first, item="나무", quantity=1, expected=400)
        result = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("server.py")), "--warehouse-manager", manager_id],
            env={**os.environ, "FROST_DB": str(self.db)}, capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.send("warehouse_permission", manager, resident_id=manager_id, enabled=False, expected=400)
        for target in (first_id, second_id):
            self.send("warehouse_permission", manager, resident_id=target, enabled=True)
        self.send("warehouse_deposit", manager, item="나무", quantity=1)

        def withdraw(token, request_id=None):
            request = Request(self.url + "action", json.dumps(
                dict(command="warehouse_withdraw", token=token, item="나무", quantity=1, request_id=request_id)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            self.assertEqual(sorted(pool.map(withdraw, (first, second))), [200, 400])
        views = [self.send("status", who) for who in (first, second)]
        self.assertEqual(sum(view["player"]["bag"].get("나무", 0) for view in views), 1)
        self.assertTrue(all(view["warehouse"]["stock"]["나무"] == 0 for view in views))
        self.move(manager, "장터", "물가", "숲")
        self.send("gather", manager)
        self.move(manager, "물가", "장터", "공동 창고")
        self.send("warehouse_deposit", manager, item="나무", quantity=1)
        with ThreadPoolExecutor(max_workers=2) as pool:
            revoked = pool.submit(self.send, "warehouse_permission", manager,
                                  resident_id=first_id, enabled=False)
            competing = pool.submit(withdraw, first, "before-revocation")
            self.assertEqual(revoked.result()["warehouse"]["role"], "manager")
            just_withdrew = competing.result() == 200
        self.send("warehouse_permission", manager, resident_id=first_id, enabled=False)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(public_id(first), first_id)
        self.assertEqual(self.send("status", first)["warehouse"]["role"], "resident")
        self.assertEqual(self.send("status", second)["warehouse"]["role"], "keeper")
        audit = self.send("status", manager)["warehouse"]
        self.assertEqual(audit["role"], "manager")
        self.assertEqual(audit["stock"]["나무"], 0 if just_withdrew else 1)
        self.assertEqual([(row["resident_id"], row["enabled"]) for row in audit["permissions"]],
                         [(first_id, False), (second_id, True), (first_id, True)])
        self.assertEqual(withdraw(first), 400)
        self.assertEqual(withdraw(first, "before-revocation"), 200 if just_withdrew else 400)
        personal = self.send("status", first)["warehouse"]
        self.assertEqual(personal["permissions"], [])
        changes = [1, -1, 1] + ([-1] if just_withdrew else [])
        self.assertEqual([row["change"] for row in personal["transfers"]], changes[::-1])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT change FROM warehouse_entry ORDER BY id").fetchall(),
                             [(change,) for change in changes])

    def test_board_posts_close_expire_and_survive_restart(self):
        author, reader = [self.send("join", name=name)["token"] for name in ("게시 주민", "교역 주민")]
        post = dict(category="교역", title="송진 교역", body="<b>송진</b> 두 개를 교환합니다.", minutes=30)
        self.send("board_post", author, **post, expected=400)
        for token in (author, reader):
            self.move(token, "숲", "물가", "장터")
        sent = self.send("board_post", author, **post)
        notice, = sent["board"]
        self.assertTrue(notice["mine"])
        self.send("board_post", author, **post, expected=400)
        self.send("board_close", reader, id=notice["id"], expected=400)
        self.stop_server(self.process)
        self.start_server()
        viewed, = self.send("status", reader)["board"]
        self.assertFalse(viewed["mine"])
        self.assertEqual(viewed["body"], post["body"])
        self.assertEqual(self.send("board_close", author, id=notice["id"])["board"], [])
        self.send("board_post", author, **post)
        self.send("board_post", author, **dict(post, category="공동 작업"))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE board_notice SET expires_at=0 WHERE category='교역'")
        current, = self.send("status", reader)["board"]
        self.assertEqual(current["category"], "공동 작업")
        self.assertEqual(len(self.send("board_post", author, **post)["board"]), 2)

    def test_board_order_link_follows_order_lifecycle(self):
        owner, maker = [self.send("join", name=name)["token"] for name in ("주문 주민", "제작 주민")]
        self.move(owner, "숲")
        for _ in range(2):
            self.send("gather", owner)
        self.move(owner, "물가", "장터")
        self.move(maker, "숲", "물가", "장터")
        details = dict(item="산밤 보존식", reward="나무", quantity=1, minimum=80, minutes=30)
        order = self.send("post_order", owner, **details, request_id="first-linked")["orders"][0]["id"]
        post = dict(category="교역", title="원정 음식 모집", body="산밤 보존식을 주문합니다.", minutes=60)
        self.send("board_post", maker, **post, order_id=order, expected=400)
        self.send("board_post", owner, **dict(post, category="공동 작업"), order_id=order, expected=400)
        notice, = self.send("board_post", owner, **post, order_id=order)["board"]
        self.assertEqual(notice["order"]["status"], "open")
        accepted = self.send("accept_order", maker, id=order)
        self.assertEqual(accepted["board"][0]["order"]["status"], "accepted")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=?,quality=? WHERE token=?", (
                json.dumps({"산밤 보존식": 1}), json.dumps({"산밤 보존식": [80]}), maker))
        done = self.send("deliver_order", maker, id=order)
        self.assertEqual(done["board"][0]["order"]["status"], "completed")
        self.send("board_close", owner, id=notice["id"])
        self.send("board_post", owner, **post, order_id=order, expected=400)
        second = self.send("post_order", owner, **details, request_id="second-linked")["orders"][0]["id"]
        self.send("board_post", owner, **post, order_id=second)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE commission SET deadline=0 WHERE id=?", (second,))
        expired = self.send("status", maker)["board"][0]["order"]
        self.assertEqual((expired["id"], expired["status"]), (second, "expired"))

    def test_board_job_final_slot_withdrawal_and_restart(self):
        owner, first, second = [self.send("join", name=name)["token"]
                                for name in ("작업 주민", "지원 주민", "협동 주민")]
        for token in (owner, first, second):
            self.move(token, "숲", "물가", "장터")
        post = dict(category="공동 작업", title="강둑 채집", body="점토를 함께 준비합니다.", minutes=30)
        self.send("board_post", owner, **post, slots=0, expected=400)
        notice, = self.send("board_post", owner, **post, slots=1)["board"]
        number = notice["id"]
        self.send("board_join", owner, id=number, expected=400)

        def join(token):
            request = Request(self.url + "action", json.dumps(
                dict(command="board_join", token=token, id=number)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(join, (first, second)))
        self.assertEqual(sorted(results), [200, 400])
        winner, loser = (first, second) if results[0] == 200 else (second, first)
        self.send("board_join", winner, id=number)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", winner)["board"][0]["participation"],
                         {"slots": 1, "count": 1, "joined": True})
        self.send("board_leave", winner, id=number)
        self.assertEqual(self.send("board_join", loser, id=number)["board"][0]["participation"]["count"], 1)
        self.send("board_close", owner, id=number)
        self.send("board_leave", loser, id=number, expected=400)
        self.assertEqual(self.send("status", loser)["board"], [])

    def test_board_hiding_and_reports_are_private_and_persistent(self):
        author, reporter, observer = [self.send("join", name=name)["token"]
                                      for name in ("작성 주민", "신고 주민", "다른 주민")]
        for token in (author, reporter, observer):
            self.move(token, "숲", "물가", "장터")
        notice, = self.send("board_post", author, category="교역", title="교역 공지",
                            body="개발 시험 게시글입니다.", minutes=30)["board"]
        number = notice["id"]
        self.send("board_report", author, id=number, reason="도배", expected=400)
        self.send("board_report", reporter, id=number, reason="없는 분류", expected=400)
        for _ in range(2):
            view = self.send("board_report", reporter, id=number, reason="도배")
            self.assertTrue(view["board"][0]["reported"])
        hidden = self.send("board_hide", reporter, id=number)
        self.assertEqual(hidden["board"], [])
        self.assertEqual(hidden["hidden_board"], [{"id": number, "title": "교역 공지"}])
        self.assertFalse(self.send("status", observer)["board"][0]["reported"])
        self.assertFalse(self.send("status", author)["board"][0]["reported"])
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", reporter)["board"], [])
        visible = self.send("board_unhide", reporter, id=number)
        self.assertTrue(visible["board"][0]["reported"])
        self.assertEqual(visible["hidden_board"], [])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT reason FROM board_report").fetchall(), [("도배",)])

    def test_board_review_is_host_only_and_preserves_decisions(self):
        owner, first, second = [self.send("join", name=name)["token"]
                                for name in ("작성 주민", "검토 요청 주민", "다른 주민")]
        for token in (owner, first, second):
            self.move(token, "숲", "물가", "장터")

        def host(*args):
            return subprocess.run(
                [sys.executable, str(Path(__file__).with_name("server.py")), *args],
                env={**os.environ, "FROST_DB": str(self.db)}, capture_output=True, text=True, timeout=5,
            )

        notice, = self.send("board_post", owner, category="교역", title="보존식 교환",
                            body="교환 게시 시험입니다.", minutes=30)["board"]
        number = notice["id"]
        self.send("board_report", first, id=number, reason="도배")
        self.send("board_review", first, id=number, decision="remove", expected=400)
        queue = json.loads(host("--board-reports").stdout)
        self.assertEqual([(row["id"], row["reasons"]) for row in queue], [(number, {"도배": 1})])
        self.assertEqual(host("--board-review", str(number), "dismiss").returncode, 0)
        self.assertEqual(json.loads(host("--board-reports").stdout), [])
        self.assertEqual(self.send("status", second)["board"][0]["id"], number)
        self.send("board_report", second, id=number, reason="괴롭힘")
        self.assertEqual(host("--board-review", str(number), "remove").returncode, 0)
        self.assertEqual(host("--board-review", str(number), "remove").returncode, 1)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", owner)["board"], [])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("""
                SELECT decision,report_count FROM board_review ORDER BY id
            """).fetchall(), [("dismiss", 1), ("remove", 1)])

    def test_board_shelter_goal_completion_and_expiry_refund(self):
        owner, guest = [self.send("join", name=name)["token"] for name in ("쉼터 담당", "산길 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 905,))
        for token in (owner, guest):
            self.move(token, "숲")
            for _ in range(3):
                self.send("gather", token)
            self.move(token, "물가", "장터")
        post = dict(category="공동 작업", title="쉼터 정비", body="장작을 준비합니다.",
                    minutes=30, goal="산속 쉼터 땔감")
        number = self.send("board_post", owner, **post)["board"][0]["id"]
        self.send("board_pledge", guest, id=number, expected=400)
        self.send("board_join", guest, id=number)
        self.send("board_pledge", owner, id=number)
        self.send("board_pledge", guest, id=number)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE board_notice SET expires_at=0 WHERE id=?", (number,))
        self.assertEqual(self.send("status", owner)["player"]["bag"]["나무"], 3)
        guest_view = self.send("status", guest)
        self.assertEqual(guest_view["player"]["bag"]["나무"], 3)
        self.assertEqual([(row["result"], row["contributed"]) for row in guest_view["board_goal_history"]],
                         [("refunded", 1)])
        self.assertEqual(self.send("status", "legacy")["board_goal_history"], [])
        number = self.send("board_post", owner, **post)["board"][0]["id"]
        self.send("board_join", guest, id=number)
        self.send("board_pledge", owner, id=number)
        self.send("board_pledge", owner, id=number)
        self.send("board_pledge", guest, id=number)

        def last_pledge():
            request = Request(self.url + "action", json.dumps(
                dict(command="board_pledge", token=guest, id=number)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            attempts = [pool.submit(last_pledge) for _ in range(2)]
            self.assertEqual(sorted(attempt.result() for attempt in attempts), [200, 400])
        completed = self.send("status", guest)
        self.assertEqual([(row["result"], row["contributed"]) for row in completed["board_goal_history"]],
                         [("completed", 2), ("refunded", 1)])
        self.assertEqual(completed["player"]["bag"]["나무"], 1)
        self.assertEqual(completed["board"][0]["goal"],
                         {"name": "산속 쉼터 땔감", "target": 4, "progress": 4, "mine": 2,
                          "completed": True, "reserve_full": False})
        self.send("board_close", owner, id=number)
        self.move(guest, "재봉 작업대", "가죽집", "산길 어귀", "능선", "산속 쉼터")
        self.stop_server(self.process)
        self.start_server()
        cold = self.send("status", guest)
        self.assertEqual(cold["shelter_wood"], 4)
        warm = self.send("use_shelter_reserve", guest)
        self.assertEqual(warm["shelter_wood"], 3)
        self.assertGreater(warm["player"]["warmth"], cold["player"]["warmth"])
        self.assertEqual(warm["player"]["bag"]["나무"], 1)
        self.assertTrue(warm["shelter_wood_used"])
        self.move(guest, "능선", "산속 쉼터")
        self.assertIn("이미", self.send("use_shelter_reserve", guest, expected=400)["error"])

    def test_board_goal_withdrawal_close_and_review_settle_once(self):
        owner, guest = [self.send("join", name=name)["token"] for name in ("작업 주인", "함께할 주민")]
        for token in (owner, guest):
            self.move(token, "숲", "물가", "장터")
        with sqlite3.connect(self.db) as db:
            db.executemany("UPDATE player SET bag=? WHERE token=?",
                           [(json.dumps({"나무": 4}), token) for token in (owner, guest)])
        post = dict(category="공동 작업", title="반환 검증", body="쉼터 땔감", minutes=30, goal="산속 쉼터 땔감")
        number = self.send("board_post", owner, **post)["board"][0]["id"]
        self.send("board_join", guest, id=number)
        self.send("board_pledge", guest, id=number)
        for _ in range(2):
            left = self.send("board_leave", guest, id=number)
            self.assertEqual(left["player"]["bag"]["나무"], 4)
            self.assertEqual(left["board"][0]["goal"]["progress"], 0)
        self.send("board_pledge", owner, id=number)
        self.send("board_report", guest, id=number, reason="도배")
        result = subprocess.run(
            [sys.executable, str(Path(__file__).with_name("server.py")), "--board-review", str(number), "remove"],
            env={**os.environ, "FROST_DB": str(self.db)}, capture_output=True, text=True, timeout=5,
        )
        self.assertEqual(result.returncode, 0, result.stderr)
        self.assertEqual(self.send("status", owner)["player"]["bag"]["나무"], 4)

        number = self.send("board_post", owner, **post)["board"][0]["id"]
        for _ in range(3):
            self.send("board_pledge", owner, id=number)

        def final_pledge():
            request = Request(self.url + "action", json.dumps(
                dict(command="board_pledge", token=owner, id=number)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            closing = pool.submit(self.send, "board_close", owner, id=number)
            final = pool.submit(final_pledge)
            self.assertEqual(closing.result()["board"], [])
            completed = final.result() == 200
        with sqlite3.connect(self.db) as db:
            settlement, = db.execute("SELECT goal_settled FROM board_notice WHERE id=?", (number,)).fetchone()
            stock, = db.execute("SELECT coalesce(sum(wood),0) FROM shelter_reserve").fetchone()
        self.assertEqual((settlement, stock), ("completed", 4) if completed else ("refunded", 0))
        self.assertEqual(self.send("status", owner)["player"]["bag"]["나무"] + stock, 4)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=? WHERE token=?", (json.dumps({"나무": 4}), owner))
            db.execute("INSERT OR REPLACE INTO shelter_reserve(id,wood) VALUES (1,12)")
        number = self.send("board_post", owner, **post)["board"][0]["id"]
        for _ in range(3):
            view = self.send("board_pledge", owner, id=number)
        self.assertTrue(view["board"][0]["goal"]["reserve_full"])
        self.assertIn("자리", self.send("board_pledge", owner, id=number, expected=400)["error"])
        self.assertEqual(self.send("status", owner)["player"]["bag"]["나무"], 1)
        self.assertEqual(self.send("board_close", owner, id=number)["player"]["bag"]["나무"], 4)

    def test_shelter_wood_last_unit_and_daily_use(self):
        first, second = [self.send("join", name=name)["token"] for name in ("산행 주민", "쉼터 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 905,))
            db.execute("INSERT INTO shelter_reserve(id,wood) VALUES (1,1)")
        for token in (first, second):
            self.move(token, "숲", "물가", "가죽집", "산길 어귀", "능선", "산속 쉼터")

        def use_wood(token):
            request = Request(self.url + "action", json.dumps(
                dict(command="use_shelter_reserve", token=token)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(use_wood, (first, second)))
        self.assertEqual(sorted(results), [200, 400])
        winner = first if results[0] == 200 else second
        self.stop_server(self.process)
        self.start_server()
        view = self.send("status", winner)
        self.assertEqual(view["shelter_wood"], 0)
        self.assertTrue(view["shelter_wood_used"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        self.assertFalse(self.send("status", winner)["shelter_wood_used"])

    def test_western_windbreak_links_pines_to_woodworking_during_snow(self):
        token = self.send("join", name="서쪽 목공 주민")["token"]
        self.send("move", token, place="서쪽 바람막이", expected=400)
        self.move(token, "숲")
        for _ in range(3):
            self.send("gather", token)
        self.move(token, "집", "서쪽 오솔길", "소나무 숲")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
            db.execute("UPDATE player SET warmth=0 WHERE token=?", (token,))
        view = self.send("status", token)
        self.assertEqual(view["survival_hint"]["route"], ["서쪽 바람막이"])
        self.assertEqual(view["shelter_cost"], {"hunger": 2, "warmth": 9})
        self.assertIsNone(view["resource"])
        self.send("gather", token, expected=400)
        reached = self.send("move", token, place="서쪽 바람막이")
        self.assertEqual(reached["survival_hint"]["command"], "warm_up")
        self.assertTrue(reached["shelter"])
        self.assertTrue(next(row["shelter"] for row in reached["map"] if row["name"] == "서쪽 바람막이"))
        warmed = self.send("warm_up", token)
        self.assertEqual(warmed["player"]["warmth"], 40)
        self.assertEqual(warmed["player"]["bag"]["나무"], 2)
        self.move(token, "목공 작업대")
        self.assertEqual(self.send("craft", token, method="wood_basket")["craft_job"]["item"], "나무 바구니")

    def test_western_firewood_opens_in_frost_and_regrows_for_both_residents(self):
        first, second = [self.send("join", name=name)["token"] for name in ("채집 주민", "대피 주민")]
        site = "마른 가지터"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=?,quality=? WHERE token=?",
                       (json.dumps({"나무 바구니": 1}), json.dumps({"나무 바구니": [80]}), first))
        self.move(first, "숲")
        self.send("gather_basket", first, expected=400)
        self.move(first, "집")
        for token in (first, second):
            self.move(token, "서쪽 오솔길", "소나무 숲", "서쪽 바람막이", site)
        self.send("gather", first, expected=400)
        closed = self.send("status", first)
        forecast = next(row for row in closed["harvest_conditions"] if row["place"] == site)
        self.assertFalse(forecast["open"])
        self.assertEqual(forecast["changes_at"], closed["world"]["weather_changes_at"] + 900)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
            db.execute("UPDATE player SET warmth=0 WHERE token=?", (first,))
        opened = self.send("status", first)
        self.assertEqual(opened["survival_hint"]["command"], "gather")
        self.assertEqual(opened["resource_stock"], 3)
        self.assertEqual(opened["basket_capacity"], 2)
        self.assertEqual(self.send("status", second)["basket_capacity"], 0)
        self.send("gather_basket", second, expected=400)
        gathered = self.send("gather_basket", first)
        self.assertEqual(gathered["resource_stock"], 1)
        self.assertEqual(gathered["player"]["bag"]["나무"], 2)
        self.assertGreaterEqual(gathered["regrow_seconds"], 73)
        self.assertEqual(gathered["survival_hint"]["route"], ["서쪽 바람막이"])
        self.send("gather", second)
        self.send("gather", first, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (int(time.time()), site))
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", second)["resource_stock"], 1)
        recovered = self.send("gather_basket", first)
        self.assertEqual(recovered["player"]["bag"]["나무"], 3)
        self.assertEqual(recovered["resource_stock"], 0)

    def test_two_residents_turn_western_firewood_into_relief_and_market_work(self):
        owner, maker = [self.send("join", name=name)["token"] for name in ("주문 주민", "목공 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        self.move(owner, "숲", "물가")
        self.send("gather", owner)
        self.move(owner, "장터")
        order, = self.send("post_order", owner, item="나무 바구니", reward="생선", quantity=1,
                           minimum=80, minutes=10, request_id="west-basket")["orders"]
        self.move(maker, "서쪽 오솔길", "소나무 숲", "서쪽 바람막이", "마른 가지터")
        for _ in range(3):
            self.send("gather", maker)
        self.move(maker, "서쪽 바람막이")
        self.send("donate_firewood", maker)
        self.move(owner, "모닥불", "곡식밭", "목공 작업대", "서쪽 바람막이")
        cooled = self.send("status", owner)["player"]["warmth"]
        self.assertEqual(self.send("use_shared_fire", owner)["player"]["warmth"], min(100, cooled + 35))
        self.move(maker, "목공 작업대")
        started = self.send("craft", maker, method="wood_basket")["craft_job"]
        time.sleep(started["remaining_ms"] / 1000 + 0.05)
        self.send("collect_craft", maker, job_id=started["job_id"], confirm_replay=True)
        self.move(maker, "곡식밭", "모닥불", "장터")
        accepted, = self.send("accept_order", maker, id=order["id"])["orders"]
        settled = self.send("deliver_order", maker, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(settled["player"]["bag"]["생선"], 1)
        self.stop_server(self.process)
        self.start_server()
        received = self.send("status", owner)
        self.assertEqual(received["player"]["quality"]["나무 바구니"], [80])
        self.assertEqual(self.send("status", maker)["craft_receipts"][0]["status"], "collected")

    def test_expedition_pack_quality_order_enables_remote_fuel_gathering(self):
        buyer, maker = [self.send("join", name=name)["token"] for name in ("원정 주민", "가방 장인")]
        self.move(buyer, "숲")
        self.send("gather", buyer)
        self.move(buyer, "물가", "장터")
        order, = self.send("post_order", buyer, item="가죽 원정 가방", minimum=85, reward="나무",
                           quantity=1, minutes=10, request_id="pack")["orders"]
        self.move(maker, "숲", "물가", "장터")
        accepted, = self.send("accept_order", maker, id=order["id"])["orders"]
        self.move(maker, "재봉 작업대")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=? WHERE token=?", (json.dumps({"가죽": 2, "송진": 1}), maker))
        self.send("craft", maker, method="expedition_pack", expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET sew_xp=2 WHERE token=?", (maker,))
        made = self.finish_craft(maker, "expedition_pack")
        self.assertEqual(made["player"]["quality"]["가죽 원정 가방"], [85])
        self.move(maker, "장터")
        self.send("deliver_order", maker, id=order["id"], assignment=accepted["assignment"])
        self.move(buyer, "물가", "숲")
        self.send("gather_pack", buyer, expected=400)
        self.move(buyer, "집", "서쪽 오솔길", "소나무 숲", "서쪽 바람막이", "마른 가지터")
        self.send("gather_pack", buyer, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        self.assertEqual(self.send("status", buyer)["expedition_capacity"], 3)
        gathered = self.send("gather_pack", buyer)
        self.assertEqual((gathered["player"]["bag"]["나무"], gathered["resource_stock"]), (3, 0))
        self.assertEqual(gathered["player"]["quality"]["가죽 원정 가방"], [85])

    def test_western_pass_blocks_entry_but_preserves_snow_escape(self):
        scout, traveler = [self.send("join", name=name)["token"] for name in ("고개 정찰 주민", "서쪽 주민")]
        for token in (scout, traveler):
            self.move(token, "서쪽 오솔길", "소나무 숲", "서쪽 돌길")
        self.move(scout, "바람 고개")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        edge = self.send("status", traveler)
        self.assertNotIn("바람 고개", edge["destinations"])
        self.send("move", traveler, place="바람 고개", expected=400)
        cold = self.send("status", scout)
        route = cold["shelter_route"]
        self.assertIn("서쪽 돌길", cold["destinations"])
        self.assertEqual(route, ["돌굴 쉼터"])
        self.move(scout, *route)
        shelter = self.send("status", scout)
        self.assertTrue(shelter["shelter"])
        self.assertEqual(cold["player"]["warmth"] - shelter["player"]["warmth"], cold["shelter_cost"]["warmth"])

    def test_western_expedition_previews_closure_and_actual_snow_route(self):
        scout = self.send("join", name="고개 예보 주민")["token"]
        self.assertIsNone(self.send("status", scout)["western_expedition"])
        self.move(scout, "서쪽 오솔길", "소나무 숲", "서쪽 돌길")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        before = self.send("status", scout)
        forecast = before["western_expedition"]
        self.assertTrue(forecast["pass_open"])
        self.assertEqual(forecast["route"], ["바람 고개", "돌굴 쉼터"])
        self.assertEqual(forecast["changes_at"], before["world"]["weather_changes_at"])
        self.assertNotIn("바람 고개", forecast["snow_route"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        after = self.send("status", scout)
        actual = after["western_expedition"]
        self.assertFalse(actual["pass_open"])
        self.assertEqual(actual["route"], forecast["snow_route"])
        self.assertEqual(actual["changes_at"], after["world"]["weather_changes_at"])
        self.move(scout, *actual["route"])
        cave = self.send("status", scout)
        self.assertEqual(cave["western_expedition"]["destination"], "서쪽 바람막이")
        self.assertEqual(cave["player"]["warmth"], actual["arrival"]["warmth"])

    def test_cave_retreat_avoids_closed_pass_and_uses_shelter(self):
        scout = self.send("join", name="돌굴 원정 주민")["token"]
        self.move(scout, "숲")
        self.send("gather", scout)
        self.move(scout, "집", "서쪽 오솔길", "소나무 숲", "서쪽 돌길", "바람 고개", "돌굴 쉼터")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
            db.execute("UPDATE player SET warmth=0 WHERE token=?", (scout,))
        sheltered = self.send("status", scout)
        self.assertTrue(sheltered["shelter"])
        self.assertNotIn("바람 고개", sheltered["destinations"])
        warmed = self.send("warm_up", scout)
        self.assertEqual(warmed["player"]["warmth"], 40)
        return_path = next(row for row in warmed["market_routes"] if row["place"] == "장터")["route"]
        self.assertEqual(return_path[:3], ["바위 내리막", "골짜기 샛길", "마른 가지터"])
        self.assertNotIn("바람 고개", return_path)
        self.move(scout, *return_path)
        self.assertEqual(self.send("status", scout)["place"], "장터")

    def test_western_flint_regrows_and_trades_after_seasonal_closure(self):
        scout, buyer = [self.send("join", name=name)["token"] for name in ("부싯돌 주민", "교환 주민")]
        self.move(scout, "서쪽 오솔길", "소나무 숲", "서쪽 돌길", "바람 고개")
        gathered = self.send("gather", scout)
        self.assertEqual(gathered["resource_stock"], 2)
        self.assertEqual(gathered["player"]["bag"]["부싯돌"], 1)
        self.assertGreaterEqual(gathered["regrow_seconds"], 88)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        closed = self.send("status", scout)
        forecast = next(row for row in closed["harvest_conditions"] if row["place"] == "바람 고개")
        self.assertFalse(forecast["open"])
        self.assertEqual(forecast["changes_at"], closed["world"]["weather_changes_at"])
        self.send("gather", scout, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 3605,))
            db.execute("UPDATE resource_stock SET next_at=? WHERE place='바람 고개'", (int(time.time()),))
        self.assertEqual(self.send("status", scout)["resource_stock"], 3)
        self.move(scout, "서쪽 돌길", "소나무 숲", "서쪽 오솔길", "집", "숲", "물가", "장터")
        trade = self.send("offer", scout, item="부싯돌", price="나무")
        self.move(buyer, "숲")
        self.send("gather", buyer)
        self.move(buyer, "물가", "장터")
        offer_id = next(row["id"] for row in trade["offers"] if row["mine"])
        self.assertEqual(self.send("buy", buyer, id=offer_id)["player"]["bag"]["부싯돌"], 1)

    def test_ember_kit_craft_and_single_use_after_restart(self):
        token = self.send("join", name="불씨 원정 주민")["token"]
        self.move(token, "서쪽 오솔길", "소나무 숲", "서쪽 돌길", "바람 고개")
        self.send("gather", token)
        self.move(token, "서쪽 돌길", "소나무 숲", "서쪽 오솔길", "집", "숲")
        self.send("gather", token)
        self.move(token, "물가", "북쪽 강둑", "진흙터")
        self.send("gather", token)
        self.move(token, "북쪽 강둑", "물가", "가죽집", "가마")
        made = self.finish_craft(token, "ember_kit")
        self.assertEqual(made["player"]["quality"]["원정 불씨통"], [80])
        self.send("use_ember_kit", token, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
            db.execute("UPDATE player SET warmth=0 WHERE token=?", (token,))
        cold = self.send("status", token)
        self.assertEqual(cold["survival_hint"]["command"], "use_ember_kit")
        used = self.send("use_ember_kit", token)
        self.assertEqual((used["player"]["warmth"], used["player"]["bag"]["원정 불씨통"]), (20, 0))
        self.stop_server(self.process)
        self.start_server()
        self.send("use_ember_kit", token, expected=400)
        self.assertEqual(self.send("status", token)["player"]["warmth"], 20)

    def test_two_residents_order_cave_cooking_and_deliver_via_snow_detour(self):
        owner, cook = [self.send("join", name=name)["token"] for name in ("의뢰 주민", "돌굴 요리 주민")]
        for token in (owner, cook):
            self.move(token, "숲")
            if token == owner:
                self.send("gather", token)
            self.move(token, "물가", "장터")
        order, = self.send("post_order", owner, item="돌굴 생선구이", minimum=85, reward="나무",
                           quantity=1, minutes=10, request_id="cave-meal")["orders"]
        accepted, = self.send("accept_order", cook, id=order["id"])["orders"]
        forecast = self.send("status", cook)["cave_recipe_route"]
        self.assertEqual(forecast["route"][-1], "돌굴 쉼터")
        self.assertIn("바람 고개", forecast["route"])
        self.send("craft", cook, method="cave_fish", expected=400)
        trip = {"item": "돌굴 생선구이", "station": "돌굴 쉼터", "method_index": 0}
        site = "바람 고개"
        current = self.send("status", cook, recipe_trip=trip, harvest_target=site)["harvest_route"]
        for material in ("나무", "생선", "부싯돌"):
            if material != current["item"]:
                source = next(row for row in current["alternative_sources"] if row["item"] == material)
                site = source["place"]
                current = self.send("status", cook, recipe_trip=trip, harvest_target=site)["harvest_route"]
            self.assertTrue(current["open"])
            for step in current["route"]:
                current = self.send("move", cook, place=step, recipe_trip=trip, harvest_target=site)["harvest_route"]
            self.assertEqual(current["route"], [])
            current = self.send("gather", cook, recipe_trip=trip, harvest_target=site)["harvest_route"]
            self.assertNotIn(material, current["missing_materials"])
        self.process.terminate()
        self.process.wait(timeout=5)
        self.start_server()
        current = self.send("status", cook, recipe_trip=trip, harvest_target=site)["harvest_route"]
        self.assertEqual(current["recipe_trip"], trip)
        self.assertEqual(current["missing_materials"], {})
        for step in current["station_route"]["route"]:
            current = self.send("move", cook, place=step, recipe_trip=trip, harvest_target=site)["harvest_route"]
        method = current["station_method"]
        self.assertEqual(method, "cave_fish")
        prepared = self.finish_craft(cook, method)
        self.assertEqual(prepared["player"]["quality"]["돌굴 생선구이"], [85])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        request = {"recipe_trip": trip, "harvest_target": site}
        current = self.send("status", cook, **request)["harvest_route"]
        market = current["delivery_route"]
        self.assertEqual((market["market"], market["quantity"], market["minimum"]), ("장터", 1, 85))
        self.assertNotIn("delivery_route", self.send("status", owner, **request)["harvest_route"])
        self.assertNotIn("바람 고개", market["route"])
        for step in market["route"]:
            current = self.send("move", cook, place=step, **request)["harvest_route"]
        self.assertEqual(current["delivery_route"]["route"], [])
        self.assertEqual(current["delivery_route"]["id"], order["id"])
        old_assignment = current["delivery_route"]["assignment"]
        self.assertEqual(old_assignment, accepted["assignment"])
        released = self.send("release_order", cook, id=order["id"], assignment=old_assignment, **request)
        self.assertNotIn("delivery_route", released["harvest_route"])
        reassigned = self.send("accept_order", cook, id=order["id"], **request)["harvest_route"]["delivery_route"]
        self.assertNotEqual(reassigned["assignment"], old_assignment)
        self.send("deliver_order", cook, id=order["id"], assignment=old_assignment, expected=400, **request)
        for _ in range(2):
            delivered = self.send("deliver_order", cook, id=reassigned["id"],
                                  assignment=reassigned["assignment"], **request)
            self.assertNotIn("delivery_route", delivered["harvest_route"])
            self.assertEqual(delivered["player"]["bag"]["나무"], 1)
        self.assertEqual(self.send("status", owner)["player"]["quality"]["돌굴 생선구이"], [85])
        self.move(owner, "물가")
        before = self.send("status", owner)["player"]
        ate = self.send("eat", owner, item="돌굴 생선구이")["player"]
        self.assertEqual(ate["hunger"], min(100, before["hunger"] + 42))
        self.assertEqual(ate["warmth"], min(100, before["warmth"] + 10))

    def test_expedition_supplies_help_cold_scout_reach_shelter_and_return(self):
        scout = self.send("join", name="폭설 보급 주민")["token"]
        self.move(scout, "서쪽 오솔길", "소나무 숲", "서쪽 바람막이", "마른 가지터", "골짜기 샛길")
        bag = {"돌굴 생선구이": 1, "원정 불씨통": 2, "나무": 2}
        quality = {"돌굴 생선구이": [85], "원정 불씨통": [80, 80]}
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
            db.execute("UPDATE player SET hunger=30,warmth=0,bag=?,quality=? WHERE token=?",
                       (json.dumps(bag), json.dumps(quality), scout))
        cold = self.send("status", scout)
        self.assertEqual(cold["survival_hint"]["item"], "돌굴 생선구이")
        fed = self.send("eat", scout, item="돌굴 생선구이")
        self.assertEqual((fed["player"]["hunger"], fed["player"]["warmth"]), (72, 10))
        ready = self.send("use_ember_kit", scout)
        path = ready["western_expedition"]["route"]
        self.assertEqual(path, ["바위 내리막", "돌굴 쉼터"])
        self.move(scout, *path)
        arrived = self.send("status", scout)
        self.assertEqual(arrived["player"]["warmth"], 6)
        self.send("use_ember_kit", scout, expected=400)
        self.assertEqual(self.send("status", scout)["player"]["bag"]["원정 불씨통"], 1)
        self.send("warm_up", scout)
        retreat = self.send("status", scout)["western_expedition"]["route"]
        self.assertNotIn("바람 고개", retreat)
        self.move(scout, *retreat)
        self.send("warm_up", scout)
        self.move(scout, "목공 작업대", "곡식밭", "집")
        returned = self.send("status", scout)["player"]
        self.assertGreater(returned["warmth"], 0)
        self.assertEqual((returned["bag"]["나무"], returned["bag"]["원정 불씨통"]), (0, 1))

    def test_harvest_route_tracks_moving_resident_and_closure(self):
        scout = self.send("join", name="채집 경로 주민")["token"]
        site = "바람 고개"
        first = self.send("status", scout, harvest_target=site)["harvest_route"]
        self.assertEqual((first["place"], first["item"], first["stock"]), (site, "부싯돌", 3))
        self.assertEqual(first["route"][-1], site)
        step = self.send("move", scout, place=first["route"][0], harvest_target=site)["harvest_route"]
        self.assertEqual(step["route"], first["route"][1:])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        closed = self.send("status", scout, harvest_target=site)["harvest_route"]
        self.assertFalse(closed["open"])
        self.assertIsNone(closed["route"])
        self.assertIsNotNone(closed["changes_at"])
        self.assertIsNone(self.send("status", scout, harvest_target=[site])["harvest_route"])

    def test_recipe_trip_routes_from_harvest_to_station_and_handles_closure(self):
        scout = self.send("join", name="돌굴 조리 주민")["token"]
        trip = {"item": "돌굴 생선구이", "station": "돌굴 쉼터", "method_index": 0}
        request = {"harvest_target": "바람 고개", "recipe_trip": trip}
        initial = self.send("status", scout, **request)["harvest_route"]
        self.assertEqual(initial["recipe_trip"], trip)
        self.assertEqual(initial["missing_materials"], {"나무": 1, "생선": 1, "부싯돌": 1})
        self.assertEqual(initial["station_route"]["route"][-1], "돌굴 쉼터")
        self.assertNotIn("station_method", initial)
        self.move(scout, *initial["route"])
        gathered = self.send("gather", scout, **request)
        self.assertEqual(gathered["player"]["bag"]["부싯돌"], 1)
        self.assertEqual(gathered["harvest_route"]["missing_materials"], {"나무": 1, "생선": 1})
        invalid = self.send("status", scout, harvest_target="바람 고개",
                            recipe_trip={**trip, "method_index": False})
        self.assertNotIn("missing_materials", invalid["harvest_route"])
        self.assertEqual(gathered["harvest_route"]["station_route"]["route"], ["돌굴 쉼터"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        moved = self.send("move", scout, place="돌굴 쉼터", **request)
        self.assertFalse(moved["harvest_route"]["open"])
        self.assertEqual(moved["harvest_route"]["station_route"]["route"], [])
        self.assertEqual(moved["harvest_route"]["station_method"], "cave_fish")
        self.assertEqual(moved["craft_capacity"]["cave_fish"]["reason"], "재료 부족")
        self.assertNotIn("station_route", self.send(
            "status", scout, harvest_target="바람 고개",
            recipe_trip={**trip, "station": "집"})["harvest_route"])

    def test_recipe_trip_switches_to_another_missing_material(self):
        scout = self.send("join", name="재료 원정 주민")["token"]
        trip = {"item": "돌굴 생선구이", "station": "돌굴 쉼터", "method_index": 0}
        first = self.send("status", scout, recipe_trip=trip, harvest_target="바람 고개")["harvest_route"]
        for material, nearest in (("나무", "숲"), ("생선", "물가")):
            sources = [row for row in first["alternative_sources"] if row["item"] == material]
            self.assertEqual(sources[0]["place"], nearest)
        switched = self.send("status", scout, recipe_trip=trip, harvest_target="물가")["harvest_route"]
        self.assertEqual(switched["route"][-1], "물가")
        self.assertEqual(switched["recipe_trip"], trip)
        self.move(scout, *switched["route"])
        gathered = self.send("gather", scout, recipe_trip=trip, harvest_target="물가")["harvest_route"]
        self.assertNotIn("생선", gathered["missing_materials"])
        self.assertEqual(gathered["station_route"]["route"][-1], "돌굴 쉼터")
        self.assertTrue(all(row["item"] != "생선" for row in gathered["alternative_sources"]))

    def test_highland_lookout_closes_but_shelter_and_detour_remain_open(self):
        resident, visitor = [self.send("join", name=name)["token"] for name in ("고지대 주민", "언덕 방문자")]
        for token in (resident, visitor):
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단")
        guide = self.send("status", visitor)["highland_expedition"]
        self.assertTrue(guide["pass_open"])
        self.assertEqual(guide["route"], ["서리 전망대", "고지대 쉼터"])
        self.assertEqual(guide["snow_route"], ["고지대 굽잇길", "고지대 쉼터"])
        self.assertGreater(guide["changes_at"], time.time())
        first = self.send("move", resident, place="서리 전망대")
        self.assertEqual(first["shelter_route"], ["고지대 쉼터"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        self.send("move", visitor, place="서리 전망대", expected=400)
        snow_guide = self.send("status", visitor)["highland_expedition"]
        self.assertFalse(snow_guide["pass_open"])
        self.assertEqual(snow_guide["route"], guide["snow_route"])
        forecast = self.send("status", resident)
        sheltered = self.send("move", resident, place=forecast["shelter_route"][0])
        self.assertTrue(sheltered["shelter"])
        self.assertEqual(sheltered["player"]["warmth"],
                         forecast["player"]["warmth"] - forecast["shelter_cost"]["warmth"])
        visitor = self.send("move", visitor, place="고지대 굽잇길")["player"]
        self.assertLess(visitor["warmth"], 100)
        hill = next(route for route in sheltered["market_routes"] if route["place"] == "언덕 교역소")
        self.assertEqual(hill["route"], ["고지대 굽잇길", "고지대 돌계단", "언덕 교역소"])

    def test_ice_valley_snow_closure_retreat_and_reconnect(self):
        scout, follower = [self.send("join", name=name)["token"] for name in ("협곡 정찰자", "눈길 주민")]
        for token in (scout, follower):
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        approach = self.send("status", follower)["ice_valley_expedition"]
        self.assertTrue(approach["pass_open"])
        self.assertGreater(approach["changes_at"], time.time())
        self.assertEqual(approach["route"], ["얼음 협곡", "얼음 골짜기 쉼터"])
        self.assertEqual(approach["snow_route"], ["눈길 우회로", "얼음 골짜기 쉼터"])
        entered = self.send("move", scout, place="얼음 협곡")
        self.assertEqual(entered["shelter_route"], ["얼음 골짜기 쉼터"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        blocked = self.send("move", follower, place="얼음 협곡", expected=400)
        self.assertIn("얼음 협곡", blocked["error"])
        before = self.send("status", scout)
        after = self.send("move", scout, place="얼음 골짜기 쉼터")
        self.assertTrue(after["shelter"])
        for stat in ("warmth", "hunger"):
            self.assertEqual(after["player"][stat], max(0, before["player"][stat] - before["shelter_cost"][stat]))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET footwear='방한화',footwear_condition=25 WHERE token=?", (follower,))
        forecast = self.send("status", follower)["ice_valley_expedition"]
        self.assertFalse(forecast["pass_open"])
        self.assertGreater(forecast["changes_at"], time.time())
        self.assertEqual(forecast["route"], approach["snow_route"])
        self.assertEqual(forecast["footwear_on_arrival"], 5)
        self.move(follower, *forecast["route"])
        arrival = self.send("status", follower)
        self.assertEqual({stat: arrival["player"][stat] for stat in ("warmth", "hunger")}, forecast["arrival"])
        self.assertEqual(arrival["player"]["footwear_condition"], forecast["footwear_on_arrival"])
        self.assertEqual(arrival["ice_valley_expedition"]["footwear_on_arrival"], 0)
        self.assertEqual(arrival["ice_valley_expedition"]["destination"], "고지대 쉼터")
        self.stop_server(self.process)
        self.start_server()
        for token in (scout, follower):
            view = self.send("status", token)
            self.assertEqual(view["place"], "얼음 골짜기 쉼터")
            self.assertNotIn("얼음 협곡", view["destinations"])
            self.move(token, "눈길 우회로", "얼음 골짜기 어귀", "고지대 쉼터")

        self.assertEqual(self.send("status", follower)["player"]["footwear_condition"], 0)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 3605,))
        reopened = self.send("status", follower)["ice_valley_expedition"]
        self.assertTrue(reopened["pass_open"])
        self.assertIn("얼음 협곡", reopened["route"])
        self.assertNotIn("footwear_on_arrival", reopened)

    def test_thaw_stream_allows_return_after_outward_passage_freezes(self):
        scout, follower = [self.send("join", name=name)["token"] for name in ("해빙 정찰자", "해빙 동행자")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (scout, follower):
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                      "얼음 골짜기 어귀", "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터")
        stream, bank = "해빙 물길", "돌여울 둔덕"
        approach = self.send("status", follower)
        schedule = approach["ice_valley_expedition"]["thaw_passage"]
        self.assertEqual(schedule, {"open": True, "return_only": False,
                                    "changes_at": approach["world"]["weather_changes_at"] + 900})
        bend, bank_grove = "자갈 물굽이", "오리나무 둔치"
        self.move(scout, stream, bank, bend, bank_grove)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        self.send("move", follower, place=stream, expected=400)
        closed = self.send("status", follower)["ice_valley_expedition"]["thaw_passage"]
        self.assertEqual((closed["open"], closed["return_only"]), (False, False))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        self.stop_server(self.process)
        self.start_server()
        stranded = self.send("status", scout)
        self.assertEqual(stranded["place"], bank_grove)
        forecast = stranded["ice_valley_expedition"]
        self.assertEqual(forecast["thaw_passage"], {"open": False, "return_only": True,
                                                   "changes_at": stranded["world"]["weather_changes_at"]})
        self.assertEqual(forecast["route"], [bend, bank, stream, "눈그늘 열매터", "얼음 골짜기 쉼터"])
        self.send("move", follower, place=stream, expected=400)
        self.move(scout, bend)
        self.send("move", scout, place=bank_grove, expected=400)
        self.move(scout, bank)
        self.send("move", scout, place=bend, expected=400)
        self.move(scout, *forecast["route"][2:])
        arrived = self.send("status", scout)["player"]
        self.assertEqual(forecast["arrival"], {stat: arrived[stat] for stat in ("warmth", "hunger")})
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 3605,))
        self.move(follower, stream, bank, bend, bank_grove)

    def test_thaw_windbreak_warms_resident_inside_closed_passage(self):
        scout, follower = [self.send("join", name=name)["token"] for name in ("물길 정찰자", "물길 동행자")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (scout, follower):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                      "얼음 골짜기 어귀", "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터")
        stream, bank, windbreak = "해빙 물길", "돌여울 둔덕", "물길 바람막이"
        self.move(scout, stream, bank)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        self.send("move", follower, place=stream, expected=400)
        trip = {"recipe_trip": {"item": "토기 냄비", "station": "가마", "method_index": 0},
                "harvest_target": bank}
        planned = self.send("status", scout, **trip)["harvest_route"]["harvest_return"]["windbreak"]
        self.assertEqual(planned["craft_wood"], {"reserved": 1, "spare": 0, "missing": 0})
        self.assertNotIn("warmed_return", planned)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=? WHERE token=?", (json.dumps({"나무": 2}), scout))
        surplus = self.send("status", scout, **trip)["harvest_route"]["harvest_return"]["windbreak"]
        self.assertEqual(surplus["craft_wood"], {"reserved": 1, "spare": 1, "missing": 0})
        self.assertEqual(surplus["warming_source"], "wood")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET hunger=7,bag=? WHERE token=?",
                       (json.dumps({"나무": 1, "산밤": 1}), scout))
        stranded = self.send("status", scout, harvest_target=bank)
        self.assertEqual(stranded["shelter_route"], [stream, windbreak])
        detour = stranded["harvest_route"]["harvest_return"]["windbreak"]
        self.assertEqual(detour["route"], stranded["shelter_route"])
        warmed_return = detour["warmed_return"]
        self.assertEqual(detour["arrival"]["hunger"], 3)
        self.assertEqual(warmed_return["arrival"]["hunger"], 0)
        self.assertEqual(warmed_return["recovery"], [{"command": "eat", "item": "산밤"}])
        recovery = self.send("eat", scout, item="산밤", harvest_target=bank)
        detour = recovery["harvest_route"]["harvest_return"]["windbreak"]
        self.assertGreater(detour["warmed_return"]["arrival"]["hunger"], 0)
        self.move(scout, *detour["route"])
        sheltered = self.send("status", scout)
        self.assertTrue(sheltered["ice_valley_expedition"]["thaw_passage"]["return_only"])
        self.assertEqual(sheltered["destinations"], [stream])
        warmed = self.send("warm_up", scout)["player"]
        self.assertGreater(warmed["warmth"], sheltered["player"]["warmth"])
        self.assertFalse(warmed["bag"].get("나무"))
        self.assertEqual(detour["arrival"], {stat: sheltered["player"][stat] for stat in ("warmth", "hunger")})
        onward = detour["warmed_return"]
        self.move(scout, *onward["route"])
        arrived = self.send("status", scout)
        self.assertEqual(arrived["place"], "얼음 골짜기 쉼터")
        self.assertEqual(onward["arrival"], {stat: arrived["player"][stat] for stat in ("warmth", "hunger")})

    def test_thaw_windbreak_shared_fire_is_local_and_atomic(self):
        donor, guest = [self.send("join", name=name)["token"] for name in ("물길 기부자", "물길 손님")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(donor, "숲")
        self.send("gather", donor)
        self.send("gather", donor)
        route = ("물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                 "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀",
                 "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "물길 바람막이")
        self.move(guest, "숲")
        self.move(donor, *route)
        self.move(guest, *route[:-1], "돌여울 둔덕")
        self.send("donate_firewood", donor, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
            db.execute("UPDATE player SET warmth=40 WHERE token IN (?,?)", (donor, guest))
        self.assertEqual(self.send("donate_firewood", donor)["community_fire"]["wood"], 1)
        guide = self.send("status", guest, harvest_target="돌여울 둔덕")["harvest_route"]
        stop = guide["harvest_return"]["windbreak"]
        self.assertEqual((stop["shared_fire"]["wood"], stop["warming_source"]), (1, "shared_fire"))
        self.assertIn("warmed_return", stop)
        self.move(guest, *stop["route"])

        def claim(token):
            request = Request(self.url + "action", json.dumps(
                dict(command="use_shared_fire", token=token)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(claim, (donor, guest)))
        self.assertEqual(sorted(results), [200, 400])
        self.assertEqual(self.send("status", guest)["community_fire"]["wood"], 0)
        self.send("donate_firewood", donor)
        self.stop_server(self.process)
        self.start_server()
        winner = (donor, guest)[results.index(200)]
        fire = self.send("status", winner)["community_fire"]
        self.assertEqual((fire["wood"], fire["used"]), (1, True))
        self.send("use_shared_fire", winner, expected=400)
        self.move(winner, "해빙 물길", "눈그늘 열매터", "얼음 골짜기 쉼터")
        self.assertEqual(self.send("status", winner)["community_fire"]["wood"], 0)

    def test_thaw_grove_wood_regrows_and_supplies_windbreak(self):
        pair = [self.send("join", name=name)["token"] for name in ("둔치 채집자", "둔치 동행자")]
        grove, windbreak = "오리나무 둔치", "물길 바람막이"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in pair:
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                      "얼음 골짜기 어귀", "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터",
                      "해빙 물길", "돌여울 둔덕")
            outbound = self.send("status", token, harvest_target=grove)["harvest_route"]
            self.assertFalse(outbound["harvest_return"]["at_source"])
            self.assertEqual(outbound["route"], ["자갈 물굽이", grove])
            self.move(token, *outbound["route"])
        with ThreadPoolExecutor(max_workers=2) as pool:
            gathered = list(pool.map(lambda token: self.send("gather", token), pair))
        self.assertTrue(all(row["player"]["bag"]["나무"] == 1 for row in gathered))
        self.send("gather", pair[0], expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (int(time.time()) - 1, grove))
        self.send("gather", pair[0])
        self.send("gather", pair[1], expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (int(time.time()) - 1, grove))
        for token in pair:
            self.send("gather", token, expected=400)
            frozen = self.send("status", token, harvest_target=grove)["harvest_route"]
            self.assertFalse(frozen["open"])
            self.assertTrue(frozen["harvest_return"]["at_source"])
            stop = frozen["harvest_return"]["windbreak"]
            self.assertEqual(stop["route"], ["자갈 물굽이", "돌여울 둔덕", "해빙 물길", windbreak])
            self.move(token, *stop["route"])
            view = self.send("status", token)
            self.assertEqual(stop["arrival"], {stat: view["player"][stat] for stat in ("warmth", "hunger")})
        self.assertEqual(self.send("donate_firewood", pair[0])["community_fire"]["wood"], 1)
        guest = self.send("use_shared_fire", pair[1])
        self.assertTrue(guest["community_fire"]["used"])
        self.assertEqual(guest["player"]["bag"]["나무"], 1)

    def test_thaw_grove_basket_and_pack_share_one_stock(self):
        residents = [self.send("join", name=name)["token"] for name in ("둔치 바구니 주민", "둔치 가방 주민")]
        grove = "오리나무 둔치"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
            db.executemany("UPDATE player SET bag=? WHERE token=?",
                           [(json.dumps({item: 1}), token) for item, token in
                            zip(("나무 바구니", "가죽 원정 가방"), residents)])
        for token in residents:
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                      "얼음 골짜기 어귀", "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터",
                      "해빙 물길", "돌여울 둔덕", "자갈 물굽이", grove)
        basket, pack = [self.send("status", token, harvest_target=grove) for token in residents]
        self.assertEqual(basket["harvest_route"]["gather_tools"], {"basket": 2, "pack": 0})
        self.assertEqual(pack["harvest_route"]["gather_tools"], {"basket": 0, "pack": 3})
        self.assertEqual((basket["basket_capacity"], basket["expedition_capacity"]), (2, 0))
        self.assertEqual((pack["basket_capacity"], pack["expedition_capacity"]), (0, 3))

        def collect(attempt):
            token, command = attempt
            request = Request(self.url + "action", json.dumps(dict(command=command, token=token)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            statuses = list(pool.map(collect, zip(residents, ("gather_basket", "gather_pack"))))
        self.assertEqual(sorted(statuses), [200, 400])
        after = [self.send("status", token, harvest_target=grove) for token in residents]
        self.assertEqual(sorted(view["player"]["bag"].get("나무", 0) for view in after), [0, 2])
        for index, view in enumerate(after):
            stop = view["harvest_route"]["harvest_return"]["windbreak"]
            self.assertEqual(stop.get("warming_source"), "wood" if statuses[index] == 200 else None)
        self.assertTrue(all(view["resource_stock"] == 0 for view in after))

    def test_thaw_grove_reopens_for_two_residents_and_pottery_order(self):
        owner, maker = [self.send("join", name=name)["token"] for name in ("가을 의뢰자", "둔치 도공")]
        market, station, grove, windbreak = "장터", "가마", "오리나무 둔치", "물길 바람막이"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (owner, maker):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", market)
        self.move(maker, "물가", "북쪽 강둑", station, "북쪽 강다리", "언덕 마을", "언덕 교역소",
                  "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                  "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕")
        for _ in range(2):
            self.send("gather", maker)
        self.move(maker, "자갈 물굽이", grove)
        for _ in range(2):
            self.send("gather", maker)
        self.move(maker, "자갈 물굽이", "돌여울 둔덕", "해빙 물길", windbreak)

        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3540,))
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (now - 35, grove))
        snow = self.send("donate_firewood", maker, harvest_target=grove)
        self.assertEqual(snow["community_fire"]["wood"], 1)
        self.assertEqual(snow["harvest_route"]["route_reopens_at"], now + 60)
        self.assertEqual(snow["harvest_route"]["reopening"], {"weather": "가을", "stock": 2})
        self.move(maker, "해빙 물길")
        self.send("move", maker, place="돌여울 둔덕", expected=400)
        self.move(maker, windbreak)
        order, = self.send("post_order", owner, item="토기 냄비", minimum=80, reward="나무",
                           quantity=1, minutes=10, request_id="thaw-autumn")["orders"]

        # Advance the world through the next autumn boundary without changing the order clock.
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3605,))
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (now - 100, grove))
        self.stop_server(self.process)
        self.start_server()
        opened = self.send("status", maker, harvest_target=grove)
        self.assertEqual(opened["world"]["weather"], "가을")
        self.assertIsNone(opened["community_fire"])
        self.assertNotIn("reopening", opened["harvest_route"])
        self.assertEqual(opened["harvest_route"]["stock"], 2)
        self.move(maker, *opened["harvest_route"]["route"])
        self.send("gather", maker)
        self.assertEqual(self.send("status", maker)["player"]["bag"]["나무"], 3)

        to_market = next(entry["route"] for entry in self.send("status", maker)["market_routes"]
                         if entry["place"] == market)
        self.move(maker, *to_market)
        accepted, = self.send("accept_order", maker, id=order["id"])["orders"]
        self.move(maker, "물가")
        self.send("gather", maker)
        self.send("eat", maker, item="생선")
        self.move(maker, "북쪽 강둑", station)
        self.finish_craft(maker, "clay_pot")
        self.move(maker, "북쪽 강둑", "물가", market)
        self.send("deliver_order", maker, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(self.send("status", owner)["player"]["quality"]["토기 냄비"], [80])
        self.assertEqual(self.send("status", maker)["player"]["bag"]["나무"], 3)

    def test_eastern_spring_reopens_and_allows_winter_retreat(self):
        fisher, partner, watcher = [self.send("join", name=name)["token"] for name in ("샘터 어부", "샘터 동행자", "샘터 답사자")]
        grove, shelter, spring = "오리나무 둔치", "동쪽 바위 쉼터", "동쪽 샘터"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token in (fisher, partner, watcher):
            self.move(token, "숲")
            if token == fisher:
                self.send("gather", fisher)
                self.send("gather", fisher)
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                      "얼음 골짜기 어귀", "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터",
                      "해빙 물길", "돌여울 둔덕", "자갈 물굽이", grove, shelter)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 905,))
        rain = self.send("status", fisher, harvest_target=spring)
        self.assertCountEqual(rain["destinations"], [grove, "동쪽 고갯마루"])
        self.assertFalse(rain["harvest_route"]["open"])
        self.send("move", fisher, place=spring, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3605,))
        autumn = self.send("status", fisher, harvest_target=spring)
        self.assertEqual(autumn["harvest_route"]["route"], [spring])
        forecast = autumn["harvest_route"]["harvest_return"]
        self.assertEqual(forecast["route"], [shelter])
        self.assertFalse(forecast["at_source"])
        self.assertIn({"name": shelter, "x": 14, "y": -5, "mountain": True,
                       "lowland": False, "west_woods": False, "shelter": True}, autumn["map"])
        self.assertIsNone(autumn["community_fire"])
        for token in (fisher, partner, watcher):
            self.move(token, spring)
        self.assertEqual(self.send("gather", fisher)["resource_stock"], 2)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", fisher)["place"], spring)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 6305,))
        winter = self.send("status", fisher, harvest_target=spring)
        self.assertFalse(winter["harvest_route"]["open"])
        retreat = winter["harvest_route"]["harvest_return"]
        self.assertTrue(retreat["at_source"])
        self.assertEqual(retreat["route"], [shelter])
        self.assertEqual((retreat["shared_fire"]["wood"], retreat["spare_wood"]), (0, 2))
        self.assertEqual(winter["world"], self.send("status", partner)["world"])
        self.assertEqual(winter["shelter_route"], [shelter])
        self.assertTrue(winter["ice_valley_expedition"]["thaw_passage"]["return_only"])
        self.send("gather", fisher, expected=400)
        self.move(fisher, *retreat["route"])
        arrival = self.send("status", fisher)["player"]
        self.assertEqual(retreat["arrival"], {stat: arrival[stat] for stat in ("warmth", "hunger")})
        self.assertLess(arrival["warmth"], winter["player"]["warmth"])
        self.assertEqual(retreat["warming"], {"source": "wood", "wood": 1, "warmth": 100})
        self.assertEqual(self.send("warm_up", fisher)["player"]["warmth"], 100)
        self.assertEqual(self.send("donate_firewood", fisher)["community_fire"]["wood"], 1)
        stocked = self.send("status", watcher, harvest_target=spring)["harvest_route"]["harvest_return"]
        self.assertEqual((stocked["shared_fire"]["wood"], stocked["spare_wood"]), (1, 0))
        forecast = self.send("status", partner, harvest_target=spring)["harvest_route"]["harvest_return"]
        self.assertEqual(forecast["warming"]["source"], "shared_fire")
        self.assertEqual(forecast["warming"]["wood"], 1)
        self.send("use_shared_fire", partner, expected=400)
        self.move(partner, shelter)
        cold = self.send("status", partner)
        warmed = self.send("use_shared_fire", partner)
        self.assertGreater(warmed["player"]["warmth"], cold["player"]["warmth"])
        self.assertEqual(warmed["player"]["warmth"], forecast["warming"]["warmth"])
        self.assertEqual(warmed["community_fire"]["wood"], 0)
        refreshed = self.send("status", watcher, harvest_target=spring)["harvest_route"]["harvest_return"]
        self.assertEqual(refreshed["shared_fire"]["wood"], 0)
        self.assertNotIn("warming", refreshed)
        self.stop_server(self.process)
        self.start_server()
        self.assertTrue(self.send("status", partner)["community_fire"]["used"])
        self.send("use_shared_fire", partner, expected=400)
        self.move(fisher, grove)
        self.send("move", fisher, place=shelter, expected=400)
        route = self.send("status", fisher)["ice_valley_expedition"]["route"]
        self.move(fisher, *route)
        self.move(partner, grove, *route)
        self.move(watcher, shelter, grove, *route)
        for token in (fisher, partner, watcher):
            returned = self.send("status", token)
            self.assertEqual(returned["place"], "얼음 골짜기 쉼터")
            self.assertFalse(returned["community_fire"]["used"])

    def test_birch_wood_supplies_eastern_shelter_and_has_winter_exit(self):
        first, second = [self.send("join", name=name)["token"] for name in ("자작나무 채집 주민", "쉼터 동행자")]
        rock, spring = "동쪽 바위 쉼터", "동쪽 샘터"
        wood, trail = "동쪽 자작나무 숲", "자작나무 귀환길"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token in (first, second):
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀",
                      "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕",
                      "자갈 물굽이", "오리나무 둔치", rock)
        origin = self.send("status", first, harvest_target=wood)
        self.assertEqual(origin["harvest_route"]["route"], [spring, wood])
        self.assertEqual(origin["harvest_route"]["harvest_return"]["route"][-1], rock)
        self.assertTrue(next(row for row in origin["map"] if row["name"] == wood)["mountain"])
        self.send("move", first, place=trail, expected=400)
        self.send("move", first, place=wood, expected=400)
        for token in (first, second):
            self.move(token, spring)
            if token == second:
                self.send("gather", second)
            self.move(token, wood)
        self.send("craft", second, method="quick", expected=400)
        with ThreadPoolExecutor(max_workers=2) as pool:
            gathered = list(pool.map(lambda token: self.send("gather", token), (first, second)))
        self.assertEqual(sorted(view["resource_stock"] for view in gathered), [0, 1])
        self.move(second, trail)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", first)["place"], wood)
        self.assertEqual(self.send("status", second)["place"], trail)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        winter = self.send("status", first, harvest_target=wood)
        self.assertEqual(winter["destinations"], [trail])
        self.assertEqual(winter["shelter_route"], [trail, rock])
        trip = {"item": "나무 바구니", "station": "목공 작업대", "method_index": 0}
        selected = self.send("status", first, harvest_target=wood, recipe_trip=trip)["harvest_route"]
        self.assertEqual(selected["place"], wood)
        self.assertFalse(selected["open"])
        self.assertEqual(selected["missing_materials"], {"나무": 1})
        self.assertEqual(selected["harvest_return"]["route"], [trail, rock])
        self.assertTrue(any(source["place"] == "숲" and source["stock"]
                            for source in selected["alternative_sources"]))
        retreat = winter["harvest_route"]["harvest_return"]
        self.assertTrue(retreat["at_source"])
        self.assertEqual((retreat["route"], retreat["shared_fire"]["wood"], retreat["spare_wood"]),
                         ([trail, rock], 0, 1))
        self.send("move", first, place=spring, expected=400)
        self.send("gather", first, expected=400)
        self.move(first, *retreat["route"])
        arrival = self.send("status", first)["player"]
        self.assertEqual(retreat["arrival"], {stat: arrival[stat] for stat in ("warmth", "hunger")})
        self.assertEqual(self.send("donate_firewood", first)["community_fire"]["wood"], 1)
        self.move(second, rock)
        quick_trip = {"item": "원정 보존식", "station": rock, "method_index": 0}
        preparing = self.send("status", second, recipe_trip=quick_trip)["harvest_route"]
        self.assertEqual(preparing["station_wood"], {"reserved": 1, "spare": 0})
        recovery = self.send("use_shared_fire", second, recipe_trip=quick_trip)
        self.assertEqual(recovery["harvest_route"]["station_wood"], preparing["station_wood"])
        self.assertEqual(recovery["community_fire"]["wood"], 0)
        self.assertEqual(recovery["player"]["bag"]["나무"], 1)
        self.assertEqual(recovery["craft_capacity"]["quick"]["maximum"], 1)
        self.assertNotIn("slow", recovery["craft_capacity"])
        meal = self.finish_craft(second, "quick")
        self.assertEqual(meal["player"]["quality"]["원정 보존식"], [55])
        self.assertEqual((meal["player"]["bag"]["생선"], meal["player"]["bag"]["나무"]), (0, 0))
        fed = self.send("eat", second, item="원정 보존식")["player"]
        self.assertGreater(fed["hunger"], meal["player"]["hunger"])
        # Move the world clock and the two stored regeneration times together.
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=next_at-2705 WHERE place IN (?,?)", (wood, spring))
        next_autumn = self.send("status", first, harvest_target=wood)["harvest_route"]
        self.assertEqual(next_autumn["reopening_route"]["route"], [spring, wood])
        self.assertEqual(next_autumn["reopening"], {"weather": "가을", "stock": 2})
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3605,))
            db.execute("UPDATE resource_stock SET next_at=next_at-900 WHERE place IN (?,?)", (wood, spring))
        reopened = self.send("status", first, harvest_target=wood)
        self.assertEqual(reopened["harvest_route"]["stock"], next_autumn["reopening"]["stock"])
        self.assertIsNone(reopened["community_fire"])
        trip = {"item": "원정 보존식", "station": rock, "method_index": 0}
        for token, stock in ((first, 1), (second, 0)):
            self.move(token, spring)
            self.send("gather", token)
            self.move(token, wood)
            guide = self.send("gather", token, harvest_target=wood, recipe_trip=trip)["harvest_route"]
            self.assertEqual(guide["stock"], stock)
            self.assertFalse(guide["missing_materials"])
            self.assertEqual(guide["harvest_return"]["spare_wood"], 0)
            self.move(token, trail, rock)
            made = self.finish_craft(token, "quick")["player"]
            self.assertEqual(made["quality"]["원정 보존식"], [55])
            self.assertEqual((made["bag"]["나무"], made["bag"]["생선"]), (0, 0))

    def test_eastern_stone_shelter_shares_fire_and_retreat_after_frost(self):
        donor, visitor = [self.send("join", name=name)["token"] for name in ("돌담 땔감 주민", "돌담 방문 주민")]
        rock, ridge, camp = "동쪽 바위 쉼터", "동쪽 고갯마루", "동쪽 돌담 쉼터"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token in (donor, visitor):
            self.move(token, "숲")
            self.send("gather", token)
            if token == donor:
                self.send("gather", token)
            self.move(token, "물가", "장터")
        order, = self.send("post_order", donor, item="정성 보존식", quantity=1, minimum=90, reward="나무",
                           minutes=20, request_id="stone-shelter-preserve")["orders"]
        accepted, = self.send("accept_order", visitor, id=order["id"])["orders"]
        recipe = {"item": "정성 보존식", "station": camp, "method_index": 0,
                  "order_id": order["id"], "assignment": accepted["assignment"]}
        for token in (donor, visitor):
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                      "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                      "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕", "자갈 물굽이",
                      "오리나무 둔치", rock)
            if token == visitor:
                self.move(token, "동쪽 샘터")
                self.send("gather", token)
                self.send("gather", token)
                self.send("gather", token)
                self.send("eat", token, item="생선")
                self.move(token, "동쪽 자작나무 숲")
                self.send("gather", token)
                self.move(token, "자작나무 귀환길", rock)
                self.send("craft", token, method="slow", expected=400)
                with sqlite3.connect(self.db) as db:
                    db.execute("UPDATE world SET started_at=?", (now - 1805,))
                closed = self.send("status", token, recipe_trip=recipe)["harvest_route"]
                self.assertEqual(closed["craft_deadline"], order["deadline"])
                self.assertFalse(closed["missing_materials"])
                self.assertEqual(closed["station_route"]["reopens_at"], now + 1795)
                self.assertTrue(closed["station_route"]["reopening_misses_deadline"])
                fallback, = closed["station_route"]["alternatives"]
                self.assertEqual((fallback["place"], fallback["route"][-1]), ("모닥불", "모닥불"))
                switched = {**recipe, "station": fallback["place"]}
                central = self.send("status", token, recipe_trip=switched)["harvest_route"]
                self.assertEqual(central["recipe_trip"], switched)
                self.assertEqual(central["craft_deadline"], order["deadline"])
                self.assertEqual(central["craft_goal"], closed["craft_goal"])
                self.assertEqual(central["held_materials"], closed["held_materials"])
                self.assertEqual(central["station_route"]["arrival"], fallback["arrival"])
                with sqlite3.connect(self.db) as db:
                    saved = db.execute("SELECT hunger,bag,quality FROM player WHERE token=?", (token,)).fetchone()
                    bag = {**json.loads(saved[1]), "서리 열매차": 1}
                    quality = {**json.loads(saved[2]), "서리 열매차": [85]}
                    db.execute("UPDATE player SET hunger=3,bag=?,quality=? WHERE token=?",
                               (json.dumps(bag), json.dumps(quality), token))
                needy = self.send("status", token, recipe_trip=recipe)["harvest_route"]
                alternative, = needy["station_route"]["alternatives"]
                self.assertEqual(alternative["arrival"]["hunger"], 0)
                self.assertEqual(alternative["recovery"], [{"command": "eat", "item": "서리 열매차"}])
                fed = self.send("eat", token, item="서리 열매차", recipe_trip=recipe)["harvest_route"]
                self.assertEqual(fed["held_materials"]["생선"], 2)
                self.assertEqual(fed["recipe_trip"], recipe)
                self.assertFalse(fed["missing_materials"])
                with sqlite3.connect(self.db) as db:
                    db.execute("UPDATE player SET hunger=?,bag=?,quality=? WHERE token=?", (*saved, token))
                quick = {"item": "원정 보존식", "station": rock, "method_index": 0}
                self.assertEqual(self.send("status", token, recipe_trip=quick)["harvest_route"]["station_route"]["route"], [])
                with sqlite3.connect(self.db) as db:
                    db.execute("UPDATE world SET started_at=?", (now,))
            trip = self.send("status", token)["stone_shelter_route"]
            self.assertEqual((trip["route"], trip["changes_at"]), ([ridge, camp], now + 1800))
            if token == visitor:
                supplies = {row["item"]: row for row in trip["craft_supplies"]}
                self.assertEqual(supplies["정성 보존식"]["missing"], {})
                self.assertEqual(supplies["정성 보존식"]["reason"], "숙련 부족")
                self.assertEqual(supplies["서리 열매차"]["missing"], {"서리 열매": 1})
            self.move(token, *trip["route"])
            arrival = self.send("status", token)["player"]
            self.assertEqual(trip["arrival"], {stat: arrival[stat] for stat in ("warmth", "hunger")})
        self.move(visitor, ridge, rock, ridge, camp)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 1805,))
        self.assertEqual(self.send("donate_firewood", donor)["community_fire"]["wood"], 1)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", donor)["place"], camp)
        self.assertEqual(self.send("status", visitor)["community_fire"]["wood"], 1)
        self.move(visitor, ridge)
        ridge_view = self.send("status", visitor)
        self.assertEqual(ridge_view["shelter_route"], [rock])
        self.assertCountEqual(ridge_view["destinations"], [rock, camp])
        self.move(visitor, camp)
        cold = self.send("status", visitor)["player"]["warmth"]
        warmed = self.send("use_shared_fire", visitor)
        self.assertEqual(warmed["player"]["warmth"], min(100, cold + 35))
        self.assertEqual(warmed["community_fire"]["wood"], 0)
        self.send("craft", visitor, method="slow", expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET cook_xp=2 WHERE token=?", (visitor,))
        ready = self.send("status", visitor, recipe_trip=recipe)
        self.assertEqual(ready["harvest_route"]["station_wood"], {"reserved": 1, "spare": 1})
        self.assertNotIn("quick", ready["craft_capacity"])
        closing_cycle = int(time.time()) - 1797
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (closing_cycle,))
        starting = self.send("craft", visitor, method="slow", recipe_trip=recipe)
        departure = starting["harvest_route"]["craft_departure"]
        self.assertEqual(departure["weather"], "첫서리")
        self.assertEqual(departure["route"][:2], [ridge, rock])
        self.stop_server(self.process)
        self.start_server()
        reconnected = self.send("status", visitor, recipe_trip=recipe)
        self.assertEqual(reconnected["place"], camp)
        self.assertEqual(reconnected["craft_job"]["job_id"], starting["craft_job"]["job_id"])
        time.sleep(reconnected["craft_job"]["remaining_ms"] / 1000 + 0.08)
        done = self.send("collect_craft", visitor, recipe_trip=recipe)
        self.assertEqual(done["world"]["weather"], "첫서리")
        cooked = done["player"]
        self.assertEqual(cooked["quality"]["정성 보존식"], [90])
        self.assertEqual((cooked["bag"]["생선"], cooked["bag"]["나무"]), (0, 1))
        descent = done["stone_shelter_route"]
        delivery = done["harvest_route"]["delivery_route"]
        self.assertEqual((descent["descending"], descent["route"]), (True, [ridge, rock]))
        self.assertEqual(delivery["route"], departure["route"])
        self.assertEqual(delivery["arrival"], departure["arrival"])
        self.move(visitor, *descent["route"])
        self.send("move", visitor, place=ridge, expected=400)
        blocked = self.send("status", visitor)
        self.assertEqual(blocked["place"], rock)
        self.assertEqual(blocked["stone_shelter_route"], {"route": None, "changes_at": closing_cycle + 3600})
        self.assertEqual(self.send("donate_firewood", visitor)["community_fire"]["wood"], 1)
        self.assertEqual(self.send("status", donor)["community_fire"]["wood"], 0)

        delivered_route = self.send("status", visitor, recipe_trip=recipe)["harvest_route"]["delivery_route"]
        self.assertEqual(delivered_route["route"][-1], "장터")
        self.move(visitor, *delivered_route["route"])
        arrival = self.send("status", visitor)["player"]
        self.assertEqual(delivered_route["arrival"], {stat: arrival[stat] for stat in ("warmth", "hunger")})
        fields = {"id": order["id"], "assignment": accepted["assignment"]}
        settled = self.send("deliver_order", visitor, **fields)["player"]["bag"]
        self.assertEqual((settled["정성 보존식"], settled["나무"]), (0, 1))
        self.assertEqual(self.send("deliver_order", visitor, **fields)["player"]["bag"], settled)
        self.assertEqual(self.send("status", donor)["player"]["quality"]["정성 보존식"], [90])

    def test_stone_twigs_are_shared_and_allow_return_after_snow(self):
        first, second = [self.send("join", name=name)["token"] for name in ("잔가지 주민", "돌담 동행자")]
        camp, twigs = "동쪽 돌담 쉼터", "돌담 잔가지터"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
            db.execute("UPDATE player SET cook_xp=2 WHERE token=?", (second,))
        rock, ridge = "동쪽 바위 쉼터", "동쪽 고갯마루"
        for token in (first, second):
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀",
                      "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕",
                      "자갈 물굽이", "오리나무 둔치", rock)
            if token == second:
                self.move(token, "동쪽 샘터")
                self.send("gather", token)
                self.send("gather", token)
                self.move(token, rock)
            self.move(token, ridge, camp)
        self.send("move", first, place=twigs, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 905,))
        for token in (first, second):
            self.move(token, twigs)
        with ThreadPoolExecutor(max_workers=2) as pool:
            gathered = list(pool.map(lambda token: self.send("gather", token), (first, second)))
        self.assertEqual(sorted(view["resource_stock"] for view in gathered), [0, 1])
        self.assertTrue(all(view["player"]["bag"]["나무"] == 1 for view in gathered))
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", first)["resource_stock"], 0)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 1805,))
        frost_path = self.send("status", first, harvest_target=twigs)["harvest_route"]
        self.assertTrue(frost_path["open"])
        self.assertEqual(frost_path["harvest_return"]["after_close"]["route"], [camp])
        recipe = {"item": "정성 보존식", "station": camp, "method_index": 0}
        ready = self.send("status", second, harvest_target=twigs, recipe_trip=recipe)["harvest_route"]
        self.assertEqual((ready["harvest_return"]["reserved_wood"], ready["harvest_return"]["spare_wood"]), (1, 0))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (now - 1, twigs))
        self.assertEqual(self.send("gather", first)["resource_stock"], 0)
        self.move(first, camp)
        self.assertEqual(self.send("donate_firewood", first)["community_fire"]["wood"], 1)
        self.move(first, twigs)
        self.move(second, camp)
        recovered = self.send("use_shared_fire", second)
        self.assertEqual(recovered["player"]["bag"]["나무"], 1)
        made = self.finish_craft(second, "slow")["player"]
        self.assertEqual(made["quality"]["정성 보존식"], [90])
        self.assertEqual((made["bag"]["나무"], made["bag"]["생선"]), (0, 0))
        self.move(second, ridge, rock)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (now - 1, twigs))
        outside = self.send("status", second, harvest_target=twigs, recipe_trip=recipe)["harvest_route"]
        self.assertEqual((outside["open"], outside["stock"], outside["route"]), (True, 1, None))
        self.assertEqual(outside["reopening"]["weather"], "찬비")
        self.assertEqual(outside["reopening_route"]["route"][-1], twigs)
        preferred = next(source for source in outside["alternative_sources"]
                         if source["place"] == outside["available_source"])
        self.assertEqual(preferred["item"], "나무")
        self.assertGreater(preferred["stock"], 0)
        basket = {"item": "나무 바구니", "station": "목공 작업대", "method_index": 0}
        inside = self.send("status", first, recipe_trip=basket)["harvest_route"]
        alternatives = [source for source in inside["alternative_sources"] if source["item"] == "나무"]
        self.assertEqual(alternatives[0]["place"], twigs)
        self.assertEqual(alternatives[0]["field_return"]["route"], [camp])
        alternate = self.send("status", second, harvest_target=preferred["place"],
                              recipe_trip=recipe)["harvest_route"]
        self.assertEqual(alternate["recipe_trip"], recipe)
        self.assertEqual(alternate["route"][-1], preferred["place"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        self.send("gather", first, expected=400)
        snow = self.send("status", first, harvest_target=twigs)["harvest_route"]["harvest_return"]
        self.assertEqual(snow["route"], [camp])
        self.move(first, camp)
        arrival = self.send("status", first)["player"]
        self.assertEqual(snow["arrival"], {stat: arrival[stat] for stat in ("warmth", "hunger")})
        self.send("move", first, place=twigs, expected=400)

    def test_stone_wind_trail_retreat_remains_open_across_seasons(self):
        token, donor = [self.send("join", name=name)["token"] for name in ("바람길 원정 주민", "전망턱 동행자")]
        camp, path, lookout = "동쪽 돌담 쉼터", "돌담 바람길", "눈바람 전망턱"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for resident in (token, donor):
            self.move(resident, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                      "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                      "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕", "자갈 물굽이",
                      "오리나무 둔치", "동쪽 바위 쉼터", "동쪽 고갯마루", camp)
        self.send("move", token, place=path, expected=400)
        twigs = "돌담 잔가지터"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 1805,))
        self.move(token, twigs)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        recipe = {"item": "서리 열매차", "station": camp, "method_index": 0}
        closed = self.send("status", token, harvest_target=twigs, recipe_trip=recipe)["harvest_route"]
        self.assertFalse(closed["open"])
        self.assertEqual(closed["harvest_return"]["route"], [camp])
        self.assertEqual(closed["available_source"], lookout)
        preferred = next(source for source in closed["alternative_sources"] if source["place"] == lookout)
        self.assertEqual(preferred["stock"], 2)
        self.assertEqual(preferred["field_return"]["route"], [path, camp])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET warmth=48,bag=?,quality=? WHERE token=?",
                       (json.dumps({"서리 열매차": 1}), json.dumps({"서리 열매차": [85]}), token))
        risk = self.send("status", token, harvest_target=twigs, recipe_trip=recipe)["harvest_route"]
        alternate = next(source for source in risk["alternative_sources"] if source["place"] == lookout)
        self.assertGreater(alternate["arrival"]["warmth"], 0)
        self.assertEqual(alternate["field_return"]["arrival"]["warmth"], 0)
        self.assertEqual(alternate["field_return"]["recovery"], [{"command": "eat", "item": "서리 열매차"}])
        safer = self.send("eat", token, item="서리 열매차", harvest_target=twigs, recipe_trip=recipe)["harvest_route"]
        preferred = next(source for source in safer["alternative_sources"] if source["place"] == lookout)
        self.assertGreater(preferred["field_return"]["arrival"]["warmth"], 0)
        self.assertEqual(safer["recipe_trip"], recipe)
        self.move(token, camp)
        for resident in (token, donor):
            self.move(resident, path, lookout)
        with ThreadPoolExecutor(max_workers=2) as pool:
            wood = list(pool.map(lambda resident: self.send("gather", resident), (token, donor)))
        self.assertEqual(sorted(view["resource_stock"] for view in wood), [0, 1])
        self.assertEqual(self.send("status", token)["shelter_route"], [path, camp])
        self.move(donor, path, camp)
        self.assertEqual(self.send("donate_firewood", donor)["community_fire"]["wood"], 1)
        forecast = self.send("status", token, harvest_target=lookout)["harvest_route"]["harvest_return"]
        self.assertEqual(forecast["route"], [path, camp])
        self.assertEqual(forecast["arrival"], preferred["field_return"]["arrival"])
        self.assertEqual(forecast["warming"]["source"], "shared_fire")
        self.move(token, *forecast["route"])
        self.assertEqual(self.send("use_shared_fire", token)["player"]["warmth"], forecast["warming"]["warmth"])
        self.move(token, path, lookout)
        self.stop_server(self.process)
        self.start_server()
        reloaded = self.send("status", token)
        self.assertEqual((reloaded["place"], reloaded["resource_stock"]), (lookout, 0))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3605,))
        thawed = self.send("status", token)
        self.assertEqual(thawed["destinations"], [path])
        self.assertEqual(thawed["shelter_route"], [path, camp])
        self.move(token, path)
        self.send("move", token, place=lookout, expected=400)
        self.move(token, camp)
        self.send("move", token, place=path, expected=400)

    def test_closed_north_resin_compares_west_warehouse_and_exchange(self):
        seller = self.send("join", name="서쪽 송진 판매 주민")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET x=2,y=1,bag=? WHERE token=?",
                       (json.dumps({"송진": 1}), seller))
            db.execute("INSERT INTO warehouse_stock VALUES ('송진',1)")
        offer = self.send("offer", seller, item="송진", price="나무")
        offer_id = next(row["id"] for row in offer["offers"] if row["item"] == "송진")
        recipe = {"item": "가죽 원정 가방", "station": "재봉 작업대", "method_index": 0}
        fields = {"recipe_trip": recipe, "harvest_target": "눈골 소나무터", "warehouse_trip": True}
        for name, x, y in (("중앙 비교 주민", 0, 0), ("북쪽 하산 주민", 11, -1)):
            with self.subTest(place=name):
                maker = self.send("join", name=name)["token"]
                with sqlite3.connect(self.db) as db:
                    db.execute("UPDATE player SET x=?,y=?,sew_xp=2,bag=? WHERE token=?",
                               (x, y, json.dumps({"가죽": 2, "나무": 3}), maker))
                    db.execute("INSERT INTO warehouse_role(resident,role) VALUES (?,'keeper')", (maker,))
                view = self.send("status", maker, **fields)
                guide = view["harvest_route"]
                self.assertEqual(guide["recipe_trip"], recipe)
                self.assertEqual(guide["missing_materials"], {"송진": 1})
                self.assertEqual(guide["warehouse_alternative"]["supplies"], {"송진": 1})
                trade = next(row for row in guide["exchange_alternatives"] if row["id"] == offer_id)
                self.assertTrue(trade["can_pay"])
                self.assertEqual(trade["remaining_materials"], {})
                self.assertEqual(view["warehouse_convoy"]["cargo"], {"나무": 3})
                if x == 0:
                    self.assertEqual(guide["redirected_from"], "눈골 소나무터")
                    self.assertEqual(guide["place"], "소나무 숲")
                else:
                    self.assertFalse(guide["open"])
                    self.assertEqual(guide["available_source"], "소나무 숲")
                    self.assertEqual(guide["harvest_return"]["route"], ["북쪽 눈골 쉼터"])
        self.stop_server(self.process)
        self.start_server()
        restored = self.send("status", maker, **fields)
        self.assertEqual(restored["harvest_route"]["recipe_trip"], recipe)
        self.assertEqual(restored["warehouse_convoy"]["cargo"], {"나무": 3})
        self.move(maker, *restored["harvest_route"]["exchange_alternatives"][0]["route"])
        traded = self.send("buy", maker, id=offer_id, **fields)
        self.assertEqual(traded["harvest_route"]["missing_materials"], {})
        self.assertEqual(traded["warehouse_convoy"]["craft_reserve"].get("송진"), 1)
        self.assertFalse(traded["harvest_route"].get("exchange_alternatives"))
        self.send("buy", maker, id=offer_id, expected=400, **fields)

    def test_closed_north_resin_guidance_after_warehouse_and_exchange_run_out(self):
        seller = self.send("join", name="서쪽 송진 소진 판매 주민")["token"]
        rival = self.send("join", name="송진 매물 선구매 주민")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET x=2,y=1,bag=? WHERE token=?",
                       (json.dumps({"송진": 1}), seller))
            db.execute("UPDATE player SET x=2,y=1,bag=? WHERE token=?",
                       (json.dumps({"나무": 1}), rival))
            db.execute("INSERT INTO warehouse_stock VALUES ('송진',1)")
        offer = self.send("offer", seller, item="송진", price="나무")
        offer_id = next(row["id"] for row in offer["offers"] if row["item"] == "송진")
        recipe = {"item": "가죽 원정 가방", "station": "재봉 작업대", "method_index": 0}
        fields = {"recipe_trip": recipe, "harvest_target": "눈골 소나무터", "warehouse_trip": True}
        buyer = self.send("join", name="원정 가방 주문 주민")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=? WHERE token=?", (json.dumps({"나무": 1}), buyer))
        self.move(buyer, "숲", "물가", "장터")
        order, = self.send("post_order", buyer, item="가죽 원정 가방", minimum=85, reward="나무",
                           quantity=1, minutes=30, request_id="closed-north-pack")["orders"]
        makers = {}
        for name, x, y in (("중앙 출고 주민", 0, 0), ("북쪽 대기 주민", 11, -1)):
            maker = self.send("join", name=name)["token"]
            if x:
                self.move(maker, "숲", "물가", "장터")
                accepted, = self.send("accept_order", maker, id=order["id"])["orders"]
            with sqlite3.connect(self.db) as db:
                db.execute("UPDATE player SET x=?,y=?,sew_xp=2,bag=? WHERE token=?",
                           (x, y, json.dumps({"가죽": 2, "나무": 3}), maker))
                db.execute("INSERT INTO warehouse_role(resident,role) VALUES (?,'keeper')", (maker,))
            makers[name] = maker
        central, north = makers["중앙 출고 주민"], makers["북쪽 대기 주민"]
        trip = {**recipe, "order_id": order["id"], "assignment": accepted["assignment"]}
        north_fields = {**fields, "recipe_trip": trip}
        goal = {"id": order["id"], "remaining": 1, "batch": 1}

        # The central keeper takes the last stored resin out.
        plan = self.send("status", central, **fields)["harvest_route"]
        self.move(central, *plan["warehouse_alternative"]["route"])
        taken = self.send("warehouse_withdraw", central, item="송진", quantity=1,
                          request_id="closed-north-last-resin", **fields)
        guide = taken["harvest_route"]
        self.assertEqual(guide["recipe_trip"], recipe)
        self.assertEqual(guide["missing_materials"], {})
        self.assertNotIn("warehouse_alternative", guide)
        self.assertFalse(guide.get("exchange_alternatives"))
        self.assertEqual(taken["warehouse_convoy"]["craft_reserve"].get("송진"), 1)
        self.assertEqual(taken["player"]["bag"]["송진"], 1)

        # The resident waiting at the closed northern site still needs resin:
        # the empty warehouse drops out of the comparison, the trade remains.
        waiting = self.send("status", north, **north_fields)
        guide = waiting["harvest_route"]
        self.assertEqual(guide["recipe_trip"], trip)
        self.assertEqual(guide["craft_goal"], goal)
        self.assertEqual(guide["missing_materials"], {"송진": 1})
        self.assertNotIn("warehouse_alternative", guide)
        trade = next(row for row in guide["exchange_alternatives"] if row["id"] == offer_id)
        self.assertTrue(trade["can_pay"])
        self.assertNotIn("after_warehouse", trade)
        self.assertFalse(guide["open"])
        self.assertEqual(guide["available_source"], "소나무 숲")
        self.assertEqual(guide["harvest_return"]["route"], ["북쪽 눈골 쉼터"])
        self.assertEqual(waiting["warehouse_convoy"]["cargo"], {"나무": 3})

        # Another resident buys the only resin offer; only the west forest is left.
        self.send("buy", rival, id=offer_id)
        for restarted in (False, True):
            with self.subTest(restarted=restarted):
                if restarted:
                    self.stop_server(self.process)
                    self.start_server()
                guide = self.send("status", north, **north_fields)["harvest_route"]
                self.assertEqual(guide["recipe_trip"], trip)
                self.assertEqual(guide["craft_goal"], goal)
                self.assertEqual(guide["missing_materials"], {"송진": 1})
                self.assertNotIn("warehouse_alternative", guide)
                self.assertFalse(any(row["id"] == offer_id for row in guide.get("exchange_alternatives", [])))
                self.assertEqual(guide["available_source"], "소나무 숲")
                self.assertEqual(guide["harvest_supply"]["송진"]["sources"], 1)
                self.assertEqual(guide["harvest_return"]["route"], ["북쪽 눈골 쉼터"])
        self.send("warehouse_withdraw", central, item="송진", quantity=1,
                  request_id="closed-north-last-resin")
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT quantity FROM warehouse_stock WHERE item='송진'").fetchone(), (0,))
            bag = json.loads(db.execute("SELECT bag FROM player WHERE token=?", (central,)).fetchone()[0])
        self.assertEqual(bag["송진"], 1)

    def test_convoy_recipe_reserve_recalculates_after_cancellation_and_collection(self):
        token = self.send("join", name="송진 제작 예약 주민")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET x=3,y=1,sew_xp=2,bag=? WHERE token=?",
                       (json.dumps({"송진": 2, "가죽": 4}), token))
        recipe = {"item": "가죽 원정 가방", "station": "재봉 작업대", "method_index": 0}
        fields = {"recipe_trip": recipe, "warehouse_trip": True}
        initial = self.send("status", token, **fields)["warehouse_convoy"]
        self.assertEqual(initial["craft_reserve"], {"송진": 1})
        started = self.send("craft", token, method="expedition_pack", **fields)
        job = started["craft_job"]["job_id"]
        self.assertEqual(started["warehouse_convoy"]["craft_reserve"], {"송진": 0})
        self.assertEqual(started["warehouse_convoy"]["spare_cargo"], {"송진": 1})
        cancelled = self.send("cancel_craft", token, job_id=job, **fields)
        self.assertEqual(cancelled["warehouse_convoy"]["cargo"], {"송진": 2})
        self.assertEqual(cancelled["warehouse_convoy"]["craft_reserve"], {"송진": 1})
        restarted = self.send("craft", token, method="expedition_pack", **fields)
        self.stop_server(self.process)
        self.start_server()
        pending = self.send("status", token, **fields)
        self.assertEqual(pending["craft_job"]["job_id"], restarted["craft_job"]["job_id"])
        self.assertEqual(pending["warehouse_convoy"]["craft_reserve"], {"송진": 0})
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (token,))
        collected = self.send("collect_craft", token, **fields)
        self.assertEqual(collected["player"]["quality"]["가죽 원정 가방"], [85])
        self.assertEqual(collected["warehouse_convoy"]["cargo"], {"송진": 1})
        self.assertEqual(collected["warehouse_convoy"]["craft_reserve"], {"송진": 1})

    def test_north_snow_pine_resin_shares_stock_and_joins_warehouse_cargo(self):
        first, second = [self.send("join", name=name)["token"] for name in ("소나무 채집 주민", "송진 보급 주민")]
        north, pine = "북쪽 눈골 쉼터", "눈골 소나무터"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
            db.execute("UPDATE player SET x=10,y=-1 WHERE token IN (?,?)", (first, second))
        for token in (first, second):
            self.move(token, pine)
        with ThreadPoolExecutor(max_workers=2) as pool:
            collected = list(pool.map(lambda token: self.send("gather", token), (first, second)))
        self.assertEqual(sorted(view["resource_stock"] for view in collected), [0, 1])
        self.assertTrue(all(view["player"]["bag"]["송진"] == 1 for view in collected))
        view = self.send("status", first, harvest_target=pine)
        self.assertEqual(view["harvest_route"]["harvest_return"]["route"], [north])
        self.assertEqual(view["warehouse_convoy"]["cargo"], {"송진": 1})
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", first)["resource_stock"], 0)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3605,))
        self.send("gather", first, expected=400)
        self.move(first, north)
        self.send("move", first, place=pine, expected=400)
        self.move(second, north)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 6305,))
            db.execute("UPDATE resource_stock SET next_at=next_at-3600 WHERE place=?", (pine,))
        self.move(first, pine)
        self.assertEqual(self.send("gather", first)["resource_stock"], 1)
        self.assertEqual(self.send("status", first)["player"]["bag"]["송진"], 2)
        private_recipe = {"item": "가죽 원정 가방", "station": "재봉 작업대", "method_index": 0}
        planned = self.send("status", first, recipe_trip=private_recipe)["warehouse_convoy"]
        self.assertEqual(planned["cargo"], {"송진": 2})
        self.assertEqual(planned["craft_reserve"], {"송진": 1})
        self.assertEqual(planned["spare_cargo"], {"송진": 1})
        for token, quantity in ((first, 1), (second, 1)):
            convoy = self.send("status", token, warehouse_trip=True)["warehouse_convoy"]
            self.move(token, *convoy["route"])
            self.send("warehouse_deposit", token, item="송진", quantity=quantity,
                      request_id=f"north-resin-{token}")
        with sqlite3.connect(self.db) as db:
            db.execute("INSERT INTO warehouse_role(resident,role) VALUES (?,'keeper')", (second,))
        product = "가죽 원정 가방"
        self.move(first, "장터")
        order_list = self.send("post_order", first, item=product, minimum=85, quantity=1,
                               reward="송진", minutes=20, request_id="north-resin-pack")["orders"]
        key = max(row["id"] for row in order_list)
        self.move(second, "장터")
        accepted = self.send("accept_order", second, id=key)["orders"]
        assignment = next(row["assignment"] for row in accepted if row["id"] == key)
        recipe = {"item": product, "station": "재봉 작업대", "method_index": 0,
                  "order_id": key, "assignment": assignment}
        self.move(second, "물가")
        for _ in range(6):
            self.send("gather", second)
            self.send("eat", second, item="생선")
        self.move(second, "숲")
        for _ in range(4):
            self.send("gather", second)
        self.move(second, "물가", "장터", "모닥불")
        self.send("warm_up", second)
        self.move(second, "장터", "물가", "가죽집")
        for _ in range(4):
            self.send("gather", second)
        self.move(second, "재봉 작업대")
        self.finish_craft(second, "closed")
        self.finish_craft(second, "closed")
        self.assertEqual(self.send("status", second)["player"]["sew_xp"], 2)
        self.move(second, "장터", "공동 창고")
        plan = self.send("status", second, recipe_trip=recipe)["harvest_route"]
        self.assertEqual(plan["missing_materials"], {"송진": 1})
        self.assertEqual(plan["warehouse_alternative"]["supplies"], {"송진": 1})
        self.send("warehouse_withdraw", second, item="송진", quantity=1,
                  request_id="north-resin-pack-claim", recipe_trip=recipe)
        self.move(second, "장터", "모닥불")
        self.send("warm_up", second)
        self.move(second, "장터", "재봉 작업대")
        made = self.finish_craft(second, "expedition_pack")["player"]
        self.assertEqual(made["quality"][product], [85])
        self.move(second, "장터", "공동 창고")
        self.send("warehouse_withdraw", second, item="송진", quantity=1, request_id="ready-order-extra-resin")
        ready = self.send("status", second, recipe_trip=recipe, warehouse_trip=True)["warehouse_convoy"]
        self.assertEqual(ready["craft_reserve"], {"송진": 0})
        self.assertEqual(ready["spare_cargo"], {"송진": 1})
        self.send("warehouse_deposit", second, item="송진", quantity=1, request_id="ready-order-extra-return")
        self.move(second, "장터")
        fields = {"id": key, "assignment": assignment}
        paid = self.send("deliver_order", second, **fields)["player"]["bag"]
        self.assertEqual(self.send("deliver_order", second, **fields)["player"]["bag"], paid)
        self.assertEqual(self.send("status", first)["player"]["quality"][product], [85])
        self.assertEqual(self.send("status", second)["player"]["bag"]["송진"], 1)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT quantity FROM warehouse_stock WHERE item='송진'").fetchone(), (1,))
        convoy = self.send("status", second, warehouse_trip=True)["warehouse_convoy"]
        self.assertEqual(convoy["cargo"], {"송진": 1})
        offered = self.send("offer", second, item="송진", price="나무", warehouse_trip=True)
        self.assertIsNone(offered["warehouse_convoy"])
        lot = next(row["id"] for row in offered["offers"] if row["mine"])
        returned = self.send("cancel", second, id=lot, warehouse_trip=True)
        self.assertEqual(returned["warehouse_convoy"]["cargo"], {"송진": 1})
        self.move(second, "물가", "숲")
        self.send("gather", second)
        self.move(second, "물가", "장터", "모닥불")
        self.send("warm_up", second)
        self.move(second, "장터", "물가", "가죽집")
        self.send("gather", second)
        self.send("gather", second)
        self.move(second, "재봉 작업대")
        crafting = self.send("craft", second, method="expedition_pack", warehouse_trip=True)
        self.assertIsNone(crafting["warehouse_convoy"])
        self.assertEqual(crafting["player"]["bag"]["송진"], 0)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (second,))
        private = self.send("collect_craft", second)
        self.assertEqual(private["player"]["quality"][product], [85])
        self.assertEqual(self.send("status", first)["player"]["quality"][product], [85])

    def test_north_snow_hollow_stairs_keep_return_after_thaw_and_restart(self):
        first, second = [self.send("join", name=name)["token"] for name in ("북쪽 눈골 주민", "돌계단 동행")]
        camp, hollow = "동쪽 돌담 쉼터", "눈골 바람막이"
        stairs, shelter = "눈골 돌계단", "북쪽 눈골 쉼터"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token in (first, second):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                      "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                      "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕", "자갈 물굽이",
                      "오리나무 둔치", "동쪽 바위 쉼터", "동쪽 고갯마루", camp)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        for token in (first, second):
            self.move(token, "돌담 바람길", "눈바람 전망턱", "눈골 오솔길", hollow)
            trip, = self.send("status", token)["lookout_shelters"]
            self.assertEqual((trip["place"], trip["route"]), (shelter, [stairs, shelter]))
            self.move(token, *trip["route"])
            reached = self.send("status", token)["player"]
            self.assertEqual(trip["arrival"], {stat: reached[stat] for stat in ("warmth", "hunger")})
        cold = self.send("status", first)
        self.assertTrue(cold["shelter"])
        self.assertEqual(cold["warehouse_convoy"]["route"][:2], [stairs, hollow])
        warmed = self.send("warm_up", first)
        self.assertEqual(warmed["player"]["warmth"], min(100, cold["player"]["warmth"] + 40))
        self.assertEqual(self.send("donate_firewood", second)["community_fire"]["wood"], 1)
        self.move(second, stairs, hollow)
        below = self.send("status", second)
        self.assertEqual(below["community_fire"]["wood"], 0)
        self.assertEqual(below["lookout_shelters"][0]["shared_fire"]["wood"], 1)
        self.move(second, stairs, shelter)
        self.stop_server(self.process)
        self.start_server()
        reloaded = self.send("status", first)
        self.assertEqual(reloaded["place"], shelter)
        self.assertEqual(reloaded["community_fire"]["wood"], 1)
        shared = self.send("use_shared_fire", first)
        self.assertEqual(shared["player"]["warmth"], min(100, reloaded["player"]["warmth"] + 35))
        self.assertEqual(shared["community_fire"]["wood"], 0)
        self.send("use_shared_fire", first, expected=400)
        self.assertEqual(self.send("status", second)["place"], shelter)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3605,))
        self.move(first, stairs)
        self.assertCountEqual(self.send("status", first)["destinations"], [hollow, shelter])
        self.move(first, hollow)
        closed, = self.send("status", first)["lookout_shelters"]
        self.assertIsNone(closed["route"])
        self.assertEqual(closed["reopens_at"], now - 5 + 2700)
        self.send("move", first, place=stairs, expected=400)
        self.move(second, stairs, hollow)
        self.send("move", second, place=stairs, expected=400)
        self.move(first, "눈골 오솔길", "눈바람 전망턱", "돌담 바람길", camp)

    def test_snow_hollow_outpost_keeps_a_retreat_after_restart_and_thaw(self):
        token, donor = [self.send("join", name=name)["token"] for name in ("눈골 답사 주민", "눈골 땔감 주민")]
        camp, trail, lookout = "동쪽 돌담 쉼터", "돌담 바람길", "눈바람 전망턱"
        path, shelter = "눈골 오솔길", "눈골 바람막이"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for resident in (token, donor):
            self.move(resident, "숲")
            self.send("gather", resident)
            self.move(resident, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                      "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                      "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕", "자갈 물굽이",
                      "오리나무 둔치", "동쪽 바위 쉼터", "동쪽 고갯마루", camp)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 1805,))
        self.move(token, trail, lookout)
        old_route, blocked = self.send("status", token)["lookout_shelters"]
        self.assertEqual(old_route["route"], [trail, camp])
        self.assertIsNone(blocked["route"])
        self.send("move", token, place=path, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        self.move(token, path, shelter)
        self.move(donor, trail, lookout, path, shelter)
        self.assertEqual(self.send("donate_firewood", donor)["community_fire"]["wood"], 1)
        self.move(donor, path, lookout, trail, camp)
        self.assertEqual(self.send("status", donor)["community_fire"]["wood"], 0)
        self.stop_server(self.process)
        self.start_server()
        old = self.send("status", token)
        self.assertEqual(old["place"], shelter)
        self.assertTrue(old["shelter"])
        self.assertEqual(old["community_fire"]["wood"], 1)
        warm = self.send("warm_up", token)["player"]
        self.assertEqual(warm["warmth"], min(100, old["player"]["warmth"] + 40))
        self.move(token, path, lookout)
        old_route, new_route = self.send("status", token)["lookout_shelters"]
        self.assertEqual((old_route["shared_fire"]["wood"], new_route["shared_fire"]["wood"]), (0, 1))
        self.assertEqual(new_route["route"], [path, shelter])
        self.move(donor, trail, lookout)
        self.assertEqual(self.send("status", donor)["lookout_shelters"][1]["shared_fire"]["wood"], 1)
        self.move(token, *new_route["route"])
        arrived = self.send("status", token)["player"]
        self.assertEqual(new_route["arrival"], {stat: arrived[stat] for stat in ("warmth", "hunger")})
        shared = self.send("use_shared_fire", token)
        self.assertEqual(shared["player"]["warmth"], new_route["warmed"])
        self.assertEqual(shared["community_fire"]["wood"], 0)
        self.send("use_shared_fire", token, expected=400)
        updated = self.send("status", donor)["lookout_shelters"]
        self.assertEqual(updated[1]["shared_fire"]["wood"], 0)
        self.assertNotIn("warmed", updated[1])
        self.send("gather", donor)
        self.move(donor, trail, camp)
        self.send("donate_firewood", donor)
        self.move(donor, trail, lookout)
        restored = self.send("status", donor)["lookout_shelters"]
        self.assertEqual([stop["shared_fire"]["wood"] for stop in restored], [1, 0])
        self.assertIn("warmed", restored[0])
        self.assertNotIn("warmed", restored[1])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3605,))
        self.move(token, path, lookout)
        self.send("move", token, place=path, expected=400)
        self.move(token, trail, camp)
        self.assertEqual(self.send("status", token)["place"], camp)

    def test_convoy_updates_after_using_wood_and_food_and_survives_restart(self):
        token = self.send("join", name="보급 화물 주민")["token"]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
            db.execute("UPDATE player SET x=10,y=-3,warmth=20,hunger=40,bag=? WHERE token=?",
                       (json.dumps({"나무": 1, "산밤": 1}), token))
        initial = self.send("status", token, warehouse_trip=True)["warehouse_convoy"]
        self.assertEqual(initial["cargo"], {"나무": 1, "산밤": 1})
        warmed_state = self.send("warm_up", token, warehouse_trip=True)
        warmed = warmed_state["warehouse_convoy"]
        self.assertEqual(warmed_state["player"]["warmth"], 60)
        self.assertEqual(warmed["cargo"], {"산밤": 1})
        self.assertEqual(warmed["route"], initial["route"])
        self.assertEqual(warmed["arrival"]["warmth"], max(0, 60 - warmed["cost"]["warmth"]))
        self.stop_server(self.process)
        self.start_server()
        reloaded = self.send("status", token, warehouse_trip=True)["warehouse_convoy"]
        self.assertEqual(reloaded["cargo"], {"산밤": 1})
        self.assertTrue(reloaded["active"])
        rest = reloaded["rest_stop"]
        self.assertEqual(rest["place"], "동쪽 돌담 쉼터")
        self.assertEqual(rest["shared_fire"]["wood"], 0)
        for destination in rest["route"]:
            reached = self.send("move", token, place=destination, warehouse_trip=True)
        self.assertEqual(rest["arrival"], {stat: reached["player"][stat] for stat in ("warmth", "hunger")})
        self.assertTrue(reached["warehouse_convoy"]["active"])
        donor = self.send("join", name="돌담 회복 지원 주민")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET x=14,y=-3,bag=? WHERE token=?", (json.dumps({"나무": 1}), donor))
        self.send("donate_firewood", donor)
        supplied = self.send("status", token, warehouse_trip=True)
        self.assertIn({"command": "use_shared_fire"}, supplied["warehouse_convoy"]["recovery"])
        recovered = self.send("use_shared_fire", token, warehouse_trip=True)
        self.assertEqual(recovered["player"]["warmth"], min(100, reached["player"]["warmth"] + 35))
        self.assertEqual(recovered["warehouse_convoy"]["cargo"], {"산밤": 1})
        self.assertNotIn({"command": "use_shared_fire"}, recovered["warehouse_convoy"].get("recovery", ()))
        self.assertEqual(recovered["warehouse_convoy"]["arrival"]["warmth"],
                         max(0, recovered["player"]["warmth"] - recovered["warehouse_convoy"]["cost"]["warmth"]))
        fed = self.send("eat", token, item="산밤", warehouse_trip=True)
        self.assertIsNone(fed["warehouse_convoy"])
        self.assertEqual((fed["player"]["bag"]["나무"], fed["player"]["bag"]["산밤"]), (0, 0))

    def test_snow_hollow_materials_reach_central_warehouse_and_commission(self):
        scout, cook = [self.send("join", name=name)["token"] for name in ("눈골 보급 주민", "중앙 조리 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
            db.execute("INSERT INTO warehouse_role(resident,role) VALUES (?,'keeper')", (cook,))
        self.move(scout, "숲")
        for _ in range(2):
            self.send("gather", scout)
        self.move(scout, "물가", "장터")
        self.move(cook, "숲", "물가", "장터")
        product = "산밤 보존식"
        posted, = self.send("post_order", scout, item=product, quantity=1, minimum=80, reward="나무",
                            minutes=20, request_id="snow-material-convoy")["orders"]
        accepted, = self.send("accept_order", cook, id=posted["id"])["orders"]
        recipe = {"item": product, "station": "모닥불", "method_index": 0,
                  "order_id": posted["id"], "assignment": accepted["assignment"]}
        camp, hollow = "동쪽 돌담 쉼터", "눈골 바람막이"
        outward = ("물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                   "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                   "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕", "자갈 물굽이",
                   "오리나무 둔치", "동쪽 바위 쉼터", "동쪽 고갯마루", camp)
        self.move(scout, *outward)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        self.move(scout, "돌담 바람길", "눈바람 전망턱")
        self.send("gather", scout)
        self.move(scout, "눈골 오솔길", hollow)
        self.send("warm_up", scout)
        self.move(scout, "눈골 산밤터")
        self.send("gather", scout)
        material_route = self.send("status", scout)["warehouse_convoy"]
        self.assertEqual(material_route["cargo"], {"나무": 1, "산밤": 1})
        self.assertEqual(material_route["route"][-1], "공동 창고")
        self.assertTrue(all(action.get("item") != "산밤" for action in material_route.get("recovery", ())))
        for index, place in enumerate(material_route["route"]):
            moved = self.send("move", scout, place=place, warehouse_trip=True)
            self.assertTrue(moved["warehouse_convoy"]["active"])
            self.assertEqual(moved["warehouse_convoy"]["route"], material_route["route"][index + 1:])
        arrived = moved["player"]
        self.assertEqual(material_route["arrival"], {stat: arrived[stat] for stat in ("warmth", "hunger")})
        self.assertIsNone(self.send("status", scout, warehouse_trip=False)["warehouse_convoy"])
        for item in ("나무", "산밤"):
            deposited = self.send("warehouse_deposit", scout, item=item, quantity=1,
                                  request_id=f"convoy-{item}", warehouse_trip=True)
        self.assertIsNone(deposited["warehouse_convoy"])
        self.stop_server(self.process)
        self.start_server()
        plan = self.send("status", cook, recipe_trip=recipe)["harvest_route"]["warehouse_alternative"]
        self.assertEqual(plan["supplies"], {"나무": 1, "산밤": 1})
        self.assertFalse(plan["remaining_materials"])
        self.move(cook, "공동 창고")
        for item in ("산밤", "나무"):
            result = self.send("warehouse_withdraw", cook, item=item, quantity=1,
                               request_id=f"convoy-claim-{item}", recipe_trip=recipe)
            if item == "산밤":
                remaining = result["harvest_route"]
                self.assertEqual(remaining["missing_materials"], {"나무": 1})
                self.assertEqual(remaining["warehouse_alternative"]["supplies"], {"나무": 1})
        self.assertFalse(result["harvest_route"]["missing_materials"])
        self.assertNotIn("warehouse_alternative", result["harvest_route"])
        self.move(cook, *result["harvest_route"]["station_route"]["route"])
        made = self.finish_craft(cook, "chestnut")
        self.assertEqual(made["player"]["quality"][product], [80])
        self.move(cook, "장터")
        fields = {"id": posted["id"], "assignment": accepted["assignment"]}
        paid = self.send("deliver_order", cook, **fields)["player"]["bag"]
        self.assertEqual(self.send("deliver_order", cook, **fields)["player"]["bag"], paid)
        self.assertEqual(self.send("status", scout)["player"]["quality"][product], [80])

        self.send("eat", scout, item=product)
        self.move(cook, "모닥불")
        self.send("donate_firewood", cook)
        self.move(scout, "장터", "모닥불")
        self.send("use_shared_fire", scout)
        self.move(cook, "장터")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3605,))
            db.execute("UPDATE resource_stock SET next_at=next_at-3600")
        self.move(scout, "장터", "물가")
        for _ in range(6):
            self.send("gather", scout)
            self.send("eat", scout, item="생선")
        self.move(scout, "숲")
        self.send("gather", scout)
        self.send("gather", scout)
        self.move(scout, "물가", "장터")
        posted_list = self.send("post_order", scout, item=product, quantity=1, minimum=80, reward="나무",
                                minutes=20, request_id="snow-material-convoy-second")["orders"]
        key = max(row["id"] for row in posted_list)
        accepted_list = self.send("accept_order", cook, id=key)["orders"]
        assignment = next(row["assignment"] for row in accepted_list if row["id"] == key)
        recipe.update(order_id=key, assignment=assignment)
        self.move(scout, *outward)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 6305,))
        self.move(scout, "돌담 바람길", "눈바람 전망턱")
        self.assertEqual(self.send("gather", scout)["resource_stock"], 1)
        self.move(scout, "눈골 오솔길", hollow)
        self.send("warm_up", scout)
        self.move(scout, "눈골 산밤터")
        self.assertEqual(self.send("gather", scout)["resource_stock"], 1)
        central = next(entry for entry in self.send("status", scout)["market_routes"] if entry["place"] == "장터")
        self.move(scout, *central["route"], "공동 창고")
        for item in ("나무", "산밤"):
            self.send("warehouse_deposit", scout, item=item, quantity=1, request_id=f"second-convoy-{item}")
        self.stop_server(self.process)
        self.start_server()
        remaining = self.send("status", cook, recipe_trip=recipe)["harvest_route"]
        self.assertEqual(remaining["warehouse_alternative"]["supplies"], {"나무": 1, "산밤": 1})
        self.move(cook, "공동 창고")
        for item in ("산밤", "나무"):
            self.send("warehouse_withdraw", cook, item=item, quantity=1, request_id=f"second-claim-{item}")
        self.move(cook, "장터", "모닥불")
        self.assertEqual(self.finish_craft(cook, "chestnut")["player"]["quality"][product], [80])
        self.move(cook, "장터")
        self.send("deliver_order", cook, id=key, assignment=assignment)
        self.assertEqual(self.send("status", scout)["player"]["quality"][product], [80])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM commission WHERE status='completed'").fetchone(), (2,))
            self.assertEqual(db.execute("SELECT sum(quantity) FROM warehouse_stock").fetchone(), (0,))

    def test_repeated_warehouse_supplies_keep_order_settlements_after_restarts(self):
        owner, cook = [self.send("join", name=name)["token"] for name in ("반복 주문 주민", "반복 출고 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token in (owner, cook):
            self.move(token, "숲")
            if token == owner:
                for _ in range(6):
                    self.send("gather", token)
            self.move(token, "물가")
            if token == owner:
                for _ in range(3):
                    self.send("gather", token)
            self.move(token, "장터", "공동 창고")
        self.send("warehouse_deposit", owner, item="나무", quantity=3, request_id="repeat-wood")
        self.send("warehouse_deposit", owner, item="생선", quantity=3, request_id="repeat-fish")
        with sqlite3.connect(self.db) as db:
            db.execute("INSERT INTO warehouse_role(resident,role) VALUES (?,'keeper')", (cook,))
        self.move(owner, "장터")
        for index in range(3):
            order_list = self.send("post_order", owner, item="원정 보존식", minimum=55, quantity=1,
                                   reward="나무", minutes=10, request_id=f"repeat-order-{index}")["orders"]
            key = max(row["id"] for row in order_list)
            if index == 0:
                self.move(cook, "장터")
            accepted = self.send("accept_order", cook, id=key)["orders"]
            assignment = next(row["assignment"] for row in accepted if row["id"] == key)
            trip = {"item": "원정 보존식", "station": "모닥불", "method_index": 0,
                    "order_id": key, "assignment": assignment}
            # Deposit the previous reward before the next cycle.
            self.move(cook, "공동 창고")
            if index:
                self.send("warehouse_deposit", cook, item="나무", quantity=1,
                          request_id=f"repeat-reward-{index}")
            for item in ("나무", "생선"):
                fields = {"item": item, "quantity": 1, "request_id": f"repeat-{item}-{index}", "recipe_trip": trip}
                result = self.send("warehouse_withdraw", cook, **fields)
                self.assertEqual(self.send("warehouse_withdraw", cook, **fields)["player"]["bag"],
                                 result["player"]["bag"])
            self.move(cook, "장터", "모닥불")
            started = self.send("craft", cook, method="quick", recipe_trip=trip)["craft_job"]
            self.stop_server(self.process)
            self.start_server()
            pending = self.send("status", cook, recipe_trip=trip)
            self.assertEqual(pending["craft_job"]["job_id"], started["job_id"])
            time.sleep(pending["craft_job"]["remaining_ms"] / 1000 + 0.05)
            made = self.send("collect_craft", cook, recipe_trip=trip)
            self.assertEqual(made["player"]["quality"]["원정 보존식"], [55])
            self.move(cook, "장터")
            fields = {"id": key, "assignment": assignment}
            paid = self.send("deliver_order", cook, **fields)["player"]["bag"]
            self.assertEqual(self.send("deliver_order", cook, **fields)["player"]["bag"], paid)
        self.assertEqual(self.send("status", owner)["player"]["quality"]["원정 보존식"], [55, 55, 55])
        self.move(cook, "공동 창고")
        stock = self.send("status", cook)["warehouse"]["stock"]
        self.assertEqual((stock["생선"], stock["나무"]), (0, 2))

    def test_warehouse_payment_forecast_keeps_fuel_cost_of_exchange(self):
        seller, maker = [self.send("join", name=name)["token"] for name in ("산밤 판매 주민", "출고 조리 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
            db.execute("UPDATE player SET bag=? WHERE token=?", (json.dumps({"산밤": 1}), seller))
            db.execute("INSERT INTO warehouse_role(resident,role) VALUES (?,'keeper')", (maker,))
            db.execute("INSERT INTO warehouse_stock VALUES ('나무',2)")
            for place in ("숲", "산기슭 고목", "마른 가지터", "눈길 우회로",
                          "오리나무 둔치", "동쪽 자작나무 숲", "돌담 잔가지터", "눈바람 전망턱"):
                db.execute("INSERT INTO resource_stock VALUES (?,?,?)", (place, 0, now + 70))
        for token in (seller, maker):
            self.move(token, "숲", "물가", "장터")
        self.send("offer", seller, item="산밤", price="나무")
        recipe = {"item": "산밤 보존식", "station": "모닥불", "method_index": 0}
        view = self.send("status", maker, recipe_trip=recipe)["harvest_route"]
        self.assertEqual(view["warehouse_alternative"]["supplies"], {"나무": 1})
        trade, = view["exchange_alternatives"]
        self.assertFalse(trade["can_pay"])
        self.assertTrue(trade["payment_after_warehouse"])
        self.assertEqual(trade["after_warehouse"], {"나무": 1})
        stage = trade["warehouse_market_route"]
        self.assertEqual(stage["route"], ["장터"])
        self.move(maker, "공동 창고")
        self.send("warehouse_withdraw", maker, item="나무", quantity=1, request_id="forecast-payment")
        self.move(maker, *stage["route"])
        arrived = self.send("status", maker)["player"]
        self.assertEqual(stage["arrival"], {stat: arrived[stat] for stat in ("warmth", "hunger")})
        bought = self.send("buy", maker, id=trade["id"], recipe_trip=recipe)["harvest_route"]
        self.assertEqual(bought["missing_materials"], trade["after_warehouse"])

    def test_recipe_supply_counts_only_reachable_stocked_sources(self):
        token = self.send("join", name="나무 보급 주민")["token"]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
            for place in ("숲", "산기슭 고목", "마른 가지터", "눈길 우회로",
                          "오리나무 둔치", "동쪽 자작나무 숲", "돌담 잔가지터", "눈바람 전망턱"):
                quantity = int(place in {"숲", "마른 가지터", "눈바람 전망턱"})
                db.execute("INSERT INTO resource_stock VALUES (?,?,?)", (place, quantity, now + 70))
        recipe = {"item": "나무 바구니", "station": "목공 작업대", "method_index": 0}
        view = self.send("status", token, recipe_trip=recipe)["harvest_route"]
        self.assertEqual(view["missing_materials"], {"나무": 2})
        self.assertEqual(view["harvest_supply"], {"나무": {"stock": 2, "sources": 2}})
        self.assertNotIn("exchange_alternatives", view)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET stock=0 WHERE place='마른 가지터'")
            db.execute("INSERT INTO warehouse_role(resident,role) VALUES (?,'keeper')", (token,))
            db.execute("INSERT INTO warehouse_stock VALUES ('나무',1)")
        combined = self.send("status", token, recipe_trip=recipe)["harvest_route"]
        self.assertEqual(combined["harvest_supply"], {"나무": {"stock": 1, "sources": 1}})
        warehouse = combined["warehouse_alternative"]
        self.assertEqual(warehouse["remaining_materials"], {"나무": 1})
        self.assertEqual(warehouse["harvest_after"], {"나무": 1})

    def test_winter_chestnut_order_uses_warehouse_stock_only_with_permission(self):
        owner, maker = [self.send("join", name=name)["token"] for name in ("창고 산밤 주민", "폭설 요리 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token, count in ((owner, 2), (maker, 3)):
            self.move(token, "숲")
            for _ in range(count):
                self.send("gather", token)
            self.move(token, "물가", "장터")
        self.move(owner, "물가", "가죽집", "산길 어귀", "능선", "밤나무 골짜기")
        self.send("gather", owner)
        self.send("gather", owner)
        self.move(owner, "능선", "산길 어귀", "가죽집", "물가", "장터")
        self.send("offer", owner, item="산밤", price="나무")
        order, = self.send("post_order", owner, item="산밤 보존식", minimum=80, quantity=2, reward="나무",
                           minutes=10, request_id="warehouse-winter-nut-order")["orders"]
        accepted, = self.send("accept_order", maker, id=order["id"])["orders"]
        trip = {"item": "산밤 보존식", "station": "모닥불", "method_index": 0,
                "order_id": order["id"], "assignment": accepted["assignment"]}
        self.move(owner, "공동 창고")
        stored = self.send("warehouse_deposit", owner, item="산밤", quantity=1, request_id="fall-nut-stock")
        manager = stored["warehouse"]["resident_id"]
        self.move(maker, "공동 창고")
        resident = self.send("status", maker)["warehouse"]["resident_id"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        denied = self.send("status", maker, recipe_trip=trip)["harvest_route"]
        self.assertNotIn("warehouse_alternative", denied)
        self.send("warehouse_withdraw", maker, item="산밤", quantity=1, expected=400)
        result = subprocess.run([sys.executable, str(Path(__file__).with_name("server.py")),
                                 "--warehouse-manager", manager], env={**os.environ, "FROST_DB": str(self.db)},
                                capture_output=True, text=True, timeout=5)
        self.assertEqual(result.returncode, 0, result.stderr)
        self.send("warehouse_permission", owner, resident_id=resident, enabled=True)
        self.move(maker, "장터")
        plan = self.send("status", maker, recipe_trip=trip)["harvest_route"]
        route = plan["warehouse_alternative"]
        exchange, = plan["exchange_alternatives"]
        self.assertEqual(exchange["remaining_materials"], {"산밤": 1})
        self.assertFalse(exchange["after_warehouse"])
        self.assertEqual((route["route"], route["supplies"]), (["공동 창고"], {"산밤": 1}))
        self.assertEqual(route["remaining_materials"], {"산밤": 1})
        self.assertEqual(route["station"]["route"], ["장터", "모닥불"])
        with sqlite3.connect(self.db) as db:
            saved = db.execute("SELECT hunger,bag,quality FROM player WHERE token=?", (maker,)).fetchone()
            bag = {**json.loads(saved[1]), "서리 열매차": 1}
            quality = {**json.loads(saved[2]), "서리 열매차": [85]}
            db.execute("UPDATE player SET hunger=3,bag=?,quality=? WHERE token=?",
                       (json.dumps(bag), json.dumps(quality), maker))
        recovery_plan = self.send("status", maker, recipe_trip=trip)["harvest_route"]["warehouse_alternative"]
        self.assertGreater(recovery_plan["arrival"]["hunger"], 0)
        self.assertEqual(recovery_plan["station"]["arrival"]["hunger"], 0)
        self.assertEqual(recovery_plan["station"]["recovery"], [{"command": "eat", "item": "서리 열매차"}])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET hunger=?,bag=?,quality=? WHERE token=?", (*saved, maker))
        self.send("warehouse_permission", owner, resident_id=resident, enabled=False)
        revoked = self.send("status", maker, recipe_trip=trip)["harvest_route"]
        self.assertNotIn("warehouse_alternative", revoked)
        self.assertTrue(revoked["exchange_alternatives"])
        self.assertTrue(all("after_warehouse" not in offer for offer in revoked["exchange_alternatives"]))
        self.send("warehouse_permission", owner, resident_id=resident, enabled=True)
        self.move(maker, *route["route"])
        fields = {"item": "산밤", "quantity": 1, "request_id": "winter-nut-stock", "recipe_trip": trip}

        def withdraw(token):
            request = Request(self.url + "action", json.dumps({
                "command": "warehouse_withdraw", "token": token, **fields,
            }).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = dict(zip((owner, maker), pool.map(withdraw, (owner, maker))))
        self.assertEqual(sorted(results.values()), [200, 400])
        self.assertEqual(self.send("status", maker)["warehouse"]["stock"]["산밤"], 0)
        if results[owner] == 200:
            self.send("warehouse_deposit", owner, item="산밤", quantity=1, request_id="winter-nut-return")
        withdrawn = self.send("warehouse_withdraw", maker, **fields)
        self.stop_server(self.process)
        self.start_server()
        self.send("warehouse_permission", owner, resident_id=resident, enabled=False)
        replay = self.send("warehouse_withdraw", maker, **fields)
        self.assertEqual(withdrawn["player"]["bag"], replay["player"]["bag"])
        self.assertNotIn("warehouse_alternative", replay["harvest_route"])
        self.send("warehouse_withdraw", maker, item="산밤", quantity=1,
                  request_id="new-withdraw-after-revocation", expected=400)
        self.assertEqual(replay["warehouse"]["stock"]["산밤"], 0)
        self.assertEqual(replay["harvest_route"]["missing_materials"], {"산밤": 1})
        self.assertNotIn("warehouse_alternative", replay["harvest_route"])
        offer, = replay["harvest_route"]["exchange_alternatives"]
        self.assertFalse(offer["remaining_materials"])
        station = replay["harvest_route"]["station_route"]
        self.assertEqual(station["arrival"], route["station"]["arrival"])
        self.move(maker, "장터")
        purchased = self.send("buy", maker, id=offer["id"], recipe_trip=trip)
        self.assertFalse(purchased["harvest_route"]["missing_materials"])
        self.move(maker, "모닥불")
        arrived = self.send("status", maker)["player"]
        self.assertEqual(station["arrival"], {stat: arrived[stat] for stat in ("warmth", "hunger")})
        self.send("craft", maker, method="chestnut", quantity=2)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (maker,))
        made = self.send("collect_craft", maker)["player"]["quality"]["산밤 보존식"]
        self.assertEqual(made, [80, 80])
        self.move(maker, "장터")
        self.send("deliver_order", maker, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(self.send("status", owner)["player"]["quality"]["산밤 보존식"], [80, 80])

    def test_thawed_chestnut_order_combines_limited_harvest_and_market_stock(self):
        owner, maker, seller = [self.send("join", name=name)["token"]
                                for name in ("산밤 주문 주민", "산밤 조리 주민", "골짜기 상인")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token, wood in ((owner, 1), (maker, 3), (seller, 0)):
            self.move(token, "숲")
            for _ in range(wood):
                self.send("gather", token)
            self.move(token, "물가", "장터")
        self.move(seller, "물가", "가죽집", "산길 어귀", "능선", "밤나무 골짜기")
        self.assertEqual(self.send("gather", seller)["resource_stock"], 1)
        self.move(seller, "능선", "산길 어귀", "가죽집", "물가", "장터")
        self.send("offer", seller, item="산밤", price="나무")
        order, = self.send("post_order", owner, item="산밤 보존식", minimum=80, quantity=2, reward="나무",
                           minutes=10, request_id="thaw-chestnut-exchange")["orders"]
        accepted, = self.send("accept_order", maker, id=order["id"])["orders"]
        recipe = {"item": "산밤 보존식", "station": "모닥불", "method_index": 0,
                  "order_id": order["id"], "assignment": accepted["assignment"]}
        original = self.send("status", maker, harvest_target="눈골 산밤터", recipe_trip=recipe)["harvest_route"]
        self.assertEqual((original["place"], original["stock"]), ("밤나무 골짜기", 1))
        self.assertEqual(original["missing_materials"], {"산밤": 2})
        offer, = original["exchange_alternatives"]
        self.assertEqual(offer["remaining_materials"], {"산밤": 1})
        purchase = self.send("buy", maker, id=offer["id"], harvest_target="밤나무 골짜기",
                             recipe_trip=recipe)
        purchased = purchase["harvest_route"]
        self.assertEqual(purchased["missing_materials"], {"산밤": 1})
        self.assertNotIn("exchange_alternatives", purchased)
        self.move(seller, "물가", "가죽집", "산길 어귀", "능선", "밤나무 골짜기")
        self.assertEqual(self.send("gather", seller)["resource_stock"], 0)
        depleted = self.send("status", maker, offer_stamp=purchase["offer_stamp"],
                             harvest_target="밤나무 골짜기", recipe_trip=recipe)
        self.assertTrue(depleted["offers_unchanged"])
        self.assertEqual(depleted["harvest_route"]["stock"], 0)
        self.assertEqual(depleted["harvest_route"]["exchange_alternatives"], [])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?",
                       (now - 1, "밤나무 골짜기"))
        restocked = self.send("status", maker, offer_stamp=purchase["offer_stamp"],
                              harvest_target="밤나무 골짜기", recipe_trip=recipe)
        self.assertTrue(restocked["offers_unchanged"])
        self.assertEqual(restocked["harvest_route"]["stock"], 1)
        self.move(maker, *restocked["harvest_route"]["route"])
        gathered = self.send("gather", maker, recipe_trip=recipe)["harvest_route"]
        self.assertFalse(gathered["missing_materials"])
        self.move(maker, *gathered["station_route"]["route"])
        self.send("craft", maker, method="chestnut", quantity=2)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (maker,))
        prepared = self.send("collect_craft", maker, recipe_trip=recipe)
        self.assertEqual(prepared["player"]["quality"]["산밤 보존식"], [80, 80])
        self.move(maker, *prepared["harvest_route"]["delivery_route"]["route"])
        self.send("deliver_order", maker, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(self.send("status", owner)["player"]["quality"]["산밤 보존식"], [80, 80])

    def test_snow_hollow_chestnuts_share_stock_and_leave_a_thaw_exit(self):
        first, second = [self.send("join", name=name)["token"] for name in ("눈골 산밤 주민", "눈골 탐사 동행")]
        camp, shelter, nuts = "동쪽 돌담 쉼터", "눈골 바람막이", "눈골 산밤터"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        product = "산밤 보존식"
        self.move(first, "숲")
        self.send("gather", first)
        self.move(first, "물가", "장터")
        self.move(second, "숲", "물가", "장터")
        order, = self.send("post_order", first, item=product, minimum=80, quantity=1, reward="나무",
                           minutes=10, request_id="snow-hollow-preserve")["orders"]
        accepted, = self.send("accept_order", second, id=order["id"])["orders"]
        recipe = {"item": product, "station": shelter, "method_index": 0,
                  "order_id": order["id"], "assignment": accepted["assignment"]}
        outside = self.send("status", second, recipe_trip=recipe)["harvest_route"]["station_route"]
        self.assertIsNone(outside["route"])
        self.assertNotIn("reopens_at", outside)
        self.assertEqual([entry["place"] for entry in outside["alternatives"]], ["모닥불", "산속 쉼터"])
        for token in (first, second):
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                      "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                      "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕", "자갈 물굽이",
                      "오리나무 둔치", "동쪽 바위 쉼터", "동쪽 고갯마루", camp)
        waiting = self.send("status", second, recipe_trip=recipe)["harvest_route"]["station_route"]
        self.assertEqual(waiting["reopens_at"], now + 2700)
        self.assertTrue(waiting["reopening_misses_deadline"])
        reopening = waiting["reopening"]
        self.assertEqual(reopening["weather"], "폭설")
        self.assertEqual(reopening["route"], ["돌담 바람길", "눈바람 전망턱", "눈골 오솔길", shelter])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        for token in (first, second):
            self.move(token, "돌담 바람길", "눈바람 전망턱")
            self.send("gather", token)
            self.move(token, "눈골 오솔길", shelter)
            if token == second:
                arrived = self.send("status", token)["player"]
                self.assertEqual(reopening["arrival"], {stat: arrived[stat] for stat in ("warmth", "hunger")})
            self.move(token, nuts)
        with ThreadPoolExecutor(max_workers=2) as pool:
            gathered = list(pool.map(lambda token: self.send("gather", token), (first, second)))
        self.assertEqual(sorted(view["resource_stock"] for view in gathered), [0, 1])
        self.assertTrue(all(view["player"]["bag"]["산밤"] == 1 for view in gathered))
        self.send("gather", first, expected=400)
        before = self.send("status", first)["player"]
        fed = self.send("eat", first, item="산밤")["player"]
        self.assertEqual(fed["hunger"], min(100, before["hunger"] + 20))
        self.move(first, shelter)
        self.send("donate_firewood", first)
        self.send("craft", second, method="chestnut", expected=400)
        self.move(second, shelter)
        self.assertEqual(self.send("use_shared_fire", second)["player"]["bag"]["나무"], 1)
        ready = self.send("status", second, recipe_trip=recipe)["harvest_route"]
        self.assertEqual(ready["station_wood"], {"reserved": 1, "spare": 0})
        prepared = self.finish_craft(second, "chestnut")["player"]
        self.assertEqual(prepared["quality"]["산밤 보존식"], [80])
        self.assertEqual((prepared["bag"]["나무"], prepared["bag"]["산밤"]), (0, 0))
        self.move(second, nuts)
        self.stop_server(self.process)
        self.start_server()
        forecast = self.send("status", second, harvest_target=nuts)["harvest_route"]
        self.assertEqual(forecast["stock"], 0)
        after_close = forecast["harvest_return"]["after_close"]
        self.assertEqual((after_close["weather"], after_close["route"]), ("가을", [shelter]))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3605,))
        self.send("gather", second, expected=400)
        self.move(second, shelter)
        arrived = self.send("status", second)["player"]
        self.assertEqual(after_close["arrival"], {stat: arrived[stat] for stat in ("warmth", "hunger")})
        self.send("move", second, place=nuts, expected=400)
        delivery = self.send("status", second, recipe_trip=recipe)["harvest_route"]["delivery_route"]
        self.move(second, *delivery["route"])
        fields = {"id": order["id"], "assignment": accepted["assignment"]}
        paid = self.send("deliver_order", second, **fields)["player"]["bag"]
        self.assertEqual((paid[product], paid["나무"]), (0, 1))
        self.assertEqual(self.send("deliver_order", second, **fields)["player"]["bag"], paid)
        self.assertEqual(self.send("status", first)["player"]["quality"][product], [80])

    def test_last_market_tea_settles_only_the_winning_residents_order(self):
        owner, seller, first, second = [self.send("join", name=name)["token"]
                                       for name in ("주문 주민", "찻집 주민", "먼저 온 주민", "나중 온 주민")]
        tea, camp = "서리 열매차", "동쪽 돌담 쉼터"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
            db.execute("UPDATE player SET bag=?,quality=? WHERE token=?",
                       (json.dumps({tea: 1}), json.dumps({tea: [85]}), seller))
        for token, wood in ((owner, 2), (seller, 0), (first, 1), (second, 1)):
            self.move(token, "숲")
            for _ in range(wood):
                self.send("gather", token)
            self.move(token, "물가", "장터")
        coast = "해안 교역소"
        self.move(seller, "공동 창고", "해안 둑", "해안 쉼터", coast)
        lot = self.send("offer", seller, item=tea, price="나무")["offers"]
        offer_id = next(row["id"] for row in lot if row["mine"])
        assignments, routes = {}, {}
        for position, token in enumerate((first, second)):
            posted = self.send("post_order", owner, item=tea, quantity=1, minimum=85, reward="나무",
                               minutes=10, request_id=f"last-tea-{position}")["orders"]
            order_id = max(row["id"] for row in posted)
            accepted = self.send("accept_order", token, id=order_id)["orders"]
            assignment = next(row["assignment"] for row in accepted if row["id"] == order_id)
            trip = {"item": tea, "station": camp, "method_index": 0, "order_id": order_id,
                    "assignment": assignment}
            preview = self.send("status", token, recipe_trip=trip)["harvest_route"]
            offer, = preview["exchange_alternatives"]
            self.assertEqual((offer["remaining_order"], offer["market"]), (0, coast))
            self.assertEqual(offer["delivery_after_exchange"]["market"], "장터")
            routes[token] = offer
            assignments[token] = trip
        for token, offer in routes.items():
            self.move(token, *offer["route"])

        def purchase(token):
            req = Request(self.url + "action", json.dumps({
                "command": "buy", "token": token, "id": offer_id, "confirm_replay": True,
            }).encode())
            try:
                response = urlopen(req, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = dict(zip((first, second), pool.map(purchase, (first, second))))
        self.assertEqual(sorted(results.values()), [200, 400])
        winner, = [token for token, status in results.items() if status == 200]
        loser, = [token for token, status in results.items() if status == 400]
        self.stop_server(self.process)
        self.start_server()
        trip = assignments[winner]
        view = self.send("buy", winner, id=offer_id, confirm_replay=True, recipe_trip=trip)
        self.assertEqual((view["player"]["bag"]["나무"], view["player"]["quality"][tea]), (0, [85]))
        delivery = view["harvest_route"]["delivery_route"]
        self.assertEqual(delivery["id"], trip["order_id"])
        self.assertEqual(delivery["route"], routes[winner]["delivery_after_exchange"]["route"])
        self.assertEqual(delivery["arrival"], routes[winner]["delivery_after_exchange"]["arrival"])
        self.assertNotIn("craft_goal", view["harvest_route"])
        self.send("buy", loser, id=offer_id, confirm_replay=True, expected=400)
        self.assertEqual(self.send("status", loser)["player"]["bag"]["나무"], 1)
        self.move(winner, *delivery["route"])
        arrived = self.send("status", winner)["player"]
        self.assertEqual(delivery["arrival"], {stat: arrived[stat] for stat in ("warmth", "hunger")})
        fields = {"id": trip["order_id"], "assignment": trip["assignment"]}
        paid = self.send("deliver_order", winner, **fields)["player"]["bag"]
        self.assertEqual(self.send("deliver_order", winner, **fields)["player"]["bag"], paid)
        self.assertEqual(self.send("status", owner)["player"]["quality"][tea], [85])
        self.assertEqual(self.send("status", seller)["player"]["bag"]["나무"], 1)

    def test_stone_tea_market_exchange_updates_order_and_materials(self):
        owner, maker, seller = [self.send("join", name=name)["token"]
                                for name in ("돌담 주문 주민", "열매차 제작 주민", "서리 열매 상인")]
        tea, berry = "서리 열매차", "서리 열매"
        market, camp = "장터", "동쪽 돌담 쉼터"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token, wood in ((owner, 1), (maker, 3), (seller, 1)):
            self.move(token, "숲")
            for _ in range(wood):
                self.send("gather", token)
            self.move(token, "물가", market)
        order, = self.send("post_order", owner, item=tea, quantity=2, minimum=85, reward="나무",
                           minutes=10, request_id="stone-exchange-tea")["orders"]
        accepted, = self.send("accept_order", maker, id=order["id"])["orders"]
        self.move(seller, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                  "고지대 돌계단")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 1805,))
        self.move(seller, "서리 전망대")
        self.send("gather", seller)
        self.send("gather", seller)
        self.move(seller, "고지대 쉼터")
        self.assertEqual(self.finish_craft(seller, "frost_berry_tea")["player"]["quality"][tea], [85])
        self.move(seller, "고지대 굽잇길", "고지대 돌계단", "언덕 교역소", "언덕 마을", "북쪽 강다리",
                  "가마", "북쪽 강둑", "물가", market)
        self.send("offer", seller, item=tea, price="나무")
        self.send("offer", seller, item=berry, price="나무")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        trip = {"item": tea, "station": camp, "method_index": 0,
                "order_id": order["id"], "assignment": accepted["assignment"]}
        view = self.send("status", maker, recipe_trip=trip, harvest_target="동쪽 서리 덤불")["harvest_route"]
        self.assertTrue(view["early_entry"]["misses_deadline"])
        offers = {offer["item"]: offer for offer in view["exchange_alternatives"]}
        self.assertEqual(offers[tea]["remaining_order"], 1)
        self.assertEqual(offers[tea]["remaining_materials"], {berry: 1})
        prepared = self.send("buy", maker, id=offers[tea]["id"], recipe_trip=trip)["harvest_route"]
        self.assertEqual(prepared["craft_goal"]["remaining"], 1)
        raw, = prepared["exchange_alternatives"]
        self.assertEqual(raw["item"], berry)
        self.assertFalse(raw["remaining_materials"])
        sourced = self.send("buy", maker, id=raw["id"], recipe_trip=trip)["harvest_route"]
        self.assertFalse(sourced["missing_materials"])
        self.assertEqual(sourced["craft_goal"]["remaining"], 1)
        trip["station"] = "고지대 쉼터"
        route = self.send("status", maker, recipe_trip=trip)["harvest_route"]["station_route"]["route"]
        self.move(maker, *route)
        self.assertEqual(self.finish_craft(maker, "frost_berry_tea")["player"]["quality"][tea], [85, 85])
        delivery = self.send("status", maker, recipe_trip=trip)["harvest_route"]["delivery_route"]
        self.move(maker, *delivery["route"])
        self.send("deliver_order", maker, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(self.send("status", owner)["player"]["quality"][tea], [85, 85])
        self.assertEqual(self.send("status", seller)["player"]["bag"]["나무"], 2)

    def test_eastern_frost_shrub_retreats_through_closed_twigs(self):
        first, second = [self.send("join", name=name)["token"] for name in ("서리 열매 주민", "덤불 답사 주민")]
        camp, twigs, shrub = "동쪽 돌담 쉼터", "돌담 잔가지터", "동쪽 서리 덤불"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        tea_item = "서리 열매차"
        self.move(first, "숲")
        self.send("gather", first)
        self.move(first, "물가", "장터")
        self.move(second, "숲", "물가", "장터")
        order, = self.send("post_order", first, item=tea_item, quantity=1, minimum=85, reward="나무",
                           minutes=20, request_id="stone-tea-reserve")["orders"]
        accepted, = self.send("accept_order", second, id=order["id"])["orders"]
        for token in (first, second):
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                      "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                      "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕", "자갈 물굽이",
                      "오리나무 둔치", "동쪽 바위 쉼터")
            if token == second:
                staging_recipe = {"item": tea_item, "station": camp, "method_index": 0,
                                  "order_id": order["id"], "assignment": accepted["assignment"]}
                before_frost = self.send("status", token, harvest_target=shrub,
                                         recipe_trip=staging_recipe)["harvest_route"]
                entry = before_frost["early_entry"]
                self.assertIsNone(before_frost["route"])
                self.assertEqual((entry["route"], entry["at"]), (["동쪽 고갯마루", camp], now + 1800))
                self.assertTrue(entry["misses_deadline"])
                with sqlite3.connect(self.db) as db:
                    db.execute("UPDATE player SET bag=? WHERE token=?",
                               (json.dumps({"나무": 1, "서리 열매": 1}), token))
                supplied = self.send("status", token, harvest_target=shrub,
                                     recipe_trip=staging_recipe)["harvest_route"]
                self.assertFalse(supplied["missing_materials"])
                self.assertNotIn("misses_deadline", supplied["early_entry"])
                with sqlite3.connect(self.db) as db:
                    db.execute("UPDATE player SET bag='{}' WHERE token=?", (token,))
            self.move(token, "동쪽 고갯마루", camp)
        with sqlite3.connect(self.db) as db:
            frost_at = int(time.time()) + 3
            db.execute("UPDATE world SET started_at=?", (frost_at - 1800,))
        for token in (first, second):
            self.move(token, twigs)
            self.send("move", token, place=shrub, expected=400)
        pending = self.send("status", second, harvest_target=shrub, recipe_trip=staging_recipe)
        self.assertEqual(pending["world"]["weather"], "찬비")
        self.assertEqual(pending["harvest_route"]["early_entry"]["at"], frost_at)
        time.sleep(max(0, frost_at - time.time()) + 0.05)
        reopened = self.send("status", second, harvest_target=shrub, recipe_trip=staging_recipe)
        self.assertEqual(reopened["world"]["weather"], "첫서리")
        self.assertEqual(reopened["harvest_route"]["route"], [shrub])
        self.assertEqual(reopened["harvest_route"]["recipe_trip"], staging_recipe)
        for token in (first, second):
            self.send("gather", token)
            self.move(token, shrub)
        with ThreadPoolExecutor(max_workers=2) as pool:
            berries = list(pool.map(lambda token: self.send("gather", token), (first, second)))
        self.assertEqual(sorted(view["resource_stock"] for view in berries), [0, 1])
        self.assertTrue(all(view["player"]["bag"]["서리 열매"] == 1 for view in berries))
        self.send("craft", first, method="frost_berry_tea", expected=400)
        self.stop_server(self.process)
        self.start_server()
        frost = self.send("status", first, harvest_target=shrub)["harvest_route"]
        self.assertEqual(frost["stock"], 0)
        self.assertEqual(frost["harvest_return"]["after_close"]["route"], [twigs, camp])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=? WHERE place IN (?,?)",
                       (now - 1, twigs, shrub))
        self.send("gather", second)
        self.move(second, twigs)
        self.send("gather", second)
        self.move(second, shrub)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        for token in (first, second):
            self.send("gather", token, expected=400)
            snow = self.send("status", token, harvest_target=shrub)["harvest_route"]["harvest_return"]
            self.assertEqual(snow["route"], [twigs, camp])
            self.move(token, twigs)
            self.send("gather", token, expected=400)
            self.send("move", token, place=shrub, expected=400)
            self.move(token, camp)
            arrived = self.send("status", token)["player"]
            self.assertEqual(snow["arrival"], {stat: arrived[stat] for stat in ("warmth", "hunger")})
        recipe = {"item": "서리 열매차", "station": camp, "method_index": 0}
        guide = self.send("status", first, recipe_trip=recipe)["harvest_route"]
        self.assertEqual(guide["station_wood"], {"reserved": 1, "spare": 0})
        self.assertFalse(guide["missing_materials"])
        tea = self.finish_craft(first, "frost_berry_tea")["player"]
        self.assertEqual(tea["quality"]["서리 열매차"], [85])
        self.assertEqual((tea["bag"]["나무"], tea["bag"]["서리 열매"]), (0, 0))
        warmed = self.send("eat", first, item="서리 열매차")["player"]
        self.assertEqual(warmed["warmth"], min(100, tea["warmth"] + 22))
        self.assertEqual(warmed["hunger"], min(100, tea["hunger"] + 20))
        order_trip = {**recipe, "order_id": order["id"], "assignment": accepted["assignment"]}
        self.finish_craft(second, "frost_berry_tea")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET warmth=20 WHERE token=?", (second,))
        ready_to_deliver = self.send("status", second, recipe_trip=order_trip)
        self.assertEqual(ready_to_deliver["tea_order_stock"], {"required": 1, "can_spare": False})
        reserved = ready_to_deliver["harvest_route"]["delivery_route"]
        self.assertEqual(reserved["arrival"]["warmth"], 0)
        self.assertNotIn("recovery", reserved)
        self.assertEqual(ready_to_deliver["stone_shelter_route"]["arrival"]["warmth"], 0)
        self.assertNotIn("recovery", ready_to_deliver["stone_shelter_route"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET warmth=0 WHERE token=?", (second,))
        general = self.send("status", second)["survival_hint"]
        self.assertNotEqual((general or {}).get("item"), tea_item)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET warmth=20 WHERE token=?", (second,))
        self.finish_craft(second, "frost_berry_tea")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET warmth=0 WHERE token=?", (second,))
            db.execute("INSERT INTO regional_firewood(place,day,wood) VALUES (?,4,1)", (camp,))
        supplied = self.send("status", second, recipe_trip=order_trip)
        self.assertEqual(supplied["survival_hint"]["item"], tea_item)
        self.assertEqual(supplied["tea_order_stock"], {"required": 1, "can_spare": True})
        self.assertEqual(supplied["stone_shelter_route"]["recovery"],
                         [{"command": "use_shared_fire"}, {"command": "eat", "item": tea_item}])
        spare = supplied["harvest_route"]["delivery_route"]
        self.assertIn({"command": "eat", "item": tea_item}, spare["recovery"])
        fed = self.send("eat", second, item=tea_item, recipe_trip=order_trip)
        self.assertEqual(fed["player"]["quality"][tea_item], [85])
        self.move(second, *fed["harvest_route"]["delivery_route"]["route"])
        fields = {"id": order["id"], "assignment": accepted["assignment"]}
        paid = self.send("deliver_order", second, **fields)["player"]["bag"]
        self.assertEqual((paid[tea_item], paid["나무"]), (0, 1))
        self.assertEqual(self.send("deliver_order", second, **fields)["player"]["bag"], paid)
        self.assertEqual(self.send("status", first)["player"]["quality"][tea_item], [85])

    def test_stone_order_switches_to_campfire_and_settles_after_frost(self):
        owner, maker = [self.send("join", name=name)["token"] for name in ("돌담 주문자", "모닥불 요리사")]
        product, market, fire = "정성 보존식", "장터", "모닥불"
        rock, camp = "동쪽 바위 쉼터", "동쪽 돌담 쉼터"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
            db.execute("UPDATE player SET cook_xp=2,footwear=?,footwear_quality=90 WHERE token=?",
                       ("덧댄 방한화", maker))
        for token in (owner, maker):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", market)
        order, = self.send("post_order", owner, item=product, quantity=1, minimum=90, reward="나무",
                           minutes=10, request_id="stone-campfire-fulfillment")["orders"]
        accepted, = self.send("accept_order", maker, id=order["id"])["orders"]
        assignment = {"order_id": order["id"], "assignment": accepted["assignment"]}
        trip = {"item": product, "station": camp, "method_index": 0, **assignment}
        self.move(maker, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                  "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                  "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕", "자갈 물굽이",
                  "오리나무 둔치", rock, "동쪽 샘터")
        for _ in range(3):
            self.send("gather", maker)
        self.send("eat", maker, item="생선")
        self.move(maker, rock)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 1805,))
        closed = self.send("status", maker, recipe_trip=trip)["harvest_route"]
        alternative, = closed["station_route"]["alternatives"]
        self.assertTrue(closed["station_route"]["reopening_misses_deadline"])
        self.assertEqual(alternative["place"], fire)
        trip["station"] = fire
        self.move(maker, *alternative["route"])
        ready = self.send("status", maker, recipe_trip=trip)
        player = ready["player"]
        self.assertEqual(alternative["arrival"], {stat: player[stat] for stat in ("warmth", "hunger")})
        self.assertFalse(ready["harvest_route"]["missing_materials"])
        self.assertEqual(self.finish_craft(maker, "slow")["player"]["quality"][product], [90])
        delivery = self.send("status", maker, recipe_trip=trip)["harvest_route"]["delivery_route"]
        self.assertEqual(delivery["id"], order["id"])
        self.move(maker, *delivery["route"])
        fields = {"id": order["id"], "assignment": accepted["assignment"]}
        paid = self.send("deliver_order", maker, **fields)["player"]["bag"]
        self.assertEqual((paid["나무"], paid["생선"], paid[product]), (1, 0, 0))
        self.assertEqual(self.send("deliver_order", maker, **fields)["player"]["bag"], paid)
        self.assertEqual(self.send("status", owner)["player"]["quality"][product], [90])

    def test_eastern_ledge_stays_escapable_across_winter_and_restart(self):
        resident, partner = [self.send("join", name=name)["token"] for name in ("돌턱 탐사 주민", "숲 동행자")]
        rock, spring, birch = "동쪽 바위 쉼터", "동쪽 샘터", "동쪽 자작나무 숲"
        ledge, descent, trail = "동쪽 돌턱", "돌턱 내리막", "자작나무 귀환길"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token in (resident, partner):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "북쪽 강둑", "진흙터")
            self.send("gather", token)
            self.move(token, "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀",
                      "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕",
                      "자갈 물굽이", "오리나무 둔치", rock, spring, birch)
        self.move(resident, ledge)
        self.move(partner, ledge)
        self.assertEqual(self.send("gather", resident)["resource_stock"], 1)
        self.assertEqual(self.send("gather", partner)["resource_stock"], 0)
        self.send("gather", resident, expected=400)
        self.move(partner, descent, trail)
        self.send("move", partner, place=descent, expected=400)
        self.stop_server(self.process)
        self.start_server()
        loaded = self.send("status", resident)
        self.assertEqual((loaded["place"], loaded["resource_stock"]), (ledge, 0))
        self.assertEqual(loaded["player"]["bag"]["부싯돌"], 1)
        self.assertEqual(self.send("status", partner)["place"], trail)
        autumn = self.send("status", resident, harvest_target=ledge)["harvest_route"]["harvest_return"]
        rain = autumn["after_close"]
        self.assertEqual((rain["weather"], rain["at"]), ("찬비", now + 900))
        self.assertEqual(rain["route"], [descent, trail, rock])
        self.assertLess(rain["arrival"]["warmth"], autumn["arrival"]["warmth"])
        with sqlite3.connect(self.db) as db:
            saved = db.execute("SELECT warmth,bag,quality,hunger FROM player WHERE token=?", (resident,)).fetchone()
            bag = {**json.loads(saved[1]), "서리 열매차": 1}
            quality = {**json.loads(saved[2]), "서리 열매차": [85]}
            db.execute("UPDATE player SET warmth=10,bag=?,quality=? WHERE token=?",
                       (json.dumps(bag), json.dumps(quality), resident))
        exposed = self.send("status", resident, harvest_target=ledge)["harvest_route"]["harvest_return"]
        self.assertGreater(exposed["arrival"]["warmth"], 0)
        self.assertNotIn("recovery", exposed)
        self.assertEqual(exposed["after_close"]["arrival"]["warmth"], 0)
        self.assertEqual(exposed["after_close"]["recovery"], [{"command": "eat", "item": "서리 열매차"}])
        fed = self.send("eat", resident, item="서리 열매차", harvest_target=ledge)
        self.assertGreater(fed["harvest_route"]["harvest_return"]["after_close"]["arrival"]["warmth"], 0)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET warmth=?,bag=?,quality=?,hunger=? WHERE token=?", (*saved, resident))
            db.execute("UPDATE world SET started_at=?", (now - 905,))
        rain_live = self.send("status", resident, harvest_target=ledge)["harvest_route"]["harvest_return"]
        self.assertEqual(rain_live["arrival"], rain["arrival"])
        self.send("move", resident, place=birch, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        winter = self.send("status", resident)
        self.assertEqual(winter["destinations"], [descent])
        self.assertEqual(winter["shelter_route"], [descent, trail, rock])
        self.assertIn({"name": ledge, "x": 15, "y": -7, "mountain": True, "lowland": False,
                       "west_woods": False, "shelter": False}, winter["map"])
        self.send("gather", resident, expected=400)
        self.send("move", resident, place=birch, expected=400)
        self.move(resident, descent)
        self.send("move", resident, place=ledge, expected=400)
        self.move(resident, trail, rock)
        self.move(partner, rock)
        self.assertEqual(self.send("status", resident)["place"], rock)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3605,))
            db.execute("UPDATE resource_stock SET next_at=next_at-3605 WHERE place=?", (ledge,))
        self.move(resident, spring)
        self.send("gather", resident)
        self.send("eat", resident, item="생선")
        self.move(resident, birch, ledge)
        recipe = {"item": "원정 불씨통", "station": "가마", "method_index": 0}
        view = self.send("status", resident, harvest_target=ledge, recipe_trip=recipe)
        self.assertEqual(view["resource_stock"], 2)
        guide = view["harvest_route"]
        self.assertEqual(guide["harvest_return"]["route"][-1], rock)
        self.assertFalse(guide["missing_materials"])
        self.move(resident, *guide["station_route"]["route"])
        crafted = self.finish_craft(resident, "ember_kit")["player"]
        self.assertEqual(crafted["quality"]["원정 불씨통"], [80])
        self.assertEqual(crafted["bag"]["부싯돌"], 0)
        self.move(resident, "북쪽 강다리", "언덕 마을", "언덕 교역소", "고지대 돌계단",
                  "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                  "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕",
                  "자갈 물굽이", "오리나무 둔치", rock, spring, birch, ledge)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
            db.execute("UPDATE player SET warmth=25 WHERE token=?", (resident,))
        retreat = self.send("status", resident, harvest_target=ledge)["harvest_route"]["harvest_return"]
        self.assertEqual(retreat["arrival"]["warmth"], 0)
        self.assertIn({"command": "use_ember_kit"}, retreat["recovery"])
        warmed = self.send("use_ember_kit", resident, harvest_target=ledge)
        new_forecast = warmed["harvest_route"]["harvest_return"]
        self.assertEqual(warmed["player"]["bag"]["원정 불씨통"], 0)
        self.assertEqual(new_forecast["arrival"]["warmth"], 45 - retreat["cost"]["warmth"])
        self.move(resident, *new_forecast["route"])
        self.assertEqual(self.send("status", resident)["player"]["warmth"], new_forecast["arrival"]["warmth"])

    def test_eastern_ledge_retreat_keeps_order_deadline_and_alternative_flint(self):
        owner, maker = [self.send("join", name=name)["token"] for name in ("불씨통 주문자", "부싯돌 원정 주민")]
        rock, ledge = "동쪽 바위 쉼터", "동쪽 돌턱"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token in (owner, maker):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "장터")
        order, = self.send("post_order", owner, item="원정 불씨통", reward="나무", quantity=1, minimum=80,
                           minutes=10, request_id="ledge-flint-alternative")["orders"]
        accepted, = self.send("accept_order", maker, id=order["id"])["orders"]
        self.move(maker, "물가", "북쪽 강둑", "진흙터")
        self.send("gather", maker)
        self.move(maker, "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                  "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                  "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕", "자갈 물굽이",
                  "오리나무 둔치", rock, "동쪽 샘터", "동쪽 자작나무 숲", ledge)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 1805,))
        trip = {"item": "원정 불씨통", "station": "가마", "method_index": 0,
                "order_id": order["id"], "assignment": accepted["assignment"]}
        selected = self.send("status", maker, harvest_target=ledge, recipe_trip=trip)["harvest_route"]
        self.assertEqual((selected["place"], selected["open"]), (ledge, False))
        self.assertEqual(selected["craft_deadline"], order["deadline"])
        self.assertEqual(selected["missing_materials"], {"부싯돌": 1})
        self.assertTrue(selected["reopening_misses_deadline"])
        self.assertEqual(selected["harvest_return"]["route"], ["돌턱 내리막", "자작나무 귀환길", rock])
        self.assertEqual(selected["available_source"], "얼음 협곡")
        alternate = self.send("status", maker, harvest_target=selected["available_source"],
                              recipe_trip=trip)["harvest_route"]
        self.assertEqual(alternate["craft_deadline"], order["deadline"])
        self.assertEqual(alternate["route"][:3], selected["harvest_return"]["route"])
        self.assertEqual(alternate["route"][-1], "얼음 협곡")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET footwear=?,footwear_quality=90 WHERE token=?",
                       ("덧댄 방한화", maker))
        self.move(maker, *alternate["route"])
        supplied = self.send("gather", maker, harvest_target="얼음 협곡", recipe_trip=trip)["harvest_route"]
        self.assertFalse(supplied["missing_materials"])
        self.move(maker, *supplied["station_route"]["route"])
        self.assertEqual(self.finish_craft(maker, "ember_kit")["player"]["quality"]["원정 불씨통"], [80])
        delivery = self.send("status", maker, recipe_trip=trip)["harvest_route"]["delivery_route"]
        self.assertEqual(delivery["market"], "장터")
        self.move(maker, *delivery["route"])
        fields = {"id": order["id"], "assignment": accepted["assignment"]}
        paid = self.send("deliver_order", maker, **fields)["player"]["bag"]
        self.assertEqual((paid["원정 불씨통"], paid["나무"]), (0, 1))
        self.assertEqual(self.send("deliver_order", maker, **fields)["player"]["bag"], paid)
        self.assertEqual(self.send("status", owner)["player"]["quality"]["원정 불씨통"], [80])

    def test_eastern_retreat_recovery_keeps_ember_kit_order_quality(self):
        owner, maker = [self.send("join", name=name)["token"] for name in ("불씨통 주문자", "불씨통 운반 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        self.move(owner, "숲")
        self.send("gather", owner)
        self.move(owner, "물가", "장터")
        self.move(maker, "숲", "물가", "장터")
        item = "원정 불씨통"
        order, = self.send("post_order", owner, item=item, reward="나무", quantity=1, minimum=80,
                           minutes=10, request_id="ledge-kit-reservation")["orders"]
        self.send("accept_order", maker, id=order["id"])
        ledge = "동쪽 돌턱"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
            db.execute("UPDATE player SET x=15,y=-7,warmth=25,bag=?,quality=? WHERE token=?",
                       (json.dumps({item: 1}), json.dumps({item: [80]}), maker))
        reserved = self.send("status", maker, harvest_target=ledge)["harvest_route"]["harvest_return"]
        self.assertEqual(reserved["arrival"]["warmth"], 0)
        self.assertNotIn("recovery", reserved)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=?,quality=? WHERE token=?",
                       (json.dumps({item: 2}), json.dumps({item: [80, 70]}), maker))
        spare = self.send("status", maker, harvest_target=ledge)["harvest_route"]["harvest_return"]
        self.assertIn({"command": "use_ember_kit"}, spare["recovery"])
        used = self.send("use_ember_kit", maker, harvest_target=ledge)
        self.assertEqual(used["player"]["quality"][item], [80])
        self.assertEqual(used["player"]["bag"][item], 1)

    def test_eastern_rock_craft_reaches_central_order_after_restart(self):
        owner, maker = [self.send("join", name=name)["token"] for name in ("보존식 의뢰 주민", "동쪽 원정 주민")]
        market, rock, spring = "장터", "동쪽 바위 쉼터", "동쪽 샘터"
        wood, trail, item = "동쪽 자작나무 숲", "자작나무 귀환길", "원정 보존식"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(owner, "숲")
        self.send("gather", owner)
        self.move(owner, "물가", market)
        self.move(maker, "숲", "물가", market)
        order, = self.send("post_order", owner, item=item, reward="나무", quantity=1,
                           minimum=55, minutes=30, request_id="east-rock-preserve")["orders"]
        accepted = self.send("accept_order", maker, id=order["id"])
        assignment = next(row["assignment"] for row in accepted["orders"] if row["id"] == order["id"])
        self.assertIn(rock, accepted["order_recipes"][item][0]["places"])
        trip = {"item": item, "station": rock, "method_index": 0,
                "order_id": order["id"], "assignment": assignment}
        self.move(maker, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                  "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀",
                  "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕",
                  "자갈 물굽이", "오리나무 둔치", rock, spring)
        self.send("gather", maker)
        self.move(maker, wood)
        guide = self.send("gather", maker, harvest_target=wood, recipe_trip=trip)["harvest_route"]
        self.assertFalse(guide["missing_materials"])
        self.assertEqual(guide["craft_deadline"], order["deadline"])
        self.assertEqual(guide["harvest_return"]["reserved_wood"], 1)
        self.assertEqual(guide["harvest_return"]["spare_wood"], 0)
        self.assertNotIn("warming", guide["harvest_return"])
        self.move(maker, trail, rock)
        at_station = self.send("status", maker, recipe_trip=trip)["harvest_route"]
        self.assertEqual(at_station["station_wood"], {"reserved": 1, "spare": 0})
        started = self.send("craft", maker, method="quick", recipe_trip=trip)["craft_job"]
        self.stop_server(self.process)
        self.start_server()
        pending = self.send("status", maker, recipe_trip=trip)
        self.assertEqual(pending["craft_job"]["job_id"], started["job_id"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (maker,))
        result = self.send("collect_craft", maker, recipe_trip=trip)
        delivery = result["harvest_route"]["delivery_route"]
        self.assertEqual((delivery["id"], delivery["market"], delivery["route"][-1]), (order["id"], market, market))
        self.move(maker, *delivery["route"])
        arrival = self.send("status", maker)["player"]
        self.assertEqual(delivery["arrival"], {stat: arrival[stat] for stat in ("warmth", "hunger")})
        self.assertGreater(arrival["hunger"], 0)
        paid = self.send("deliver_order", maker, id=order["id"], assignment=assignment)
        replayed = self.send("deliver_order", maker, id=order["id"], assignment=assignment)
        self.assertEqual(replayed["player"]["bag"], paid["player"]["bag"])
        self.assertEqual(self.send("status", owner)["player"]["quality"][item], [55])
        self.assertEqual(self.send("status", maker)["player"]["bag"]["나무"], 1)

    def test_eastern_spring_fish_fulfills_central_salt_order(self):
        owner, fisher = [self.send("join", name=name)["token"] for name in ("보존식 주문자", "동쪽 샘터 어부")]
        spring, shelter, station, market = "동쪽 샘터", "동쪽 바위 쉼터", "모닥불", "장터"
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token in (owner, fisher):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", market)
        order, = self.send("post_order", owner, item="소금 보존식", minimum=85, reward="나무",
                           quantity=1, minutes=10, request_id="spring-salt-fish")["orders"]
        accepted, = self.send("accept_order", fisher, id=order["id"])["orders"]
        self.move(fisher, "공동 창고", "해안 둑", "소금 웅덩이")
        self.send("gather", fisher)
        self.move(fisher, "해안 둑", "공동 창고", market, "물가", "북쪽 강둑", "가마", "북쪽 강다리",
                  "언덕 마을", "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                  "얼음 골짜기 어귀", "눈길 우회로", "얼음 골짜기 쉼터", "눈그늘 열매터",
                  "해빙 물길", "돌여울 둔덕", "자갈 물굽이", "오리나무 둔치", shelter)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 850,))
            db.execute("UPDATE player SET hunger=0 WHERE token=?", (fisher,))
        self.move(fisher, spring)
        for stock in (2, 1, 0):
            self.assertEqual(self.send("gather", fisher)["resource_stock"], stock)
            self.send("eat", fisher, item="생선")
        depleted = self.send("status", fisher, harvest_target=spring)["harvest_route"]
        self.assertEqual((depleted["open"], depleted["stock"]), (True, 0))
        self.assertGreaterEqual(depleted["regrow_at"], depleted["changes_at"])
        self.assertEqual(depleted["route_reopens_at"], now + 2750)
        self.assertEqual(depleted["reopening"], {"weather": "가을", "stock": 3})
        self.send("gather", fisher, expected=400)
        self.move(fisher, shelter)
        trip = {"harvest_target": spring,
                "recipe_trip": {"item": "소금 보존식", "station": station, "method_index": 0,
                                "order_id": order["id"], "assignment": accepted["assignment"]}}
        alternate = self.send("status", fisher, **trip)["harvest_route"]
        self.assertEqual((alternate["place"], alternate["available_source"]), (spring, "물가"))
        self.assertEqual(alternate["route"], [spring])
        self.assertTrue(alternate["reopening_misses_deadline"])
        alternative_status = self.send("status", fisher, **{**trip, "harvest_target": "물가"})["harvest_route"]
        self.assertEqual(alternative_status["place"], "물가")
        self.assertEqual(alternative_status["recipe_trip"], trip["recipe_trip"])
        self.assertGreater(alternative_status["stock"], 0)
        self.move(owner, "물가")
        for remaining in range(alternative_status["stock"] - 1, -1, -1):
            self.assertEqual(self.send("gather", owner)["resource_stock"], remaining)
        exhausted = self.send("status", fisher, **trip)["harvest_route"]
        self.assertNotIn("available_source", exhausted)
        self.assertEqual(exhausted["route"], [spring])
        self.assertTrue(exhausted["reopening_misses_deadline"])
        self.assertEqual(exhausted["alternative_sources"][0]["stock"], 0)
        self.move(owner, market)
        with sqlite3.connect(self.db) as db:
            # Advance the season and elapsed time since the real gathers together.
            db.execute("UPDATE world SET started_at=?", (now - 3540,))
            db.execute("UPDATE resource_stock SET next_at=next_at-2690 WHERE place=?", (spring,))
        self.stop_server(self.process)
        self.start_server()
        self.send("move", fisher, place=spring, expected=400)
        selected = self.send("status", fisher, harvest_target=spring)["harvest_route"]
        self.assertEqual((selected["changes_at"], selected["route_reopens_at"]), (now + 60, now + 60))
        self.assertEqual(selected["reopening"], {"weather": "가을", "stock": 3})
        self.assertEqual(selected["reopening_route"]["route"], [spring])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 3605,))
        guide = self.send("status", fisher, **trip)["harvest_route"]
        self.assertEqual((guide["route"], guide["missing_materials"]), ([spring], {"생선": 1}))
        self.assertEqual(guide["stock"], selected["reopening"]["stock"])
        self.assertEqual(guide["arrival"], selected["reopening_route"]["arrival"])
        self.assertEqual(guide["harvest_return"]["spare_wood"], 0)
        self.move(fisher, *guide["route"])
        guide = self.send("gather", fisher, **trip)["harvest_route"]
        self.assertFalse(guide["missing_materials"])
        self.assertEqual(guide["stock"], 2)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET hunger=? WHERE token=?",
                       (guide["station_route"]["cost"]["hunger"] - 1, fisher))
        reserved = self.send("status", fisher, **trip)["harvest_route"]["station_route"]
        self.assertEqual(reserved["arrival"]["hunger"], 0)
        self.assertNotIn("recovery", reserved)
        spare = self.send("gather", fisher, **trip)["harvest_route"]["station_route"]
        self.assertEqual(spare["recovery"], [{"command": "eat", "item": "생선"}])
        ready = self.send("eat", fisher, item="생선", **trip)
        self.assertEqual(ready["player"]["bag"]["생선"], 1)
        forecast = ready["harvest_route"]["station_route"]
        self.assertGreater(forecast["arrival"]["hunger"], 0)
        self.move(fisher, *forecast["route"])
        cooked = self.finish_craft(fisher, "salt_fish")["player"]
        self.assertEqual(cooked["hunger"], forecast["arrival"]["hunger"])
        self.assertEqual(cooked["bag"]["생선"], 0)
        delivery = self.send("status", fisher, **trip)["harvest_route"]["delivery_route"]
        self.move(fisher, *delivery["route"])
        self.send("deliver_order", fisher, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(self.send("status", owner)["player"]["quality"]["소금 보존식"], [85])
        self.assertEqual(self.send("status", fisher)["player"]["bag"]["나무"], 1)

    def test_thaw_bank_clay_is_shared_and_regrows_independently(self):
        first, second = [self.send("join", name=name)["token"] for name in ("둔덕 채집 주민", "둔덕 이웃")]
        bank = "돌여울 둔덕"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (first, second):
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                      "얼음 골짜기 어귀", "눈길 우회로", "얼음 골짜기 쉼터",
                      "눈그늘 열매터", "해빙 물길")
        self.send("gather", first, expected=400)
        for token in (first, second):
            self.move(token, bank)
        with ThreadPoolExecutor(max_workers=2) as pool:
            gathers = list(pool.map(lambda token: self.send("gather", token), (first, second)))
        self.assertEqual(sorted(result["resource_stock"] for result in gathers), [0, 1])
        self.assertTrue(all(result["player"]["bag"]["점토"] == 1 for result in gathers))
        self.send("gather", first, expected=400)
        with sqlite3.connect(self.db) as db:
            past = int(time.time()) - 1
            db.execute("UPDATE world SET started_at=?", (past - 1805,))
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (past, bank))
            self.assertIsNone(db.execute("SELECT stock FROM resource_stock WHERE place='진흙터'").fetchone())
        frozen = self.send("status", first, harvest_target=bank)["harvest_route"]
        self.assertFalse(frozen["open"])
        self.send("gather", first, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 3605,))
        self.assertEqual(self.send("gather", first)["player"]["bag"]["점토"], 2)

    def test_rain_thaw_clay_fulfills_central_pottery_order(self):
        self.check_thaw_clay_order(False)

    def test_thaw_clay_order_returns_after_first_frost(self):
        self.check_thaw_clay_order(True)

    def check_thaw_clay_order(self, freezes):
        owner, potter = [self.send("join", name=name)["token"] for name in ("토기 의뢰자", "돌여울 도공")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (owner, potter):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "장터")
        item, station, bank = "토기 냄비", "가마", "돌여울 둔덕"
        order, = self.send("post_order", owner, item=item, minimum=80, reward="나무",
                           quantity=1, minutes=10, request_id="rain-thaw-clay")["orders"]
        accepted, = self.send("accept_order", potter, id=order["id"])["orders"]
        trip = {"recipe_trip": {"item": item, "station": station, "method_index": 0,
                                "order_id": order["id"], "assignment": accepted["assignment"]},
                "harvest_target": "진흙터"}
        self.move(potter, "물가", "북쪽 강둑", station, "북쪽 강다리", "언덕 마을", "언덕 교역소",
                  "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                  "얼음 골짜기 어귀", "눈길 우회로", "얼음 골짜기 쉼터")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1780,))
        guide = self.send("status", potter, **trip)["harvest_route"]
        self.assertEqual((guide["redirected_from"], guide["place"]), ("진흙터", bank))
        self.move(potter, *guide["route"])
        trip["harvest_target"] = bank
        self.assertEqual(self.send("gather", potter, **trip)["harvest_route"]["missing_materials"], {"점토": 1})
        gathered = self.send("gather", potter, **trip)["harvest_route"]
        self.assertFalse(gathered["missing_materials"])
        current, next_phase = gathered["bank_order_routes"]
        self.assertEqual((current["weather"], next_phase["weather"]), ("찬비", "첫서리"))
        self.assertEqual(next_phase["at"], gathered["changes_at"])
        self.assertGreater(current["station"]["arrival"]["warmth"],
                           next_phase["station"]["arrival"]["warmth"])
        if not freezes:
            with sqlite3.connect(self.db) as db:
                db.execute("UPDATE commission SET deadline=? WHERE id=?", (int(time.time()) + 5, order["id"]))
            urgent = self.send("status", potter, **trip)["harvest_route"]
            self.assertTrue(urgent["bank_closes_after_deadline"])
            self.assertTrue(urgent["bank_craft_late"])
            self.assertEqual(urgent["bank_order_routes"], [current])
            with sqlite3.connect(self.db) as db:
                db.execute("UPDATE commission SET deadline=? WHERE id=?", (order["deadline"], order["id"]))
        plan = next_phase if freezes else current
        if freezes:
            with sqlite3.connect(self.db) as db:
                db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
            self.send("gather", potter, expected=400)
        on_bank = self.send("status", potter, **trip)["harvest_route"]
        self.assertEqual(on_bank["open"], not freezes)
        self.assertTrue(on_bank["harvest_return"]["at_source"])
        self.assertEqual(on_bank["harvest_return"]["route"],
                         ["해빙 물길", "눈그늘 열매터", "얼음 골짜기 쉼터"])
        self.assertEqual(on_bank["bank_order_routes"][0]["weather"], plan["weather"])
        route = on_bank["station_route"]["route"]
        self.assertEqual(route, plan["station"]["route"])
        self.assertEqual(route[-3:], ["언덕 마을", "북쪽 강다리", station])
        self.move(potter, *route)
        crafted = self.finish_craft(potter, "clay_pot")["player"]
        self.assertEqual(crafted["quality"][item], [80])
        self.assertEqual(plan["station"]["arrival"], {stat: crafted[stat] for stat in ("warmth", "hunger")})
        delivery = self.send("status", potter, **trip)["harvest_route"]["delivery_route"]
        self.assertEqual(delivery["route"], plan["delivery"]["route"])
        self.assertEqual(delivery["arrival"], plan["delivery"]["arrival"])
        self.move(potter, *delivery["route"])
        self.send("deliver_order", potter, id=order["id"], assignment=accepted["assignment"])
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", owner)["player"]["quality"][item], [80])
        self.assertEqual(self.send("status", potter)["player"]["bag"]["나무"], 1)

    def test_rain_route_guide_distinguishes_open_clay_from_unreachable_clay(self):
        potter, seller = [self.send("join", name=name)["token"] for name in ("강 남쪽 도공", "점토 판매 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(seller, "숲", "물가", "북쪽 강둑", "진흙터")
        self.send("gather", seller)
        self.move(seller, "북쪽 강둑", "물가", "장터")
        self.send("offer", seller, item="점토", price="나무")
        self.move(potter, "숲")
        self.send("gather", potter)
        self.move(potter, "물가", "장터")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 905,))
        trip = {"recipe_trip": {"item": "토기 냄비", "station": "가마", "method_index": 0}}
        self.move(seller, "물가")
        self.send("gather", seller)
        self.move(seller, "장터")
        order, = self.send("post_order", seller, item="토기 냄비", minimum=80, reward="생선",
                           quantity=1, minutes=10, request_id="wait-for-thaw")["orders"]
        self.send("accept_order", potter, id=order["id"])
        state = self.send("status", potter, **trip)
        guide = state["harvest_route"]
        blocked, = guide["unreachable_sources"]
        self.assertEqual(blocked, {"item": "점토", "places": ["돌여울 둔덕"],
                                   "at": state["world"]["weather_changes_at"]})
        self.assertFalse(any(row["item"] == "점토" for row in guide["alternative_sources"]))
        offer, = guide["exchange_alternatives"]
        self.assertEqual((offer["item"], offer["can_pay"]), ("점토", True))
        sites = ("돌여울 둔덕", "오리나무 둔치")
        for site in sites:
            selected = self.send("status", potter, harvest_target=site)["harvest_route"]
            self.assertTrue(selected["open"])
            self.assertIsNone(selected["route"])
            self.assertEqual(selected["changes_at"], state["world"]["weather_changes_at"])
            self.assertEqual(selected["route_reopens_at"], state["world"]["weather_changes_at"] + 1800)
        selected_trip = {**trip, "harvest_target": sites[0]}
        blocked_order = self.send("status", potter, **selected_trip)["harvest_route"]
        self.assertEqual(blocked_order["reopening"], {"weather": "가을", "stock": 2})
        self.assertTrue(blocked_order["reopening_misses_deadline"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 3540,))
        redirect = self.send("status", potter, **selected_trip)["harvest_route"]
        self.assertEqual(redirect["place"], "진흙터")
        self.assertNotIn("reopening", redirect)
        self.assertNotIn("reopening_misses_deadline", redirect)
        self.send("buy", potter, id=offer["id"], **trip)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        thawed = self.send("status", potter, **trip)["harvest_route"]
        self.assertNotIn("unreachable_sources", thawed)
        self.assertEqual([row["place"] for row in thawed["alternative_sources"] if row["item"] == "점토"],
                         ["진흙터"])

        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 3605,))
        for site in sites:
            selected = self.send("status", potter, harvest_target=site)["harvest_route"]
            self.assertEqual(selected["route"][-1], site)
            self.assertNotIn("route_reopens_at", selected)

    def test_bank_harvest_guide_forecasts_round_trip_and_food(self):
        scout = self.send("join", name="돌여울 왕복 주민")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        shelter, bank = "얼음 골짜기 쉼터", "돌여울 둔덕"
        self.move(scout, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                  "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                  "얼음 골짜기 어귀", "눈길 우회로", shelter)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 905,))
            db.execute("UPDATE player SET hunger=10,bag=? WHERE token=?",
                       (json.dumps({"나무": 1, "산밤": 1}), scout))
        trip = {"recipe_trip": {"item": "토기 냄비", "station": "가마", "method_index": 0},
                "harvest_target": bank}
        state = self.send("status", scout, **trip)
        guide = state["harvest_route"]
        self.assertEqual(guide["changes_at"], state["world"]["weather_changes_at"])
        self.assertEqual(guide["arrival"]["hunger"], 4)
        self.assertFalse(guide["harvest_return"]["at_source"])
        self.assertEqual(guide["harvest_return"]["arrival"]["hunger"], 0)
        self.assertEqual(guide["harvest_return"]["recovery"], [{"command": "eat", "item": "산밤"}])
        fed = self.send("eat", scout, item="산밤", **trip)["harvest_route"]
        self.move(scout, *fed["route"])
        self.send("gather", scout)
        self.move(scout, *fed["harvest_return"]["route"])
        arrived = self.send("status", scout)
        self.assertEqual(arrived["place"], shelter)
        self.assertEqual(fed["harvest_return"]["arrival"],
                         {stat: arrived["player"][stat] for stat in ("warmth", "hunger")})

    def test_snow_bypass_wood_regrows_and_warms_at_valley_shelter(self):
        residents = [self.send("join", name=name)["token"] for name in ("마른 가지 주민", "골짜기 이웃")]
        for token in residents:
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터")
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        site, shelter = "눈길 우회로", "얼음 골짜기 쉼터"
        for token in residents:
            self.move(token, "얼음 골짜기 어귀", site)
        with ThreadPoolExecutor(max_workers=2) as pool:
            gathered = list(pool.map(lambda token: self.send("gather", token), residents))
        self.assertEqual(sorted(view["resource_stock"] for view in gathered), [0, 1])
        first, second = residents
        self.send("gather", second, expected=400)
        estimate = self.send("status", second, harvest_target=site)["harvest_route"]
        self.assertEqual(estimate["stock"], 0)
        self.assertGreaterEqual(estimate["regrow_at"], now + 90)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (int(time.time()) - 1, site))
        restored = self.send("gather", second)
        self.assertEqual(restored["player"]["bag"]["나무"], 2)
        self.send("warm_up", first, expected=400)
        before = self.send("move", first, place=shelter)["player"]
        after = self.send("warm_up", first)["player"]
        self.assertGreater(after["warmth"], before["warmth"])
        self.assertEqual(after["bag"].get("나무", 0), 0)

    def test_valley_shared_fire_only_warms_one_resident_per_piece(self):
        donor, neighbor = [self.send("join", name=name)["token"] for name in ("땔감 손님", "골짜기 손님")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token in (donor, neighbor):
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                      "얼음 골짜기 어귀", "눈길 우회로")
        self.send("gather", donor)
        self.send("gather", donor)
        for token in (donor, neighbor):
            self.move(token, "얼음 골짜기 쉼터")
        self.send("donate_firewood", donor, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        for token in (donor, neighbor):
            self.move(token, "눈길 우회로", "얼음 골짜기 쉼터")
        self.assertEqual(self.send("donate_firewood", donor)["community_fire"]["wood"], 1)
        colder = self.send("status", neighbor)["player"]["warmth"]
        warmed = self.send("use_shared_fire", neighbor)
        self.assertEqual(warmed["player"]["warmth"], min(100, colder + 35))
        self.assertEqual(warmed["community_fire"]["wood"], 0)
        self.send("use_shared_fire", donor, expected=400)
        self.send("donate_firewood", donor)
        self.send("use_shared_fire", neighbor, expected=400)
        self.stop_server(self.process)
        self.start_server()
        stocked = self.send("status", neighbor)["community_fire"]
        self.assertEqual((stocked["wood"], stocked["used"]), (1, True))
        self.move(donor, "눈길 우회로", "얼음 골짜기 어귀", "고지대 쉼터")
        self.assertEqual(self.send("status", donor)["community_fire"]["wood"], 0)

    def test_flint_guide_prioritizes_survivable_route_with_stock(self):
        traveler = self.send("join", name="찬비 부싯돌 답사자")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(traveler, "숲")
        self.send("gather", traveler)
        self.move(traveler, "물가")
        self.send("gather", traveler)
        self.send("gather", traveler)
        self.move(traveler, "장터", "모닥불")
        self.finish_craft(traveler, "quick")
        self.move(traveler, "장터", "물가", "북쪽 강둑", "가마", "북쪽 강다리")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 905,))
            db.execute("UPDATE player SET warmth=25,hunger=12 WHERE token=?", (traveler,))
        trip = {"item": "돌굴 생선구이", "station": "돌굴 쉼터", "method_index": 0}
        state = self.send("status", traveler, recipe_trip=trip)
        cold = next(row for row in state["harvest_route"]["alternative_sources"] if row["place"] == "얼음 협곡")
        self.assertEqual(cold["shelter_detour"], ["언덕 마을"])
        self.assertEqual(cold["recovery"], [{"command": "eat", "item": "원정 보존식"}])
        replacement = self.send("eat", traveler, item="원정 보존식", recipe_trip=trip)
        self.assertEqual(replacement["player"]["bag"]["생선"], 1)
        self.assertEqual(replacement["player"]["bag"].get("원정 보존식", 0), 0)
        guide = replacement["harvest_route"]
        safe, cold = [row for row in guide["alternative_sources"] if row["item"] == "부싯돌"]
        self.assertEqual((safe["place"], cold["place"]), ("바람 고개", "얼음 협곡"))
        self.assertGreater(safe["steps"], cold["steps"])
        self.assertGreater(safe["arrival"]["warmth"], 0)
        self.assertEqual(cold["arrival"]["warmth"], 0)
        route = self.send("status", traveler, recipe_trip=trip, harvest_target=safe["place"])["harvest_route"]["route"]
        self.move(traveler, *route)
        gathered = self.send("gather", traveler)
        self.assertEqual(gathered["player"]["bag"]["부싯돌"], 1)
        self.assertEqual({stat: gathered["player"][stat] for stat in ("warmth", "hunger")}, safe["arrival"])

    def test_flint_guide_prefers_nearest_open_region(self):
        traveler, westerner = [self.send("join", name=name)["token"] for name in ("협곡 불씨 주민", "서쪽 불씨 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(traveler, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                  "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀")
        self.move(westerner, "서쪽 오솔길", "소나무 숲", "서쪽 돌길")
        trip = {"item": "돌굴 생선구이", "station": "돌굴 쉼터", "method_index": 0}
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        for token, expected_site in ((traveler, "얼음 협곡"), (westerner, "바람 고개")):
            ready = self.send("status", token, recipe_trip=trip)["harvest_route"]
            nearby, remote = [row for row in ready["alternative_sources"] if row["item"] == "부싯돌"]
            self.assertEqual(nearby["place"], expected_site)
            self.assertLess(nearby["steps"], remote["steps"])
            self.assertGreater(nearby["arrival"]["hunger"], remote["arrival"]["hunger"])
        site = "얼음 협곡"
        self.move(traveler, site)
        self.assertEqual(self.send("gather", traveler)["resource_stock"], 1)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        self.send("gather", traveler, expected=400)
        for token in (traveler, westerner):
            winter = self.send("status", token, recipe_trip=trip, harvest_target=site)["harvest_route"]
            self.assertFalse(winter["open"])
            self.assertGreater(winter["changes_at"], time.time())
            self.assertTrue(all(row["item"] != "부싯돌" for row in winter["alternative_sources"]))
            if token == westerner:
                reopening, = winter["reopening_sources"]
                self.assertEqual(reopening, {"item": "부싯돌", "at": winter["changes_at"],
                                              "places": ["바람 고개", "얼음 협곡", "동쪽 돌턱"]})
            else:
                self.assertNotIn("reopening_sources", winter)
            self.assertIsNotNone(winter["station_route"]["route"])
        self.move(traveler, "얼음 골짜기 쉼터")

    def test_snow_recipe_guide_links_payable_quality_exchange(self):
        seller, maker = [self.send("join", name=name)["token"] for name in ("교환 주민", "납품 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (seller, maker):
            self.move(token, "숲")
            for _ in range(4):
                self.send("gather", token)
            self.move(token, "물가")
            self.send("gather", token)
        self.move(seller, "숲", "집", "서쪽 오솔길", "소나무 숲", "서쪽 돌길", "바람 고개")
        for _ in range(2):
            self.send("gather", seller)
        self.move(seller, "돌굴 쉼터")
        self.finish_craft(seller, "cave_fish")
        state = self.send("status", seller)
        market_route = next(row["route"] for row in state["market_routes"] if row["place"] == "장터")
        self.move(seller, *market_route)
        item = "돌굴 생선구이"
        self.send("offer", seller, item="부싯돌", price="가죽")
        self.send("offer", seller, item=item, price="나무")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE offer SET quality=NULL WHERE item=? AND owner=?", (item, seller))
            db.execute("INSERT INTO offer(owner,item,price,quality) VALUES (?,?,?,?)",
                       (seller, item, "나무", 55))
        order, = self.send("post_order", seller, item=item, minimum=85, reward="나무",
                           quantity=1, minutes=10, request_id="snow-exchange")["orders"]
        self.move(maker, "장터")
        accepted, = self.send("accept_order", maker, id=order["id"])["orders"]
        trip = {"recipe_trip": {"item": item, "station": "돌굴 쉼터", "method_index": 0,
                                "order_id": order["id"], "assignment": accepted["assignment"]}}
        self.assertNotIn("exchange_alternatives", self.send("status", maker, **trip)["harvest_route"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        self.move(maker, "물가")
        guide = self.send("status", maker, **trip)["harvest_route"]
        self.assertEqual(guide["held_materials"], {"나무": 4, "생선": 1, "부싯돌": 0})
        prepared, raw = guide["exchange_alternatives"]
        listed_qualities = sorted(row["quality"] for row in self.send("status", seller)["offers"]
                                  if row["item"] == item)
        self.assertEqual(listed_qualities, [55, 85])
        self.assertEqual((prepared["item"], prepared["quality"], prepared["can_pay"], prepared["route"]),
                         (item, 85, True, ["장터"]))
        self.assertEqual((raw["item"], raw["can_pay"]), ("부싯돌", False))
        self.move(maker, *prepared["route"])
        result = self.send("buy", maker, id=prepared["id"], **trip)["harvest_route"]
        self.assertEqual(result["delivery_route"]["id"], order["id"])
        self.assertFalse(any(offer["id"] == prepared["id"] for offer in result["exchange_alternatives"]))
        self.send("deliver_order", maker, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(self.send("status", seller)["player"]["quality"][item], [85])

    def test_northeast_flint_feeds_western_craft_and_central_delivery(self):
        owner, traveler = [self.send("join", name=name)["token"] for name in ("횡단 의뢰자", "횡단 조리자")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token, wood in ((owner, 1), (traveler, 5)):
            self.move(token, "숲")
            for _ in range(wood):
                self.send("gather", token)
            self.move(token, "물가")
            if token == traveler:
                self.send("gather", token)
                self.send("gather", token)
            self.move(token, "장터")
        item = "돌굴 생선구이"
        order, = self.send("post_order", owner, item=item, minimum=85, reward="나무",
                           quantity=1, minutes=10, request_id="valley-west-craft")["orders"]
        accepted, = self.send("accept_order", traveler, id=order["id"])["orders"]
        station, source = "돌굴 쉼터", "얼음 협곡"
        trip = {"recipe_trip": {"item": item, "station": station, "method_index": 0,
                               "order_id": order["id"], "assignment": accepted["assignment"]},
                "harvest_target": source}
        self.move(traveler, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                  "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        harvest = self.send("status", traveler, **trip)["harvest_route"]
        self.assertEqual(harvest["route"], [source])
        self.move(traveler, *harvest["route"])
        collected = self.send("gather", traveler, **trip)["harvest_route"]
        self.assertEqual(collected["missing_materials"], {})
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        self.move(traveler, "얼음 골짜기 쉼터")
        winter = self.send("status", traveler, **trip)["harvest_route"]
        self.assertFalse(winter["open"])
        path = winter["station_route"]["route"]
        self.assertIn("눈길 우회로", path)
        self.assertNotIn("바람 고개", path)
        for step in path:
            state = self.send("move", traveler, place=step, **trip)
            if state["shelter"] and state["player"]["warmth"] <= 40:
                self.send("warm_up", traveler, **trip)
        available = self.send("status", traveler, **trip)
        self.assertEqual(available["harvest_route"]["station_method"], "cave_fish")
        self.assertGreater(available["player"]["warmth"], 0)
        self.finish_craft(traveler, "cave_fish")
        return_path = self.send("status", traveler, **trip)["harvest_route"]["delivery_route"]["route"]
        self.move(traveler, *return_path)
        self.send("deliver_order", traveler, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(self.send("status", owner)["player"]["quality"][item], [85])
        self.assertFalse(self.send("status", traveler)["player"]["quality"].get(item))

    def test_ice_valley_berries_open_in_snow_with_independent_stock(self):
        first, second = [self.send("join", name=name)["token"] for name in ("눈그늘 주민", "열매 주민")]
        site = "눈그늘 열매터"
        for token in (first, second):
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                      "얼음 골짜기 어귀", "눈길 우회로", "얼음 골짜기 쉼터", site)
        with sqlite3.connect(self.db) as db:
            started = int(time.time()) - 1805
            db.execute("UPDATE world SET started_at=?", (started,))
        guide = self.send("status", first, harvest_target=site)["harvest_route"]
        self.assertEqual((guide["open"], guide["changes_at"]), (False, started + 2700))
        self.send("gather", first, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        with ThreadPoolExecutor(max_workers=2) as pool:
            picks = list(pool.map(lambda token: self.send("gather", token), (first, second)))
        self.assertEqual(sorted(pick["resource_stock"] for pick in picks), [0, 1])
        self.send("gather", first, expected=400)
        self.stop_server(self.process)
        self.start_server()
        empty = self.send("status", second, harvest_target=site)["harvest_route"]
        self.assertEqual((empty["stock"], empty["route"]), (0, []))
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (int(time.time()) - 1, site))
            self.assertIsNone(db.execute("SELECT stock FROM resource_stock WHERE place='서리 전망대'").fetchone())
        self.assertEqual(self.send("gather", second)["player"]["bag"]["서리 열매"], 2)
        self.move(second, "얼음 골짜기 쉼터")

    def test_highland_berries_share_stock_and_regrow_next_frost(self):
        pickers = [self.send("join", name=name)["token"] for name in ("열매 주민", "이웃 주민")]
        for token in pickers:
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "서리 전망대")
        first, second = pickers
        self.send("gather", first, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        self.assertEqual(self.send("gather", first)["resource_stock"], 1)
        self.assertEqual(self.send("gather", second)["resource_stock"], 0)
        self.send("gather", first, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        site = "서리 전망대"
        closed = self.send("status", first, harvest_target=site)["harvest_route"]
        self.assertFalse(closed["open"])
        self.assertGreater(closed["changes_at"], time.time())
        self.send("gather", second, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 5405,))
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (int(time.time())-1, site))
        reopened = self.send("status", second, harvest_target=site)["harvest_route"]
        self.assertEqual((reopened["open"], reopened["stock"]), (True, 1))
        gathered = self.send("gather", second)
        self.assertEqual(gathered["player"]["bag"]["서리 열매"], 2)
        ate = self.send("eat", second, item="서리 열매")
        self.assertEqual(ate["player"]["hunger"], min(100, gathered["player"]["hunger"] + 14))
        self.assertEqual(ate["player"]["bag"]["서리 열매"], 1)

    def test_redirected_berry_trip_offers_food_only_to_resident_at_risk(self):
        traveler, neighbor = [self.send("join", name=name)["token"] for name in ("보급 필요 주민", "이웃 원정 주민")]
        station, site = "얼음 골짜기 쉼터", "눈그늘 열매터"
        for token in (traveler, neighbor):
            self.move(token, "숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                      "얼음 골짜기 어귀", "눈길 우회로", station)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
            db.execute("UPDATE player SET hunger=2,bag=? WHERE token=?",
                       (json.dumps({"나무": 1, "산밤": 1}), traveler))
        trip = {"recipe_trip": {"item": "서리 열매차", "station": station, "method_index": 0}}
        for token in (traveler, neighbor):
            guide = self.send("status", token, harvest_target="서리 전망대", **trip)["harvest_route"]
            self.assertEqual((guide["redirected_from"], guide["route"]), ("서리 전망대", [site]))
            if token == traveler:
                self.assertEqual(guide["arrival"]["hunger"], 0)
                self.assertEqual(guide["recovery"], [{"command": "eat", "item": "산밤"}])
            else:
                self.assertNotIn("recovery", guide)
        fed = self.send("eat", traveler, item="산밤", harvest_target=site, **trip)["harvest_route"]
        self.assertGreater(fed["arrival"]["hunger"], 0)
        self.assertNotIn("recovery", fed)
        reached = self.send("move", traveler, place=site, harvest_target=site, **trip)
        self.assertEqual(reached["player"]["hunger"], fed["arrival"]["hunger"])

    def test_contended_snow_berries_keep_regrowth_and_exchange_guidance(self):
        seller, traveler = [self.send("join", name=name)["token"] for name in ("열매 상인", "늦은 채집 주민")]
        rival = self.send("join", name="먼저 교환한 주민")["token"]
        station, site = "얼음 골짜기 쉼터", "눈그늘 열매터"
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (seller, traveler, rival):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소")
            if token != rival:
                self.move(token, "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                          "얼음 골짜기 어귀", "눈길 우회로", station)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        trip = {"recipe_trip": {"item": "서리 열매차", "station": station, "method_index": 0},
                "harvest_target": site}
        self.assertEqual(self.send("status", traveler, **trip)["harvest_route"]["stock"], 2)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=? WHERE token=?",
                       (json.dumps({"나무": 1, "산밤": 1}), traveler))
            db.execute("UPDATE player SET bag=? WHERE token=?", (json.dumps({"산밤": 1}), rival))
        self.move(seller, site)
        for _ in range(2):
            self.send("gather", seller)
        self.move(seller, station, "눈길 우회로", "얼음 골짜기 어귀", "고지대 쉼터",
                  "고지대 굽잇길", "고지대 돌계단", "언덕 교역소")
        self.send("offer", seller, item="서리 열매", price="나무")
        self.send("offer", seller, item="서리 열매", price="산밤")
        refreshed = self.send("status", traveler, **trip)["harvest_route"]
        self.assertEqual((refreshed["open"], refreshed["stock"], refreshed["route"]), (True, 0, [site]))
        self.assertGreater(refreshed["regrow_at"], time.time())
        self.assertNotIn("reopening_sources", refreshed)
        offer, short = refreshed["exchange_alternatives"]
        self.assertEqual((offer["price"], offer["remaining_materials"]), ("산밤", {}))
        self.assertEqual((short["price"], short["remaining_materials"]), ("나무", {"나무": 1}))
        self.assertEqual((offer["item"], offer["market"], offer["can_pay"]), ("서리 열매", "언덕 교역소", True))
        self.move(traveler, *offer["route"])
        self.send("buy", rival, id=offer["id"])
        self.send("buy", traveler, id=offer["id"], expected=400, **trip)
        state = self.send("status", traveler, **trip)
        remaining, = state["harvest_route"]["exchange_alternatives"]
        self.assertEqual(remaining["id"], short["id"])
        self.assertEqual(state["player"]["bag"], {"나무": 1, "산밤": 1})
        self.send("buy", traveler, id=remaining["id"], **trip)
        self.assertEqual(self.send("status", traveler, **trip)["harvest_route"]["missing_materials"], {"나무": 1})

    def test_return_to_valley_kitchen_protects_collected_berry(self):
        token = self.send("join", name="골짜기 왕복 주민")["token"]
        station, site = "얼음 골짜기 쉼터", "눈그늘 열매터"
        self.move(token, "숲")
        self.send("gather", token)
        self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                  "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                  "얼음 골짜기 어귀", "눈길 우회로", station, site)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
            db.execute("UPDATE player SET hunger=2 WHERE token=?", (token,))
        trip = {"recipe_trip": {"item": "서리 열매차", "station": station, "method_index": 0},
                "harvest_target": site}
        gathered = self.send("gather", token, **trip)["harvest_route"]
        self.assertFalse(gathered["missing_materials"])
        self.assertEqual(gathered["station_route"]["arrival"]["hunger"], 0)
        self.assertNotIn("recovery", gathered["station_route"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=? WHERE token=?",
                       (json.dumps({"나무": 1, "서리 열매": 1, "산밤": 1}), token))
        supplied = self.send("status", token, **trip)["harvest_route"]["station_route"]
        self.assertEqual(supplied["recovery"], [{"command": "eat", "item": "산밤"}])
        fed = self.send("eat", token, item="산밤", **trip)["harvest_route"]["station_route"]
        arrived = self.send("move", token, place=station, **trip)
        self.assertEqual(fed["arrival"], {stat: arrived["player"][stat] for stat in ("warmth", "hunger")})
        self.assertEqual(self.finish_craft(token, "frost_berry_tea")["player"]["quality"]["서리 열매차"], [85])

    def test_valley_snow_tea_settles_highland_quality_order(self):
        owner, brewer = [self.send("join", name=name)["token"] for name in ("언덕 주문 주민", "골짜기 조리 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (owner, brewer):
            self.move(token, "숲")
            for _ in range(3):
                self.send("gather", token)
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소")
        item, station, site = "서리 열매차", "얼음 골짜기 쉼터", "눈그늘 열매터"
        order, = self.send("post_order", owner, item=item, minimum=85, reward="나무",
                           quantity=1, minutes=10, request_id="valley-snow-tea")["orders"]
        accepted, = self.send("accept_order", brewer, id=order["id"])["orders"]
        trip = {"recipe_trip": {"item": item, "station": station, "method_index": 0,
                                "order_id": order["id"], "assignment": accepted["assignment"]}}
        self.move(brewer, "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                  "얼음 골짜기 어귀", "눈길 우회로", station)
        selected = {**trip, "harvest_target": "서리 전망대"}
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        first_frost = self.send("status", brewer, **selected)["harvest_route"]
        self.assertEqual(first_frost["place"], "서리 전망대")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        east = {**trip["recipe_trip"], "station": "동쪽 돌담 쉼터"}
        blocked = self.send("status", brewer, recipe_trip=east, harvest_target="동쪽 서리 덤불")["harvest_route"]
        self.assertIsNone(blocked["station_route"]["route"])
        self.assertEqual(blocked["station_route"]["alternatives"][0], {"place": station, "route": []})
        highland = blocked["station_route"]["alternatives"][1]
        self.assertEqual(highland["route"][-1], "고지대 쉼터")
        self.assertEqual(blocked["place"], site)
        self.assertEqual(blocked["redirected_from"], "동쪽 서리 덤불")
        self.assertNotIn("redirected_reopens_at", blocked)
        self.assertTrue(blocked["redirected_requires_early_entry"])
        self.assertEqual(blocked["craft_deadline"], order["deadline"])
        guide = self.send("status", brewer, **selected)["harvest_route"]
        self.assertEqual((guide["redirected_from"], guide["place"], guide["route"]),
                         ("서리 전망대", site, [site]))
        self.assertGreater(guide["redirected_reopens_at"], order["deadline"])
        self.assertTrue(guide["redirected_misses_deadline"])
        self.assertEqual(guide["craft_deadline"], order["deadline"])
        arrived = self.send("move", brewer, place=site, harvest_target=site, **trip)
        self.assertEqual(guide["arrival"], {key: arrived["player"][key] for key in ("warmth", "hunger")})
        self.send("gather", brewer)
        self.send("craft", brewer, method="frost_berry_tea", expected=400)
        self.move(brewer, station)
        self.send("warm_up", brewer)
        self.assertEqual(self.finish_craft(brewer, "frost_berry_tea")["player"]["quality"][item], [85])
        delivery = self.send("status", brewer, **trip)["harvest_route"]["delivery_route"]
        self.assertEqual(delivery["market"], "언덕 교역소")
        self.move(brewer, *delivery["route"])
        self.send("deliver_order", brewer, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(self.send("status", owner)["player"]["quality"][item], [85])

    def test_pending_cave_order_forecasts_new_cost_on_same_route(self):
        owner, maker = [self.send("join", name=name)["token"] for name in ("동일 경로 의뢰자", "동일 경로 제작자")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(owner, "숲")
        self.send("gather", owner)
        self.move(owner, "물가", "장터")
        self.move(maker, "숲")
        self.send("gather", maker)
        self.move(maker, "물가")
        self.send("gather", maker)
        self.move(maker, "장터")
        item, station = "돌굴 생선구이", "돌굴 쉼터"
        order, = self.send("post_order", owner, item=item, minimum=85, reward="나무",
                           quantity=1, minutes=10, request_id="same-path-cost")["orders"]
        accepted, = self.send("accept_order", maker, id=order["id"])["orders"]
        self.move(maker, "물가", "숲", "집", "서쪽 오솔길", "소나무 숲", "서쪽 돌길", "바람 고개")
        self.send("gather", maker)
        self.move(maker, station)
        trip = {"recipe_trip": {"item": item, "station": station, "method_index": 0,
                                "order_id": order["id"], "assignment": accepted["assignment"]}}
        self.send("craft", maker, method="cave_fish", **trip)
        with sqlite3.connect(self.db) as db:
            now = int(time.time())
            db.execute("UPDATE world SET started_at=?", (now - 870,))
            db.execute("UPDATE craft_job SET ready_at=? WHERE token=?", (now + 60, maker))
        state = self.send("status", maker, **trip)
        current = next(row for row in state["market_routes"] if row["place"] == "장터")
        forecast = state["harvest_route"]["craft_departure"]
        self.assertEqual((forecast["weather"], forecast["route"]), ("찬비", current["route"]))
        self.assertLess(forecast["arrival"]["warmth"], current["arrival"]["warmth"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 905,))
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (maker,))
        ready = self.send("collect_craft", maker, **trip)["harvest_route"]["delivery_route"]
        self.assertEqual((ready["route"], ready["arrival"]), (forecast["route"], forecast["arrival"]))
        self.move(maker, *ready["route"])
        self.send("deliver_order", maker, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(self.send("status", owner)["player"]["quality"][item], [85])

    def test_highland_tea_quality_order_and_warmth(self):
        owner, brewer = [self.send("join", name=name)["token"] for name in ("열매차 의뢰자", "열매차 조리자")]
        for token in (owner, brewer):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소")
        item = "서리 열매차"
        posted = self.send("post_order", owner, item=item, minimum=85, reward="나무",
                           quantity=1, minutes=10, request_id="highland-tea")
        order, = posted["orders"]
        self.assertEqual(posted["order_recipes"][item][0]["places"],
                         ["고지대 쉼터", "얼음 골짜기 쉼터", "동쪽 돌담 쉼터"])
        accepted, = self.send("accept_order", brewer, id=order["id"])["orders"]
        self.send("craft", brewer, method="frost_berry_tea", expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        self.move(brewer, "고지대 돌계단", "서리 전망대")
        self.send("gather", brewer)
        self.move(brewer, "고지대 쉼터")
        prepared = self.finish_craft(brewer, "frost_berry_tea")
        self.assertEqual(prepared["player"]["quality"][item], [85])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        self.move(brewer, "고지대 굽잇길", "고지대 돌계단", "언덕 교역소")
        self.send("deliver_order", brewer, id=order["id"], assignment=accepted["assignment"])
        self.move(owner, "고지대 돌계단")
        before = self.send("status", owner)["player"]
        after = self.send("eat", owner, item=item)["player"]
        self.assertEqual(after["hunger"], min(100, before["hunger"] + 20))
        self.assertEqual(after["warmth"], min(100, before["warmth"] + 22))

    def test_central_order_guides_two_tea_batch_from_highlands(self):
        owner, brewer = [self.send("join", name=name)["token"] for name in ("중앙 의뢰자", "원정 조리자")]
        for token in (owner, brewer):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "장터")
        item = "서리 열매차"
        order, = self.send("post_order", owner, item=item, minimum=85, reward="나무",
                           quantity=2, minutes=10, request_id="central-two-teas")["orders"]
        accepted, = self.send("accept_order", brewer, id=order["id"])["orders"]
        request = {"recipe_trip": {"item": item, "station": "고지대 쉼터", "method_index": 0},
                   "harvest_target": "서리 전망대"}
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        initial = self.send("status", brewer, **request)["harvest_route"]
        self.assertEqual(initial["craft_goal"], {"id": order["id"], "remaining": 2, "batch": 2})
        self.assertEqual(initial["missing_materials"], {"나무": 1, "서리 열매": 2})
        self.assertNotIn("craft_goal", self.send("status", owner, **request)["harvest_route"])
        self.move(brewer, "물가", "숲")
        self.send("gather", brewer)
        self.move(brewer, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                  "언덕 교역소", "고지대 돌계단", "서리 전망대")
        first = self.send("gather", brewer, **request)["harvest_route"]
        self.assertEqual(first["missing_materials"], {"서리 열매": 1})
        last = self.send("gather", brewer, **request)["harvest_route"]
        self.assertEqual(last["missing_materials"], {})
        station_trip = {**request, "harvest_target": None}
        direct = self.send("status", brewer, **station_trip)["harvest_route"]
        self.assertNotIn("place", direct)
        self.assertEqual(direct["missing_materials"], {})
        self.assertEqual(direct["station_route"], last["station_route"])
        self.assertIsNone(self.send("status", brewer, harvest_target=None, recipe_trip=None)["harvest_route"])
        self.move(brewer, *direct["station_route"]["route"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2694,))
        ready = self.send("status", brewer, **station_trip)["harvest_route"]
        forecast = ready["craft_departure"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET warmth=25,hunger=10,bag=? WHERE token=?",
                       (json.dumps({"나무": 2, "서리 열매": 2, "산밤": 1}), brewer))
            db.execute("INSERT INTO regional_firewood(place,day,wood) VALUES ('고지대 쉼터',3,1)")
        risk = self.send("status", brewer, **station_trip)["harvest_route"]
        self.assertEqual(risk["craft_departure"]["arrival"], {"warmth": 0, "hunger": 0})
        self.assertEqual(risk["craft_departure"]["recovery"], [
            {"command": "use_shared_fire"}, {"command": "eat", "item": "산밤"},
        ])
        warmed = self.send("use_shared_fire", brewer, **station_trip)
        self.assertEqual(warmed["player"]["warmth"], 60)
        fed = self.send("eat", brewer, item="산밤", **station_trip)
        self.assertEqual(fed["player"]["hunger"], 30)
        self.assertNotIn("recovery", fed["harvest_route"]["craft_departure"])
        self.assertEqual(fed["player"]["bag"]["서리 열매"], 2)
        forecast = fed["harvest_route"]["craft_departure"]
        self.assertEqual((forecast["market"], forecast["weather"]), ("장터", "폭설"))
        self.assertEqual(forecast["route"][0], "고지대 굽잇길")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE commission SET deadline=? WHERE id=?", (int(time.time()) + 4, order["id"]))
        late = self.send("status", brewer, **station_trip)["harvest_route"]
        self.assertTrue(late["craft_late"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE commission SET deadline=? WHERE id=?", (order["deadline"], order["id"]))
        started = self.send("craft", brewer, method=ready["station_method"],
                            quantity=ready["craft_goal"]["batch"], **station_trip)
        self.assertEqual(started["craft_job"]["quantity"], 2)
        self.assertEqual(started["harvest_route"]["craft_departure"], forecast)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (brewer,))
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        result = self.send("collect_craft", brewer, **request)
        self.assertEqual(result["player"]["quality"][item], [85, 85])
        guide = result["harvest_route"]
        self.assertNotIn("craft_goal", guide)
        delivery = guide["delivery_route"]
        self.assertEqual(delivery["market"], "장터")
        self.assertEqual(delivery["route"], forecast["route"])
        self.assertEqual(delivery["arrival"], forecast["arrival"])
        self.move(brewer, *delivery["route"])
        arrival = self.send("status", brewer)["player"]
        self.assertEqual({stat: arrival[stat] for stat in ("warmth", "hunger")}, forecast["arrival"])
        self.send("deliver_order", brewer, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(self.send("status", owner)["player"]["quality"][item], [85, 85])
        self.assertEqual(self.send("status", brewer)["player"]["bag"]["나무"], 1)

    def test_highland_order_resumes_after_partial_batch_and_regrowth(self):
        owner, brewer = [self.send("join", name=name)["token"] for name in ("재생 의뢰자", "재생 조리자")]
        for token in (owner, brewer):
            self.move(token, "숲")
            for _ in range(3 if token == brewer else 1):
                self.send("gather", token)
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소")
        item = "서리 열매차"
        order, = self.send("post_order", owner, item=item, minimum=85, reward="나무",
                           quantity=3, minutes=10, request_id="regrowth-teas")["orders"]
        accepted, = self.send("accept_order", brewer, id=order["id"])["orders"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        source, station = "서리 전망대", "고지대 쉼터"
        trip = {"recipe_trip": {"item": item, "station": station, "method_index": 0},
                "harvest_target": source}
        self.move(brewer, "고지대 돌계단", source)
        self.send("gather", brewer)
        depleted = self.send("gather", brewer, **trip)["harvest_route"]
        self.assertEqual(depleted["stock"], 0)
        self.assertGreater(depleted["regrow_at"], time.time())
        self.assertEqual(depleted["missing_materials"], {"서리 열매": 1})
        self.move(brewer, station)
        ready = self.send("status", brewer, **trip)
        method = ready["harvest_route"]["station_method"]
        self.assertEqual(ready["harvest_route"]["craft_goal"]["batch"], 3)
        self.assertEqual(ready["craft_capacity"][method]["maximum"], 2)
        started = self.send("craft", brewer, method=method, quantity=2, **trip)
        working = started["harvest_route"]
        self.assertEqual(working["craft_goal"],
                         {"id": order["id"], "remaining": 1, "batch": 1, "in_progress": 2})
        self.assertEqual(working["missing_materials"], {"서리 열매": 1})
        cancelled = self.send("cancel_craft", brewer, job_id=started["craft_job"]["job_id"], **trip)
        self.assertEqual(cancelled["harvest_route"]["craft_goal"], ready["harvest_route"]["craft_goal"])
        self.assertEqual(cancelled["harvest_route"]["missing_materials"], {"서리 열매": 1})
        self.send("craft", brewer, method=method, quantity=2, **trip)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (brewer,))
        partial = self.send("collect_craft", brewer, **trip)["harvest_route"]
        self.assertEqual(partial["craft_goal"], {"id": order["id"], "remaining": 1, "batch": 1})
        self.assertNotIn("delivery_route", partial)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (int(time.time()) - 1, source))
        self.move(brewer, source)
        self.send("gather", brewer)
        self.move(brewer, station)
        final_batch = self.send("craft", brewer, method=method, **trip)["harvest_route"]
        self.assertEqual(final_batch["craft_goal"],
                         {"id": order["id"], "remaining": 0, "batch": 0, "in_progress": 1})
        self.assertEqual(final_batch["missing_materials"], {})
        self.assertNotIn("delivery_route", final_batch)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (brewer,))
        complete = self.send("collect_craft", brewer, **trip)["harvest_route"]
        self.assertNotIn("craft_goal", complete)
        self.move(brewer, *complete["delivery_route"]["route"])
        self.send("deliver_order", brewer, id=order["id"], assignment=accepted["assignment"])
        self.assertEqual(self.send("status", owner)["player"]["quality"][item], [85, 85, 85])

    def test_highland_shared_fire_is_local_and_once_per_resident(self):
        donor, traveler, central = [
            self.send("join", name=name)["token"] for name in ("땔감 기여자", "고지대 여행자", "중앙 주민")
        ]
        for token in (donor, traveler):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                      "언덕 교역소", "고지대 돌계단")
        self.send("move", donor, place="고지대 굽잇길")
        self.send("move", donor, place="고지대 쉼터")
        self.move(central, "숲", "모닥불")
        self.send("donate_firewood", donor, expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        self.move(traveler, "고지대 굽잇길", "고지대 쉼터")
        donated = self.send("donate_firewood", donor)["community_fire"]
        self.assertEqual(donated["wood"], 1)
        before = self.send("status", traveler)
        self.assertEqual(before["community_fire"]["wood"], 1)
        warmed = self.send("use_shared_fire", traveler)
        self.assertTrue(warmed["community_fire"]["used"])
        self.assertEqual(warmed["community_fire"]["wood"], 0)
        self.assertEqual(warmed["player"]["warmth"], min(100, before["player"]["warmth"] + 35))
        self.assertEqual(warmed["player"]["bag"]["나무"], 1)
        self.send("donate_firewood", traveler)
        self.send("use_shared_fire", traveler, expected=400)
        self.assertEqual(self.send("status", donor)["community_fire"]["wood"], 1)
        self.assertEqual(self.send("status", central)["community_fire"]["wood"], 0)

    def test_delivery_guide_compares_reachable_and_closed_markets(self):
        owner, brewer = [self.send("join", name=name)["token"] for name in ("교역소 의뢰자", "여행 조리자")]
        for token in (owner, brewer):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소")
        item = "서리 열매차"
        hill, = self.send("post_order", owner, item=item, minimum=85, reward="나무",
                          quantity=1, minutes=5, request_id="hill-tea")["orders"]
        self.send("accept_order", brewer, id=hill["id"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        self.move(brewer, "고지대 돌계단", "서리 전망대")
        self.send("gather", brewer)
        self.move(brewer, "고지대 쉼터")
        self.finish_craft(brewer, "frost_berry_tea")
        self.move(brewer, "고지대 굽잇길", "고지대 돌계단", "언덕 교역소")
        for token in (owner, brewer):
            self.move(token, "언덕 마을", "북쪽 강다리", "가마", "북쪽 강둑", "물가", "숲")
            if token == owner:
                self.send("gather", owner)
            self.move(token, "물가", "장터")
        village, = self.send("post_order", owner, item=item, minimum=85, reward="나무",
                             quantity=1, minutes=10, request_id="village-tea")["orders"]
        accepted = self.send("accept_order", brewer, id=village["id"])["orders"][0]
        request = {"recipe_trip": {"item": item, "station": "고지대 쉼터", "method_index": 0},
                   "harvest_target": "서리 전망대"}
        guide = self.send("status", brewer, **request)["harvest_route"]
        self.assertEqual(guide["delivery_route"]["id"], hill["id"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET hunger=1 WHERE token=?", (brewer,))
            raw, = db.execute("SELECT bag FROM player WHERE token=?", (brewer,)).fetchone()
            bag = json.loads(raw)
            bag["산밤"] = 1
            db.execute("UPDATE player SET bag=? WHERE token=?", (json.dumps(bag), brewer))
        risk = self.send("status", brewer, **request)["harvest_route"]
        self.assertEqual(risk["delivery_route"]["recovery"], [{"command": "eat", "item": "산밤"}])
        nearby, = risk["delivery_alternatives"]
        self.assertEqual(nearby["id"], village["id"])
        self.assertNotIn("recovery", nearby)
        recovered = self.send("eat", brewer, item="산밤", **request)["harvest_route"]
        self.assertNotIn("recovery", recovered["delivery_route"])
        pinned = {**request, "recipe_trip": {**request["recipe_trip"], "order_id": village["id"],
                                           "assignment": accepted["assignment"]}}
        chosen = self.send("status", brewer, **pinned)["harvest_route"]
        self.assertEqual(chosen["delivery_route"]["id"], village["id"])
        self.assertNotIn("delivery_alternatives", chosen)
        self.assertIsNone(self.send("status", owner, **pinned)["harvest_route"])
        self.send("release_order", brewer, id=village["id"], assignment=accepted["assignment"])
        self.send("accept_order", brewer, id=village["id"])
        self.assertIsNone(self.send("status", brewer, **pinned)["harvest_route"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 905,))
        rain = self.send("status", brewer, **request)["harvest_route"]
        self.assertEqual(rain["delivery_route"]["id"], village["id"])
        self.assertEqual(rain["delivery_route"]["route"], [])
        closed, = rain["delivery_alternatives"]
        self.assertEqual(closed["id"], hill["id"])
        self.assertIsNone(closed["route"])
        self.assertGreater(closed["reopens_at"], closed["deadline"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE commission SET deadline=? WHERE id=?", (int(time.time()) - 1, hill["id"]))
        with ThreadPoolExecutor(max_workers=2) as pool:
            requester = pool.submit(self.send, "status", owner)
            supplier = pool.submit(self.send, "status", brewer, **request)
            owner_view, brewer_view = requester.result(), supplier.result()
        for view in (owner_view, brewer_view):
            expired = next(order for order in view["orders"] if order["id"] == hill["id"])
            self.assertEqual(expired["status"], "expired")
        self.assertEqual(owner_view["player"]["bag"]["나무"], 1)
        self.assertEqual(self.send("status", owner)["player"]["bag"]["나무"], 1)
        self.assertEqual(brewer_view["player"]["quality"][item], [85])
        self.assertNotIn("delivery_alternatives", brewer_view["harvest_route"])
        self.assertEqual(brewer_view["harvest_route"]["delivery_route"]["id"], village["id"])


    def test_western_roe_deer_moves_between_sites_and_observations_are_private(self):
        watcher, neighbor = [self.send("join", name=name)["token"] for name in ("관찰 주민", "이웃 주민")]
        for token in (watcher, neighbor):
            self.move(token, "서쪽 오솔길", "소나무 숲", "서쪽 바람막이")
        self.move(neighbor, "마른 가지터")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
        visible = self.send("status", watcher)["wildlife"]
        self.assertEqual([row["species"] for row in visible], ["노루"])
        self.assertGreater(visible[0]["moves_at"], int(time.time()))
        self.send("observe_wildlife", neighbor, species="노루", expected=400)
        recorded = self.send("observe_wildlife", watcher, species="노루")["wildlife_journal"]
        self.assertEqual([(row["day"], row["species"], row["place"]) for row in recorded],
                         [(3, "노루", "서쪽 바람막이")])
        self.assertEqual(self.send("status", neighbor)["wildlife_journal"], [])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1895,))
        self.send("observe_wildlife", watcher, species="노루", expected=400)
        sighting = self.send("observe_wildlife", neighbor, species="노루")["wildlife_journal"]
        self.assertEqual(sighting[0]["place"], "마른 가지터")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
        self.stop_server(self.process)
        self.start_server()
        obscured = self.send("status", neighbor)
        self.assertEqual(obscured["wildlife"], [])
        self.assertEqual(obscured["wildlife_journal"], sighting)
        self.assertEqual(self.send("status", watcher)["wildlife_journal"], recorded)

    def test_shelter_route_avoids_closed_mountain_entry(self):
        token = self.send("join", name="대피 주민")["token"]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        self.move(token, "숲", "물가", "가죽집", "산길 어귀", "능선", "밤나무 골짜기")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 2705,))
        view = self.send("status", token)
        self.assertEqual(view["shelter_route"], ["능선", "산속 쉼터"])
        self.assertEqual(view["shelter_cost"], {"hunger": 4, "warmth": 24})
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET footwear='방한화' WHERE token=?", (token,))
        self.stop_server(self.process)
        with sqlite3.connect(self.db) as db:
            db.execute("ALTER TABLE player DROP COLUMN footwear_condition")
            db.execute("ALTER TABLE player DROP COLUMN stowed_footwear")
        self.start_server()
        self.assertEqual(self.send("status", token)["player"]["footwear_condition"], 100)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET footwear_condition=10 WHERE token=?", (token,))
        equipped = self.send("status", token)
        self.assertEqual(equipped["shelter_cost"], {"hunger": 4, "warmth": 21})
        self.assertIsNone(view["repair_route"])
        repair = equipped["repair_route"]
        self.assertEqual(repair["route"], ["능선", "산길 어귀", "가죽집", "재봉 작업대"])
        self.assertEqual(repair["cost"], {"hunger": 8, "warmth": 39})
        self.assertEqual(repair["arrival"]["warmth"], equipped["player"]["warmth"] - 39)

        step = self.send("move", token, place=view["shelter_route"][0])
        self.assertNotIn("밤나무 골짜기", step["destinations"])
        next_step, = step["shelter_route"]
        at_shelter = self.send("move", token, place=next_step)
        self.assertEqual(at_shelter["place"], "산속 쉼터")
        self.assertEqual(at_shelter["shelter_route"], [])
        self.assertEqual(equipped["player"]["warmth"] - at_shelter["player"]["warmth"], 21)
        self.assertEqual(at_shelter["player"]["footwear_condition"], 0)
        self.assertEqual(equipped["player"]["hunger"] - at_shelter["player"]["hunger"], 4)

    def test_hill_village_bridge_rain_approach_and_egress(self):
        hiker, walker = [self.send("join", name=name)["token"] for name in ("언덕 주민", "다리 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token in (hiker, walker):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "가죽집", "가마")
        self.move(hiker, "북쪽 강다리", "언덕 마을")
        self.assertTrue(self.send("status", hiker)["shelter"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 905,))
            db.execute("UPDATE player SET warmth=60 WHERE token=?", (hiker,))
        closed = self.send("status", walker)
        self.assertNotIn("북쪽 강다리", closed["destinations"])
        self.assertNotIn("북쪽 강다리", closed["shelter_route"])
        self.send("move", walker, place="북쪽 강다리", expected=400)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", hiker)["place"], "언덕 마을")
        self.assertEqual(self.send("warm_up", hiker)["player"]["warmth"], 100)
        self.move(hiker, "북쪽 강다리", "가마")
        self.send("move", hiker, place="북쪽 강다리", expected=400)

    def test_hill_tea_is_orderable_and_warms_a_fed_resident(self):
        brewer, guest = [self.send("join", name=name)["token"] for name in ("언덕 찻집", "찬바람 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        for token in (brewer, guest):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "장터")
        self.move(brewer, "물가", "숲")
        self.send("gather", brewer)
        self.move(brewer, "물가", "장터")
        order = self.send("post_order", guest, item="향풀차", reward="나무", quantity=1,
                          minimum=90, minutes=30, request_id="hill-tea")["orders"][0]["id"]
        self.send("accept_order", brewer, id=order)
        self.move(brewer, "재봉 작업대", "가죽집", "가마", "북쪽 강다리", "언덕 마을", "언덕 향풀밭")
        gathered = self.send("gather", brewer)
        self.assertEqual((gathered["resource"], gathered["resource_stock"]), ("향풀", 2))
        self.send("gather", brewer)
        self.send("gather", brewer)
        self.move(brewer, "언덕 마을")
        self.send("craft", brewer, method="hill_tea_rich", expected=400)
        tea = self.finish_craft(brewer, "hill_tea")["player"]
        self.assertEqual(tea["quality"]["향풀차"], [80])
        rich = self.finish_craft(brewer, "hill_tea_rich")["player"]
        self.assertEqual(rich["quality"]["향풀차"], [80, 90])
        self.assertEqual(rich["cook_xp"], 3)
        self.move(brewer, "북쪽 강다리", "가마", "가죽집", "재봉 작업대", "장터")
        delivered = self.send("deliver_order", brewer, id=order)
        self.assertEqual(delivered["player"]["quality"]["향풀차"], [80])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET warmth=50 WHERE token=?", (brewer,))
        self.assertEqual(self.send("eat", brewer, item="향풀차")["player"]["warmth"], 75)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET hunger=100,warmth=50 WHERE token=?", (guest,))
        drank = self.send("eat", guest, item="향풀차")["player"]
        self.assertEqual((drank["hunger"], drank["warmth"], drank["bag"]["향풀차"]), (100, 85, 0))

    def test_offer_stamp_tracks_market_transactions_and_restart(self):
        seller, buyer = [self.send("join", name=name)["token"] for name in ("거래 등록 주민", "거래 조회 주민")]
        self.move(seller, "숲", "물가")
        self.send("gather", seller)
        self.send("gather", seller)
        self.move(seller, "장터")
        self.move(buyer, "숲")
        self.send("gather", buyer)
        self.move(buyer, "물가", "장터")
        initial = self.send("status", buyer)
        small = self.send("status", buyer, offer_stamp=initial["offer_stamp"])
        self.assertTrue(small["offers_unchanged"])
        self.assertNotIn("offers", small)
        for command in ("cancel", "buy"):
            offered = self.send("offer", seller, item="생선", price="나무")
            updated = self.send("status", buyer, offer_stamp=initial["offer_stamp"])
            self.assertEqual(updated["offer_stamp"], offered["offer_stamp"])
            offer, = [row for row in updated["offers"] if row["item"] == "생선"]
            self.assertFalse(offer["mine"])
            actor = seller if command == "cancel" else buyer
            self.send(command, actor, id=offer["id"])
            initial = self.send("status", buyer, offer_stamp=updated["offer_stamp"])
            self.assertNotEqual(initial["offer_stamp"], updated["offer_stamp"])
            self.assertFalse(any(row["item"] == "생선" for row in initial["offers"]))
        self.stop_server(self.process)
        self.start_server()
        self.assertTrue(self.send("status", buyer, offer_stamp=initial["offer_stamp"])["offers_unchanged"])
        self.move(buyer, "공동 창고", "해안 둑", "해안 쉼터", "해안 교역소")
        coastal = self.send("status", buyer, offer_stamp=initial["offer_stamp"])
        self.assertEqual(coastal["offers"], [])
        self.assertNotEqual(coastal["offer_stamp"], initial["offer_stamp"])
        self.assertEqual(self.send("status", buyer)["offers"], [])
        self.send("offer", seller, item="생선", price="나무")
        unchanged_coast = self.send("status", buyer, offer_stamp=coastal["offer_stamp"])
        self.assertTrue(unchanged_coast["offers_unchanged"])
        before = next(row["offers"] for row in coastal["market_routes"] if row["place"] == "장터")
        after = next(row["offers"] for row in unchanged_coast["market_routes"] if row["place"] == "장터")
        self.assertEqual(after, before + 1)

    def test_board_snapshot_stamp_tracks_participation_hidden_and_expiry(self):
        owner, guest = [self.send("join", name=name)["token"] for name in ("작업 주민", "조회 주민")]
        for token in (owner, guest):
            self.move(token, "숲", "물가", "장터")
        number = self.send("board_post", owner, category="공동 작업", title="계단 청소",
                           body="함께 준비합니다.", minutes=30)["board"][0]["id"]
        full = self.send("status", guest)
        self.assertTrue(full["board"])
        small = self.send("status", guest, board_stamp=full["board_stamp"], recipe_stamp=full["recipe_stamp"])
        self.assertTrue(small["board_unchanged"])
        self.assertTrue(small["recipes_unchanged"])
        self.assertNotIn("board", small)
        self.assertNotIn("order_recipes", small)
        self.assertIn("향풀차", self.send("status", guest, recipe_stamp="stale")["order_recipes"])
        joined = self.send("board_join", guest, id=number)
        self.assertNotEqual(joined["board_stamp"], full["board_stamp"])
        updated = self.send("status", guest, board_stamp=full["board_stamp"])
        self.assertTrue(updated["board"][0]["participation"]["joined"])
        stamp = self.send("board_hide", guest, id=number)["board_stamp"]
        self.stop_server(self.process)
        self.start_server()
        self.assertTrue(self.send("status", guest, board_stamp=stamp)["board_unchanged"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE board_notice SET expires_at=0 WHERE id=?", (number,))
        self.assertEqual(self.send("status", guest, board_stamp=stamp)["hidden_board"], [])

    def test_live_backup_preserves_escrow_and_restores_in_separate_server(self):
        requester, maker = [self.send("join", name=name)["token"] for name in ("주문 주민", "제작 주민")]
        self.move(requester, "숲")
        self.send("gather", requester)
        self.move(requester, "물가")
        self.send("gather", requester)
        self.move(requester, "장터")
        self.move(maker, "숲", "물가", "장터")
        order = self.send("post_order", requester, item="산밤 보존식", reward="나무", quantity=1,
                          minimum=80, minutes=30, request_id="backup-order")["orders"][0]["id"]
        source = self.db
        backup = source.with_name("backup.sqlite")
        command = [sys.executable, str(Path(__file__).with_name("server.py")), "--backup", str(backup)]
        env = {**os.environ, "FROST_DB": str(source)}
        saved = subprocess.run(command, env=env, capture_output=True, text=True, timeout=10)
        self.assertEqual(saved.returncode, 0, saved.stderr)
        check = [sys.executable, str(Path(__file__).with_name("server.py")), "--db-check", str(backup)]
        verified = subprocess.run(check, capture_output=True, text=True, timeout=10)
        self.assertEqual(verified.returncode, 0, verified.stderr)
        self.assertTrue(json.loads(verified.stdout)["ok"])
        before = backup.read_bytes()
        refused = subprocess.run(command, env=env, capture_output=True, timeout=10)
        self.assertNotEqual(refused.returncode, 0)
        self.assertEqual(backup.read_bytes(), before)
        self.send("cancel_order", requester, id=order)
        self.assertEqual(self.send("status", requester)["player"]["bag"]["나무"], 1)
        source_offers = self.send("offer", requester, item="생선", price="나무")

        self.db = backup
        self.start_server()
        restored = self.send("status", requester)
        self.assertEqual(restored["player"]["bag"]["나무"], 0)
        self.assertEqual((restored["orders"][0]["id"], restored["orders"][0]["status"]), (order, "open"))
        self.send("offer", requester, item="생선", price="가죽")
        from_backup = self.send("status", maker, offer_stamp=source_offers["offer_stamp"])
        self.assertEqual(from_backup["offer_stamp"].rsplit(":", 1)[0], source_offers["offer_stamp"].rsplit(":", 1)[0])
        self.assertNotEqual(from_backup["offer_stamp"], source_offers["offer_stamp"])
        offer, = [row for row in from_backup["offers"] if row["item"] == "생선"]
        self.assertEqual(offer["price"], "가죽")
        self.send("accept_order", maker, id=order)
        with sqlite3.connect(backup) as db:
            db.execute("UPDATE player SET bag=?,quality=? WHERE token=?", (
                json.dumps({"산밤 보존식": 1}), json.dumps({"산밤 보존식": [80]}), maker))
        paid = self.send("deliver_order", maker, id=order)
        self.assertEqual(paid["player"]["bag"]["나무"], 1)
        self.assertEqual(self.send("status", requester)["player"]["quality"]["산밤 보존식"], [80])
        with sqlite3.connect(source) as db:
            self.assertEqual(db.execute("SELECT status FROM commission WHERE id=?", (order,)).fetchone(),
                             ("cancelled",))

    def test_invalid_action_payload_returns_json_and_retains_state(self):
        token = self.send("join", name="형식 확인 주민")["token"]
        self.move(token, "숲")
        self.send("gather", token)
        before = self.send("status", token)["player"]
        for body in (b"{", b"[]", b'{"command":[]}', b'{"command":42}', b"{}"):
            with self.subTest(body=body):
                request = Request(self.url + "action", body)
                with self.assertRaises(HTTPError) as caught:
                    urlopen(request, timeout=5)
                with caught.exception as response:
                    self.assertEqual(response.status, 400)
                    self.assertEqual(response.headers.get_content_type(), "application/json")
                    self.assertIn("error", json.load(response))
        self.assertEqual(self.send("status", token)["player"], before)
        self.assertEqual(self.send("gather", token)["player"]["bag"]["나무"], 2)

    def test_database_check_reports_warehouse_difference_without_changing_it(self):
        token = self.send("join", name="검사 주민")["token"]
        self.move(token, "숲")
        self.send("gather", token)
        self.move(token, "물가", "장터", "공동 창고")
        self.send("warehouse_deposit", token, item="나무", quantity=1)
        command = [sys.executable, str(Path(__file__).with_name("server.py")), "--db-check", str(self.db)]
        self.assertEqual(subprocess.run(command, capture_output=True, timeout=10).returncode, 0)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE warehouse_stock SET quantity=2 WHERE item='나무'")
        checked = subprocess.run(command, capture_output=True, text=True, timeout=10)
        self.assertEqual(checked.returncode, 1)
        findings = json.loads(checked.stdout)
        self.assertFalse(findings["ok"])
        self.assertEqual(findings["issues"]["warehouse_balance"], 1)
        self.assertEqual(self.send("status", token)["warehouse"]["stock"]["나무"], 2)

    def test_starter_progress_survives_first_two_resident_trade(self):
        cook, buyer = [self.send("join", name=name)["token"] for name in ("새 요리 주민", "새 교역 주민")]
        view = self.send("status", cook)
        self.assertEqual(view["starter"], {"gathered": False, "cooked": False, "traded": False})
        self.assertEqual(view["starter_hint"]["route"], ["숲"])
        for token in (cook, buyer):
            self.move(token, "숲")
            gathered = self.send("gather", token)
            self.assertTrue(gathered["starter"]["gathered"])
            self.assertEqual(gathered["starter_hint"]["route"], ["물가"])
            self.move(token, "물가")
        fished = self.send("gather", cook)
        self.assertEqual(fished["starter_hint"]["target"], "모닥불")
        self.move(cook, "장터", "모닥불")
        baked = self.finish_craft(cook, "quick")
        self.assertTrue(baked["starter"]["cooked"])
        self.assertEqual(baked["starter_hint"]["route"], ["장터"])
        self.move(cook, "장터")
        self.move(buyer, "장터")
        posted = self.send("offer", cook, item="원정 보존식", price="나무")
        self.assertFalse(posted["starter"]["traded"])
        offer = next(row["id"] for row in posted["offers"] if row["mine"])
        purchased = self.send("buy", buyer, id=offer)
        self.assertTrue(purchased["starter"]["traded"])
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", cook)["starter"],
                         {"gathered": True, "cooked": True, "traded": True})
        self.assertTrue(self.send("status", "legacy")["starter"]["cooked"])
        self.assertIsNone(self.send("status", cook)["starter_hint"])

    def test_exhausted_resident_can_follow_food_and_warmth_hints(self):
        token = self.send("join", name="회복 주민")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
            db.execute("UPDATE player SET hunger=0,warmth=0 WHERE token=?", (token,))
        view = self.send("status", token)
        self.assertIsNone(view["starter_hint"])
        self.assertEqual(view["survival_hint"]["route"], ["숲", "물가"])
        self.move(token, "숲")
        self.send("gather", token)
        self.move(token, "물가")
        filled = self.send("gather", token)
        self.assertEqual(filled["survival_hint"]["item"], "생선")
        fed = self.send("eat", token, item="생선")
        self.assertGreater(fed["player"]["hunger"], 0)
        self.assertEqual(fed["survival_hint"]["route"], ["숲", "집"])
        self.move(token, "숲", "집")
        self.assertEqual(self.send("status", token)["survival_hint"]["command"], "warm_up")
        warm = self.send("warm_up", token)
        self.assertEqual(warm["player"]["warmth"], 40)
        self.assertIsNone(warm["survival_hint"])
        self.assertEqual(warm["starter_hint"]["target"], "숲")

    def test_recovery_uses_local_resources_and_excludes_closed_or_empty_sites(self):
        token = self.send("join", name="산길 주민")["token"]
        self.move(token, "숲", "물가", "가죽집", "산길 어귀", "능선")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET hunger=0 WHERE token=?", (token,))
            db.execute("INSERT INTO resource_stock VALUES (?,?,?)",
                       ("물가", 0, int(time.time()) + 300))
        hint = self.send("status", token)["survival_hint"]
        self.assertEqual(hint["route"], ["밤나무 골짜기"])
        arrived = self.send("move", token, place="밤나무 골짜기")
        self.assertEqual(arrived["survival_hint"]["command"], "gather")
        gathered = self.send("gather", token)
        self.assertEqual(gathered["survival_hint"]["item"], "산밤")
        self.send("eat", token, item="산밤")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
            db.execute("UPDATE player SET hunger=0 WHERE token=?", (token,))
        snowy_food = self.send("status", token)["survival_hint"]
        self.assertEqual(snowy_food["route"][-1], "눈그늘 열매터")
        with sqlite3.connect(self.db) as db:
            db.execute("INSERT INTO resource_stock VALUES (?,?,?)",
                       ("눈그늘 열매터", 0, int(time.time()) + 150))
        unavailable = self.send("status", token)["survival_hint"]
        self.assertNotIn("route", unavailable)
        self.assertIn("채집터와 날씨", unavailable["action"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET hunger=20,warmth=0 WHERE token=?", (token,))
        fuel = self.send("status", token)["survival_hint"]
        self.assertEqual(fuel["route"], ["산기슭 고목"])
        self.send("move", token, place="산기슭 고목")
        wood = self.send("gather", token)
        self.assertEqual(wood["survival_hint"]["route"], ["산속 쉼터"])

    def test_order_quality_limit_preserves_materials_before_escrow(self):
        owner = self.send("join", name="품질 주문 주민")["token"]
        self.move(owner, "숲")
        self.send("gather", owner)
        self.move(owner, "물가")
        self.send("gather", owner)
        self.move(owner, "장터")
        fields = dict(item="마을 스튜", reward="나무", quantity=1, minutes=30,
                      request_id="quality-bound", materials={"생선": 1})
        invalid = self.send("post_order", owner, **fields, minimum=66, expected=400)
        self.assertIn("65", invalid["error"])
        current = self.send("status", owner)
        self.assertEqual(current["player"]["bag"], {"나무": 1, "생선": 1})
        self.assertEqual(current["orders"], [])
        valid = self.send("post_order", owner, **fields, minimum=65)
        self.assertEqual(valid["orders"][0]["minimum"], 65)
        self.assertEqual(valid["player"]["bag"], {"나무": 0, "생선": 0})

    def test_releasing_an_order_preserves_escrow_and_rejects_stale_assignment(self):
        owner, maker, other = [self.send("join", name=name)["token"]
                               for name in ("주문자", "제작자", "두번째 제작자")]
        self.move(owner, "숲")
        self.send("gather", owner)
        self.move(owner, "물가")
        self.send("gather", owner)
        self.move(owner, "장터")
        for token in (maker, other):
            self.move(token, "숲", "물가", "장터")
        posted = self.send("post_order", owner, item="산밤 보존식", reward="나무", quantity=1,
                           minimum=80, minutes=30, request_id="release",
                           materials={"생선": 1})["orders"][0]
        number = posted["id"]
        accepted = self.send("accept_order", maker, id=number)["orders"][0]
        original = accepted["assignment"]
        self.send("release_order", other, id=number, assignment=original, expected=400)
        reopened = self.send("release_order", maker, id=number, assignment=original)["orders"][0]
        self.assertEqual((reopened["status"], reopened["deadline"]), ("open", posted["deadline"]))
        self.assertEqual(self.send("status", owner)["player"]["bag"], {"나무": 0, "생선": 0})
        again = self.send("accept_order", maker, id=number)["orders"][0]["assignment"]
        self.assertGreater(again, original)
        self.send("release_order", maker, id=number, assignment=original, expected=400)
        self.send("deliver_order", maker, id=number, assignment=original, expected=400)
        self.send("release_order", maker, id=number, assignment=again)
        latest = self.send("accept_order", other, id=number)["orders"][0]["assignment"]
        self.assertGreater(latest, again)
        self.stop_server(self.process)
        self.start_server()
        self.send("release_order", other, id=number, assignment=latest)
        closed = self.send("cancel_order", owner, id=number)
        self.assertEqual(closed["player"]["bag"], {"나무": 1, "생선": 1})

        number = self.send("post_order", owner, item="산밤 보존식", reward="나무", quantity=1,
                           minimum=80, minutes=30, request_id="release-race",
                           materials={"생선": 1})["orders"][0]["id"]
        assigned = self.send("accept_order", maker, id=number)["orders"][0]["assignment"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=?,quality=? WHERE token=?", (
                json.dumps({"산밤 보존식": 1}), json.dumps({"산밤 보존식": [80]}), maker))

        def attempt(command):
            request = Request(self.url + "action", json.dumps(
                dict(command=command, token=maker, id=number, assignment=assigned)).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            released, delivered = pool.map(attempt, ("release_order", "deliver_order"))
        self.assertEqual(sorted([released, delivered]), [200, 400])
        result = self.send("status", owner)
        latest_order = next(row for row in result["orders"] if row["id"] == number)
        if delivered == 200:
            self.assertEqual(latest_order["status"], "completed")
            self.assertEqual(result["player"]["quality"]["산밤 보존식"], [80])
            self.assertEqual(self.send("status", maker)["player"]["bag"]["생선"], 1)
        else:
            self.assertEqual(latest_order["status"], "open")
            refunded = self.send("cancel_order", owner, id=number)
            self.assertEqual(refunded["player"]["bag"], {"나무": 1, "생선": 1})

    def test_same_maker_can_confirm_settled_delivery_after_restart(self):
        owner, maker = [self.send("join", name=name)["token"] for name in ("정산 주민", "납품 주민")]
        self.move(owner, "숲")
        self.send("gather", owner)
        self.move(owner, "물가", "장터")
        self.move(maker, "숲", "물가", "장터")
        order = self.send("post_order", owner, item="산밤 보존식", reward="나무",
                          quantity=1, minimum=80, minutes=30, request_id="delivery-replay")["orders"][0]
        number = order["id"]
        version = self.send("accept_order", maker, id=number)["orders"][0]["assignment"]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=?,quality=? WHERE token=?", (
                json.dumps({"산밤 보존식": 1}), json.dumps({"산밤 보존식": [80]}), maker))
        self.send("deliver_order", maker, id=number, assignment=version)
        self.stop_server(self.process)
        self.start_server()
        replayed = self.send("deliver_order", maker, id=number, assignment=version)
        self.assertEqual(replayed["orders"][0]["status"], "completed")
        self.assertEqual(replayed["player"]["bag"]["나무"], 1)
        self.assertEqual(self.send("status", owner)["player"]["bag"]["산밤 보존식"], 1)
        self.send("deliver_order", owner, id=number, assignment=version, expected=400)
        self.send("deliver_order", maker, id=number, assignment=version+1, expected=400)

    def test_purchase_confirmation_is_private_and_does_not_charge_twice(self):
        buyer, other = [self.send("join", name=name)["token"] for name in ("구매 주민", "옆 주민")]
        for token in (buyer, other):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "장터")
        self.send("buy", buyer, id=1, confirm_replay=True)
        self.stop_server(self.process)
        self.start_server()
        replay = self.send("buy", buyer, id=1, confirm_replay=True)
        self.assertEqual(replay["player"]["bag"], {"나무": 0, "원정 보존식": 1})
        self.assertEqual(self.send("status", "legacy")["player"]["bag"]["나무"], 1)
        self.send("buy", other, id=1, confirm_replay=True, expected=400)
        self.assertEqual(self.send("status", other)["player"]["bag"]["나무"], 1)
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT count(*) FROM trade_receipt").fetchone(), (1,))

    def test_hill_exchange_lists_and_settles_only_local_offers(self):
        seller, buyer = [self.send("join", name=name)["token"] for name in ("언덕 상인", "여행 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(seller, "숲", "물가", "가죽집", "가마", "북쪽 강다리", "언덕 마을", "언덕 향풀밭")
        self.send("gather", seller)
        self.move(seller, "언덕 마을", "언덕 교역소")
        posted = self.send("offer", seller, item="향풀", price="나무")
        local, = posted["offers"]
        self.assertEqual(posted["trade_post"], "언덕 교역소")
        self.move(buyer, "숲")
        self.send("gather", buyer)
        self.move(buyer, "물가", "장터")
        center = self.send("status", buyer)
        self.assertEqual([row["id"] for row in center["offers"]], [1])
        self.assertEqual([(row["place"], row["offers"]) for row in center["market_routes"]],
                         [("장터", 1), ("언덕 교역소", 1), ("해안 교역소", 0)])
        before_rain = center["market_routes"][1]["route"]
        self.assertIn("북쪽 강다리", before_rain)
        self.assertEqual(before_rain[-1], "언덕 교역소")
        self.assertEqual(center["market_routes"][1]["closes_at"], center["world"]["weather_changes_at"])
        forecast = center["market_routes"][1]
        self.assertEqual(forecast["cost"], {"warmth": 0, "hunger": len(before_rain)*2})
        self.assertEqual(forecast["arrival"]["hunger"], center["player"]["hunger"]-len(before_rain)*2)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 905,))
        rain = self.send("status", buyer)
        self.assertIsNone(rain["market_routes"][1]["route"])
        self.assertEqual(rain["market_routes"][1]["reopens_at"], rain["world"]["weather_changes_at"])
        self.assertEqual(rain["market_routes"][1]["shelter_detour"], ["모닥불"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.assertEqual(self.send("status", buyer)["market_routes"][1]["route"], before_rain)
        self.send("buy", buyer, id=local["id"], confirm_replay=True, expected=400)
        self.assertEqual(self.send("status", buyer)["player"]["bag"]["나무"], 1)
        self.move(buyer, "재봉 작업대", "가죽집", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소")
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual([row["id"] for row in self.send("status", buyer)["offers"]], [local["id"]])
        self.send("buy", buyer, id=1, expected=400)
        swapped = self.send("buy", buyer, id=local["id"], confirm_replay=True)
        self.assertEqual(swapped["player"]["bag"], {"나무": 0, "향풀": 1})
        self.assertEqual(swapped["trade_receipts"][0]["market"], "언덕 교역소")
        self.assertEqual(self.send("status", seller)["player"]["bag"]["나무"], 1)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 905,))
        hill = self.send("status", seller)
        self.assertEqual(hill["market_routes"][1], {"place": "언덕 교역소", "offers": 0, "open_orders": 0, "route": []})
        self.assertIn("북쪽 강다리", hill["market_routes"][0]["route"])

    def test_hill_order_preserves_market_scope_and_local_delivery(self):
        owner, brewer = [self.send("join", name=name)["token"] for name in ("언덕 주문자", "차 제작자")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (owner, brewer):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가", "장터")
        central = self.send("post_order", owner, item="향풀차", reward="나무", quantity=1,
                            minimum=80, minutes=30, request_id="central-order")["orders"][0]["id"]
        bulletin = dict(category="교역", title="향풀차 주문", body="현지 주문을 안내합니다.", minutes=30)
        center_view = self.send("board_post", owner, **bulletin, order_id=central)
        center_notice, = center_view["board"]
        self.move(owner, "물가", "숲")
        self.send("gather", owner)
        self.move(owner, "물가", "가죽집", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소")
        hill = self.send("post_order", owner, item="향풀차", reward="나무", quantity=1,
                         minimum=80, minutes=30, request_id="hill-order")["orders"][0]
        self.assertEqual(hill["market"], "언덕 교역소")
        self.send("board_post", owner, **bulletin, order_id=central, expected=400)
        remote_notice, = self.send("board_post", owner, **bulletin, order_id=hill["id"])["board"]
        self.assertEqual(remote_notice["order"]["id"], hill["id"])
        self.send("board_close", owner, id=center_notice["id"], expected=400)
        remote_owner, = self.send("status", owner)["remote_orders"]
        self.assertEqual((remote_owner["id"], remote_owner["mine"]), (central, True))
        other_view = self.send("status", brewer)
        self.assertEqual([row["id"] for row in other_view["orders"]], [central])
        self.assertEqual(other_view["remote_orders"], [])
        self.assertEqual([row["id"] for row in other_view["board"]], [center_notice["id"]])
        old_stamp = other_view["board_stamp"]
        self.assertEqual(old_stamp, center_view["board_stamp"])
        self.assertTrue(self.send("status", brewer, board_stamp=old_stamp)["board_unchanged"])
        with sqlite3.connect(self.db) as db:
            db.execute("INSERT INTO shelter_reserve(id,wood) VALUES (1,8)")
        self.assertNotEqual(self.send("status", brewer, board_stamp=old_stamp)["board_stamp"], old_stamp)
        self.send("board_report", brewer, id=remote_notice["id"], reason="도배", expected=400)
        self.send("accept_order", brewer, id=hill["id"], expected=400)
        self.move(brewer, "재봉 작업대", "가죽집", "가마", "북쪽 강다리",
                  "언덕 마을", "언덕 향풀밭")
        self.send("gather", brewer)
        self.move(brewer, "언덕 마을")
        self.finish_craft(brewer, "hill_tea")
        self.move(brewer, "언덕 교역소")
        regional_view = self.send("status", brewer, board_stamp=old_stamp)
        self.assertEqual([row["id"] for row in regional_view["board"]], [remote_notice["id"]])
        self.assertNotEqual(regional_view["board_stamp"], old_stamp)
        self.send("accept_order", brewer, id=central, expected=400)
        accepted = self.send("accept_order", brewer, id=hill["id"])["orders"][0]
        self.move(brewer, "언덕 마을")
        offsite, = self.send("status", brewer)["remote_orders"]
        self.assertEqual((offsite["id"], offsite["status"], offsite["mine"]), (hill["id"], "accepted", False))
        self.move(brewer, "언덕 교역소")
        self.stop_server(self.process)
        self.start_server()
        settled = self.send("deliver_order", brewer, id=hill["id"], assignment=accepted["assignment"])
        self.assertEqual(settled["orders"][0]["status"], "completed")
        self.assertEqual(settled["board"][0]["order"]["status"], "completed")
        self.assertEqual(settled["player"]["bag"]["나무"], 1)
        self.assertEqual(self.send("status", owner)["player"]["quality"]["향풀차"], [80])
        with sqlite3.connect(self.db) as db:
            self.assertEqual(db.execute("SELECT status FROM commission WHERE id=?", (central,)).fetchone(),
                             ("open",))

    def test_wildlife_sightings_share_time_and_local_position(self):
        first, second = [self.send("join", name=name)["token"] for name in ("숲 주민", "관찰 주민")]
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now,))
        distant = self.send("status", first)
        self.assertEqual(distant["wildlife"], [])
        self.send("observe_wildlife", first, species="산새", expected=400)
        self.move(first, "숲")
        self.move(second, "숲")
        visible = self.send("status", first)["wildlife"]
        self.assertEqual(visible, [{"species": "산새", "moves_at": now+60}])
        self.assertEqual(self.send("status", second)["wildlife"], visible)
        recorded = self.send("observe_wildlife", first, species="산새")["wildlife_journal"]
        self.assertEqual(len(recorded), 1)
        self.assertEqual(recorded[0]["place"], "숲")
        self.assertEqual(self.send("observe_wildlife", first, species="산새")["wildlife_journal"], recorded)
        self.assertEqual(self.send("status", second)["wildlife_journal"], [])
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", second)["wildlife"], visible)
        self.assertEqual(self.send("status", first)["wildlife_journal"], recorded)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now-65,))
        self.assertEqual(self.send("status", first)["wildlife"], [])
        self.send("observe_wildlife", first, species="산새", expected=400)
        self.move(first, "집", "서쪽 오솔길", "소나무 숲")
        self.assertEqual(self.send("status", first)["wildlife"][0]["species"], "산새")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now-2765,))
        self.assertEqual(self.send("status", first)["wildlife"], [])

    def test_waterbird_switches_to_river_bank_during_high_tide(self):
        shore, river = [self.send("join", name=name)["token"] for name in ("갯벌 주민", "강둑 주민")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(shore, "곡식밭", "모닥불", "갈대 둑", "갯벌")
        self.move(river, "숲", "물가", "북쪽 강둑")
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 95,))
        flat = self.send("status", shore)
        self.assertEqual(flat["wildlife"], [{"species": "물새", "moves_at": now+25}])
        self.assertEqual(self.send("status", river)["wildlife"], [])
        self.send("observe_wildlife", shore, species="물새")
        now = int(time.time())
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (now - 121,))
        self.assertEqual(self.send("status", shore)["wildlife"], [])
        self.send("observe_wildlife", shore, species="물새", expected=400)
        visible, = self.send("status", river)["wildlife"]
        self.assertEqual(visible, {"species": "물새", "moves_at": now + 14})
        entry, = self.send("observe_wildlife", river, species="물새")["wildlife_journal"]
        self.assertEqual(entry["place"], "북쪽 강둑")

    def test_coast_salt_stock_and_high_tide_retreat(self):
        first, second = [self.send("join", name=name)["token"] for name in ("해안 주민", "소금 상인")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        self.move(first, "숲")
        self.send("gather", first)
        self.move(first, "물가", "장터", "공동 창고", "해안 둑", "소금 웅덩이")
        salted = self.send("gather", first)
        self.assertEqual((salted["resource"], salted["resource_stock"]), ("소금", 2))
        self.move(second, "숲")
        self.send("gather", second)
        self.send("gather", second)
        self.move(second, "물가")
        self.send("gather", second)
        self.move(second, "장터", "공동 창고", "해안 둑", "소금 웅덩이")
        self.assertEqual(self.send("status", second)["resource_stock"], 2)
        self.move(second, "해안 둑")
        self.assertEqual(self.send("gather", first)["resource_stock"], 1)
        self.assertEqual(self.send("gather", first)["resource_stock"], 0)
        phase_start = int(time.time()) - 105
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (phase_start,))
        depleted = self.send("status", second, harvest_target="소금 웅덩이")["harvest_route"]
        self.assertEqual(depleted["stock"], 0)
        self.assertEqual(depleted["route_reopens_at"], phase_start + 240)
        self.assertEqual(depleted["reopening"], {"tide": "썰물", "stock": 2})
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (phase_start - 20,))
            db.execute("UPDATE resource_stock SET next_at=next_at-20 WHERE place='소금 웅덩이'")
        self.send("move", second, place="소금 웅덩이", expected=400)
        self.send("gather", first, expected=400)
        closed = self.send("status", first)
        self.assertEqual(closed["shelter_route"][0], "해안 둑")
        self.move(first, "해안 둑")
        for token in (first, second):
            self.move(token, "공동 창고", "장터")
        listing = self.send("offer", first, item="소금", price="나무")
        offer, = [row["id"] for row in listing["offers"] if row["mine"]]
        posted = self.send("post_order", first, item="소금 보존식", reward="나무", quantity=1,
                           minimum=85, minutes=1, request_id="salt-order")["orders"][0]
        accepted = self.send("accept_order", second, id=posted["id"])["orders"][0]
        trip = {"item": "소금 보존식", "station": "해안 쉼터", "method_index": 0,
                "order_id": posted["id"], "assignment": accepted["assignment"]}
        guide = self.send("status", second, harvest_target="소금 웅덩이", recipe_trip=trip)["harvest_route"]
        self.assertTrue(guide["reopening_misses_deadline"])
        self.assertEqual(guide["reopening"], depleted["reopening"])
        trade, = guide["exchange_alternatives"]
        self.assertEqual((trade["id"], trade["can_pay"], trade["remaining_materials"]), (offer, True, {}))
        received = self.send("buy", second, id=offer, harvest_target="소금 웅덩이", recipe_trip=trip)
        self.assertEqual(received["player"]["bag"]["소금"], 1)
        self.assertFalse(received["harvest_route"]["missing_materials"])
        self.assertNotIn("reopening_misses_deadline", received["harvest_route"])
        self.send("buy", second, id=offer, expected=400)
        self.move(second, "공동 창고", "해안 둑", "해안 쉼터")
        spot = self.send("status", second)
        self.assertTrue(spot["shelter"])
        self.assertEqual(spot["craft_capacity"]["salt_fish"]["maximum"], 1)
        cooked = self.finish_craft(second, "salt_fish")
        self.assertEqual(cooked["player"]["quality"]["소금 보존식"], [85])
        self.move(second, "해안 둑", "공동 창고", "장터")
        self.send("deliver_order", second, id=posted["id"])
        self.assertEqual(self.send("status", first)["player"]["bag"]["소금 보존식"], 1)
        self.assertEqual(self.send("eat", first, item="소금 보존식")["player"]["hunger"], 100)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (phase_start - 135,))
            db.execute("UPDATE resource_stock SET next_at=next_at-115 WHERE place='소금 웅덩이'")
        self.move(second, "공동 창고", "해안 둑", "소금 웅덩이")
        self.assertEqual(self.send("status", second)["resource_stock"], depleted["reopening"]["stock"])

    def test_batch_craft_covers_quantity_order_and_survives_restart(self):
        owner, maker = [self.send("join", name=name)["token"] for name in ("묶음 주문자", "묶음 제작자")]
        for token in (owner, maker):
            self.move(token, "숲")
            self.send("gather", token)
            if token == maker:
                self.send("gather", token)
            self.move(token, "물가")
            if token == maker:
                self.send("gather", token)
                self.send("gather", token)
            self.move(token, "장터")
        order = self.send("post_order", owner, item="원정 보존식", reward="나무", quantity=2,
                          minimum=55, minutes=30, request_id="batch-order")["orders"][0]["id"]
        self.send("accept_order", maker, id=order)
        self.move(maker, "모닥불")
        capacity = self.send("status", maker)["craft_capacity"]
        self.assertEqual(capacity["quick"]["maximum"], 2)
        self.assertEqual(capacity["slow"]["reason"], "숙련 부족")
        self.assertEqual(capacity["pot_stew"]["reason"], "필요 도구: 토기 냄비")
        self.send("craft", maker, method="quick", quantity=3, expected=400)
        self.assertEqual(self.send("status", maker)["player"]["bag"], {"나무": 2, "생선": 2})
        started = self.send("craft", maker, method="quick", quantity=2)
        self.assertEqual(started["craft_job"]["quantity"], 2)
        self.assertGreater(started["craft_job"]["remaining_ms"], 2900)
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", maker)["craft_job"]["quantity"], 2)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (maker,))
        finished = self.send("collect_craft", maker)
        self.assertEqual(finished["player"]["quality"]["원정 보존식"], [55, 55])
        self.assertEqual(finished["player"]["cook_xp"], 2)
        self.send("collect_craft", maker, expected=400)
        self.move(maker, "장터")
        self.send("deliver_order", maker, id=order)
        self.assertEqual(self.send("status", owner)["player"]["quality"]["원정 보존식"], [55, 55])

    def test_batch_craft_cancel_returns_exact_material_quality(self):
        maker = self.send("join", name="수선 주민")["token"]
        self.move(maker, "숲", "물가", "장터", "재봉 작업대")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=?,quality=?,sew_xp=3 WHERE token=?", (
                json.dumps({"갯벌화": 2, "송진": 2}), json.dumps({"갯벌화": [55, 90]}), maker))
        first = self.send("craft", maker, method="waterproof", quantity=2)["craft_job"]
        self.assertTrue(first["can_cancel"])
        self.assertEqual(self.send("status", maker)["player"]["bag"]["송진"], 0)
        backup = self.db.with_name("craft-backup.sqlite")
        host = [sys.executable, str(Path(__file__).with_name("server.py"))]
        saved = subprocess.run(host + ["--backup", str(backup)], env={**os.environ, "FROST_DB": str(self.db)},
                               capture_output=True, text=True, timeout=10)
        self.assertEqual(saved.returncode, 0, saved.stderr)
        audited = subprocess.run(host + ["--db-check", str(backup)], capture_output=True, text=True, timeout=10)
        self.assertEqual(audited.returncode, 0, audited.stderr)
        self.assertEqual(json.loads(audited.stdout)["issues"]["craft_inputs"], 0)
        self.stop_server(self.process)
        self.db = backup
        self.start_server()
        refund = self.send("cancel_craft", maker, job_id=first["job_id"])
        self.assertEqual(refund["player"]["bag"]["송진"], 2)
        self.assertEqual(refund["player"]["quality"]["갯벌화"], [55, 90])
        self.assertEqual(refund["player"]["sew_xp"], 3)
        self.send("cancel_craft", maker, job_id=first["job_id"], expected=400)
        second = self.send("craft", maker, method="waterproof", quantity=2)["craft_job"]
        self.assertNotEqual(first["job_id"], second["job_id"])
        self.send("cancel_craft", maker, job_id=first["job_id"], expected=400)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE craft_job SET ready_at=0 WHERE token=?", (maker,))
        self.send("cancel_craft", maker, job_id=second["job_id"], expected=400)
        collected = self.send("collect_craft", maker, job_id=second["job_id"])
        self.assertEqual(collected["player"]["quality"]["방수 갯벌화"], [90, 90])
        self.assertEqual(collected["player"]["sew_xp"], 5)
        receipts = collected["craft_receipts"]
        self.assertEqual([(row["item"], row["quantity"], row["quality"], row["status"]) for row in receipts],
                         [("방수 갯벌화", 2, 90, "collected"), ("방수 갯벌화", 2, None, "cancelled")])
        self.assertGreaterEqual(receipts[0]["settled_at"], receipts[1]["settled_at"])
        visitor = self.send("join", name="방문 주민")
        self.assertEqual(visitor["craft_receipts"], [])
        self.stop_server(self.process)
        self.start_server()
        self.assertEqual(self.send("status", maker)["craft_receipts"], receipts)
        confirmed = self.send("collect_craft", maker, job_id=second["job_id"], confirm_replay=True)
        self.assertEqual(confirmed["player"]["quality"]["방수 갯벌화"], [90, 90])
        self.assertEqual(confirmed["player"]["sew_xp"], 5)
        self.assertEqual(confirmed["craft_receipts"], receipts)
        replayed_cancel = self.send("cancel_craft", maker, job_id=first["job_id"], confirm_replay=True)
        self.assertEqual(replayed_cancel["player"]["bag"]["송진"], 0)
        self.send("collect_craft", maker, job_id=first["job_id"], confirm_replay=True, expected=400)
        self.send("collect_craft", visitor["token"], job_id=second["job_id"], confirm_replay=True, expected=400)



    def test_two_resident_journey_from_crafted_footwear_to_repair_and_trade(self):
        owner, repairer = [self.send("join", name=name)["token"] for name in ("갯벌 의뢰 주민", "수선 장인")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (owner, repairer):
            self.move(token, "숲")
            self.send("gather", token)
            if token == owner:
                self.send("gather", token)
            self.move(token, "물가")
            if token == repairer:
                self.send("gather", token)
            self.move(token, "가죽집")
            self.send("gather", token)
            self.move(token, "재봉 작업대")
        job = self.send("craft", owner, method="draining")["craft_job"]
        time.sleep(job["remaining_ms"] / 1000 + 0.05)
        self.send("collect_craft", owner, job_id=job["job_id"])
        self.send("equip", owner, item="갯벌화")
        self.move(owner, "장터", "모닥불", "갈대 둑")
        used = self.send("move", owner, place="갯벌")["player"]
        self.assertEqual((used["footwear_quality"], used["footwear_condition"]), (90, 90))
        self.move(owner, "갈대 둑", "모닥불", "장터", "재봉 작업대")
        posted = self.send("repair_post", owner, reward="나무", minutes=15, request_id="two-residents",
                           expected_footwear=["갯벌화", 90, 90])
        order, = posted["footwear_orders"]
        self.stop_server(self.process)
        with sqlite3.connect(self.db) as db:
            db.execute("ALTER TABLE footwear_order DROP COLUMN reward_quantity")
        host = [sys.executable, str(Path(__file__).with_name("server.py")), "--db-check", str(self.db)]
        prior = subprocess.run(host, capture_output=True, text=True, timeout=10)
        self.assertEqual(prior.returncode, 0, prior.stdout)
        self.start_server()
        self.assertEqual(self.send("status", owner)["footwear_orders"][0]["reward_quantity"], 1)
        repair = self.send("repair_complete", repairer, id=order["id"])
        self.assertEqual(repair["player"]["sew_xp"], 1)
        self.assertEqual(repair["player"]["bag"]["나무"], 2)
        self.move(owner, "장터")
        self.move(repairer, "장터")
        offer, = [row for row in self.send("offer", owner, item="갯벌화", price="생선")["offers"] if row["mine"]]
        bought = self.send("buy", repairer, id=offer["id"])
        self.assertEqual(bought["player"]["quality"]["갯벌화"], [90])
        equipped = self.send("equip", repairer, item="갯벌화")
        self.assertEqual((equipped["player"]["footwear_condition"], equipped["player"]["footwear_quality"]), (100, 90))
        self.assertEqual(self.send("status", owner)["player"]["bag"]["생선"], 1)

    def test_footwear_order_keeps_escrow_and_exactly_one_repairer_across_restart(self):
        owner, first, second = [self.send("join", name=name)["token"] for name in ("의뢰 주민", "재봉 주민", "두번째 재봉 주민")]
        for token in (owner, first, second):
            self.move(token, "숲", "물가", "장터", "재봉 작업대")
        with sqlite3.connect(self.db) as db:
            db.execute("""UPDATE player SET footwear='갯벌화',footwear_quality=90,footwear_condition=25,bag=? WHERE token=?""",
                       (json.dumps({"나무": 3}), owner))
            db.executemany("UPDATE player SET bag=? WHERE token=?",
                           [(json.dumps({"가죽": 1}), token) for token in (first, second)])
        payload = dict(reward="나무", minutes=10, reward_quantity=2, request_id="repair-a", expected_footwear=["갯벌화", 90, 25])
        self.send("repair_post", owner, **{**payload, "expected_footwear": ["갯벌화", 90, 40]}, expected=400)
        insufficient = self.send("repair_post", owner, **{**payload, "reward_quantity": 4}, expected=400)
        self.assertIn("부족", insufficient["error"])
        before = self.send("status", owner)["player"]
        self.assertEqual((before["footwear_condition"], before["bag"]["나무"]), (25, 3))
        posted = self.send("repair_post", owner, **payload)
        order, = posted["footwear_orders"]
        self.assertEqual(order["reward_quantity"], 2)
        self.assertIsNone(posted["player"]["footwear"])
        self.assertEqual(posted["player"]["bag"]["나무"], 1)
        self.assertEqual(len(self.send("repair_post", owner, **payload)["footwear_orders"]), 1)
        self.send("repair_complete", owner, id=order["id"], expected=400)
        self.send("repair_cancel", second, id=order["id"], expected=400)
        away = self.send("move", second, place="장터")
        self.assertEqual(away["footwear_orders"], [])
        owner_away = self.send("move", owner, place="장터")
        self.assertEqual(owner_away["footwear_orders"], [order])
        self.assertEqual(owner_away["repair_route"]["route"], ["재봉 작업대"])
        self.send("repair_cancel", owner, id=order["id"], expected=400)
        self.move(second, "재봉 작업대")
        self.assertEqual(self.send("status", second)["footwear_orders"][0]["id"], order["id"])

        self.stop_server(self.process)
        self.start_server()

        def complete(token):
            request = Request(self.url + "action", json.dumps(dict(command="repair_complete", token=token, id=order["id"])).encode())
            try:
                response = urlopen(request, timeout=5)
            except HTTPError as error:
                response = error
            with response:
                return response.status

        with ThreadPoolExecutor(max_workers=2) as pool:
            results = list(pool.map(complete, (first, second)))
        self.assertEqual(sorted(results), [200, 400])
        winner, loser = (first, second) if results[0] == 200 else (second, first)
        self.assertEqual(self.send("status", loser)["footwear_orders"], [])
        confirmed = self.send("repair_complete", winner, id=order["id"])
        self.assertEqual((confirmed["player"]["bag"]["나무"], confirmed["player"]["bag"]["가죽"], confirmed["player"]["sew_xp"]),
                         (2, 0, 1))
        notice = self.send("status", owner)
        completed = notice["footwear_orders"][0]
        self.assertEqual(completed["status"], "completed")
        self.assertEqual(completed["repairer"], confirmed["player"]["name"])
        self.assertEqual(completed["materials"], {"가죽": 1})
        self.assertGreater(completed["settled_at"], 0)
        self.assertEqual(confirmed["footwear_orders"][0]["settled_at"], completed["settled_at"])
        received = notice["player"]
        self.assertEqual(received["quality"]["갯벌화"], [90])
        self.assertEqual(received["bag"]["갯벌화"], 1)

        self.move(owner, "재봉 작업대")
        for terminal in ("cancelled", "expired"):
            with sqlite3.connect(self.db) as db:
                db.execute("UPDATE player SET stowed_footwear=?,bag=? WHERE token=?",
                           (json.dumps([{"id": "stored", "item": "방한화", "quality": None, "condition": 10}]), json.dumps({"나무": 3}), owner))
            pending = self.send("repair_post", owner, reward="나무", minutes=1, pair_id="stored", reward_quantity=3, request_id=terminal)
            active = next(row for row in pending["footwear_orders"] if row["status"] == "open")
            if terminal == "cancelled":
                self.send("repair_cancel", owner, id=active["id"])
                returned = self.send("repair_cancel", owner, id=active["id"])
            else:
                with sqlite3.connect(self.db) as db:
                    db.execute("UPDATE footwear_order SET deadline=0 WHERE id=?", (active["id"],))
                returned = self.send("status", owner)
            saved = next(row for row in returned["footwear_orders"] if row["id"] == active["id"])
            self.assertEqual(saved["status"], terminal)
            self.assertGreater(saved["settled_at"], 0)
            self.assertIsNone(saved["repairer"])
            self.assertEqual(returned["player"]["bag"]["나무"], 3)
            pair, = returned["player"]["stowed_footwear"]
            self.assertEqual((pair["item"], pair["condition"]), ("방한화", 10))
            self.send("repair_complete", loser, id=active["id"], expected=400)

    def test_waterproof_repair_bills_are_saved_and_older_orders_keep_their_cost(self):
        owner, repairer = [self.send("join", name=name)["token"] for name in ("방수 신발 주민", "수선 주민")]
        for token in (owner, repairer):
            self.move(token, "숲", "물가", "장터", "재봉 작업대")
        with sqlite3.connect(self.db) as db:
            db.execute("""UPDATE player SET footwear='방수 갯벌화',footwear_quality=90,footwear_condition=40,bag=? WHERE token=?""",
                       (json.dumps({"나무": 2, "가죽": 1}), owner))
            db.execute("UPDATE player SET bag=? WHERE token=?", (json.dumps({"가죽": 2}), repairer))
            db.execute("""INSERT INTO footwear_order(owner,item,quality,condition,reward,deadline,request_id)
                          VALUES (?,'방수 갯벌화',90,20,'나무',?,'legacy')""", (owner, int(time.time()) + 600))
        self.stop_server(self.process)
        with sqlite3.connect(self.db) as db:
            db.execute("ALTER TABLE footwear_order DROP COLUMN materials")
        self.start_server()
        self.send("repair_footwear", owner, expected=400)
        self.assertEqual(self.send("status", owner)["player"]["bag"]["가죽"], 1)
        old, = self.send("status", repairer)["footwear_orders"]
        self.assertEqual(old["materials"], {"가죽": 1})
        self.send("repair_complete", repairer, id=old["id"])
        posted = self.send("repair_post", owner, reward="나무", minutes=10, request_id="new",
                           expected_footwear=["방수 갯벌화", 90, 40])
        newest = next(order for order in posted["footwear_orders"] if order["status"] == "open")
        self.assertEqual(newest["materials"], {"가죽": 1, "송진": 1})
        self.send("repair_complete", repairer, id=newest["id"], expected=400)
        self.assertEqual(self.send("status", repairer)["player"]["bag"]["가죽"], 1)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=? WHERE token=?", (json.dumps({"가죽": 1, "송진": 1}), repairer))
        done = self.send("repair_complete", repairer, id=newest["id"])
        self.assertEqual((done["player"]["bag"]["가죽"], done["player"]["bag"]["송진"]), (0, 0))

    def test_repair_order_pages_keep_personal_orders_and_hide_public_orders_offsite(self):
        resident = self.send("join", name="수선 의뢰 목록 주민")["token"]
        tokens = [self.send("join", name=f"구두 의뢰인 {i}")["token"] for i in range(22)]
        self.move(resident, "숲", "물가", "장터", "재봉 작업대")
        with sqlite3.connect(self.db) as db:
            db.executemany("""INSERT INTO footwear_order(owner,item,quality,condition,reward,deadline,request_id,status)
                            VALUES (?,'갯벌화',90,40,'나무',?,? ,?)""",
                           [(token, int(time.time()) + 1000, str(i), status) for i, (token, status) in enumerate(
                               [(resident, "cancelled"), *((token, "open") for token in tokens), (resident, "open")])])
        first = self.send("status", resident)
        self.assertEqual(first["repair_next"], 21)
        self.assertEqual([o["id"] for o in first["footwear_orders"]], list(range(2, 22)) + [24, 1])
        second = self.send("status", resident, repair_after=first["repair_next"])
        self.assertEqual(second["repair_after"], 21)
        self.assertIsNone(second["repair_next"])
        self.assertEqual([o["id"] for o in second["footwear_orders"]], [22, 23, 24, 1])
        self.send("status", resident, repair_after=True, expected=400)
        offsite = self.send("move", resident, place="장터", repair_after=21)
        self.assertIsNone(offsite["repair_after"])
        self.assertIsNone(offsite["repair_next"])
        self.assertEqual([o["id"] for o in offsite["footwear_orders"]], [24, 1])

    def test_database_check_flags_invalid_craft_materials_and_market(self):
        token = self.send("join", name="점검 주민")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("""
                INSERT INTO craft_job(token,item,quality,profession,xp,ready_at,quantity,job_id,inputs)
                VALUES (?,'방수 갯벌화',90,'sew_xp',2,0,2,'test-job',?)
            """, (token, json.dumps({"갯벌화": [2, [55]]})))
            db.execute("UPDATE offer SET market='없는 곳'")
        host = [sys.executable, str(Path(__file__).with_name("server.py")), "--db-check", str(self.db)]
        audit = subprocess.run(host, capture_output=True, text=True, timeout=10)
        self.assertEqual(audit.returncode, 1)
        self.assertEqual(json.loads(audit.stdout)["issues"]["craft_inputs"], 1)
        self.assertEqual(json.loads(audit.stdout)["issues"]["unknown_market"], 1)

    def test_database_check_validates_craft_receipts_and_regional_firewood(self):
        token = self.send("join", name="백업 점검 주민")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("INSERT INTO craft_receipt VALUES (?,?,?,?,?,?,?)",
                       ("0123456789abcdef", token, "나무 바구니", 1, 80, "collect_craft", time.time()))
            db.execute("INSERT INTO regional_firewood VALUES ('서쪽 바람막이',3,0)")
            db.execute("INSERT INTO regional_firewood_use VALUES ('서쪽 바람막이',3,?)", (token,))
        host = [sys.executable, str(Path(__file__).with_name("server.py"))]
        backup = self.db.with_name("regional-backup.sqlite")
        saved = subprocess.run(host + ["--backup", str(backup)], env={**os.environ, "FROST_DB": str(self.db)},
                               capture_output=True, text=True, timeout=10)
        self.assertEqual(saved.returncode, 0, saved.stderr)
        healthy = subprocess.run(host + ["--db-check", str(backup)], capture_output=True, text=True, timeout=10)
        self.assertEqual(healthy.returncode, 0, healthy.stdout)
        with sqlite3.connect(backup) as db:
            db.execute("UPDATE craft_receipt SET quality=101")
            db.execute("UPDATE regional_firewood SET wood=7")
            db.execute("UPDATE regional_firewood_use SET day=4")
        corrupt = subprocess.run(host + ["--db-check", str(backup)], capture_output=True, text=True, timeout=10)
        self.assertEqual(corrupt.returncode, 1, corrupt.stdout)
        issues = json.loads(corrupt.stdout)["issues"]
        self.assertEqual(tuple(issues[key] for key in ("craft_receipts", "regional_firewood_stock",
                                                       "regional_firewood_claims")), (1, 1, 1))

    def test_database_check_understands_worn_gear_and_repair_orders(self):
        token = self.send("join", name="신발 저장 주민")["token"]
        pair = {"id": "0123456789abcdef", "item": "갯벌화", "quality": 90, "condition": 50}
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET footwear='방한화',footwear_condition=20,stowed_footwear=? WHERE token=?",
                       (json.dumps([pair]), token))
            db.execute("""INSERT INTO footwear_order(owner,item,quality,condition,reward,deadline,request_id)
                        VALUES (?,'방수 갯벌화',90,10,'나무',?,'pending-order')""", (token, int(time.time()) + 300))
        host = [sys.executable, str(Path(__file__).with_name("server.py"))]
        backup = self.db.with_name("shoe-backup.sqlite")
        saved = subprocess.run(host + ["--backup", str(backup)], env={**os.environ, "FROST_DB": str(self.db)},
                               capture_output=True, text=True, timeout=10)
        self.assertEqual(saved.returncode, 0, saved.stderr)
        healthy = subprocess.run(host + ["--db-check", str(backup)], capture_output=True, text=True, timeout=10)
        self.assertEqual(healthy.returncode, 0, healthy.stdout)
        with sqlite3.connect(backup) as db:
            db.execute("UPDATE player SET footwear_condition=105,stowed_footwear=? WHERE token=?",
                       (json.dumps([pair, pair]), token))
            db.execute("UPDATE footwear_order SET status='completed',repairer=owner")
        audit = subprocess.run(host + ["--db-check", str(backup)], capture_output=True, text=True, timeout=10)
        self.assertEqual(audit.returncode, 1, audit.stdout)
        issues = json.loads(audit.stdout)["issues"]
        self.assertEqual(tuple(issues[key] for key in ("equipped_footwear", "stowed_footwear", "footwear_orders")),
                         (1, 1, 1))

    def test_coastal_market_isolated_offers_orders_and_board(self):
        owner, maker, traveler = [self.send("join", name=name)["token"]
                                  for name in ("해안 주문자", "해안 요리사", "언덕 여행자")]
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()),))
        for token in (owner, maker, traveler):
            self.move(token, "숲")
            self.send("gather", token)
            self.move(token, "물가")
            if token == maker:
                self.send("gather", token)
            self.move(token, "장터")
        self.move(traveler, "재봉 작업대", "가죽집", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소")
        for token in (owner, maker):
            self.move(token, "공동 창고", "해안 둑")
        self.move(maker, "소금 웅덩이")
        self.send("gather", maker)
        self.move(maker, "해안 둑", "해안 쉼터")
        self.finish_craft(maker, "salt_fish")
        self.move(maker, "해안 교역소")
        self.move(owner, "해안 쉼터", "해안 교역소")
        order = self.send("post_order", owner, item="소금 보존식", reward="나무", quantity=1,
                          minimum=85, minutes=30, request_id="coast-order")["orders"][0]
        posted = self.send("board_post", owner, category="교역", title="해안 보급",
                           body="보존식을 주문합니다.", minutes=30, order_id=order["id"])
        self.assertEqual(posted["board"][0]["order"]["id"], order["id"])
        self.send("offer", traveler, item="나무", price="조개")
        self.assertEqual(self.send("status", maker)["offers"], [])
        self.assertEqual(self.send("status", traveler)["orders"], [])
        self.assertEqual(self.send("status", traveler)["board"], [])
        self.send("accept_order", traveler, id=order["id"], expected=400)
        self.assertEqual(self.send("status", "legacy")["board"], [])
        def coastal_count(token):
            return next(row["open_orders"] for row in self.send("status", token)["market_routes"]
                        if row["place"] == "해안 교역소")

        self.assertEqual(coastal_count(traveler), 1)
        coast = self.send("accept_order", maker, id=order["id"])
        self.assertEqual(coast["trade_post"], "해안 교역소")
        self.assertEqual(coastal_count(traveler), 0)
        self.send("release_order", maker, id=order["id"], assignment=coast["orders"][0]["assignment"])
        self.assertEqual(coastal_count(traveler), 1)
        again = self.send("accept_order", maker, id=order["id"])
        done = self.send("deliver_order", maker, id=order["id"], assignment=again["orders"][0]["assignment"])
        self.assertEqual(done["board"][0]["order"]["status"], "completed")
        self.assertEqual(self.send("status", owner)["player"]["quality"]["소금 보존식"], [85])
        next_order = self.send("post_order", maker, item="소금 보존식", reward="나무", quantity=1,
                               minimum=85, minutes=30, request_id="coast-expired")["orders"][0]["id"]
        self.assertEqual(coastal_count(traveler), 1)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE commission SET deadline=0 WHERE id=?", (next_order,))
        self.assertEqual(coastal_count(traveler), 0)

    def test_status_reads_committed_data_while_writer_holds_lock(self):
        token = self.send("join", name="조회 주민")["token"]
        with sqlite3.connect(self.db) as db:
            db.execute("BEGIN IMMEDIATE")
            db.execute("UPDATE player SET bag=? WHERE token=?",
                       (json.dumps({"나무": 7}), token))
            snapshot = self.send("status", token)
            self.assertEqual(snapshot["player"]["bag"], {})
        self.assertEqual(self.send("status", token)["player"]["bag"], {"나무": 7})

    def test_concurrent_status_expires_order_once(self):
        maker, owner = [self.send("join", name=name)["token"] for name in ("제작자", "주문자")]
        for token in (maker, owner):
            self.move(token, "숲", "물가", "장터")
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE player SET bag=? WHERE token=?", (json.dumps({"나무": 1}), owner))
        posted = self.send("post_order", owner, item="갯벌화", reward="나무",
                           quantity=1, minimum=80, minutes=30, request_id="status-expiry")
        self.send("accept_order", maker, id=posted["orders"][0]["id"])
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE commission SET deadline=0")
        with ThreadPoolExecutor(max_workers=2) as pool:
            views = list(pool.map(lambda token: self.send("status", token), (owner, maker)))
        self.assertEqual(views[0]["player"]["bag"], {"나무": 1})
        self.assertEqual(views[1]["player"]["bag"], {})
        self.assertEqual([view["orders"][0]["status"] for view in views], ["expired", "expired"])
        self.assertEqual(self.send("status", owner)["player"]["bag"], {"나무": 1})

    def test_order_and_legacy_trade(self):
        with urlopen(self.url + "health", timeout=5) as response:
            self.assertEqual(json.load(response), {"ready": True})
            self.assertEqual(response.headers["Cache-Control"], "no-store")
        with urlopen(self.url, timeout=5) as response:
            self.assertIn("첫서리 장터", response.read().decode())
        legacy = self.send("status", "legacy")
        self.assertEqual(legacy["player"]["quality"]["정성 보존식"], [90])
        self.assertEqual(legacy["offers"][0]["quality"], 55)
        buyer, maker = [self.send("join", name=name)["token"] for name in ("주문 주민", "재봉 주민")]
        for token, wood in ((buyer, 2), (maker, 3)):
            self.move(token, "숲")
            for _ in range(wood):
                self.send("gather", token)
            self.move(token, "물가")
            if token == buyer:
                self.send("gather", token)
            self.move(token, "장터")
        trade = self.send("buy", buyer, id=1)
        self.assertEqual(trade["player"]["quality"]["원정 보존식"], [55])
        self.send("buy", buyer, id=1, expected=400)
        details = dict(item="갯벌화", reward="나무", quantity=1, minimum=80, minutes=30, request_id="first")
        self.send("post_order", buyer, **details, materials={"생선": 2}, expected=400)
        posted = self.send("post_order", buyer, **details, materials={"생선": 1})
        number = posted["orders"][0]["id"]
        retry = self.send("post_order", buyer, **details, materials={"생선": 1})
        self.assertEqual(len(retry["orders"]), 1)
        self.assertEqual(retry["orders"][0]["materials"], {"생선": 1})
        self.assertEqual(retry["player"]["bag"]["생선"], 0)
        self.assertEqual(retry["player"]["bag"]["나무"], 0)
        self.send("accept_order", buyer, id=number, expected=400)
        self.send("accept_order", maker, id=number)
        self.move(maker, "재봉 작업대", "가죽집")
        for _ in range(4):
            self.send("gather", maker)
        self.move(maker, "재봉 작업대")
        self.send("craft", maker, method="lined", expected=400)
        self.finish_craft(maker, "closed")
        self.move(maker, "장터")
        self.send("deliver_order", maker, id=number, expected=400)
        self.move(maker, "재봉 작업대")
        self.finish_craft(maker, "draining")
        self.finish_craft(maker, "boots")
        self.move(maker, "장터")
        def deliver():
            try:
                return urlopen(Request(self.url + "action", json.dumps(
                    dict(command="deliver_order", token=maker, id=number)).encode()), timeout=5).status
            except HTTPError as error:
                return error.code

        with ThreadPoolExecutor(max_workers=2) as pool:
            pending = [pool.submit(deliver) for _ in range(2)]
            self.assertEqual(sorted(future.result() for future in pending), [200, 400])
        self.stop_server(self.process)
        self.start_server()
        stored_buyer = self.send("status", buyer)
        self.assertEqual(stored_buyer["player"]["quality"]["갯벌화"], [90])
        self.assertEqual(stored_buyer["orders"][0]["status"], "completed")
        stored_maker = self.send("status", maker)["player"]
        self.assertEqual(stored_maker["quality"]["갯벌화"], [55])
        self.assertEqual(stored_maker["bag"]["나무"], 2)
        self.assertEqual(stored_maker["sew_xp"], 3)
        self.assertEqual(stored_maker["bag"]["생선"], 1)
        cancelling = self.send("post_order", maker, **{**details, "request_id": "cancel"}, materials={"나무": 1})
        cancelled = self.send("cancel_order", maker, id=cancelling["orders"][0]["id"])
        self.assertEqual(cancelled["player"]["bag"]["나무"], 2)
        self.send("cancel_order", maker, id=cancelled["orders"][0]["id"], expected=400)
        expiring = self.send("post_order", maker, **{**details, "request_id": "expiry"}, materials={"생선": 1})
        expiring_id = expiring["orders"][0]["id"]
        self.send("accept_order", buyer, id=expiring_id)
        with sqlite3.connect(self.db) as db:
            db.execute("UPDATE commission SET deadline=? WHERE request_id='expiry'", (int(time.time()) - 1,))
        self.send("deliver_order", buyer, id=expiring_id, expected=400)
        after = self.send("status", maker)
        self.assertEqual(after["player"]["bag"]["나무"], 2)
        self.assertEqual(after["orders"][0]["status"], "expired")
        self.assertEqual(after["player"]["bag"]["생선"], 1)


if __name__ == "__main__":
    unittest.main()
