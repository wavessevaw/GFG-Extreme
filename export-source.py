import pathlib, subprocess, hashlib, json
from pathlib import Path
roots = {
    "plugin": (Path("plugin"), "28a69d3d1218ad2aaba7d5fe866a22bb2bdb4210", "wavessevaw/GFG-Extreme"),
    "engine": (Path("engine"), "cb8cf10f6adb585d1c258146335e873c9e33f269", "wavessevaw/GSF_Kedavra"),
}
manifest = json.loads(Path("export-manifest.json").read_text())
out=Path("GFG_Extreme_4.1.0_Lite_Source.txt")
head="""GFG EXTREME 4.1.0 LITE — RELEASE SOURCE EXPORT
Plugin commit: 28a69d3d1218ad2aaba7d5fe866a22bb2bdb4210
Native GSF Kedavra commit: cb8cf10f6adb585d1c258146335e873c9e33f269
Published artifact: Lite.10 / native runtime Lite.5
Scope: plugin source (Python, JS, configuration), build scripts, tests and sandbox; native compositor integration, scheduler, six active compute shaders, and Vulkan test harness.
Omitted: generated frontend bundle, lockfile, upstream Gamescope tree, binary runtime, third-party dependencies and unused experimental shaders. Font and logo source data are included.
All file contents are copied verbatim; SHA-1 Git blob and byte length checked before export. Separators identify each original file.

AUDIT REQUEST (optional prompt for Gemini):
Analyze CPU/GPU overhead and memory usage for Steam Deck LCD/OLED. Propose concrete optimizations with file/function references, expected impact, risks and regression tests. Preserve frame generation quality, pacing, TDP Governor behavior, the four modes, SDR/HDR, original Dash and FPS/TDP HUD. Do not remove functionality or reduce algorithm quality. Distinguish proven redundant work from hypotheses requiring real hardware measurements. Prioritize measurable improvements. Do not assume experimental shaders are part of this release.

"""
with out.open("wb") as f:
    f.write(head.encode())
    for name,(root,commit,repo) in roots.items():
        assert subprocess.check_output(["git","-C",str(root),"rev-parse","HEAD"],text=True).strip()==commit
        entries=manifest[name]
        f.write(("\n"+"="*80+"\n"+repo+" | "+commit+"\n"+"="*80+"\n").encode())
        for path,size,sha in entries:
            raw=(root/path).read_bytes()
            assert len(raw)==size, path
            assert hashlib.sha1(f"blob {len(raw)}\0".encode()+raw).hexdigest()==sha,path
            raw.decode("utf-8")
            f.write(("\n"+"-"*80+"\nFILE: "+repo+"/"+path+"\nGIT BLOB: "+sha+" | BYTES: "+str(size)+"\n"+"-"*80+"\n").encode())
            f.write(raw)
            f.write(b"\n")
    f.write(b"\nEND OF EXPORT\n")
print(out.stat().st_size,"bytes;",sum(len(v) for v in manifest.values()),"verified files")
