"""SkyTree — actual film-reference reconstruction. Blender 4.3.2.
Run: blender -b --threads 8 --python scripts/build_scene.py
Every surface here is project-authored geometry/material, not an original-film asset.
"""
import bpy, math, random, json, os, sys, time, platform
try:
    import resource
except ImportError:
    resource=None
from pathlib import Path
from mathutils import Vector
from math import sin, cos, pi, sqrt, atan2
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0,str(Path(__file__).parent))
R=random.Random(20261120)
T0=time.time()
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.unit_settings.system='METRIC'; scene.unit_settings.scale_length=1.0
scene.render.engine='CYCLES'  # neutral checkpoint uses the same portable project
scene.render.resolution_x=1920; scene.render.resolution_y=1080; scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.render.fps=24
scene.render.threads_mode='FIXED'; scene.render.threads=8
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene['project_title']='天空树 · 电影参考空间重建'
scene['main_reference']='FM001 / 摩尔庄园3：魔幻列车大冒险；图注未独立命名天空树'
scene['evidence_notice']='可见体块以FM001为主；A18/A19–21兼容细节为跨版本空间推定；四季天气为设计扩展'
scene['special_notice']='依据剧情线索重建，具体灯光细节待原片核验。'
scene['build_version']=bpy.app.version_string
scene['seed']=20261120
COL={}
for n in ['REF','TREE_STRUCTURE','TREE_FOLIAGE','TREEHOUSE','INTERIOR','TERRAIN_PATHS','PROPS','ENV_SKY_WEATHER','SPECIAL_LIGHTS','CAMERAS','CONTROLS']:
    c=bpy.data.collections.new(n); scene.collection.children.link(c); COL[n]=c
COL['REF'].hide_render=True

def put(o,c):
    for old in list(o.users_collection): old.objects.unlink(o)
    COL[c].objects.link(o); return o

def mesh(n,verts,faces,c,mat=None,smooth=False):
    me=bpy.data.meshes.new(n+'_Mesh'); me.from_pydata(verts,[],faces); me.update()
    ob=bpy.data.objects.new(n,me); COL[c].objects.link(ob)
    if mat: me.materials.append(mat)
    if smooth:
        for p in me.polygons:p.use_smooth=True
    return ob

def material(n,color,rough=.7,noise=0,bump=0,scale=3):
    m=bpy.data.materials.new(n);m.use_nodes=True;m.diffuse_color=(*color,1)
    nt=m.node_tree;bs=nt.nodes.get('Principled BSDF');bs.inputs['Base Color'].default_value=(*color,1);bs.inputs['Roughness'].default_value=rough
    if noise:
        tex=nt.nodes.new('ShaderNodeTexNoise');tex.name='Project_ColorNoise';tex.inputs['Scale'].default_value=scale;tex.inputs['Detail'].default_value=2
        coord=nt.nodes.new('ShaderNodeTexCoord'); nt.links.new(coord.outputs['Generated'],tex.inputs['Vector'])
        ramp=nt.nodes.new('ShaderNodeValToRGB');ramp.name='Project_Palette';ramp.color_ramp.elements[0].position=.2;ramp.color_ramp.elements[1].position=.8
        ramp.color_ramp.elements[0].color=(*(v*(1-noise) for v in color),1)
        ramp.color_ramp.elements[1].color=(*(min(1,v*(1+noise)) for v in color),1)
        nt.links.new(tex.outputs['Fac'],ramp.inputs[0]);nt.links.new(ramp.outputs['Color'],bs.inputs['Base Color'])
        if bump:
            b=nt.nodes.new('ShaderNodeBump');b.inputs['Strength'].default_value=.17;b.inputs['Distance'].default_value=bump;nt.links.new(tex.outputs['Fac'],b.inputs['Height']);nt.links.new(b.outputs['Normal'],bs.inputs['Normal'])
    return m
M={}
def mat(n,col,**kw):M[n]=material(n,col,**kw);return M[n]
mat('Bark_Main',(.29,.145,.065),noise=.22,bump=.035,scale=5)
mat('Bark_Ridge',(.42,.235,.105),noise=.14,bump=.018)
mat('Bark_Dark',(.15,.067,.027),noise=.12)
mat('Leaf_Main',(.025,.255,.245),rough=.53)
mat('Leaf_Light',(.07,.37,.31),rough=.5)
mat('Leaf_Shade',(.012,.12,.17),rough=.65)
mat('Leaf_Vein',(.17,.48,.39),rough=.6)
mat('Ground_Grass',(.19,.36,.075),noise=.23,bump=.035,scale=32)
mat('Ground_Dirt',(.44,.32,.18),noise=.16,bump=.035,scale=55)
mat('Grass_Blade',(.21,.42,.09),rough=.8)
mat('Grass_Tip',(.34,.51,.13),rough=.8)
mat('Moss',(.16,.28,.085),noise=.2)
mat('Wood_Warm',(.44,.24,.10),noise=.14,bump=.02,scale=9)
mat('Wood_Light',(.63,.40,.19),noise=.12,bump=.015,scale=8)
mat('Wood_Edge',(.23,.12,.055),noise=.12)
mat('Roof_Teal',(.12,.25,.26),noise=.12)
mat('Roof_Terracotta',(.37,.17,.105),noise=.16)
mat('Roof_Accent',(.49,.24,.14),noise=.12)
mat('Wall_Cream',(.7,.56,.29),noise=.08)
mat('Window_Blue',(.075,.42,.61),rough=.18)
mat('Door_Blue',(.025,.24,.47),rough=.38,noise=.1)
mat('Gold_Brass',(.62,.42,.13),rough=.32)
M['Gold_Brass'].node_tree.nodes.get('Principled BSDF').inputs['Metallic'].default_value=.65
mat('Stone_Warm',(.44,.40,.29),noise=.17,bump=.03)
mat('Snow',(.79,.88,.94),rough=.72)
mat('Fabric_Orange',(.72,.29,.075),noise=.08,bump=.007)
mat('Fabric_Green',(.25,.42,.18),noise=.1)
mat('Rug_Red',(.38,.12,.075),noise=.09)
mat('Ceramic',(.82,.70,.44),rough=.3)
mat('Book_Teal',(.035,.28,.3));mat('Book_Red',(.46,.1,.055));mat('Book_Gold',(.6,.42,.11))
mat('Glass_Warm',(.92,.65,.28),rough=.26)
M['Glass_Warm'].node_tree.nodes.get('Principled BSDF').inputs['Emission Color'].default_value=(.7,.32,.05,1)
M['Glass_Warm'].node_tree.nodes.get('Principled BSDF').inputs['Emission Strength'].default_value=.15
for i,col in enumerate([(.27,.42,.095),(.39,.47,.12),(.21,.35,.08),(.47,.49,.16),(.16,.33,.095),(.32,.43,.1)]):mat('Field_%02d'%i,col,noise=.14,scale=9)
NEUTRAL=mat('Neutral_Clay',(.42,.45,.44),rough=.9)

def bevel(o,w=.08,seg=2):
    m=o.modifiers.new('Soft crafted edges','BEVEL');m.width=w;m.segments=seg
    return o

def cube(n,loc,scale,c,ma,bev=0):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc);o=put(bpy.context.object,c);o.name=n;o.dimensions=scale
    bpy.ops.object.transform_apply(location=False,rotation=False,scale=True)
    o.data.materials.append(ma)
    if bev:bevel(o,bev)
    return o

def uv(n,loc,scale,c,ma,segments=20,rings=12):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=segments,ring_count=rings,radius=1,location=loc)
    o=put(bpy.context.object,c);o.name=n;o.scale=scale;o.data.materials.append(ma)
    for p in o.data.polygons:p.use_smooth=True
    return o

def cyl(n,loc,radius,depth,c,ma,vertices=24):
    bpy.ops.mesh.primitive_cylinder_add(vertices=vertices,radius=radius,depth=depth,location=loc)
    o=put(bpy.context.object,c);o.name=n
    if ma:o.data.materials.append(ma)
    for p in o.data.polygons:p.use_smooth=True
    return o

def line(n,pts,r,c,ma,res=2):
    cu=bpy.data.curves.new(n+'_Curve','CURVE');cu.dimensions='3D';cu.resolution_u=2;cu.bevel_depth=r;cu.bevel_resolution=res
    s=cu.splines.new('POLY');s.points.add(len(pts)-1)
    for p,v in zip(s.points,pts):p.co=(*v,1)
    ob=bpy.data.objects.new(n,cu);COL[c].objects.link(ob);cu.materials.append(ma);return ob

def empty(n,loc,c):
    o=bpy.data.objects.new(n,None);COL[c].objects.link(o);o.location=loc;o.empty_display_type='PLAIN_AXES';return o

def beam(n,a,b,r,c,ma,vertices=12):
    a,b=Vector(a),Vector(b);o=cyl(n,(a+b)/2,r,(b-a).length,c,ma,vertices);o.rotation_euler=(b-a).to_track_quat('Z','Y').to_euler();return o

def catmull(points,steps=6):
    p=[Vector(x) for x in points];out=[]
    for i in range(len(p)-1):
        p0=p[max(0,i-1)];p1=p[i];p2=p[i+1];p3=p[min(len(p)-1,i+2)]
        for j in range(steps):
            t=j/steps;out.append(.5*((2*p1)+(-p0+p2)*t+(2*p0-5*p1+4*p2-p3)*t*t+(-p0+3*p1-3*p2+p3)*t*t*t))
    return out+[p[-1]]

def tube(n,points,radii,c,ma,sides=14,steps=5,flatten=1):
    pts=catmull(points,steps);vs=[];fs=[]
    for i,p in enumerate(pts):
        u=i/(len(pts)-1)*(len(radii)-1);k=min(len(radii)-2,int(u));t=u-k;r=radii[k]*(1-t)+radii[k+1]*t
        axis=(pts[min(i+1,len(pts)-1)]-pts[max(0,i-1)]).normalized();ref=Vector((0,0,1)) if abs(axis.z)<.95 else Vector((1,0,0));v=axis.cross(ref).normalized();w=axis.cross(v).normalized()
        for j in range(sides):
            a=2*pi*j/sides;noise=1+.055*sin(j*3.2+i*.41);off=r*noise*(v*cos(a)+w*sin(a));off.z*=flatten;vs.append(tuple(p+off))
    for i in range(len(pts)-1):
        for j in range(sides):a=i*sides+j;b=i*sides+(j+1)%sides;fs.append((a,b,b+sides,a+sides))
    fs.extend([tuple(reversed(range(sides))),tuple((len(pts)-1)*sides+j for j in range(sides))]);return mesh(n,vs,fs,c,ma,True)

def boolcut(o,cutter):
    bpy.context.view_layer.objects.active=o;m=o.modifiers.new('Real architectural opening','BOOLEAN');m.operation='DIFFERENCE';m.solver='EXACT';m.object=cutter
    bpy.ops.object.modifier_apply(modifier=m.name);bpy.data.objects.remove(cutter,do_unlink=True)

def arch_outline(w,h,z0=0,n=18):
    r=w/2;spring=z0+h-r
    return [(-r,z0),(r,z0),(r,spring)]+[(r*cos(i*pi/n),spring+r*sin(i*pi/n)) for i in range(1,n+1)]

def arch_solid(n,w,h,z0,yfront,yback,c,ma=None):
    pts=arch_outline(w,h,z0);vs=[(x,yfront,z) for x,z in pts]+[(x,yback,z) for x,z in pts];N=len(pts)
    fs=[tuple(reversed(range(N))),tuple(range(N,2*N))]+[(i,(i+1)%N,(i+1)%N+N,i+N) for i in range(N)]
    return mesh(n,vs,fs,c,ma)

def arcline(n,w,h,z0,y,c,ma,r=.09):
    pts=arch_outline(w,h,z0);return line(n,[(x,y,z) for x,z in pts+[pts[0]]],r,c,ma)

def ground_h(x,y):
    r=sqrt(x*x+y*y);q=max(0,min(1,(r-35)/100));return 1.55*math.exp(-(r/34)**2)-1.55+q*(1.4*sin(x*.035)*cos(y*.029)+.6*sin(y*.06+x*.018))

def path_test(x,y):
    r=sqrt((x/1.06)**2+(y/.94)**2)
    return abs(r-33)<3.0 or (abs(x)<2.5 and y<-6) or (9.6<sqrt(x*x+y*y)<12.8)

# A/B — complete neutral form: terrain, trunk, roots, branches, house and crown.
print('STAGE B: full form',flush=True)
N=150;extent=245;vs=[];fs=[]
for j in range(N+1):
    y=-extent+j*2*extent/N
    for i in range(N+1):
        x=-extent+i*2*extent/N;vs.append((x,y,ground_h(x,y)))
for j in range(N):
    for i in range(N):a=j*(N+1)+i;fs.append((a,a+1,a+N+2,a+N+1))
terrain=mesh('Terrain_Main',vs,fs,'TERRAIN_PATHS',M['Ground_Grass'],True)
# Low rolling horizon; all directions have actual terrain volume.
for i in range(24):
    a=2*pi*i/24;dist=190+R.uniform(-15,30);x=dist*cos(a);y=dist*sin(a)
    uv('Horizon_Hill_%02d'%i,(x,y,-10),(R.uniform(34,58),R.uniform(26,48),R.uniform(15,29)),'TERRAIN_PATHS',M['Field_%02d'%(i%6)],32,16)

def ribbon(n,pts,width,ma):
    vs=[];fs=[]
    for i,p in enumerate(pts):
        a=Vector(pts[max(0,i-1)]);b=Vector(pts[min(len(pts)-1,i+1)]);d=(b-a).normalized();normal=Vector((-d.y,d.x,0))
        for sign in [-1,1]:v=Vector(p)+normal*width*.5*sign;vs.append((v.x,v.y,ground_h(v.x,v.y)+.06))
    for i in range(len(pts)-1):fs.append((2*i,2*i+1,2*i+3,2*i+2))
    return mesh(n,vs,fs,'TERRAIN_PATHS',ma,True)
ring=[(33*1.06*cos(i*2*pi/240),33*.94*sin(i*2*pi/240),0) for i in range(241)]
ribbon('Road_Ring_Continuous',ring,4.3,M['Ground_Dirt'])
ribbon('Road_Approach',[(.6*sin(i*.04),-115+i*.55,0) for i in range(199)],4.5,M['Ground_Dirt'])
ribbon('Courtyard_Ring',[(11.1*cos(i*2*pi/128),11.1*sin(i*2*pi/128),0) for i in range(129)],2.8,M['Ground_Dirt'])
# Terrace patch with no obstruction to entry.
cyl('Courtyard_Entry', (0,-7.0,ground_h(0,-7)-.06),3.5,.16,'TERRAIN_PATHS',M['Ground_Dirt'],64)
# tree loft
levels=[(0,5.7),(.8,5.15),(2,4.75),(4,4.35),(6,4.1),(9,4),(12,3.55),(15,3.0),(18,2.4),(21,1.6),(24,.5)]
vs=[];fs=[];S=72
for k,(z,r) in enumerate(levels):
    cx=.32*sin(z*.17);cy=.2*cos(z*.12)-.2
    for j in range(S):
        a=2*pi*j/S; rr=r*(1+.055*sin(7*a+z*.12)+.028*sin(13*a-z*.18));vs.append((cx+rr*cos(a),cy+rr*sin(a),z))
for k in range(len(levels)-1):
    for j in range(S):a=k*S+j;b=k*S+(j+1)%S;fs.append((a,b,b+S,a+S))
fs.append(tuple(reversed(range(S))));fs.append(tuple((len(levels)-1)*S+j for j in range(S)))
trunk=mesh('SkyTree_MainTrunk_Hollow',vs,fs,'TREE_STRUCTURE',M['Bark_Main'],True)
cavity=cyl('cut_interior',(0,0,3.18),3.62,5.7,'TREE_STRUCTURE',None,64);boolcut(trunk,cavity)
cut=arch_solid('cut_entry',2.8,3.85,.3,-7.5,0,'TREE_STRUCTURE');boolcut(trunk,cut)
# roots avoid the front doorway and the walk corridor
for i in range(13):
    a=2*pi*i/13+.07
    if abs(((a+pi/2+pi)%(2*pi))-pi)<.32:continue
    reach=R.uniform(8,11.4);points=[(3.1*cos(a),3.1*sin(a),2.2),(5.4*cos(a+.045),5.4*sin(a+.045),.85),(reach*.8*cos(a+.065),reach*.8*sin(a+.065),.15),(reach*cos(a+.09),reach*sin(a+.09),ground_h(reach*cos(a),reach*sin(a))+.03)]
    tube('Root_Buttress_%02d'%i,points,[1.3,1.0,.48,.055],'TREE_STRUCTURE',M['Bark_Main'],14,7,.7)
    tube('Root_Ridge_%02d'%i,[(p[0],p[1],p[2]+.35*(1-j/4)) for j,p in enumerate(points)],[.13,.11,.07,.01],'TREE_STRUCTURE',M['Bark_Ridge'],8,5,.7)
    snow=tube('Snow_Root_%02d'%i,[(p[0],p[1],p[2]+.6*(1-j/4)) for j,p in enumerate(points)],[.4,.36,.22,.02],'PROPS',M['Snow'],8,4,.22)
# deliberate branching, not a generic random tree generator
branch_ends=[]
for i in range(11):
    a=2*pi*i/11+.16;z=10.5+(i%3)*1.3;reach=12.8+(i%4)*1.2;end=(reach*cos(a),reach*sin(a),23+(i%3)*1.2)
    pts=[(.7*cos(a),.7*sin(a),z),(4*cos(a-.1),4*sin(a-.1),z+3.0),(8.4*cos(a-.05),8.4*sin(a-.05),z+6.8),end]
    tube('Branch_Primary_%02d'%i,pts,[1.7,1.45,.85,.26],'TREE_STRUCTURE',M['Bark_Main'],16,7)
    branch_ends.append(end)
    for j in range(3):
        aa=a+(j-1)*.34;r=reach+R.uniform(1.4,4);zz=22.5+R.uniform(0,4)
        start=pts[2];tip=(r*cos(aa),r*sin(aa),zz)
        tube('Branch_Secondary_%02d_%d'%(i,j),[start,((start[0]+tip[0])*.5,(start[1]+tip[1])*.5,zz-.5),tip],[.55,.31,.045],'TREE_STRUCTURE',M['Bark_Ridge'],10,6)
        for t in [-1,1]:
            d=aa+t*.16;tip2=((r+1.5)*cos(d),(r+1.5)*sin(d),zz+R.uniform(.2,1.4))
            tube('Twig_%02d_%d_%d'%(i,j,t),[tip,tip2],[.15,.018],'TREE_STRUCTURE',M['Bark_Main'],7,3)
# Sculpted bark veins; deliberate gaps around architecture
for j in range(49):
    a=2*pi*j/49;pts=[]
    if abs(((a+pi/2+pi)%(2*pi))-pi)<.34:continue
    for k in range(33):
        z=.12+k*.42;idx=max(0,min(len(levels)-2,next((ii for ii in range(len(levels)-1) if levels[ii+1][0]>z),len(levels)-2)))
        za,ra=levels[idx];zb,rb=levels[idx+1];r=ra+(rb-ra)*(z-za)/(zb-za);aa=a+.028*sin(z*.8+j)+.02*sin(z*1.6+j)
        rr=r*(1+.055*sin(7*aa+z*.12)+.028*sin(13*aa-z*.18))+.03
        pts.append((.32*sin(z*.17)+rr*cos(aa),.2*cos(z*.12)-.2+rr*sin(aa),z))
    line('Bark_Flute_%02d'%j,pts,.055+R.random()*.055,'TREE_STRUCTURE',M['Bark_Ridge'] if j%3 else M['Bark_Dark'])
# irregular knots as real ridges on the front and side
for idx,(x,y,z) in enumerate([(-2.7,-3.55,6.4),(2.9,-3.0,9.2),(-4.2,.6,4.3),(2.8,2.2,12)]):
    norm=Vector((x,y,0)).normalized();tangent=Vector((-norm.y,norm.x,0));pts=[]
    for j in range(80):
        a=j*5*pi/79;r=.04+.035*j/4;v=Vector((x,y,z))+tangent*r*cos(a)+Vector((0,0,r*1.45*sin(a)));pts.append(tuple(v))
    line('Bark_Knot_%02d'%idx,pts,.055,'TREE_STRUCTURE',M['Bark_Dark'])
# Entry steps: two rounded landings, actual solids; default single blue door is open inward.
for i,(r,z) in enumerate([(2.4,.12),(2.08,.34),(1.72,.56)]):
    o=cyl('Entry_Step_%02d'%i,(0,-5.8,z-.1),r,.2,'TREEHOUSE',M['Stone_Warm'],64);o.scale.y=.63;bevel(o,.04)
arcline('Entry_Outer_Timber_Frame',3.12,4.05,.43,-4.77,'TREEHOUSE',M['Wood_Edge'],.15)
arcline('Entry_Inner_Gold_Frame',2.87,3.85,.52,-4.91,'TREEHOUSE',M['Wood_Light'],.085)
# full inner reveal of the arch, connects exterior through 1.2m thick tree wall
for j,yy in enumerate([-4.35,-3.88,-3.45]):arcline('Entry_Thickness_%d'%j,2.82,3.83,.53,yy,'INTERIOR',M['Wood_Warm'],.08)
# Door panel geometry is local to a left hinge.
door=arch_solid('Door_Blue_Open',2.62,3.64,0,-.09,.09,'TREEHOUSE',M['Door_Blue'])
hinge=empty('Door_Hinge_Open',(-1.31,-4.83,.55),'TREEHOUSE')
door.parent=hinge;door.location.x=1.31;hinge.rotation_euler.z=math.radians(97)
frame=arcline('Door_Raised_Outline',2.42,3.42,.09,-.115,'TREEHOUSE',M['Gold_Brass'],.046);frame.parent=hinge;frame.location.x=1.31
win=arch_solid('Door_Upper_Window',1.48,1.34,1.86,-.13,-.15,'TREEHOUSE',M['Window_Blue']);win.parent=hinge;win.location.x=1.31
wf=arcline('Door_Window_Trim',1.53,1.4,1.82,-.165,'TREEHOUSE',M['Wood_Light'],.09);wf.parent=hinge;wf.location.x=1.31
for n,a,b in [('Door_Window_Vertical',(0,-.18,1.86),(0,-.18,3.08)),('Door_Window_Horizontal',(-.7,-.18,2.38),(.7,-.18,2.38))]:
    o=beam(n,a,b,.045,'TREEHOUSE',M['Wood_Light']);o.parent=hinge;o.location.x+=1.31
knob=uv('Door_Brass_Handle',(1.08,-.23,1.4),(.1,.1,.1),'TREEHOUSE',M['Gold_Brass'],16,8);knob.parent=hinge;knob.location.x+=1.31
# Barrel-tiled entrance canopy, A18 compatibility reconstruction.
def canopy_roof(n,center,width,depth,zbase,ma,c='TREEHOUSE',rows=7,cols=14):
    cx,cy=center;w=width/2;rise=width*.29;vs=[];fs=[]
    for j in range(rows+1):
        yy=cy-depth/2+j*depth/rows
        for i in range(cols+1):
            xx=-w+2*w*i/cols;zz=zbase+rise*sqrt(max(0,1-(xx/w)**2));vs.append((cx+xx,yy,zz))
    for j in range(rows):
        for i in range(cols):a=j*(cols+1)+i;fs.append((a,a+1,a+cols+2,a+cols+1))
    o=mesh(n,vs,fs,c,ma,True);sol=o.modifiers.new('Roof thickness','SOLIDIFY');sol.thickness=.13;bevel(o,.035)
    for j in range(rows):
        for i in range(cols):
            xx=-w+(i+.5)*2*w/cols;yy=cy-depth/2+(j+.5)*depth/rows;zz=zbase+rise*sqrt(max(0,1-(xx/w)**2))+.075
            tile=cube(n+'_Tile_%02d_%02d'%(j,i),(cx+xx,yy,zz),(width/cols*.96,depth/rows*.95,.075),c,M['Roof_Accent'] if (i+j)%5==0 else ma,.025)
            slope=-(rise*xx)/(w*w*sqrt(max(.03,1-(xx/w)**2)));tile.rotation_euler.y=-math.atan(slope)
    # thin snow strip above roof, hidden until snow_cover >0
    sn=mesh('Snow_'+n,[(x,y,z+.11) for x,y,z in vs],fs,'PROPS',M['Snow'],True);sn.modifiers.new('Snow layer','SOLIDIFY').thickness=.07
    return o
canopy_roof('Entrance_Tiled_Awning',(0,-5.61),3.9,2.1,3.88,M['Roof_Terracotta'],rows=6,cols=12)
for x in [-1.63,1.63]:beam('Awning_Carved_Brace',(x,-4.65,3.1),(x,-6.42,4.0),.11,'TREEHOUSE',M['Wood_Warm'])
# Ground-floor windows: exact radial holes and visible interior reveals.
for i,a in enumerate([-.30*pi,-.77*pi,.05*pi,.82*pi]):
    out=Vector((cos(a),sin(a),0));z=3.2;hole=cyl('cut_window',out*4.4+Vector((0,0,z)),.65,3.2,'TREE_STRUCTURE',None,40);hole.rotation_euler=out.to_track_quat('Z','Y').to_euler();boolcut(trunk,hole)
    center=out*4.37+Vector((0,0,z));u=Vector((-sin(a),cos(a),0))
    pts=[tuple(center+u*.75*cos(t*2*pi/48)+Vector((0,0,.8*sin(t*2*pi/48)))) for t in range(49)];line('Window_Round_Frame_%d'%i,pts,.105,'TREEHOUSE',M['Wood_Light'])
    glass=cyl('Window_Glazing_%d'%i,center,.64,.04,'TREEHOUSE',M['Window_Blue'],40);glass.rotation_euler=out.to_track_quat('Z','Y').to_euler()
    for v in [u,Vector((0,0,1))]:beam('Window_Mullion_%d'%i,center-v*.61-out*.08,center+v*.61-out*.08,.042,'TREEHOUSE',M['Wood_Light'])
# Timber bays attached to the lower trunk. Rear structure is explicitly inferred.
for idx,(a,z) in enumerate([(-.12*pi,6.6),(.35*pi,8.6),(.93*pi,6.1),(-.72*pi,9.4)]):
    root=empty('Treehouse_Bay_%02d'%idx,(4.2*cos(a),4.2*sin(a),z),'TREEHOUSE');root.rotation_euler.z=a+pi/2
    children=[]
    children.append(cube('Bay_Wall_%02d'%idx,(0,0,1.2),(2.65,1.8,2.55),'TREEHOUSE',M['Wall_Cream'],.16))
    for xx in [-1.23,1.23]:children.append(cube('Bay_Timber_%02d'%idx,(xx,-.94,1.2),(.16,.15,2.5),'TREEHOUSE',M['Wood_Edge'],.035))
    children.append(cube('Bay_Window_%02d'%idx,(0,-.94,1.4),(1.35,.09,1.35),'TREEHOUSE',M['Window_Blue'],.18))
    for xx in [-.7,0,.7]:children.append(cube('Bay_Window_Frame_%02d'%idx,(xx,-1.02,1.4),(.09,.12,1.43),'TREEHOUSE',M['Wood_Light'],.025))
    for zz in [.7,1.4,2.1]:children.append(cube('Bay_Window_Rail_%02d'%idx,(0,-1.02,zz),(1.45,.12,.09),'TREEHOUSE',M['Wood_Light'],.025))
    # roof box cross section becomes a real curved gable
    rv=[(-1.65,-1.25,2.5),(1.65,-1.25,2.5),(0,-1.25,3.7),(-1.65,1.1,2.5),(1.65,1.1,2.5),(0,1.1,3.7)]
    roof=mesh('Bay_Roof_%02d'%idx,rv,[(0,3,5,2),(2,5,4,1),(0,2,1),(3,4,5),(0,1,4,3)],'TREEHOUSE',M['Roof_Teal']);bevel(roof,.1);children.append(roof)
    snow=mesh('Snow_Bay_Roof_%02d'%idx,[(x,y,z+.12) for x,y,z in rv],[(0,3,5,2),(2,5,4,1)],'PROPS',M['Snow']);children.append(snow)
    children.append(cube('Bay_Balcony_%02d'%idx,(0,-1.27,-.15),(3.2,1.0,.24),'TREEHOUSE',M['Wood_Warm'],.05))
    for xx in [-1.4,-.7,0,.7,1.4]:children.append(beam('Bay_Railing_%02d'%idx,(xx,-1.7,-.05),(xx,-1.7,.8),.055,'TREEHOUSE',M['Wood_Light']))
    children.append(beam('Bay_Handrail_%02d'%idx,(-1.5,-1.7,.8),(1.5,-1.7,.8),.075,'TREEHOUSE',M['Wood_Warm']))
    for xx in [-1,1]:children.append(beam('Bay_Brace_%02d'%idx,(xx,.1,-1.6),(xx,-1.5,-.1),.13,'TREEHOUSE',M['Wood_Warm']))
    for ob in children:ob.parent=root
# Canopy architecture: layered directed lobes with dense oval leaves and thick backs.
foliage_variants=[]
for variant in range(5):
    rng=random.Random(771+variant);vs=[];fs=[];mi=[]
    # each 3D cluster is 28 solid cupped ovals; no alpha-card billboards
    for l in range(28):
        a=l*2.39996323;zz=1-2*(l+.5)/28;rr=sqrt(max(0,1-zz*zz));center=Vector((rr*cos(a)*.95,rr*sin(a)*.78,zz*.65));normal=(center+Vector((0,0,.2))).normalized();tangent=normal.cross(Vector((0,0,1)))
        if tangent.length<.1:tangent=Vector((1,0,0))
        tangent.normalize();bit=normal.cross(tangent).normalized();leng=rng.uniform(.32,.5);wid=leng*rng.uniform(.48,.7);N0=len(vs)
        for side in [1,-1]:
            for k in range(8):
                th=k*2*pi/8;vv=center+tangent*cos(th)*leng+bit*sin(th)*wid+normal*(.035*side+.045*abs(cos(th)));vs.append(tuple(vv))
        vs.append(tuple(center+normal*.11));vs.append(tuple(center-normal*.025))
        for k in range(8):fs.append((N0+k,N0+(k+1)%8,N0+16));mi.append((l+variant)%3);fs.append((N0+8+(k+1)%8,N0+8+k,N0+17));mi.append((l+variant)%3);fs.append((N0+k,N0+8+k,N0+8+(k+1)%8,N0+(k+1)%8));mi.append((l+variant)%3)
    me=bpy.data.meshes.new('LeafCluster_Variant_%d'%variant);me.from_pydata(vs,[],fs);me.update()
    for ma in [M['Leaf_Main'],M['Leaf_Light'],M['Leaf_Shade']]:me.materials.append(ma)
    for p,midx in zip(me.polygons,mi):p.material_index=midx;p.use_smooth=True
    foliage_variants.append(me)
# Explicit dome silhouette with a lower, extended left skirt and integrated interior layers.
lobes=[]
for i in range(12):
    a=2*pi*i/12;rad=12.2+(1.1 if cos(a)<-.3 else 0);lobes.append(((rad*cos(a),rad*sin(a),21.1+.9*sin(a*2)),(5.4,4.8,3.6)))
for i in range(9):
    a=2*pi*i/9+.22;lobes.append(((8.4*cos(a),8.4*sin(a),26.0+1.2*sin(a)),(6.2,5.3,4.8)))
for i in range(5):
    a=2*pi*i/5;lobes.append(((4.8*cos(a),4.8*sin(a),29.0+.8*cos(a)),(5.5,5.1,4.2)))
lobes += [((0,0,29.6),(6.4,5.8,4.6)),((0,0,20.3),(6.8,6.4,5.0))]
for idx,(pos,scale) in enumerate(lobes):
    pivot=empty('FoliagePivot_%03d'%idx,pos,'TREE_FOLIAGE')
    # Non-spherical inner volume breaks up silhouette while avoiding a hollow underside.
    core=uv('Crown_InnerVolume_%03d'%idx,(0,0,0),(1,1,1),'TREE_FOLIAGE',M['Leaf_Shade' if idx%4==0 else 'Leaf_Main'],20,12)
    for v in core.data.vertices:
        co=v.co.copy();fac=1+.10*sin(co.x*7+idx)*sin(co.y*6-idx*.3)+.07*sin(co.z*10+co.y*4);v.co=(co.x*scale[0]*fac*.94,co.y*scale[1]*fac*.94,co.z*scale[2]*fac*.94)
    core.parent=pivot
    for j in range(68):
        zz=1-2*(j+.5)/68;a=j*2.39996323+idx*.31;rr=sqrt(max(0,1-zz*zz));p=Vector((rr*cos(a)*scale[0],rr*sin(a)*scale[1],zz*scale[2]));p*=.91+R.uniform(-.035,.07)
        ob=bpy.data.objects.new('LeafCluster_%03d_%03d'%(idx,j),foliage_variants[(idx+j)%5]);COL['TREE_FOLIAGE'].objects.link(ob);ob.parent=pivot;ob.location=p;ob.rotation_euler=(R.uniform(-.7,.7),R.uniform(-.7,.7),a);s=R.uniform(.72,1.15);ob.scale=(s,s,s)
    # Snow lies on upper-facing exposed patches, not the full foliage shell.
    for j in range(5):
        a=j*2*pi/5;sn=uv('Snow_Crown_%03d_%d'%(idx,j),(pos[0]+cos(a)*scale[0]*.36,pos[1]+sin(a)*scale[1]*.36,pos[2]+scale[2]*.82),(scale[0]*.32,scale[1]*.3,.15),'PROPS',M['Snow'],14,8)
# small coherent understory shrubs, using real linked solid-leaf meshes
for i in range(72):
    a=i*2.39996;r=R.uniform(7.3,19);x=r*cos(a);y=r*sin(a)
    if path_test(x,y) or (abs(x)<3 and y<0):continue
    pivot=empty('FoliagePivot_Shrub_%03d'%i,(x,y,ground_h(x,y)+.5),'PROPS')
    for j in range(3):
        ob=bpy.data.objects.new('Shrub_LeafCluster_%03d_%d'%(i,j),foliage_variants[j]);COL['PROPS'].objects.link(ob);ob.parent=pivot;ob.location=(R.uniform(-.5,.5),R.uniform(-.5,.5),R.uniform(-.1,.35));ob.scale=(.7,.7,.7)
# Door-frame front camera and full-body form views.
def camera(n,loc,target,lens=32):
    data=bpy.data.cameras.new(n);data.lens=lens;data.sensor_width=36;data.clip_end=1000;ob=bpy.data.objects.new(n,data);COL['CAMERAS'].objects.link(ob);ob.location=loc;ob.rotation_euler=(Vector(target)-ob.location).to_track_quat('-Z','Y').to_euler();return ob
fp=camera('FP_Start',(0,-44,ground_h(0,-44)+1.6),(0,0,14.2),28.25)
camera('FP_Entrance',(3.8,-10.4,1.58),(0,-3.5,3.1),28.25)
camera('View_UnderCanopy',(8.2,-12.7,1.58),(0,0,17.2),22)
camera('FP_Interior',(1.6,-2.6,2.16),(-.8,1.4,1.9),23)
camera('Overview',(57,-73,44),(0,0,14),40)
camera('Neutral_Front',(0,-70,20),(0,0,16),47)
camera('Neutral_Back',(0,70,20),(0,0,16),47)
camera('Neutral_Side',(70,0,20),(0,0,16),47)
camtop=camera('Neutral_Top',(0,0,105),(0,0,0),40);camtop.data.type='ORTHO';camtop.data.ortho_scale=94
scene.camera=fp
# Complete gray-material checkpoint, saved before detail/material phase is finalized.
scene.render.engine='BLENDER_EEVEE_NEXT'
scene.world=bpy.data.worlds.new('Neutral_Stage_World');scene.world.use_nodes=True;scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.55,.64,.69,1);scene.world.node_tree.nodes['Background'].inputs[1].default_value=.6
ld=bpy.data.lights.new('Neutral_Key','AREA');ld.energy=2200;ld.shape='DISK';ld.size=35;lo=bpy.data.objects.new('Neutral_Key',ld);COL['ENV_SKY_WEATHER'].objects.link(lo);lo.location=(12,-18,45);lo.rotation_euler=(Vector((0,0,12))-lo.location).to_track_quat('-Z','Y').to_euler()
scene.view_layers[0].material_override=NEUTRAL
(ROOT/'checkpoints').mkdir(exist_ok=True)
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'checkpoints'/'01_Complete_Form_Neutral.blend'),compress=True)
scene.view_layers[0].material_override=None
bpy.data.objects.remove(lo,do_unlink=True)
print('STAGE C: spatial details and authored materials',flush=True)
# Wooden main interior: complete floor, ceiling, panels, furniture, open main circulation.
cyl('Interior_Foundation',(0,0,.38),3.64,.28,'INTERIOR',M['Wood_Edge'],64)
for i in range(30):
    y=-3.6+(i+.5)*.24;half=sqrt(max(0,3.58**2-y*y))
    if half>.08:cube('Floor_Plank_%02d'%i,(0,y,.56),(2*half,.228,.13),'INTERIOR',M['Wood_Light'] if i%4 else M['Wood_Warm'],.018)
# entry threshold must cover tree-wall thickness continuously
cube('Entry_Threshold',(0,-3.98,.57),(2.75,2.05,.14),'INTERIOR',M['Wood_Warm'],.03)
# upper ceiling covers interior cavity, with radial timber rafters
cyl('Interior_Ceiling',(0,0,5.92),3.65,.2,'INTERIOR',M['Wood_Warm'],64)
for i in range(12):
    a=2*pi*i/12;beam('Ceiling_Rafter_%02d'%i,(.4*cos(a),.4*sin(a),5.65),(3.52*cos(a),3.52*sin(a),5.67),.11,'INTERIOR',M['Wood_Edge'])
# vertical wall staves on rear portions, open front remains unobstructed
for i in range(38):
    a=2*pi*i/38
    if sin(a)<-.72:continue
    x=3.5*cos(a);y=3.5*sin(a);o=cube('Interior_Wall_Stave_%02d'%i,(x,y,2.7),(.12,.28,4.15),'INTERIOR',M['Wood_Warm'],.05);o.rotation_euler.z=a
# rug, free passage along x=0 remains clear
rug=cyl('Rug_Oval',(1.25,.35,.655),1.32,.035,'INTERIOR',M['Rug_Red'],64);rug.scale.y=1.35
for r in [1.12,1.23]:line('Rug_Woven_Border',[(1.25+r*cos(i*2*pi/96),.35+1.35*r*sin(i*2*pi/96),.68) for i in range(97)],.018,'INTERIOR',M['Wood_Light'])
# orange sofa at left, from the compatible A19-A21 group
cube('Sofa_Timber_Base',(-2.05,.38,.94),(1.35,2.6,.35),'INTERIOR',M['Wood_Edge'],.14)
cube('Sofa_Orange_Back',(-2.65,.38,1.62),(.35,2.65,1.55),'INTERIOR',M['Fabric_Orange'],.18)
for y in [-.58,.32,1.22]:cube('Sofa_Seat',(-1.95,y,1.18),(1.12,.84,.35),'INTERIOR',M['Fabric_Orange'],.16)
for y in [-1.02,1.78]:cube('Sofa_Rolled_Arm',(-2.05,y,1.41),(1.45,.38,.66),'INTERIOR',M['Fabric_Orange'],.16)
for y in [-.45,.8]:o=cube('Sofa_Pillow',(-2.37,y,1.65),(.3,.65,.62),'INTERIOR',M['Fabric_Green'],.13);o.rotation_euler.y=-.15
# round low table to right of path
cyl('Tea_Table_Top',(1.5,.3,1.18),.88,.13,'INTERIOR',M['Wood_Light'],48)
for a in [0,2*pi/3,4*pi/3]:beam('Tea_Table_Leg',(1.5+.62*cos(a),.3+.62*sin(a),.68),(1.5+.5*cos(a),.3+.5*sin(a),1.14),.07,'INTERIOR',M['Wood_Edge'])
uv('Teapot_Body',(1.62,.38,1.45),(.22,.2,.2),'INTERIOR',M['Ceramic'],20,12)
cyl('Teapot_Lid',(1.62,.38,1.64),.13,.04,'INTERIOR',M['Ceramic'],24)
uv('Teapot_Knob',(1.62,.38,1.69),(.05,.05,.04),'INTERIOR',M['Gold_Brass'],12,8)
tube('Teapot_Spout',[(1.75,.39,1.41),(1.96,.4,1.48),(2.01,.41,1.61)],[.09,.055,.04],'INTERIOR',M['Ceramic'],10,4)
line('Teapot_Handle',[(1.45-.2*cos(t*pi/20),.38,1.45+.16*sin(t*pi/20)) for t in range(41)],.033,'INTERIOR',M['Ceramic'])
for x,y in [(1.05,.08),(1.3,.82)]:cyl('Tea_Cup',(x,y,1.36),.09,.17,'INTERIOR',M['Ceramic'],20);cyl('Tea_Saucer',(x,y,1.27),.16,.025,'INTERIOR',M['Ceramic'],24)
# rear bookcase and low sideboard, warm uncluttered main room
cube('Bookcase_Back',(0,3.11,2.15),(2.85,.22,2.9),'INTERIOR',M['Wood_Edge'],.07)
for z in [.75,1.45,2.15,2.85,3.55]:cube('Bookcase_Shelf',(0,2.89,z),(2.85,.65,.12),'INTERIOR',M['Wood_Warm'],.025)
for x in [-1.37,1.37]:cube('Bookcase_Side',(x,2.88,2.15),(.13,.7,2.95),'INTERIOR',M['Wood_Light'],.025)
for row in range(4):
    for j in range(13):
        h=.36+R.random()*.23;o=cube('Book_%02d_%02d'%(row,j),(-1.17+j*.18,2.72,.83+row*.7+h/2),(.13,.34,h),'INTERIOR',M[['Book_Teal','Book_Red','Book_Gold'][j%3]],.015);o.rotation_euler.y=R.uniform(-.07,.07)
# writing desk on right; no fictional deep room designation
cube('Desk_Top',(2.6,1.65,1.43),(1.25,1.55,.12),'INTERIOR',M['Wood_Light'],.05)
for x in [2.1,3.08]:
    for y in [1.05,2.26]:cube('Desk_Leg',(x,y,1.02),(.12,.12,.78),'INTERIOR',M['Wood_Edge'],.02)
cube('Desk_Drawer',(2.62,1.65,1.22),(1.1,1.3,.3),'INTERIOR',M['Wood_Warm'],.03)
for j in range(3):cube('Paper_On_Desk',(2.4+j*.02,1.45+j*.025,1.51+j*.007),(.45,.58,.006),'INTERIOR',M['Ceramic'])
cyl('Desk_Stool_Seat',(2.2,.65,1.0),.36,.12,'INTERIOR',M['Wood_Warm'],28)
for a in [0,2*pi/3,4*pi/3]:beam('Stool_Leg',(2.2+.26*cos(a),.65+.26*sin(a),.66),(2.2+.24*cos(a),.65+.24*sin(a),.98),.055,'INTERIOR',M['Wood_Edge'])
# Actual interior illumination, gentle daylight fill and warm hanging fixture.
beam('Pendant_Stem',(0,.7,5.6),(0,.7,4.5),.035,'INTERIOR',M['Gold_Brass'])
uv('Pendant_Shade',(0,.7,4.4),(.42,.42,.23),'INTERIOR',M['Glass_Warm'],24,12)
for n,loc,power,col,size in [('Interior_Ceiling_Light',(0,.7,4.25),220,(1,.71,.4),2.4),('Interior_Window_Fill',(0,-2.1,3.4),110,(.7,.83,1),2.0)]:
    ld=bpy.data.lights.new(n,'AREA');ld.energy=power;ld.color=col;ld.shape='DISK';ld.size=size;ob=bpy.data.objects.new(n,ld);COL['INTERIOR'].objects.link(ob);ob.location=loc;ob.rotation_euler=(0,0,0)
# Pointed timber fencing, compatible with A18, deliberately not A15 white rails.
for side in [-1,1]:
    for i in range(13):
        y=-7.8-i*.72;x=side*(3.0+.065*i);z=ground_h(x,y)
        p=cube('Courtyard_Picket_%d_%02d'%(side,i),(x,y,z+.55),(.15,.27,1.05),'PROPS',M['Wood_Light'],.035)
        # solid peaked cap
        mesh('Picket_Tip',[(x-.075,y-.135,z+1.075),(x+.075,y-.135,z+1.075),(x+.075,y+.135,z+1.075),(x-.075,y+.135,z+1.075),(x,y,z+1.28)],[(0,1,4),(1,2,4),(2,3,4),(3,0,4),(0,3,2,1)],'PROPS',M['Wood_Light'])
        if i%3==0:uv('Snow_Fence_%d_%d'%(side,i),(x,y,z+1.24),(.16,.22,.06),'PROPS',M['Snow'],12,6)
    for zz in [.36,.85]:beam('Courtyard_Fence_Rail',(side*3.0,-7.8,ground_h(3,-8)+zz),(side*3.8,-16.5,ground_h(4,-16)+zz),.07,'PROPS',M['Wood_Warm'])
# Near path pebbles and hand-laid stepping stones.
for i in range(34):
    y=-7.8-i*.62;x=(.28 if i%2 else -.28);z=ground_h(x,y)+.07
    ob=uv('Path_SteppingStone_%02d'%i,(x,y,z),(.53,.4,.08),'PROPS',M['Stone_Warm'],12,6);ob.rotation_euler.z=R.uniform(-.3,.3)
for i in range(180):
    a=R.uniform(0,2*pi);r=R.uniform(8,38);x=r*cos(a);y=r*sin(a)
    if path_test(x,y):continue
    uv('Ground_Pebble_%03d'%i,(x,y,ground_h(x,y)+.02),(R.uniform(.08,.23),R.uniform(.07,.2),R.uniform(.04,.12)),'PROPS',M['Stone_Warm'],8,4)
# Local moss on roots is geometry, never screenshot texture.
for i in range(48):
    a=R.uniform(0,2*pi);r=R.uniform(5.7,9.2);x=r*cos(a);y=r*sin(a)
    if abs(x)<2.3 and y<0:continue
    uv('Root_Moss_%03d'%i,(x,y,ground_h(x,y)+.08),(R.uniform(.25,.7),R.uniform(.2,.5),.09),'PROPS',M['Moss'],12,6)
# Farmland divisions: individually sloped patches and furrows outside the ring.
for ix in range(-5,6):
    for iy in range(-5,6):
        x=ix*27+9;y=iy*25+11
        if sqrt(x*x+y*y)<44 or sqrt(x*x+y*y)>158:continue
        v=[];f=[];steps=6;w=25;d=23
        for j in range(steps+1):
            for i in range(steps+1):xx=x-w/2+w*i/steps;yy=y-d/2+d*j/steps;v.append((xx,yy,ground_h(xx,yy)+.035))
        for j in range(steps):
            for i in range(steps):a=j*(steps+1)+i;f.append((a,a+1,a+steps+2,a+steps+1))
        mesh('Field_Patch_%d_%d'%(ix,iy),v,f,'TERRAIN_PATHS',M['Field_%02d'%((ix+iy+12)%6)],True)
        for j in range(8):
            yy=y-d*.43+j*d*.12;pts=[(x-w*.45+k*w*.09,yy,ground_h(x-w*.45+k*w*.09,yy)+.06) for k in range(11)];line('Field_Furrow_%d_%d_%d'%(ix,iy,j),pts,.075,'TERRAIN_PATHS',M['Field_%02d'%((ix+iy+14)%6)],0)
# Cypress-like upright tree lines grounded in FM001.
def cypress(n,x,y,h=7):
    z=ground_h(x,y);beam(n+'_Trunk',(x,y,z),(x,y,z+h*.65),.12,'PROPS',M['Bark_Main'])
    vs=[];fs=[];rs=[.15,.45,.72,.77,.65,.45,.22,.015]
    for k,rr in enumerate(rs):
        for j in range(10):a=j*2*pi/10;rad=rr*h/7*(1+.12*sin(j*2+k));vs.append((x+rad*cos(a),y+rad*sin(a),z+.4+k*h/7))
    for k in range(7):
        for j in range(10):a=k*10+j;b=k*10+(j+1)%10;fs.append((a,b,b+10,a+10))
    return mesh(n,vs,fs,'PROPS',M['Grass_Blade'],True)
for i in range(65):
    a=2*pi*i/65;r=36.8+(i%3)*2.4;x=r*1.06*cos(a);y=r*.94*sin(a)
    if abs(x)<5 and y<0:continue
    cypress('Ring_Cypress_%02d'%i,x,y,R.uniform(3.5,5.7))
for i in range(75):
    a=2*pi*i/75;r=R.uniform(105,167);cypress('Horizon_Cypress_%02d'%i,r*cos(a),r*sin(a),R.uniform(5,11))
# near grass blades grouped for stable editable instances
vs=[];fs=[]
for j in range(9):
    a=j*2.39996;cx=.17*cos(a);cy=.17*sin(a);h=.19+(j%4)*.045;w=.035;dx=.1*cos(a);dy=.1*sin(a);k=len(vs)
    vs.extend([(cx-w,cy,0),(cx+w,cy,0),(cx+dx+w*.35,cy+dy,h*.7),(cx+dx,cy+dy,h),(cx+dx-w*.35,cy+dy,h*.7)])
    fs.extend([(k,k+1,k+2,k+4),(k+4,k+2,k+3)])
gme=bpy.data.meshes.new('GrassTuft_Linked_Mesh');gme.from_pydata(vs,[],fs);gme.materials.append(M['Grass_Blade']);gme.materials.append(M['Grass_Tip'])
for p in gme.polygons:p.material_index=p.index%2
for group in range(12):
    pivot=empty('GrassWind_%02d'%group,(0,0,0),'PROPS')
    for j in range(130):
        a=R.uniform(0,2*pi);r=R.uniform(7.5,49);x=r*cos(a);y=r*sin(a)
        if path_test(x,y):continue
        ob=bpy.data.objects.new('Grass_%02d_%03d'%(group,j),gme);COL['PROPS'].objects.link(ob);ob.parent=pivot;ob.location=(x,y,ground_h(x,y)+.04);ob.rotation_euler.z=R.random()*2*pi;s=R.uniform(.7,1.5);ob.scale=(s,s,s)
# Autumn ground leaves, stable fixed positions, material/visibility driven later.
fallvs=[];fallfs=[]
for i in range(150):
    a=R.uniform(0,2*pi);r=R.uniform(6,22);x=r*cos(a);y=r*sin(a)
    if abs(x)<1.4 and y<-6:continue
    z=ground_h(x,y)+.09;k=len(fallvs);w=R.uniform(.06,.13);l=w*1.7
    fallvs.extend([(x-l,y,z),(x,y-w,z+.015),(x+l,y,z),(x,y+w,z+.015),(x,y,z+.035)])
    fallfs.extend([(k,k+1,k+4),(k+1,k+2,k+4),(k+2,k+3,k+4),(k+3,k,k+4)])
mat('Fallen_Leaf',(.37,.24,.055));mesh('Autumn_Leaf_Litter',fallvs,fallfs,'PROPS',M['Fallen_Leaf'])
# Patchy ground snow: excludes the navigable paths, doors, and interior.
sv=[];sf=[]
for j in range(77):
    y=-76+j*2
    for i in range(77):
        x=-76+i*2
        if sqrt(x*x+y*y)<9 or path_test(x,y) or R.random()<.18:continue
        k=len(sv);sv.extend([(x-1,y-1,ground_h(x-1,y-1)+.1),(x+1,y-1,ground_h(x+1,y-1)+.1),(x+1,y+1,ground_h(x+1,y+1)+.1),(x-1,y+1,ground_h(x-1,y+1)+.1)]);sf.append((k,k+1,k+2,k+3))
mesh('Snow_Ground_Patches',sv,sf,'PROPS',M['Snow'],True)
# Three modest farmhouses visible in FM001's environment language.
def farmhouse(idx,loc,angle=0):
    x,y=loc;z=ground_h(x,y);root=empty('Farmhouse_%d'%idx,(x,y,z),'PROPS');root.rotation_euler.z=angle;objs=[]
    objs.append(cube('Farmhouse_Walls_%d'%idx,(0,0,2.0),(8.5,5.5,4),'PROPS',M['Wall_Cream'],.18))
    vs=[(-4.8,-3.2,3.8),(4.8,-3.2,3.8),(4.8,0,6.1),(-4.8,0,6.1),(-4.8,3.2,3.8),(4.8,3.2,3.8)]
    objs.append(mesh('Farmhouse_Roof_%d'%idx,vs,[(0,1,2,3),(3,2,5,4),(0,3,4),(1,5,2),(0,4,5,1)],'PROPS',M['Roof_Terracotta']))
    objs.append(mesh('Snow_Farmhouse_Roof_%d'%idx,[(a,b,c+.12) for a,b,c in vs],[(0,1,2,3),(3,2,5,4)],'PROPS',M['Snow']))
    objs.append(cube('Farmhouse_Door_%d'%idx,(.7,-2.8,1.3),(1.6,.18,2.6),'PROPS',M['Wood_Edge'],.1))
    for xx in [-2.5,2.75]:
        objs.append(cube('Farmhouse_Window_%d'%idx,(xx,-2.82,2.2),(1.25,.12,1.15),'PROPS',M['Window_Blue'],.09))
        for dx in [-.65,0,.65]:objs.append(cube('Farm_Window_Frame_%d'%idx,(xx+dx,-2.92,2.2),(.08,.1,1.25),'PROPS',M['Wood_Light'],.02))
    for xx in [-4,4]:objs.append(cube('Farm_Timber_Post_%d'%idx,(xx,-2.82,2),(.17,.18,3.95),'PROPS',M['Wood_Edge'],.03))
    for ob in objs:ob.parent=root
farmhouse(0,(-48,-12),.24);farmhouse(1,(42,-48),-.28);farmhouse(2,(36,36),.08)
# Cinematic first-person route: continuous geometric path and stable horizon, no teleport.
# Room entry is clear at x=0. Walk height is 1.6m above the traversed ground/floor.
route=[(2001,(0,-44), (0,0,14.2)),(2055,(0,-29),(0,0,14.5)),(2090,(0,-24),(0,0,20)),(2130,(6,-17),(0,0,13)),(2170,(9,-9),(0,0,7)),(2210,(4.2,-8.6),(0,-3,3.4)),(2250,(0,-7.4),(0,0,2.7)),(2290,(0,-4.9),(0,1,2.3)),(2330,(0,-2.8),(-1.4,.6,1.7)),(2370,(0,-.9),(0,2.9,2.2)),(2400,(0,-2.6),(0,-8,2.0)),(2440,(0,-5.5),(0,-12,2.0)),(2480,(0,-10),(0,-30,4.0))]
# Interpolate eye path at every frame; smooth pitch only, no roll or head bob.
def eye_z(x,y):
    if abs(x)<1.4 and y>-6.0:return 2.16
    if abs(x)<1.6 and -7.8<y<=-6:return 1.6+.56*max(0,min(1,(y+7.8)/1.8))
    return ground_h(x,y)+1.6
for n in range(len(route)-1):
    f0,p0,t0=route[n];f1,p1,t1=route[n+1]
    for f in range(f0,f1+1):
        t=(f-f0)/(f1-f0);u=t*t*(3-2*t);x=p0[0]+(p1[0]-p0[0])*u;y=p0[1]+(p1[1]-p0[1])*u;target=Vector(t0).lerp(Vector(t1),u);fp.location=(x,y,eye_z(x,y));fp.rotation_euler=(target-fp.location).to_track_quat('-Z','Y').to_euler();fp.keyframe_insert('location',frame=f);fp.keyframe_insert('rotation_euler',frame=f)
# 480 source frames at 24fps. Video optionally samples every second frame at 12fps.
fp.location=(0,-44,ground_h(0,-44)+1.6);fp.rotation_euler=(Vector((0,0,14.2))-fp.location).to_track_quat('-Z','Y').to_euler();fp.keyframe_insert('location',frame=1);fp.keyframe_insert('rotation_euler',frame=1)
# Add route markers and engineering values.
for f,label in [(2001,'WALK / 外围小路'),(2090,'WALK / 树冠观景停留'),(2170,'WALK / 绕根'),(2250,'WALK / 入口'),(2330,'WALK / 主要室内'),(2440,'WALK / 返回院落')]:scene.timeline_markers.new(label,frame=f)
fp['eye_height_m']=1.6;fp['horizontal_fov_degrees']=65.0;fp['navigation_note']='视口Walk/Fly并非游戏碰撞控制器；预设路线为显式制作的动画。'
# D — shared controls, native drivers, reproducible state keys.
print('STAGE D: environment and presets',flush=True)
from environment_system import setup_environment
result=setup_environment(scene,COL,M)
ctrl=bpy.data.objects.get('ENV_Control')
# Keep authored autumn litter restricted to seasonal variation without regenerating it.
if ctrl:
    ob=bpy.data.objects.get('Autumn_Leaf_Litter')
    for prop in ['hide_render','hide_viewport']:
        d=ob.driver_add(prop).driver;d.type='SCRIPTED';v=d.variables.new();v.name='s';v.targets[0].id=ctrl;v.targets[0].data_path='["season_phase"]';d.expression='s<0.38 or s>0.72'
# Sources are embedded as text plus original external files in ZIP. No reference images render.
for fname in ['reference_manifest.json','presets.json']:
    p=ROOT/fname
    if p.exists():bpy.data.texts.new(fname).write(p.read_text(encoding='utf8'))
text=bpy.data.texts.new('START_HERE_中文.txt');text.write('天空树 / 完整功能以本 .blend 为准\n默认相机FP_Start；ENV_Control自定义属性与时间线预设驱动所有状态。\n主参考FM001，树名和电影特殊灯光细节尚无逐帧证据。\nA18/A19–A21入口与室内兼容细节属于跨版本空间推定。\n四季/天气属于设计扩展，主几何不变化。\n点灯：依据剧情线索重建，具体灯光细节待原片核验。\n漫游2001–2480，眼高1.6m；无游戏角色碰撞系统。\n详见随包README.md。\n')
scene.camera=fp;scene.frame_set(1);scene.frame_start=1;scene.frame_end=2480
scene.render.engine='BLENDER_EEVEE_NEXT'
if hasattr(scene,'eevee'):scene.eevee.taa_render_samples=32
scene.render.film_transparent=False
# Default viewport opens on the complete ground-level model.
for screen in bpy.data.screens:
    for area in screen.areas:
        if area.type=='VIEW_3D':
            area.spaces.active.region_3d.view_perspective='CAMERA';area.spaces.active.shading.type='MATERIAL';area.spaces.active.clip_end=1000
bpy.ops.object.select_all(action='DESELECT')
ctrl.select_set(True);bpy.context.view_layer.objects.active=ctrl
bpy.ops.file.pack_all()
bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/'SkyTree_Master.blend'),compress=True)
stats={'blender_version':bpy.app.version_string,'render_engine':scene.render.engine,'build_seconds':round(time.time()-T0,2),'objects':len(scene.objects),'mesh_objects':sum(o.type=='MESH' for o in scene.objects),'unique_meshes':len(bpy.data.meshes),'unique_mesh_polygons':sum(len(m.polygons) for m in bpy.data.meshes),'instanced_mesh_polygons':sum(len(o.data.polygons) for o in scene.objects if o.type=='MESH'),'peak_rss_mb':(round(resource.getrusage(resource.RUSAGE_SELF).ru_maxrss/(1048576 if sys.platform=='darwin' else 1024),1) if resource else None),'logical_cpus_available':os.cpu_count(),'render_threads_configured':8,'platform':platform.platform(),'cpu_name':platform.processor(),'measurement_note':'构建进程实测；未运行验收、重新打开或导入复验；不承诺交互帧率。'}
(ROOT/'build_stats.json').write_text(json.dumps(stats,ensure_ascii=False,indent=2),encoding='utf8')
print('MASTER_SAVED',json.dumps(stats,ensure_ascii=False),flush=True)
