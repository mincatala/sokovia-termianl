
import pandas as pd,numpy as np,io,glob,os
T=['QQQ','SPY','IWM']
F={'QQQ':'QQQ_ohlcv_1min_2011-03-23_2026-01-20.csv','SPY':'SPY_ohlcv_1min_2010-01-04_2026-01-20.csv','IWM':'IWM_ohlcv_1min_2010-01-04_2026-01-20.csv'}
base=os.path.expanduser('~/mnt/data 67/')
parts={}
for t,f in F.items():
  x=pd.read_csv(base+f,parse_dates=['timestamp'])
  ts=x.timestamp.dt.tz_localize('UTC').dt.tz_convert('America/New_York')
  mins=ts.dt.hour*60+ts.dt.minute-570
  x=x[(mins>=0)&(mins<390)].copy();x['d']=ts[x.index].dt.tz_localize(None).dt.normalize();x['h']=(mins[x.index]//60)+9
  g=x.groupby(['d','h'])
  b=pd.DataFrame({'open':g.open.first(),'high':g.high.max(),'low':g.low.min(),'close':g.close.last(),'volume':g.volume.sum(),'n':g.size()})
  full=b.n.groupby(level=0).agg(['size','sum'])
  b=b.drop(columns='n').unstack('h')
  parts[t]=b[(full['size']==7)&(full['sum']>=370)]
  print(t,len(parts[t]))
common=parts['QQQ'].index.intersection(parts['SPY'].index).intersection(parts['IWM'].index)
D=pd.concat({t:parts[t].loc[common] for t in T},axis=1)
D.columns=pd.MultiIndex.from_tuples([(a,b,int(c)) for a,b,c in D.columns])
ix=D.index;print(ix.min(),ix.max(),len(ix))
R={};B={}
for t in T:
  a=D[t];o=a.open[9];c=a.close;v=a.volume;prev=c[15].shift()
  tp=(a.high+a.low+c)/3;vw=(tp*v).cumsum(axis=1)/v.cumsum(axis=1)
  last=0;gross=0;turn=0
  for h in range(9,15):
   ret=c[h]/o-1;sig=ret.abs().rolling(14).mean().shift()
   up=np.maximum(o,prev)*(1+sig);lo=np.minimum(o,prev)*(1-sig)
   side=(c[h]>np.maximum(up,vw[h])).astype(int)-(c[h]<np.minimum(lo,vw[h])).astype(int)
   side=side.where(v.loc[:,:h].min(axis=1)>0,0)
   entry=a.open[h+1];end=a.open[h+2] if h<14 else c[15]
   gross+=side*(end/entry-1);turn+=abs(side-last);last=side
  R[t+' Noise1h']=gross*1e4;B[t+' Noise1h']=(turn+abs(last))/2
  for h in (9,11,13):
   ret=c[h]/o-1
   peers=[D[p].close[h]/D[p].open[9]-1 for p in T if p!=t]
   agree=(np.sign(peers[0])==np.sign(peers[1]))
   peak=a.high.loc[:,:h].max(axis=1);floor=a.low.loc[:,:h].min(axis=1)
   eff=ret.abs()*o/(peak-floor)
   vol=v.loc[:,:h].sum(axis=1).where(v.loc[:,:h].min(axis=1)>0)
   gap=o/prev-1
   rules={'unanimidad':agree&(ret*peers[0]>0),'aislado':agree&(ret*peers[0]<0),'eficiente':eff>=.7,'zigzag':eff<.3,'volumen':vol>vol.dropna().rolling(20).median().reindex(ix).ffill().shift()*1.25,'gap_fallido':(gap*ret<0)&(ret.abs()>gap.abs()),'gap_continua':gap*ret>0,'retroceso':(ret*(c[h]-vw[h])<0)&(v.loc[:,:h].min(axis=1)>0)}
   fwd=c[15]/a.open[h+1]-1
   for name,mask in rules.items():
    raw=np.sign(ret)*mask
    R[f'{t} {h+1}:30 {name}']=raw*fwd*1e4;B[f'{t} {h+1}:30 {name}']=raw.abs()
R=pd.DataFrame(R);B=pd.DataFrame(B)
R.to_pickle(os.path.expanduser('~/orb/intra_R.pkl'));B.to_pickle(os.path.expanduser('~/orb/intra_B.pkl'))
Y=pd.read_csv(io.StringIO(""",is_sh,is_pb,oos_sh,oos_pb
QQQ 10:30 retroceso seguir,2.205110451681324,30.54054415347748,1.8966640561940824,21.094592335463823
QQQ 12:30 volumen seguir,1.8713899393041815,43.72741204288335,1.4471719546771356,14.649160930081996
SPY 12:30 retroceso seguir,1.836553718752012,16.087168841231996,0.5118470016698292,2.6922082310206976
QQQ 14:30 retroceso seguir,1.811160851755328,11.084945540461188,-0.8434621533737713,-4.812966157048081
QQQ 14:30 zigzag seguir,1.7623303269737949,8.208898754314122,-0.1222566628646581,-0.6015764218987077
SPY 12:30 volumen seguir,1.678728117936403,29.4899094685912,0.6434544898239437,4.723487480256546
SPY 12:30 gap_fallido seguir,1.6187477423254866,23.374049780521545,-1.1434693324797496,-5.547822376938893
QQQ 14:30 volumen seguir,1.354460389315737,10.384089807295569,0.3063715914476203,1.9543770489323489
QQQ 10:30 gap_fallido seguir,1.353197284514709,27.94509945767501,-0.3140261708658692,-3.561850349353349
IWM 10:30 retroceso seguir,1.2907172994010063,41.93582944793975,-0.0703749093957298,-0.8854111046165604
SPY 14:30 retroceso seguir,1.2182061129663797,7.6612507850319,-0.9193733321751768,-3.223383681087616
QQQ 12:30 gap_fallido seguir,1.189158607856479,20.24280022555938,-0.4295307628796541,-3.3237669710737
SPY 14:30 volumen seguir,1.1673046896702144,6.879026949208663,0.502367092316714,2.122328893416619
QQQ 10:30 gap_continua invertir,1.1271122779465528,10.139266074578456,-1.2367352813698926,-9.895967429667998
SPY 10:30 gap_continua invertir,1.0537871811414654,8.360843218350341,-0.6071131999769208,-3.55575093998046
SPY 14:30 gap_fallido seguir,1.0037827361315248,3.7062548669566966,-0.7188574870700563,-2.453480377409398
IWM 12:30 gap_fallido seguir,0.9889804873682478,7.392134264156813,-1.0920008403566694,-6.881191711172046
SPY 10:30 gap_fallido seguir,0.9823756132380556,18.100953915436545,-0.224419376317348,-1.7271224846466493
IWM 14:30 retroceso seguir,0.9510544473262712,5.403332884769367,-0.6278817619976876,-2.080197974453855
SPY 10:30 zigzag invertir,0.9416839162622408,9.882175455111494,0.6344467375366177,3.2394532525808835
QQQ 12:30 unanimidad seguir,0.8493160719085582,6.424344796049911,0.3839920043028788,1.8144468472525224
QQQ 12:30 gap_continua invertir,0.808811120396371,4.058675687886599,-2.4857412818393585,-12.034540701429204
IWM 10:30 gap_continua invertir,0.7759402622050519,6.961186364726293,-0.3327281323534324,-2.476980814037695
QQQ 12:30 retroceso seguir,0.7704689292034363,5.533662454685489,0.5416924173126231,3.590131844566378
IWM 12:30 volumen seguir,0.760316404389248,13.170252849466664,0.272946376590183,2.564900898648482
IWM 12:30 gap_continua invertir,0.7386794594373357,4.666472456030654,-0.2417925081692958,-1.212102430372187
QQQ 14:30 eficiente seguir,0.6954938544886149,3.928549257967936,0.0387378106479794,0.1776069001671437
SPY 12:30 unanimidad seguir,0.6449653653208407,4.137035764031222,0.1872416142622376,0.642236361951482
IWM 10:30 volumen seguir,0.6443625352584702,13.862657401226487,-0.7398204049227304,-8.898819361310075
QQQ 14:30 gap_fallido seguir,0.6188484473987137,3.2922816944655096,-0.4585838783444458,-2.05953342063406
IWM 10:30 gap_fallido seguir,0.6182137819199153,6.1664035187551605,-0.6835084955489084,-6.026802833193264
SPY 10:30 eficiente seguir,0.552162586631374,4.062771706146131,1.3499097311031254,12.02531186094057
QQQ Noise1h,0.5424630593872035,4.498336676429253,0.4356708369931478,2.195776025627284
QQQ 10:30 unanimidad seguir,0.533127443823089,5.134395813966429,0.2252286598238539,1.6768278263868794
IWM 12:30 aislado invertir,0.5212889248894816,4.892059896365396,0.9306259467411492,5.3969167379113605
SPY 10:30 unanimidad seguir,0.5172856086547092,4.130485561058893,0.2257077434744526,1.222721440074922
SPY 12:30 zigzag seguir,0.5143027504357182,3.3866326781632123,-0.0129526925936092,-0.0598335726925327
IWM 12:30 retroceso seguir,0.4578333418439232,10.114118220318344,-0.1526336868101229,-0.9819846714200025
SPY 10:30 volumen seguir,0.4124227468724996,7.750426512977599,-0.0568462960584824,-0.6257317386976777
IWM 14:30 aislado seguir,0.3704192427689521,1.741913182614553,0.2688780120911397,0.9338366551592494
IWM 12:30 unanimidad seguir,0.3626797112879774,2.6643381041092646,-0.5272873243398105,-2.3594197028411448
SPY 12:30 eficiente invertir,0.338097406655262,2.498662502943254,-1.0893042236424837,-5.458107053403061
IWM 14:30 unanimidad seguir,0.3329389791776783,0.9703516551787004,-0.4432667423253237,-1.2478747432385504
QQQ 14:30 unanimidad seguir,0.3245851544087542,1.0096494344609983,0.4926796856967083,1.5042385397654476
IWM 14:30 gap_fallido seguir,0.3185804591558664,1.486058749123812,-1.5330630835583623,-6.60126405246718
QQQ 12:30 eficiente invertir,0.3171586772813193,2.460896958063416,-0.8546346633284599,-8.078940664219521
QQQ 10:30 volumen seguir,0.3052299639426589,7.643499472519268,0.2457064510407352,4.11727118611056
SPY 14:30 unanimidad seguir,0.2849392894889858,0.7247224342641242,-0.1265708167137063,-0.2861565385095075
QQQ 10:30 eficiente seguir,0.2545133613233191,1.821741559650904,1.4286428645298102,13.245484948993331
QQQ 10:30 zigzag seguir,0.2483255853214796,2.6977378018545606,0.0186498223976089,0.1630289401591393
SPY 12:30 gap_continua invertir,0.2279963372703079,1.0573914913002838,-2.0854775701525194,-7.116056842454778
SPY 14:30 zigzag invertir,0.2135225916423447,0.9414660868327734,-0.0459094745443457,-0.1174364521474557
SPY Noise1h,0.07123054508729,0.3167256662145732,-1.117859339949408,-3.506794479578693
SPY 10:30 retroceso seguir,0.0648183549778258,0.9287823887278644,0.5150873017734956,3.1679158527240268
IWM 10:30 unanimidad seguir,0.0495871325911468,0.4638952983640855,-0.3233528322244124,-2.130060834626436
IWM 14:30 eficiente seguir,0.0456727077909052,0.2702984924101852,-0.7413494186227112,-3.112489832334931
IWM 12:30 zigzag seguir,0.0256267003102111,0.4478420833641966,-0.7213200671965787,-3.926321047421215
IWM 10:30 eficiente invertir,0.0143353089867852,0.1680433361598589,-0.600758216985216,-5.977255737999373
IWM 14:30 volumen seguir,0.0137366790629205,0.0871368924864807,0.4747157042616186,2.8650593759251524
IWM 12:30 eficiente seguir,-0.002601471320463,-0.0224946877533949,-0.8622489924667749,-6.248273122628232
SPY 14:30 gap_continua invertir,-0.0247718967365965,-0.0709235198507822,-0.8790285585286076,-1.9680901537364928
IWM 10:30 aislado seguir,-0.0258707087891457,-0.3274160493271909,-0.5629353643049241,-4.337793581547901
IWM Noise1h,-0.0600826131776943,-0.3202782884321232,-1.6807760930639906,-7.197619785594799
QQQ 12:30 zigzag invertir,-0.1279079733163876,-0.7987752613702681,-1.2479594233329678,-8.302002300490338
IWM 10:30 zigzag invertir,-0.1308079371719273,-1.6550020575204385,-1.2804239710112415,-8.365600867597005
IWM 14:30 zigzag invertir,-0.1711826221794917,-0.7307188256648092,-1.7409476989986337,-6.39552417756754
QQQ 14:30 gap_continua invertir,-0.1732034766174125,-0.4931883076158735,-1.4125791402877053,-4.376704529673361
SPY 14:30 eficiente seguir,-0.2841646097869129,-1.139383934705346,-0.0780338772841644,-0.2842064597492772
IWM 14:30 gap_continua invertir,-0.4650592740604864,-1.6506785807441084,-1.4365613400601691,-4.005802231570216
"""),index_col=0)
def stats(x,b):
  n=b.sum();y=x[b>0];eq=(1+x/1e4).cumprod()
  return dict(oper=n,pb=x.sum()/max(n,1),acierto=y.gt(0).mean()*100,PF=x.clip(lower=0).sum()/max(1e-9,-x.clip(upper=0).sum()),Sharpe=x.mean()/x.std()*np.sqrt(252),t=x.mean()/x.std()*np.sqrt(len(x)),DD=100*(eq/eq.cummax()-1).min())
per={'2011-2024':(ix.year<=2024),'2025':(ix.year==2025),'2011-2018':(ix.year<=2018),'2019-2024':(ix.year>=2019)&(ix.year<=2024)}
out=[]
for k in Y.index:
  if k.endswith('Noise1h'): base_k=k;sg=1
  else:
    base_k=' '.join(k.split()[:3]);sg=1 if k.split()[3]=='seguir' else -1
  x=R[base_k]*sg-2*B[base_k];b=B[base_k]
  row={'regla':k,'is_sh_yahoo':Y.loc[k,'is_sh'],'oos26_sh_yahoo':Y.loc[k,'oos_sh']}
  for p,m in per.items():
    s_=stats(x[m],b[m]);row.update({f'{p} {c}':v for c,v in s_.items()})
  out.append(row)
O=pd.DataFrame(out).set_index('regla');O.to_csv(os.path.expanduser('~/orb/intra_frozen.csv'))
pd.set_option('display.width',250)
print(O[['is_sh_yahoo','oos26_sh_yahoo','2025 Sharpe','2011-2024 oper','2011-2024 pb','2011-2024 acierto','2011-2024 PF','2011-2024 Sharpe','2011-2024 t','2011-2018 Sharpe','2019-2024 Sharpe']].head(8).round(2).to_string())
m=~O.index.str.contains('Noise')
print('Noise',O.loc[~m,['2011-2024 pb','2011-2024 Sharpe','2011-2024 t']].round(2).to_string())
O=O[m]
print('reglas',len(O),'2011-24 Sharpe>0',(O['2011-2024 Sharpe']>0).sum(),'mediana',round(O['2011-2024 Sharpe'].median(),2))
print('rank corr IS yahoo vs 2011-24',round(O.is_sh_yahoo.rank().corr(O['2011-2024 Sharpe'].rank()),3),'vs 2025 1min',round(O.is_sh_yahoo.rank().corr(O['2025 Sharpe'].rank()),3))
for q in [2,5,10,20]:
  tp=O.is_sh_yahoo.sort_values(ascending=False).index[:q];print('top',q,'2011-24 Sharpe medio',round(O.loc[tp,'2011-2024 Sharpe'].mean(),2))
