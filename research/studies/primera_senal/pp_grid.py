import sys;sys.path.insert(0,'/tmp/res')
import warnings;warnings.filterwarnings('ignore')
from ps_sig import *
import itertools
prevs=pd.read_pickle('/tmp/ps2/prevs.pkl');CB=1.8e-4
S={}
for look,wick,k,ce,ex in itertools.product([10,15,20,30,40],[0.3,0.4,0.5],[0.8,1.0,1.2],[660,780,900],[929,959]):
  one,side,en,ex_=build('MNQ',1,0,prevs['MNQ'],look=look,wick=wick,k=k,chk_end=ce,exitm=ex,minobs=min(15,look));m=side!=0
  S[(look,wick,k,ce,ex)]=pd.Series(np.where(m,side*(ex_/en-1)-CB,0),index=cal)
M=pd.DataFrame(S);M.to_pickle('/tmp/ps2/gridM.pkl');print(M.shape)
