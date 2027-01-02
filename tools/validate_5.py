"""Install/upgrade/rollback test on temporary roots using each archive's own installer.
System mutations are mocked. Actual packaged loader, ABI, --version, payload and file swaps are tested.
"""
import json
import hashlib
from pathlib import Path
import tempfile
import subprocess
import os
import sys
import zipfile


def operation(root, plugin, action, previous):
    sys.path.insert(0,str(plugin/'py_modules'))
    from gfg_plugin.kedavra.install import Installer, _run
    from gfg_plugin import paths
    def run(args, **kw):
        if args[0] in ('systemctl','sh','setcap','findmnt'):
            if action=='fail' and args[0]=='setcap':
                return 1, 'injected'
            return 0,''
        if '--library-path' in args and os.environ.get('KFG_QA_GLES_DIR'):
            graphics=Path(os.environ['KFG_QA_GLES_DIR'])
            assert {p.name for p in graphics.iterdir()}=={'libGLESv2.so.2'}
            args=list(args)
            args[args.index('--library-path')+1]+=os.pathsep+str(graphics)
        return _run(args,**kw)
    installer=Installer(plugin,root/'home',root=root,run=run)
    assert paths.VERSION==json.loads((plugin/'package.json').read_text())['version']
    if action=='remove':
        assert installer.uninstall()['ok'] and (installer.state/'disabled').exists()
    elif action=='fail':
        try:
            installer.install()
        except RuntimeError as err:
            assert 'injected' in str(err), err
        else:
            raise AssertionError('install did not fail')
        assert installer.installed_version()==previous
    else:
        assert installer.install()['needs_reboot']
        assert installer.installed_version()==installer.bundled_version()
        for rel in ['VERSION','bin/gamescope','bin/gamescopectl']:
            assert (installer.runtime/rel).read_bytes()==(plugin/'runtime'/rel).read_bytes()
    print(action, paths.VERSION, installer.installed_version())


def check(archive, prior):
    with tempfile.TemporaryDirectory() as work:
        d=Path(work)
        def unpack(src,name):
            with zipfile.ZipFile(src) as z:
                assert not z.testzip()
                assert len(z.namelist())==len(set(z.namelist()))
                assert all(n.startswith("GFG-Extreme/") and '..' not in Path(n).parts for n in z.namelist())
                z.extractall(d/name)
            return d/name/'GFG-Extreme'
        new=unpack(archive,'new')
        old=unpack(prior,'old')
        ver=(new/'runtime/VERSION').read_text().strip()
        assert ver=='kedavra-'+json.loads((new/'package.json').read_text())['version']
        assert ver in ('kedavra-5.0.0-Pro','kedavra-5.0.0-Lite')
        raw=(new/'runtime/bin/gamescope').read_bytes()
        for m in ['flip_ontime','direct_matched','vector_between','pulse_joint_uses','interpolation_only','input_source']:
            assert m.encode() in raw
        assert ('sr_single_capable'.encode() in raw)==ver.endswith('Pro')
        assert not (new/'runtime/runtime').exists()
        for name in ['py_modules/gfg_plugin/flux.py','py_modules/gfg_plugin/flux_weights.py','py_modules/gfg_plugin/direct.py']:
            assert (new/name).is_file()
        assert b'directReady' in (new/'dist/index.js').read_bytes()
        assert hashlib.sha256((new/'direct/libGFGDirect.so').read_bytes()).hexdigest()=='72eea21d7b1245ba68fdfcddba00ac968076ced16a75344f7d9d2ac451b3cad2'
        if ver.endswith('Lite'):
            assert hashlib.sha256(raw).hexdigest()=='d7b88ab0be13455eb08152f445c158396a6227353410b1ffe55015ea316f5732'
        else:
            modules=list((new/'bench').glob('*.spv'))
            assert len(modules)==13 and all(m.read_bytes() in raw for m in modules)
        root=d/'root'
        stock=root/'usr/bin/gamescope'
        stock.parent.mkdir(parents=True)
        stock.write_bytes(b'stock')
        (root/'home').mkdir()
        for path, action in [(new,'install'),(new,'update'),(old,'rollback'),(new,'fail'),
                             (new,'upgrade'),(new,'remove')]:
            subprocess.run([sys.executable,'-B',__file__,'step',str(root),str(path),action,
                            (old/'runtime/VERSION').read_text().strip()],check=True)
            assert stock.read_bytes()==b'stock'


if __name__=='__main__':
    if sys.argv[1]=='step':
        operation(Path(sys.argv[2]),Path(sys.argv[3]),sys.argv[4],sys.argv[5])
    else:
        check(*sys.argv[1:])
