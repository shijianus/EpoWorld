"""V6 authored pastoral interior and material study, Blender 4.3.2.

Apply to the retained V5 model. All textures are native procedural nodes.
Room openings, structural joinery and circulation footprints remain from V5.
New small objects sit on the existing shelves, desk, sofa or suspended mount.
No purchased meshes, photographs, film pixels, or AI-generated textures.
"""
import bpy, math, random
from mathutils import Vector, Matrix

VERSION = 'V6_Pastoral_Materials_2026_12_01'
TAU = math.tau
CREATED = []


def material(name, family, color, roughness=.7, metallic=0., accent=None, axis='X'):
    m = bpy.data.materials.get(name) or bpy.data.materials.new(name)
    m.use_nodes = True; m.diffuse_color = (*color, 1)
    m['v6_material_family'] = family
    m['v6_authorship'] = 'Original project procedural surface; no external texture.'
    nt=m.node_tree; nt.nodes.clear(); n=nt.nodes; l=nt.links
    out=n.new('ShaderNodeOutputMaterial'); out.location=(700,80)
    bs=n.new('ShaderNodeBsdfPrincipled'); bs.location=(430,80); bs.label=family
    bs.inputs['Base Color'].default_value=(*color,1)
    bs.inputs['Roughness'].default_value=roughness;bs.inputs['Metallic'].default_value=metallic
    bs.inputs['IOR'].default_value=1.46
    if family in ('linen','wicker'):bs.inputs['Sheen Weight'].default_value=.22
    if family=='ceramic':bs.inputs['Coat Weight'].default_value=.16;bs.inputs['Coat Roughness'].default_value=.29
    if family=='glass':bs.inputs['Transmission Weight'].default_value=.8;bs.inputs['IOR'].default_value=1.45
    l.new(bs.outputs['BSDF'],out.inputs['Surface'])
    tex=n.new('ShaderNodeTexCoord');tex.location=(-900,0)
    mapping=n.new('ShaderNodeVectorMath');mapping.operation='MULTIPLY';mapping.location=(-700,0)
    l.new(tex.outputs['Generated'],mapping.inputs[0])
    if family=='wood':
        mapping.inputs[1].default_value={'X':(1.7,55,45),'Y':(50,1.7,40),'Z':(45,40,1.7)}[axis]
    elif family=='bark':mapping.inputs[1].default_value=(24,24,1.4)
    elif family=='linen':mapping.inputs[1].default_value=(150,150,150)
    elif family=='wicker':mapping.inputs[1].default_value=(24,24,70)
    else:mapping.inputs[1].default_value=(6,6,6)
    noise=n.new('ShaderNodeTexNoise');noise.location=(-490,0);noise.inputs['Scale'].default_value=1.65
    noise.inputs['Detail'].default_value=2;noise.inputs['Roughness'].default_value=.58
    l.new(mapping.outputs['Vector'],noise.inputs['Vector'])
    ramp=n.new('ShaderNodeValToRGB');ramp.location=(-240,130)
    dark=accent or tuple(v*.64 for v in color)
    light=tuple(min(.85,v*1.22+.008) for v in color)
    if family in ('linen','plaster','paper','ceramic'):dark=tuple(v*.9 for v in color);light=tuple(v*1.06 for v in color)
    ramp.color_ramp.elements[0].position=.18;ramp.color_ramp.elements[0].color=(*dark,1)
    ramp.color_ramp.elements[1].position=.82;ramp.color_ramp.elements[1].color=(*light,1)
    l.new(noise.outputs['Fac'],ramp.inputs[0]);l.new(ramp.outputs['Color'],bs.inputs['Base Color'])
    rr=n.new('ShaderNodeMapRange');rr.location=(-80,-120)
    rr.inputs['From Min'].default_value=.1;rr.inputs['From Max'].default_value=.9
    rr.inputs['To Min'].default_value=max(.05,roughness-.09);rr.inputs['To Max'].default_value=min(1,roughness+.06)
    l.new(noise.outputs['Fac'],rr.inputs['Value']);l.new(rr.outputs['Result'],bs.inputs['Roughness'])
    if family not in ('glass','metal'):
        bump=n.new('ShaderNodeBump');bump.location=(200,-180)
        bump.inputs['Strength'].default_value=.12 if family in ('wood','linen','bark') else .065
        bump.inputs['Distance'].default_value={'wood':.005,'bark':.025,'linen':.0012,'wicker':.003,'plaster':.0015,'ceramic':.0008,'paper':.0004}.get(family,.001)
        l.new(noise.outputs['Fac'],bump.inputs['Height']);l.new(bump.outputs['Normal'],bs.inputs['Normal'])
    return m


def tag(ob,tier=0,role='detail',parent=None):
    ob['v6_detail_tier']=tier;ob['v6_role']=role;ob['v6_authorship']='Original V6 pastoral design'
    if parent:
        mw=ob.matrix_world.copy();ob.parent=parent;ob.matrix_world=mw
    CREATED.append(ob.name)
    return ob


def mesh(name,verts,faces,mat,tier=0,role='detail',smooth=False):
    me=bpy.data.meshes.new(name);me.from_pydata(verts,[],faces);me.update()
    ob=bpy.data.objects.new(name,me);bpy.data.collections['INTERIOR'].objects.link(ob)
    if mat:me.materials.append(mat)
    for p in me.polygons:p.use_smooth=smooth
    return tag(ob,tier,role)


def box(name,center,size,mat,tier=0,bevel=.008,rotation=0):
    x,y,z=[v/2 for v in size]
    verts=[(-x,-y,-z),(x,-y,-z),(x,y,-z),(-x,y,-z),(-x,-y,z),(x,-y,z),(x,y,z),(-x,y,z)]
    ob=mesh(name,verts,[(0,3,2,1),(4,5,6,7),(0,1,5,4),(1,2,6,5),(2,3,7,6),(3,0,4,7)],mat,tier)
    ob.location=center;ob.rotation_euler.z=rotation
    if bevel:
        mod=ob.modifiers.new('Soft hand-finished edge','BEVEL');mod.width=bevel;mod.segments=2
        mod=ob.modifiers.new('Weighted corner normals','WEIGHTED_NORMAL');mod.keep_sharp=True
    return ob


def curve(name,points,rad,mat,tier=0,cyclic=False):
    cu=bpy.data.curves.new(name,'CURVE');cu.dimensions='3D';cu.resolution_u=1
    sp=cu.splines.new('POLY');sp.points.add(len(points)-1)
    for p,v in zip(sp.points,points):p.co=(*v,1)
    sp.use_cyclic_u=cyclic;cu.bevel_depth=rad;cu.bevel_resolution=1;cu.resolution_u=1
    ob=bpy.data.objects.new(name,cu);bpy.data.collections['INTERIOR'].objects.link(ob);cu.materials.append(mat)
    return tag(ob,tier,'fine_joinery')


def lathe(name,center,profile,mat,tier=0,n=32):
    verts=[(center[0]+r*math.cos(j*TAU/n),center[1]+r*math.sin(j*TAU/n),center[2]+z) for r,z in profile for j in range(n)]
    faces=[]
    for i in range(len(profile)):
        k=(i+1)%len(profile)
        for j in range(n):faces.append((i*n+j,i*n+(j+1)%n,k*n+(j+1)%n,k*n+j))
    return mesh(name,verts,faces,mat,tier,'hollow_vessel',True)


def assign(ob,mat):
    if ob.type not in ('MESH','CURVE'):return
    if ob.data.users>1:ob.data=ob.data.copy()
    ob.data.materials.clear();ob.data.materials.append(mat)
    for p in getattr(ob.data,'polygons',[]):p.material_index=0
    ob['v6_material_family']=mat.get('v6_material_family','opaque')


def book(name,x,y,z,width,height,depth,cover,paper,tier=0):
    # Separate cream page block and thin covers; spine is curved at the front.
    box(name+'_Pages',(x,y+.012,z+height/2),(width-.018,depth-.032,height-.036),paper,tier,.003)
    for sign in (-1,1):box(name+'_Cover_'+str(sign),(x+sign*(width-.010)/2,y,z+height/2),(.010,depth,height),cover,tier,.004)
    box(name+'_Spine',(x,y-depth/2+.009,z+height/2),(width,.025,height),cover,tier,.007)
    for zz in (.14,.78):box(name+'_Cloth_Band_'+str(zz),(x,y-depth/2-.006,z+height*zz),(width*.79,.006,.008),paper,1,.001)


def basket(name,x,y,z,sx,sy,h,wicker,linen):
    # Open box with visible floor and separate slats, plus woven perimeter ribs.
    box(name+'_Bottom',(x,y,z+.018),(sx,sy,.036),wicker,0,.012)
    for side in (-1,1):
        box(name+'_SideX'+str(side),(x+side*(sx-.035)/2,y,z+h/2),(.035,sy,h),wicker,0,.010)
        box(name+'_SideY'+str(side),(x,y+side*(sy-.035)/2,z+h/2),(sx-.07,.035,h),wicker,0,.010)
    for j in range(7):
        zz=z+.034+j*(h-.05)/6
        curve(name+'_Weave_'+str(j),[(x-sx/2,y-sy/2,zz),(x+sx/2,y-sy/2,zz),(x+sx/2,y+sy/2,zz),(x-sx/2,y+sy/2,zz)],.008,wicker,2,True)
    for j in range(7):
        xx=x-sx*.43+j*sx*.86/6
        curve(name+'_Upright_'+str(j),[(xx,y-sy/2-.003,z+.025),(xx+.006,y-sy/2-.006,z+h-.01)],.006,wicker,1)
    box(name+'_Folded_Linen',(x,y,z+h-.025),(sx*.83,sy*.76,.085),linen,0,.018)


def cloth_mesh(name,mat,tier=0):
    # A runner draped over the rear arm. It follows the arm, then falls outside
    # the seating footprint; no invented collision test or cloth simulation.
    verts=[];faces=[];nx=22;ny=14
    for j in range(ny+1):
        t=j/ny;yy=1.33+t*.55
        zz=1.428 if t<.40 else 1.428-(t-.40)/.60*.47
        for i in range(nx+1):
            u=i/nx;xx=-2.40+u*.95
            fold=.012*math.sin(u*9*math.pi)+.005*math.sin(t*4*math.pi+u*7)
            verts.append((xx,yy,zz+fold))
    for j in range(ny):
        for i in range(nx):
            k=j*(nx+1)+i;faces.append((k,k+1,k+nx+2,k+nx+1))
    ob=mesh(name,verts,faces,mat,tier,'draped_woven_throw',True)
    sol=ob.modifiers.new('Woven edge thickness','SOLIDIFY');sol.thickness=.006
    return ob


def apply(bpy_module=None,root=None):
    if bpy.context.scene.get('V6_Interior_Applied'):raise RuntimeError('V6 interior already applied; rebuild from V5 checkpoint.')
    CREATED.clear();scene=bpy.context.scene;scene.frame_set(1)
    mats={
      'oak':material('V6_Wood_Oiled_Oak','wood',(.255,.132,.056),.63,accent=(.105,.043,.018)),
      'floor':material('V6_Wood_Floor_Oak','wood',(.225,.133,.065),.76,accent=(.105,.053,.022)),
      'floor2':material('V6_Wood_Floor_Oak_Variant','wood',(.268,.166,.087),.74,accent=(.135,.074,.034)),
      'dark':material('V6_Wood_Aged_Walnut','wood',(.105,.048,.024),.72,accent=(.045,.018,.008),axis='Z'),
      'stave':material('V6_Wood_Vertical_Panel','wood',(.180,.089,.037),.70,axis='Z'),
      'paint':material('V6_Wood_Sage_Wash','wood',(.165,.225,.156),.81,accent=(.107,.137,.085),axis='Z'),
      'linen':material('V6_Linen_Flax','linen',(.46,.37,.245),.91),
      'sage':material('V6_Linen_Sage','linen',(.135,.203,.115),.94),
      'rust':material('V6_Linen_Rust','linen',(.32,.115,.057),.93),
      'wicker':material('V6_Wicker_Willow','wicker',(.23,.125,.048),.83),
      'ceramic':material('V6_Ceramic_Oat_Glaze','ceramic',(.48,.435,.32),.34),
      'tealpot':material('V6_Ceramic_Sage_Glaze','ceramic',(.075,.17,.125),.32),
      'clay':material('V6_Ceramic_Terracotta','ceramic',(.27,.095,.043),.83),
      'paper':material('V6_Paper_Laid_Ivory','paper',(.55,.48,.31),.87),
      'plaster':material('V6_Plaster_Lime','plaster',(.48,.43,.32),.95),
      'brass':material('V6_Metal_Aged_Brass','metal',(.23,.135,.043),.46,.72),
      'iron':material('V6_Metal_Dark_Iron','metal',(.032,.036,.029),.56,.76),
    }
    bark=material('V6_Bark_Grain','bark',(.20,.101,.045),.88,accent=(.095,.044,.021))
    # Actual material assignments, rather than a global color grade.
    assigned=[]
    for ob in list(bpy.data.collections['INTERIOR'].all_objects):
        if ob.type not in ('MESH','CURVE'):continue
        name=ob.name;old=[m.name for m in ob.data.materials];m=None
        if name.startswith(('V4_Floor_Plank_','V4_Entry_Finish_Threshold')):m=mats['floor2' if name[-1:] in ('2','7') else 'floor']
        elif name.startswith(('V4_Wall_Continuous','V4_Shared_Entry_Window')):
            # Shared joined trim can use wood; only the actual wall is plaster.
            m=mats['plaster'] if name.startswith('V4_Wall_') else mats['oak']
        elif name.startswith('V4_Wainscot'):m=mats['paint']
        elif name.startswith(('Bookcase_Side','Bookcase_Back','V4_Baseboard','V4_Ceiling','V4_Chair_Rail','V4_Pilaster')):m=mats['dark']
        elif name.startswith(('Sofa_Orange_Back','Sofa_Seat')):m=mats['linen']
        elif name.startswith('Sofa_Pillow'):m=mats['sage' if name.endswith('001') else 'rust']
        elif name.startswith('Sofa_Rolled_Arm'):m=mats['oak']
        elif name.startswith(('Rug_Oval','V2_Interior_Cushion_Seam')):m=mats['sage']
        elif name.startswith('Rug_Woven_Border'):m=mats['linen']
        elif name.startswith(('Teapot_','V2_Interior_Hollow_Teacup','Tea_Saucer')):m=mats['tealpot'] if name in ('Teapot_Body','Teapot_Lid','Teapot_Spout','Teapot_Handle') else mats['ceramic']
        elif name.startswith('Paper_On_Desk'):m=mats['paper']
        elif name.startswith('V4_Pendant_Hollow_Shade'):m=mats['linen']
        elif any('Gold' in q or 'Brass' in q for q in old):m=mats['brass']
        elif any(q.startswith('Wood') for q in old):m=mats['oak']
        elif any(q=='Ceramic' for q in old):m=mats['ceramic']
        if m:assign(ob,m);assigned.append({'object':name,'material':m.name})
    for ob in bpy.data.collections['TREE_STRUCTURE'].all_objects:
        if ob.type in ('MESH','CURVE') and (ob.name=='SkyTree_MainTrunk_Hollow' or ob.name.startswith(('Root_','V3_Bark_','Branch_Primary_'))):assign(ob,bark)

    # Replace the repeated candy-colored book grid with an authored pantry and
    # reading shelf. Shelf structure and its collision footprint stay intact.
    removed=[]
    for ob in list(bpy.data.collections['INTERIOR'].all_objects):
        if ob.name.startswith(('Book_','V2_Interior_Book_Foil_')):
            removed.append(ob.name);bpy.data.objects.remove(ob,do_unlink=True)
    covers=[material('V6_Paper_Book_'+str(i),'paper',c,.80) for i,c in enumerate([(.10,.16,.13),(.23,.085,.038),(.265,.205,.100),(.095,.12,.15),(.20,.13,.095)])]
    # Lowest shelf: woven storage. The middle shelves mix books with crockery.
    basket('V6_Storage_Basket_A',-.63,2.59,.764,.92,.44,.40,mats['wicker'],mats['linen'])
    basket('V6_Storage_Basket_B',.53,2.59,.764,.84,.44,.36,mats['wicker'],mats['sage'])
    rng=random.Random(61201);book_count=0
    for row,(start,count) in enumerate([(-1.18,7),(-.39,10),(-1.16,9)]):
        x=start;base=[1.464,2.164,2.864][row]
        for i in range(count):
            w=rng.uniform(.095,.145);h=rng.uniform(.32,.51);d=rng.uniform(.30,.39)
            book('V6_Book_%02d'%book_count,x+w/2,2.52,base,w,h,d,covers[(i+row*2)%len(covers)],mats['paper']);book_count+=1;x+=w+.018
    for i in range(3):
        x=.29+i*.31
        lathe('V6_Pantry_Jar_%d'%i,(x,2.57,1.464),[(.105,0),(.13,.05),(.13,.25),(.108,.29),(.09,.29),(.09,.035)],mats['ceramic'],0)
        lathe('V6_Pantry_Cork_%d'%i,(x,2.57,1.75),[(0,0),(.107,0),(.107,.035),(0,.035)],mats['wicker'],1)
        box('V6_Jar_Paper_Label_%d'%i,(x,2.435,1.61),(.12,.008,.075),mats['paper'],1,.005)
    # A stack of real hollow bowls in the left niche.
    for i in range(3):lathe('V6_Nesting_Bowl_%d'%i,(-.82,2.56,2.164+i*.062),[(.085,0),(.18,.11),(.187,.13),(.169,.13),(.067,.023)],mats['ceramic'],0)
    lathe('V6_Upper_Crock',(.76,2.56,2.864),[(.10,0),(.16,.07),(.17,.28),(.11,.36),(.09,.36),(.08,.035)],mats['clay'],0)
    for i in range(5):
        a=i*TAU/5;curve('V6_Dried_Stalk_%d'%i,[(.76,2.56,3.15),(.76+.12*math.cos(a),2.56+.11*math.sin(a),3.43+i*.018)],.006,mats['wicker'],1)
    # Restrained joinery: visible shelf pegs, closed rear panels, small corbels.
    for side in (-1,1):
        for z in (1.40,2.10,2.80):
            box('V6_Shelf_Corbel_%s_%s'%(side,z),(side*1.27,2.49,z-.125),(.065,.24,.14),mats['dark'],1,.012)
        for z in (.90,2.10,3.30):
            curve('V6_Cabinet_Wood_Peg_%s_%s'%(side,z),[(side*1.37,2.285,z),(side*1.37,2.270,z)],.017,mats['oak'],2)
    # Runner and edge stitching are seated on their supporting arm.
    cloth_mesh('V6_Sofa_Woven_Throw',mats['rust'])
    for i in range(17):
        x=-2.39+i*.056
        curve('V6_Throw_Tassel_%02d'%i,[(x,1.88,.96),(x+.008,1.88,.90)],.004,mats['linen'],2)
    for seat in [bpy.data.objects.get('Sofa_Seat'+s) for s in ('','.001','.002')]:
        p=seat.matrix_world.translation
        for side in (-1,1):
            yy=p.y+side*.36
            curve('V6_Seat_Stitch_'+seat.name+str(side),[(-2.28,yy,1.13),(-1.30,yy,1.13)],.0025,mats['rust'],3)
    # Small wood plug and joint detail stays under the table/desk footprint.
    for xx in (-.75,.05):
        for yy in (.36,1.13):
            lathe('V6_Table_Plug_%s_%s'%(xx,yy),(xx,yy,1.074),[(0,0),(.012,0),(.012,.002),(0,.002)],mats['dark'],2,n=12)
    # An actual thick napkin with a folded corner on the tea table, separate
    # from the pot/cups, kept inside the original tabletop edge.
    box('V6_Tea_Napkin',(-.70,.91,1.083),(.22,.29,.012),mats['linen'],0,.008,rotation=.12)
    box('V6_Tea_Napkin_Fold',(-.71,.96,1.092),(.20,.14,.007),mats['linen'],1,.006,rotation=.12)
    curve('V6_Spoon_Stem',[(-.715,.84,1.104),(-.69,1.01,1.104)],.008,mats['brass'],1)
    lathe('V6_Tea_Spoon_Bowl',(-.69,1.02,1.108),[(.005,0),(.025,.009),(.028,.014),(.020,.012)],mats['brass'],2,n=18)
    # Two curtains at Window01: side panels only, with a real rod and brackets.
    a=-.77*math.pi;radial=Vector((math.cos(a),math.sin(a),0));tangent=Vector((-radial.y,radial.x,0))
    center=radial*3.20+Vector((0,0,3.20))
    curve('V6_Window01_Curtain_Rod',[center+tangent*(-.93)+Vector((0,0,.95)),center+tangent*.93+Vector((0,0,.95))],.018,mats['brass'],0)
    for side in (-1,1):
        p=radial*3.39+tangent*(side*.9)+Vector((0,0,4.15))
        curve('V6_Curtain_Rod_Bracket_'+str(side),[p,p-radial*.22],.015,mats['iron'],1)
        verts=[];faces=[];nx=9;ny=17
        for j in range(ny+1):
            t=j/ny;z=4.10-t*1.68
            for i in range(nx+1):
                u=i/nx;tx=side*(.65+u*.30+.06*math.sin(math.pi*t))
                q=radial*(3.15-.025*math.cos(u*TAU*3))+tangent*tx+Vector((0,0,z+.018*math.sin(u*TAU*3)))
                verts.append(q)
        for j in range(ny):
            for i in range(nx):k=j*(nx+1)+i;faces.append((k,k+1,k+nx+2,k+nx+1))
        ob=mesh('V6_Window01_Linen_Curtain_'+str(side),verts,faces,mats['linen'],0,'window_side_curtain',True)
        ob.modifiers.new('Hem thickness','SOLIDIFY').thickness=.007
        for i in range(6):
            p=center+tangent*(side*(.66+i*.054))+Vector((0,0,.93))
            curve('V6_Curtain_Ring_%s_%s'%(side,i),[p+radial*(.025*math.cos(j*TAU/16))+Vector((0,0,.035*math.sin(j*TAU/16))) for j in range(16)],.004,mats['brass'],2,True)
    # Keep the original grounded pendant, add its bulb/socket and wire ribs.
    lathe('V6_Pendant_Socket',(0,0,4.47),[(0,0),(.064,0),(.064,.14),(0,.14)],mats['brass'],0)
    bulbmat=material('V6_Lamp_Glow','light',(.64,.39,.14),.5)
    bs=next(n for n in bulbmat.node_tree.nodes if n.type=='BSDF_PRINCIPLED');bs.inputs['Emission Color'].default_value=(1,.68,.32,1);bs.inputs['Emission Strength'].default_value=1.3
    lathe('V6_Pendant_Frosted_Bulb',(0,0,4.31),[(0,0),(.075,.025),(.095,.075),(.075,.13),(.03,.16)],bulbmat,0,n=32)
    for i in range(12):
        a=i*TAU/12
        curve('V6_Pendant_Shade_Rib_%02d'%i,[(r*math.cos(a),r*math.sin(a),z) for r,z in ((.071,4.65),(.123,4.60),(.245,4.47),(.424,4.31))],.004,mats['brass'],2)
    curve('V6_Pendant_Shade_Rim',[(.429*math.cos(j*TAU/64),.429*math.sin(j*TAU/64),4.29) for j in range(64)],.008,mats['wicker'],0,True)
    # Existing light drivers are retained. A broad, low-power window-facing
    # fill supplies readable daylight rather than uniform ambient plastic.
    env=bpy.data.objects['ENV_Control']
    data=bpy.data.lights.new('V6_Window_Soft_Daylight','AREA');data.shape='DISK';data.size=1.3;data.color=(.91,.96,1.)
    ob=bpy.data.objects.new(data.name,data);bpy.data.collections['INTERIOR'].objects.link(ob)
    ob.location=radial*3.17+Vector((0,0,3.2));target=Vector((-.2,.2,1.3));ob.rotation_euler=(target-ob.location).to_track_quat('-Z','Y').to_euler()
    d=data.driver_add('energy').driver
    for name,prop in [('t','time_of_day'),('c','cloud_amount')]:
        v=d.variables.new();v.name=name;v.type='SINGLE_PROP';v.targets[0].id=env;v.targets[0].data_path='["'+prop+'"]'
    d.expression='120*max(0,sin((t-6)*.2617993878))*(1-.45*c)'
    env['illustration_finish']=.35
    # Preset animation can override this property; make its saved keys .35.
    if env.animation_data and env.animation_data.action:
        for fc in env.animation_data.action.fcurves:
            if fc.data_path=='["illustration_finish"]':
                for k in fc.keyframe_points:k.co.y=.35;k.handle_left.y=.35;k.handle_right.y=.35
    scene['V6_Interior_Applied']=VERSION;bpy.context.view_layer.update()
    return {'version':'V6','status':'applied','authorship':'Original project design; research informs craftsmanship, not official film layout.',
      'assigned_materials':assigned,'new_materials':[m.name for m in mats.values()]+[m.name for m in covers]+[bark.name,bulbmat.name],
      'removed_repeated_books_and_foil':len(removed),'new_authored_books':book_count,'new_objects':CREATED.copy(),
      'added_objects_count':len(CREATED),'tier_objects':{str(t):sum(bpy.data.objects[n].get('v6_detail_tier')==t for n in CREATED) for t in range(4)},
      'layout_rule':'Existing floor, openings and major furniture footprints retained. New objects use shelves, tabletops, sofa arm and overhead/sidelight mounts.',
      'new_physical_families':['wood','bark','linen','wicker','ceramic','paper','plaster','metal'],
      'navigation_note':'Navigation is produced again from final native geometry; no universal zero-intersection claim.',
      'shader_origin':'Editable native generated-coordinate procedural nodes; no external assets or runtime downloads.'}
