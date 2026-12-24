import numpy as np
rng=np.random.default_rng(1)
def sim(w,dmin,cost,n,reps=2000):
    # market price p ~ realistic PM spread of probs; Pau disagreement d in [dmin, dmin+0.15]
    res=[]
    for _ in range(reps):
        p=rng.uniform(0.15,0.85,n); d=rng.uniform(dmin,dmin+0.15,n)*rng.choice([-1,1],n)
        q=np.clip(p+d,0.01,0.99); pi=np.clip(p+w*(q-p),0.001,0.999)
        y=rng.random(n)<pi
        side=np.sign(q-p)
        pnl=np.where(side>0, y-p, p-y)-cost   # 1 contract, held to resolution
        t=pnl.mean()/(pnl.std(ddof=1)/np.sqrt(n))
        res.append((pnl.mean(),t>1.96))
    r=np.array(res); return r[:,0].mean(), r[:,1].mean()
print("w  dmin cost | EV/contract | power at n=25, 60, 130, 500, 1000")
for w in (0.1,0.2,0.3,0.5):
  for dmin,cost in ((0.10,0.02),(0.10,0.01)):
    row=[sim(w,dmin,cost,n)[1] for n in (25,60,130,500,1000)]
    ev=sim(w,dmin,cost,1000,200)[0]
    print(w,dmin,cost,'|',round(ev,4),'|',[round(x,2) for x in row])
