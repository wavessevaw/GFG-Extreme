"""Real legacy ownership/thermal shell + experimental controller integration."""
import os,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from types import SimpleNamespace
from helpers import Clock
from sandbox.vdeck import VPower,VGame
from sandbox.run import make_rig,play
from gfg_plugin.governor import PowerGovernor
from gfg_plugin.pilot import PointPilot
from gfg_plugin.kng_runtime import KNGBridge,SingleRisk,MODEL_PATH,configured

class Neutral:
    models=[None];cal={"threshold":.25}
    def predict(self,*a):return dict(mean=[0.]*6,max=[0.]*6,min=[0.]*6)

class Integration(unittest.TestCase):
    def make(self,power=None):
        self.clock=Clock()
        self.power=power or VPower(user_tdp=15,minimum=4)
        self.bridge=KNGBridge(Neutral())
        self.g=PowerGovernor(self.power,None,clock=self.clock,kng=self.bridge,
                             startup_guard=True,response_guard=True,recovery_guard=True)
    def tick(self,**kw):
        self.clock.t+=1
        s=dict(game=True,key="game",objective="battery",cap=30,epoch=1,
            real=30.,pace=1.,pace_required=True,temp_c=65.,draw_w=6.,
            over_budget=0.,ring_miss=0.,ac=False,dock=False,kng_mult=3,
            kng_eligible=True,kng_fresh=True,kng_cpu=40.,kng_gpu=50.,
            kng_sensor_age=0.,kng_launch_at=100.)
        s.update(kw);self.power.draw=s["draw_w"] or 0
        return self.g.tick(s)
    def start_probe(self):
        self.make()
        for _ in range(5):self.tick()
        self.assertTrue(self.bridge.active)
        self.assertIsNotNone(self.bridge.transaction())
        self.assertLess(self.power.tdp,15)
    def test_realistic_pace_does_not_pin_ceiling(self):
        for mode in ("battery","autopilot"):
            self.make()
            for i in range(90):
                # Ordinary cadence variation, no actual demand for 15W.
                self.tick(objective=mode,real=29.4,pace=.94 if i%4 else .965,draw_w=5.0)
            self.assertLessEqual(self.power.tdp,8,(mode,self.g.status()))
    def test_single_hitch_does_not_pin_ceiling(self):
        self.start_probe()
        self.tick(real=20.,pace=.8,draw_w=5.)
        self.assertEqual(self.power.tdp,15)
        for i in range(90):
            self.tick(real=29.4,pace=.945 if i%5 else .92,draw_w=5.)
        self.assertLessEqual(self.power.tdp,9,self.g.status())
    def test_binding_failure_remains_protected(self):
        self.start_probe()
        self.tick(real=20.,pace=.7,draw_w=13.8)
        self.assertEqual(self.power.tdp,15)
        for _ in range(10):self.tick(real=30.,pace=.96,draw_w=14.)
        self.assertEqual(self.power.tdp,15)
    def test_battery_continuous_search_27_28fps(self):
        self.make()
        for i in range(90):
            self.tick(real=27.2 if i%3 else 28.1,pace=.90,draw_w=4.8)
        self.assertLessEqual(self.power.tdp,7,self.g.status())
        self.assertGreaterEqual(self.bridge.controller.counts["battery-cycle-release"],8)
    def test_battery_one_watt_up_only_on_confirmed_deficit(self):
        self.make()
        for _ in range(60):self.tick(real=28.,pace=.92,draw_w=5.)
        # Finish any active down probe before testing unsolicited rises.
        for _ in range(20):self.tick(real=28.,pace=.92,draw_w=self.power.tdp)
        for _ in range(40):
            if self.bridge.transaction() is None:break
            self.tick(real=28.,pace=.92,draw_w=self.power.tdp)
        old=self.power.tdp
        self.tick(real=25.9,pace=.86,draw_w=old-.1)
        self.assertEqual(self.power.tdp,old)
        self.tick(real=28.,pace=.92,draw_w=old-.1)
        self.assertEqual(self.power.tdp,old)
        for _ in range(6):
            before=self.power.tdp
            self.tick(real=25.8,pace=.86,draw_w=before-.1)
            self.assertLessEqual(self.power.tdp-before,1.001)
        self.assertGreater(self.power.tdp,old)
    def test_battery_retry_after_genuine_floor_moves(self):
        self.make()
        for i in range(200):
            floor=10 if i<75 else 6
            w=self.power.tdp
            real=28. if w>=floor else 24.
            self.tick(real=real,pace=.93 if real>=27 else .8,draw_w=min(w-.05,floor-.2))
        self.assertLessEqual(self.power.tdp,7,self.g.status())
    def test_battery_no_headroom_still_retries(self):
        self.make()
        for i in range(110):
            w=self.power.tdp
            self.tick(real=28.,pace=.92,draw_w=w-.05)
        self.assertLessEqual(self.power.tdp,9,self.g.status())
    def test_autopilot_continuous_search_on_variable_points(self):
        for cap,mult in ((30,3.),(35,90/35),(40,2.25),(45,2.),(24,3.75)):
            self.make()
            for i in range(100):
                self.tick(objective="autopilot",cap=cap,kng_mult=mult,
                          real=cap*(.94 if i%4 else .97),pace=.94,draw_w=4.8)
            self.assertTrue(self.bridge.active,(cap,self.g.status()))
            self.assertLessEqual(self.power.tdp,7,(cap,self.g.status()))
            self.assertGreaterEqual(self.bridge.controller.counts["autopilot-cycle-release"],8)
            if mult>3:
                self.assertEqual(self.bridge.controller.counts["inference_calls"],0)
    def test_battery_low_point_x375(self):
        self.make()
        for _ in range(90):self.tick(cap=24,kng_mult=3.75,real=22.2,pace=.92,draw_w=4.8)
        self.assertTrue(self.bridge.active)
        self.assertLessEqual(self.power.tdp,7,self.g.status())
        self.assertEqual(self.bridge.controller.counts["inference_calls"],0)
    def test_autopilot_short_hitch_and_moving_floor(self):
        self.make()
        for i in range(240):
            cap=40 if i<130 else 30
            epoch=1 if i<130 else 2
            floor=10 if i<75 else 6
            w=self.power.tdp
            real=cap*.96 if w>=floor else cap*.81
            if i in (27,55,96,164):real=cap*.86
            self.tick(objective="autopilot",cap=cap,epoch=epoch,kng_mult=90/cap,
                      real=real,pace=.95 if real>=cap*.93 else .86,
                      draw_w=min(w-.05,floor-.2))
        self.assertLessEqual(self.power.tdp,7,self.g.status())
        self.assertTrue(self.bridge.active)
    def test_autopilot_recovery_one_watt(self):
        self.make()
        for i in range(100):
            self.tick(objective="autopilot",cap=40,kng_mult=2.25,real=39.,pace=.96,draw_w=4.8)
        for i in range(40):
            if self.bridge.transaction() is None:break
            self.tick(objective="autopilot",cap=40,kng_mult=2.25,real=39.,pace=.96,draw_w=self.power.tdp)
        old=self.power.tdp
        self.tick(objective="autopilot",cap=40,kng_mult=2.25,real=34.,pace=.86,draw_w=old-.1)
        self.assertEqual(self.power.tdp,old)
        self.tick(objective="autopilot",cap=40,kng_mult=2.25,real=39.,pace=.96,draw_w=old-.1)
        self.assertEqual(self.power.tdp,old)
        for _ in range(7):
            before=self.power.tdp
            self.tick(objective="autopilot",cap=40,kng_mult=2.25,real=33.,pace=.85,draw_w=before-.1)
            self.assertLessEqual(self.power.tdp-before,1.001)
        self.assertGreater(self.power.tdp,old)
    def output_tick(self,output=90.,**kw):
        return self.tick(kng_output_control=True,kng_output=output,kng_refresh=90,**kw)
    def test_output_first_requires_native_even_when_output_holds(self):
        for mode in ("battery",):
            self.make()
            for i in range(90):
                self.output_tick(89.,objective=mode,real=26.5,pace=.85,draw_w=4.8)
            self.assertEqual(self.power.tdp,15.)
            self.assertEqual(self.bridge.controller.counts["output-cycle-release"],0)
            for i in range(70):
                self.output_tick(89.,objective=mode,real=30.,pace=.85,draw_w=4.8)
            self.assertLessEqual(self.power.tdp,7,(mode,self.g.status()))

    def test_x3_45fps_headroom_15_to_10_no_pingpong(self):
        for mode in ("battery",):
            self.make()
            visited=set()
            for i in range(150):
                w=self.power.tdp
                age=self.clock.t-self.g.changed_at
                # Native 45 FPS uncapped; at x3 the game caps at 30.
                # Model a four-second post-write clock transient.
                if w>=10:
                    out,real=(78.,26.) if age<4 and w<15 else (90.,30.)
                else:
                    out,real=65.,22.
                self.output_tick(out,objective=mode,real=real,pace=out/90,
                                 draw_w=min(w-.05,9.5),cap=30,kng_mult=3)
                visited.add(self.power.tdp)
                self.assertEqual(self.g.cap,30)
            self.assertTrue({14.,13.,12.,11.,10.}<=visited,(mode,visited))
            self.assertLessEqual(self.power.tdp,10,self.g.status())
            self.assertGreaterEqual(self.power.tdp,9,self.g.status())
    def test_partial_output_continues_descent(self):
        for mode in ("battery",):
            self.make()
            for i in range(70):
                self.output_tick(88.,kng_output_upper=90.,objective=mode,draw_w=4.8)
            self.assertLessEqual(self.power.tdp,6,(mode,self.g.status()))
            self.assertTrue(self.bridge.active)

    def test_uncertain_output_cannot_trigger_false_recovery(self):
        self.make()
        for i in range(40):
            self.output_tick(89.,draw_w=4.8)
        for i in range(20):
            if self.bridge.transaction() is None:break
            self.output_tick(89.,draw_w=self.power.tdp)
        old=self.power.tdp
        for i in range(25):
            self.output_tick(83.,kng_output_upper=88.,draw_w=old-.05)
            self.assertEqual(self.power.tdp,old)
            self.assertTrue(self.bridge.active)
    def test_output_controller_survives_repeated_missing_samples(self):
        for mode in ("battery",):
            self.make()
            for i in range(160):
                self.output_tick(None if i%2 else 89.,objective=mode,draw_w=4.8)
            self.assertTrue(self.bridge.active)
            self.assertIsNone(self.bridge.faulted_key)
            self.assertLessEqual(self.power.tdp,7,self.g.status())
            for _ in range(20):self.output_tick(None,objective=mode)
            self.assertTrue(self.bridge.active)
            before=self.power.tdp
            for _ in range(20):self.output_tick(89.,objective=mode,draw_w=3.)
            self.assertLessEqual(self.power.tdp,before)
    def test_output_without_apu_draw_can_still_reduce(self):
        self.make()
        for _ in range(90):self.output_tick(89.,draw_w=None)
        self.assertTrue(self.bridge.active)
        self.assertLessEqual(self.power.tdp,5,self.g.status())
    def test_output_below_target_with_spare_power_cannot_descend(self):
        for mode in ("battery",):
            self.make()
            for _ in range(100):self.output_tick(87.,objective=mode,draw_w=5.)
            self.assertTrue(self.bridge.active)
            self.assertEqual(self.power.tdp,15.)
            self.assertEqual(self.bridge.controller.counts["output-cycle-release"],0)

    def test_probe_rolls_back_persistent_native_deficit(self):
        self.make()
        for i in range(120):
            w=self.power.tdp
            self.output_tick(90.,real=30. if w>=10 else 28.,draw_w=min(w-.05,9.5))
        self.assertGreaterEqual(self.power.tdp,9)
        self.assertLessEqual(self.power.tdp,10)
        self.assertGreater(self.bridge.controller.counts["probe-timeout"],0)

    def test_warm_output_controller_can_descend_without_raising(self):
        self.make()
        for _ in range(70):self.output_tick(89.,temp_c=81.,draw_w=5.)
        self.assertTrue(self.bridge.active)
        self.assertLessEqual(self.power.tdp,6,self.g.status())
        old=self.power.tdp
        for _ in range(15):self.output_tick(70.,temp_c=81.,draw_w=old-.05)
        self.assertLessEqual(self.power.tdp,old)
    def test_moderate_light_scene_descent_half_frequency(self):
        for mode in ("battery",):
            self.make()
            writes=[]
            for i in range(70):
                old=self.power.tdp
                self.output_tick(89.,objective=mode,real=30.,pace=.89,draw_w=4.8)
                if self.power.tdp<old:writes.append(i)
            self.assertLessEqual(self.power.tdp,6,(mode,self.g.status()))
            self.assertGreaterEqual(len(writes),9)
            self.assertTrue(all(b-a>=4 for a,b in zip(writes,writes[1:])),writes)
            self.assertEqual(self.bridge.controller.counts["inference_calls"],0)

    def test_short_hitch_does_not_confirm_or_prevent_recovered_descent(self):
        for mode in ("battery",):
            self.make()
            for i in range(110):
                self.output_tick(80. if i%7==3 else 89.,objective=mode,
                                 real=27. if i%7==3 else 30.,draw_w=4.8)
            self.assertLessEqual(self.power.tdp,7,(mode,self.g.status()))

    def test_moderate_high_draw_search_six_seconds(self):
        self.make()
        writes=[]
        for i in range(100):
            old=self.power.tdp
            self.output_tick(89.,objective="battery",draw_w=old-.05)
            if self.power.tdp<old:writes.append(i)
        self.assertLessEqual(self.power.tdp,5,self.g.status())
        self.assertTrue(all(b-a>=6 for a,b in zip(writes,writes[1:])),writes)

    def test_aggressive_no_rapid_nonbinding_ratchet(self):
        self.make()
        for i in range(40):
            self.output_tick(89.,draw_w=4.8)
        for i in range(40):
            if self.bridge.transaction() is None:break
            self.output_tick(89.,draw_w=self.power.tdp)
        old=self.power.tdp
        for i in range(11):
            self.output_tick(77.,draw_w=0.5)
            self.assertEqual(self.power.tdp,old)
    def test_output_first_moving_floor(self):
        self.make()
        for i in range(300):
            floor=10 if i<100 else 6
            w=self.power.tdp
            out=89. if w>=floor else 76.
            if i in (27,54,102,148):out=80.
            self.output_tick(out,objective="battery",real=30.,pace=.99,draw_w=min(w-.05,floor-.2))
        self.assertLessEqual(self.power.tdp,7,self.g.status())
    def test_output_first_does_not_confuse_base_with_output(self):
        self.make()
        for _ in range(80):self.output_tick(90.,draw_w=5.)
        for _ in range(40):
            if self.bridge.transaction() is None:break
            self.output_tick(90.,draw_w=self.power.tdp)
        old=self.power.tdp
        self.output_tick(74.,real=30.,pace=1.,draw_w=old-.1)
        self.assertEqual(self.power.tdp,old)
        self.output_tick(90.,real=26.,pace=.8,draw_w=old-.1)
        self.assertEqual(self.power.tdp,old)
        self.output_tick(90.,real=30.,pace=1.,draw_w=old-.1)
        for _ in range(12):
            before=self.power.tdp
            self.output_tick(76.,real=30.,pace=1.,draw_w=before-.1)
            self.assertLessEqual(self.power.tdp-before,1.001)
        self.assertGreater(self.power.tdp,old)
    def test_output_first_missing_output_cannot_fake_success(self):
        # Exercise the first and later downward transactions; a missing
        # measurement must restore the prior verified point, not 15 W.
        for accepted in (0,1,3):
            self.make()
            for _ in range(60):
                self.output_tick(90.)
                tx=self.bridge.transaction()
                if tx and tx[0]=="probe" and self.bridge.controller.counts["accepted"]>=accepted:
                    break
            else:self.fail("no active probe")
            self.assertEqual(self.bridge.controller.counts["accepted"],accepted)
            previous=tx[2]
            self.assertEqual(previous,15-accepted)
            self.assertEqual(self.power.tdp,previous-1)
            for _ in range(2):
                self.output_tick(None)
                self.assertEqual(self.power.tdp,previous-1)
                self.assertIsNotNone(self.bridge.transaction())
            self.output_tick(None)
            self.assertEqual(self.power.tdp,previous)
            self.assertIsNone(self.bridge.transaction())
            self.assertEqual(self.bridge.controller.counts["accepted"],accepted)
    def test_output_dynamic_caps_require_native_target(self):
        for cap in (35,40,45):
            self.make()
            for _ in range(30):
                self.output_tick(90.,objective="autopilot",cap=cap,kng_mult=90/cap,
                                 real=cap-2,draw_w=5.)
            self.assertEqual(self.power.tdp,15.)
            for _ in range(70):
                self.output_tick(89.,objective="autopilot",cap=cap,kng_mult=90/cap,
                                 real=cap-.5,draw_w=5.)
            self.assertEqual(self.power.tdp,12.)
    def test_autopilot_saves_one_to_three_watts_not_battery_floor(self):
        for cap in (30,35,40,45):
            self.make()
            writes=[]
            for i in range(160):
                old=self.power.tdp
                self.output_tick(89.,objective="autopilot",cap=cap,kng_mult=90/cap,
                                 real=float(cap),draw_w=5.)
                if self.power.tdp<old:writes.append(i)
            self.assertEqual(self.power.tdp,12.)
            self.assertEqual(len(writes),3)
            self.assertTrue(all(b-a>=16 for a,b in zip(writes,writes[1:])),writes)
            # Demand can recover above the saving target.
            for _ in range(40):
                self.output_tick(77.,objective="autopilot",cap=cap,kng_mult=90/cap,
                                 real=cap-3.,draw_w=self.power.tdp-.05)
            self.assertGreater(self.power.tdp,12.)
    def test_median_warm_start_probe_keeps_searching_and_can_rollback(self):
        self.make()
        self.output_tick(90.,kng_start_w=10.,draw_w=6.)
        self.assertEqual(self.power.tdp,10.)
        self.assertEqual(self.bridge.transaction()[0],"probe")
        for _ in range(70):self.output_tick(90.,draw_w=5.)
        self.assertLess(self.power.tdp,10.)
        self.make()
        self.output_tick(90.,kng_start_w=10.,draw_w=6.)
        for _ in range(12):self.output_tick(70.,real=24.,draw_w=9.9)
        self.assertEqual(self.power.tdp,15.)
        self.make()
        self.output_tick(90.,objective="autopilot",kng_start_w=8.,draw_w=5.)
        self.assertEqual(self.power.tdp,12.)
    def test_stable_power_median_persistence_and_session_restart(self):
        from gfg_plugin.game_book import GameBook
        with tempfile.TemporaryDirectory() as d:
            path=Path(d)/"book.json"
            book=GameBook(path)
            book.remember_stable_power({(42,90,False,"battery",30):{90:10,100:30,150:1},
                                       (42,90,False,"autopilot",40):{130:25},
                                       (42,90,False,"autopilot",45):{140:5}})
            book=GameBook(path)
            self.assertEqual(book.stable_start(42,90,False,"battery",30),10.)
            self.assertEqual(book.stable_start(42,90,False,"autopilot",40),13.)
            self.assertEqual(book.stable_auto_point(42,90,False),40)
            self.assertIsNone(book.stable_start(42,90,False,"autopilot",30))
            self.assertIsNone(book.stable_start(42,90,False,"autopilot",45))
            self.assertIsNone(book.stable_start(43,90,False,"battery",30))
            self.assertIsNone(book.stable_start(42,60,False,"battery",30))
            self.assertIsNone(book.stable_start(42,90,True,"battery",30))
    def test_service_records_only_stable_seconds_and_reuses_median(self):
        with patch.dict(os.environ,{"GFG_EXPERIMENTAL_KNG":"1","GFG_EXPERIMENTAL_HPCG":"0"}):
            rig=make_rig(VGame("median-session",85,noise=0),objective="battery")
            play(rig,300)
            app=rig.game.app_id
            groups=rig.service.stable_power_samples
            self.assertTrue(groups,rig.service.governor.status())
            rig.service.stop()
            hint=rig.service.book.stable_start(app,90,False,"battery",30)
            self.assertIsNotNone(hint)
            self.assertLess(hint,15)
            new=make_rig(VGame("median-session",85,noise=0),objective="battery")
            new.service.book=rig.service.book
            play(new,20)
            self.assertTrue(any(x.get("why")=="kng-output-warm-start" for x in new.log),new.log[-20:])
            self.assertLess(new.power.tdp,15)
            new.service.stop()
    def test_output_first_pilot_mode_separation_and_dynamic_ladder(self):
        for mode in ("battery","autopilot"):
            clock=Clock();pilot=PointPilot(clock=clock)
            req={"point":30,"base_fps":30}
            visited=set()
            for i in range(170):
                clock.t+=1
                ctx=dict(fg="auto",objective=mode,autopilot=mode=="autopilot",
                         app=42,refresh=90,game=True,output_first=True,confirmed=True,
                         output=90.,output_upper=90.,real=float(req["base_fps"] or 30),
                         pace=1.,pace_required=True,tdp_w=8.,at_ceiling=False,
                         gpu_busy=30.,cpu_top=30.,gov_settled=False,settling=False)
                req=pilot.tick(ctx)
                self.assertFalse(req["hold_ceiling"])
                visited.add(req["point"])
            if mode=="battery":
                self.assertEqual(visited,{30})
                self.assertEqual(pilot.promotions,0)
            else:
                self.assertTrue({30,35,40,45}<=visited,visited)
                self.assertEqual(pilot.point,45)
                # Expensive point demotes even though continuous KNG
                # never reports the obsolete settled predicate.
                for _ in range(70):
                    clock.t+=1
                    ctx.update(real=float(req["base_fps"] or 30),tdp_w=15.,at_ceiling=True)
                    req=pilot.tick(ctx)
                    self.assertFalse(req["hold_ceiling"])
                self.assertLess(pilot.point,45)
                self.assertGreater(pilot.demotions,0)
    @unittest.skipUnless(MODEL_PATH.exists(),"packaged model not prepared")
    def test_real_service_output_first_no_ceiling_measurement(self):
        with patch.dict(os.environ,{"GFG_EXPERIMENTAL_KNG":"1","GFG_EXPERIMENTAL_HPCG":"0"}):
            for mode in ("battery","autopilot"):
                rig=make_rig(VGame("output-first",85,noise=0),objective=mode)
                play(rig,150)
                if mode=="battery":
                    self.assertEqual(rig.service.pilot.point,30,mode)
                    self.assertTrue(all(x["phase"] not in ("measure","trial") for x in rig.timeline))
                else:
                    self.assertIn(rig.service.pilot.point,(30,35,40,45))
                    self.assertTrue(all(x["phase"]!="measure" for x in rig.timeline))
                if mode=="battery":
                    self.assertLessEqual(rig.power.tdp,10,(mode,rig.service.governor.status()))
                else:
                    self.assertGreaterEqual(rig.power.tdp,12)
                    self.assertLessEqual(rig.power.tdp,15)
                # The session may finish inside a bounded base trial.
                if rig.service.pilot.phase=="trial":
                    play(rig,35)
                self.assertTrue(rig.service.governor.status()["implementation"]=="kng")
                rig.service.stop()
    def test_down_probe_and_rollback(self):
        self.start_probe()
        s=self.tick(real=20.,pace=.7,draw_w=self.power.tdp-.1)
        self.assertEqual(self.power.tdp,15)
        self.assertEqual(s["implementation"],"kng")
        self.assertIsNone(self.bridge.transaction())
    def test_context_switch_rolls_back(self):
        self.start_probe()
        self.tick(epoch=2)
        self.assertEqual(self.power.tdp,15)
        self.assertIsNone(self.bridge.transaction())
    def test_invalid_freshness_rolls_back(self):
        self.start_probe()
        self.tick(kng_fresh=False)
        self.assertEqual(self.power.tdp,15)
    def test_ring_fault_rolls_back(self):
        self.start_probe()
        self.tick(ring_miss=1.)
        self.assertEqual(self.power.tdp,15)
    def test_external_slider_wins(self):
        self.start_probe()
        self.power.steam_slider(7)
        for _ in range(10):self.tick()
        self.assertEqual(self.power.tdp,7)
        self.assertFalse(self.g.owned)
    def test_thermal_priority(self):
        self.start_probe()
        self.tick(temp_c=98.)
        self.assertEqual(self.power.tdp,4)
        self.assertFalse(self.bridge.active)
    def test_pilot_and_restore(self):
        self.start_probe()
        self.tick(hold_ceiling=True,cap=0,kng_eligible=False)
        self.tick(hold_ceiling=True,cap=0,kng_eligible=False)
        self.assertEqual(self.power.tdp,15)
        self.tick(game=False)
        self.assertFalse(self.power.owned)
        self.assertEqual(self.power.tdp,15)
    def test_balanced_remains_legacy(self):
        self.make()
        s=self.tick(objective="balanced")
        self.assertEqual(s["implementation"],"legacy")
    def test_write_failure_restores_and_falls_back(self):
        class Failing(VPower):
            fail=False
            def set_tdp_w(self,w):
                if self.fail:return {"success":False,"error":"test write failure","state":self.status()}
                return super().set_tdp_w(w)
        power=Failing(user_tdp=15,minimum=4)
        self.make(power)
        for _ in range(3):self.tick()
        power.fail=True
        for _ in range(4):self.tick()
        self.assertFalse(self.bridge.active)
        self.assertEqual(self.bridge.faulted_key,"game")
        self.assertEqual(power.tdp,15)
    def test_missing_optional_model_keeps_measured_output_controller(self):
        with tempfile.TemporaryDirectory() as d:
            st=SimpleNamespace(path=Path(d)/"settings.json")
            with patch.dict(os.environ,{"GFG_EXPERIMENTAL_KNG":"1","GFG_EXPERIMENTAL_HPCG":"0"}):
                with patch.object(SingleRisk,"load",side_effect=OSError("model missing")):
                    bridge=configured(st)
                    self.assertIsNotNone(bridge)
                    self.assertIsNone(bridge.model)
                    self.make()
                    self.bridge=bridge;self.g.kng=bridge
                    for _ in range(70):self.output_tick(90.,draw_w=4.8)
                    self.assertLessEqual(self.power.tdp,6,self.g.status())
    def test_opt_out_and_missing_model(self):
        with tempfile.TemporaryDirectory() as d:
            st=SimpleNamespace(path=Path(d)/"settings.json")
            with patch.dict(os.environ,{"GFG_EXPERIMENTAL_KNG":"0"}):
                self.assertIsNone(configured(st))
            with patch.dict(os.environ,{"GFG_EXPERIMENTAL_KNG":"1","GFG_EXPERIMENTAL_HPCG":"0"}):
                (Path(d)/"legacy-governor").touch()
                self.assertIsNone(configured(st))
    @unittest.skipUnless(MODEL_PATH.exists(),"packaged model not prepared")
    def test_real_model_and_service(self):
        with patch.dict(os.environ,{"GFG_EXPERIMENTAL_KNG":"1","GFG_EXPERIMENTAL_HPCG":"0"}):
            self.assertEqual(len(SingleRisk.load().models),1)
            for mode in ("battery","autopilot"):
                rig=make_rig(VGame("KNG integration",100,noise=0),objective=mode)
                seen=False
                for _ in range(250):
                    play(rig,1)
                    seen=seen or rig.service.governor.status()["implementation"]=="kng"
                    self.assertTrue(4<=rig.power.tdp<=15)
                self.assertTrue(seen,(mode,rig.service.governor.status(),rig.service.last_req))
                rig.service.stop()
                self.assertFalse(rig.power.owned)
                self.assertEqual(rig.power.tdp,15)
