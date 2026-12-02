import os
import tempfile
import unittest
from unittest.mock import patch
from pathlib import Path
import helpers
from gfg_plugin.blade import control

class BladeTest(unittest.TestCase):
    def test_select_and_release_only_owned_effect(self):
        state={control.ATOM:'OTHER.fx'}
        def prop(*args):
            if args==("GAMESCOPE_XWAYLAND_SERVER_ID",): return "server(CARDINAL) = 0"
            if args[0]=="-f": state[control.ATOM]=args[-1]
            elif args[0]=="-remove": state.pop(control.ATOM,None)
            return f'prop(UTF8_STRING) = "{state[args[0]]}"' if args[0] in state else "not found"
        with tempfile.TemporaryDirectory() as home, patch.dict(os.environ,HOME=home), patch.object(control,"xprop",prop):
            with self.assertRaises(ValueError): control.run(True,b"effect")
            control.run(False,b"")
            self.assertEqual(state[control.ATOM],"OTHER.fx")
            state.clear()
            control.run(True,b"effect")
            self.assertEqual(state[control.ATOM],control.NAME)
            self.assertEqual((Path(home)/".local/share/gamescope/reshade/Shaders"/control.NAME).read_bytes(),b"effect")
            control.run(False,b"")
            self.assertFalse(state)
