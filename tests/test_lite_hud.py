import tempfile
import unittest
from pathlib import Path
from gfg_plugin.lite_hud import Hud, HEADER, W, H, metric, render

class LiteHudTest(unittest.TestCase):
    def test_only_two_metrics_and_cache(self):
        f,t=metric(90,90),metric(8.5,15,1)
        self.assertEqual((f,t),(("90",64),("8.5",36)))
        b=render(f,t)
        self.assertEqual(len(b),W*H*4)
        self.assertIs(b,render(f,t))

    def test_publish_rate_and_hide(self):
        with tempfile.TemporaryDirectory() as tmp:
            now=[0.0]
            path=Path(tmp)/"hud.raw"
            h=Hud(path,lambda:now[0])
            snap={"game":True,"refresh":90,"engine":{"fresh":True,"lite_capable":True},"live":{"fps":90},"governor":{"tdp_w":8.5}}
            h.tick(True,snap)
            b=path.read_bytes()
            self.assertEqual(HEADER.unpack(b[:32])[:6],(0x4847464b,1,W,H,1,12))
            snap["live"]["fps"]=60
            now[0]=0.5
            h.tick(True,snap)
            self.assertEqual(path.read_bytes(),b)
            now[0]=1.1
            h.tick(True,snap)
            self.assertNotEqual(path.read_bytes(),b)
            h.tick(False,snap)
            self.assertFalse(path.exists())
