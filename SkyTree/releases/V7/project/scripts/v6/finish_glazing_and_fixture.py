"""Make existing windows actually transmissive and centre the pendant light.

This is a small native material/fixture completion; no new wall openings or
lighting fixture design is asserted to be official film evidence.
"""
import bpy, math
from mathutils import Vector, Matrix


def apply():
    added=[]
    throw=bpy.data.objects.get('V6_Sofa_Woven_Throw')
    if throw:
        # Follow the top and the rounded front/back of the actual timber arm,
        # with the inner end resting on the adjacent seat instead of hovering.
        profile=[(0,1.27,1.148),(.16,1.37,1.259),(.30,1.42,1.371),(.44,1.52,1.412),(.58,1.61,1.412),(.74,1.72,1.387),(.88,1.79,1.24),(1,1.87,.966)]
        for j in range(15):
            t=j/14
            for k in range(len(profile)-1):
                if profile[k][0]<=t<=profile[k+1][0]:
                    f=(t-profile[k][0])/(profile[k+1][0]-profile[k][0]);yy=profile[k][1]*(1-f)+profile[k+1][1]*f;zz=profile[k][2]*(1-f)+profile[k+1][2]*f;break
            for i in range(23):
                u=i/22;fold=.003*(1+math.sin(u*math.pi*3))+.001*math.sin(t*math.pi)
                throw.data.vertices[j*23+i].co=(-2.40+u*.95,yy,zz+fold)
        throw.data.update()
    if throw and len(throw.data.materials)==1:
        throw.data.materials.append(bpy.data.materials['V6_Linen_Flax'])
        throw.data.materials.append(bpy.data.materials['V6_Linen_Sage'])
        for p in throw.data.polygons:
            j,i=divmod(p.index,22);p.material_index=(i//4+2*(j//4))%3
        throw['v6_role']='Three-color original patchwork throw, real draped mesh; material patches survive GLB export.'
    if 'V6_Rug_Woven_Diamond_Border' not in bpy.data.objects:
        verts=[];faces=[]
        for j in range(32):
            a=j*math.tau/32;c=Vector((-.35+.91*math.cos(a),.75+1.06*math.sin(a),.663))
            u=Vector((math.cos(a),math.sin(a),0));v=Vector((-math.sin(a),math.cos(a),0))
            start=len(verts)
            verts.extend([c+u*.023,c+v*.044,c-u*.023,c-v*.044])
            faces.append((start,start+1,start+2,start+3))
        me=bpy.data.meshes.new('V6_Rug_Woven_Diamond_Border');me.from_pydata(verts,[],faces);me.materials.append(bpy.data.materials['V6_Linen_Flax']);me.update()
        border=bpy.data.objects.new(me.name,me);bpy.data.collections['INTERIOR'].objects.link(border)
        border['v6_detail_tier']=1;border['v6_role']='Original woven border above the existing rug; no extra floor obstacle.'
        border.modifiers.new('Woven thread thickness','SOLIDIFY').thickness=.0015
        added.append(border.name)
    if 'V6_Window03_Linen_Curtain_-1' not in bpy.data.objects:
        rotation=Matrix.Rotation((.82+.77)*math.pi,4,'Z')
        sources=[o for o in bpy.data.collections['INTERIOR'].all_objects if o.name.startswith(('V6_Window01_','V6_Curtain_Rod_Bracket_','V6_Curtain_Ring_'))]
        for source in sources:
            new=source.copy();new.data=source.data
            new.name=source.name.replace('V6_Window01_','V6_Window03_').replace('V6_Curtain_','V6_Window03_Curtain_')
            bpy.data.collections['INTERIOR'].objects.link(new);new.matrix_world=rotation@source.matrix_world
            new['v6_role']='Second supported linen curtain at the living-area window';added.append(new.name)
    m=bpy.data.materials.get('Window_Blue')
    if m:
        m.use_nodes=True;m.diffuse_color=(.66,.81,.76,.30);m['v6_material_family']='glass'
        nt=m.node_tree;nt.nodes.clear()
        out=nt.nodes.new('ShaderNodeOutputMaterial');bs=nt.nodes.new('ShaderNodeBsdfPrincipled')
        bs.inputs['Base Color'].default_value=(.82,.93,.89,1)
        bs.inputs['Roughness'].default_value=.13;bs.inputs['IOR'].default_value=1.45
        bs.inputs['Transmission Weight'].default_value=.98
        nt.links.new(bs.outputs['BSDF'],out.inputs['Surface'])
        m['v6_authorship']='Clear slightly tinted native glazing; no blue opaque paint used as window glass.'
    ob=bpy.data.objects.get('Interior_Ceiling_Light')
    if ob:
        world=ob.matrix_world.copy();world.translation=Vector((0,0,4.23));ob.matrix_world=world
        ob['v6_runtime_light']=True
        ob['v6_role']='Practical light inside the actual pendant opening'
    return {'window_material':'Window_Blue','native_transmission':.98,'native_roughness':.13,
            'runtime_glass_scope':'Transparent glTF approximate pane; not native ray-traced refraction.',
            'ceiling_practical_world_position':[0,0,4.23],'added_living_window_curtain_objects':added,
            'textile_finish':'Three-color material patches on the existing draped throw and a 32-diamond woven rug border; original design.'}

