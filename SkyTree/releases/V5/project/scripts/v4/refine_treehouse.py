"""V4: build the four established treehouse bays as readable timber assemblies.

Same positions and footprints. Replace solid roof wedges and box-like facade
details by a roof shell, rafters, framed walls, continuous plank deck, joists,
main beams, braces and visible tree-bearing hardware. New joinery is a project
design extension, not a claim about a real building or the film floor plan.
"""
import math
from mathutils import Vector
from geometry_utils import mesh,box,beam,tube,arc_curve,world_bvh

def apply(bpy):
    col=bpy.data.collections['TREEHOUSE'];M=bpy.data.materials
    wood=world_bvh(bpy,bpy.data.objects['SkyTree_MainTrunk_Hollow'])
    scene=bpy.context.scene;scene.frame_set(1)
    report={'version':'V4','issue_ids':['HOUSE-01','HOUSE-02','HOUSE-03'],'bays':[],'evidence_level':'设计扩展 / 本项目制作','method_references':['M07','M08','M09'],'load_path':'deck boards > joists > main beams > angled braces and bearing hardware > living trunk','limitations':['Upper bays remain viewing-alcove shells; a continuous upper-storey circulation or official floor plan is not claimed.','The support geometry is an artistic construction model, not certified structural engineering.']}
    def group(name,parent):
        o=bpy.data.objects.new(name,None);col.objects.link(o);o.parent=parent;o.empty_display_size=.18;return o
    def cylinder_local(name,a,b,radius,mat,parent):return tube(bpy,name,[a,b],[radius,radius],col,mat,parent,12)
    def roof_slab(name,sign,y0,y1,t0,t1,thickness,parent,mat,offset=0):
        # t: eave 0 -> ridge 1, depth is vertical so fascia and shell align.
        x0=sign*1.61*(1-t0);x1=sign*1.61*(1-t1)
        z0=2.52+1.14*t0+offset;z1=2.52+1.14*t1+offset
        vs=[(x0,y0,z0),(x0,y1,z0),(x1,y1,z1),(x1,y0,z1),(x0,y0,z0-thickness),(x0,y1,z0-thickness),(x1,y1,z1-thickness),(x1,y0,z1-thickness)]
        fs=[(0,1,2,3),(7,6,5,4),(0,4,5,1),(1,5,6,2),(2,6,7,3),(3,7,4,0)]
        return mesh(bpy,name,vs,fs,col,[mat],parent=parent)
    for idx in range(4):
        root=bpy.data.objects['Treehouse_Bay_%02d'%idx]
        removed=[]
        for o in list(root.children_recursive):
            if o.name.startswith('Snow_Bay_Roof_'):continue
            removed.append(o.name);bpy.data.objects.remove(o,do_unlink=True)
        parts={label:group('V4_Bay_%02d_%s'%(idx,label),root) for label in ['Structure','Walls','Roof','Deck','Joinery','Details']}
        structural=parts['Structure'];walls=parts['Walls'];roof=parts['Roof'];deck=parts['Deck'];joints=parts['Joinery'];details=parts['Details']
        # Boards fit inside a rim frame; a single top level prevents little
        # ledges between balcony and room. Gaps are 8 mm, not broad cracks.
        for j in range(13):
            x=-1.44+j*.24
            box(bpy,'V4_Bay_%02d_DeckBoard_%02d'%(idx,j),(x,-.43,-.018),(.232,2.78,.11),col,'Wood_Light' if j%5==0 else 'Wood_Warm',deck,.012)
        for x in (-1.58,1.58):box(bpy,'V4_Bay_%02d_Rim_%s'%(idx,x),(x,-.43,-.18),(.16,2.96,.28),col,'Wood_Edge',structural)
        for y in (-1.88,1.02):box(bpy,'V4_Bay_%02d_CrossRim_%s'%(idx,y),(0,y,-.18),(3.32,.16,.28),col,'Wood_Edge',structural)
        for j,y in enumerate([-1.60,-.93,-.26,.41,.88]):box(bpy,'V4_Bay_%02d_Joist_%d'%(idx,j),(0,y,-.23),(3.0,.15,.24),col,'Wood_Warm',structural)
        # Actual ray-derived attachment points, including intentionally buried
        # pin ends. Beams stop outside bark and are carried by the pins.
        bpy.context.view_layer.update();inv=root.matrix_world.inverted();anchors=[]
        for side in (-1,1):
            local_probe=Vector((side*.99,5,-1.9));start=root.matrix_world@Vector((side*.99,-2.3,-1.9));direction=(root.matrix_world.to_3x3()@Vector((0,1,0))).normalized()
            hit,n,_,_=wood.ray_cast(start,direction,12)
            if hit is None:hit=root.matrix_world@Vector((side*.99,2.0,-1.9));n=-direction
            local_hit=inv@hit;out=local_hit-Vector((0,.15,0))
            beam_end=Vector((side*.99,-1.72,-.40))
            box(bpy,'V4_Bay_%02d_MainBeam_%d'%(idx,side),(side*.99,-.38,-.43),(.25,3.20,.30),col,'Wood_Edge',structural)
            brace_start=out+Vector((0,-.16,.02));brace_end=beam_end+Vector((0,.18,0))
            beam(bpy,'V4_Bay_%02d_DiagonalBrace_%d'%(idx,side),brace_start,brace_end,.22,.25,col,'Wood_Warm',structural)
            cylinder_local('V4_Bay_%02d_TreePin_%d'%(idx,side),local_hit+Vector((0,.20,0)),local_hit-Vector((0,.47,0)),.072,'Gold_Brass',joints)
            box(bpy,'V4_Bay_%02d_BearingPlate_%d'%(idx,side),(side*.99,local_hit.y-.11,local_hit.z),(.40,.09,.44),col,'Wood_Edge',joints,.018)
            for zz in (-.12,.12):cylinder_local('V4_Bay_%02d_AnchorBolt_%d_%s'%(idx,side,zz),(side*.99,local_hit.y-.18,local_hit.z+zz),(side*.99,local_hit.y-.10,local_hit.z+zz),.042,'Gold_Brass',joints)
            for yy,zz in [(-1.51,-.42),(local_hit.y-.24,local_hit.z+.04)]:
                for xx in (-.15,.15):
                    cylinder_local('V4_Bay_%02d_BraceBolt_%s_%s_%s'%(idx,side,yy,xx),(side*.99+xx,yy,zz),(side*.99+xx*.72,yy,zz),.038,'Gold_Brass',joints)
            anchors.append({'side':side,'trunk_surface_local':[round(float(v),4) for v in local_hit],'beam_to_bark_visual_gap_m':.15})
        # Clear rooms with separate structural posts, infill and trim layers.
        for x in (-1.23,1.23):
            for y in (-.86,.86):box(bpy,'V4_Bay_%02d_CornerPost_%s_%s'%(idx,x,y),(x,y,1.22),(.17,.17,2.44),col,'Wood_Edge',structural)
            box(bpy,'V4_Bay_%02d_SideWall_%s'%(idx,x),(x,0,1.22),(.115,1.62,2.40),col,'Wall_Cream',walls,.015)
            for y in (-.56,0,.56):box(bpy,'V4_Bay_%02d_SideStile_%s_%s'%(idx,x,y),(x*1.045,y,1.22),(.055,.09,2.39),col,'Wood_Warm',walls,.012)
            for z in (.22,.87,2.38):box(bpy,'V4_Bay_%02d_SideRail_%s_%s'%(idx,x,z),(x*1.04,0,z),(.07,1.78,.10),col,'Wood_Warm',walls,.012)
        # Front floor-to-window sill is real solid infill; glass sits in a
        # rebate between rails, without boards across the visible window.
        for side in (-1,1):
            box(bpy,'V4_Bay_%02d_FrontPier_%d'%(idx,side),(side*1.0,-.86,1.22),(.31,.12,2.40),col,'Wall_Cream',walls,.016)
        box(bpy,'V4_Bay_%02d_FrontApron'%idx,(0,-.86,.32),(1.68,.12,.56),col,'Wall_Cream',walls,.016)
        box(bpy,'V4_Bay_%02d_FrontLintel'%idx,(0,-.86,2.29),(1.68,.12,.26),col,'Wall_Cream',walls,.016)
        for x in (-.80,0,.80):box(bpy,'V4_Bay_%02d_WindowStile_%s'%(idx,x),(x,-.962,1.38),(.075,.12,1.55),col,'Wood_Light',walls,.015)
        for z in (.60,1.40,2.16):box(bpy,'V4_Bay_%02d_WindowRail_%s'%(idx,z),(0,-.962,z),(1.70,.12,.075),col,'Wood_Light',walls,.012)
        for x in (-.40,.40):
            for z in (1.0,1.78):box(bpy,'V4_Bay_%02d_RebatedPane_%s_%s'%(idx,x,z),(x,-.915,z),(.715,.025,.69),col,'Window_Blue',walls,.005)
        box(bpy,'V4_Bay_%02d_WindowSill'%idx,(0,-1.04,.565),(1.86,.37,.105),col,'Wood_Light',walls,.025)
        # Back opening is a deliberately closed service panel: it no longer
        # suggests that an unexplained corridor passes through solid wood.
        box(bpy,'V4_Bay_%02d_BackInfill'%idx,(0,.88,1.20),(2.35,.13,2.40),col,'Wall_Cream',walls,.015)
        box(bpy,'V4_Bay_%02d_ServiceDoor'%idx,(0,.797,1.05),(1.10,.07,2.06),col,'Wood_Warm',walls,.025)
        for x in (-.57,.57):box(bpy,'V4_Bay_%02d_ServiceJamb_%s'%(idx,x),(x,.74,1.05),(.085,.09,2.12),col,'Wood_Edge',walls,.014)
        box(bpy,'V4_Bay_%02d_ServiceHead'%idx,(0,.74,2.12),(1.22,.09,.09),col,'Wood_Edge',walls,.014)
        cylinder_local('V4_Bay_%02d_ServiceLatch'%idx,(.38,.74,1.02),(.38,.68,1.02),.045,'Gold_Brass',details)
        # Pitched shell + rafters, with open soffit detail and thick gables.
        for sign in (-1,1):
            roof_slab('V4_Bay_%02d_RoofShell_%d'%(idx,sign),sign,-1.24,1.12,0,1,.095,roof,'Wood_Warm')
            for j,y in enumerate([-1.19,-.62,-.05,.52,1.07]):beam(bpy,'V4_Bay_%02d_Rafter_%d_%d'%(idx,sign,j),(sign*1.56,y,2.43),(0,y,3.55),.095,.12,col,'Wood_Light',structural)
            beam(bpy,'V4_Bay_%02d_EaveBeam_%d'%(idx,sign),(sign*1.51,-1.28,2.48),(sign*1.51,1.16,2.48),.12,.16,col,'Wood_Edge',structural)
            for row in range(6):
                t0=row/6;t1=min(1,(row+1.15)/6)
                for j in range(9):
                    y=-1.26+j*.271
                    roof_slab('V4_Bay_%02d_Shingle_%d_%d_%d'%(idx,sign,row,j),sign,y,y+.258,t0,t1,.036,roof,'Roof_Teal',.024+row*.006)
            for y in (-1.285,1.165):beam(bpy,'V4_Bay_%02d_Bargeboard_%d_%s'%(idx,sign,y),(sign*1.64,y,2.48),(0,y,3.70),.095,.13,col,'Wood_Light',roof)
        beam(bpy,'V4_Bay_%02d_RidgeBeam'%idx,(0,-1.27,3.54),(0,1.15,3.54),.13,.17,col,'Wood_Edge',structural)
        tube(bpy,'V4_Bay_%02d_RidgeCap'%idx,[(0,-1.31,3.735),(0,1.21,3.735)],[.105,.105],col,'Roof_Teal',roof,12)
        for y in (-.88,.88):
            vs=[(-1.23,y-.04,2.42),(1.23,y-.04,2.42),(0,y-.04,3.35),(-1.23,y+.04,2.42),(1.23,y+.04,2.42),(0,y+.04,3.35)]
            mesh(bpy,'V4_Bay_%02d_Gable_%s'%(idx,y),vs,[(0,2,1),(3,4,5),(0,1,4,3),(1,2,5,4),(2,0,3,5)],col,['Wall_Cream'],parent=walls)
            for x in (-.54,0,.54):
                height=.79*(1-abs(x)/1.23);box(bpy,'V4_Bay_%02d_GableStud_%s_%s'%(idx,y,x),(x,y-(.08 if y<0 else -.08),2.43+height/2),(.075,.07,height),col,'Wood_Warm',walls,.012)
        # Balcony posts bear on the outer rim, with upper AND lower rails.
        for x in (-1.52,-.76,0,.76,1.52):
            box(bpy,'V4_Bay_%02d_RailPost_%s'%(idx,x),(x,-1.83,.48),(.10,.10,1.10),col,'Wood_Light',deck,.018)
            box(bpy,'V4_Bay_%02d_PostCap_%s'%(idx,x),(x,-1.83,1.055),(.15,.15,.07),col,'Wood_Edge',deck,.022)
        for z in (.28,1.0):beam(bpy,'V4_Bay_%02d_FrontRail_%s'%(idx,z),(-1.57,-1.83,z),(1.57,-1.83,z),.085,.10,col,'Wood_Warm',deck)
        for x in (-1.52,1.52):
            box(bpy,'V4_Bay_%02d_SidePost_%s'%(idx,x),(x,-.95,.48),(.10,.10,1.10),col,'Wood_Light',deck,.018)
            for z in (.28,1.0):beam(bpy,'V4_Bay_%02d_SideRail_%s_%s'%(idx,x,z),(x,-1.83,z),(x,-.95,z),.085,.10,col,'Wood_Warm',deck)
        # Small carefully seated details: shutter hinges, a hanging chime, and
        # carved fascia tips. They do not occupy the room or main walkway.
        for side in (-1,1):
            shutter=box(bpy,'V4_Bay_%02d_Shutter_%d'%(idx,side),(side*1.04,-1.01,1.38),(.30,.07,1.40),col,'Door_Blue',details,.025)
            for z in (.84,1.92):box(bpy,'V4_Bay_%02d_ShutterHinge_%d_%s'%(idx,side,z),(side*1.04,-1.058,z),(.26,.025,.055),col,'Gold_Brass',joints,.008)
        chime=group('V4_Bay_%02d_WindChime'%idx,details)
        tube(bpy,'V4_Bay_%02d_ChimeCord'%idx,[(1.31,-1.12,2.46),(1.31,-1.12,2.20)],[.012,.012],col,'Wood_Edge',chime,6)
        cylinder_local('V4_Bay_%02d_ChimeDisk'%idx,(1.31,-1.12,2.20),(1.31,-1.12,2.15),.115,'Wood_Warm',chime)
        for k in range(5):
            a=k*math.tau/5;x=1.31+.08*math.cos(a);y=-1.12+.08*math.sin(a)
            cylinder_local('V4_Bay_%02d_ChimeTube_%d'%(idx,k),(x,y,2.14),(x,y,1.88-.025*k),.018,'Gold_Brass',chime)
        snow=bpy.data.objects.get('Snow_Bay_Roof_%02d'%idx)
        if snow:
            for vertex in snow.data.vertices:
                vertex.co.x*=1.61/1.65
                vertex.co.z=2.52+1.14*(1-abs(vertex.co.x)/1.61)+.075
            snow.data.update()
        root['V4_part_hierarchy']='Structure / Walls / Roof / Deck / Joinery / Details'
        root['V4_scope']='Closed-back hollow viewing alcove; upper-floor access remains a documented limitation.'
        report['bays'].append({'bay':root.name,'old_objects_replaced':len(removed),'retained_world_location':[round(x,5) for x in root.location],'deck_top_z_local_m':.037,'groups':list(parts),'tree_anchors':anchors,'roof':'thin pitched shell; rafters, staggered shingles, ridge cap and fascia','back_connection':'closed service panel; no false through-tree corridor'})
    report['recurrence_rules']=['Every visible platform has boards, joists, beams and a readable trunk connection.','Roof shells are separate from rafters and gable panels; never use a solid roof wedge over an explorable interior.','Frames must surround glazing; no decorative plank crosses a visible pane.','Unmodelled upper circulation must be closed and explicitly documented, never disguised as a walkthrough.']
    bpy.context.view_layer.update();return report
