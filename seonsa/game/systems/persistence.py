"""저장과 불러오기: 세계 전체를 JSON 파일 하나로 (30초마다 + 서버를 끌 때)."""
import json
import os
from pathlib import Path

from ..config import B
from ..entities import Fire, Grave, Person, Animal, Struct

SAVE_VERSION = 2


class PersistenceSystem:
    PERSON_FIELDS = ("id", "name", "job", "token", "clothes", "color", "x", "y", "facing", "hp", "hunger", "warmth",
                     "stamina", "inv", "torch", "phone_batt", "lighter", "whistle", "alive", "downed", "downed_left",
                     "born", "nights", "kills", "cause", "waiting_train", "lives", "hunts", "village", "bow_kills", "harvests", "waterings", "bean_harvests", "autumn_harvests",
                     "fish_caught", "ice_holes", "ice_fish", "food_gifts", "away_t", "away_shell", "away_grave", "away_pid", "away_sid",
                     "dog_feeds", "dog_catches", "dog_barks", "dog_saves", "dog_nights",
                     "feast_calls", "feast_guests", "feasts", "feast_brought",
                     "baits", "trap_catches", "trap_kills", "tiger_helps", "tiger_tales",
                     "kiln_fires", "smelts", "bell_rings", "bell_scares",
                     "spins", "threads", "net_fish", "hauls", "stones_hauled", "dolmens", "rites", "rice_harvests", "sluices", "weaves", "cloths", "cloth_gifts", "ill", "ill_t", "ills", "ill_cures", "mills", "flour", "mill_fees", "mill_guests", "tteok_gifts", "bridge_crossings", "bridge_users", "bronze_casts", "bronzes", "mirror_flashes", "mirror_seen", "jang_puts", "jang_made", "jang_gifts", "beacon_lights", "beacon_answers", "carvings", "rock_reads", "carve_taught", "salt_gifts", "well_draws", "well_users", "well_drinks", "ondol_fires", "ondol_nights", "ondol_guests", "hive_stings", "honey_takes", "honey_gifts", "candles_lit", "flute_plays", "flute_listeners", "flute_best", "snare_baits", "rabbits_caught", "rabbits_born", "hutch_takes", "boar_kills", "boar_hits", "boar_shares", "muk_gifts", "mush_warns", "rack_hangs", "dried_takes", "dried_gifts", "cairn_stones", "cairn_wishes", "cairn_wish_day", "cairn_helpers", "shoe_left", "shoe_walk", "shoes_worn", "shoe_gifts", "dye", "dyes", "dye_gifts", "archery", "archery_shots", "archery_hits", "archery_wins", "kite_flights", "kite_best", "kite_watchers", "mice_losses", "jar_grain_puts", "sled_walk", "levees", "levee_fixes", "levee_saves", "canoe_walk", "canoe_fish", "jade_friend", "jade_pledges", "jade_feeds", "jade_saves", "jade_feed_at", "silk_worms", "silk_cocoons", "silk_gifts", "char_loads", "char_takes", "char_made", "coal_burns", "ice_blocks", "ice_puts", "ice_food_puts", "ice_gifts", "tower_looks", "tower_warns", "tower_hunt", "gak_hits", "gak_kills", "jige_loads", "pheasants", "feather_hits", "sotdae_day", "sotdae_prays", "sotdae_wards", "sotdae_joins", "sotdae_seen_day", "yut_plays", "yut_wins", "yut_mo", "yut_crowd", "drum_beats", "drum_listeners", "heung_gathers", "brews", "sul_cups", "sul_gifts", "sul_drunk", "sul_round", "tipsy_until", "bear_kills", "bear_hits", "wheel_pots", "pot_gifts", "horses_tamed", "horse_walk", "cart_haul", "cart_stored", "mounted_hits", "mounted_kills", "yeonja_flour", "pumasi_day", "pumasi_calls", "pumasi_extra", "pumasi_repaid", "pumasi_owe", "plowed", "plow_sown", "plow_harvests", "ssireum_plays", "ssireum_wins", "ssireum_streak", "ssireum_day", "ssireum_champs", "ssireum_champ_day", "ssireum_crowd", "talchum_plays", "talchum_crowd", "talchum_best", "talchum_gifts", "jangseung_saves", "sickle_reaps", "sickle_extra", "sickle_harvests", "sot_cooks", "sot_extra", "sot_shared", "armor_blocked", "armor_worn_out", "vest_wear", "beebox_takes", "beebox_honey", "swings", "swing_best", "swing_skill", "swing_dano", "nest_eggs", "chicks", "coop_eggs", "coop_feeds", "herbbed_takes", "herbbed_herbs", "torchpost_lights", "torchpost_wards", "torchpost_best", "order_fills", "order_pay", "order_far", "rain_dry", "rain_work", "jangnal_sales", "jangnal_sale_day", "jangnal_today", "jangnal_best", "jangnal_calls", "giuje_count", "giuje_rain", "giuje_best", "giuje_next", "douses", "wildfire_saves", "wildfire_burns", "spouse", "spouse_name", "wed_day", "wed_guests", "wed_offers", "smudges", "plague_cures", "plague_caught", "jwibul_fields", "jwibul_best", "jwibul_day", "jwibul_tonight", "jwibul_sparks", "thatches", "thatch_helpers", "thatch_best", "scare_saves", "sparrow_losses", "scarecrows_dressed", "dubu_gifts", "wolf_wards", "wolf_losses", "sachul", "iron_smelts", "iron_made", "smith_order", "smith_day", "smith_jobs", "smith_pay", "dadums", "dadum_nights", "gam_picked", "gotgam_gifts", "compost_puts", "manures", "calendar", "sundial_reads", "timely_sows", "timely_harvests", "road_walk", "roads", "road_users", "tongbal_baits", "tongbal_fish", "tongbal_crayfish", "tongbal_winter", "ditches", "ditch_water", "ditch_clears", "seongmyo", "seongmyo_offer", "chuseok_visits", "ancestor_until", "locust_catches", "locust_saves", "locust_losses", "locust_seen", "daedong_season", "daedong_count", "daedong_best", "daedong_joins", "daedong_until", "mosq_bites", "mosq_safe_nights", "mosq_safe_day", "malaria", "sign_sets", "sign_reads", "sign_readers", "ginseng_found", "ginseng_eaten", "ginseng_gifts", "stamina_bonus", "piglets_found", "pigs_raised", "pig_born", "pork", "pig_feeds", "sling_throws", "sling_hits", "sling_kills", "sling_scares", "chim_count", "chim_cured", "chim_skill", "giwa_made", "giwa_house", "hawk_fed", "hawk_tamed", "hawk_flights", "hawk_kills", "yeot_made", "yeot_plays", "yeot_wins", "yeot_best", "yeot_skill", "yeot_rest", "bolt_hits", "bolt_safe", "bolt_charms", "jul_plays", "jul_wins", "jul_best", "jul_year", "jul_season", "baechu_seeds", "baechu_harvests", "gimjang_count", "gimjang_kimchi", "gimjang_helpers", "gimjang_season", "kimchi_until", "gang_night", "gang_count", "gang_best", "gang_wards", "gang_chuseok", "naru_built", "naru_crossings", "naru_fares", "naru_guests", "hail_covers", "hail_saved", "hail_hits", "hail_seen", "neol_plays", "neol_best", "neol_spots", "neol_winter", "neol_skill", "hwangsa_masked", "hwangsa_coughs", "hwangsa_seen", "snow_sweeps", "snow_swept", "snow_helps", "snow_crushes", "onsen_found", "onsen_baths", "onsen_cures", "jachul_found", "compass_walk", "cats_tamed", "cat_feeds", "cat_mice", "rope_binds", "rope_returned", "rope_caught", "wanted_until", "bound_until", "stolen_goods", "jumak_guests", "jumak_earned", "jumak_sold", "jumak_taken", "bark_peeled", "changho_done", "letters_sent", "letters_got", "dk_seen", "dk_tricked", "dk_treasures", "sand_found", "glass_made", "sun_fires", "jijin_seen", "jijin_safe", "jijin_hurt", "jidong_warned", "onsil_built", "onsil_winter", "scope_looks", "scope_tigers", "books_written", "books_read", "book_readers", "taepung_seen", "taepung_ties", "taepung_helps", "taepung_saved", "cave_found", "cave_trips", "cave_day", "crystals", "cave_bears", "lime_made", "hoe_done", "hoe_helps", "snake_seen", "snake_bites", "snakes_caught", "snake_dodged", "heat", "heat_seen", "heat_strokes", "heat_drinks", "heat_safe", "star_night", "star_gazes", "star_warns", "star_heard", "ash_taken", "soap_made", "soap_washes", "soap_saves", "clean_until", "ibul_laid", "ibul_gifts", "ibul_sleep", "slide_seen", "slide_hits", "slide_dodged", "chukdae_saves","fly_caught","fly_reads","flies","gamani_made","gamani_laid","gamani_gifts","fox_seen","fox_snares","fox_wards","fox_caught","fox_losses","fox_pelts","fog_seen","fog_bells","fog_led","fog_fish","glove_secs","kkachi_until","kkachi_feeds","kkachi_snakes","kkachi_warns","jing_built","namul_found","namul_eaten","namul_until","namul_dull","jebi_nests","jebi_mended","jebi_seeds","bak_planted","bak_taken","bagaji_waters","jangma_seen","jangma_mold","jangma_saved","daram_caches","daram_watch","daram_dug","daram_acorns","dal_wishes","dal_with","dal_full","dal_until","binpan_slips","binpan_safe","binpan_seen","bow_seen","bow_found","jegi_kicks","jegi_best","jegi_skill","jegi_cheers","jegi_total","jegi_broken","godrum_hits","godrum_knocks","godrum_ice","godrum_hat","godrum_helps","pine_found","pine_lit","balja_reads","balja_tiger","balja_warned","balja_warn_day","seol_bowed","seol_bows","seol_got","seol_money","seol_age","seol_year","seol_until","dok_found","dok_hits","dok_kills","muk_count","muk_with","muk_swept","muk_leech","cotton_seeds","cotton_harvests","mole_catches","mole_miss","mole_lost","mole_pinwheels","bam_found","bam_pricks","bam_roasts","bam_pops","mulsu_throws","mulsu_best","mulsu_skill","mulsu_cheers","mulsu_far","ggot_seen","ggot_lost","ggot_saved","ggot_covers","daseul_picks","daseul_got","daseul_night","daseul_eaten","chik_found","chik_eaten","chik_until","chik_hint","bureom_count","bureom_wards","bureom_year","bureom_until","frog_caught","frog_miss","sikhye_drunk","sikhye_sober","melon_seeds","melon_harvests","melon_lost","melon_saved","daenamu_cut","daenamu_hint","juksun_dug","daetong_eaten","song_leaves","song_made","song_shared","song_eaten","song_chuseok","gireogi_seen","gireogi_wed","paengi_spins","paengi_best","paengi_skill","paengi_wins","paengi_fights","paengi_broken","pat_found","patjuk_eaten","patjuk_dongji","patjuk_wards","patjuk_year","patjuk_until","jindal_found","cheol_found","cheol_known","hwajeon_made","hwajeon_parties","hwajeon_eaten","changpo_found","changpo_washes","changpo_dano","changpo_until","swarm_seen","swarm_caught","swarm_lost","maemi_shells","maemi_cured","maemi_caught","maemi_miss","maemi_baits","dak_taken","boknal_eaten","boknal_bok","boknal_until","hobak_seeds","hobak_harvests","hobakjuk_eaten","hobakjuk_winter","geolgyo_count","geolgyo_year","geolgyo_until","chilseok_couple","chilseok_couple_year","jj_caught","jj_reads","jj_rain","leaves_found","danpung_views","danpung_with","danpung_day","snow_rolled","snowmen","snow_throws","snow_hits","snow_hit_by","snowman_wolf","snowman_smile","salmon_caught","salmon_speared","salmon_bear", "kim_pulled", "kim_songs", "kim_lost", "urung_got", "urung_paddies", "urung_jars", "urung_gaksi", "memil_found", "memil_harvests", "memil_views", "memil_view_day", "sonagi_seen", "sonagi_dry", "toran_leaves", "toran_roots", "daljip_built", "daljip_lit", "daljip_count", "daljip_saves", "daljip_until", "hwaro_set", "hwaro_fills", "hwaro_nights", "hwaro_embers", "ttok_hits", "ttok_made", "ttok_duets", "ttok_eaten", "mo_seeded", "mo_pulled", "mo_planted", "mo_songs", "mo_harvests", "seori_seen", "seori_first", "seori_lost", "seori_saved", "seori_covers", "seori_sweet", "bori_found", "bori_harvests", "bori_treads", "bori_lost", "bori_eaten", "sap_set", "sap_cups", "sap_drunk", "ddalgi_found", "ddalgi_pricks", "ddalgi_rotted", "ddalgi_eaten", "ddalgi_drunk", "ddalgi_cheong", "pyogo_set", "pyogo_picked", "pyogo_eaten", "pyogo_guk", "oksusu_seeds", "oksusu_harvests", "oksusu_lost", "oksusu_saved", "oksusu_eaten", "nurung_got", "sungnyung_drunk", "sungnyung_cured", "miku_caught", "miku_digs", "chueo_eaten", "wasp_stings", "wasp_burned", "bongsua_until", "bongsua_found", "bongsua_dyed", "bongsua_pairs", "bongsua_wishes", "bongsua_wards", "owl_set", "owl_in", "owl_bones", "owl_saves", "owl_heard", "eh_found", "eh_rash", "eh_washed", "eh_eaten", "eh_cured", "eh_poisoned", "eh_day", "eh_today", "gh_found", "gh_tea", "gh_jeon", "gh_jungyang", "gh_party", "gh_year", "toad_seen", "toad_kept", "toad_lucks", "toad_luck_day", "toad_sand", "gamja_found", "gamja_harvests", "gamja_raw", "gamja_roasted", "doraji_dug", "doraji_roots", "doraji_songs", "doraji_cured", "doraji_wards", "doraji_until", "yeon_found", "yeon_planted", "yeon_leaves", "yeon_roots", "yeon_views", "yeon_view_day", "crab_caught", "crab_nights", "crab_pinched", "crab_night", "crab_tonight", "crab_gejang", "crab_roasted", "duck_found", "duck_hatched", "duck_set", "duck_eggs", "duck_warm", "deul_found", "deul_harvests", "deul_pressed", "deul_oil", "deul_lamps", "ilsik_seen", "ilsik_bangs", "ilsik_saved", "ilsik_bang_day", "deung_built", "deung_fills", "deung_wishes", "deung_year", "darae_found", "darae_ripened", "darae_eaten", "darae_sour", "meoru_eaten", "meoru_made", "meoru_drunk", "meoru_warm_until", "jeot_built", "jeot_puts", "jeot_takes", "jeot_got", "jeot_rice", "jeot_kimchi", "gosari_found", "gosari_boiled", "gosari_dried", "gosari_eaten", "crow_found", "crow_lost", "crow_saved", "ssuk_found", "ssuk_tteok", "ssuk_tteum", "ssuk_cured", "cg_made", "cg_done", "cg_eaten", "cg_smelled", "cg_warm", "sj_heard", "sj_good", "sj_saved", "sj_year", "sj_omen", "ot_found", "ot_rash", "ot_bowls", "ot_dak", "ot_worse", "ot_rash_until", "jin_walk", "jin_clog", "jin_made", "yg_made", "yg_gifts", "yg_new", "yg_got", "yg_eaten", "gal_found", "gal_built", "gal_shaded", "gal_sweeps", "gal_sweep_day", "dw_sold", "dw_bought", "dw_bounced", "dw_year", "dw_buy_year", "dori_threshes", "dori_pairs", "dori_made", "gaeam_found", "gaeam_wards", "gaeam_eaten", "gosure_count", "gosure_saved", "gosure_day", "mulji_made", "mulji_draws", "mulji_extra", "ice_cracks", "ice_falls", "ice_saves", "songjin_found", "songjin_torches", "gj_hung", "gj_saved", "daechu_found", "daechu_wed", "daechu_weds", "daechu_bonus", "daechu_eaten", "daechu_cha", "sc_made", "sc_given", "sc_field", "sc_got", "sc_sul", "sc_eaten", "chuk_built", "chuk_reads", "chuk_mm", "chuk_dry", "jiren_found", "jiren_fish", "jiren_put", "dm_given", "dm_got", "dm_until", "hm_year", "hm_washes", "hm_feasts", "dasik_found", "dasik_made", "dasik_eaten", "dasik_offered", "mu_found", "mu_harvests", "mu_eaten", "dongchimi_made", "dongchimi_drunk", "dongchimi_cured", "sut_made", "sut_sharpens", "sut_until", "sut_wear", "mung_built", "mung_spreads", "jori_made", "jori_rinsed", "jori_extra", "jori_hung", "jori_year", "jori_harvests", "siru_made", "siru_tteok", "gosa_count", "gosa_shared", "gosa_saves", "jjok_raids", "jjok_lost", "jjok_caught", "jjok_dog", "jjok_sets", "sik_found", "sik_planted", "sik_hansik", "sik_grown", "sik_prunes", "sik_saved", "tuho_plays", "tuho_in", "tuho_best", "tuho_skill", "tuho_jeonho", "tuho_tops", "ipchun_posts", "ipchun_year", "ipchun_nights", "mosi_found", "mosi_cool", "jukbuin_nights", "goyak_made", "goyak_used", "goyak_healed", "goyak_until", "gonggi_plays", "gonggi_best", "gonggi_years", "gonggi_skill", "gonggi_rain", "bobu_rumor_day", "bobu_seen", "bobu_bought", "bobu_sold", "bobu_earned", "otter_seen", "otter_fish", "otter_picks", "otter_pick_day", "otter_lost", "otter_day", "uchi_cleans", "uchi_helpers", "uchi_gosa", "uchi_sick", "nok_found", "nok_eaten", "nok_until", "seolpi_made", "seolpi_secs", "snow_deep_secs", "buchae_made", "buchae_gifts", "buchae_dano", "buchae_got", "tick_got", "tick_removed", "tick_fever", "tick_on", "yaksu_drinks", "yaksu_dawn", "yaksu_met", "yaksu_day", "odi_found", "odi_eaten", "odi_lips", "odi_laughs", "odi_laugh_day", "odi_cheong", "odi_cool_until", "bd_found", "bd_made", "bd_plays", "bd_heard", "bd_cuckoo", "bd_cracked", "bd_until", "ogok_made", "ogok_eaten", "ogok_given", "ogok_to", "ogok_luck", "ogok_harvests", "gwi_year", "gwi_drinks", "gwi_with", "gwi_warns", "bing_caught", "bing_crowd", "bing_eaten", "bing_gui", "dap_night", "dap_count", "dap_year", "dap_done", "dap_with", "dap_steps", "gor_lost", "gor_saved", "gor_heard", "gor_built", "majung_given", "majung_got", "majung_to", "majung_until", "newcomer_until", "majung_seen", "coat_until", "halo_reads", "halo_day", "halo_doubles", "jok_scoops", "jok_fish", "jok_pairs", "jok_made", "jok_left", "sir_tops", "sir_eaten", "sir_winter", "sir_until", "tk_drives", "tk_caught", "tk_helped", "tk_until", "gg_found", "gg_harvests", "gg_raw", "gg_roasted", "gg_shared", "dong", "dong_heal", "dong_got", "dong_cured", "dong_soaks", "dong_rubs", "dong_rubbed", "gye_invite", "gye_joins", "gye_paid", "gye_got", "gye_skips", "gye_kicked", "byeol_seen", "byeol_wishes", "byeol_with", "byeol_found", "byeol_night", "suse_slept", "suse_luck", "brow_until", "suse_awake", "suse_slept_n", "suse_pranks", "suse_pranked", "yaho_calls", "yaho_replies", "yaho_answers", "yaho_echo", "ks_day", "ks_done", "ks_caught", "ks_ate", "ks_laughs", "ks_lost", "soot_until", "jc_plays", "jc_best", "jc_skill", "jc_wins", "jc_caught", "fresh_until", "pr_washes", "pr_gossip", "pr_learned", "jd_opens", "jd_closes", "jd_helped", "jd_spoiled", "jy_seen", "jy_home", "hs_day", "hs_asked", "hs_fed", "hs_repaid", "hs_owe", "bs_made", "bs_dongji", "hw_sorry", "hw_made", "hg_due", "hg_done", "hg_guest", "hg_flower_until", "sb_plays", "sb_wins", "sb_found", "sb_seeks", "gr_dist", "gr_best", "gr_falls", "gr_cheers", "gm_tamed", "gm_calls", "gm_dives", "gm_fish", "gm_swallowed", "gm_ready", "yj_traded", "yj_yeot", "yj_bonus", "yj_heard", "sg_raked", "sg_lit", "gang_made", "gang_eaten", "gang_gifts", "gang_to", "bi_plays", "bi_stage", "bi_best", "bi_clears", "bi_skill", "dd_heard", "dd_logs", "kii_made", "kii_winnows", "kii_salts", "kii_salt_day", "ant_watches", "ant_storms", "web_looks", "web_taken", "web_nets", "web_mends", "megi_caught", "megi_jars", "megi_warned", "sangyeo_led", "sangyeo_joined", "gok_calls", "neowa_roofs", "neowa_made", "kkw_calls", "kkw_lured", "nong_plays", "nong_helped", "nong_made", "nong_worked", "aph_lost", "aph_ash", "aph_lady", "lady_found", "dor_uses", "jeolgu_flour", "jeolgu_pairs", "jb_nights", "jt_set", "jt_caught", "jt_reset", "mc_shots", "mc_hit_by", "mc_backs", "yd_scoops", "yd_fields", "pc_built", "pc_flour", "hy_sulfur_day", "hy_sulfur_got", "hy_made", "hy_bangs", "hy_tigers", "bung_put", "bung_born", "bung_took", "sn_made", "sn_used", "so_made", "so_extra", "so_broken", "so_wear", "soju_still", "soju_made", "soju_drunk", "soju_heals", "soju_until", "sk_made", "sk_walk", "sk_falls", "jm_made", "jm_night", "dj_built", "dj_put", "dj_got", "dj_given", "dj_day", "dj_today", "sj2_made", "sj2_eaten", "sj2_rain", "jj2_made", "jj2_charged", "jj2_secs", "jdg_built", "jdg_ons", "ef_built", "ef_ons", "ef_zaps", "coal_found", "coal_burns2", "coal_gassed", "bike_dist", "bike_best", "bike_stops", "mail", "mail_sent", "mail_read", "mail_replies", "band_self_n", "band_aid", "photos", "photo_shots", "photo_flashes", "dyn_built", "dyn_cells", "radio_left", "radio_talks", "radio_sos", "radio_cells", "fan_built", "fan_ons", "fan_cool", "fan_mosq", "alarm_built", "alarm_ons", "alarm_rings", "alarm_thieves", "mega_left", "mega_calls", "mega_came", "mega_scares", "mega_cells", "gul_built", "gul_saved", "pad_left", "pad_nights", "pad_cells", "fm_left", "fm_night", "fm_casts", "fm_warns", "fm_cells", "flask", "flask_fills", "flask_drinks", "flask_saves", "tent_pitches", "tent_packs", "pole_built", "fr_built", "fr_ons", "fr_puts", "fr_ice", "pump_built", "pump_ons", "pump_water", "saw_made", "saw_left", "saw_cuts", "saw_cells", "saw_scares", "cook_built", "cook_ons", "cook_meals", "motor_made", "motor_fits", "motor_ons", "motor_secs", "motor_flour", "show_built", "show_count", "show_viewers", "show_seen", "clamp_eggs", "clamp_chicks", "sl_fits", "sl_ons", "sl_scares", "heater_built", "heater_ons", "heater_secs", "heater_nights", "bf_made", "bf_fits", "bf_ons", "bf_secs", "boat_made", "boat_walk", "boat_cells", "boat_best", "boat_left", "dry_made", "dry_fits", "dry_ons", "dry_secs", "dry_rain", "jip_made", "jip_casts", "jip_fish", "jip_cells", "jip_left", "wg_built", "wg_cells", "till_made", "till_fields", "till_cells", "till_left", "bm_nights", "bm_scares", "bm_first", "sew_built", "sew_ons", "sew_made", "bath_built", "bath_fills", "bath_ons", "bath_baths", "bath_cures", "tel_built", "tel_ons", "tel_calls", "tel_came", "tel_heard", "aed_made", "aed_saves", "aed_cells", "aed_left", "oven_built", "oven_ons", "oven_bakes", "germ_known", "germ_looks", "germ_shown", "germ_saves", "pen_used", "pen_others", "pen_wards", "pen_until", "clinic_built", "clinic_secs", "clinic_healed", "clinic_patients", "vaxed", "vax_given", "vax_wards", "glass_crafts", "deul_carries", "deul_saved", "ra_eaten", "ra_night", "ra_kimchi", "shk_made", "shk_sprays", "shk_out", "shk_saves", "shk_refills", "shk_left", "can_made", "can_eaten", "can_winter", "flash_made", "flash_ons", "flash_cells", "flash_secs", "flash_left", "flash_on", "tap_built", "tap_draws", "tap_users", "tap_winter", "kit_made", "kit_uses_n", "kit_others", "kit_refills", "kit_left", "kit_until", "rod_built", "rod_strikes", "rod_saved", "rod_cells", "board_built", "class_count", "class_students", "class_best", "bag_made", "bag_nights", "bag_outside", "bag_woken", "bag_night", "bag_joy_day", "bag_out_tonight", "bal_built", "bal_flights", "bal_dist", "bal_best", "bal_warns", "parcels", "pcl_made", "pcl_sent", "pcl_got", "pcl_thanks", "clk_made", "clk_on", "clk_fires", "clk_mornings", "clk_morn_day", "will_made", "will_to", "will_left", "will_got", "will_learned", "fbell_built", "fbell_rings", "fbell_douses", "fbell_calls", "sol_built", "sol_meals", "stm_built", "stm_feeds", "stm_secs", "lhs_built", "lhs_cells", "lhs_lits", "lhs_guided", "press_built", "news_day", "news_printed", "news_read", "news_shared", "lock_made", "lock_saves", "lock_broken", "rad_built", "rad_secs", "rad_nights", "rad_night", "gram_built", "gram_winds", "gram_listeners", "gram_scares", "car_made", "car_dist", "car_best", "car_stops", "car_coal", "car_wood", "car_fuel", "gl_made", "gl_flights", "gl_dist", "gl_best", "gl_river", "helm_made", "helm_saves", "helm_broken", "gmj_made", "gmj_saves", "gmj_secs", "dg_built", "dg_scoops", "dg_manure", "dg_spared", "thermo_made", "thermo_warns", "boot_made", "boot_saves", "boot_mud", "rail_built", "rail_rides", "rail_dist", "rail_best", "rail_guests", "bsu_made", "bsu_eaten", "bsu_shared", "cargo_sent", "cargo_got", "cargo_fuel", "ctw_built", "ctw_rings", "ctw_heard", "mdu_eaten", "mdu_shared", "nm_eaten", "flr_made", "flr_fired", "flr_came", "flr_scares", "flr_seen", "mask_made", "mask_saves", "mask_refills", "mask_filter", "vault", "vault_built", "vault_puts", "vault_takes", "vault_int", "vault_got", "gp_made", "gp_eaten", "gp_auto", "tp_made", "tp_fills", "tp_nights", "tp_until", "tp_night", "dive_made", "dive_count", "dive_pearls", "pearl_gifts", "htk_made", "htk_eaten", "htk_burns", "ldr_made", "ldr_climbs", "ldr_saves", "sauna_built", "sauna_fires", "sauna_secs", "sauna_mates", "kjj_eaten", "kjj_shared", "ytn_made", "ytn_burned", "ytn_changes", "ytn_ash", "ytn_grits", "ytn_saves", "scale_made", "scale_sales", "scale_weighs", "scale_day", "pop_built", "pop_loads", "pop_bangs", "pop_got", "pop_crowd", "pop_scares", "pd_made_n", "pd_flown", "pd_watchers", "pd_fires", "pd_wishes", "shd_made", "shd_left", "shd_blocks", "shd_saved", "shd_broken", "shd_tigers", "pol_built", "pol_deters", "pol_caught", "pol_returned", "irn_made", "irn_uses", "irn_seen", "irn_until", "go_built", "go_games", "go_wins", "go_watchers", "go_skill_", "teeth", "ache_until", "teeth_made", "teeth_brushes", "teeth_aches", "vote_built", "vote_opened", "vote_cast_n", "chief_won", "chief_fees", "goat_found", "goat_put_n", "goat_milked", "goat_born", "bone_until", "bone_splinted", "bone_breaks", "bone_splints", "bone_helped", "stilt_on_", "stilt_made", "stilt_m", "stilt_falls", "stilt_floods", "ski_on_", "ski_made", "ski_m", "ski_falls", "trial_held", "trial_votes", "trial_guilty", "trial_freed", "trial_fines", "diary_made", "diary_day", "diary_days", "diary_pages", "diary_ink_n", "hanpa_warned", "hanpa_seen", "hanpa_survived", "lynx_seen", "lynx_escaped", "lynx_hurt", "lynx_robbed", "lynx_killed", "wash_built", "wash_runs", "wash_shared", "race_built", "race_runs", "race_wins", "race_opened", "ava_seen", "ava_dodged", "ava_buried", "ava_freed", "ava_dug", "ava_until", "cap_built", "cap_puts", "cap_sealed", "cap_opened", "cap_others", "hwm_held", "hwm_guests", "hwm_gifts", "hwm_visits", "bday_made", "bday_age", "bday_day", "bday_wishes", "bday_gifts", "bday_shared", "bdt_seen", "bdt_paid", "bdt_fled", "bdt_beaten", "bdt_robbed", "gun_made", "gun_ammo_made", "gun_shots", "gun_hits", "gun_tigers", "gun_kills", "gun_misfires", "gun_bandits", "dosi_made", "dosi_eaten", "dosi_out", "dosi_shared", "jr_made", "jr_plays", "jr_best", "jr_skill", "jr_group", "jr_group_best", "bmul_hid", "bmul_found", "bmul_got", "bmul_found_mine", "plane_made", "plane_flights", "plane_dist", "plane_best", "plane_crashes", "plane_rides", "baby", "baby_due", "baby_feeds", "baby_cries", "baby_walked", "baby_dol_done", "baby_born_n", "xmas_decos", "xmas_gifts", "xmas_carols", "_xmas_gift_year", "pg_made", "pg_hung", "pg_reads", "pg_storms", "pg_wards", "pg_calms", "_pg_calm_day", "bub_made", "bub_blows", "bub_watchers", "bub_frozen", "_bub_seen", "hwa_made", "hwa_set", "hwa_waters", "hwa_blooms", "hwa_withered", "hwa_morn", "ring_made", "ring_with", "ring_given", "ring_warns", "ring_morn", "ring_broken", "mat_made", "mat_spreads", "mat_picnics", "mat_rest", "bq_made", "bq_given", "bq_got", "bq_spouse", "cof_made", "cof_cups", "cof_day", "cof_streak", "cof_aches", "cof_awake_until", "cof_ache_until", "card_made", "card_given", "cards", "card_swaps", "coil_made", "coil_lit", "coil_guarded", "coil_shared", "hand_made", "hand_used", "hand_until", "hand_shared", "hand_dong_saved", "ttak_made", "ttak_plays", "ttak_wins", "ttak_best", "ttak_kings", "ttak_skill", "org_made", "org_plays", "org_heard", "crane_made", "crane_put", "crane_wishes", "crane_gifts", "sing_made", "sing_hosted", "sing_sung", "sing_wins", "sing_skill", "teddy_made", "teddy_hugs", "nightmares", "teddy_given", "fright_night", "rdl_asked", "rdl_right", "rdl_wrong", "rdl_wise", "rdl_known", "ss_built", "ss_bounces", "ss_joys", "ss_stuck", "pb_made", "pb_launched", "pb_caught", "pb_read_by", "lice", "lice_got", "lice_combs", "lice_picked", "lice_others", "lice_itchy_nights", "lice_comb_made", "mia_found", "mia_heard", "dove_built", "dove_feeds", "dove_sent", "dove_got", "dove_gifts", "whirl_seen", "whirl_hit", "whirl_lost", "lonely", "lonely_was_sad", "lonely_sads", "lonely_cured", "bt_built", "bt_done", "bt_posted", "bt_got", "bt_earned", "ng_hosted", "ng_meals", "fatigue", "mom_on", "mom_sick", "mom_healed", "ball_kicks", "ball_passes", "jtg_cross", "jtg_fall", "fb_built", "fb_planted", "fb_admired", "fb_lost", "fb_views", "sfl_found", "sfl_planted", "sfl_bloomed", "sfl_seeds", "sfl_lost", "sfl_views", "aq_built", "aq_put_n", "aq_feeds", "aq_lost", "aq_views", "aq_admired", "bh_built", "bh_moved", "bh_fledged", "bh_feeds", "bh_songs", "dgm", "dgm_made", "dgm_reads", "dgm_shown", "dgm_done", "bk_made", "bk_extra_n", "bk_shares", "bk_got", "wc_best", "wc_big", "wc_held", "wc_wins", "plc_named", "plc_seen", "plc_visits", "nick", "nicks", "nick_day", "nick_lock", "nick_wears", "yak", "yak_day", "yak_made", "yak_kept", "yak_broken", "gd_day", "gd_trips", "gd_walk", "lull_sung", "lull_heard", "lull_skill", "lull_until", "lull_by", "lull_rest_until", "kkum_dream", "kkum_dream_day", "kkum_omen", "kkum_omen_day", "kkum_asked", "kkum_pig_got", "tag_plays", "tag_catches", "tag_wins", "tag_last", "tag_rest_until", "arm_day", "arm_plays", "arm_wins", "arm_streak", "arm_best_streak", "gonu_day", "gonu_plays", "gonu_wins", "gonu_draws", "ggm_day", "ggm_plays", "ggm_wins", "ggm_best", "sil_day", "sil_plays", "sil_done", "sil_best", "sil_known", "sil_miss", "mnt", "mnt_next", "mnt_rounds", "mnt_secret", "mnt_gifts", "mnt_got", "us_made", "us_left", "us_secs", "us_shares", "us_share_day", "wr_heard", "wr_solved", "wr_known", "wr_gifts", "sw_plays", "sw_hits", "sw_skill", "sw_tiger", "sw_day", "yet_heard", "yet_day", "yet_total", "yet_truth", "chr_reads", "chr_day", "bucket", "bucket_got", "bucket_full", "pys_built", "pys_secs", "pys_chats", "pys_nights")

    def init_persistence(self):
        self._save_acc = 0.0
        self.save_path = None

    def _step_autosave(self, dt):
        self._save_acc += dt
        if self.save_path and self._save_acc >= B["server.save_every"]:
            self._save_acc = 0.0
            self.save()

    def to_dict(self):
        people = []
        for p in self.people.values():
            d = {k: getattr(p, k, None) for k in self.PERSON_FIELDS}
            d["known"] = sorted(p.known)
            d["knows"] = sorted(getattr(p, "knows", ()))
            d["mastered"] = sorted(getattr(p, "mastered", ()))
            d["dreamed"] = sorted(getattr(p, "dreamed", ()))
            d["fails"] = getattr(p, "fails", {})
            d["bot_role"] = p.bot.role if p.bot else None
            if p.bot:   # 주민 마음속 앙금·고마움 (289장 화해: 서버를 다시 켜도 남는다)
                d["bot_bad"] = {str(k): v for k, v in p.bot.memory_bad.items() if v}
                d["bot_helped"] = {str(k): v for k, v in p.bot.helped.items() if v}
            people.append(d)
        return {
            "version": SAVE_VERSION, "seed": self.seed, "t": self.t, "next_id": self.next_id,
            "next_train": self.next_train, "train_count": self.train_count, "night_index": self.night_index,
            "was_night": self.was_night, "used_names": sorted(self.used_names),
            "res": {str(r.id): [r.amt, r.regrow_at] for r in self.res.values() if r.amt != r.max or r.regrow_at},
            "fires": [[f.id, f.x, f.y, f.fuel, f.lit, f.pile, f.builder] for f in self.fires.values()],
            "graves": [[g.id, g.x, g.y, g.name, g.job, g.lived, g.cause, g.inv, g.notes, round(getattr(g, "tended", 0.0), 1), int(getattr(g, "funeral", 0)), [getattr(g, "heir", 0), round(getattr(g, "heir_until", 0.0), 1), list(getattr(g, "will_notes", [])), bool(getattr(g, "heir_done", False))]] for g in self.graves.values()],
            "people": people,
            "animals": [[a.id, a.kind, a.x, a.y, a.hp] for a in self.animals.values()],
            "structs": [[s.id, s.kind, s.x, s.y, s.owner, s.inv, s.village, s.name, s.job] for s in self.structs.values()],
            "villages": [dict(v, members=sorted(v["members"]), banned=sorted(v["banned"])) for v in self.villages.values()],
            "inventions": self.inventions, "lives": self.lives,
            "weather": self.weather, "weather_until": self.weather_until, "flood": self.flood, "snow_ground": round(getattr(self, "snow_ground", 0.0), 2),
            "last_rain": getattr(self, "last_rain", self.t), "wildfires": list(getattr(self, "wildfires", {}).values()), "locusts": [dict(l, id=k) for k, l in getattr(self, "locusts", {}).items()], "bolt_trees": [[k, v] for k, v in getattr(self, "bolt_trees", {}).items()], "hwangsa_until": getattr(self, "hwangsa_until", 0.0), "heat_until": getattr(self, "heat_until", 0.0), "hanpa_until": getattr(self, "hanpa_until", 0.0), "ggot_until": getattr(self, "ggot_until", 0.0), "slide_rain": getattr(self, "slide_rain", 0.0), "fog_until": getattr(self, "fog_until", 0.0), "jangma_until": getattr(self, "jangma_until", 0.0), "ice_until": getattr(self, "ice_until", 0.0), "quake_at": getattr(self, "quake_at", None), "taepung_at": getattr(self, "taepung_at", None), "taepung_until": getattr(self, "taepung_until", 0.0), "cats": [dict(c, id=k) for k, c in getattr(self, "cats", {}).items()], "dk_spots": getattr(self, "dk_spots", []), "wisps": [dict(x, pid=k) for k, x in getattr(self, "wisps", {}).items()],
            "fish_stock": {str(k): round(v, 2) for k, v in self.fish_stock.items()},
            "gyes": list(getattr(self, "gyes", {}).values()),   # 계 (gye.py)
            "treasures": getattr(self, "treasures", {}),
            "xmas_trees": getattr(self, "xmas_trees", {}),
            "coils": getattr(self, "coils", {}),   # 모기향 (mogihyang.py)
            "pboats": getattr(self, "pboats", {}),   # 종이배 (jongibae.py)
            "mia": getattr(self, "mia", None),   # 길 잃은 아이 (mia.py)
            "doves": getattr(self, "doves", {}),   # 비둘기 (bidulgi.py)
            "bt_reqs": getattr(self, "bt_reqs", []),   # 부탁판 (butak.py)
            "nagne": getattr(self, "nagne", None),   # 나그네 (nagne.py)
            "balls": getattr(self, "balls", {}),   # 공차기 (gongchagi.py)
            "places": getattr(self, "places", {}),   # 땅 이름 (jimyeong.py)
            "chronicle": getattr(self, "chronicle", None) or [], "chr_firsts": getattr(self, "chr_firsts", None), "chr_weds": getattr(self, "chr_weds", None), "chr_age": getattr(self, "chr_age", 0),   # 마을 연대기 (yeondaegi.py)
            "suns": getattr(self, "suns", {}),   # 해바라기 (haebaragi.py)
            "mats": getattr(self, "mats", {}),   # 돗자리 (dotjari.py)   # 성탄절 (seongtan.py)   # 보물찾기 (bomul.py)
            "dogs": [g.to_list() for g in self.dogs.values()],
        }

    def save(self, path=None):
        path = Path(path or self.save_path)
        path.parent.mkdir(parents=True, exist_ok=True)
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(self.to_dict(), ensure_ascii=False), encoding="utf-8")
        os.replace(tmp, path)

    def load(self, path):
        from ..config import JOBS
        d = json.loads(Path(path).read_text(encoding="utf-8"))
        if d.get("seed") != self.seed:
            raise ValueError("다른 지형의 저장 파일")
        self.t, self.next_id = d["t"], d["next_id"]
        self.next_train, self.train_count = d["next_train"], d["train_count"]
        self.night_index, self.was_night = d["night_index"], d["was_night"]
        self.used_names = set(d["used_names"])
        for rid, (amt, at) in d["res"].items():
            r = self.res.get(int(rid))
            if r:
                r.amt, r.regrow_at = amt, at
        self.fires = {}
        for fid, x, y, fuel, lit, pile, builder in d["fires"]:
            f = Fire(fid, x, y, builder)
            f.fuel, f.lit, f.pile = fuel, lit, pile
            self.fires[fid] = f
        self.graves = {}
        for row in d["graves"]:
            gid, x, y, name, job, lived, cause, inv = row[:8]
            g = Grave.bundle(gid, x, y, inv)
            g.name, g.job, g.lived, g.cause = name, job, lived, cause
            g.notes = list(row[8]) if len(row) > 8 else []
            g.tended = float(row[9]) if len(row) > 9 else 0.0
            g.funeral = int(row[10]) if len(row) > 10 else 0   # 상여 (sangyeo.py)
            if len(row) > 11:   # 유언장 (yueon.py)
                g.heir, g.heir_until, g.will_notes, g.heir_done = int(row[11][0]), float(row[11][1]), list(row[11][2]), bool(row[11][3])
            self.graves[gid] = g
        self.people = {}
        for pd in d["people"]:
            job = pd["job"] if pd["job"] in JOBS else "회사원"
            p = Person(pd["id"], pd["name"], job, pd["born"], pd["token"])
            for k in self.PERSON_FIELDS:
                if pd.get(k) is not None and k != "job":
                    setattr(p, k, pd[k])
            p.known = set(pd["known"])
            p.knows, p.mastered, p.fails = set(pd["knows"]), set(pd["mastered"]), pd["fails"]
            p.dreamed = set(pd.get("dreamed", ()))
            p.bot_role = pd.get("bot_role")
            p._bot_bad, p._bot_helped = pd.get("bot_bad") or {}, pd.get("bot_helped") or {}
            p.connected = False
            p.action = None
            p.mx = p.my = 0.0
            p.phone_on = False
            self.people[p.id] = p
        self.animals = {}
        for aid, kind, x, y, hp in d["animals"]:
            from ..config import ANIMALS
            if kind not in ANIMALS:
                continue
            a = Animal(aid, kind, x, y)
            a.hp = hp
            self.animals[aid] = a
        self.structs = {}
        for row in d["structs"]:
            sid, kind, x, y, owner, inv, village, name = row[:8]
            s = Struct(sid, kind, x, y, owner)
            s.inv, s.village, s.name = inv, village, name
            s.job = row[8] if len(row) > 8 else None
            self.structs[sid] = s
        self.villages = {}
        for v in d["villages"]:
            v["members"], v["banned"] = set(v["members"]), set(v["banned"])
            self.villages[v["id"]] = v
        self.inventions, self.lives = d["inventions"], d["lives"]
        self.weather, self.weather_until, self.flood = d["weather"], d["weather_until"], d["flood"]
        self.last_rain = d.get("last_rain", self.t)
        self.snow_ground = d.get("snow_ground", 0.0)   # 설피 (이백예순째 장)
        self.wildfires = {w["id"]: w for w in d.get("wildfires", [])}
        self._wf_id = max(self.wildfires, default=0)
        self.locusts = {l.pop("id"): l for l in (dict(x) for x in d.get("locusts", []))}   # 메뚜기 떼 (아흔아홉째 장)
        self.bolt_trees = {int(k): v for k, v in d.get("bolt_trees", [])}
        self.taepung_at, self.taepung_until = d.get("taepung_at"), d.get("taepung_until", 0.0)   # 태풍 (백서른한째 장)
        self.quake_at = d.get("quake_at")   # 지진 (백스물일곱째 장): 땅울림이 시작됐으면 이어서
        self.slide_rain = d.get("slide_rain", 0.0)   # 산사태 (백서른아홉째 장)
        self.fog_until = d.get("fog_until", 0.0)   # 안개 (백마흔셋째 장)
        self.jangma_until = d.get("jangma_until", 0.0)   # 장마 (백마흔아홉째 장)
        self.ice_until = d.get("ice_until", 0.0)   # 빙판 (백쉰두째 장)
        self.heat_until = d.get("heat_until", 0.0)   # 불볕더위 (백서른다섯째 장)
        self.hanpa_until = d.get("hanpa_until", 0.0)   # 한파 (431장)
        self.ggot_until = d.get("ggot_until", 0.0)   # 꽃샘추위 (백예순다섯째 장)
        self.hwangsa_until = d.get("hwangsa_until", 0.0)   # 황사 (백열일곱째 장)
        self.gyes = {g["id"]: g for g in d.get("gyes", [])}   # 계 (이백일흔여덟째 장)
        self.coils = dict(d.get("coils") or {})   # 모기향 (사백쉰일곱째 장)
        self.pboats = dict(d.get("pboats") or {})   # 종이배 (사백예순여섯째 장)
        self.mia = d.get("mia") or None   # 길 잃은 아이 (사백예순여덟째 장)
        self.doves = dict(d.get("doves") or {})   # 비둘기 (사백예순아홉째 장)
        self.bt_reqs = list(d.get("bt_reqs") or [])   # 부탁판 (사백일흔두째 장)
        self.nagne = d.get("nagne") or None   # 나그네 (사백일흔셋째 장)
        self.balls = dict(d.get("balls") or {})   # 공차기 (사백일흔다섯째 장)
        self.places = dict(d.get("places") or {})   # 땅 이름 (사백여든넷째 장)
        self.chronicle = list(d.get("chronicle") or []); self.chr_firsts = d.get("chr_firsts"); self.chr_weds = d.get("chr_weds"); self.chr_age = int(d.get("chr_age") or 0)   # 마을 연대기 (오백째 장)
        self.suns = dict(d.get("suns") or {})   # 해바라기 (사백일흔여덟째 장)
        self.mats = dict(d.get("mats") or {})   # 돗자리 (사백쉰셋째 장)
        self.xmas_trees = dict(d.get("xmas_trees") or {})   # 성탄절 (사백마흔여덟째 장)
        self.treasures = dict(d.get("treasures") or {})   # 보물찾기 (사백마흔다섯째 장)
        self.cats = {c.pop("id"): c for c in (dict(x) for x in d.get("cats", []))}   # 고양이 (백스물한째 장)
        self.dk_spots = [list(x) for x in d.get("dk_spots", [])]   # 도깨비 자리 (백스물다섯째 장)
        self.wisps = {x.pop("pid"): x for x in (dict(y) for y in d.get("wisps", []))}   # 벼락 맞은 나무 (백열째 장)
        self.fish_stock = {int(k): v for k, v in (d.get("fish_stock") or {}).items()}
        if "dogs" in d:
            from .dogs import Dog
            self.dogs = {x[0]: Dog.from_list(x) for x in d["dogs"]}
        self.tigers = {}
        if self.is_night:   # 밤 도중에 켜면 호랑이도 다시 깬다
            self.was_night = False
        self.graves_changed = self.structs_changed = True
