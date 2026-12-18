import tempfile
import unittest
from pathlib import Path
from gfg_plugin.lite_hud import Hud, HEADER, items_for
from gfg_plugin.kedavra.hud_render import render, scale_for, _logo, _atlas

def snapshot():
    return {"game":True,"refresh":90,"engine":{"fresh":True,"lite_capable":True,"state":"active","output_height":800},"live":{"fps":90,"real":30},"governor":{"tdp_w":8.5}}

class LiteHudTest(unittest.TestCase):
    def test_original_assets_and_two_rings(self):
        items=items_for(snapshot())
        self.assertEqual([x["label"] for x in items],["FPS · 30 REAL","TDP W"])
        self.assertEqual([x["size"] for x in items],[54,48])
        self.assertEqual([x["text"] for x in items],["90","8.5"])
        for height in (800,1200,1600):
            s=scale_for(height)
            self.assertIsNotNone(_logo(s))
            self.assertIn(f"fps@{s}",_atlas())
            w,h,b=render(items,s)
            self.assertEqual(len(b),w*h*4)
            self.assertEqual(b[3],0)
            self.assertIn(255,b[3::4])
            self.assertEqual((w,h,b),render(items,s))
        snap=snapshot()
        snap["governor"]={}
        self.assertEqual(items_for(snap)[1]["text"],"—")

    def test_publish_rate_and_hide(self):
        with tempfile.TemporaryDirectory() as tmp:
            now=[0.0]
            path=Path(tmp)/"hud.raw"
            h=Hud(path,lambda:now[0])
            snap=snapshot()
            h.tick(True,snap)
            b=path.read_bytes()
            magic,version,w,ht,corner,margin,seq,_=HEADER.unpack(b[:32])
            self.assertEqual((magic,version,corner,margin),(0x4847464b,1,1,11))
            self.assertEqual(len(b),32+w*ht*4)
            snap["live"]["fps"]=60
            now[0]=0.5
            h.tick(True,snap)
            self.assertEqual(path.read_bytes(),b)
            now[0]=1.1
            h.tick(True,snap)
            self.assertNotEqual(path.read_bytes(),b)
            updated=path.read_bytes()
            now[0]=2.2
            h.tick(True,snap)
            self.assertEqual(path.read_bytes(),updated)
            h.tick(False,snap)
            self.assertFalse(path.exists())

    def test_partial_presented_counters_keep_measured_fps(self):
        from gfg_plugin.rates import live_for
        st={"state":"active","refresh_ns":1e9/90}
        rates=dict(sources=24,flip_real=24,flip_gen=65,flip_unknown=1,
                   flip_repeat=0,flip_missed=0,flip_uneven=0)
        live=live_for(st,rates)
        self.assertEqual((live["fps"],live["output_lower"],live["output_upper"]),(89,89,90))
        self.assertIsNone(live["pace"])
        rates.update(flip_gen=55,flip_unknown=11)
        live=live_for(st,rates)
        self.assertIsNone(live["fps"])
        self.assertIsNone(live["output_lower"])
    def test_prediction_never_invents_output_during_gap(self):
        from gfg_plugin.rates import live_for
        with tempfile.TemporaryDirectory() as tmp:
            now=[0.0]
            h=Hud(Path(tmp)/"hud.raw",lambda:now[0])
            snap=snapshot()
            snap["engine"].update(predictive=True,state="active",refresh_ns=1e9/90)
            h.tick(True,snap)
            snap["live"]["fps"]=None
            now[0]+=1.1
            h.tick(True,snap)
            self.assertEqual(h.key[1][0]["text"],"-")
            snap["live"]=live_for(snap["engine"],dict(sources=30,flip_real=30,flip_gen=0,
                flip_unknown=0,flip_repeat=60,flip_missed=0,flip_uneven=0))
            now[0]+=1.1
            h.tick(True,snap)
            self.assertEqual(h.key[1][0]["text"],"30")

    def test_hud_short_gap_keeps_only_last_measured_fps(self):
        with tempfile.TemporaryDirectory() as tmp:
            now=[0.0]
            path=Path(tmp)/"hud.raw"
            h=Hud(path,lambda:now[0])
            snap=snapshot()
            snap["app"]=42
            h.tick(True,snap)
            expected=path.read_bytes()
            snap["live"]["fps"]=None
            now[0]=1.1;h.tick(True,snap)
            self.assertEqual(path.read_bytes(),expected)
            self.assertIsNone(snap["live"]["fps"])
            now[0]=2.2;h.tick(True,snap)
            self.assertEqual(path.read_bytes(),expected)
            now[0]=3.3;h.tick(True,snap)
            self.assertNotEqual(path.read_bytes(),expected)
            self.assertEqual(h.key[1][0]["text"],"-")
            snap["live"]["fps"]=0
            now[0]=4.4;h.tick(True,snap)
            self.assertEqual(h.key[1][0]["text"],"0")
            snap["app"]=43;snap["live"]["fps"]=None
            now[0]=5.5;h.tick(True,snap)
            self.assertEqual(h.key[1][0]["text"],"-")
    def test_tile_cache_eviction_preserves_pixels_and_hot_ring(self):
        from gfg_plugin.kedavra import hud_render as r
        r._TILES.clear()
        items=items_for(snapshot())
        expected=r.render(items)
        for i in range(140):
            other=[dict(items[0], text=str(i), frac=i/140),items[1]]
            r.render(other)
        self.assertLessEqual(len(r._TILES),128)
        self.assertEqual(expected,r.render(items))
        self.assertTrue(any(k[5]=="8.5" for k in r._TILES))
        r._TILES.clear()
        self.assertEqual(expected,r.render(items))
