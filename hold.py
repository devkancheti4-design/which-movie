"""'Tum tum tum' is the same tune with the notes cut short.  A note lasts until the next one starts, so hold it."""
import numpy as np
HOLD=60            # hundredths of a second; a longer silence is a breath, not a note
def held(p):
    v=~np.isnan(p); e=np.diff(np.r_[0,v.astype(int),0]); a=np.where(e==1)[0]; b=np.where(e==-1)[0]; q=p.copy()
    for i in range(len(a)-1):
        if a[i+1]-b[i]<=HOLD: q[b[i]:a[i+1]]=np.median(p[a[i]:b[i]][-25:])      # the note as it stood at its end
    return q
