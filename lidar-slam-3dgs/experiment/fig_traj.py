import sys; sys.path.insert(0,'/home/user/work/exp')
import numpy as np, matplotlib; matplotlib.use('Agg')
import matplotlib.pyplot as plt
from matplotlib import font_manager as fm
fm.fontManager.addfont('/usr/share/fonts/truetype/wqy/wqy-zenhei.ttc')
plt.rcParams['font.family']='WenQuanYi Zen Hei'; plt.rcParams['axes.unicode_minus']=False
from common import FRAMES, umeyama
from eval_poses import load
gt=load('gt'); F=list(FRAMES)
G=np.array([gt[f][:3,3] for f in F])
dist=np.r_[0,np.cumsum(np.linalg.norm(np.diff(G,axis=0),axis=1))]
arms=[('lidar','LiDAR + IMU（lidar_slam）','#257de0'),('vislam','ステレオ + IMU（VI-SLAM）','#00b894'),
      ('sfm_o20','カメラだけ SfM（マッチ範囲 20 枚）','#f47230'),('sfm','カメラだけ SfM（マッチ範囲 10 枚）','#ec4647')]
fig,(a1,a2)=plt.subplots(1,2,figsize=(13,5.2),gridspec_kw=dict(width_ratios=[1.1,1]))
for ax in (a1,a2):
  for s in ('top','right'): ax.spines[s].set_visible(False)
  ax.tick_params(colors='#666'); ax.grid(color='#eee')
a1.plot(G[:,0],G[:,1],color='#191919',lw=3,label='真値（GPS/INS）')
for k,lab,c in arms:
  e=load(k); P=np.array([e[f][:3,3] for f in F])
  s,R,t=umeyama(P,G,True); Q=s*P@R.T+t
  a1.plot(Q[:,0],Q[:,1],color=c,lw=2,label=lab)
  if k.startswith('sfm'):
    sc=[];d=[]
    for i in range(0,len(F)-12,3):
      s2,_,_=umeyama(P[i:i+12],G[i:i+12],True); sc.append(s2); d.append(dist[i+6])
    a2.plot(d,np.array(sc),color=c,lw=2,marker='o',ms=4,label=lab)
a1.set_aspect('equal'); a1.set_xlabel('x [m]'); a1.set_ylabel('y [m]')
a1.set_title('各手法の軌跡を最良のスケール・回転で真値に重ねた',fontsize=12)
a1.legend(fontsize=10,frameon=False,loc='best')
a2.axvspan(dist[60],dist[72],color='#f2a600',alpha=.18)
a2.text((dist[60]+dist[72])/2,a2.get_ylim()[1] if False else 0,'',)
a2.set_xlabel('走行距離 [m]'); a2.set_ylabel('局所スケール（m / SfM 単位）')
a2.set_title('SfM の局所スケール（12 枚ごとに推定）',fontsize=12)
a2.legend(fontsize=10,frameon=False,loc='lower right')
yl=a2.get_ylim(); a2.text(dist[72]+3,yl[0]+0.93*(yl[1]-yl[0]),'90° 右折',ha='left',color='#666',fontsize=11)
plt.tight_layout(); plt.savefig(sys.argv[1],dpi=110)
