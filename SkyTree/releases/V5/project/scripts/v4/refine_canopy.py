"""Art-directed branch growth replaces V3's repeating fern-like crown skin.

Original geometry, stable random seed. The source-inspired method is a true
primary bough -> secondary branch -> terminal twig -> individual solid leaf
hierarchy. No spheres, opaque core shells, or image planes form the crown.
The existing 28 wind guides are reused at attached growth points. Seasonal
scale is applied to a minority of leaf shoots, never the structural boughs.
"""
import math,random
from mathutils import Vector,Quaternion,Matrix
from geometry_utils import mesh,add_tube,world_bvh

def leaf(vs,fs,mi,base,axis,normal,length,width,material,curl):
    """A thin closed lance-oval leaf with a raised midrib, not an inflated pill."""
    axis=Vector(axis).normalized();normal=Vector(normal).normalized();side=normal.cross(axis).normalized();normal=axis.cross(side).normalized()
    origin=Vector(base);N=10;off=len(vs)
    for thickness in (.003,-.003):
        for i in range(N):
            a=math.tau*i/N;t=(math.cos(a)+1)*.5
            p=origin+axis*(t*length)+side*(math.sin(a)*width*(.85+.15*t))+normal*(curl*t*t+thickness)
            vs.append(tuple(p))
    vs.append(tuple(origin+axis*length*.51+normal*(.015+curl*.26)))
    vs.append(tuple(origin+axis*length*.51+normal*(.009+curl*.26)))
    for i in range(N):
        j=(i+1)%N;fs.extend([(off+i,off+j,off+2*N),(off+N+j,off+N+i,off+2*N+1),(off+i,off+N+i,off+N+j,off+j)]);mi.extend([material]*3)

def shoot_mesh(bpy,variant):
    rng=random.Random(94200+variant);vs=[];fs=[];mi=[]
    # Three unequal, upward-facing twig forks. Leaves occupy alternating nodes
    # around each twig, rather than the single plane of a compound fern frond.
    forks=[Vector((1.42,.03,.18)),Vector((1.12,.73,.69)),Vector((.95,-.65,-.45))]
    for k,end in enumerate(forks):
        start=Vector((.17*k,0,.025*k));mid=start.lerp(end,.52)+Vector((0,.025,.07))
        add_tube(vs,fs,mi,[start,mid,end],[.014,.009,.003],3,6)
        direction=(end-start).normalized();side=Vector((-direction.y,direction.x,0)).normalized()
        for j in range(6):
            t=.28+j*.132;node=start.lerp(end,t);alternating=-1 if j%2 else 1
            outward=(direction*.35+side*alternating*.72+Vector((0,0,rng.uniform(-.16,.30)))).normalized()
            petiole=node+outward*.11
            n=Vector((rng.uniform(-.40,.40),alternating*rng.uniform(.25,.75),rng.uniform(.45,.90))).normalized()
            length=rng.uniform(.70,1.03)*(1-.17*t);width=length*rng.uniform(.31,.39)
            mat=(variant//3+k+(j>3))%3
            leaf(vs,fs,mi,petiole,outward,n,length,width,mat,rng.uniform(-.045,.06))
            add_tube(vs,fs,mi,[node,petiole],[.0045,.0025],3,5)
    ob=mesh(bpy,'V4_Shared_Shoot_%02d'%variant,vs,fs,bpy.data.collections['TREE_FOLIAGE'],['Leaf_Main','Leaf_Light','Leaf_Shade','Bark_Main'],mi,True)
    data=ob.data;bpy.data.objects.remove(ob,do_unlink=True);return data

def apply(bpy):
    scene=bpy.context.scene;scene.frame_set(1);bpy.context.view_layer.update()
    col=bpy.data.collections['TREE_FOLIAGE'];wc=bpy.data.collections['TREE_STRUCTURE'];env=bpy.data.objects['ENV_Control']
    guides=sorted([o for o in col.objects if o.name.startswith('FoliagePivot_') and o.type=='EMPTY'],key=lambda o:o.name)
    before={'mesh_objects':len([o for o in col.objects if o.type=='MESH']),'v3_repeated_fans':len([o for o in col.objects if o.name.startswith('V3_LeafBough_')])}
    for o in list(col.objects):
        if o.type in ('MESH','CURVE'):bpy.data.objects.remove(o,do_unlink=True)
    for o in list(wc.objects):
        if o.name.startswith(('V3_Crown_Support_','V4_Crown_Bough_')):bpy.data.objects.remove(o,do_unlink=True)
    wood=world_bvh(bpy,bpy.data.objects['SkyTree_MainTrunk_Hollow'])
    assets=[shoot_mesh(bpy,i) for i in range(12)]
    domains=[]
    low_angles=[0,24,61,91,126,151,187,214,246,274,308,338]
    for i,degrees in enumerate(low_angles):
        a=math.radians(degrees);r=[11.5,11.9,11.7,10.7,12.1,11.1,12.6,11.2,12.0,10.7,12.4,11.4][i]
        domains.append((Vector((r*math.cos(a),r*math.sin(a),20.45+.8*math.sin(a*1.7)+.4*math.cos(a*3))),Vector((5.0,4.7,3.95))))
    for i in range(9):
        a=math.tau*i/9+.17;r=7.8+.65*math.sin(i*1.8)
        domains.append((Vector((r*math.cos(a),r*math.sin(a),25.8+1.0*math.sin(a+.7))),Vector((4.9,4.4,3.65))))
    for i in range(5):
        a=math.tau*i/5+.31;r=4.1+.4*math.sin(i)
        domains.append((Vector((r*math.cos(a),r*math.sin(a),29.2+.6*math.cos(a))),Vector((4.1,3.7,3.2))))
    domains += [(Vector((-.7,.4,30.0)),Vector((3.7,3.5,3.25))),(Vector((.9,.3,22.3)),Vector((4.5,4.3,3.5)))]
    stats={'shoots':0,'leaves':0,'secondary_branches':0,'terminal_forks':0,'connections':[]}
    for idx,(pivot,(center,extent)) in enumerate(zip(guides,domains)):
        rng=random.Random(2026120100+idx);radial=Vector((center.x,center.y,0))
        if radial.length<1:radial=Vector((math.cos(idx),math.sin(idx),0))
        radial.normalize();tangent=Vector((-radial.y,radial.x,0))
        hit,normal,_,distance=wood.find_nearest(center-Vector((0,0,1.4)))
        start=hit-normal*.12
        # The solid primary support remains still. Fine-branch wind begins at a
        # real fork on its tip, not at a floating crown-volume centre.
        growth=center-radial*1.15-Vector((0,0,.85));mid=start.lerp(growth,.52)+Vector((0,0,.38))
        vs=[];fs=[];mi=[];radius=min(.40,max(.20,distance*.045))
        add_tube(vs,fs,mi,[start,mid,growth],[radius,radius*.67,.10],0,12)
        branch=mesh(bpy,'V4_Crown_Bough_%02d'%idx,vs,fs,wc,['Bark_Main'],smooth=True)
        branch['growth_level']='primary support; anchored inside living wood by 0.12m'
        pivot.location=growth
        if pivot.animation_data:
            for fc in list(pivot.animation_data.drivers):
                if fc.data_path=='scale':pivot.driver_remove('scale',fc.array_index)
        pivot.scale=(1,1,1);pivot['V4_growth_origin']='attached at the actual bough fork; structure does not shrink with season'
        # A curved local leader, with secondary forks staggered along it.
        leader=[Vector((0,0,0)),radial*.64+Vector((0,0,.65)),radial*1.35+Vector((0,0,1.42))]
        vs=[];fs=[];mi=[];add_tube(vs,fs,mi,leader,[.11,.065,.022],0,10)
        for b in range(8):
            elevation=[-1.05,.24,.92,-.55,.68,.02,-.82,.42][b];angle=b*2.39996323+.31*idx
            n=Vector((math.cos(angle),math.sin(angle),elevation));n.normalize()
            p=center-growth+Vector((n.x*extent.x*.84,n.y*extent.y*.84,n.z*extent.z*.95))
            p+=tangent*rng.uniform(-.32,.32)+Vector((0,0,rng.uniform(-.20,.25)))
            node=leader[0].lerp(leader[2],.16+.72*(b/7));bend=node.lerp(p,.48)-Vector((0,0,.18))
            curve=[node,node.lerp(bend,.55),bend,bend.lerp(p,.60)+Vector((0,0,.10)),p]
            add_tube(vs,fs,mi,curve,[.070,.056,.043,.026,.008],0,9);stats['secondary_branches']+=1
            direction=(p-bend).normalized();s=Vector((-direction.y,direction.x,0))
            if s.length<.1:s=tangent.copy()
            s.normalize()
            for k in range(4):
                origin=bend.lerp(p,.30+.20*k);sign=-1 if k%2 else 1
                kd=(direction*.55+s*sign*.64+Vector((0,0,[-.34,.22,.55,-.10][k]))).normalized()
                tip=origin+kd*rng.uniform(1.18,1.65)
                add_tube(vs,fs,mi,[origin,origin.lerp(tip,.55)+Vector((0,0,.10)),tip],[.021,.014,.0045],0,7)
                for f in range(4):
                    t=.22+.21*f;base=origin.lerp(tip,t);side=-1 if f%2 else 1
                    d=(kd*.55+s*side*rng.uniform(.34,.66)+Vector((0,0,rng.uniform(-.25,.25)))).normalized()
                    end=base+d*rng.uniform(.12,.29)
                    add_tube(vs,fs,mi,[base,end],[.011,.005],0,5);stats['terminal_forks']+=1
                    ob=bpy.data.objects.new('V4_LeafShoot_%02d_%02d_%d_%d'%(idx,b,k,f),assets[(idx*3+b+k+f)%len(assets)]);col.objects.link(ob);ob.parent=pivot;ob.location=end
                    ob.rotation_mode='QUATERNION'
                    e=end+growth-center
                    normal=Vector((e.x/(extent.x**2),e.y/(extent.y**2),e.z/(extent.z**2))).normalized()
                    normal=(normal*.75+Vector((0,0,.25))).normalized()
                    nz=normal-d*normal.dot(d)
                    if nz.length<.2:nz=Vector((0,0,1))-d*d.z
                    if nz.length<.01:nz=Vector((0,1,0))-d*d.y
                    nz.normalize();ny=nz.cross(d).normalized()
                    q=Matrix((d,ny,nz)).transposed().to_quaternion()
                    ob.rotation_quaternion=Quaternion(d,rng.uniform(-.22,.22))@q
                    size=rng.uniform(.87,1.10)*(1.06 if idx<12 else .97);ob.scale=(size,size,size)
                    ob['growth_parent']='V4_BranchHierarchy_%02d'%idx;ob['growth_node']=[b,k,f];ob['solid_leaves']=18
                    if (b*16+k*4+f)%8==0:
                        for axis in range(3):
                            dr=ob.driver_add('scale',axis).driver;v=dr.variables.new();v.name='s';v.type='SINGLE_PROP';v.targets[0].id=env;v.targets[0].data_path='["season_phase"]'
                            dr.expression='%.7f*(1-.16*max(0,1-abs(4*s-2))-.10*max(0,1-abs(4*s-3)))'%size
                    stats['shoots']+=1;stats['leaves']+=18
        hierarchy=mesh(bpy,'V4_BranchHierarchy_%02d'%idx,vs,fs,col,['Bark_Main'],smooth=True,parent=pivot)
        hierarchy['growth_levels']='leader > 8 curved secondary boughs > 32 staggered branchlets > 128 leaf-bearing forks'
        stats['connections'].append({'guide':pivot.name,'origin':[round(x,4) for x in growth],'wood_anchor':[round(x,4) for x in start],'support_root_radius_m':round(radius,4),'domain_center':[round(x,4) for x in center]})
    # Old spherical snow caps belonged to the removed crown shell. Replace
    # them with an orientation-driven frost layer on the actual thin leaves.
    old_caps=[o for o in bpy.data.objects if o.name.startswith('Snow_Crown_')]
    for ob in old_caps:bpy.data.objects.remove(ob,do_unlink=True)
    for material_name in ['Leaf_Main','Leaf_Light','Leaf_Shade']:
        mat=bpy.data.materials[material_name];nt=mat.node_tree
        if nt.nodes.get('V4_Canopy_Frost_Mix'):continue
        output=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
        old=output.inputs['Surface'].links[0].from_socket
        geo=nt.nodes.new('ShaderNodeNewGeometry');geo.name='V4_Frost_Orientation'
        sep=nt.nodes.new('ShaderNodeSeparateXYZ');nt.links.new(geo.outputs['Normal'],sep.inputs[0])
        orient=nt.nodes.new('ShaderNodeMapRange');orient.inputs['From Min'].default_value=.35;orient.inputs['From Max'].default_value=.82;orient.clamp=True;nt.links.new(sep.outputs['Z'],orient.inputs['Value'])
        mul=nt.nodes.new('ShaderNodeMath');mul.operation='MULTIPLY';nt.links.new(orient.outputs['Result'],mul.inputs[0])
        dr=mul.inputs[1].driver_add('default_value').driver;v=dr.variables.new();v.name='s';v.type='SINGLE_PROP';v.targets[0].id=env;v.targets[0].data_path='["snow_cover"]';dr.expression='min(1,max(0,s))'
        frost=nt.nodes.new('ShaderNodeBsdfPrincipled');frost.inputs['Base Color'].default_value=(.82,.89,.94,1);frost.inputs['Roughness'].default_value=.88
        mix=nt.nodes.new('ShaderNodeMixShader');mix.name='V4_Canopy_Frost_Mix';nt.links.new(mul.outputs[0],mix.inputs[0]);nt.links.new(old,mix.inputs[1]);nt.links.new(frost.outputs[0],mix.inputs[2]);nt.links.new(mix.outputs[0],output.inputs['Surface'])
    stats['removed_obsolete_floating_snow_caps']=len(old_caps)
    stats['winter_frost']='Native material on actual leaf surfaces, weighted by upward normal and snow_cover; not a thick snow simulation.'
    bpy.context.view_layer.update()
    return {'version':'V4','issue_ids':['CROWN-01','CROWN-02','CROWN-03'],'before':before,'after':stats,'shared_shoot_meshes':12,'leaves_per_shoot':18,'stable_seed_base':2026120100,'core_shells_or_billboards':0,'base_material_colors_changed':False,'winter_frost_material_layer_added':True,'method_references':['M01','M03','M04','M05','M06'],'design_evidence':'本项目设计扩展：沿用电影蓝绿色宽冠身份，生长层级参考公开制作方法；不是电影官方植物结构。','recurrence_rules':['Every leaf shoot must retain an explicit secondary branch and fork index.','Do not distribute identical compound fronds on a spherical shell.','Structural boughs never use seasonal scale; leaf density variation is local.','Keep true 3D leaf backs and thinner silhouettes; do not replace close foliage with camera-facing planes.']}
