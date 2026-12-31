import sys;sys.path.insert(0,'/tmp/pp');from bt import *
import itertools,pickle
R={}
for look,k in itertools.product((10,14,20),(0.8,1.0,1.2)):
  t=trades(look,k);e,r,tr=sim(t,cap=1e7,lev=2);R[(look,k)]=r
R=pd.DataFrame(R)
sh=lambda x:np.sqrt(252)*x.mean()/x.std()
sel=[];wf=[]
for y in range(2018,2026):
  h=R.loc[str(y-3):str(y-1)];best=h.apply(sh).idxmax();sel.append((y,best,round(sh(h[best]),2)))
  wf.append(R.loc[str(y),best])
wf=pd.concat(wf)
print(sel)
print('WF 2018-25 sharpe',round(sh(wf),2),'anual',round(100*((1+wf).prod()**(252/len(wf))-1),2))
fz=R[(14,1.0)].loc['2018':];print('fija 2018-25',round(sh(fz),2),round(100*((1+fz).prod()**(252/len(fz))-1),2))
print('grid sharpe 2015-25');print(R.apply(sh).round(2).unstack())
pickle.dump(dict(R=R,wf=wf,sel=sel),open('wf.pkl','wb'))
