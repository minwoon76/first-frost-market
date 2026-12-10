"""화면에 보내는 상태: 처음 접속(welcome), 매 0.1초 스냅샷, 테이블이 바뀌었을 때(content).

메시지 모양을 바꾸면 static/game.js 도 함께 바꿔야 한다 (디자인팀과 약속된 형식).
"""
from ..config import B, ITEMS, RECIPES, JOBS
from ..terrain import W, H, CELL, WRECK, WRECK_ANGLE, WRECK_LEN, WRECK_WID, DAY_LEN, NIGHT_LEN, CYCLE, dist, WATER


CLIENT_BALANCE = ("chamoe.guard", "frog.reach", "frog.many", "bureom.need", "ggot.young", "mole.reach", "muk.flood", "seol.reach", "balja.reach", "balja.life", "godrum.reach", "godrum.band", "jegi.time", "jegi.stamina", "rain.bow_reach", "sleep.wake_cold", "daram.reach", "daram.dig", "jangma.ash", "jebi.grow", "namul.dull", "jing.max_w", "kkachi.reach", "fox.reach", "fox.cord", "gamani.room", "gamani.max", "gamani.reach", "fly.reach", "fly.glow", "fly.cap", "slide.r", "slide.wall", "ibul.reach", "cheom.reach", "cheom.dark", "heat.shade", "snake.reach", "snake.catch", "hoe.reach", "hoe.need", "cave.reach", "taepung.reach", "taepung.rope", "book.reach", "book.paper", "onsil.reach", "onsil.glass", "onsil.wood", "jijin.scope_range", "glass.kiln", "glass.sun_dark", "dk.reach", "hanji.reach", "hanji.need", "jumak.reach", "rope.reach", "cat.reach", "cat.tame", "onsen.reach", "onsen.sight", "snow.reach", "snow.warn", "neol.reach", "neol.call", "naru.bank", "naru.gap", "naru.pair", "naru.fee", "naru.reach", "gang.range", "gang.min", "kimchi.batch", "kimchi.salt", "kimchi.home", "kimchi.range", "jul.reach", "jul.range", "jul.min", "bolt.reach", "bolt.splash", "bolt.near", "yeot.reach", "hawk.range", "hawk.tree", "time.season_days", "chim.hurt_below", "chim.reach", "sling.range", "pig.cap", "pig.feed_cap", "daedong.food", "daedong.reach", "ditch.reach", "ditch.bank", "ditch.level", "tongbal.bank", "tongbal.gap", "tongbal.cap", "road.gap", "sundial.window", "plow.soil", "ssireum.ring", "jangseung.range", "sot.fire", "sot.range", "beebox.settle", "beebox.cap", "swing.tree", "coop.hatch", "coop.max_eggs", "herbbed.grow", "herbbed.cap", "torchpost.radius", "torchpost.burn", "order.range", "wildfire.heat", "wed.trust", "craft.build_supply_range", "craft.store_supply_range", "village.fence_radius",
                  "guide.winter_food_days", "guide.winter_wood", "village.store_capacity", "spin.stalks", "loom.threads", "loom.time", "mill.cap", "mill.time", "mill.fee", "mill.bank", "mill.gap", "bridge.bank", "bridge.half", "bridge.gap", "bridge.max_width", "bronze.copper", "bronze.tin", "mirror.range", "jang.cap", "jang.time", "beacon.wood", "beacon.gap", "carve.cap", "well.river_gap", "well.gap", "ondol.wood", "ondol.near", "ondol.time", "snare.fire_gap", "hutch.cap", "hutch.breed_time", "hutch.food_cap", "rack.time", "rack.cap", "cairn.tall", "cairn.cap", "shoe.life", "archery.min_dist", "hunt.bow_range", "grainjar.cap", "mice.min", "levee.bank", "levee.gap", "levee.shield", "silk.cap", "silk.leaf_cap", "char.cap", "char.time", "ice.cap", "ice.food_cap", "ice.melt", "gak.range", "jige.load")


class ViewSystem:
    def content_tables(self):
        return {
            "recipes": {k: {"need": v["need"], "hint": v["hint"], "job": v.get("job"), "place": v.get("place", False),
                            "invent": v.get("invent", False), "fire": v.get("fire", False), "tools": v.get("tools", []),
                            "after": v.get("after"), "yield": v.get("yield", 1),
                            "upgrade_from": v.get("upgrade_from"), "upgrade_need": v.get("upgrade_need"), "home": v.get("home")}
                        for k, v in RECIPES.items()},
            "items": {k: v.get("desc", "") for k, v in ITEMS.items()},
            "foods": [k for k, v in ITEMS.items() if v.get("food") and not v["food"].get("poison") and not v["food"].get("tipsy") and not v["food"].get("ginseng") and not v["food"].get("keep")],
            "jobs": {k: {"clothes": v["clothes"], "talent": v["talent"], "color": v["color"], "stall": v.get("stall")} for k, v in JOBS.items()},
            "prices": {k: v.get("value", 1) for k, v in ITEMS.items()},
            "market": {"price_mult": B["market.price_mult"], "specialty_mult": B["market.specialty_mult"]},
            "food_val": {k: v["food"].get("hunger", 0) for k, v in ITEMS.items() if v.get("food")},
            # 화면의 안내가 쓰는 조정값 (관리자에서 바꾸면 content 로 다시 간다)
            "balance": {k: B[k] for k in CLIENT_BALANCE},
            "day_hunger": round(100 * (DAY_LEN + NIGHT_LEN * B["sleep.hunger_save"]) / max(1, B["person.hunger_drain_secs"])),
        }

    def welcome(self, p):
        msg = {
            "t": "welcome", "you": p.id, "W": W, "H": H, "cell": CELL, "terrain": self.rle,
            "res": [[r.id, r.kind, round(r.x, 1), round(r.y, 1), r.amt] for r in self.res.values()],
            "wreck": [WRECK[0], WRECK[1], WRECK_ANGLE, WRECK_LEN, WRECK_WID],
            "memories": self.memories_for(p),
            "day": DAY_LEN, "night": NIGHT_LEN,
        }
        msg.update(self.content_tables())
        return msg

    def content_message(self):
        return dict(t="content", **self.content_tables())

    def graves_list(self):
        return [[g.id, round(g.x, 1), round(g.y, 1), g.name, g.job, int(g.lived), g.cause, g.inv, g.notes, self.grave_weedy(g)]
                for g in self.graves.values()]

    def structs_list(self):
        return [[s.id, s.kind, round(s.x, 1), round(s.y, 1), s.owner, s.inv, s.village, s.name, s.job]
                for s in self.structs.values()]

    def villages_list(self):
        return [[v["id"], v["name"], round(v["x"], 1), round(v["y"], 1), v["founder"], sorted(v["members"]),
                 sorted(v["banned"]), v["founder_name"]] for v in self.villages.values()]

    def gear_of(self, p):
        """몸에 보이는 물건: 자리마다 하나 (items.json 의 wear) + 짐 부피(0~3)."""
        seen, out = set(), []
        for item in p.inv:
            slot = (ITEMS.get(item) or {}).get("wear")
            if slot and slot not in seen:
                seen.add(slot)
                out.append(item)
        if self.bongsua_on(p):
            out.append("nails")
        if getattr(p, "sled_on", False):
            out.append("sled")
        if p.inv.get("통나무배") and self.cell(p.x, p.y) == WATER and not self.river_frozen:
            out.append("canoe")
        if p.inv.get("지게"):
            out.append("jige")
        if p.inv.get("매"):
            out.append("hawk")
        if self.on_tower(p):
            out.append("tower")
        if self.riding(p):
            out.append("horse")
            if self.carting(p):
                out.append("cart")
        if self.dancing(p):
            out.append("tal")
        if self.giujeing(p):
            out.append("pray")
        if getattr(p, "spouse", None):
            out.append("wed")
        if self.drunk(p):
            out.append("drunk")
        elif self.tipsy(p):
            out.append("tipsy")
        if p.inv.get("옥 귀걸이"):
            out.append("jade")
        if getattr(p, "kite_h", 0) > 0:
            out.append("kite:" + str(int(p.kite_h)))
        if getattr(p, "dye", ""):
            out.append("dye:" + p.dye)
        cap = max(1, p.inv_cap())
        out.append(min(3, int(p.count() * 4 / cap)))
        return out

    def snapshot(self, viewer, res_diff, graves, structs=None):
        ps = []
        for p in self.people.values():
            if not p.present:
                continue
            flags = 0
            if p.run and abs(p.mx) + abs(p.my) > 0: flags |= 1
            if p.downed: flags |= 2
            if p.torch > 0: flags |= 4
            if p.phone_on: flags |= 8
            if p.action: flags |= 16
            if p.warmth < 25: flags |= 32
            if p.hp < 35: flags |= 64
            if getattr(p, "ill", ""): flags |= 128
            if p.inv.get("독버섯") and p.bot: flags |= 256
            if getattr(p, "ill", "") == "돌림병": flags |= 512   # 돌림병: 기침 (곁에 가면 옮는다)
            if p.hp < B["chim.hurt_below"]: flags |= 1024   # 침술: 다쳐 침을 맞을 만하다
            if self.wanted(p): flags |= 2048   # 포승줄: 수배된 도둑
            if self.bound(p): flags |= 4096   # 포승줄에 묶였다
            ps.append([p.id, round(p.x, 2), round(p.y, 2), round(p.facing, 2), flags,
                       self.label_for(viewer, p), p.color,
                       p.action["kind"] if p.action else None, self.mood_of(p), self.gear_of(p)])
        tod = self.tod
        s = {
            "t": "s", "time": round(self.t, 2), "tod": round(tod, 1), "dark": round(self.dark, 3),
            "dayNo": self.day_no, "night": self.is_night, "dusk": round(self.until_dusk()),
            "train": round(self.next_train - self.t, 1),
            "ps": ps,
            "ti": [[tg.id, round(tg.x, 2), round(tg.y, 2), round(tg.facing, 2), tg.state] for tg in self.tigers.values()
                   if tg.state not in ("waking",)],
            "fi": [[f.id, round(f.x, 2), round(f.y, 2), round(f.fuel), f.lit, f.pile, round(f.radius, 2)]
                   for f in self.fires.values()],
        }
        if res_diff:
            s["r"] = res_diff
        if graves is not None:
            s["g"] = graves
        if structs is not None:
            s["st"] = structs
            s["vl"] = self.villages_list()
        vx, vy = (viewer.x, viewer.y) if viewer is not None else (None, None)
        far = B["tower.sight"] if viewer is not None and self.on_tower(viewer) else 90   # 망루 위에선 멀리 보인다
        if viewer is not None and self.scoping(viewer):   # 망원경 (scope.py)
            far = max(far, self.scope_sight(viewer))
        s["an"] = [[a.id, a.kind, round(a.x, 2), round(a.y, 2), round(a.facing, 2)] + ([1] if getattr(a, "asleep", False) else []) for a in self.animals.values()
                   if vx is None or (abs(a.x - vx) < far and abs(a.y - vy) < far) or (a.kind in ("boar", "bear") and dist(a.x, a.y, vx, vy) < 260)]   # 멧돼지는 멀리서도 자취가 보인다 (숲을 헤집은 흔적)
        if viewer is not None and not any(a[1] in ("deer", "rabbit") for a in s["an"]):
            # 보이는 짐승이 없으면 가장 가까운 사냥감 자취를 알려 준다 (안내 화살표용)
            near = min((a for a in self.animals.values() if a.kind in ("deer", "rabbit")),
                       key=lambda a: dist(a.x, a.y, vx, vy), default=None)
            if near is not None and dist(near.x, near.y, vx, vy) < 400:
                s["tr"] = [round(near.x, 1), round(near.y, 1), near.kind]
        if viewer is not None and not any(a[1] == "pheasant" for a in s["an"]):   # 꿩 울음소리: 가장 가까운 꿩 자취 (꿩 장 안내용)
            near = min((a for a in self.animals.values() if a.kind == "pheasant"), key=lambda a: dist(a.x, a.y, vx, vy), default=None)
            if near is not None and dist(near.x, near.y, vx, vy) < 500:
                s["tp"] = [round(near.x, 1), round(near.y, 1), near.kind]
        if viewer is not None and not any(a[1] == "horse" for a in s["an"]):   # 말발굽 자국: 가장 가까운 들말 (들말 장 안내용)
            near = min((a for a in self.animals.values() if a.kind == "horse"), key=lambda a: dist(a.x, a.y, vx, vy), default=None)
            if near is not None:
                s["th"] = [round(near.x, 1), round(near.y, 1), near.kind]
        if viewer is not None and not any(a[1] == "bear" for a in s["an"]):   # 곰 발자국: 가장 가까운 곰 자취 (반달곰 장 안내용)
            near = min((a for a in self.animals.values() if a.kind == "bear"), key=lambda a: dist(a.x, a.y, vx, vy), default=None)
            if near is not None:
                s["tb"] = [round(near.x, 1), round(near.y, 1), near.kind]
        # 개: [id, x, y, 바라보는 쪽, 주인 id, 믿음, 상태(1 짖음 2 배고픔 4 기다려 8 배부름), 이름]
        s["dg"] = [[g.id, round(g.x, 2), round(g.y, 2), round(g.facing, 2), g.owner, round(g.trust),
                    (1 if self.t < g.bark_until else 0) | (2 if self.dog_hungry(g) else 0) | (4 if g.stay else 0) | (8 if self.t < g.full_until else 0),
                    g.name] for g in self.dogs.values() if vx is None or (abs(g.x - vx) < 90 and abs(g.y - vy) < 90)]
        if viewer is not None and not s["dg"]:   # 보이는 강아지가 없으면 가장 가까운 들개 강아지 자취 (안내 화살표용)
            pup = min((g for g in self.dogs.values() if g.owner is None), key=lambda g: dist(g.x, g.y, vx, vy), default=None)
            if pup is not None and dist(pup.x, pup.y, vx, vy) < 500:
                s["dt"] = [round(pup.x, 1), round(pup.y, 1)]
        s["wx"] = {"w": self.weather, "hail": self.hailing(), "fog": self.foggy(), "jangma": self.jangma_on(), "moon": round(self.moon_phase(), 3), "ice": self.icy(), "full": self.full_moon(), "seol": self.is_seol(), "ggot": self.ggot(), "daebo": self.bureom_day(), "dongji": self.is_dongji(), "samjit": self.is_samjit(), "dano": self.is_dano(), "bok": self.bok_name(), "chilseok": self.is_chilseok(), "sonagi": self.sonagi_on(), "seori": self.seori_state(), "sap": self.sap_flowing(), "ddalgi": self.ddalgi_ripe(), "pyogoWet": self.pyogo_wet(), "waspGone": self.wasp_gone_ids(), "yeoneo": self.yeoneo_run(), "ojak": self.ojak_on(), "dust": self.dusty(), "white": self.whiteout(), "quake": self.quake_state(), "typhoon": self.typhoon_state(), "heat": 2 if self.hot() else 1 if self.heatwave() else 0, "flood": round(self.flood, 2), "season": self.season}
        s["sm"] = self.smudged_fires()
        s["sp"] = self.sparrow_view()
        s["lc"] = self.locust_view()
        s["bt"] = self.bolt_view(vx, vy)
        s["ct"] = self.cat_view()
        s["dk"] = self.dk_view(vx, vy)
        s["os"] = [[sx, sy] for sx, sy in self.onsen if abs(sx - vx) < B["onsen.sight"] and abs(sy - vy) < B["onsen.sight"]]
        s["ls"] = self.slide_view(vx, vy)   # 산사태 (sansatae.py)
        s["ff"] = self.fly_view(vx, vy)   # 반딧불이 (banddi.py)
        s["yo"] = self.yeoneo_view(vx, vy)   # 연어 (yeoneo.py)
        s["jj"] = self.jj_view(vx, vy) if hasattr(self, "jj_swarms") else []   # 고추잠자리 (jamjari.py)
        s["fo"] = self.fox_view()   # 여우 (yeou.py)
        s["kk"] = self.kkachi_view(vx, vy)   # 까치 (kkachi.py)
        s["dr"] = self.daram_view(vx, vy) if vx is not None else []   # 가을 다람쥐 (daram.py)
        s["rb"] = self.rainbow_view()   # 무지개 (mujigae.py)
        s["sw"] = self.swarm_view(vx, vy)   # 분봉 벌 떼 (bunbong.py)
        s["pg"] = self.paengi_view(vx, vy)   # 팽이 (paengi.py)
        s["gr"] = self.gireogi_view(vx, vy)   # 기러기 떼 (gireogi.py)
        s["ms"] = self.mulsu_view(vx, vy)   # 물수제비 (mulsu.py)
        s["mk"] = self.muk_view(vx, vy)   # 멱감기 (mukgam.py)
        s["dp"] = [x.id for x in list(self.tigers.values()) + list(self.animals.values()) if self.t < getattr(x, "dok_until", 0.0)]   # 독 오른 짐승 (dokhwasal.py)
        s["fp"] = self.balja_view(vx, vy)   # 눈 위 발자국 (balja.py)
        s["jg"] = self.jegi_view(vx, vy)   # 제기차기 (jegi.py)
        s["jb"] = self.jebi_view(vx, vy)   # 떨어진 제비 새끼 (jebi.py)
        s["sn"] = self.snake_view(vx, vy)   # 독사 (snake.py)
        s["cv"] = [[i, sx, sy] for i, (sx, sy) in enumerate(self.caves) if abs(sx - vx) < 90 and abs(sy - vy) < 90]   # 굴 어귀 (cave.py)
        s["gg"] = self.gang_view()
        s["wl"] = self.wolf_view()
        s["wf"] = [[w["id"], round(w["x"], 1), round(w["y"], 1), round(w["left"])] for w in self.wildfires.values()
                   if vx is None or (abs(w["x"] - vx) < 120 and abs(w["y"] - vy) < 120)]
        if viewer:
            a = viewer.action
            s["me"] = {
                "id": viewer.id, "name": viewer.name, "job": viewer.job,
                "alive": viewer.alive, "downed": viewer.downed, "downedLeft": round(viewer.downed_left, 1),
                "waiting": viewer.waiting_train,
                "hp": round(viewer.hp, 1), "hunger": round(viewer.hunger, 1), "warmth": round(viewer.warmth, 1),
                "stamina": round(viewer.stamina), "inv": viewer.inv, "cap": viewer.inv_cap(), "torch": round(viewer.torch),
                "phone": round(viewer.phone_batt), "phoneOn": viewer.phone_on, "lighter": viewer.lighter,
                "whistle": viewer.whistle, "lived": round(self.t - viewer.born), "nights": viewer.nights,
                "act": [a["kind"], round(1 - (a["end"] - self.t) / a["dur"], 2)] if a else None,
                "safe": self.is_safe(viewer) if viewer.active else None,
                "knows": sorted(getattr(viewer, "knows", ())),
                "mastered": sorted(getattr(viewer, "mastered", ())),
                "village": getattr(viewer, "village", None),
                "shelter": bool(self.in_shelter(viewer.x, viewer.y)),
                "bowKills": getattr(viewer, "bow_kills", 0),
                "waterings": getattr(viewer, "waterings", 0),
                "beanHarv": getattr(viewer, "bean_harvests", 0),
                "fallHarv": getattr(viewer, "autumn_harvests", 0),
                "fish": getattr(viewer, "fish_caught", 0),
                "holes": getattr(viewer, "ice_holes", 0),
                "iceFish": getattr(viewer, "ice_fish", 0),
                "dogFeeds": getattr(viewer, "dog_feeds", 0),
                "dogCatch": getattr(viewer, "dog_catches", 0),
                "dogBarks": getattr(viewer, "dog_barks", 0),
                "dogSaves": getattr(viewer, "dog_saves", 0),
                "dogNights": getattr(viewer, "dog_nights", 0),
                "feastCalls": getattr(viewer, "feast_calls", 0),
                "baits": getattr(viewer, "baits", 0), "trapCatch": getattr(viewer, "trap_catches", 0),
                "trapKills": getattr(viewer, "trap_kills", 0), "tigerHelps": getattr(viewer, "tiger_helps", 0),
                "tigerTales": getattr(viewer, "tiger_tales", 0), "tigerKills": getattr(viewer, "kills", 0),
                "kilnFires": getattr(viewer, "kiln_fires", 0), "smelts": getattr(viewer, "smelts", 0),
                "bellRings": getattr(viewer, "bell_rings", 0), "bellScares": getattr(viewer, "bell_scares", 0),
                "spins": getattr(viewer, "spins", 0), "threads": getattr(viewer, "threads", 0), "netFish": getattr(viewer, "net_fish", 0),
                "weaves": getattr(viewer, "weaves", 0), "cloths": getattr(viewer, "cloths", 0), "clothGifts": getattr(viewer, "cloth_gifts", 0),
                "ill": getattr(viewer, "ill", ""), "illT": round(getattr(viewer, "ill_t", 0.0)), "ills": getattr(viewer, "ills", 0), "illCures": getattr(viewer, "ill_cures", 0),
                "mills": getattr(viewer, "mills", 0), "flour": getattr(viewer, "flour", 0), "millFees": getattr(viewer, "mill_fees", 0), "millGuests": getattr(viewer, "mill_guests", 0), "tteokGifts": getattr(viewer, "tteok_gifts", 0), "crossings": getattr(viewer, "bridge_crossings", 0), "bridgeUsers": getattr(viewer, "bridge_users", 0), "bronzeCasts": getattr(viewer, "bronze_casts", 0), "bronzes": getattr(viewer, "bronzes", 0), "mirrorFlashes": getattr(viewer, "mirror_flashes", 0), "mirrorSeen": getattr(viewer, "mirror_seen", 0), "jangPuts": getattr(viewer, "jang_puts", 0), "jangMade": getattr(viewer, "jang_made", 0), "jangGifts": getattr(viewer, "jang_gifts", 0), "beaconLights": getattr(viewer, "beacon_lights", 0), "beaconAnswers": getattr(viewer, "beacon_answers", 0), "carvings": getattr(viewer, "carvings", 0), "rockReads": getattr(viewer, "rock_reads", 0), "carveTaught": getattr(viewer, "carve_taught", 0), "saltGifts": getattr(viewer, "salt_gifts", 0), "wellDraws": getattr(viewer, "well_draws", 0), "wellUsers": getattr(viewer, "well_users", 0), "wellDrinks": getattr(viewer, "well_drinks", 0), "ondolFires": getattr(viewer, "ondol_fires", 0), "ondolNights": getattr(viewer, "ondol_nights", 0), "ondolGuests": getattr(viewer, "ondol_guests", 0), "stings": getattr(viewer, "hive_stings", 0), "honeyTakes": getattr(viewer, "honey_takes", 0), "honeyGifts": getattr(viewer, "honey_gifts", 0), "candlesLit": getattr(viewer, "candles_lit", 0), "flutePlays": getattr(viewer, "flute_plays", 0), "fluteListeners": getattr(viewer, "flute_listeners", 0), "fluteBest": getattr(viewer, "flute_best", 0), "snareBaits": getattr(viewer, "snare_baits", 0), "rabbitsCaught": getattr(viewer, "rabbits_caught", 0), "rabbitsBorn": getattr(viewer, "rabbits_born", 0), "hutchTakes": getattr(viewer, "hutch_takes", 0), "boarKills": getattr(viewer, "boar_kills", 0), "boarShares": getattr(viewer, "boar_shares", 0), "mukGifts": getattr(viewer, "muk_gifts", 0), "mushWarns": getattr(viewer, "mush_warns", 0), "rackHangs": getattr(viewer, "rack_hangs", 0), "driedTakes": getattr(viewer, "dried_takes", 0), "driedGifts": getattr(viewer, "dried_gifts", 0), "cairnStones": getattr(viewer, "cairn_stones", 0), "cairnWishes": getattr(viewer, "cairn_wishes", 0), "cairnHelpers": getattr(viewer, "cairn_helpers", 0), "shoeWalk": round(getattr(viewer, "shoe_walk", 0.0)), "shoeLeft": round(getattr(viewer, "shoe_left", 0.0)), "shoesWorn": getattr(viewer, "shoes_worn", 0), "shoeGifts": getattr(viewer, "shoe_gifts", 0), "dyes": getattr(viewer, "dyes", 0), "dyeGifts": getattr(viewer, "dye_gifts", 0), "archery": getattr(viewer, "archery", 0.0), "archeryShots": getattr(viewer, "archery_shots", 0), "archeryHits": getattr(viewer, "archery_hits", 0), "archeryWins": getattr(viewer, "archery_wins", 0), "kiteFlights": getattr(viewer, "kite_flights", 0), "kiteBest": getattr(viewer, "kite_best", 0), "kiteWatchers": getattr(viewer, "kite_watchers", 0), "miceLosses": getattr(viewer, "mice_losses", 0), "jarGrainPuts": getattr(viewer, "jar_grain_puts", 0), "sledOn": getattr(viewer, "sled_on", False), "sledWalk": round(getattr(viewer, "sled_walk", 0.0)), "levees": getattr(viewer, "levees", 0), "leveeFixes": getattr(viewer, "levee_fixes", 0), "leveeSaves": getattr(viewer, "levee_saves", 0), "canoeWalk": round(getattr(viewer, "canoe_walk", 0.0)), "canoeFish": getattr(viewer, "canoe_fish", 0), "jadePledges": getattr(viewer, "jade_pledges", 0), "jadeFeeds": getattr(viewer, "jade_feeds", 0), "jadeSaves": getattr(viewer, "jade_saves", 0), "jadeFriends": len(self.jade_friends(viewer)), "silkWorms": getattr(viewer, "silk_worms", 0), "silkCocoons": getattr(viewer, "silk_cocoons", 0), "silkGifts": getattr(viewer, "silk_gifts", 0), "charLoads": getattr(viewer, "char_loads", 0), "charTakes": getattr(viewer, "char_takes", 0), "charMade": getattr(viewer, "char_made", 0), "coalBurns": getattr(viewer, "coal_burns", 0), "iceBlocks": getattr(viewer, "ice_blocks", 0), "icePuts": getattr(viewer, "ice_puts", 0), "iceFoodPuts": getattr(viewer, "ice_food_puts", 0), "iceGifts": getattr(viewer, "ice_gifts", 0), "towerLooks": getattr(viewer, "tower_looks", 0), "towerWarns": getattr(viewer, "tower_warns", 0), "towerHunt": getattr(viewer, "tower_hunt", 0), "gakHits": getattr(viewer, "gak_hits", 0), "gakKills": getattr(viewer, "gak_kills", 0), "jigeLoads": getattr(viewer, "jige_loads", 0), "pheasants": getattr(viewer, "pheasants", 0), "featherHits": getattr(viewer, "feather_hits", 0), "sotdaePrays": getattr(viewer, "sotdae_prays", 0), "sotdaeWards": getattr(viewer, "sotdae_wards", 0), "sotdaeJoins": getattr(viewer, "sotdae_joins", 0), "yutPlays": getattr(viewer, "yut_plays", 0), "yutWins": getattr(viewer, "yut_wins", 0), "yutMo": getattr(viewer, "yut_mo", 0), "yutCrowd": getattr(viewer, "yut_crowd", 0), "drumBeats": getattr(viewer, "drum_beats", 0), "drumListeners": getattr(viewer, "drum_listeners", 0), "heungGathers": getattr(viewer, "heung_gathers", 0), "brews": getattr(viewer, "brews", 0), "bearKills": getattr(viewer, "bear_kills", 0), "wheelPots": getattr(viewer, "wheel_pots", 0), "horsesTamed": getattr(viewer, "horses_tamed", 0), "cartHaul": getattr(viewer, "cart_haul", 0), "mountedHits": getattr(viewer, "mounted_hits", 0), "yeonjaFlour": getattr(viewer, "yeonja_flour", 0), "owlSet": getattr(viewer, "owl_set", 0), "owlIn": getattr(viewer, "owl_in", 0), "owlBones": getattr(viewer, "owl_bones", 0), "owlSaves": getattr(viewer, "owl_saves", 0), "bongsuaFound": getattr(viewer, "bongsua_found", 0), "bongsuaDyed": getattr(viewer, "bongsua_dyed", 0), "bongsuaPairs": getattr(viewer, "bongsua_pairs", 0), "bongsuaWishes": getattr(viewer, "bongsua_wishes", 0), "bongsuaWards": getattr(viewer, "bongsua_wards", 0), "nailsLeft": max(0, getattr(viewer, "bongsua_until", -1) - self.day_no + 1), "waspStings": getattr(viewer, "wasp_stings", 0), "waspBurned": getattr(viewer, "wasp_burned", 0), "mikuCaught": getattr(viewer, "miku_caught", 0), "chueoEaten": getattr(viewer, "chueo_eaten", 0), "nurungGot": getattr(viewer, "nurung_got", 0), "sungnyungDrunk": getattr(viewer, "sungnyung_drunk", 0), "sungnyungCured": getattr(viewer, "sungnyung_cured", 0), "oksusuSeeds": getattr(viewer, "oksusu_seeds", 0), "oksusuHarvests": getattr(viewer, "oksusu_harvests", 0), "oksusuLost": getattr(viewer, "oksusu_lost", 0), "oksusuSaved": getattr(viewer, "oksusu_saved", 0), "oksusuEaten": getattr(viewer, "oksusu_eaten", 0), "pyogoSet": getattr(viewer, "pyogo_set", 0), "pyogoPicked": getattr(viewer, "pyogo_picked", 0), "pyogoEaten": getattr(viewer, "pyogo_eaten", 0), "pyogoGuk": getattr(viewer, "pyogo_guk", 0), "ddalgiFound": getattr(viewer, "ddalgi_found", 0), "ddalgiRotted": getattr(viewer, "ddalgi_rotted", 0), "ddalgiEaten": getattr(viewer, "ddalgi_eaten", 0), "ddalgiCheong": getattr(viewer, "ddalgi_cheong", 0), "ddalgiDrunk": getattr(viewer, "ddalgi_drunk", 0), "sapSet": getattr(viewer, "sap_set", 0), "sapCups": getattr(viewer, "sap_cups", 0), "sapDrunk": getattr(viewer, "sap_drunk", 0), "boriFound": getattr(viewer, "bori_found", 0), "boriHarvests": getattr(viewer, "bori_harvests", 0), "boriTreads": getattr(viewer, "bori_treads", 0), "boriLost": getattr(viewer, "bori_lost", 0), "boriEaten": getattr(viewer, "bori_eaten", 0), "seoriSeen": getattr(viewer, "seori_seen", 0), "seoriFirst": getattr(viewer, "seori_first", 0), "seoriLost": getattr(viewer, "seori_lost", 0), "seoriSaved": getattr(viewer, "seori_saved", 0), "seoriCovers": getattr(viewer, "seori_covers", 0), "seoriSweet": getattr(viewer, "seori_sweet", 0), "moSeeded": getattr(viewer, "mo_seeded", 0), "moPulled": getattr(viewer, "mo_pulled", 0), "moPlanted": getattr(viewer, "mo_planted", 0), "moSongs": getattr(viewer, "mo_songs", 0), "moHarvests": getattr(viewer, "mo_harvests", 0), "ttokHits": getattr(viewer, "ttok_hits", 0), "ttokMade": getattr(viewer, "ttok_made", 0), "ttokDuets": getattr(viewer, "ttok_duets", 0), "ttokEaten": getattr(viewer, "ttok_eaten", 0), "hwaroSet": getattr(viewer, "hwaro_set", 0), "hwaroFills": getattr(viewer, "hwaro_fills", 0), "hwaroNights": getattr(viewer, "hwaro_nights", 0), "hwaroEmbers": getattr(viewer, "hwaro_embers", 0),
            "daljipBuilt": getattr(viewer, "daljip_built", 0), "daljipLit": getattr(viewer, "daljip_lit", 0), "daljipCount": getattr(viewer, "daljip_count", 0), "daljipWard": self.t < getattr(viewer, "daljip_until", 0.0),
            "sonagiDry": round(getattr(viewer, "sonagi_dry", 0.0)), "toranLeaves": getattr(viewer, "toran_leaves", 0), "toranRoots": getattr(viewer, "toran_roots", 0),
            "memilFound": getattr(viewer, "memil_found", 0), "memilHarvests": getattr(viewer, "memil_harvests", 0), "memilViews": getattr(viewer, "memil_views", 0), "memilToday": getattr(viewer, "memil_view_day", -1) == self.day_no,
            "urungGot": getattr(viewer, "urung_got", 0), "urungPaddies": getattr(viewer, "urung_paddies", 0), "urungJars": getattr(viewer, "urung_jars", 0), "urungGaksi": getattr(viewer, "urung_gaksi", 0),
            "kimPulled": getattr(viewer, "kim_pulled", 0), "kimSongs": getattr(viewer, "kim_songs", 0),
            "salmonCaught": getattr(viewer, "salmon_caught", 0), "salmonSpeared": getattr(viewer, "salmon_speared", 0), "snowRolled": getattr(viewer, "snow_rolled", 0), "snowmen": getattr(viewer, "snowmen", 0), "snowThrows": getattr(viewer, "snow_throws", 0), "snowHits": getattr(viewer, "snow_hits", 0), "snowmanWolf": getattr(viewer, "snowman_wolf", 0), "leavesFound": getattr(viewer, "leaves_found", 0), "danpungViews": getattr(viewer, "danpung_views", 0), "danpungWith": getattr(viewer, "danpung_with", 0), "danpungToday": getattr(viewer, "danpung_day", None) == self.day_no, "jjCaught": getattr(viewer, "jj_caught", 0), "jjReads": getattr(viewer, "jj_reads", 0), "jjRain": getattr(viewer, "jj_rain", 0), "geolgyoCount": getattr(viewer, "geolgyo_count", 0), "geolgyoDone": getattr(viewer, "geolgyo_year", None) == self.seol_year(), "geolgyo": max(0, round(getattr(viewer, "geolgyo_until", 0.0) - self.t)), "chilseokCouple": getattr(viewer, "chilseok_couple", 0), "hobakSeeds": getattr(viewer, "hobak_seeds", 0), "hobakHarvests": getattr(viewer, "hobak_harvests", 0), "hobakjukEaten": getattr(viewer, "hobakjuk_eaten", 0), "hobakjukWinter": getattr(viewer, "hobakjuk_winter", 0), "dakTaken": getattr(viewer, "dak_taken", 0), "boknalEaten": getattr(viewer, "boknal_eaten", 0), "boknalBok": getattr(viewer, "boknal_bok", 0), "boknal": max(0, round(getattr(viewer, "boknal_until", 0.0) - self.t)), "maemiShells": getattr(viewer, "maemi_shells", 0), "maemiCured": getattr(viewer, "maemi_cured", 0), "maemiCaught": getattr(viewer, "maemi_caught", 0), "maemiBaits": getattr(viewer, "maemi_baits", 0), "swarmSeen": getattr(viewer, "swarm_seen", 0), "swarmCaught": getattr(viewer, "swarm_caught", 0), "swarmLost": getattr(viewer, "swarm_lost", 0), "changpoFound": getattr(viewer, "changpo_found", 0), "changpoWashes": getattr(viewer, "changpo_washes", 0), "changpoDano": getattr(viewer, "changpo_dano", 0), "changpo": max(0, round(getattr(viewer, "changpo_until", 0.0) - self.t)), "jindalFound": getattr(viewer, "jindal_found", 0), "cheolKnown": bool(getattr(viewer, "cheol_known", False)), "hwajeonMade": getattr(viewer, "hwajeon_made", 0), "hwajeonParties": getattr(viewer, "hwajeon_parties", 0), "patFound": getattr(viewer, "pat_found", 0), "patjukEaten": getattr(viewer, "patjuk_eaten", 0), "patjukDongji": getattr(viewer, "patjuk_dongji", 0), "patjuk": max(0, round(getattr(viewer, "patjuk_until", 0.0) - self.t)), "paengiSpins": getattr(viewer, "paengi_spins", 0), "paengiBest": getattr(viewer, "paengi_best", 0), "paengiWins": getattr(viewer, "paengi_wins", 0), "paengiIce": bool(viewer and self.paengi_ice(viewer)), "gireogiSeen": getattr(viewer, "gireogi_seen", 0), "gireogiWed": bool(getattr(viewer, "gireogi_wed", False)), "gireogiNear": bool(viewer and self.gireogi_near(viewer)), "songLeaves": getattr(viewer, "song_leaves", 0), "songMade": getattr(viewer, "song_made", 0), "songShared": getattr(viewer, "song_shared", 0), "daenamuCut": getattr(viewer, "daenamu_cut", 0), "juksunDug": getattr(viewer, "juksun_dug", 0), "daetongEaten": getattr(viewer, "daetong_eaten", 0), "melonSeeds": getattr(viewer, "melon_seeds", 0), "melonHarvests": getattr(viewer, "melon_harvests", 0), "melonLost": getattr(viewer, "melon_lost", 0), "sikhyeDrunk": getattr(viewer, "sikhye_drunk", 0), "frogCaught": getattr(viewer, "frog_caught", 0), "bureomCount": getattr(viewer, "bureom_count", 0), "bureomWards": getattr(viewer, "bureom_wards", 0), "bureomDone": getattr(viewer, "bureom_year", None) == self.seol_year(), "bureom": max(0, round(getattr(viewer, "bureom_until", 0.0) - self.t)), "chikFound": getattr(viewer, "chik_found", 0), "chikEaten": getattr(viewer, "chik_eaten", 0), "chik": max(0, round(getattr(viewer, "chik_until", 0.0) - self.t)), "daseulPicks": getattr(viewer, "daseul_picks", 0), "daseulNight": getattr(viewer, "daseul_night", 0), "daseulEaten": getattr(viewer, "daseul_eaten", 0), "ggotSeen": getattr(viewer, "ggot_seen", 0), "ggotLost": getattr(viewer, "ggot_lost", 0), "ggotSaved": getattr(viewer, "ggot_saved", 0), "ggotCovers": getattr(viewer, "ggot_covers", 0), "mulsuThrows": getattr(viewer, "mulsu_throws", 0), "mulsuBest": getattr(viewer, "mulsu_best", 0), "mulsuFar": getattr(viewer, "mulsu_far", 0), "bamFound": getattr(viewer, "bam_found", 0), "bamRoasts": getattr(viewer, "bam_roasts", 0), "bamPops": getattr(viewer, "bam_pops", 0), "moleCatches": getattr(viewer, "mole_catches", 0), "moleLost": getattr(viewer, "mole_lost", 0), "molePinwheels": getattr(viewer, "mole_pinwheels", 0), "cottonSeeds": getattr(viewer, "cotton_seeds", 0), "cottonHarvests": getattr(viewer, "cotton_harvests", 0), "mukCount": getattr(viewer, "muk_count", 0), "mukWater": self.muk_water(viewer), "dokFound": getattr(viewer, "dok_found", 0), "dokHits": getattr(viewer, "dok_hits", 0), "dokKills": getattr(viewer, "dok_kills", 0), "seolBows": getattr(viewer, "seol_bows", 0), "seolGot": getattr(viewer, "seol_got", 0), "seolAge": getattr(viewer, "seol_age", 0), "seolAte": getattr(viewer, "seol_year", None) == self.seol_year(), "seolBowed": [int(k) for k, v in (getattr(viewer, "seol_bowed", None) or {}).items() if v == self.seol_year()], "baljaReads": getattr(viewer, "balja_reads", 0), "baljaTiger": getattr(viewer, "balja_tiger", 0), "pineFound": getattr(viewer, "pine_found", 0), "pineLit": getattr(viewer, "pine_lit", 0), "godrumHits": getattr(viewer, "godrum_hits", 0), "godrumKnocks": getattr(viewer, "godrum_knocks", 0), "godrumIce": getattr(viewer, "godrum_ice", 0), "jegiKicks": getattr(viewer, "jegi_kicks", 0), "jegiBest": getattr(viewer, "jegi_best", 0), "jegiSkill": getattr(viewer, "jegi_skill", 0), "jegiCheers": getattr(viewer, "jegi_cheers", 0), "bowSeen": getattr(viewer, "bow_seen", 0), "bowFound": getattr(viewer, "bow_found", 0), "binpanSlips": getattr(viewer, "binpan_slips", 0), "binpanSafe": round(getattr(viewer, "binpan_safe", 0.0)), "binpanSeen": getattr(viewer, "binpan_seen", 0), "dalWishes": getattr(viewer, "dal_wishes", 0), "dalWith": getattr(viewer, "dal_with", 0), "dalTonight": getattr(viewer, "dal_full", None) == self.day_no, "dal": max(0, round(getattr(viewer, "dal_until", 0.0) - self.t)), "daramCaches": getattr(viewer, "daram_caches", None) or [], "daramWatch": getattr(viewer, "daram_watch", 0), "daramDug": getattr(viewer, "daram_dug", 0), "daramAcorns": getattr(viewer, "daram_acorns", 0), "daramRest": max(0, round(getattr(viewer, "daram_rest", 0.0) - self.t)), "jangmaSeen": getattr(viewer, "jangma_seen", 0), "jangmaMold": getattr(viewer, "jangma_mold", 0), "jangmaSaved": getattr(viewer, "jangma_saved", 0), "jebiNests": getattr(viewer, "jebi_nests", 0), "jebiMended": getattr(viewer, "jebi_mended", 0), "jebiSeeds": getattr(viewer, "jebi_seeds", 0), "bakPlanted": getattr(viewer, "bak_planted", 0), "bakTaken": getattr(viewer, "bak_taken", 0), "bagajiWaters": getattr(viewer, "bagaji_waters", 0), "namul": max(0, round(getattr(viewer, "namul_until", 0.0) - self.t)), "namulFound": getattr(viewer, "namul_found", 0), "namulEaten": getattr(viewer, "namul_eaten", 0), "namulDull": round(getattr(viewer, "namul_dull", 0.0)), "jingBuilt": getattr(viewer, "jing_built", 0), "kkachi": max(0, round(getattr(viewer, "kkachi_until", 0.0) - self.t)), "kkachiFeeds": getattr(viewer, "kkachi_feeds", 0), "kkachiSnakes": getattr(viewer, "kkachi_snakes", 0), "kkachiWarns": getattr(viewer, "kkachi_warns", 0), "gloveSecs": round(getattr(viewer, "glove_secs", 0.0)), "fogSeen": getattr(viewer, "fog_seen", 0), "fogBells": getattr(viewer, "fog_bells", 0), "fogLed": getattr(viewer, "fog_led", 0), "fogFish": getattr(viewer, "fog_fish", 0), "fogLost": self.fog_lost(viewer), "fogGuided": self.fog_guided(viewer), "foxSeen": getattr(viewer, "fox_seen", 0), "foxSnares": getattr(viewer, "fox_snares", 0), "foxWards": getattr(viewer, "fox_wards", 0), "foxCaught": getattr(viewer, "fox_caught", 0), "foxLosses": getattr(viewer, "fox_losses", 0), "foxPelts": getattr(viewer, "fox_pelts", 0), "foxWarn": self.fox_warn(viewer), "gamaniMade": getattr(viewer, "gamani_made", 0), "gamaniLaid": getattr(viewer, "gamani_laid", 0), "gamaniGifts": getattr(viewer, "gamani_gifts", 0), "flies": getattr(viewer, "flies", 0), "flyCaught": getattr(viewer, "fly_caught", 0), "flyReads": getattr(viewer, "fly_reads", 0), "slideSeen": getattr(viewer, "slide_seen", 0), "slideHits": getattr(viewer, "slide_hits", 0), "slideDodged": getattr(viewer, "slide_dodged", 0), "chukdaeSaves": getattr(viewer, "chukdae_saves", 0), "ibulLaid": getattr(viewer, "ibul_laid", 0), "ibulGifts": getattr(viewer, "ibul_gifts", 0), "ibulSleep": round(getattr(viewer, "ibul_sleep", 0.0)), "ashNear": int(getattr(self.ash_near(viewer), "ash", 0)) if self.ash_near(viewer) else 0, "ashTaken": getattr(viewer, "ash_taken", 0), "soapMade": getattr(viewer, "soap_made", 0), "soapWashes": getattr(viewer, "soap_washes", 0), "soapSaves": getattr(viewer, "soap_saves", 0), "clean": max(0, round(getattr(viewer, "clean_until", 0.0) - self.t)), "washWater": bool(self.wash_water(viewer)), "starGazes": getattr(viewer, "star_gazes", 0), "starWarns": getattr(viewer, "star_warns", 0), "starHeard": getattr(viewer, "star_heard", 0), "starTonight": getattr(viewer, "star_night", None) == self.night_index, "heat": round(getattr(viewer, "heat", 0.0)), "heatSeen": getattr(viewer, "heat_seen", 0), "heatStrokes": getattr(viewer, "heat_strokes", 0), "heatDrinks": getattr(viewer, "heat_drinks", 0), "heatSafe": getattr(viewer, "heat_safe", 0), "snakeSeen": getattr(viewer, "snake_seen", 0), "snakeBites": getattr(viewer, "snake_bites", 0), "snakesCaught": getattr(viewer, "snakes_caught", 0), "snakeDodged": getattr(viewer, "snake_dodged", 0), "limeMade": getattr(viewer, "lime_made", 0), "hoeDone": getattr(viewer, "hoe_done", 0), "hoeHelps": getattr(viewer, "hoe_helps", 0), "caveFound": len(getattr(viewer, "cave_found", None) or []), "caveTrips": getattr(viewer, "cave_trips", 0), "crystals": getattr(viewer, "crystals", 0), "caveAll": [list(c) for c in self.caves], "caveToday": [int(k) for k, v in (getattr(viewer, "cave_day", None) or {}).items() if v == self.day_no], "taepungTies": getattr(viewer, "taepung_ties", 0), "taepungHelps": getattr(viewer, "taepung_helps", 0), "taepungSaved": getattr(viewer, "taepung_saved", 0), "booksWritten": getattr(viewer, "books_written", 0), "booksRead": getattr(viewer, "books_read", 0), "bookReaders": getattr(viewer, "book_readers", 0), "scoping": self.scoping(viewer), "scopeLooks": getattr(viewer, "scope_looks", 0), "scopeTigers": getattr(viewer, "scope_tigers", 0), "onsilBuilt": getattr(viewer, "onsil_built", 0), "onsilWinter": getattr(viewer, "onsil_winter", 0), "quakeWarn": self.quake_at is not None and viewer.id in self._quake_warned, "jijinSeen": getattr(viewer, "jijin_seen", 0), "jijinSafe": getattr(viewer, "jijin_safe", 0), "jijinHurt": getattr(viewer, "jijin_hurt", 0), "jidongWarned": getattr(viewer, "jidong_warned", 0), "sandFound": getattr(viewer, "sand_found", 0), "glassMade": getattr(viewer, "glass_made", 0), "sunFires": getattr(viewer, "sun_fires", 0), "dkSeen": getattr(viewer, "dk_seen", 0), "dkTricked": getattr(viewer, "dk_tricked", 0), "dkTreasures": getattr(viewer, "dk_treasures", 0), "barkPeeled": getattr(viewer, "bark_peeled", 0), "changhoDone": getattr(viewer, "changho_done", 0), "lettersSent": getattr(viewer, "letters_sent", 0), "jumakGuests": getattr(viewer, "jumak_guests", 0), "jumakEarned": getattr(viewer, "jumak_earned", 0), "jumakTaken": getattr(viewer, "jumak_taken", 0), "ropeBinds": getattr(viewer, "rope_binds", 0), "ropeReturned": getattr(viewer, "rope_returned", 0), "wanted": self.wanted(viewer), "bound": self.bound(viewer), "catsTamed": getattr(viewer, "cats_tamed", 0), "catFeeds": getattr(viewer, "cat_feeds", 0), "catMice": getattr(viewer, "cat_mice", 0), "jachulFound": getattr(viewer, "jachul_found", 0), "compassWalk": round(getattr(viewer, "compass_walk", 0.0)), "onsenFound": len(getattr(viewer, "onsen_found", None) or []), "onsenBaths": getattr(viewer, "onsen_baths", 0), "onsenCures": getattr(viewer, "onsen_cures", 0), "onsenAll": [list(s) for s in self.onsen], "snowSweeps": getattr(viewer, "snow_sweeps", 0), "snowSwept": getattr(viewer, "snow_swept", 0), "snowHelps": getattr(viewer, "snow_helps", 0), "snowCrushes": getattr(viewer, "snow_crushes", 0), "hwangsaMasked": round(getattr(viewer, "hwangsa_masked", 0.0)), "hwangsaCoughs": getattr(viewer, "hwangsa_coughs", 0), "neolPlays": getattr(viewer, "neol_plays", 0), "neolBest": getattr(viewer, "neol_best", 0), "neolSpots": getattr(viewer, "neol_spots", 0), "neolWinter": getattr(viewer, "neol_winter", 0), "neolRest": {k: round(v - self.t) for k, v in (getattr(viewer, "neol_rest", {}) or {}).items() if v > self.t}, "hailCovers": getattr(viewer, "hail_covers", 0), "hailSaved": getattr(viewer, "hail_saved", 0), "hailHits": getattr(viewer, "hail_hits", 0), "hailSeen": getattr(viewer, "hail_seen", 0), "naruBuilt": getattr(viewer, "naru_built", 0), "naruCrossings": getattr(viewer, "naru_crossings", 0), "naruFares": getattr(viewer, "naru_fares", 0), "gangCount": getattr(viewer, "gang_count", 0), "gangBest": getattr(viewer, "gang_best", 0), "gangWards": getattr(viewer, "gang_wards", 0), "gangChuseok": getattr(viewer, "gang_chuseok", 0), "gangTonight": getattr(viewer, "gang_night", None) == self.night_index, "ganging": self.ganging(viewer), "baechuSeeds": getattr(viewer, "baechu_seeds", 0), "baechuHarvests": getattr(viewer, "baechu_harvests", 0), "gimjangCount": getattr(viewer, "gimjang_count", 0), "gimjangDone": getattr(viewer, "gimjang_season", -1) == self.season_index(), "kimchi": max(0, round(getattr(viewer, "kimchi_until", 0) - self.t)), "julPlays": getattr(viewer, "jul_plays", 0), "julWins": getattr(viewer, "jul_wins", 0), "julBest": getattr(viewer, "jul_best", 0), "julBumper": self.jul_bumper(viewer), "julDone": getattr(viewer, "jul_season", -1) == self.season_index(), "boltHits": getattr(viewer, "bolt_hits", 0), "boltSafe": getattr(viewer, "bolt_safe", 0), "boltCharms": getattr(viewer, "bolt_charms", 0), "yeotMade": getattr(viewer, "yeot_made", 0), "yeotPlays": getattr(viewer, "yeot_plays", 0), "yeotWins": getattr(viewer, "yeot_wins", 0), "yeotBest": getattr(viewer, "yeot_best", 0), "yeotRest": {k: round(v - self.t) for k, v in (getattr(viewer, "yeot_rest", {}) or {}).items() if v > self.t}, "hawk": bool(viewer.inv.get("매")), "hawkHungry": self.hawk_hungry(viewer), "hawkRest": max(0, round(getattr(viewer, "hawk_ready", 0) - self.t)), "hawkTamed": getattr(viewer, "hawk_tamed", 0), "hawkFlights": getattr(viewer, "hawk_flights", 0), "hawkKills": getattr(viewer, "hawk_kills", 0), "giwaMade": getattr(viewer, "giwa_made", 0), "giwaHouse": getattr(viewer, "giwa_house", 0), "chimCount": getattr(viewer, "chim_count", 0), "chimCured": getattr(viewer, "chim_cured", 0), "chimSkill": getattr(viewer, "chim_skill", 0), "slingThrows": getattr(viewer, "sling_throws", 0), "slingHits": getattr(viewer, "sling_hits", 0), "slingKills": getattr(viewer, "sling_kills", 0), "slingScares": getattr(viewer, "sling_scares", 0), "pigletsFound": getattr(viewer, "piglets_found", 0), "pigsRaised": getattr(viewer, "pigs_raised", 0), "pigBorn": getattr(viewer, "pig_born", 0), "pork": getattr(viewer, "pork", 0), "pigFeeds": getattr(viewer, "pig_feeds", 0), "ginsengFound": getattr(viewer, "ginseng_found", 0), "ginsengEaten": getattr(viewer, "ginseng_eaten", 0), "ginsengGifts": getattr(viewer, "ginseng_gifts", 0), "staminaBonus": round(getattr(viewer, "stamina_bonus", 0.0)), "signSets": getattr(viewer, "sign_sets", 0), "signReads": getattr(viewer, "sign_reads", 0), "signReaders": getattr(viewer, "sign_readers", 0), "signWarn": self.sign_warn(viewer), "mosqBites": round(getattr(viewer, "mosq_bites", 0.0)), "mosqSafeNights": getattr(viewer, "mosq_safe_nights", 0), "malaria": getattr(viewer, "malaria", 0), "mosqZone": bool(self.season == "여름" and self.mosq_zone(viewer)), "daedongCount": getattr(viewer, "daedong_count", 0), "daedongBest": getattr(viewer, "daedong_best", 0), "daedongJoins": getattr(viewer, "daedong_joins", 0), "daedong": max(0, round(getattr(viewer, "daedong_until", 0) - self.t)), "daedongDone": getattr(viewer, "daedong_season", -1) == self.season_index(), "locustCatches": getattr(viewer, "locust_catches", 0), "locustSaves": getattr(viewer, "locust_saves", 0), "locustLosses": getattr(viewer, "locust_losses", 0), "seongmyo": getattr(viewer, "seongmyo", 0), "chuseokVisits": getattr(viewer, "chuseok_visits", 0), "ancestor": max(0, round(getattr(viewer, "ancestor_until", 0) - self.t)), "chuseok": self.chuseok(), "tendedToday": [k for k, v in self.grave_tend_day.items() if v == self.day_no], "ditches": getattr(viewer, "ditches", 0), "ditchWater": round(getattr(viewer, "ditch_water", 0.0)), "ditchClears": getattr(viewer, "ditch_clears", 0), "tongbalBaits": getattr(viewer, "tongbal_baits", 0), "tongbalFish": getattr(viewer, "tongbal_fish", 0), "tongbalCrayfish": getattr(viewer, "tongbal_crayfish", 0), "tongbalWinter": getattr(viewer, "tongbal_winter", 0), "roadWalk": round(getattr(viewer, "road_walk", 0.0)), "roads": getattr(viewer, "roads", 0), "roadUsers": getattr(viewer, "road_users", 0), "calendar": bool(getattr(viewer, "calendar", False)), "seasonDay": list(self.season_day()) if getattr(viewer, "calendar", False) else None, "timelySows": getattr(viewer, "timely_sows", 0), "sundialReads": getattr(viewer, "sundial_reads", 0), "compostPuts": getattr(viewer, "compost_puts", 0), "manures": getattr(viewer, "manures", 0), "gamPicked": getattr(viewer, "gam_picked", 0), "gotgamGifts": getattr(viewer, "gotgam_gifts", 0), "dadums": getattr(viewer, "dadums", 0), "dadumNights": getattr(viewer, "dadum_nights", 0), "smithOrder": self.smith_view(viewer), "smithJobs": getattr(viewer, "smith_jobs", 0), "sachul": getattr(viewer, "sachul", 0), "ironSmelts": getattr(viewer, "iron_smelts", 0), "ironMade": getattr(viewer, "iron_made", 0), "wolfWards": getattr(viewer, "wolf_wards", 0), "wolfLosses": getattr(viewer, "wolf_losses", 0), "wolfWarn": self.wolf_warn(viewer), "dubuGifts": getattr(viewer, "dubu_gifts", 0), "scareSaves": getattr(viewer, "scare_saves", 0), "sparrowLosses": getattr(viewer, "sparrow_losses", 0), "scarecrowsDressed": getattr(viewer, "scarecrows_dressed", 0), "thatches": getattr(viewer, "thatches", 0), "thatchHelpers": getattr(viewer, "thatch_helpers", 0), "jwibulFields": getattr(viewer, "jwibul_fields", 0), "jwibulBest": getattr(viewer, "jwibul_best", 0), "jwibulYear": self.jwibul_year() + 1, "smudges": getattr(viewer, "smudges", 0), "plagueCures": getattr(viewer, "plague_cures", 0), "spouse": [viewer.spouse, getattr(viewer, "spouse_name", ""), bool(self.spouse_of(viewer))] if getattr(viewer, "spouse", None) else None, "wedOffer": getattr(viewer, "wed_offer", None), "wedGuests": getattr(viewer, "wed_guests", 0), "wedCands": self.wed_candidates(viewer) if not getattr(viewer, "spouse", None) else [], "douses": getattr(viewer, "douses", 0), "wildfireSaves": getattr(viewer, "wildfire_saves", 0), "dryDays": round(max(0, self.t - self.last_rain) / CYCLE, 1), "giujeCount": getattr(viewer, "giuje_count", 0), "giujeRain": getattr(viewer, "giuje_rain", 0), "giujeBest": getattr(viewer, "giuje_best", 0), "giujeing": max(0, round(getattr(viewer, "giuje_until", 0) - self.t)), "giujeRest": max(0, round(getattr(viewer, "giuje_next", 0) - self.t)), "jangnalSales": getattr(viewer, "jangnal_sales", 0), "jangnalBest": getattr(viewer, "jangnal_best", 0), "jangnalCalls": getattr(viewer, "jangnal_calls", 0), "jangnalToday": self.jangnal_day(), "jangnalNext": self.jangnal_next(), "jangnalRest": max(0, round(getattr(viewer, "jangnal_rest", 0) - self.t)), "rainDry": round(getattr(viewer, "rain_dry", 0.0)), "rainWork": getattr(viewer, "rain_work", 0), "orderFills": getattr(viewer, "order_fills", 0), "orderPay": getattr(viewer, "order_pay", 0), "orderFar": getattr(viewer, "order_far", 0), "orders": self.orders_near(viewer), "torchpostLights": getattr(viewer, "torchpost_lights", 0), "torchpostWards": getattr(viewer, "torchpost_wards", 0), "torchpostBest": getattr(viewer, "torchpost_best", 0), "herbbedTakes": getattr(viewer, "herbbed_takes", 0), "herbbedHerbs": getattr(viewer, "herbbed_herbs", 0), "nestEggs": getattr(viewer, "nest_eggs", 0), "chicks": getattr(viewer, "chicks", 0), "coopEggs": getattr(viewer, "coop_eggs", 0), "coopFeeds": getattr(viewer, "coop_feeds", 0), "swings": getattr(viewer, "swings", 0), "swingBest": getattr(viewer, "swing_best", 0), "swingDano": getattr(viewer, "swing_dano", 0), "beeboxTakes": getattr(viewer, "beebox_takes", 0), "beeboxHoney": getattr(viewer, "beebox_honey", 0), "armorBlocked": round(getattr(viewer, "armor_blocked", 0)), "vestWear": round(getattr(viewer, "vest_wear", 0)), "armorGuard": round(self.armor_guard(viewer), 2), "sotCooks": getattr(viewer, "sot_cooks", 0), "sotExtra": getattr(viewer, "sot_extra", 0), "sotShared": getattr(viewer, "sot_shared", 0), "sickleReaps": getattr(viewer, "sickle_reaps", 0), "sickleExtra": getattr(viewer, "sickle_extra", 0), "sickleHarvests": getattr(viewer, "sickle_harvests", 0), "jangseungSaves": getattr(viewer, "jangseung_saves", 0), "talchumPlays": getattr(viewer, "talchum_plays", 0), "talchumCrowd": getattr(viewer, "talchum_crowd", 0), "talchumBest": getattr(viewer, "talchum_best", 0), "talchumGifts": getattr(viewer, "talchum_gifts", 0), "dancing": max(0, round(getattr(viewer, "talchum_until", 0) - self.t)), "talchumRest": max(0, round(getattr(viewer, "talchum_next", 0) - self.t)), "ssireumPlays": getattr(viewer, "ssireum_plays", 0), "ssireumWins": getattr(viewer, "ssireum_wins", 0), "ssireumStreak": getattr(viewer, "ssireum_streak", 0) if getattr(viewer, "ssireum_day", -1) == self.day_no else 0, "ssireumChamps": getattr(viewer, "ssireum_champs", 0), "ssireumRest": {k: round(v - self.t) for k, v in (getattr(viewer, "ssireum_rest", {}) or {}).items() if v > self.t}, "plowed": getattr(viewer, "plowed", 0), "plowSown": getattr(viewer, "plow_sown", 0), "plowHarvests": getattr(viewer, "plow_harvests", 0), "pumasiCalls": getattr(viewer, "pumasi_calls", 0), "pumasiExtra": getattr(viewer, "pumasi_extra", 0), "pumasiRepaid": getattr(viewer, "pumasi_repaid", 0), "pumasiOwe": [int(k) for k in (getattr(viewer, "pumasi_owe", {}) or {})], "pumasiHelpers": len(self.pumasi_helpers(viewer)), "pumasiToday": getattr(viewer, "pumasi_day", -1) == self.day_no, "mountedKills": getattr(viewer, "mounted_kills", 0), "riding": bool(self.riding(viewer)), "cartStored": getattr(viewer, "cart_stored", 0), "horseWalk": round(getattr(viewer, "horse_walk", 0.0)), "potGifts": getattr(viewer, "pot_gifts", 0), "bearHits": getattr(viewer, "bear_hits", 0), "sulCups": getattr(viewer, "sul_cups", 0), "sulGifts": getattr(viewer, "sul_gifts", 0), "sulDrunk": getattr(viewer, "sul_drunk", 0), "tipsy": max(0, round(getattr(viewer, "tipsy_until", 0) - self.t)), "drunk": bool(self.drunk(viewer)), "heung": max(0, round(getattr(viewer, "heung_until", 0) - self.t)), "drumRest": max(0, round(getattr(viewer, "drum_next", 0) - self.t)), "prayedToday": getattr(viewer, "sotdae_day", -1) == self.day_no, "onTower": bool(self.on_tower(viewer)), "kiteH": getattr(viewer, "kite_h", 0) if self.kite_flying(viewer) else 0, "wishedToday": getattr(viewer, "cairn_wish_day", 0) == self.day_no, "fluting": max(0, round(getattr(viewer, "flute_until", 0) - self.t)),
                "hauls": getattr(viewer, "hauls", 0), "stonesHauled": getattr(viewer, "stones_hauled", 0), "dolmens": getattr(viewer, "dolmens", 0), "rites": getattr(viewer, "rites", 0), "riceHarv": getattr(viewer, "rice_harvests", 0), "sluices": getattr(viewer, "sluices", 0),
                "feastGuests": getattr(viewer, "feast_guests", 0),
                "feasts": getattr(viewer, "feasts", 0),
                "fed": getattr(viewer, "food_gifts", 0),
            }
            if viewer.out:
                s["ev"] = viewer.out
        return s
