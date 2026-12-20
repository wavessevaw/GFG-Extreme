"""Print paired statistics for the two published per-slot CSVs with Python 3."""
import csv
from pathlib import Path
from statistics import fmean

base=Path(__file__).parent

def read(path):
    with (base/path).open(encoding="utf-8") as file:
        return list(csv.DictReader(file))

def mean(group,key):
    return fmean(float(r[key]) for r in group)

frames=read('visual.csv')
for cap in ('30','45'):
    for scene in ('cloak','cross','freedoom'):
        ref=None
        for model in (['p5','eclipse','fix1'] if cap=='45' else ['p5','eclipse']):
            r=[x for x in frames if x['cap']==cap and x['build']==model and x['scene'].startswith(scene)]
            keys=[(x['scene'],x['fps'],x['tick']) for x in r]
            if ref is None:
                ref=keys
            assert keys and keys==ref and len(keys)==len(set(keys))
            keys=('delay','mae','bad32','temporal','grid','ghost','missing')
            print(cap,scene,model,'n',len(r),'repeats',sum(int(x['repeat']) for x in r),
                  {k:round(mean(r,k),5) for k in keys if r[0][k]})

inputs=read('input.csv')
for kind,ctrl,rates in [('linear','active',[20,22.5,25]),('inertia','active',[20,22.5,25]),
                        ('linear','active',[45]),('linear','unrelated',[22.5])]:
    group=[x for x in inputs if x['suite']==kind and x['control']==ctrl and float(x['fps']) in rates]
    n=sum(int(x['changed']) for x in group)
    assert ctrl=='active' or n==0
    assert group and all(r['dot_error']=='0' for r in group)
    print(kind,ctrl,rates,len(group),'changed',n)
    for k in ('mae','temporal'):
        off,on=mean(group,k+'_off'),mean(group,k+'_on')
        print(k,round(off,6),round(on,6),'reduction %',round((1-on/off)*100,3))
