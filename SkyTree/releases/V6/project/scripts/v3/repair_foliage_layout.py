"""Replace intersecting solid crown bubbles with connected leafy boughs.

The 28 established crown guide positions, season materials and native wind
drivers are retained. Every new leaf fan has real solid leaves and a stem;
fine branch networks connect those stems to the existing primary wood.
"""
import math,random,bmesh
from mathutils import Vector
from mathutils.bvhtree import BVHTree

def apply(bpy):
    scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
    col=bpy.data.collections['TREE_FOLIAGE'];woodcol=bpy.data.collections['TREE_STRUCTURE'];M=bpy.data.materials
    guides=sorted([o for o in col.objects if o.name.startswith('FoliagePivot_') and o.type=='EMPTY'],key=lambda o:o.name)
    lobes=[]
    for i in range(12):
        a=math.tau*i/12;rad=12.2+(1.1 if math.cos(a)<-.3 else 0);lobes.append(((rad*math.cos(a),rad*math.sin(a),21.1+.9*math.sin(a*2)),(5.4,4.8,3.6)))
    for i in range(9):
        a=math.tau*i/9+.22;lobes.append(((8.4*math.cos(a),8.4*math.sin(a),26+1.2*math.sin(a)),(6.2,5.3,4.8)))
    for i in range(5):
        a=math.tau*i/5;lobes.append(((4.8*math.cos(a),4.8*math.sin(a),29+.8*math.cos(a)),(5.5,5.1,4.2)))
    lobes += [((0,0,29.6),(6.4,5.8,4.6)),((0,0,20.3),(6.8,6.4,5.0))]
    removed=[]
    for ob in list(col.objects):
        if ob.type in ('MESH','CURVE'):
            removed.append(ob.name);bpy.data.objects.remove(ob,do_unlink=True)
    old_tips=[]
    for ob in list(woodcol.objects):
        if ob.name.startswith(('Branch_Secondary_','Twig_')):
            old_tips.append(ob.name);bpy.data.objects.remove(ob,do_unlink=True)

    def segment(vs,fs,mi,a,b,r0,r1,material=3,sides=6):
        a=Vector(a);b=Vector(b);axis=(b-a).normalized()
        if axis.length<.1:return
        u=axis.cross(Vector((0,0,1)) if abs(axis.z)<.95 else Vector((1,0,0))).normalized();v=axis.cross(u)
        off=len(vs)
        for p,r in [(a,r0),(b,r1)]:
            for j in range(sides):vs.append(tuple(p+r*(u*math.cos(j*math.tau/sides)+v*math.sin(j*math.tau/sides))))
        for j in range(sides):fs.append((off+j,off+(j+1)%sides,off+(j+1)%sides+sides,off+j+sides));mi.append(material)
        fs.append(tuple(off+j for j in reversed(range(sides))));mi.append(material)
        fs.append(tuple(off+sides+j for j in range(sides)));mi.append(material)
    def make_mesh(name,vs,fs,mi,materials):
        me=bpy.data.meshes.new(name);me.from_pydata(vs,[],fs);me.update()
        bm=bmesh.new();bm.from_mesh(me);bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces));bm.to_mesh(me);bm.free()
        for name in materials:me.materials.append(M[name])
        for p,idx in zip(me.polygons,mi):p.material_index=idx;p.use_smooth=True
        return me
    variants=[]
    for variant in range(5):
        rng=random.Random(34500+variant);vs=[];fs=[];mi=[]
        stem=[(-.85,0,-.02),(-.3,.025,.045),(.3,-.02,.08),(.95,0,.13)]
        for j in range(3):segment(vs,fs,mi,stem[j],stem[j+1],.035-j*.007,.028-j*.007)
        for j in range(12):
            t=j/11;x=-.68+1.45*t;side=-1 if j%2 else 1
            anchor=Vector((x,0,.035+.07*t));center=Vector((x+.11,side*(.30+.14*math.sin(t*math.pi)),.12+.10*t))
            longitudinal=Vector((.37,side*.8,.12)).normalized();normal=Vector((-.09,side*.10,1)).normalized();wide=normal.cross(longitudinal).normalized();normal=longitudinal.cross(wide).normalized()
            half_l=rng.uniform(.34,.49);half_w=rng.uniform(.16,.24);start=len(vs);N=10
            for side_z in (1,-1):
                for k in range(N):
                    a=k*math.tau/N;co=center+longitudinal*(math.cos(a)*half_l)+wide*(math.sin(a)*half_w)+normal*(side_z*.014+.05*math.cos(a)**2)
                    vs.append(tuple(co))
            vs.append(tuple(center+normal*.085));vs.append(tuple(center-normal*.018))
            material=(j+variant)%3
            for k in range(N):
                fs.extend([(start+k,start+(k+1)%N,start+2*N),(start+N+(k+1)%N,start+N+k,start+2*N+1),(start+k,start+N+k,start+N+(k+1)%N,start+(k+1)%N)])
                mi.extend([material,material,material])
            leaf_base=center-longitudinal*half_l*.82
            segment(vs,fs,mi,anchor,leaf_base,.018,.009)
        me=make_mesh('V3_Leaf_Bough_Variant_%d'%variant,vs,fs,mi,['Leaf_Main','Leaf_Light','Leaf_Shade','Bark_Main'])
        # Put the shared-mesh origin at the stem root, so seasonal scaling
        # cannot pull a bough away from its support branch.
        for vertex in me.vertices:vertex.co.x+=.85;vertex.co.z+=.02
        me.update();variants.append(me)

    bpy.context.view_layer.update();dg=bpy.context.evaluated_depsgraph_get();wood=bpy.data.objects['SkyTree_MainTrunk_Hollow'];ev=wood.evaluated_get(dg);me=ev.to_mesh()
    wood_bvh=BVHTree.FromPolygons([ev.matrix_world@v.co for v in me.vertices],[tuple(p.vertices) for p in me.polygons]);ev.to_mesh_clear()
    made=0;networks=0;connectors=0
    for idx,pivot in enumerate(guides[:len(lobes)]):
        _,scale=lobes[idx];rng=random.Random(781100+idx);points=[];bases=[]
        for j in range(138):
            if j<120:
                nz=1-2*(j+.5)/120;a=j*2.39996323+idx*.31;rr=math.sqrt(max(0,1-nz*nz));n=Vector((rr*math.cos(a),rr*math.sin(a),nz));fraction=rng.uniform(.89,.97)
            else:
                nz=rng.uniform(-.85,.85);a=rng.uniform(0,math.tau);rr=math.sqrt(1-nz*nz);n=Vector((rr*math.cos(a),rr*math.sin(a),nz));fraction=rng.uniform(.40,.73)
            p=Vector((n.x*scale[0],n.y*scale[1],n.z*scale[2]))*fraction
            up=Vector((n.x*.65,n.y*.65,max(.24,n.z*.70+.38))).normalized()
            q=up.to_track_quat('Z','Y');twist=mathutils_quaternion(up,rng.uniform(-math.pi,math.pi));q=twist@q
            ob=bpy.data.objects.new('V3_LeafBough_%03d_%03d'%(idx,j),variants[(idx+j)%5]);col.objects.link(ob);ob.parent=pivot;ob.rotation_mode='QUATERNION';ob.rotation_quaternion=q
            size=rng.uniform(.96,1.18);ob.scale=(size,size,size)
            base=p+q@(Vector((-.85,0,-.02))*size);ob.location=base
            if j%9==0:
                for axis in range(3):
                    driver=ob.driver_add('scale',axis).driver;driver.type='SCRIPTED'
                    var=driver.variables.new();var.name='s';var.type='SINGLE_PROP';var.targets[0].id=bpy.data.objects['ENV_Control'];var.targets[0].data_path='["season_phase"]'
                    driver.expression='%.8f*(1-.18*max(0,1-abs(4*s-2))-.12*max(0,1-abs(4*s-3)))'%size
            points.append(p);bases.append(base);made+=1
        # Hierarchical local branchlets, with an actual connection to each fan.
        vs=[];fs=[];mi=[];nucleus=Vector((0,0,-.20));spokes=[]
        for k in range(16):
            tip=points[(k*7)%120]*.76;mid=nucleus.lerp(tip,.52);mid.z-=.18
            segment(vs,fs,mi,nucleus,mid,.10,.055,0,8);segment(vs,fs,mi,mid,tip,.055,.023,0,7);spokes.append((mid,tip))
        for base in bases:
            best=None;distance=float('inf')
            for a,b in spokes:
                v=b-a;t=min(1,max(0,(base-a).dot(v)/max(v.length_squared,.0001)));p=a+v*t
                d=(p-base).length_squared
                if d<distance:distance=d;best=p
            middle=best.lerp(base,.60);middle.z-=.04
            segment(vs,fs,mi,best,middle,.022,.015,0,5);segment(vs,fs,mi,middle,base,.015,.008,0,5)
        data=make_mesh('V3_Canopy_BranchNetwork_%03d'%idx,vs,fs,mi,['Bark_Main']);ob=bpy.data.objects.new(data.name,data);col.objects.link(ob);ob.parent=pivot;networks+=1
        world=pivot.matrix_world@nucleus;hit,normal,_,distance=wood_bvh.find_nearest(world)
        if hit:
            start=hit-normal*.14;middle=start.lerp(world,.55);middle.z+=.25
            vs=[];fs=[];mi=[];radius=.25 if distance<4 else .38
            segment(vs,fs,mi,start,middle,radius,radius*.63,0,10);segment(vs,fs,mi,middle,world,radius*.63,.10,0,9)
            data=make_mesh('V3_Crown_Support_%03d'%idx,vs,fs,mi,['Bark_Main']);ob=bpy.data.objects.new(data.name,data);woodcol.objects.link(ob);connectors+=1
    return {'scope':'canopy support and leaf assembly','materials_changed':False,
            'old_solid_crown_and_leaf_objects_replaced':len(removed),'old_exposed_secondary_tips_replaced':len(old_tips),
            'retained_native_wind_and_season_guides':min(len(guides),len(lobes)),
            'new_solid_leaf_fans':made,'leaves_per_fan':12,'shared_fan_mesh_variants':5,
            'connected_local_branch_networks':networks,'connections_to_primary_wood':connectors,
            'visual_change':'The same broad crown guide envelope is built from layered solid leaves with supporting twigs; intersecting opaque inner bubble shells and disconnected berry-like tip clumps are removed.',
            'evidence_level':'空间推定 / 本项目制作；不改变原有材质节点与配色。'}

def mathutils_quaternion(axis,angle):
    from mathutils import Quaternion
    return Quaternion(axis,angle)
