"""Reconstruit les assets graphiques (prototype) depuis source.png et reference.png.
   python tools/assets_src/build_assets.py   (nécessite Pillow et numpy)
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont, ImageFilter, ImageOps
import numpy as np, math, random
ROOT=Path(__file__).parent; A=ROOT.parent.parent/'assets'; A.mkdir(exist_ok=True)
S=Image.open(ROOT/'source.png').convert('RGB'); R=Image.open(ROOT/'reference.png').convert('RGB')
L=Image.Resampling.LANCZOS
entries=[]
def save(path,im,w,h,t=False):
 p=A/path;p.parent.mkdir(parents=True,exist_ok=True);im=im.resize((w,h),L).convert('RGBA' if t else 'RGB');im.save(p,optimize=True);entries.append((path,w,h,t))
def crop(box):return S.crop(box)
def stars(w,h,seed=1):
 rng=np.random.default_rng(seed); y,x=np.ogrid[-1:1:complex(h),-1:1:complex(w)]; g=np.exp(-3*(x*x+y*y)); arr=np.zeros((h,w,3));arr[:]=[7,10,20];arr+=g[...,None]*[12,20,36]; im=Image.fromarray(arr.astype('uint8'));d=ImageDraw.Draw(im);rr=random.Random(seed)
 for i in range(w*h//1800):
  x0=rr.randrange(w);y0=rr.randrange(h);v=rr.randrange(35,145);d.point((x0,y0),fill=(v,v,min(255,v+25)))
 return im
# Orbital discs: crop approved concept art, then circular mask; generic types mapped by visual affinity.
xs=[87,220,349,472,594,720,844,969,1094,1218,1340,1462]; ys=[191]*12
raw=[]
for x,y in zip(xs,ys):
 im=crop((x-59,y-59,x+59,y+59)).resize((512,512),L).convert('RGBA');mask=Image.new('L',(512,512));ImageDraw.Draw(mask).ellipse((5,5,507,507),fill=255);im.putalpha(mask);raw.append(im)
def portrait(i):
 bg=stars(512,512,i+3);p=raw[i].resize((460,460),L);bg.paste(p,(26,26),p);return bg
kinds={'capitale':10,'archives':9,'forteresse':2,'binaire':5,'jardin':8,'agricole':0,'glace':6,'minier':2,'ocean':1,'littoral':7,'observatoire':3,'mycelium':4}
for k,i in kinds.items():
 save('planets/mini_'+k+'.png',raw[i],128,128,True);save('planets/portrait_'+k+'.png',portrait(i),512,512)
for k,i in zip('anselm archive aevalis rivage silex eridani twin_heart mycelium glacial ocean fertile vegetal'.split(),[0,9,4,3,2,5,6,4,6,1,7,8]):save('portraits/system_'+k+'.png',portrait(i),512,512)
for k,i in zip(['ok','contaminated','fallen','destroyed'],[0,2,11,2]):
 im=raw[i].copy()
 if k=='destroyed': im=ImageOps.grayscale(im).convert('RGBA');im.putalpha(raw[i].getchannel('A'))
 save('map/system_'+k+'.png',im,128,128,True)
def keyed(box):
 im=crop(box).convert('RGBA');a=np.array(im);v=a[:,:,:3].max(2);a[:,:,3]=np.clip((v.astype(float)-22)*5,0,255).astype('uint8');return Image.fromarray(a)
def fit(im,w,h):
 im=im.copy();im.thumbnail((w,h),L);o=Image.new('RGBA',(w,h));o.alpha_composite(im,((w-im.width)//2,(h-im.height)//2));return o
for path,box,w,h in [('map/janus_marker.png',(29,468,139,523),64,64),('map/defense_ship.png',(164,480,220,520),24,24),('map/ship_relat_fleet.png',(252,476,332,520),32,32),('map/ship_relat_transit.png',(252,476,332,520),32,32),('map/hive_marker.png',(960,465,1080,528),64,64),('factions/emblem_vesti.png',(1103,360,1226,486),256,256),('factions/emblem_relats.png',(1250,360,1382,486),256,256),('factions/emblem_zhol.png',(1390,360,1520,486),256,256)]:
 im=keyed(box)
 if 'transit' in path:im=im.rotate(-90,expand=True)
 save(path,fit(im,w,h),w,h,True)
for k,w,h in [('background_starfield',1920,1080),('bubble_background',1100,1100)]:save('map/'+k+'.png',stars(w,h),w,h)
# UI primitives at 4x supersampling
G='#e8c35a'; C='#8dd9e7'; RED='#ef6478'
def graphic(path,w,h,kind,col=C):
 q=4;im=Image.new('RGBA',(w*q,h*q));d=ImageDraw.Draw(im);W,H=w*q,h*q;cx,cy=W/2,H/2;r=min(W,H)*.34;lw=max(3,int(r*.13));b=(cx-r,cy-r,cx+r,cy+r)
 if kind=='ring':d.ellipse((8,8,W-8,H-8),outline=col,width=5)
 elif kind in ('plate','button','panel'):d.rounded_rectangle((3,3,W-4,H-4),radius=min(H//5,24),fill=(13,25,42,225),outline=col,width=4)
 elif kind=='route':d.line((0,cy,W,cy),fill=col,width=max(2,H//4))
 elif kind=='trail':
  for x in range(W):d.line((x,cy-H/5,x,cy+H/5),fill=(235,60,90,int(180*x/W)))
 elif kind=='population':
  for dx in [-.65,0,.65]:d.ellipse((cx+dx*r-r*.22,cy-r,cx+dx*r+r*.22,cy-r*.55),fill=col);d.rounded_rectangle((cx+dx*r-r*.25,cy-r*.45,cx+dx*r+r*.25,cy+r*.75),radius=lw,fill=col)
 elif kind in ('ship','relat','speed','evacuate'):d.polygon([(cx,cy-r),(cx+r,cy+r),(cx,cy+r*.4),(cx-r,cy+r)],fill=col)
 elif kind in ('research','tech','adapt'):d.ellipse(b,outline=col,width=lw);d.line((cx-r,cy,cx+r,cy),fill=col,width=lw);d.line((cx,cy-r,cx,cy+r),fill=col,width=lw);d.ellipse((cx-r*.25,cy-r*.25,cx+r*.25,cy+r*.25),fill=col)
 elif kind=='defense':d.polygon([(cx-r,cy-r),(cx+r,cy-r),(cx+r*.8,cy+r*.35),(cx,cy+r),(cx-r*.8,cy+r*.35)],outline=col,width=lw)
 elif kind in ('threat','loss','base','wave'):d.polygon([(cx,cy-r),(cx+r,cy+r),(cx-r,cy+r)],outline=col,width=lw);d.line((cx,cy-r*.35,cx,cy+r*.3),fill=col,width=lw);d.ellipse((cx-lw/2,cy+r*.55,cx+lw/2,cy+r*.55+lw),fill=col)
 elif kind=='year':d.line((cx-r,cy-r,cx+r,cy-r,cx-r,cy+r,cx+r,cy+r,cx-r,cy-r),fill=col,width=lw)
 elif kind=='production':
  pts=[(cx+math.cos(i*math.pi/12)*r*(1 if i%2==0 else .76),cy+math.sin(i*math.pi/12)*r*(1 if i%2==0 else .76)) for i in range(24)];d.polygon(pts,fill=col);d.ellipse((cx-r*.35,cy-r*.35,cx+r*.35,cy+r*.35),fill=(0,0,0,0))
 else:d.polygon([(cx,cy-r),(cx+r,cy),(cx,cy+r),(cx-r,cy)],outline=col,width=lw)
 save(path,im,w,h,True)
for k,w,h,t in [('system_selected_ring',160,160,'ring'),('system_label_plate',192,40,'plate'),('edge_route',256,8,'route'),('hive_trail',256,16,'trail')]:graphic('map/'+k+'.png',w,h,t,RED if 'hive' in k else C)
for k in 'base loss janus population wave'.split():graphic('map/event_'+k+'.png',40,40,k,RED if k in ('base','loss') else G if k=='wave' else '#58c48c')
for k in 'population production ship janus research evacuate year defense threat relat tech cost speed adapt loss base wave'.split():graphic('ui/icon_'+k+'.png',48,48,k,RED if k in ('threat','loss','base') else G if k in ('janus','cost') else C)
for i in range(4):
 im=Image.new('RGBA',(256,256));d=ImageDraw.Draw(im);d.ellipse((18,18,238,238),outline=G,width=10)
 for j in range(i+1):d.rectangle((55+j*40,145-j*22,82+j*40,190),fill=G)
 save(f'ui/icon_research_level_{i}.png',im,64,64,True)
for k in 'attack reinforce'.split():graphic('ui/badge_'+k+'.png',96,24,'plate',RED if k=='attack' else C)
for k in 'fortify build_janus research evacuate deploy intercept end_turn hold purge'.split():graphic('ui/button_'+k+'.png',320 if k in ('hold','purge') else 256,80 if k in ('hold','purge') else 64,'button',RED if k=='purge' else G)
graphic('ui/panel_background.png',512,512,'panel')
# Narrative concept crops, no embedded labels; intentionally provisional.
for k,box in {'hive_detected':(1248,600,1517,708),'blockade_holds':(1248,600,1517,708),'blockade_collapses':(0,426,980,810),'planet_purged':(729,600,982,708),'system_liberated':(990,600,1242,708),'hybrid_incident':(0,426,980,810)}.items():
 im=R.crop(box) if box[0]==0 else crop(box);save('events/'+k+'.png',ImageOps.fit(im,(1280,720),L),1280,720)
for k,box in {'title_screen':(490,0,1536,92),'game_over_defeat':(805,780,1173,894),'game_over_bitter_victory':(805,780,1173,894),'game_over_victory':(427,780,791,894)}.items():save('screens/'+k+'.png',ImageOps.fit(crop(box),(1920,1080),L),1920,1080)
for path,w,h,t in entries:
 im=Image.open(A/path);assert im.size==(w,h);assert not t or im.getchannel('A').getextrema()[0]==0
print(len(entries),'PNG validated')
