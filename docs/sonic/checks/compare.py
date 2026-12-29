from replay102 import frames
import numpy as np, cv2 as cv, sys, csv
from collections import Counter
cv.setNumThreads(1)
k=sys.argv[1]
src=frames('visual/'+k.split('-')[0]+'.raw')
def y(rgb):return cv.cvtColor(rgb,cv.COLOR_RGBA2GRAY)
with open(k+'.csv','w') as f:
 w=csv.writer(f)
 w.writerow(['version','tick','input','mode','offset','fraction','luma_mae'])
 for d,name in [('old','1.0.2'),('new','2.0.0')]:
  data=frames(d+'/'+k+'.raw')
  trace=[s.split() for s in open(d+'/'+k+'.log') if s.startswith('T ')]
  assert len(data)==len(trace)
  errors=[]
  for t,row in enumerate(trace):
   if t<6:continue
   _,tick,id,mode,lag,fract,*_=row
   assert int(tick)==t
   err=cv.absdiff(y(data[t]),y(src[t-int(lag)])).mean()
   errors.append(err)
   w.writerow([name,t,id,mode,lag,fract,round(err,5)])
  print(k,name,len(errors),round(float(np.mean(errors)),3),Counter(r[3] for r in trace[6:]),flush=True)
