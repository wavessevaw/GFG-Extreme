import json
from pathlib import Path
import tempfile
import unittest
import helpers
from gfg_plugin import direct

class TestDirect(unittest.TestCase):
    def test_registration(self):
        with tempfile.TemporaryDirectory() as td:
            home=Path(td)
            if home.stat().st_uid==0:
                self.skipTest("a non-root user is required")
            base=home/'plugin'
            lib=base/'direct/libGFGDirect.so'
            lib.parent.mkdir(parents=True)
            lib.write_bytes(b'\x7fELF\x02\x01payload')
            path=home/'.local/share/vulkan/implicit_layer.d/VkLayer_GFG_Eclipse_Direct.json'
            for i in range(2):
                self.assertTrue(direct.register(home,base))
                layer=json.loads(path.read_text())['layer']
                self.assertEqual(layer['enable_environment'],{'GFG_DIRECT':'1'})
                self.assertEqual(layer['disable_environment'],{'GFG_DIRECT_DISABLE':'1'})
                obj=Path(layer['library_path'])
                self.assertEqual(obj.read_bytes(),lib.read_bytes())
                lib.write_bytes(lib.read_bytes()+b'0')
                self.assertEqual(len(list(obj.parent.iterdir())),1)
            self.assertTrue(direct.register(home,base,True))
            self.assertFalse(path.exists() or obj.exists())
            path.write_text('{"foreign":1}')
            self.assertFalse(direct.register(home,base))
            self.assertFalse(direct.register(home,base,True))
            self.assertEqual(path.read_text(),'{"foreign":1}')
