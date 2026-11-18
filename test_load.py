"""Measure local HTTP action latency and verify village settlement under bursts."""
import argparse
import json
import sqlite3
import time
from collections import Counter, defaultdict
from concurrent.futures import ThreadPoolExecutor
from math import ceil
from statistics import median
from urllib.error import HTTPError
from urllib.request import Request, urlopen

import test_server


def run(count, sustained=False, warehouse=False, board=False, regional=False, coastal=False, production=False, winter=False, repairs=False, western=False, highland=False, highland_orders=False, ice_valley=False, flint_regions=False, valley_tea=False, thaw_clay=False, thaw_windbreak=False, eastern_spring=False, tidal_trade=False, unrelated_offers=0, tidal_poll=False, stone_orders=False):
    village = test_server.VillageTest()
    try:
        village.setUp()
        with sqlite3.connect(village.db) as db:
            db.execute("DELETE FROM offer")
            db.execute("DELETE FROM player")
        with ThreadPoolExecutor(max_workers=count) as workers:
            timings = defaultdict(list)
            failures = []
            sizes = defaultdict(list)

            def batch(command, calls, allowed=(200,), label=None):
                def action(fields):
                    request = Request(village.url + "action", json.dumps(
                        dict(command=command, **fields)).encode())
                    start = time.perf_counter()
                    size = 0
                    try:
                        try:
                            response = urlopen(request, timeout=10)
                        except HTTPError as exc:
                            response = exc
                        with response:
                            raw = response.read()
                            size = len(raw)
                            result = response.status, json.loads(raw)
                    except (OSError, ValueError) as exc:
                        result = 0, {"error": str(exc)}
                    return (*result, (time.perf_counter() - start) * 1000), size

                results = []
                for result, size in workers.map(action, calls):
                    results.append(result)
                    sizes[label or command].append(size)
                timings[label or command].extend(ms for _, _, ms in results)
                failures.extend((command, status, body.get("error"))
                                for status, body, _ in results if status not in allowed)
                return results

            joined = batch("join", [{"name": f"부하 주민 {i}"} for i in range(count)])
            assert not failures, failures
            tokens = [body["token"] for _, body, _ in joined]
            # Give each resident the same starting balance, isolating marketplace
            # throughput from the intentionally scarce gathering stock.
            with sqlite3.connect(village.db) as db:
                db.execute("UPDATE player SET bag=?,quality=?",
                           (json.dumps({"나무": 2, "생선": 1, "산밤 보존식": 1}),
                            json.dumps({"산밤 보존식": [80]})))
            if production:
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE player SET bag=?,quality='{}'", (
                        json.dumps({"나무": 6, "생선": 5, "소금": 4, "향풀": 4}),))
            calls = [{"token": token} for token in tokens]
            harvested = rejected = 0

            def move_to(*places, group=calls):
                for place in places:
                    batch("move", [dict(call, place=place) for call in group])

            if tidal_trade:
                began = time.monotonic()
                sellers, makers = calls[:count // 2], calls[count // 2:]
                market, station, salt = "해안 교역소", "해안 쉼터", "소금 웅덩이"
                with sqlite3.connect(village.db) as db:
                    db.executemany("UPDATE player SET bag=?,quality='{}' WHERE token=?", [
                        (json.dumps({"나무": 1, "소금": 1, "점토": int(tidal_poll)}), call["token"])
                        for call in sellers
                    ] + [
                        (json.dumps({"나무": 3, "생선": 1}), call["token"]) for call in makers
                    ])
                move_to("숲", "물가", "장터", "공동 창고", "해안 둑", station, market)
                with sqlite3.connect(village.db) as db:
                    now = int(time.time())
                    db.execute("UPDATE world SET started_at=?", (now - 125,))
                    db.execute("INSERT INTO resource_stock(place,stock,next_at) VALUES (?,0,?)",
                               (salt, now + 40))
                offers = batch("offer", [dict(call, item="소금", price="나무") for call in sellers])
                offer_ids = [next(row["id"] for row in view["offers"] if row["mine"]) for _, view, _ in offers]
                if unrelated_offers:
                    # Seed only unrelated escrow; actual salt offers and buys all use the HTTP API.
                    with sqlite3.connect(village.db) as db:
                        db.executemany("INSERT INTO offer(owner,item,price,market) VALUES (?,?,?,?)",
                                       [(sellers[index % len(sellers)]["token"], "가죽", "나무", market)
                                        for index in range(unrelated_offers)])
                posted = batch("post_order", [
                    dict(call, item="소금 보존식", reward="나무", quantity=1, minimum=85,
                         minutes=1, request_id="high-tide-order") for call in sellers
                ])
                order_ids = [next(row["id"] for row in view["orders"] if row["mine"]) for _, view, _ in posted]
                accepted = batch("accept_order", [dict(call, id=number) for call, number in zip(makers, order_ids)])
                guides = []
                for call, order_id, (_, view, _) in zip(makers, order_ids, accepted):
                    order = next(row for row in view["orders"] if row["id"] == order_id)
                    guides.append(dict(call, harvest_target=salt, recipe_trip={
                        "item": "소금 보존식", "station": station, "method_index": 0,
                        "order_id": order_id, "assignment": order["assignment"],
                    }))
                board = batch("status", makers, label="tidal_trade_board")
                assert all(len(view["offers"]) == len(sellers) + unrelated_offers for _, view, _ in board)
                known_board = [dict(call, offer_stamp=view["offer_stamp"])
                               for call, (_, view, _) in zip(makers, board)]
                cached_board = batch("status", known_board, label="tidal_trade_board_cached")
                assert all(view["offers_unchanged"] and "offers" not in view for _, view, _ in cached_board)
                before = batch("status", guides, label="tidal_trade_preview")
                known_guides = [dict(call, offer_stamp=view["offer_stamp"])
                                for call, (_, view, _) in zip(guides, before)]
                cached_preview = batch("status", known_guides, label="tidal_trade_preview_cached")
                for (_, full, _), (_, cached, _) in zip(before, cached_preview):
                    assert cached["offers_unchanged"] and "offers" not in cached
                    assert cached["harvest_route"] == full["harvest_route"]
                if unrelated_offers:
                    for full, cached in (("tidal_trade_board", "tidal_trade_board_cached"),
                                         ("tidal_trade_preview", "tidal_trade_preview_cached")):
                        assert median(sizes[cached]) < median(sizes[full]) * 0.6
                for _, view, _ in before:
                    guide = view["harvest_route"]
                    assert guide["reopening"] == {"tide": "썰물", "stock": 2}
                    assert guide["reopening_misses_deadline"]
                    assert any(offer["market"] == market and offer["can_pay"] and not offer["remaining_materials"]
                               for offer in guide["exchange_alternatives"])
                    assert all(offer["item"] == "소금" for offer in guide["exchange_alternatives"])
                if tidal_poll:
                    poll_stamp = before[0][1]["offer_stamp"]
                    offered = None
                    poll_start = time.monotonic()
                    for round_number in range(1, 7):
                        time.sleep(max(0, poll_start + round_number * 5 - time.monotonic()))
                        if round_number in (2, 5):
                            seller = sellers[round_number]
                            _, view, _ = batch("offer", [dict(seller, item="점토", price="나무")])[0]
                            offer = next(row for row in view["offers"] if row["mine"] and row["item"] == "점토")
                            offered = dict(seller, id=offer["id"])
                        elif round_number in (3, 6):
                            batch("cancel", [offered])
                            offered = None
                        results = batch("status", [dict(call, offer_stamp=poll_stamp) for call in guides],
                                        label="tidal_poll_changed" if round_number in (2, 3, 5, 6) else "tidal_poll_cached")
                        stamps = {view["offer_stamp"] for _, view, _ in results}
                        assert len(stamps) == 1
                        revision, = stamps
                        for _, view, _ in results:
                            assert view["harvest_route"]["reopening_misses_deadline"]
                            assert all(row["item"] == "소금" for row in view["harvest_route"]["exchange_alternatives"])
                            if revision == poll_stamp:
                                assert view["offers_unchanged"] and "offers" not in view
                            else:
                                assert len(view["offers"]) == unrelated_offers + len(sellers) + int(offered is not None)
                        assert (revision != poll_stamp) == (round_number in (2, 3, 5, 6))
                        poll_stamp = revision
                    assert offered is None
                purchases = [dict(call, id=number) for call, number in zip(guides, offer_ids)]
                bought = batch("buy", purchases + purchases, allowed=(200, 400), label="tidal_trade_settlement")
                assert sum(status == 200 for status, _, _ in bought) == len(makers)
                after = batch("status", known_guides, label="tidal_trade_refresh")
                for (_, old, _), (_, view, _) in zip(before, after):
                    assert view["offer_stamp"] != old["offer_stamp"]
                    assert len(view["offers"]) == unrelated_offers
                    assert view["player"]["bag"]["소금"] == 1
                    assert not view["harvest_route"]["missing_materials"]
                    assert "reopening_misses_deadline" not in view["harvest_route"]
                move_to(station, group=makers)
                batch("craft", [dict(call, method="salt_fish") for call in makers])
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE craft_job SET ready_at=0")
                batch("collect_craft", makers)
                move_to(market, group=makers)
                batch("deliver_order", [dict(call, id=call["recipe_trip"]["order_id"],
                                             assignment=call["recipe_trip"]["assignment"]) for call in guides],
                      label="tidal_trade_delivery")
                final = batch("status", calls)
                assert not failures, failures
                for _, view, _ in final[:len(sellers)]:
                    assert view["player"]["bag"].get("나무", 0) == 1
                    assert view["player"]["quality"]["소금 보존식"] == [85]
                    if tidal_poll:
                        assert view["player"]["bag"]["점토"] == 1
                for _, view, _ in final[len(sellers):]:
                    bag = view["player"]["bag"]
                    assert bag["나무"] == 2 and not bag["생선"] and not bag["소금"]
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT count(*) FROM offer GROUP BY item").fetchall() == (
                        [(unrelated_offers,)] if unrelated_offers else []
                    )
                    assert db.execute("SELECT count(*) FROM trade_receipt WHERE market=?", (market,)).fetchone() == (len(makers),)
                    assert db.execute("SELECT count(*) FROM commission WHERE status='completed'").fetchone() == (len(makers),)
                print(f"{count} coastal residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - began:.1f} s; {len(makers)} unique trades and completed orders, "
                      f"{unrelated_offers} unrelated offers")
                for phase in ("tidal_trade_board", "tidal_trade_board_cached", "tidal_trade_preview",
                              "tidal_trade_preview_cached", "tidal_trade_settlement", "tidal_trade_refresh",
                              "tidal_trade_delivery", "tidal_poll_cached", "tidal_poll_changed"):
                    if not timings[phase]:
                        continue
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms, "
                          f"median body {median(sizes[phase]):.0f} B")
                return

            if stone_orders:
                started = time.monotonic()
                owners, makers, walkers = calls[:2], calls[2:4], calls[4:]
                market, fire = "장터", "모닥불"
                rock, ridge, camp = "동쪽 바위 쉼터", "동쪽 고갯마루", "동쪽 돌담 쉼터"
                item = "정성 보존식"
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()),))
                    db.execute("UPDATE player SET bag=?,quality='{}',cook_xp=2,footwear=?,footwear_quality=90",
                               (json.dumps({"나무": 1, "생선": 2}), "덧댄 방한화"))
                    db.executemany("UPDATE player SET bag=? WHERE token=?",
                                   [(json.dumps({"나무": 5, "산밤": int(i == 0)}), call["token"])
                                    for i, call in enumerate(owners)])
                move_to("숲", "물가", market)
                store = "공동 창고"
                move_to(store, group=owners[:1])
                batch("warehouse_deposit", [dict(owners[0], item="산밤", quantity=1, request_id="fall-stone-nuts")])
                move_to(market, group=owners[:1])
                posted = batch("post_order", [
                    dict(call, item=item, quantity=1, minimum=90, reward="나무", minutes=10,
                         request_id=f"stone-load-{i}") for i, call in enumerate(owners)
                ])
                ids = [next(row["id"] for row in view["orders"] if row["mine"]) for _, view, _ in posted]
                accepted = batch("accept_order", [dict(call, id=key) for call, key in zip(makers, ids)])
                settlements = [dict(call, id=key, assignment=next(
                    row["assignment"] for row in view["orders"] if row["id"] == key))
                    for call, key, (_, view, _) in zip(makers, ids, accepted)]
                trips = [dict(call, recipe_trip={
                    "item": item, "station": camp, "method_index": 0,
                    "order_id": fields["id"], "assignment": fields["assignment"],
                }) for call, fields in zip(makers, settlements)]
                move_to("물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                        "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로",
                        "얼음 골짜기 쉼터", "눈그늘 열매터", "해빙 물길", "돌여울 둔덕", "자갈 물굽이",
                        "오리나무 둔치", rock, group=makers + walkers)
                move_to(ridge, camp, group=makers[:1] + walkers)
                batch("craft", [dict(trips[0], method="slow")], label="stone_craft")
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
                twigs = "돌담 잔가지터"
                move_to(twigs, group=walkers)
                gathered = batch("gather", walkers, allowed=(200, 400), label="stone_twig_contention")
                donors = [call for call, (status, _, _) in zip(walkers, gathered) if status == 200]
                assert len(donors) == 2
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT stock FROM resource_stock WHERE place=?", (twigs,)).fetchone() == (0,)
                    db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (int(time.time()) - 1, twigs))
                regrown = batch("gather", walkers, allowed=(200, 400), label="stone_twig_regrowth")
                regenerated, = [call for call, (status, _, _) in zip(walkers, regrown) if status == 200]
                shrub = "동쪽 서리 덤불"
                move_to(shrub, group=walkers)
                berries = batch("gather", walkers, allowed=(200, 400), label="stone_berry_contention")
                tea_makers = [call for call, (status, _, _) in zip(walkers, berries) if status == 200]
                assert len(tea_makers) == 2
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT stock FROM resource_stock WHERE place=?", (shrub,)).fetchone() == (0,)
                move_to(twigs, camp, group=walkers)
                batch("donate_firewood", donors, label="stone_twig_donations")
                batch("donate_firewood", [regenerated], label="stone_twig_donations")
                warmed = batch("use_shared_fire", walkers, allowed=(200, 400), label="stone_twig_shared_fire")
                assert sum(status == 200 for status, _, _ in warmed) == 3
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT wood FROM regional_firewood WHERE place=?", (camp,)).fetchone() == (0,)
                    balances = dict(db.execute("SELECT token,bag FROM player"))
                    assert all(json.loads(balances[call["token"]])["나무"] == 1 for call in walkers)
                batch("craft", [dict(call, method="frost_berry_tea") for call in tea_makers], label="stone_tea_craft")
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE craft_job SET ready_at=0 WHERE item=?", ("서리 열매차",))
                teas = batch("collect_craft", tea_makers, label="stone_tea_collect")
                assert all(view["player"]["quality"]["서리 열매차"] == [85]
                           and view["player"]["bag"]["서리 열매"] == 0 for _, view, _ in teas)
                non_brewers = [call for call in walkers if call not in tea_makers]
                scouts = non_brewers[:2]
                snow_gatherers = non_brewers[2:count // 2]
                staying = scouts + snow_gatherers
                walkers = [call for call in walkers if call not in staying]
                move_to(twigs, shrub, group=scouts)
                views = batch("status", walkers + trips, label="stone_frost_preview")
                forecasts = [view["stone_shelter_route"] for _, view, _ in views[:-1]]
                assert all(plan["route"] == [ridge, rock] for plan in forecasts)
                blocked = views[-1][1]["harvest_route"]
                assert blocked["station_route"]["route"] is None
                assert blocked["station_route"]["reopening_misses_deadline"]
                alternative, = blocked["station_route"]["alternatives"]
                assert alternative["place"] == fire
                trips[1]["recipe_trip"]["station"] = fire
                move_to(ridge, rock, group=walkers + makers[:1])
                landed = batch("status", walkers + makers[:1], label="stone_retreat_arrival")
                for (_, view, _), plan in zip(landed, forecasts):
                    assert view["place"] == rock
                    assert plan["arrival"] == {stat: view["player"][stat] for stat in ("warmth", "hunger")}
                move_to(*alternative["route"], group=makers[1:])
                batch("craft", [dict(trips[1], method="slow")], label="campfire_craft")
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE craft_job SET ready_at=0")
                collected = batch("collect_craft", trips, label="stone_order_collect")
                for call, (_, view, _) in zip(makers, collected):
                    assert view["player"]["quality"][item] == [90]
                    assert (view["player"]["bag"]["생선"], view["player"]["bag"]["나무"]) == (0, 0)
                    guide = view["harvest_route"]["delivery_route"]
                    move_to(*guide["route"], group=[call])
                delivered = batch("deliver_order", settlements * 2, label="stone_order_deliver")
                assert all((view["player"]["bag"][item], view["player"]["bag"]["나무"]) == (0, 1)
                           for _, view, _ in delivered)
                confirmed = batch("status", owners)
                assert all(view["player"]["quality"][item] == [90] for _, view, _ in confirmed)
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
                batch("gather", scouts, allowed=(400,), label="stone_snow_shrub_closed")
                snowy = batch("status", [dict(call, harvest_target=shrub) for call in scouts],
                              label="stone_snow_retreat")
                move_to(twigs, camp, group=scouts)
                returns = batch("status", scouts)
                for (_, forecast, _), (_, arrived, _) in zip(snowy, returns):
                    retreat = forecast["harvest_route"]["harvest_return"]
                    assert retreat["route"] == [twigs, camp]
                    assert retreat["arrival"] == {stat: arrived["player"][stat] for stat in ("warmth", "hunger")}
                wind, lookout = "돌담 바람길", "눈바람 전망턱"
                move_to(wind, lookout, group=snow_gatherers)
                snowy_wood = batch("gather", snow_gatherers, allowed=(200, 400), label="snow_wood_contention")
                winter_donors = [call for call, (status, _, _) in zip(snow_gatherers, snowy_wood) if status == 200]
                assert len(winter_donors) == 2
                move_to(wind, camp, group=snow_gatherers)
                batch("donate_firewood", winter_donors, label="snow_wood_donation")
                warmed = batch("use_shared_fire", snow_gatherers, allowed=(200, 400), label="snow_wood_shared_fire")
                assert sum(status == 200 for status, _, _ in warmed) == 2
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT stock FROM resource_stock WHERE place=?", (lookout,)).fetchone() == (0,)
                    assert db.execute("SELECT wood FROM regional_firewood WHERE place=? AND day=4", (camp,)).fetchone() == (0,)
                hollow_path, hollow, nuts = "눈골 오솔길", "눈골 바람막이", "눈골 산밤터"
                preserve = "산밤 보존식"
                move_to(wind, lookout, hollow_path, hollow, nuts, group=snow_gatherers)
                gathered = batch("gather", snow_gatherers, allowed=(200, 400), label="snow_nut_contention")
                cooks = [call for call, (status, _, _) in zip(snow_gatherers, gathered) if status == 200]
                assert len(cooks) == 2
                move_to(hollow, group=snow_gatherers)
                resin_seekers = [call for call in snow_gatherers if call not in cooks]
                north, stairs, pine = "북쪽 눈골 쉼터", "눈골 돌계단", "눈골 소나무터"
                move_to(stairs, north, pine, group=resin_seekers)
                resin = batch("gather", resin_seekers, allowed=(200, 400), label="north_resin_contention")
                resin_carriers = [call for call, (status, _, _) in zip(resin_seekers, resin) if status == 200]
                assert len(resin_carriers) == 2
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT stock FROM resource_stock WHERE place=?", (pine,)).fetchone() == (0,)
                    assert sum(json.loads(bag).get("송진", 0) for bag, in db.execute("SELECT bag FROM player")) == 2
                move_to(north, stairs, hollow, group=resin_seekers)
                supplies = resin_seekers[:2]
                batch("donate_firewood", supplies, label="snow_hollow_donation")
                batch("use_shared_fire", cooks, label="snow_hollow_recovery")
                carrier = cooks[0]
                convoy = batch("status", [dict(carrier, warehouse_trip=True)], label="snow_convoy_preview")[0][1]["warehouse_convoy"]
                assert convoy["cargo"] == {"나무": 1, "산밤": 1}
                for index, destination in enumerate(convoy["route"]):
                    segment = batch("move", [dict(carrier, place=destination, warehouse_trip=True)],
                                    label="snow_convoy_move")[0][1]["warehouse_convoy"]
                    assert segment["route"] == convoy["route"][index + 1:]
                    assert segment["cargo"] == convoy["cargo"]
                for cargo_item in ("산밤", "나무"):
                    deposited = batch("warehouse_deposit", [dict(carrier, item=cargo_item, quantity=1,
                                      request_id=f"snow-convoy-{cargo_item}", warehouse_trip=True)])
                assert deposited[0][1]["warehouse_convoy"] is None
                village.stop_server(village.process)
                village.start_server()
                with sqlite3.connect(village.db) as db:
                    db.execute("INSERT INTO warehouse_role(resident,role) VALUES (?,'keeper')", (carrier["token"],))
                for cargo_item in ("산밤", "나무"):
                    request = dict(carrier, item=cargo_item, quantity=1, request_id=f"snow-convoy-claim-{cargo_item}")
                    received = batch("warehouse_withdraw", [request, request])
                    assert all(view["player"]["bag"][cargo_item] == 1 for _, view, _ in received)
                move_to(market, "물가", "숲", group=[carrier])
                batch("gather", [carrier])
                move_to("물가", market, fire, group=[carrier])
                batch("warm_up", [carrier])
                batch("eat", [dict(carrier, item="생선")])
                batch("craft", [dict(call, method="chestnut") for call in cooks], label="snow_preserve_craft")
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT stock FROM resource_stock WHERE place=?", (nuts,)).fetchone() == (0,)
                    assert db.execute("SELECT wood FROM regional_firewood WHERE place=? AND day=4", (hollow,)).fetchone() == (0,)
                    db.execute("UPDATE craft_job SET ready_at=0 WHERE item=?", (preserve,))
                gathered_preserves = batch("collect_craft", cooks, label="snow_preserve_collect")
                assert all(view["player"]["quality"][preserve] == [80]
                           and view["player"]["bag"]["산밤"] == 0 for _, view, _ in gathered_preserves)
                tea = "서리 열매차"
                posted_teas = batch("post_order", [
                    dict(call, item=tea, quantity=1, minimum=85, reward="나무", minutes=10,
                         request_id=f"stone-tea-load-{i}") for i, call in enumerate(owners)
                ], label="stone_tea_orders")
                tea_ids = [next(order["id"] for order in view["orders"]
                                if order["mine"] and order["item"] == tea and order["status"] == "open")
                           for _, view, _ in posted_teas]
                village.stop_server(village.process)
                village.start_server()
                tea_views = batch("status", tea_makers, label="stone_tea_restart")
                for call, (_, view, _) in zip(tea_makers, tea_views):
                    assert view["player"]["quality"][tea] == [85]
                    route = next(market_view["route"] for market_view in view["market_routes"]
                                 if market_view["place"] == market)
                    move_to(*route, group=[call])
                accepted_teas = batch("accept_order", [dict(call, id=key) for call, key in zip(tea_makers, tea_ids)])
                delivery_teas = [dict(call, id=key, assignment=next(row["assignment"] for row in view["orders"]
                                                                 if row["id"] == key))
                                 for call, key, (_, view, _) in zip(tea_makers, tea_ids, accepted_teas)]
                paid_teas = batch("deliver_order", delivery_teas * 2, label="stone_tea_delivery")
                assert all(view["player"]["bag"][tea] == 0 and view["player"]["bag"]["나무"] == 1
                           for _, view, _ in paid_teas)
                receipts = batch("status", owners)
                assert all(view["player"]["quality"][tea] == [85] and view["player"]["quality"][item] == [90]
                           for _, view, _ in receipts)
                preserve_orders = batch("post_order", [
                    dict(call, item=preserve, quantity=1, minimum=80, reward="나무", minutes=10,
                         request_id=f"snow-preserve-load-{i}") for i, call in enumerate(owners)
                ], label="snow_preserve_orders")
                preserve_ids = [next(order["id"] for order in view["orders"]
                                     if order["mine"] and order["item"] == preserve and order["status"] == "open")
                                for _, view, _ in preserve_orders]
                for call, (_, view, _) in zip(cooks, batch("status", cooks)):
                    assert view["player"]["quality"][preserve] == [80]
                    route = next(entry["route"] for entry in view["market_routes"] if entry["place"] == market)
                    move_to(*route, group=[call])
                accepted_preserves = batch("accept_order", [dict(call, id=key) for call, key in zip(cooks, preserve_ids)])
                delivery_preserves = [dict(call, id=key, assignment=next(row["assignment"] for row in view["orders"]
                                                                      if row["id"] == key))
                                      for call, key, (_, view, _) in zip(cooks, preserve_ids, accepted_preserves)]
                paid = batch("deliver_order", delivery_preserves * 2, label="snow_preserve_delivery")
                assert all(view["player"]["bag"][preserve] == 0 and view["player"]["bag"]["나무"] == 1
                           for _, view, _ in paid)
                assert all(view["player"]["quality"][preserve] == [80] for _, view, _ in batch("status", owners))
                reserve_orders = batch("post_order", [
                    dict(call, item=preserve, quantity=1, minimum=80, reward="나무", minutes=10,
                         request_id=f"warehouse-preserve-load-{i}") for i, call in enumerate(owners)
                ])
                reserve_ids = [next(row["id"] for row in view["orders"]
                                    if row["mine"] and row["status"] == "open") for _, view, _ in reserve_orders]
                received = batch("accept_order", [dict(call, id=key) for call, key in zip(cooks, reserve_ids)])
                assignments = [next(row["assignment"] for row in view["orders"] if row["id"] == key)
                               for _, key, (_, view, _) in zip(cooks, reserve_ids, received)]
                warehouse_trips = [dict(call, recipe_trip={
                    "item": preserve, "station": fire, "method_index": 0, "order_id": key, "assignment": assignment,
                }) for call, key, assignment in zip(cooks, reserve_ids, assignments)]
                with sqlite3.connect(village.db) as db:
                    db.executemany("INSERT OR IGNORE INTO warehouse_role(resident,role) VALUES (?,'keeper')",
                                   [(call["token"],) for call in cooks])
                heads = batch("status", warehouse_trips, label="snow_warehouse_preview")
                assert all(view["harvest_route"]["warehouse_alternative"]["supplies"] == {"산밤": 1}
                           for _, view, _ in heads)
                move_to(store, group=cooks)
                transfers = [dict(call, item="산밤", quantity=1, request_id=f"winter-preserve-{i}")
                             for i, call in enumerate(warehouse_trips)]
                replies = batch("warehouse_withdraw", transfers, allowed=(200, 400), label="snow_warehouse_claim")
                winner, = [i for i, (status, _, _) in enumerate(replies) if status == 200]
                checked = batch("warehouse_withdraw", [transfers[winner]])
                assert checked[0][1]["warehouse"]["stock"]["산밤"] == 0
                assert checked[0][1]["player"]["bag"]["산밤"] == 1
                loser = batch("status", [warehouse_trips[1 - winner]])[0][1]["harvest_route"]
                assert "warehouse_alternative" not in loser and loser["missing_materials"] == {"산밤": 1}
                winner_group = [cooks[winner]]
                move_to(market, "물가", "숲", group=winner_group)
                batch("gather", winner_group, label="snow_warehouse_firewood")
                move_to("물가", market, fire, group=winner_group)
                warmed = batch("warm_up", winner_group)[0][1]["player"]
                if not warmed["hunger"]:
                    batch("eat", [dict(cooks[winner], item="생선")])
                batch("craft", [dict(cooks[winner], method="chestnut")])
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE craft_job SET ready_at=0")
                batch("collect_craft", [cooks[winner]])
                move_to(market, group=[cooks[winner]])
                replay = dict(cooks[winner], id=reserve_ids[winner], assignment=assignments[winner])
                settled = batch("deliver_order", [replay, replay], label="snow_warehouse_delivery")
                assert not failures, failures
                assert all(view["player"]["bag"][preserve] == 0 and view["player"]["bag"]["나무"] == 1
                           for _, view, _ in settled)
                recipient = batch("status", [owners[winner]])[0][1]
                assert recipient["player"]["quality"][preserve] == [80, 80]
                pack = "가죽 원정 가방"
                pack_orders = batch("post_order", [
                    dict(call, item=pack, quantity=1, minimum=85, reward="나무", minutes=10,
                         request_id=f"north-resin-pack-load-{i}") for i, call in enumerate(owners)
                ])
                pack_ids = [next(row["id"] for row in view["orders"] if row["mine"] and row["status"] == "open"
                                 and row["item"] == pack) for _, view, _ in pack_orders]
                for call, (_, view, _) in zip(resin_carriers, batch("status", [
                        dict(call, warehouse_trip=True) for call in resin_carriers], label="north_resin_convoy")):
                    assert view["warehouse_convoy"]["cargo"]["송진"] == 1
                    move_to(*view["warehouse_convoy"]["route"], group=[call])
                    batch("warehouse_deposit", [dict(call, item="송진", quantity=1,
                                                   request_id="north-pack-deposit")])
                village.stop_server(village.process)
                village.start_server()
                with sqlite3.connect(village.db) as db:
                    db.executemany("INSERT OR IGNORE INTO warehouse_role(resident,role) VALUES (?,'keeper')",
                                   [(call["token"],) for call in resin_carriers])
                claims = [dict(call, item="송진", quantity=1, request_id="north-pack-claim") for call in resin_carriers]
                obtained = batch("warehouse_withdraw", claims * 2, label="north_resin_claim")
                assert all(view["player"]["bag"]["송진"] == 1 for _, view, _ in obtained)
                move_to(market, group=resin_carriers)
                accepted_pack = batch("accept_order", [dict(call, id=key) for call, key in zip(resin_carriers, pack_ids)])
                pack_assignments = [next(row["assignment"] for row in view["orders"] if row["id"] == key)
                                    for key, (_, view, _) in zip(pack_ids, accepted_pack)]
                move_to("재봉 작업대", group=resin_carriers)
                with sqlite3.connect(village.db) as db:
                    for call in resin_carriers:
                        token = call["token"]
                        bag, = db.execute("SELECT bag FROM player WHERE token=?", (token,)).fetchone()
                        db.execute("UPDATE player SET bag=?,sew_xp=2,warmth=100,hunger=100 WHERE token=?",
                                   (json.dumps({**json.loads(bag), "가죽": 2}), token))
                batch("craft", [dict(call, method="expedition_pack") for call in resin_carriers], label="north_pack_craft")
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE craft_job SET ready_at=0 WHERE item=?", (pack,))
                made = batch("collect_craft", resin_carriers)
                assert all(view["player"]["quality"][pack] == [85] and view["player"]["bag"]["송진"] == 0
                           for _, view, _ in made)
                move_to(market, group=resin_carriers)
                fields = [dict(call, id=key, assignment=assignment)
                          for call, key, assignment in zip(resin_carriers, pack_ids, pack_assignments)]
                packs_paid = batch("deliver_order", fields * 2, label="north_pack_delivery")
                assert all(view["player"]["bag"][pack] == 0 for _, view, _ in packs_paid)
                assert all(view["player"]["quality"][pack] == [85] for _, view, _ in batch("status", owners))
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT quantity FROM warehouse_stock WHERE item='송진'").fetchone() == (0,)
                assert not failures, failures
                print(f"{count} stone residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - started:.1f} s; {len(landed)} ridge retreats, 2 snow retreats, "
                      "7 shared fire uses, 2 teas, 3 chestnut preserves, 2 resin packs, 9 orders settled")
                for phase in ("stone_twig_contention", "stone_twig_regrowth", "stone_twig_shared_fire",
                              "stone_berry_contention", "stone_snow_retreat", "stone_frost_preview",
                              "stone_retreat_arrival", "stone_order_deliver", "stone_tea_delivery",
                              "snow_wood_contention", "snow_wood_shared_fire", "snow_nut_contention",
                              "snow_hollow_recovery", "snow_preserve_delivery",
                              "snow_warehouse_claim", "snow_warehouse_delivery", "snow_convoy_preview",
                              "snow_convoy_move", "north_resin_contention", "north_resin_claim",
                              "north_pack_delivery"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            if eastern_spring:
                began = time.monotonic()
                valley, stream, bank = "얼음 골짜기 쉼터", "해빙 물길", "돌여울 둔덕"
                bend, grove = "자갈 물굽이", "오리나무 둔치"
                rock, spring = "동쪽 바위 쉼터", "동쪽 샘터"
                woods, trail = "동쪽 자작나무 숲", "자작나무 귀환길"
                ledge, descent = "동쪽 돌턱", "돌턱 내리막"
                ledge_calls, woods_calls = calls[:count // 2], calls[count // 2:]
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()),))
                    db.execute("UPDATE player SET bag=?,quality=?", (
                        json.dumps({"나무": 2, "원정 보존식": 1}), json.dumps({"원정 보존식": [55]}),
                    ))
                move_to("숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                        "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀",
                        "눈길 우회로", valley, "눈그늘 열매터", stream, bank, bend, grove, rock, spring)
                caught = batch("gather", calls, allowed=(200, 400), label="spring_contention")
                fishers = [call for call, (status, _, _) in zip(calls, caught) if status == 200]
                assert len(fishers) == 3
                move_to(woods)
                cut = batch("gather", fishers, allowed=(200, 400), label="birch_contention")
                cooks = [call for call, (status, _, _) in zip(fishers, cut) if status == 200]
                assert len(cooks) == 2
                remaining = [call for call in calls if call not in fishers]
                no_stock = batch("gather", remaining, allowed=(400,), label="birch_empty")
                assert all(status == 400 and "재생" in body["error"] for status, body, _ in no_stock)
                move_to(ledge, group=ledge_calls)
                flint = batch("gather", ledge_calls, allowed=(200, 400), label="ledge_flint_contention")
                assert sum(status == 200 for status, _, _ in flint) == 2
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT stock FROM resource_stock WHERE place=?", (ledge,)).fetchone() == (0,)
                    assert db.execute("SELECT stock FROM resource_stock WHERE place=?", (woods,)).fetchone() == (0,)
                    assert db.execute("SELECT stock FROM resource_stock WHERE place=?", (spring,)).fetchone() == (0,)
                    assert sum(json.loads(bag).get("생선", 0) for bag, in db.execute("SELECT bag FROM player")) == 3
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
                for group, target, route, label in (
                    (ledge_calls, ledge, [descent, trail, rock], "ledge"),
                    (woods_calls, woods, [trail, rock], "birch"),
                ):
                    frozen = batch("gather", group, allowed=(400,), label=f"frozen_{label}")
                    assert all(status == 400 for status, _, _ in frozen)
                    retreat = batch("status", [dict(call, harvest_target=target) for call in group],
                                    label=f"{label}_retreat_preview")
                    move_to(*route, group=group)
                    landed = batch("status", group, label=f"{label}_retreat_arrival")
                    for (_, view, _), (_, landing, _) in zip(retreat, landed):
                        guide = view["harvest_route"]["harvest_return"]
                        assert guide["route"] == route
                        assert guide["arrival"] == {stat: landing["player"][stat] for stat in ("warmth", "hunger")}
                denied = batch("move", [dict(call, place=spring) for call in calls], allowed=(400,),
                               label="spring_entry_denied")
                assert all(status == 400 for status, _, _ in denied)
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE player SET hunger=5")
                recipe = {"item": "소금 보존식", "station": "모닥불", "method_index": 0}
                previews = [dict(call, harvest_target=spring, recipe_trip=recipe) for call in calls]
                for _ in range(2):
                    routes = batch("status", previews, label="eastern_alternative_preview")
                    for status, view, _ in routes:
                        assert status == 200, view
                        guide = view["harvest_route"]
                        assert {"command": "eat", "item": "원정 보존식"} in guide["station_route"]["recovery"]
                        assert not any(action.get("item") == "생선" for action in guide["station_route"]["recovery"])
                        if not view["player"]["bag"].get("생선", 0):
                            assert "물가" in {source["place"] for source in guide["alternative_sources"]} | {guide["place"]}
                meals = batch("eat", [dict(call, item="원정 보존식") for call in previews],
                              label="eastern_route_recovery")
                assert all(status == 200 and body["player"]["hunger"] == 40 for status, body, _ in meals)
                refreshed = batch("status", previews, label="eastern_alternative_refresh")
                assert all(status == 200 and not body["player"]["bag"].get("원정 보존식", 0)
                           for status, body, _ in refreshed)
                assert sum(body["player"]["bag"].get("생선", 0) for _, body, _ in refreshed) == 3
                donors, claimants = calls[:count // 2], calls[count // 2:]
                donations = batch("donate_firewood", donors, allowed=(200, 400),
                                  label="eastern_firewood_donation")
                donated = {call["token"] for call, (status, _, _) in zip(donors, donations)
                           if status == 200}
                assert len(donated) == 6
                shared = batch("use_shared_fire", claimants, allowed=(200, 400),
                               label="eastern_shared_fire")
                forecasts = {call["token"]: view for call, (status, view, _) in zip(claimants, shared)
                             if status == 200}
                shared_tokens = set(forecasts)
                assert len(shared_tokens) == len(donated)
                batch("use_shared_fire", claimants, allowed=(400,), label="eastern_shared_retry")
                personal = [call for call in calls if call["token"] not in shared_tokens]
                warmed = batch("warm_up", personal, label="eastern_personal_fire")
                forecasts.update((call["token"], view) for call, (_, view, _) in zip(personal, warmed))
                batch("craft", [dict(call, method="quick") for call in cooks], label="birch_preserve_start")
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE craft_job SET ready_at=0")
                collected = batch("collect_craft", cooks, label="birch_preserve_collect")
                assert all(view["player"]["quality"]["원정 보존식"] == [55] and not view["player"]["bag"]["생선"]
                           for _, view, _ in collected)
                route = [grove, bend, bank, stream, "눈그늘 열매터", valley]
                assert all(view["ice_valley_expedition"]["route"] == route for view in forecasts.values())
                move_to(grove)
                batch("move", [dict(call, place=rock) for call in calls], allowed=(400,), label="shelter_entry_denied")
                move_to(*route[1:])
                returned = batch("status", calls, label="eastern_return")
                assert not failures, failures
                for call, (_, status, _) in zip(calls, returned):
                    forecast = forecasts[call["token"]]
                    assert status["place"] == valley
                    assert forecast["ice_valley_expedition"]["arrival"] == {
                        stat: status["player"][stat] for stat in ("warmth", "hunger")
                    }
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT place,day,wood FROM regional_firewood").fetchall() == [(rock, 4, 0)]
                    assert set(db.execute("SELECT place,day,token FROM regional_firewood_use")) == {
                        (rock, 4, token) for token in shared_tokens
                    }
                    assert sum(json.loads(bag).get("생선", 0) for bag, in db.execute("SELECT bag FROM player")) == 1
                    assert sum(json.loads(bag).get("부싯돌", 0) for bag, in db.execute("SELECT bag FROM player")) == 2
                    assert all(json.loads(bag).get("나무", 0) ==
                               2 - int(token in donated) - int(token not in shared_tokens)
                               for token, bag in db.execute("SELECT token,bag FROM player"))
                # Reopen the alternate source under first frost and settle the two scarce items.
                gorge, kiln, market = "얼음 협곡", "가마", "장터"
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
                move_to(gorge)
                alternate_flint = batch("gather", calls, allowed=(200, 400), label="gorge_flint_contention")
                makers = [call for call, (status, _, _) in zip(calls, alternate_flint) if status == 200]
                assert len(makers) == 2
                owners = [call for call in calls if call not in makers][:2]
                traders = makers + owners
                move_to("얼음 골짜기 어귀", "고지대 쉼터", "고지대 굽잇길", "고지대 돌계단",
                        "언덕 교역소", "언덕 마을", "북쪽 강다리", kiln, "북쪽 강둑", "물가", market,
                        group=traders)
                item = "원정 불씨통"
                with sqlite3.connect(village.db) as db:
                    for call in traders:
                        token = call["token"]
                        raw, = db.execute("SELECT bag FROM player WHERE token=?", (token,)).fetchone()
                        bag = {**json.loads(raw), "나무": 1}
                        if call in makers:
                            bag["점토"] = 1
                        db.execute("UPDATE player SET bag=?,hunger=100,warmth=100 WHERE token=?",
                                   (json.dumps(bag), token))
                posted = batch("post_order", [
                    dict(call, item=item, minimum=80, reward="나무", quantity=1, minutes=10,
                         request_id=f"eastern-flint-{i}") for i, call in enumerate(owners)
                ], label="eastern_flint_orders")
                orders = [next(row["id"] for row in view["orders"] if row["mine"]) for _, view, _ in posted]
                accepted = batch("accept_order", [dict(call, id=number) for call, number in zip(makers, orders)])
                settlements = [
                    dict(call, id=number, assignment=next(row["assignment"] for row in view["orders"]
                                                          if row["id"] == number))
                    for call, number, (_, view, _) in zip(makers, orders, accepted)
                ]
                move_to("물가", "북쪽 강둑", kiln, group=makers)
                batch("craft", [dict(call, method="ember_kit") for call in makers], label="eastern_kit_craft")
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE craft_job SET ready_at=0")
                kits = batch("collect_craft", makers, label="eastern_kit_collect")
                assert all(view["player"]["quality"][item] == [80] for _, view, _ in kits)
                move_to("북쪽 강둑", "물가", market, group=makers)
                settled = batch("deliver_order", settlements * 2, label="eastern_kit_delivery")
                assert all(view["player"]["bag"][item] == 0 and view["player"]["bag"]["나무"] == 1
                           for _, view, _ in settled)
                receipts = batch("status", owners)
                assert all(view["player"]["quality"][item] == [80] and view["player"]["bag"]["나무"] == 0
                           for _, view, _ in receipts)
                assert not failures, failures
                print(f"{count} eastern spring residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - began:.1f} s; 3 fish, {len(donated)} donations, "
                      f"{len(shared_tokens)} shared fires, {len(personal)} personal fires, {count} safe returns, "
                      f"{len(cooks)} birch preserves, 2 ledge flint, 2 gorge flint, 2 orders settled")
                for phase in ("spring_contention", "birch_contention", "birch_retreat_preview", "birch_retreat_arrival",
                              "ledge_flint_contention", "ledge_retreat_preview", "ledge_retreat_arrival",
                              "spring_entry_denied", "eastern_alternative_preview", "eastern_route_recovery",
                              "eastern_alternative_refresh", "eastern_firewood_donation", "eastern_shared_fire",
                              "eastern_personal_fire", "birch_preserve_collect", "eastern_return",
                              "gorge_flint_contention", "eastern_kit_delivery"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            if thaw_windbreak:
                began = time.monotonic()
                stream, bank, windbreak = "해빙 물길", "돌여울 둔덕", "물길 바람막이"
                shelter = "얼음 골짜기 쉼터"
                bend, grove = "자갈 물굽이", "오리나무 둔치"
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE player SET bag=?,quality='{}'",
                               (json.dumps({"나무 바구니": 1}),))
                move_to("숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                        "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                        "얼음 골짜기 어귀", "눈길 우회로", shelter, "눈그늘 열매터", stream, bank)
                dug = batch("gather", calls, allowed=(200, 400), label="bank_clay")
                assert sum(status == 200 for status, _, _ in dug) == 2
                move_to(bend, grove)
                gathered_wood = batch("gather_basket", calls, allowed=(200, 400), label="grove_contention")
                donors = [call for call, (status, _, _) in zip(calls, gathered_wood) if status == 200]
                assert len(donors) == 1
                assert sum(view.get("player", {}).get("bag", {}).get("나무", 0)
                           for _, view, _ in gathered_wood) == 2
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
                batch("gather_basket", calls, allowed=(400,), label="frozen_grove")
                move_to(bend, bank)
                batch("gather", calls, allowed=(400,), label="frozen_clay")
                move_to(stream)
                batch("move", [dict(call, place=bank) for call in calls], allowed=(400,), label="frozen_entry")
                move_to(windbreak)
                for _ in range(2):
                    batch("donate_firewood", donors, label="windbreak_donations")
                before = batch("status", calls)
                warmed = batch("use_shared_fire", calls, allowed=(200, 400), label="windbreak_claims")
                winners = [call for call, (status, _, _) in zip(calls, warmed) if status == 200]
                assert len(winners) == 2
                after = batch("status", calls, label="windbreak_forecasts")
                for (_, old, _), (_, view, _) in zip(before, after):
                    fire = view["community_fire"]
                    assert fire["wood"] == 0
                    assert view["player"]["warmth"] == min(100, old["player"]["warmth"] + (35 if fire["used"] else 0))
                move_to(stream, "눈그늘 열매터", shelter)
                returned = batch("status", calls, label="windbreak_return")
                for (_, orig, _), (_, view, _) in zip(after, returned):
                    forecast = orig["ice_valley_expedition"]
                    assert forecast["thaw_passage"]["return_only"]
                    assert forecast["route"] == [stream, "눈그늘 열매터", shelter]
                    assert view["place"] == shelter and view["community_fire"]["wood"] == 0
                    assert forecast["arrival"] == {stat: view["player"][stat] for stat in ("hunger", "warmth")}
                assert not failures, failures
                print(f"{count} windbreak residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - began:.1f} s; 2 clay, 2 grove wood, 2 shared-fire uses, {count} safe returns")
                for phase in ("bank_clay", "grove_contention", "frozen_entry", "windbreak_claims", "windbreak_return"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            if flint_regions:
                began = time.monotonic()
                west, northeast = calls[:count // 2], calls[count // 2:]
                pass_name, gorge = "바람 고개", "얼음 협곡"
                move_to("서쪽 오솔길", "소나무 숲", "서쪽 돌길", group=west)
                move_to("숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을",
                        "언덕 교역소", "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                        "얼음 골짜기 어귀", group=northeast)
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
                targets = [(call, pass_name) for call in west] + [(call, gorge) for call in northeast]
                trips = [dict(call, recipe_trip={"item": "돌굴 생선구이", "station": "돌굴 쉼터",
                                                "method_index": 0}) for call in calls]
                advice = batch("status", trips, label="flint_route_candidates")
                for (_, site), (_, view, _) in zip(targets, advice):
                    options = [source for source in view["harvest_route"]["alternative_sources"] if source["item"] == "부싯돌"]
                    assert len(options) == 2 and options[0]["place"] == site
                batch("move", [dict(call, place=site) for call, site in targets])
                dug = batch("gather", calls, allowed=(200, 400), label="flint_contention")
                dig_counts = Counter(site for (_, site), (status, _, _) in zip(targets, dug) if status == 200)
                assert dig_counts == {pass_name: 3, gorge: 2}
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE resource_stock SET next_at=? WHERE place=?", (int(time.time()) - 1, gorge))
                regenerated = batch("gather", calls, allowed=(200, 400), label="one_region_regrowth")
                regrowth = Counter(site for (_, site), (status, _, _) in zip(targets, regenerated) if status == 200)
                assert regrowth == {gorge: 1}
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
                batch("gather", calls, allowed=(400,), label="snow_closed_both_regions")
                winter = batch("status", trips, label="flint_reopening")
                for _, view, _ in winter:
                    guide = view["harvest_route"]
                    assert all(source["item"] != "부싯돌" for source in guide["alternative_sources"])
                    if "부싯돌" in guide["missing_materials"]:
                        reopening = next(source for source in guide["reopening_sources"] if source["item"] == "부싯돌")
                        assert set(reopening["places"]) == {pass_name, gorge}
                assert not failures, failures
                print(f"{count} flint residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - began:.1f} s; 3 western and 2 northeast flint, 1 northeast regrowth")
                for phase in ("flint_route_candidates", "flint_contention", "one_region_regrowth", "flint_reopening"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            if ice_valley:
                began = time.monotonic()
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE player SET bag='{}',quality='{}'")
                move_to("숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                        "고지대 돌계단", "고지대 굽잇길", "고지대 쉼터", "얼음 골짜기 어귀")
                bypass, shelter, highland_shelter = "눈길 우회로", "얼음 골짜기 쉼터", "고지대 쉼터"
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
                forecasts = batch("status", calls, label="valley_forecast")
                for _, view, _ in forecasts:
                    guide = view["ice_valley_expedition"]
                    assert guide["pass_open"] and guide["snow_route"] == [bypass, shelter]
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
                batch("move", [dict(call, place="얼음 협곡") for call in calls],
                      allowed=(400,), label="valley_closed_pass")
                move_to(bypass)
                gathered = batch("gather", calls, allowed=(200, 400), label="valley_wood")
                winners = [call for call, (status, _, _) in zip(calls, gathered) if status == 200]
                assert len(winners) == 2
                move_to(shelter)
                batch("donate_firewood", winners, label="valley_fire_donation")
                warmed = batch("use_shared_fire", calls, allowed=(200, 400), label="valley_fire_contention")
                assert sum(status == 200 for status, _, _ in warmed) == 2
                origin = batch("status", calls, label="valley_return")
                path = [bypass, "얼음 골짜기 어귀", highland_shelter]
                for _, view, _ in origin:
                    assert view["ice_valley_expedition"]["route"] == path
                    assert view["community_fire"]["wood"] == 0
                move_to(*path)
                returned = batch("status", calls, label="valley_arrival")
                for (_, before, _), (_, view, _) in zip(origin, returned):
                    assert view["place"] == highland_shelter and view["community_fire"]["wood"] == 0
                    arrival = before["ice_valley_expedition"]["arrival"]
                    assert {stat: view["player"][stat] for stat in arrival} == arrival
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT stock FROM resource_stock WHERE place=?", (bypass,)).fetchone() == (0,)
                    assert db.execute("SELECT place,wood FROM regional_firewood").fetchall() == [(shelter, 0)]
                    assert db.execute("SELECT count(*) FROM regional_firewood_use").fetchone() == (2,)
                assert not failures, failures
                print(f"{count} ice valley residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - began:.1f} s; 2 gathered, 2 fire uses, {count} returns")
                for phase in ("valley_forecast", "valley_wood", "valley_fire_contention", "valley_arrival"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            if thaw_clay:
                began = time.monotonic()
                south, north = calls[:count // 2], calls[count // 2:]
                kiln, bridge, mud, bank = "가마", "북쪽 강다리", "진흙터", "돌여울 둔덕"
                move_to("숲", "물가", "북쪽 강둑", kiln)
                move_to(bridge, "언덕 마을", "언덕 교역소", "고지대 돌계단", "고지대 굽잇길",
                        "고지대 쉼터", "얼음 골짜기 어귀", "눈길 우회로", "얼음 골짜기 쉼터",
                        "눈그늘 열매터", "해빙 물길", bank, group=north)
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 905,))
                blocked = batch("move", [dict(resident, place=bridge) for resident in south],
                                allowed=(400,), label="rain_bridge_block")
                assert all("다리" in view["error"] for _, view, _ in blocked)
                trip = {"item": "토기 냄비", "station": kiln, "method_index": 0}
                waiting = batch("status", [dict(resident, recipe_trip=trip) for resident in south],
                                label="rain_clay_guidance")
                for _, view, _ in waiting:
                    entry, = view["harvest_route"]["unreachable_sources"]
                    assert entry["places"] == [bank] and entry["at"] == view["world"]["weather_changes_at"]
                picks = batch("gather", north, allowed=(200, 400), label="thaw_bank_clay")
                assert sum(status == 200 for status, _, _ in picks) == 2
                move_to("해빙 물길", "눈그늘 열매터", "얼음 골짜기 쉼터", "눈길 우회로",
                        "얼음 골짜기 어귀", "고지대 쉼터", "고지대 굽잇길", "고지대 돌계단",
                        "언덕 교역소", "언덕 마을", bridge, kiln, group=north)
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
                move_to("북쪽 강둑", mud, group=south)
                picks = batch("gather", south, allowed=(200, 400), label="north_mud_clay")
                assert sum(status == 200 for status, _, _ in picks) == 4
                with sqlite3.connect(village.db) as db:
                    assert dict(db.execute("SELECT place,stock FROM resource_stock")) == {bank: 0, mud: 0}
                assert not failures, failures
                print(f"{count} thaw clay residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - began:.1f} s; 2 bank clay, 4 mud clay, {len(north)} rain returns")
                for phase in ("rain_bridge_block", "rain_clay_guidance", "thaw_bank_clay", "north_mud_clay"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            if valley_tea:
                began = time.monotonic()
                owners, gatherers = calls[:2], calls[2:]
                market, station, site = "언덕 교역소", "얼음 골짜기 쉼터", "눈그늘 열매터"
                item, method = "서리 열매차", "frost_berry_tea"
                move_to("숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", market)
                posted = batch("post_order", [
                    dict(owner, item=item, minimum=85, reward="나무", quantity=1, minutes=10,
                         request_id=f"valley-tea-{index}") for index, owner in enumerate(owners)
                ])
                ids = [next(row["id"] for row in view["orders"] if row["mine"]) for _, view, _ in posted]
                move_to("고지대 돌계단", "고지대 굽잇길", "고지대 쉼터",
                        "얼음 골짜기 어귀", "눈길 우회로", station, site, group=gatherers)
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
                gathered = batch("gather", gatherers, allowed=(200, 400), label="snow_berry_contention")
                winners = [resident for resident, (status, _, _) in zip(gatherers, gathered) if status == 200]
                assert len(winners) == 2
                assert sorted(view["resource_stock"] for status, view, _ in gathered if status == 200) == [0, 1]
                move_to(station, group=winners)
                batch("warm_up", winners)
                jobs = batch("craft", [dict(resident, method=method) for resident in winners], label="valley_tea_start")
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE craft_job SET ready_at=0")
                tea = batch("collect_craft", [
                    dict(resident, job_id=view["craft_job"]["job_id"], confirm_replay=True)
                    for resident, (_, view, _) in zip(winners, jobs)
                ], label="valley_tea_collect")
                assert all(view["player"]["quality"][item] == [85] for _, view, _ in tea)
                route = next(row["route"] for row in tea[0][1]["market_routes"] if row["place"] == market)
                assert route[0] == "눈길 우회로" and route[-1] == market
                move_to(*route, group=winners)
                assignments = batch("accept_order", [dict(maker, id=order_id) for maker, order_id in zip(winners, ids)])
                deliveries = [
                    dict(maker, id=order_id, assignment=next(
                        row["assignment"] for row in view["orders"] if row["id"] == order_id
                    )) for maker, order_id, (_, view, _) in zip(winners, ids, assignments)
                ]
                batch("deliver_order", deliveries * 2, label="valley_tea_delivery_replay")
                for _, view, _ in batch("status", owners):
                    assert view["player"]["quality"][item] == [85]
                    assert view["player"]["bag"]["나무"] == 1
                for _, view, _ in batch("status", winners):
                    assert not view["player"]["bag"].get(item, 0)
                    assert view["player"]["bag"]["나무"] == 1
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT count(*) FROM commission WHERE status='completed'").fetchone() == (2,)
                    assert db.execute("SELECT count(*) FROM craft_job").fetchone() == (0,)
                assert not failures, failures
                print(f"{count} valley tea residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - began:.1f} s; 2 berries, 2 quality orders settled once")
                for phase in ("snow_berry_contention", "valley_tea_start", "valley_tea_collect", "valley_tea_delivery_replay"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            if highland_orders:
                began = time.monotonic()
                owners, makers = calls[:count // 2], calls[count // 2:]
                item, station, method = "서리 열매차", "고지대 쉼터", "frost_berry_tea"
                with sqlite3.connect(village.db) as db:
                    db.executemany("UPDATE player SET bag=?,quality='{}' WHERE token=?", [
                        (json.dumps({"나무": 2, "서리 열매": 2}), call["token"]) for call in makers
                    ])
                move_to("숲", "물가", "장터")
                posted = batch("post_order", [
                    dict(owner, item=item, minimum=85, reward="나무", quantity=2, minutes=10,
                         request_id=f"tea-{i}") for i, owner in enumerate(owners)
                ])
                ids = [next(row["id"] for row in view["orders"] if row["mine"]) for _, view, _ in posted]
                accepted = batch("accept_order", [dict(maker, id=order_id) for maker, order_id in zip(makers, ids)])
                trips = []
                for maker, order_id, (_, view, _) in zip(makers, ids, accepted):
                    row = next(row for row in view["orders"] if row["id"] == order_id and row["assigned"])
                    trips.append(dict(maker, recipe_trip={"item": item, "station": station, "method_index": 0,
                                                         "order_id": order_id, "assignment": row["assignment"]}))
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
                outward = batch("status", trips, label="tea_outward")
                path = outward[0][1]["harvest_route"]["station_route"]["route"]
                for order_id, (_, view, _) in zip(ids, outward):
                    guide = view["harvest_route"]
                    assert guide["craft_goal"] == {"id": order_id, "remaining": 2, "batch": 2}
                    assert guide["station_route"]["route"] == path and not guide["missing_materials"]
                move_to(*path, group=makers)
                jobs = batch("craft", [dict(trip, method=method, quantity=2) for trip in trips], label="tea_start")
                for _, view, _ in jobs:
                    assert view["harvest_route"]["craft_goal"]["in_progress"] == 2
                    assert "delivery_route" not in view["harvest_route"]
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE craft_job SET ready_at=0")
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
                goods = batch("collect_craft", [
                    dict(trip, job_id=view["craft_job"]["job_id"], confirm_replay=True)
                    for trip, (_, view, _) in zip(trips, jobs)
                ], label="tea_collect_and_forecast")
                route = goods[0][1]["harvest_route"]["delivery_route"]["route"]
                assert route[0] == "고지대 굽잇길" and route[-1] == "장터"
                delivery_calls = []
                for trip, (_, view, _) in zip(trips, goods):
                    delivery = view["harvest_route"]["delivery_route"]
                    assert delivery["id"] == trip["recipe_trip"]["order_id"] and delivery["route"] == route
                    assert view["player"]["quality"][item] == [85, 85]
                    delivery_calls.append(dict(trip, id=delivery["id"], assignment=delivery["assignment"]))
                move_to(*route, group=makers)
                settled = batch("deliver_order", delivery_calls * 2, label="tea_delivery_replay")
                assert all(view["harvest_route"] is None for _, view, _ in settled)
                inventory = batch("status", calls, label="tea_final_state")
                for _, view, _ in inventory[:len(owners)]:
                    assert view["player"]["quality"][item] == [85, 85]
                    assert view["player"]["bag"]["나무"] == 1
                for _, view, _ in inventory[len(owners):]:
                    assert not view["player"]["bag"].get(item, 0)
                    assert view["player"]["bag"]["나무"] == 1
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT count(*) FROM commission WHERE status='completed'").fetchone() == (len(owners),)
                    assert db.execute("SELECT count(*) FROM craft_job").fetchone() == (0,)
                assert not failures, failures
                print(f"{count} highland order residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - began:.1f} s; {len(owners)} orders settled once")
                for phase in ("tea_outward", "tea_start", "tea_collect_and_forecast", "tea_delivery_replay"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            if highland:
                began = time.monotonic()
                move_to("숲", "물가", "북쪽 강둑", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소",
                        "고지대 돌계단")
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
                guide = batch("status", calls, label="highland_forecast")
                for _, view, _ in guide:
                    assert view["highland_expedition"]["snow_route"] == ["고지대 굽잇길", "고지대 쉼터"]
                move_to("서리 전망대")
                gathered = batch("gather", calls, allowed=(200, 400), label="berry_contention")
                winners = [view for status, view, _ in gathered if status == 200]
                assert len(winners) == 2 and all(view["player"]["bag"]["서리 열매"] == 1 for view in winners)
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
                closed = batch("gather", calls, allowed=(400,), label="snow_harvest_denied")
                assert len(closed) == count
                move_to("고지대 쉼터")
                batch("donate_firewood", calls[:6], label="highland_fire_donation")
                warmed = batch("use_shared_fire", calls, allowed=(200, 400), label="highland_fire_contention")
                assert sum(status == 200 for status, _, _ in warmed) == 6
                before = batch("status", calls, label="highland_return_forecast")
                for _, view, _ in before:
                    assert view["community_fire"]["wood"] == 0
                    assert view["highland_expedition"]["route"] == [
                        "고지대 굽잇길", "고지대 돌계단", "언덕 교역소",
                    ]
                move_to("고지대 굽잇길", "고지대 돌계단", "언덕 교역소")
                returned = batch("status", calls, label="highland_arrival")
                for (_, start, _), (_, end, _) in zip(before, returned):
                    assert end["place"] == "언덕 교역소"
                    assert end["player"]["warmth"] == start["highland_expedition"]["arrival"]["warmth"]
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT stock FROM resource_stock WHERE place='서리 전망대'").fetchone() == (0,)
                    assert db.execute("SELECT place,wood FROM regional_firewood").fetchall() == [("고지대 쉼터", 0)]
                    assert db.execute("SELECT count(*) FROM regional_firewood_use").fetchone() == (6,)
                assert not failures, failures
                print(f"{count} highland residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - began:.1f} s; conserved 2 berries, 6 fire uses, {count} safe returns")
                for phase in ("highland_forecast", "berry_contention", "highland_fire_contention", "highland_arrival"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            if western:
                began = time.monotonic()
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 1805,))
                    db.execute("UPDATE player SET bag=?,quality=?",
                               (json.dumps({"가죽 원정 가방": 1, "나무": 1}),
                                json.dumps({"가죽 원정 가방": [85]})))
                move_to("서쪽 오솔길", "소나무 숲", "서쪽 돌길")
                trips = [dict(call, harvest_target="바람 고개", recipe_trip={
                    "item": "돌굴 생선구이", "station": "돌굴 쉼터", "method_index": 0,
                }) for call in calls]
                before = batch("status", trips, label="pass_forecast")
                assert all(view["western_expedition"]["pass_open"] for _, view, _ in before)
                for _, view, _ in before:
                    guide = view["harvest_route"]
                    assert guide["route"] == ["바람 고개"] and guide["stock"] == 3
                    assert guide["missing_materials"] == {"생선": 1, "부싯돌": 1}
                    assert any(source["item"] == "생선" for source in guide["alternative_sources"])
                move_to("바람 고개", group=trips)
                gathered = batch("gather_pack", trips, allowed=(200, 400), label="flint_contention")
                winners = [view for status, view, _ in gathered if status == 200]
                assert len(winners) == 1 and winners[0]["player"]["bag"]["부싯돌"] == 3
                assert winners[0]["harvest_route"]["missing_materials"] == {"생선": 1}
                after = batch("status", trips, label="shared_stock_refresh")
                assert all(view["harvest_route"]["stock"] == 0 for _, view, _ in after)
                assert sum("부싯돌" not in view["harvest_route"]["missing_materials"] for _, view, _ in after) == 1
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()) - 2705,))
                closed = batch("gather_pack", trips, allowed=(400,), label="snow_harvest_denied")
                assert all(status == 400 for status, _, _ in closed)
                move_to("돌굴 쉼터", group=trips)
                warmed = batch("warm_up", trips, label="cave_recovery")
                for _, view, _ in warmed:
                    guide = view["harvest_route"]
                    assert not guide["open"] and guide["route"] is None
                    assert guide["station_route"]["route"] == [] and guide["station_method"] == "cave_fish"
                expected_path = ["바위 내리막", "골짜기 샛길", "마른 가지터", "서쪽 바람막이"]
                assert all(view["western_expedition"]["route"] == expected_path and
                           not view["western_expedition"]["pass_open"] for _, view, _ in warmed)
                move_to(*expected_path)
                returned = batch("status", calls, label="western_return")
                for (_, start_view, _), (_, end_view, _) in zip(warmed, returned):
                    assert end_view["place"] == "서쪽 바람막이"
                    assert end_view["player"]["warmth"] == start_view["western_expedition"]["arrival"]["warmth"]
                with sqlite3.connect(village.db) as db:
                    assert db.execute("SELECT stock FROM resource_stock WHERE place='바람 고개'").fetchone() == (0,)
                    assert sum(json.loads(bag).get("부싯돌", 0) for bag, in db.execute("SELECT bag FROM player")) == 3
                assert not failures, failures
                print(f"{count} western residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - began:.1f} s; conserved 3 flint, {count} safe returns")
                for phase in ("pass_forecast", "flint_contention", "shared_stock_refresh",
                              "cave_recovery", "western_return"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            if repairs:
                began = time.monotonic()
                midpoint = count // 2
                owners, makers = calls[:midpoint], calls[midpoint:]
                with sqlite3.connect(village.db) as db:
                    db.execute("UPDATE world SET started_at=?", (int(time.time()),))
                    db.executemany("""UPDATE player SET footwear='갯벌화',footwear_quality=90,
                                     footwear_condition=30 WHERE token=?""", [(c["token"],) for c in owners])
                    db.executemany("UPDATE player SET bag=? WHERE token=?",
                                   [(json.dumps({"가죽": 1, "나무": 2}), c["token"]) for c in makers])
                move_to("숲", "물가", "장터", "재봉 작업대")

                def post_repairs(round_name, condition):
                    submit = [dict(call, reward="나무", minutes=10, request_id=round_name,
                                   expected_footwear=["갯벌화", 90, condition]) for call in owners]
                    outcome = batch("repair_post", submit)
                    return [next(order["id"] for order in view["footwear_orders"] if order["mine"] and order["status"] == "open")
                            for _, view, _ in outcome]

                first = post_repairs("first-repair", 30)
                work = [dict(call, id=order_id) for call, order_id in zip(makers, first)]
                batch("repair_complete", work + work, label="repair_same_burst")
                batch("equip", [dict(call, item="갯벌화") for call in owners])
                move_to("장터", "모닥불", "갈대 둑", "갯벌", "갈대 둑", "모닥불", "장터", "재봉 작업대", group=owners)
                second = post_repairs("second-repair", 90)
                cancellations = [dict(call, id=order_id) for call, order_id in zip(owners[::2], second[::2])]
                batch("repair_cancel", cancellations + cancellations, label="cancel_same_burst")
                with sqlite3.connect(village.db) as db:
                    db.executemany("UPDATE footwear_order SET deadline=? WHERE id=?",
                                   [(int(time.time()) - 1, order) for order in second[1::2]])
                batch("status", calls, label="expire_and_refresh")
                with sqlite3.connect(village.db) as db:
                    expected = {(order, owner["token"], maker["token"], "completed")
                                for order, owner, maker in zip(first, owners, makers)}
                    expected.update((order, owner["token"], None, "cancelled" if i % 2 == 0 else "expired")
                                    for i, (order, owner) in enumerate(zip(second, owners)))
                    assert set(db.execute("SELECT id,owner,repairer,status FROM footwear_order")) == expected
                    for owner, maker in zip(owners, makers):
                        bag, stowed = db.execute("SELECT bag,stowed_footwear FROM player WHERE token=?",
                                                 (owner["token"],)).fetchone()
                        assert json.loads(bag)["나무"] == 1 and json.loads(bag)["갯벌화"] == 0
                        pair, = json.loads(stowed)
                        assert (pair["item"], pair["quality"], pair["condition"]) == ("갯벌화", 90, 90)
                        bag, xp = db.execute("SELECT bag,sew_xp FROM player WHERE token=?", (maker["token"],)).fetchone()
                        assert json.loads(bag) == {"가죽": 0, "나무": 3} and xp == 1
                assert not failures, failures
                print(f"{count} repair residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - began:.1f} s; {midpoint} repairs, "
                      f"{len(cancellations)} cancellations, {midpoint-len(cancellations)} expirations")
                for phase in ("repair_post", "repair_same_burst", "cancel_same_burst", "expire_and_refresh"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            if winter:
                started = time.monotonic()
                midpoint = count // 2
                sites = ("모닥불", "서쪽 바람막이")
                move_to("숲", "모닥불", group=calls[:midpoint])
                move_to("서쪽 오솔길", "소나무 숲", sites[1], group=calls[midpoint:])
                accepted_donations = Counter()
                expected_claims = set()
                for day in (3, 4):
                    with sqlite3.connect(village.db) as db:
                        db.execute("UPDATE world SET started_at=?", (int(time.time()) - (day - 1) * 900 - 5,))
                        db.execute("UPDATE player SET warmth=0")
                    starting = batch("status", calls, label="winter_status")
                    assert all(view["community_fire"]["wood"] == 0 and not view["community_fire"]["used"]
                               for _, view, _ in starting)
                    donated = batch("donate_firewood", calls, allowed=(200, 400))
                    viewed = batch("status", calls, label="after_donation")
                    assert all(view["community_fire"]["wood"] == 6 and
                               view["survival_hint"]["command"] == "use_shared_fire" for _, view, _ in viewed)
                    warmed = batch("use_shared_fire", calls, allowed=(200, 400))
                    for group, site in zip((range(midpoint), range(midpoint, count)), sites):
                        contributions = [i for i in group if donated[i][0] == 200]
                        claimants = [i for i in group if warmed[i][0] == 200]
                        assert len(contributions) == len(claimants) == 6
                        assert all(warmed[i][1]["player"]["warmth"] == 35 for i in claimants)
                        accepted_donations.update(tokens[i] for i in contributions)
                        expected_claims.update((site, day, tokens[i]) for i in claimants)
                    retries = batch("use_shared_fire", calls, allowed=(400,), label="retry_shared_fire")
                    assert all(status == 400 for status, _, _ in retries)
                with sqlite3.connect(village.db) as db:
                    assert set(db.execute("SELECT place,day,wood FROM regional_firewood")) == {
                        (site, day, 0) for site in sites for day in (3, 4)}
                    assert set(db.execute("SELECT place,day,token FROM regional_firewood_use")) == expected_claims
                    assert all(json.loads(bag)["나무"] == 2 - accepted_donations[token]
                               for token, bag in db.execute("SELECT token,bag FROM player"))
                assert not failures, failures
                print(f"{count} winter residents: {sum(map(len, timings.values()))} requests in "
                      f"{time.monotonic() - started:.1f} s; 24 donations and 24 claims; no unexpected failures")
                for phase in ("donate_firewood", "use_shared_fire", "retry_shared_fire"):
                    ordered = sorted(timings[phase])
                    print(f"  {phase}: p95 {ordered[ceil(len(ordered) * 0.95) - 1]:.1f} ms")
                return

            market_paths = {"장터": ()}
            if regional:
                market_paths["언덕 교역소"] = ("재봉 작업대", "가죽집", "가마", "북쪽 강다리", "언덕 마을", "언덕 교역소")
            if coastal:
                market_paths["해안 교역소"] = ("공동 창고", "해안 둑", "해안 쉼터", "해안 교역소")
            market_count = len(market_paths)
            cohorts = [range(i * count // market_count, (i + 1) * count // market_count)
                       for i in range(market_count)]
            cohort_by_resident = {index: cohort for cohort in cohorts for index in cohort}
            market_by_resident = {index: market for market, cohort in zip(market_paths, cohorts) for index in cohort}
            expected_markets = {market: len(cohort) for market, cohort in zip(market_paths, cohorts)}
            border_pairs = [(cohort.start, cohorts[(i+1) % market_count].start)
                            for i, cohort in enumerate(cohorts)]

            def trade_partner(index, direction):
                cohort = cohort_by_resident[index]
                return cohort.start + (index - cohort.start + direction) % len(cohort)


            def gather():
                nonlocal harvested, rejected
                gathered = batch("gather", calls, allowed=(200, 400))
                assert all(status != 400 or "재생" in body["error"] for status, body, _ in gathered)
                harvested += sum(status == 200 for status, _, _ in gathered)
                rejected += sum(status == 400 for status, _, _ in gathered)

            def trade(travel=True):
                if travel:
                    for way, cohort in zip(market_paths.values(), cohorts):
                        move_to(*way, group=calls[cohort.start:cohort.stop])
                sells = batch("offer", [dict(call, item="생선", price="나무") for call in calls])
                assert not failures, failures
                offers = [next(row["id"] for row in body["offers"] if row["mine"]) for _, body, _ in sells]
                if regional:
                    listed = batch("status", calls, label="regional_status")
                    for index, (_, view, _) in enumerate(listed):
                        cohort = cohort_by_resident[index]
                        assert {row["id"] for row in view["offers"]} == set(offers[cohort.start:cohort.stop])
                    cross_market = [dict(calls[index], id=offers[other])
                                    for index, other in border_pairs]
                    batch("buy", cross_market, allowed=(400,), label="off_market")
                batch("buy", [dict(call, id=offers[trade_partner(i, 1)])
                              for i, call in enumerate(calls)])

            production_recipes = {
                "장터": ("모닥불", "salt_fish", "소금 보존식", 85),
                "언덕 교역소": ("언덕 마을", "hill_tea", "향풀차", 80),
                "해안 교역소": ("해안 쉼터", "salt_fish", "소금 보존식", 85),
            }

            def craft_batches():
                for market, cohort in zip(market_paths, cohorts):
                    station = production_recipes[market][0]
                    move_to(station, group=calls[cohort.start:cohort.stop])
                payloads = [dict(call, method=production_recipes[market_by_resident[index]][1], quantity=2)
                            for index, call in enumerate(calls)]
                jobs = batch("craft", payloads)
                cancelled = [dict(call, job_id=view["craft_job"]["job_id"], confirm_replay=True)
                             for call, (_, view, _) in zip(calls, jobs)]
                batch("cancel_craft", cancelled)
                restarted = batch("craft", payloads, label="craft_restart")
                confirmed_cancels = batch("cancel_craft", cancelled, label="confirm_cancel_craft")
                for (_, active, _), (_, confirmed, _) in zip(restarted, confirmed_cancels):
                    assert confirmed["craft_job"]["job_id"] == active["craft_job"]["job_id"]
                    assert confirmed["player"] == active["player"]
                    assert confirmed["craft_receipts"] == active["craft_receipts"]
                ready = max(view["craft_job"]["remaining_ms"] for _, view, _ in restarted)
                time.sleep(ready/1000 + 0.15)
                collections = [
                    dict(call, job_id=view["craft_job"]["job_id"], confirm_replay=True)
                    for call, (_, view, _) in zip(calls, restarted)]
                completed = batch("collect_craft", collections)
                confirmed_collections = batch("collect_craft", collections, label="confirm_collect_craft")
                for (_, settled, _), (_, confirmed, _) in zip(completed, confirmed_collections):
                    assert confirmed["craft_job"] is None
                    assert confirmed["player"] == settled["player"]
                    assert confirmed["craft_receipts"] == settled["craft_receipts"]
                for index, (_, view, _) in enumerate(completed):
                    _, _, item, quality = production_recipes[market_by_resident[index]]
                    assert view["player"]["quality"][item][-2:] == [quality, quality]
                for market, cohort in zip(market_paths, cohorts):
                    move_to(market, group=calls[cohort.start:cohort.stop])

            def order(round_number):
                orders = batch("post_order", [
                    dict(call, item=production_recipes[market_by_resident[i]][2] if production else "산밤 보존식",
                         reward="나무", quantity=2 if production else 1,
                         minimum=production_recipes[market_by_resident[i]][3] if production else 80,
                         minutes=30, request_id=f"load-{round_number}") for i, call in enumerate(calls)
                ])
                assert not failures, failures
                order_ids = {body["player"]["name"]: next(
                    row["id"] for row in body["orders"] if row["mine"] and row["status"] == "open")
                    for _, body, _ in orders}
                assigned = [dict(call, id=order_ids[f"부하 주민 {trade_partner(i, 1)}"])
                            for i, call in enumerate(calls)]
                if regional:
                    cross_orders = [dict(calls[i], id=assigned[j]["id"]) for i, j in border_pairs]
                    batch("accept_order", cross_orders, allowed=(400,), label="offsite_order")
                accepted = batch("accept_order", assigned)
                if regional:
                    versions = [next(row["assignment"] for row in view["orders"] if row["id"] == fields["id"])
                                for fields, (_, view, _) in zip(assigned, accepted)]
                    before = [dict(fields, assignment=version) for fields, version in zip(assigned, versions)]
                    batch("release_order", before)
                    readmitted = batch("accept_order", assigned, label="reaccept_order")
                    assigned = [dict(fields, assignment=next(
                        row["assignment"] for row in view["orders"] if row["id"] == fields["id"]))
                        for fields, (_, view, _) in zip(assigned, readmitted)]
                    assert all(now["assignment"] == old["assignment"] + 1 for now, old in zip(assigned, before))
                    batch("deliver_order", before, allowed=(400,), label="stale_order")
                batch("deliver_order", assigned)
                if regional:
                    batch("deliver_order", assigned, label="confirm_order")


            started = time.monotonic()
            move_to("숲")
            gather()
            assert harvested == min(count, 8), harvested
            move_to("물가", "장터")
            rounds = 14 if sustained else 2 if production else 1
            poll_at = time.monotonic()
            for index in range(rounds if sustained or production else 3):
                time.sleep(max(0, poll_at - time.monotonic()))
                poll_at += 5
                checks = batch("status", calls)
                if production:
                    trade(travel=index == 0)
                    craft_batches()
                    order(index)
                elif sustained:
                    trade()
                    order(index)
                    if index:
                        move_to("물가", "숲")
                        gather()
                        move_to("물가", "장터")
                elif index == 0:
                    trade()
                elif index == 1:
                    order(0)
            if production:
                checks = batch("status", calls)
            if sustained:
                assert harvested > min(count, 8), harvested
                checks = batch("status", calls)
                latest = [view for _, view, _ in checks]
                assert not failures, failures
                older = batch("status", [dict(call, history_before=view["history_next"])
                                         for call, view in zip(calls, latest)])
                assert not failures, failures
                for view, (_, previous, _) in zip(latest, older):
                    history = {row["id"] for row in view["orders"] if row["status"] == "completed"}
                    assert len(history) == 20
                    assert all(row["mine"] or row["assigned"] for row in view["orders"])
                    old_history = {row["id"] for row in previous["orders"] if row["status"] == "completed"}
                    assert len(old_history) == 2 * rounds - 20
                    assert not history.intersection(old_history)
                    assert previous["history_next"] is None
            assert not failures, failures
            for index, (_, view, _) in enumerate(checks):
                receipts = view["trade_receipts"]
                assert len(receipts) == min(10, 2 * rounds)
                for receipt in receipts:
                    other = trade_partner(index, -1 if receipt["sold"] else 1)
                    assert receipt["other"] == f"부하 주민 {other}"
                    assert (receipt["item"], receipt["price"]) == ("생선", "나무")
                    assert receipt["item_quality"] is None and receipt["price_quality"] is None
                    if regional:
                        assert receipt["market"] == market_by_resident[index]
            if board:
                hosts = {i for region in cohorts for i in region[::2]}
                guests = [i for region in cohorts for i in region[1::2]]
                posted = batch("board_post", [
                    dict(call, category="공동 작업" if i in hosts else "교역",
                         title=f"협동 시험 {i}", body="마을 부하 시험", minutes=30)
                    for i, call in enumerate(calls)
                ])
                assert not failures, failures
                notices = [next(row["id"] for row in view["board"] if row["mine"]) for _, view, _ in posted]
                guests_by_host = {i - 1 for i in guests}
                groups = [dict(calls[i], id=notices[i-1]) for i in guests]
                batch("board_join", groups)
                board_checks = batch("status", calls, label="board_status")
                for region in cohorts:
                    regional_notices = {notices[i] for i in region}
                    for index in region:
                        view = board_checks[index][1]
                        assert 1 <= len(view["board"]) <= 21
                        assert {row["id"] for row in view["board"]} <= regional_notices
                        own, = [row for row in view["board"] if row["mine"]]
                        assert own["id"] == notices[index]
                        if index in hosts:
                            assert own["participation"]["count"] == int(index in guests_by_host)
                matched = [dict(call, board_stamp=view["board_stamp"])
                           for call, (_, view, _) in zip(calls, board_checks)]
                assert all(view.get("board_unchanged") is True and "board" not in view
                           for _, view, _ in batch("status", matched, label="board_cached"))
                catalog_matches = [dict(fields, recipe_stamp=view["recipe_stamp"])
                                   for fields, (_, view, _) in zip(matched, board_checks)]
                assert all(view.get("recipes_unchanged") is True and "order_recipes" not in view
                           for _, view, _ in batch("status", catalog_matches, label="catalog_cached"))
                close_calls = [dict(call, id=number) for call, number in zip(calls, notices)]
                if regional:
                    batch("board_close", close_calls[:1])
                    other_regions = [matched[cohort.start] for cohort in cohorts[1:]]
                    assert all(checked.get("board_unchanged") is True
                               for _, checked, _ in batch("status", other_regions, label="board_other_region"))
                    groups = [fields for fields in groups if fields["id"] != notices[0]]
                batch("board_leave", groups)
                batch("board_close", close_calls[1:] if regional else close_calls)
                assert all(not view["board"] for _, view, _ in batch("status", calls, label="board_empty"))
                assert not failures, failures
            stored = Counter()
            denied = 0
            if warehouse:
                with sqlite3.connect(village.db) as db:
                    db.executemany("INSERT INTO warehouse_role(resident,role) VALUES (?,'keeper')",
                                   [(token,) for token in tokens[::2]])
                move_to("공동 창고")
                materials = ["나무" if i < count // 2 else "생선" for i in range(count)]
                transfers = [dict(call, item=item, quantity=1, request_id="load-deposit")
                             for call, item in zip(calls, materials)]
                batch("warehouse_deposit", transfers)
                stored.update(materials)
                withdrawals = [dict(fields, request_id="load-withdraw") for fields in transfers]
                attempts = batch("warehouse_withdraw", withdrawals, allowed=(200, 400))
                for index, (status, body, _) in enumerate(attempts):
                    if index % 2:
                        assert status == 400 and "담당자" in body["error"], body
                        denied += 1
                    else:
                        assert status == 200, body
                        stored[materials[index]] -= 1
                batch("warehouse_withdraw", withdrawals[::2], label="withdraw_replay")
                for _, view, _ in batch("status", calls, label="warehouse_status"):
                    assert all(view["warehouse"]["stock"][item] == quantity for item, quantity in stored.items())
                    assert len(view["warehouse"]["transfers"]) == 10
                assert not failures, failures
            with sqlite3.connect(village.db) as db:
                if board:
                    assert db.execute("SELECT count(*) FROM board_notice WHERE closed=1").fetchone() == (count,)
                    assert db.execute("SELECT count(*) FROM board_participant").fetchone() == (1 if regional else 0,)
                if warehouse:
                    assert dict(db.execute("SELECT item,quantity FROM warehouse_stock")) == dict(stored)
                    assert dict(db.execute("SELECT item,SUM(change) FROM warehouse_entry GROUP BY item")) == dict(stored)
                    entries = db.execute("SELECT count(*) FROM warehouse_entry").fetchone()[0]
                    assert entries == 2 * count - denied
                assert db.execute("SELECT COUNT(*) FROM trade_receipt").fetchone() == (count * rounds,)
                receipt_counts = {(seller, buyer): quantity for seller, buyer, quantity in db.execute(
                    "SELECT seller,buyer,COUNT(*) FROM trade_receipt GROUP BY seller,buyer")}
                if regional:
                    assert dict(db.execute("SELECT market,count(*) FROM trade_receipt GROUP BY market")) == {
                        market: residents * rounds for market, residents in expected_markets.items()
                    }
                assert all(receipt_counts[(tokens[trade_partner(i, 1)], token)] == rounds
                           for i, token in enumerate(tokens))
                assert db.execute("SELECT COUNT(*) FROM offer").fetchone() == (0,)
                assert db.execute("SELECT status,COUNT(*) FROM commission GROUP BY status").fetchall() == [
                    ("completed", count * rounds)
                ]
                settlements = {(owner, maker): quantity for owner, maker, quantity in db.execute(
                    "SELECT owner,maker,COUNT(*) FROM commission GROUP BY owner,maker")}
                if regional:
                    assert dict(db.execute("SELECT market,count(*) FROM commission GROUP BY market")) == {
                        market: residents * rounds for market, residents in expected_markets.items()
                    }
                assert all(settlements[(tokens[trade_partner(i, 1)], token)] == rounds
                           for i, token in enumerate(tokens))
                stocks = db.execute("SELECT stock FROM resource_stock WHERE place='숲'").fetchall()
                if not sustained:
                    assert stocks == [(max(0, 8 - count),)], stocks
                wood = fish = 0
                for index, token in enumerate(tokens):
                    raw_bag, raw_quality = db.execute("SELECT bag,quality FROM player WHERE token=?", (token,)).fetchone()
                    bag, quality = json.loads(raw_bag), json.loads(raw_quality)
                    wood += bag["나무"]
                    fish += bag["생선"]
                    if production:
                        _, _, item, score = production_recipes[market_by_resident[index]]
                        assert bag[item] == 2 * rounds
                        assert quality[item] == [score] * (2 * rounds)
                        reagent = "향풀" if item == "향풀차" else "소금"
                        assert bag[reagent] == 4 - 2 * rounds
                    else:
                        assert bag["산밤 보존식"] == 1
                        assert quality["산밤 보존식"] == [80]
                if production:
                    assert db.execute("SELECT count(*) FROM craft_job").fetchone() == (0,)
                    expected_receipts = [(token, command, rounds) for token in tokens
                                         for command in ("cancel_craft", "collect_craft")]
                    receipts = db.execute(
                        "SELECT token, command, count(*) FROM craft_receipt GROUP BY token, command"
                    ).fetchall()
                    assert sorted(receipts) == sorted(expected_receipts)
                    assert wood == (6 - 2 * rounds) * count + harvested
                    assert fish == 5 * count - 2 * rounds * (count - expected_markets["언덕 교역소"])
                else:
                    assert wood + stored["나무"] == 2 * count + harvested
                    assert fish + stored["생선"] == count
            print(f"{count} residents: {sum(map(len, timings.values()))} requests, "
                  f"{rejected} expected stock rejections, {denied} expected role rejections, no unexpected failures in "
                  f"{time.monotonic() - started:.1f} s; {harvested} gathered")
            for command, elapsed in timings.items():
                p95 = sorted(elapsed)[ceil(len(elapsed) * 0.95) - 1]
                print(f"  {command:14} n={len(elapsed):3} median={median(elapsed):7.1f} ms "
                      f"p95={p95:7.1f} ms max={max(elapsed):7.1f} ms "
                      f"median_body={median(sizes[command]):.0f} B")
    finally:
        village.doCleanups()


def run_supply_soak():
    """Keep two real HTTP sessions active across regrowth and a weather boundary."""
    village = test_server.VillageTest()
    try:
        village.setUp()
        owner, cook = [village.send("join", name=name)["token"]
                       for name in ("지속 보급 주민", "지속 조리 주민")]
        with sqlite3.connect(village.db) as db:
            db.execute("UPDATE world SET started_at=?", (int(time.time()) - 855,))
            db.execute("INSERT INTO warehouse_role(resident,role) VALUES (?,'keeper')", (cook,))
            db.execute("INSERT INTO warehouse_role(resident,role) VALUES (?,'manager')", (owner,))
        village.move(owner, "숲")
        for _ in range(8):
            village.send("gather", owner)
        village.move(owner, "물가")
        for _ in range(6):
            village.send("gather", owner)
        village.move(owner, "장터", "공동 창고")
        village.send("warehouse_deposit", owner, item="나무", quantity=3, request_id="soak-wood")
        village.send("warehouse_deposit", owner, item="생선", quantity=5, request_id="soak-fish")
        village.move(owner, "장터")
        village.move(cook, "숲", "물가", "장터", "공동 창고")
        beginning = time.monotonic()
        rounds, polls, cached = 0, 0, 0
        known_offers = {}
        weather, forest, market_stamps = set(), [], set()
        next_round = beginning
        while time.monotonic() - beginning < 65:
            if rounds < 5 and time.monotonic() >= next_round:
                if rounds == 0:
                    village.move(cook, "장터")
                orders = village.send("post_order", owner, item="원정 보존식", minimum=55,
                                      quantity=1, reward="나무", minutes=10,
                                      request_id=f"soak-order-{rounds}")["orders"]
                number = max(row["id"] for row in orders)
                accepted = village.send("accept_order", cook, id=number)["orders"]
                assignment = next(row["assignment"] for row in accepted if row["id"] == number)
                village.move(cook, "공동 창고")
                if rounds:
                    village.send("warehouse_deposit", cook, item="나무", quantity=1,
                                 request_id=f"soak-reward-{rounds}")
                for item in ("나무", "생선"):
                    fields = {"item": item, "quantity": 1, "request_id": f"soak-{item}-{rounds}"}
                    state = village.send("warehouse_withdraw", cook, **fields)
                    assert village.send("warehouse_withdraw", cook, **fields)["player"]["bag"] == state["player"]["bag"]
                if rounds == 2:
                    resident = village.send("status", cook)["warehouse"]["resident_id"]
                    village.move(owner, "공동 창고")
                    village.send("warehouse_permission", owner, resident_id=resident, enabled=False)
                    denied = village.send("status", cook)["warehouse"]
                    assert denied["role"] == "resident"
                    village.send("warehouse_withdraw", cook, item="생선", quantity=1,
                                 request_id="revoked-soak", expected=400)
                    village.send("warehouse_permission", owner, resident_id=resident, enabled=True)
                    assert village.send("status", cook)["warehouse"]["role"] == "keeper"
                    village.move(owner, "장터")
                village.move(cook, "장터", "모닥불")
                job = village.send("craft", cook, method="quick")["craft_job"]
                if rounds == 2:
                    village.stop_server(village.process)
                    village.start_server()
                pending = village.send("status", cook)["craft_job"]
                assert pending["job_id"] == job["job_id"]
                time.sleep(pending["remaining_ms"] / 1000 + 0.05)
                village.send("collect_craft", cook)
                village.move(cook, "장터")
                fields = {"id": number, "assignment": assignment}
                state = village.send("deliver_order", cook, **fields)
                assert village.send("deliver_order", cook, **fields)["player"]["bag"] == state["player"]["bag"]
                offer = village.send("offer", owner, item="생선", price="나무")
                number = next(row["id"] for row in offer["offers"] if row["mine"])
                market_stamps.add(offer["offer_stamp"])
                village.send("cancel", owner, id=number)
                rounds += 1
                next_round = beginning + rounds * 14
            for token in (owner, cook):
                known = known_offers.get(token)
                view = village.send("status", token, harvest_target="숲", offer_stamp=known)
                if view["offer_stamp"] == known:
                    assert view["offers_unchanged"] and "offers" not in view
                    cached += 1
                else:
                    assert "offers" in view
                known_offers[token] = view["offer_stamp"]
                weather.add(view["world"]["weather"])
                forest.append(view["harvest_route"]["stock"])
                polls += 1
            time.sleep(1)
        assert rounds == 5 and weather == {"가을", "찬비"}, (rounds, weather)
        assert min(forest) == 0 and max(forest) >= 2, (min(forest), max(forest))
        assert len(market_stamps) == rounds
        assert cached > 50, cached
        assert village.send("status", owner)["player"]["quality"]["원정 보존식"] == [55] * rounds
        village.move(cook, "공동 창고")
        stock = village.send("status", cook)["warehouse"]["stock"]
        assert (stock["나무"], stock["생선"]) == (2, 0), stock
        print(json.dumps({"elapsed": round(time.monotonic() - beginning, 1), "orders": rounds,
                          "polls": polls, "cached": cached, "weather": sorted(weather), "forest_max": max(forest),
                          "market_revisions": len(market_stamps)}, ensure_ascii=False))
    finally:
        village.doCleanups()


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    modes = parser.add_mutually_exclusive_group()
    modes.add_argument("--sustained", action="store_true")
    modes.add_argument("--supply-soak", action="store_true")
    modes.add_argument("--warehouse", action="store_true")
    modes.add_argument("--village", action="store_true")
    modes.add_argument("--regional", action="store_true")
    modes.add_argument("--three-regions", action="store_true")
    modes.add_argument("--regional-craft", action="store_true")
    modes.add_argument("--winter", action="store_true")
    modes.add_argument("--repairs", action="store_true")
    modes.add_argument("--western", action="store_true")
    modes.add_argument("--highland", action="store_true")
    modes.add_argument("--highland-orders", action="store_true")
    modes.add_argument("--ice-valley", action="store_true")
    modes.add_argument("--flint-regions", action="store_true")
    modes.add_argument("--valley-tea", action="store_true")
    modes.add_argument("--thaw-clay", action="store_true")
    modes.add_argument("--thaw-windbreak", action="store_true")
    modes.add_argument("--eastern-spring", action="store_true")
    modes.add_argument("--stone-orders", action="store_true")
    modes.add_argument("--tidal-trade", action="store_true")
    modes.add_argument("--tidal-trade-busy", action="store_true")
    modes.add_argument("--tidal-trade-poll", action="store_true")
    args = parser.parse_args()
    if args.supply_soak:
        run_supply_soak()
    elif args.sustained:
        run(20, sustained=True)
    elif args.tidal_trade or args.tidal_trade_busy or args.tidal_trade_poll:
        for residents in (20, 50):
            run(residents, tidal_trade=True, unrelated_offers=0 if args.tidal_trade else 250,
                tidal_poll=args.tidal_trade_poll)
    elif args.stone_orders:
        for residents in (20, 50):
            run(residents, stone_orders=True)
    elif args.eastern_spring:
        for residents in (20, 50):
            run(residents, eastern_spring=True)
    elif args.thaw_windbreak:
        for residents in (20, 50):
            run(residents, thaw_windbreak=True)
    elif args.thaw_clay:
        for residents in (20, 50):
            run(residents, thaw_clay=True)
    elif args.valley_tea:
        for residents in (20, 50):
            run(residents, valley_tea=True)
    elif args.flint_regions:
        for residents in (20, 50):
            run(residents, flint_regions=True)
    elif args.ice_valley:
        for residents in (20, 50):
            run(residents, ice_valley=True)
    elif args.highland_orders:
        for residents in (20, 50):
            run(residents, highland_orders=True)
    elif args.highland:
        for residents in (20, 50):
            run(residents, highland=True)
    elif args.western:
        for residents in (20, 50):
            run(residents, western=True)
    elif args.repairs:
        for residents in (20, 50):
            run(residents, repairs=True)
    elif args.winter:
        for residents in (20, 50):
            run(residents, winter=True)
    elif args.regional_craft:
        for residents in (20, 50):
            run(residents, regional=True, board=True, coastal=True, production=True)
    elif args.regional or args.three_regions:
        for residents in (20, 50):
            run(residents, regional=True, board=True, coastal=args.three_regions)
    elif args.warehouse or args.village:
        for residents in (20, 50):
            run(residents, warehouse=True, board=args.village)
    else:
        for residents in (5, 10, 20, 50):
            run(residents)
