"""Feed exactly two real frames with stdin left open. Both phases must
arrive before the future is supplied, even if the game stops producing."""
import os
import select
import subprocess as sp
import sys
import time
from pathlib import Path

replay, shaders = [str(Path(x).resolve()) for x in sys.argv[1:]]
size=1280*800*4

def receive(fd):
    end=time.monotonic()+60
    buf=bytearray()
    while len(buf)<size:
        if not select.select([fd],[],[],max(0,end-time.monotonic()))[0]:
            raise TimeoutError("prediction blocked on the missing future")
        chunk=os.read(fd,size-len(buf))
        if not chunk:raise RuntimeError("no prediction")
        buf.extend(chunk)
    return bytes(buf)

for name in ('fast_pan','static','scene_cut'):
    raw=sp.check_output([replay,'render',name],timeout=180)
    for m in (2,3):
        a,b=raw[:size],raw[m*size:(m+1)*size]
        if name=='scene_cut':b=raw[-size:]
        proc=sp.Popen([replay,shaders,'predict',str(m)],stdin=sp.PIPE,stdout=sp.PIPE)
        try:
            proc.stdin.write(a+b)
            proc.stdin.flush()
            frames=[receive(proc.stdout.fileno()) for _ in range(m-1)]
            if name=='fast_pan':
                assert len(set([a,b]+frames))==m+1
                for j,frame in enumerate(frames,1):
                    target=raw[(m+j)*size:(m+j+1)*size:256]
                    def cost(x):return sum(abs(p-q) for p,q in zip(target,x[::256]))
                    assert cost(frame)<cost(b), (name,m,j)
            else:
                assert all(frame==b for frame in frames), (name,m)
            proc.stdin.close()
            assert proc.wait(timeout=20)==0
        finally:
            if proc.poll() is None:proc.kill()
            proc.wait()
        print("PASS",name,m,"before EOF")
