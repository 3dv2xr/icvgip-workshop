"""Render a 48-second conceptual XR explainer. Pillow + FFmpeg; no external footage."""
from PIL import Image, ImageDraw, ImageFont
import math, subprocess, pathlib, sys
W,H,FPS,DURATION=1920,1080,24,48
BG=(12,14,18);WHITE=(247,247,244);MUTED=(175,181,192);AMBER=(244,185,66);LAV=(176,165,225);SILVER=(144,153,167)
REG='/usr/share/fonts/truetype/msttcorefonts/Arial.ttf';BOLD='/usr/share/fonts/truetype/msttcorefonts/Arial_Bold.ttf'
fonts={(s,b):ImageFont.truetype(BOLD if b else REG,s) for s in [19,22,24,26,28,30,32,34,40,46,52,58] for b in [False,True]}
def font(s,b=False):return fonts[s,b]
def clamp(v):return max(0,min(1,v))
def ease(v):v=clamp(v);return v*v*(3-2*v)
def mix(a,b,t):return tuple(round(x+(y-x)*t) for x,y in zip(a,b))
def label(d,xy,t,s=28,c=WHITE,b=False,anchor=None):d.text(xy,t,font=font(s,b),fill=c,anchor=anchor)
def wrapped(d,txt,x,y,w,s=32,col=WHITE,b=False):
 words=txt.split();lines=[];line=''
 for word in words:
  test=(line+' '+word).strip()
  if d.textlength(test,font=font(s,b))>w and line:lines.append(line);line=word
  else:line=test
 if line:lines.append(line)
 for i,line in enumerate(lines):label(d,(x,y+i*(s+11)),line,s,col,b)
 return len(lines)*(s+11)
class Scene:
 def __init__(self,im,t,origin=(800,660),scale=215):self.im=im;self.d=ImageDraw.Draw(im);self.t=t;self.ox,self.oy=origin;self.scale=scale;self.yaw=.63+.07*math.sin(t*.16);self.items=[]
 def cam(self,p):
  x,y,z=p;c,s=math.cos(self.yaw),math.sin(self.yaw);xx=c*x-s*y;yy=s*x+c*y;return xx,yy*.40-z*.916,-yy*.916-z*.40
 def project(self,p):x,y,z=self.cam(p);return self.ox+x*self.scale,self.oy+y*self.scale
 def line(self,a,b,col,width=2):self.d.line([self.project(a),self.project(b)],fill=col,width=width)
 def box(self,c,size,color,wire=False):
  x,y,z=c;sx,sy,sz=[v/2 for v in size];pts=[(x+a*sx,y+b*sy,z+cc*sz) for a,b,cc in [(-1,-1,-1),(1,-1,-1),(1,1,-1),(-1,1,-1),(-1,-1,1),(1,-1,1),(1,1,1),(-1,1,1)]]
  faces=[(0,1,2,3),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)]
  for i,f in enumerate(faces):
   face=[pts[k] for k in f];depth=sum(self.cam(p)[2] for p in face)/4;fill=mix(color,(0,0,0),[.5,0,.28,.12,.35,.2][i]);self.items.append((depth,'poly',face,None if wire else fill,color if wire else mix(color,WHITE,.14)))
 def sphere(self,p,r,col):self.items.append((self.cam(p)[2]+.02,'sphere',p,r,col))
 def rod(self,a,b,r,col):
  # Faceted cylinders with true 3D endpoints.
  v=tuple(b[i]-a[i] for i in range(3));norm=math.sqrt(sum(q*q for q in v));v=tuple(q/norm for q in v);ref=(0,0,1) if abs(v[2])<.9 else (1,0,0);u=(v[1]*ref[2]-v[2]*ref[1],v[2]*ref[0]-v[0]*ref[2],v[0]*ref[1]-v[1]*ref[0]);nn=math.sqrt(sum(q*q for q in u));u=tuple(q/nn for q in u);vv=(v[1]*u[2]-v[2]*u[1],v[2]*u[0]-v[0]*u[2],v[0]*u[1]-v[1]*u[0]);rings=[]
  for center in [a,b]:rings.append([tuple(center[k]+r*(math.cos(j*math.pi/4)*u[k]+math.sin(j*math.pi/4)*vv[k]) for k in range(3)) for j in range(8)])
  for j in range(8):
   face=[rings[0][j],rings[0][(j+1)%8],rings[1][(j+1)%8],rings[1][j]];self.items.append((sum(self.cam(p)[2] for p in face)/4,'poly',face,mix(col,(0,0,0),.08+.055*j),mix(col,WHITE,.12)))
 def draw(self):
  for _,kind,p,a,b in sorted(self.items,key=lambda x:x[0],reverse=True):
   if kind=='poly':
    ps=[self.project(q) for q in p]
    if a:self.d.polygon(ps,fill=a)
    if b:self.d.line(ps+[ps[0]],fill=b,width=2)
   else:
    x,y=self.project(p);rr=a*self.scale;self.d.ellipse((x-rr,y-rr,x+rr,y+rr),fill=b);self.d.arc((x-rr,y-rr,x+rr,y+rr),195,300,fill=mix(b,WHITE,.4),width=3)
 def floor(self):
  for i in range(-5,6):self.line((i,-3,0),(i,3,0),(37,40,47));self.line((-5,i*.6,0),(5,i*.6,0),(37,40,47))
 def text3(self,p,txt,c=AMBER):label(self.d,self.project(p),txt,22,c,True,anchor='mm')
def avatar(sc,x,y,t,col= LAV):
 # Stylised volumetric person with gesturing forearm.
 wave=.17*math.sin(t*1.6+x);sc.box((x,y,.92),(.42,.28,.68),mix(col,BG,.4));sc.sphere((x,y,1.46),.17,col)
 sc.rod((x-.22,y,1.18),(x-.39,y-.12,.86),.065,col);sc.rod((x+.22,y,1.18),(x+.48,y-.10,1.04+wave),.065,col);sc.sphere((x+.48,y-.10,1.04+wave),.065,col)
 for side in [-1,1]:sc.rod((x+side*.12,y,.58),(x+side*.13,y-.12,.1),.075,mix(col,BG,.35))
 # Three halo-like layers indicate a transmitted volumetric presence.
 for z in [.15,.62,1.1]:
  for j in range(4):sc.sphere((x+(.29 if j%2 else -.29),y+(.12 if j<2 else -.12),z+.015*math.sin(t*3+j)),.012,AMBER)
def frame_base(t,title,kicker):
 im=Image.new('RGB',(W,H),BG);d=ImageDraw.Draw(im)
 d.rectangle((80,65,84,133),fill=AMBER);label(d,(110,64),kicker,22,AMBER,True);label(d,(110,107),title,46,WHITE,True)
 label(d,(80,1036),'3DV2XR  /  ICVGIP 2026',19,MUTED);label(d,(1840,1036),'CONCEPT ANIMATION',19,MUTED,anchor='ra');d.rectangle((80,1010,1840,1013),fill=(45,49,58));d.rectangle((80,1010,80+1760*t/DURATION,1013),fill=AMBER)
 return im,d
def narration(t):
 for end,text in [(5,'Imagine attending a meeting remotely…'),(10,'Not through a conventional video call, but by being virtually present'),(15,'in the same three-dimensional space as your colleagues.'),(20,'We need to capture, reconstruct and render a continuously changing environment'),(24,'with very low latency, so the shared space stays in sync.'),(29,'Now imagine interacting with a digital twin of a physical machine.'),(34,'Recovering its appearance alone is not sufficient.'),(39,'We also need to understand its geometry and movable components…'),(45,'and the physical constraints that determine how it can move.'),(49,'From seeing a machine to understanding and interacting with it.')]:
  if t<end:return text

def caption(im,t):
 d=ImageDraw.Draw(im);d.rounded_rectangle((80,878,1840,978),radius=18,fill=(25,29,36));wrapped(d,narration(t),115,900,1690,32)

def meeting_scene(t):
 im,d=frame_base(t,'Beyond the video call','01  /  REMOTE PRESENCE');sc=Scene(im,t,origin=(770,684),scale=213);sc.floor()
 # Room boundary; constantly moving participants remain spatially anchored.
 for a,b in [((-2.3,1.7,0),(2.3,1.7,0)),((-2.3,1.7,0),(-2.3,1.7,2.25)),((2.3,1.7,0),(2.3,1.7,2.25)),((-2.3,1.7,2.25),(2.3,1.7,2.25))]:sc.line(a,b,(57,60,70))
 sc.box((0,0,.73),(2.2,1.2,.13),(104,111,125));sc.box((0,0,.35),(.24,.35,.65),(73,80,94));sc.box((0,0,.86),(.8,.45,.08),mix(AMBER,BG,.45))
 avatar(sc,-1.5,.45,t,LAV);avatar(sc,.95,.95,t+.8,SILVER);avatar(sc,.4,-1.16,t+1.7,AMBER)
 if t>=14:
  # Animated sensing sweep and sparse point samples, followed by live geometry.
  zz=.12+1.9*((t*.35)%1)
  sc.line((-2.1,1.65,zz),(2.1,1.65,zz),AMBER,3)
  for i in range(45):
   x=-2+(i%9)*.5;y=.5+(i//9)*.24;z=.15+((i*13)%17)*.10;sc.sphere((x,y,z),.012,mix(AMBER,BG,.22))
 sc.draw();sc.text3((-1.5,.45,1.85),'REMOTE COLLEAGUE',LAV);sc.text3((.4,-1.16,1.9),'YOU',AMBER)
 # Information rail.
 d=ImageDraw.Draw(im);d.rounded_rectangle((1370,238,1840,790),radius=22,fill=(24,28,35));label(d,(1400,270),'A shared 3D space',28,WHITE,True)
 steps=[('Capture','Observe motion and scene changes'),('Reconstruct','Update people and geometry'),('Render','Deliver the next shared view')]
 for i,(a,b) in enumerate(steps):
  active=t>=14 and int((t-14)*1.1)%3==i;c=AMBER if active else MUTED
  d.ellipse((1404,344+i*116,1416,356+i*116),fill=c);label(d,(1434,334+i*116),a,28,c,True);wrapped(d,b,1434,376+i*116,350,22,MUTED)
 label(d,(1400,730),'LOW LATENCY MATTERS',22,AMBER,True)
 if t<8:
  flat=Image.new('RGB',(W,H),BG);dd=ImageDraw.Draw(flat);label(dd,(110,64),'01  /  REMOTE PRESENCE',22,AMBER,True);label(dd,(110,107),'Beyond the video call',46,WHITE,True)
  for i in range(3):
   x=170+i*535;dd.rounded_rectangle((x,290,x+485,700),radius=24,fill=(31,35,44),outline=(69,73,84),width=2);cc=[LAV,SILVER,AMBER][i];dd.ellipse((x+173,370,x+313,510),fill=cc);dd.rounded_rectangle((x+110,530,x+375,700),radius=60,fill=mix(cc,BG,.35));label(dd,(x+242,754),['Colleague','Colleague','You'][i],28,WHITE,anchor='mm')
  if t<4:im=flat
  else:im=Image.blend(flat,im,ease((t-4)/4))
 return im

def machine_scene(t):
 local=t-24;im,d=frame_base(t,'More than appearance','02  /  INTERACTIVE DIGITAL TWINS');sc=Scene(im,t,origin=(740,742),scale=220);sc.floor()
 sc.box((0,0,.16),(1.35,1.15,.32),(89,97,111));sc.rod((0,0,.30),(0,0,.75),.22,SILVER)
 moving=ease((local-10)/4);ang=.58+.28*math.sin(local*.75)*moving;elbow=(.9*math.cos(ang),0,.75+1.22*math.sin(ang));tip=(elbow[0]+.95*math.cos(1.4+moving*.45*math.sin(local*.6)),0,elbow[2]+.95*math.sin(1.4+moving*.45*math.sin(local*.6)))
 sc.rod((0,0,.75),elbow,.15,SILVER);sc.rod(elbow,tip,.13,SILVER);sc.rod(tip,(tip[0]+.30,0,tip[2]-.14),.09,AMBER);end=(tip[0]+.30,0,tip[2]-.14)
 for sign in [-1,1]:sc.rod(end,(end[0]+.2,sign*.13,end[2]-.12),.035,SILVER)
 sc.box((1.55,-.1,.27),(.5,.5,.54),mix(LAV,BG,.25))
 if local>7:
  # Transparent geometry wireframe, joint centers and kinematic chain.
  sc.box((0,0,.16),(1.42,1.22,.36),AMBER,True)
  for p in [(0,0,.75),elbow,tip]:sc.sphere(p,.18,mix(AMBER,BG,.1))
 if local>15:
  for j in range(40):
   a=-.2+j*.038;b=a+.038;center=(0,0,.75);sc.line((math.cos(a)*1.26,0,.75+math.sin(a)*1.26),(math.cos(b)*1.26,0,.75+math.sin(b)*1.26),AMBER,4)
  # A red end stop communicates constrained rather than arbitrary motion.
  sc.line((1.24,0,.45),(1.4,0,.65),(217,108,99),5)
 sc.draw()
 if local>10:sc.text3((elbow[0],-.08,elbow[2]+.38),'MOVABLE JOINT',AMBER)
 if local>16:sc.text3((1.65,-.45,.8),'JOINT LIMIT',(225,131,112))
 d=ImageDraw.Draw(im);d.rounded_rectangle((1370,238,1840,790),radius=22,fill=(24,28,35));label(d,(1400,270),'A functional digital twin',26,WHITE,True)
 steps=[('Appearance','What does it look like?',0),('Geometry','What shape and structure?',6),('Articulation','Which components can move?',10),('Physical constraints','What motion is possible?',15)]
 for i,(a,b,start) in enumerate(steps):
  vis=clamp((local-start)/1.5);c=mix((72,77,87),AMBER,vis);label(d,(1400,339+i*96),a,26,c,True);label(d,(1400,376+i*96),b,22,mix((60,65,74),MUTED,vis))
 return im

def frame(t):
 im=meeting_scene(t) if t<24 else machine_scene(t)
 if 23.65<t<24.35:
  factor=abs(t-24)/.35;im=Image.blend(Image.new('RGB',im.size,BG),im,factor)
 caption(im,t);return im

def main():
 out=pathlib.Path(sys.argv[1] if len(sys.argv)>1 else 'xr-remote-presence-digital-twin.mp4')
 if '--preview' in sys.argv:
  for t in [2,12,20,31,42]:frame(t).save('/tmp/xr-story-%02d.png'%t)
  return
 out.parent.mkdir(parents=True,exist_ok=True)
 cmd=['ffmpeg','-y','-f','rawvideo','-vcodec','rawvideo','-pix_fmt','rgb24','-s',f'{W}x{H}','-r',str(FPS),'-i','-','-an','-c:v','libx264','-preset','fast','-crf','19','-pix_fmt','yuv420p','-movflags','+faststart',str(out)]
 proc=subprocess.Popen(cmd,stdin=subprocess.PIPE,stderr=open('/tmp/xr-story-ffmpeg.log','w'))
 try:
  for i in range(FPS*DURATION):
   proc.stdin.write(frame(i/FPS).tobytes())
   if i%(FPS*6)==0:print('Rendered',i//FPS,'/',DURATION,'seconds',flush=True)
 finally:proc.stdin.close()
 if proc.wait()!=0:raise RuntimeError('FFmpeg failed; see /tmp/xr-story-ffmpeg.log')
 print('Saved',out,flush=True)
if __name__=='__main__':main()
