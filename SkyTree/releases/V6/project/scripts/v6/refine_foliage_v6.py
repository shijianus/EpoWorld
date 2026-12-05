"""V6: continuous broadleaf crown, inner foliage and a descending branch collar.

Call apply(bpy, package_root) on the complete V5 scene. The caller owns saving,
rendering and exports. This module does not change the main tree, houses,
entrance, furniture, route or environment animation. Geometry and textures are
original project work, not film design evidence or downloaded game assets.

The old succulent-like leaf fans are removed. Thirty-two overlapping botanical
patches carry small, thin, closed broadleaves on real tapered stems. The lower
eleven patches cover the large branch junctions toward the trunk. Empty space
is reserved in front of each house, rather than hiding its roof and windows.

LOD is coverage-driven: stable per-leaf IDs and a balanced longitudinal rank
allow every short shoot to retain leaves at its base, middle and tip. A mobile
export must retain a minimum in every group, particularly role 3 (low collar),
and enlarge retained blades about their attached bases. It must not randomly
discard arbitrary triangles, whole patches or the inner canopy.
"""

from array import array
from pathlib import Path
import importlib.util
import math
import random

from mathutils import Vector, Quaternion
from mathutils.bvhtree import BVHTree


VERSION = 'V6_Continuous_Broadleaf_2026_12_01'
SEED = 6120117
UP = Vector((0, 0, 1))
# A prefix of this ordering covers both ends and the middle of the shoot.
ORDINAL_BY_RANK = (8, 0, 17, 4, 13, 2, 15, 6, 11, 1, 16, 3, 14, 5, 12, 7, 10, 9)
RANK_BY_ORDINAL = {ordinal: rank for rank, ordinal in enumerate(ORDINAL_BY_RANK)}


def _round(v):
    return [round(float(x), 5) for x in v]


def _driver(owner, prop, expression, env, variables, index=None):
    fc = owner.driver_add(prop) if index is None else owner.driver_add(prop, index)
    drv = fc.driver
    drv.type = 'SCRIPTED'
    while drv.variables:
        drv.variables.remove(drv.variables[0])
    for name, key in variables.items():
        var = drv.variables.new(); var.name = name; var.type = 'SINGLE_PROP'
        var.targets[0].id = env; var.targets[0].data_path = '["%s"]' % key
    drv.expression = expression


def _mesh(bpy, name, vs, fs, col, materials, indices=None, parent=None):
    me = bpy.data.meshes.new(name + '_Mesh'); me.from_pydata(vs, [], fs); me.update()
    for material in materials:
        me.materials.append(material)
    for i, polygon in enumerate(me.polygons):
        polygon.use_smooth = True
        if indices is not None:
            polygon.material_index = indices[i]
    ob = bpy.data.objects.new(name, me); col.objects.link(ob); ob.parent = parent
    ob['made_for_project'] = 'V6 original procedural botanical geometry'
    ob['v6_generated_foliage'] = True
    return ob


def _bezier(points, t):
    a, b, c, d = points; u = 1 - t
    return a * u**3 + b * (3*u*u*t) + c * (3*u*t*t) + d * t**3


def _curve(points, steps):
    return [_bezier(points, i / steps) for i in range(steps + 1)]


def _tube(vs, fs, points, radii, sides=6):
    off = len(vs); previous = None
    for i, point in enumerate(points):
        axis = (points[min(i+1, len(points)-1)] - points[max(0, i-1)]).normalized()
        if previous is None:
            u = axis.cross(UP if abs(axis.z) < .94 else Vector((1,0,0)))
        else:
            u = previous - axis * previous.dot(axis)
            if u.length < .01:
                u = axis.cross(Vector((0,1,0)))
        u.normalize(); v = axis.cross(u); previous = u
        for j in range(sides):
            a = math.tau*j/sides
            vs.append(tuple(point + radii[i]*(u*math.cos(a)+v*math.sin(a))))
    for i in range(len(points)-1):
        for j in range(sides):
            a = off + i*sides+j; b = off+i*sides+(j+1)%sides
            fs.append((a,b,b+sides,a+sides))
    fs.extend((tuple(off+j for j in reversed(range(sides))),
               tuple(off+(len(points)-1)*sides+j for j in range(sides))))


def _domains():
    """11 broad outer, 7 connecting middle, 3 top, 11 descending inner patches."""
    domains = []
    for i in range(11):
        a = math.tau*i/11 + .16
        r = (11.4,11.8,11.2,12.7,11.6,12.0,12.8,13.0,11.3,11.5,12.1)[i]
        domains.append({'centre':Vector((r*math.cos(a),r*math.sin(a),21.5+.48*(i%3))),
                        'extent':Vector((5.35 if i%3==0 else 4.95,4.55,4.30)),
                        'type':'outer','angle':a,'role':2})
    for i in range(7):
        a = math.tau*i/7 + .48; r = 6.25 + .5*math.sin(i*1.7)
        domains.append({'centre':Vector((r*math.cos(a),r*math.sin(a),26.05+.42*math.sin(i*1.3))),
                        'extent':Vector((5.45,4.8,4.45)),
                        'type':'middle','angle':a,'role':1})
    for i, xyz in enumerate(((-2.9,1.5,30.0),(3.3,1.7,29.8),(0,-3.0,30.25))):
        domains.append({'centre':Vector(xyz),'extent':Vector((4.30,3.95,3.45)),
                        'type':'top','angle':i*math.tau/3+.2,'role':2})
    for i in range(11):
        a = math.tau*i/11 + .20
        r = 5.45 + .45*math.sin(i*1.7)
        domains.append({'centre':Vector((r*math.cos(a),r*math.sin(a),16.9+.48*math.sin(i*1.5))),
                        'extent':Vector((3.5,3.2,4.15)),
                        'type':'collar','angle':a,'role':3})
    return domains


def _wood_bvh(bpy, objects):
    vs, fs = [], []; deps = bpy.context.evaluated_depsgraph_get()
    for ob in objects:
        ev = ob.evaluated_get(deps); me = ev.to_mesh(); off = len(vs)
        vs.extend(ev.matrix_world @ v.co for v in me.vertices)
        fs.extend(tuple(off+i for i in face.vertices) for face in me.polygons)
        ev.to_mesh_clear()
    return BVHTree.FromPolygons(vs, fs)


def _house_clearance(bpy):
    # Local +Y is the rear; negative Y contains windows and balcony frontage.
    # Additional leaf-length margin protects the whole blade, not only its base.
    rows = []
    for name in ['Treehouse_Bay_%02d' % i for i in range(4)]:
        ob = bpy.data.objects.get(name)
        if ob:
            rows.append((name, ob.matrix_world.inverted()))
    def blocked(point):
        for name, inv in rows:
            p = inv @ point
            if abs(p.x) < 2.35 and -4.4 < p.y < 1.85 and -.5 < p.z < 4.20:
                return True
        return False
    return blocked, [name for name, _ in rows]


class LeafBatch:
    def __init__(self):
        self.vertices=[]; self.faces=[]; self.materials=[]; self.ids=[]; self.groups=[]
        self.roles=[]; self.ranks=[]; self.centres=[]; self.bases=[]; self.uv=[]
        self.autumn=[]; self.winter=[]; self.windx=[]; self.windy=[]
        self.count=0; self.omitted=0; self.lengths=[]; self.thicknesses=[]

    def add(self, base, direction, normal, length, width, mat, leaf_id, group, role, rank):
        direction.normalize(); side = normal.cross(direction)
        if side.length < .01:
            side = UP.cross(direction)
        if side.length < .01:
            side = Vector((1,0,0))
        side.normalize(); normal = direction.cross(side).normalized()
        # Small thin broadleaf: broad shoulders and a restrained lifted tip.
        outline=((0,0),(.24,.78),(.64,.94),(1,0),(.64,-.94),(.24,-.78))
        points=[]
        for t,w in outline:
            bend = length*(.045*t*t-.014*t) + width*.025*abs(w)
            points.append(base+direction*(t*length)+side*(w*width)+normal*bend)
        thickness = max(.0042,min(.0105,length*.011))
        centre=base+direction*(length*.50)+normal*(length*.008)
        points.extend((centre+normal*thickness*.65,centre-normal*thickness*.35))
        off=len(self.vertices)
        uvs=[(t,.5+w*.5) for t,w in outline]+[(.5,.5),(.5,.5)]
        for i,p in enumerate(points):
            self.vertices.append(tuple(p)); self.centres.append(tuple(centre));self.bases.append(tuple(base));self.uv.append(uvs[i])
            # Seasonal silhouette stays continuous; only a minority of leaves
            # changes size locally. Winter is not falsely certified deciduous.
            self.autumn.append(tuple(base+(p-base)*(.83 if leaf_id%11==0 else 1)))
            self.winter.append(tuple(base+(p-base)*(.91 if leaf_id%13==0 else 1)))
            t=max(0,min(1,(p-base).dot(direction)/length))
            flutter=.018*t*t*(.78+.22*math.sin(leaf_id*2.39996323))
            self.windx.append(tuple(p+Vector((flutter,0,0))));self.windy.append(tuple(p+Vector((0,flutter,0))))
        for j in range(6):
            nxt=(j+1)%6
            self.faces.extend(((off+j,off+6,off+nxt),(off+j,off+nxt,off+7)))
            self.materials.extend((mat,mat));self.ids.extend((leaf_id,leaf_id))
            self.groups.extend((group,group));self.roles.extend((role,role));self.ranks.extend((rank,rank))
        self.count+=1;self.lengths.append(length);self.thicknesses.append(thickness)

    def object(self,bpy,name,col,mats,env,index,parent):
        ob=_mesh(bpy,name,self.vertices,self.faces,col,mats,self.materials,parent)
        ob['v5_leaf_count']=self.count;ob['solid_leaves']=self.count;ob['v5_crown_index']=index
        ob['v6_coverage_patch']=index;ob['v6_continuous_canopy']=True
        ob['v6_lod_contract']='18 leaves/group before clearance; balanced rank; collar role3 must retain >=50% on mobile; closed8v12tri blades.'
        ob['v5_lod_attribute_space']='POINT leaf bases and centres are local coordinates; stable FACE IDs.'
        for n, vals in [('v5_leaf_id',self.ids),('v5_leaf_group',self.groups),('v5_leaf_role',self.roles),('v6_leaf_rank',self.ranks)]:
            attr=ob.data.attributes.new(n,'INT','FACE');attr.data.foreach_set('value',vals)
        for n, vals in [('v5_leaf_center',self.centres),('v5_leaf_base',self.bases)]:
            attr=ob.data.attributes.new(n,'FLOAT_VECTOR','POINT');attr.data.foreach_set('vector',array('f',(v for point in vals for v in point)))
        uv=ob.data.uv_layers.new(name='V6_LeafUV')
        uv.data.foreach_set('uv',array('f',(v for loop in ob.data.loops for v in self.uv[loop.vertex_index])))
        ob.shape_key_add(name='Basis',from_mix=False)
        phase='.%.3d' % ((index*71+173)%999)
        for n,vals,expr,variables in [
            ('V6_Autumn_Leaf_Size',self.autumn,'max(0,1-abs(4*s-2))',{'s':'season_phase'}),
            ('V6_Winter_Leaf_Size',self.winter,'max(0,1-abs(4*s-3))',{'s':'season_phase'}),
            ('V6_Leaf_Breeze_X',self.windx,'min(2,max(0,w))*sin(frame*.019+'+phase+')*cos(d*.01745329252)',{'w':'wind_strength','d':'wind_direction'}),
            ('V6_Leaf_Breeze_Y',self.windy,'min(2,max(0,w))*sin(frame*.019+'+phase+')*sin(d*.01745329252)',{'w':'wind_strength','d':'wind_direction'}),
        ]:
            key=ob.shape_key_add(name=n,from_mix=False);key.data.foreach_set('co',array('f',(v for point in vals for v in point)))
            if 'Breeze' in n:key.slider_min,key.slider_max=-2,2
            _driver(key,'value',expr,env,variables)
        _split_one_leaf_mesh(ob)
        return ob


def _split_one_leaf_mesh(ob):
    """Retain a thin blade's top/bottom shading boundary at its physical rim.

    The eight vertices remain shared and the leaf remains watertight. Only
    corner normals differ between the upper and lower faces. Averaging those
    opposing normals at the rim would falsely shade a paper-thin blade like a
    swollen succulent. Gentle analytic normals instead follow the midrib.
    """
    me=ob.data
    source=me.shape_keys.key_blocks['Basis'].data if me.shape_keys else me.vertices
    positions=[v.co.copy() for v in source]
    top=[]
    outline=((0,0),(.24,.78),(.64,.94),(1,0),(.64,-.94),(.24,-.78),(.5,0),(.5,0))
    for off in range(0,len(positions),8):
        if off+7>=len(positions):raise RuntimeError('V6 closed leaf no longer has eight vertices: '+ob.name)
        axis=(positions[off+3]-positions[off]).normalized()
        side=(positions[off+2]-positions[off+4]).normalized()
        normal=axis.cross(side).normalized()
        # Raised middle is unambiguous even when a shoot droops below a branch.
        if normal.dot(positions[off+6]-positions[off+7])<0:normal.negate()
        for t,w in outline:
            top.append((normal-axis*(.09*t-.014)+side*(.035*w)).normalized())
    normals=[]
    for polygon in me.polygons:
        sign=1 if polygon.index%2==0 else -1
        for vi in polygon.vertices:normals.append(tuple(top[vi]*sign))
    me.normals_split_custom_set(normals)
    ob['v6_thin_blade_split_normals']=True
    return {'object':ob.name,'leaf_count':int(ob.get('v5_leaf_count',0)),
            'loops':len(normals),'closed_geometry_preserved':True,
            'method':'Separate top and bottom corner normals with gentle midrib curvature; no averaged opposing rim normals.'}


def apply_split_leaf_normals(bpy):
    """Focused normal-only upgrade for an already generated V6 canopy.

    Useful when the caller integrated an earlier module revision. Does not
    save, render, export, change any vertex or replace the native shape keys.
    """
    rows=[_split_one_leaf_mesh(ob) for ob in bpy.context.scene.objects
          if ob.type=='MESH' and ob.name.startswith('V6_CrownLeaves_')]
    return {'version':'V6','status':'applied','leaf_meshes':len(rows),
            'leaves':sum(r['leaf_count'] for r in rows),'objects':rows,
            'geometry_mutated':False,'master_saved_by_module':False}


def apply_coverage_finish(bpy):
    """Broaden existing blades after the first V6 production image.

    That image revealed feathered silhouettes and under-covered primary forks.
    This is an all-around, topology-preserving increase of leaf area, with a
    stronger treatment of the inner/collar leaves. Leaf bases, real stem joints,
    stable IDs, UVs, leaf counts, shape-key names and animation links are kept.
    The blade stays physically thin; its thickness is not multiplied by width.

    This callable also upgrades an already-saved earlier V6 integration. It
    never saves, renders or exports. Subsequent calls are idempotent.
    """
    scene=bpy.context.scene;finish_version='V6_Coverage_Finish_A'
    if scene.get('V6_Coverage_Finish')==finish_version:
        return {'version':'V6','status':'already_applied','master_saved_by_module':False}
    scene.frame_set(1);bpy.context.view_layer.update()
    blocked,_=_house_clearance(bpy);rows=[];house_limited=0
    for ob in sorted([o for o in scene.objects if o.type=='MESH' and o.name.startswith('V6_CrownLeaves_')],key=lambda o:o.name):
        me=ob.data;keys=me.shape_keys.key_blocks if me.shape_keys else None
        if not keys or 'Basis' not in keys:raise RuntimeError('V6 native leaf keys missing: '+ob.name)
        originals={key.name:[p.co.copy() for p in key.data] for key in keys}
        basis=originals['Basis'];updated={name:[v.copy() for v in vv] for name,vv in originals.items()}
        centres=[];limited=0;ratios=[]
        roles=me.attributes['v5_leaf_role'];matrix=ob.matrix_world.copy()
        for off in range(0,len(basis),8):
            base=basis[off].copy();axis=(basis[off+3]-base).normalized()
            side=(basis[off+2]-basis[off+4]).normalized();side=(side-axis*side.dot(axis)).normalized()
            normal=axis.cross(side).normalized()
            role=roles.data[(off//8)*12].value
            long_scale,wide_scale=(1.48,1.82) if role in (0,3) else (1.38,1.68)
            def scaled(point,amount=1.0):
                delta=point-base
                return base+axis*(delta.dot(axis)*(1+(long_scale-1)*amount))+side*(delta.dot(side)*(1+(wide_scale-1)*amount))+normal*delta.dot(normal)
            amount=1.0
            # A longer blade must not consume the previously reserved roof,
            # window or balcony view clearance. Back off only affected blades.
            if any(blocked(matrix@scaled(basis[off+i])) for i in range(8)):
                limited+=1;lo,hi=0.0,1.0
                for _ in range(8):
                    mid=(lo+hi)*.5
                    if any(blocked(matrix@scaled(basis[off+i],mid)) for i in range(8)):hi=mid
                    else:lo=mid
                amount=lo
            for name,points in originals.items():
                if 'Breeze' in name:continue
                for i in range(8):updated[name][off+i]=scaled(points[off+i],amount)
            new_basis=updated['Basis'];centre=(new_basis[off+6]+new_basis[off+7])*.5
            centres.extend([tuple(centre)]*8)
            for name,points in originals.items():
                if 'Breeze' not in name:continue
                for i in range(8):updated[name][off+i]=new_basis[off+i]+(points[off+i]-basis[off+i])
            ratios.append((1+(long_scale-1)*amount)*(1+(wide_scale-1)*amount))
        for name,points in updated.items():
            keys[name].data.foreach_set('co',array('f',(v for p in points for v in p)))
        me.vertices.foreach_set('co',array('f',(v for p in updated['Basis'] for v in p)))
        me.attributes['v5_leaf_center'].data.foreach_set('vector',array('f',(v for p in centres for v in p)))
        _split_one_leaf_mesh(ob)
        ob['v6_coverage_finish']=finish_version
        before_world=[matrix@v for v in basis];after_world=[matrix@v for v in updated['Basis']]
        rows.append({'object':ob.name,'patch_role':ob.get('v6_patch_role','unknown'),'leaf_count':int(ob.get('v5_leaf_count',0)),
                     'leaf_area_multiplier_average':round(sum(ratios)/len(ratios),4),
                     'house_clearance_limited_blades':limited,
                     'previous_world_bounds_m':[_round([min(v[i] for v in before_world) for i in range(3)]),_round([max(v[i] for v in before_world) for i in range(3)])],
                     'final_world_bounds_m':[_round([min(v[i] for v in after_world) for i in range(3)]),_round([max(v[i] for v in after_world) for i in range(3)])]})
        house_limited+=limited
    scene['V6_Coverage_Finish']=finish_version;bpy.context.view_layer.update()
    return {'version':'V6','build_version':finish_version,'status':'applied',
            'reason':'Actual first V6 hero showed wispy silhouettes and too much exposed primary wood.',
            'scope':'All32canopy patches, all viewing directions; no camera-facing concealment.',
            'blade_length_multiplier':{'inner_and_collar':1.48,'middle_and_silhouette':1.38},
            'blade_width_multiplier':{'inner_and_collar':1.82,'middle_and_silhouette':1.68},
            'blade_area_multiplier_before_clearance':{'inner_and_collar':2.6936,'middle_and_silhouette':2.3184},
            'leaf_meshes':len(rows),'leaves':sum(r['leaf_count'] for r in rows),'house_clearance_limited_blades':house_limited,
            'leaf_count_changed':False,'leaf_bases_changed':False,'stem_geometry_changed':False,'closed_topology_changed':False,
            'new_spheres_or_shells':0,'new_objects':0,'midrib_thickness_multiplier':1.0,
            'native_shape_keys_preserved':True,'split_blade_normals_refreshed':True,'objects':rows,
            'master_saved_by_module':False,'rendered_by_module':False}


def _materials(bpy,env):
    # Existing seasonal RGB drivers and the surface-orientation frost network
    # remain. New restrained UV veins read only on close leaf geometry.
    palettes={
      'Leaf_Main':((.135,.325,.135),(.105,.290,.120),(.175,.285,.105),(.095,.235,.155)),
      'Leaf_Light':((.245,.440,.195),(.205,.385,.160),(.295,.375,.150),(.175,.310,.200)),
      'Leaf_Shade':((.065,.210,.090),(.050,.185,.082),(.105,.200,.085),(.055,.165,.110)),
    }
    weights=('(max(0,1-4*s)+max(0,4*s-3))','max(0,1-abs(4*s-1))','max(0,1-abs(4*s-2))','max(0,1-abs(4*s-3))')
    records=[]
    for name, colors in palettes.items():
        mat=bpy.data.materials[name];nt=mat.node_tree
        bsdf=next((n for n in nt.nodes if n.type=='BSDF_PRINCIPLED' and 'frost' not in (n.name+n.label).lower()),None)
        if not bsdf:raise RuntimeError('Missing original leaf BSDF: '+name)
        palette=nt.nodes.get('V5_Authored_Palette') or nt.nodes.new('ShaderNodeRGB');palette.name='V5_Authored_Palette'
        palette.outputs[0].default_value=(*colors[1],1)
        for channel in range(3):
            _driver(palette.outputs[0],'default_value','+'.join('%.6f*%s'%(c[channel],w) for c,w in zip(colors,weights)),env,{'s':'season_phase'},channel)
        mat.diffuse_color=(*colors[1],1)
        bsdf.inputs['Roughness'].default_value=.76
        if 'IOR' in bsdf.inputs:bsdf.inputs['IOR'].default_value=1.38
        if 'Specular IOR Level' in bsdf.inputs:bsdf.inputs['Specular IOR Level'].default_value=.22
        if 'Subsurface Weight' in bsdf.inputs:bsdf.inputs['Subsurface Weight'].default_value=.035
        if 'Subsurface Radius' in bsdf.inputs:bsdf.inputs['Subsurface Radius'].default_value=(.12,.20,.08)
        if 'Coat Weight' in bsdf.inputs:bsdf.inputs['Coat Weight'].default_value=0
        for n in nt.nodes:
            if n.type=='BUMP':n.inputs['Strength'].default_value=.025;n.inputs['Distance'].default_value=.002
        uv=nt.nodes.new('ShaderNodeUVMap');uv.name='V6_LeafUV';uv.uv_map='V6_LeafUV';uv.location=(-720,230)
        separate=nt.nodes.new('ShaderNodeSeparateXYZ');separate.location=(-550,230);nt.links.new(uv.outputs['UV'],separate.inputs[0])
        sub=nt.nodes.new('ShaderNodeMath');sub.operation='SUBTRACT';sub.inputs[1].default_value=.5;sub.location=(-390,230);nt.links.new(separate.outputs['Y'],sub.inputs[0])
        absolute=nt.nodes.new('ShaderNodeMath');absolute.operation='ABSOLUTE';absolute.location=(-240,230);nt.links.new(sub.outputs[0],absolute.inputs[0])
        vein=nt.nodes.new('ShaderNodeMath');vein.operation='LESS_THAN';vein.inputs[1].default_value=.012;vein.location=(-90,230);nt.links.new(absolute.outputs[0],vein.inputs[0])
        amount=nt.nodes.new('ShaderNodeMath');amount.operation='MULTIPLY';amount.inputs[1].default_value=.095;amount.location=(70,230);nt.links.new(vein.outputs[0],amount.inputs[0])
        tint=nt.nodes.new('ShaderNodeMixRGB');tint.blend_type='MULTIPLY';tint.name='V6_Restrained_Midrib';tint.location=(240,200);tint.inputs[2].default_value=(.65,.79,.55,1)
        nt.links.new(amount.outputs[0],tint.inputs[0]);nt.links.new(palette.outputs[0],tint.inputs[1])
        for link in list(bsdf.inputs['Base Color'].links):nt.links.remove(link)
        nt.links.new(tint.outputs[0],bsdf.inputs['Base Color'])
        records.append({'material':name,'summer_linear_rgb':list(colors[1]),'roughness':.76,'ior':1.38,'thin_blade_mid_rib':'UV mapped native, restrained 9.5% multiply; seasonal/frost network retained'})
    wood=bpy.data.materials.get('V5_Crown_Wood') or bpy.data.materials['Bark_Main']
    return [bpy.data.materials[n] for n in palettes],wood,records


def _make_patch(bpy,index,domain,assembly,wood_bvh,foliage,structure,mats,wood,env,leaf_id,group_id,blocked):
    centre=domain['centre'];extent=domain['extent'];angle=domain['angle'];kind=domain['type']
    radial=Vector((math.cos(angle),math.sin(angle),0));tangent=Vector((-radial.y,radial.x,0))
    growth=centre-radial*(1.35 if kind!='collar' else .7)-UP*.50
    hit,normal,_,dist=wood_bvh.find_nearest(growth)
    if hit is None:raise RuntimeError('No physical wood for V6 canopy patch %d'%index)
    start=hit-normal*.12
    vs,fs=[],[];length=(growth-start).length
    support_radius=min(.18,max(.075,length*.035))
    _tube(vs,fs,[start,start.lerp(growth,.45)+UP*.10,growth],[support_radius,support_radius*.75,.062],7)
    support=_mesh(bpy,'V6_CrownSupport_%02d'%index,vs,fs,structure,[wood],parent=assembly)
    support['v6_patch_index']=index
    guide=bpy.data.objects.new('V6_CrownWind_%02d'%index,None);foliage.objects.link(guide);guide.parent=assembly;guide.location=growth
    guide.empty_display_size=.18;guide['v6_generated_foliage']=True
    phase=index*.73
    _driver(guide,'rotation_euler','min(2,max(0,w))*.004*sin(frame*.014+%.5f)*sin(d*.01745329252)'%phase,env,{'w':'wind_strength','d':'wind_direction'},0)
    _driver(guide,'rotation_euler','min(2,max(0,w))*.004*sin(frame*.014+%.5f)*cos(d*.01745329252)'%phase,env,{'w':'wind_strength','d':'wind_direction'},1)
    local=centre-growth;rng=random.Random(SEED+index*3571)
    bv,bf=[],[];batch=LeafBatch();first_id=leaf_id;first_group=group_id
    leader=[Vector(),local*.5,local+UP*.28]
    _tube(bv,bf,leader,[.068,.052,.025],7)
    spray_count=0;omitted_sprays=0
    for arm in range(8):
        # A volumetric whorl with unequal vertical levels, never a horizontal
        # radial leaf disk. Its two upward arms connect neighbouring layers.
        phi=arm*2.3999632297+.37*(index%3)
        zz=(-.80,-.33,.18,.68,-.60,.42,-.08,.90)[arm]
        rr=math.sqrt(max(.12,1-zz*zz))
        endpoint=local+radial*(math.cos(phi)*extent.x*rr*.76)+tangent*(math.sin(phi)*extent.y*rr*.79)+UP*(zz*extent.z*.78)
        node=leader[1].lerp(leader[2],.12+.10*arm)
        controls=(node,node.lerp(endpoint,.31)+UP*.13,node.lerp(endpoint,.72)+UP*.10,endpoint)
        arm_points=_curve(controls,5)
        _tube(bv,bf,arm_points,[.060,.050,.037,.025,.016,.007],6)
        for shoot in range(8):
            t=.18+shoot*.105
            origin=_bezier(controls,t)
            forward=(_bezier(controls,min(.999,t+.018))-origin).normalized()
            across=UP.cross(forward)
            if across.length<.1:across=tangent.copy()
            across.normalize()
            sign=-1 if shoot%2 else 1
            out=(forward*.38+across*sign*.86+UP*((-.55,.08,.53,-.19,.35,-.42,.64,-.04)[(shoot+arm)%8])).normalized()
            twig_length=rng.uniform(1.20,1.85)*(1.12 if kind=='outer' else 1.0)
            end=origin+out*twig_length
            if kind=='collar':end.z-=.45+.40*((shoot+arm)%3)/2
            tw=(origin,origin.lerp(end,.30)+UP*.07,origin.lerp(end,.69)+UP*.05,end)
            twig_points=_curve(tw,4)
            if any(blocked(p+growth) for p in twig_points):
                omitted_sprays+=1;group_id+=1;continue
            _tube(bv,bf,twig_points,[.014,.012,.009,.006,.0027],5)
            spray_count+=1
            for ordinal in range(18):
                s=.11+ordinal*.0495;position=_bezier(tw,s)
                stem=(_bezier(tw,min(.999,s+.012))-position).normalized()
                across=UP.cross(stem)
                if across.length<.05:across=tangent.copy()
                across.normalize()
                # Alternate broad blades while breaking the repeated paired
                # frond pattern through controlled pitch, roll and phyllotaxy.
                side_sign=-1 if ordinal%2 else 1
                elevation=.29*math.sin(ordinal*2.399963+arm*.71)+rng.uniform(-.18,.18)
                direction=(stem*.32+across*side_sign*.87+UP*elevation).normalized()
                normal=(UP*.78+radial*.24+Vector((rng.uniform(-.37,.37),rng.uniform(-.37,.37),rng.uniform(-.10,.15)))).normalized()
                length=rng.uniform(.59,.88)*(1.05 if kind=='outer' else .96 if kind=='top' else 1)
                length*=.91+.10*math.sin(ordinal*.70+arm)
                width=length*rng.uniform(.31,.41)
                # Whole-blade house clearances include its tip and midrib.
                if any(blocked(p) for p in (position+growth,position+growth+direction*length,position+growth+direction*length*.5)):
                    batch.omitted+=1;leaf_id+=1;continue
                world=position+growth
                material=1 if world.z>centre.z+extent.z*.25 else 2 if world.z<centre.z-extent.z*.32 else 0
                # Small within-patch colour variation remains coherent.
                if ordinal%11==0 and material==0:material=1
                role=3 if kind=='collar' else 2 if (shoot>=6 or kind=='top') else 0 if shoot<=1 else 1
                batch.add(position,direction,normal,length,width,material,leaf_id,group_id,role,RANK_BY_ORDINAL[ordinal])
                leaf_id+=1
            group_id+=1
    branches=_mesh(bpy,'V6_CrownBranches_%02d'%index,bv,bf,foliage,[wood],parent=guide)
    branches['v6_patch_index']=index;branches['v5_crown_index']=index
    branches['v6_semantics']='8 small limbs and attached tapered leaf shoots; entire patch moves around a physical wood junction.'
    leaves=batch.object(bpy,'V6_CrownLeaves_%02d'%index,foliage,mats,env,index,guide)
    leaves['v6_patch_role']=kind
    lo=[min(v[i] for v in batch.vertices)+growth[i] for i in range(3)]
    hi=[max(v[i] for v in batch.vertices)+growth[i] for i in range(3)]
    return leaf_id,group_id,{'patch':index,'role':kind,'centre_m':_round(centre),'design_extent_m':_round(extent),
      'bounds_at_rest_m':[_round(lo),_round(hi)],'support_anchor_m':_round(start),'wind_pivot_m':_round(growth),
      'leaves':batch.count,'leaf_id_range':[first_id,leaf_id-1],'group_id_range':[first_group,group_id-1],
      'shoot_groups':spray_count,'house_clearance_omitted_sprays':omitted_sprays,'house_clearance_omitted_leaves':batch.omitted,
      'leaf_length_range_m':[round(min(batch.lengths),4),round(max(batch.lengths),4)],
      'leaf_midrib_thickness_range_m':[round(min(batch.thicknesses),5),round(max(batch.thicknesses),5)],
      'leaf_triangles':batch.count*12,'stem_polygons':len(bf),
      'objects':[support.name,guide.name,branches.name,leaves.name]}


def apply(bpy,root=None):
    scene=bpy.context.scene
    if scene.get('V6_Foliage_Version')==VERSION:
        return {'version':VERSION,'status':'already_applied','master_saved_by_module':False}
    scene.frame_set(1);bpy.context.view_layer.update()
    env=bpy.data.objects['ENV_Control'];foliage=bpy.data.collections['TREE_FOLIAGE'];structure=bpy.data.collections['TREE_STRUCTURE']
    main=bpy.data.objects['SkyTree_MainTrunk_Hollow']
    old=[o for o in scene.objects if o.name.startswith(('V5_CrownLeaves_','V5_TerminalLeaves'))]
    old_count=sum(int(o.get('v5_leaf_count',0)) for o in old)
    removed=[o.name for o in old]
    for ob in old:
        data=ob.data;bpy.data.objects.remove(ob,do_unlink=True)
        if data.users==0:bpy.data.meshes.remove(data)
    # Existing crown wood and its lamp parent relationships remain intact.
    # Fresh supports attach directly to the actual unified main wood.
    wood_bvh=_wood_bvh(bpy,[main]);blocked,houses=_house_clearance(bpy)
    mats,wood,material_records=_materials(bpy,env)
    assembly=bpy.data.objects.new('V6_Continuous_Canopy',None);foliage.objects.link(assembly);assembly.empty_display_size=.35
    assembly['v6_generated_foliage']=True;assembly['v6_semantics']='Continuous native botanical crown: outer / middle / top / lower collar; no shell fillers.'
    rows=[];leaf_id=600000;group_id=60000
    for index,domain in enumerate(_domains()):
        leaf_id,group_id,row=_make_patch(bpy,index,domain,assembly,wood_bvh,foliage,structure,mats,wood,env,leaf_id,group_id,blocked)
        rows.append(row)
    leaves=sum(r['leaves'] for r in rows)
    scene['V6_Foliage_Version']=VERSION;scene['V6_Canopy_Leaf_Count']=leaves
    scene['V6_Foliage_Design']='Authorised original dense broadleaf adaptation; continuous collar to large trunk forks; films do not establish this detailed botanical layout.'
    bpy.context.view_layer.update()
    coverage_finish=apply_coverage_finish(bpy)
    return {'version':'V6','build_version':VERSION,'status':'applied','evidence_level':'authorised original project design extension',
      'module':'scripts/v6/refine_foliage_v6.py','old_leaf_count':old_count,'old_leaf_objects_removed':removed,
      'new_leaf_count':leaves,'leaf_count_ratio':round(leaves/old_count,3),'closed_leaf_vertices':8,'closed_leaf_triangles':12,
      'new_leaf_triangles':leaves*12,'patch_count':len(rows),'patch_layers':{'outer':11,'middle':7,'top':3,'collar':11},
      'patches':rows,'material_changes':material_records,'house_clearance_roots':houses,'coverage_finish':coverage_finish,
      'lod_contract':{'FACE_INT':['v5_leaf_id','v5_leaf_group','v5_leaf_role','v6_leaf_rank'],
        'POINT_FLOAT_VECTOR':['v5_leaf_center','v5_leaf_base'],'UV':'V6_LeafUV',
        'role_semantics':{'0':'inner','1':'middle','2':'silhouette or tip','3':'lower branch collar / coverage priority'},
        'leaves_per_group_before_clearance':18,'ordinal_by_rank':list(ORDINAL_BY_RANK),
        'mobile_advice':'per-group ceil(n*.42), collar at least ceil(n*.50); leaf scale1.47 about its base; preserve all32patches; do not delete arbitrary triangles',
        'standard_advice':'per-group ceil(n*.64), scale1.23','high_advice':'per-group ceil(n*.83), scale1.08','ultra_advice':'all leaves, native size'},
      'native_controls':{'season':'existing seasonal RGB/frost plus restrained local leaf-size shape keys','wind':'native simple-expression pivot rotation and leaf-tip shape keys; no Python handlers'},
      'preserved':['unified main trunk and roots','all old structural crown supports and their special-light parents','house geometry and windows','door, interior and ground routes','all original environment presets and timelines'],
      'design_notes':['The low collar reaches toward the trunk forks; foliage does not grow indiscriminately across the door or roots.',
        'Leaves and tapered stems have genuine geometry and backs; no hidden opaque spheres, screenshot cards, billboard crowns or imported assets.',
        'Fine stem intersections inside wood are intentional botanical joints. This construction report is not an all-object collision certificate or hardware FPS measurement.'],
      'master_saved_by_module':False,'rendered_by_module':False}
