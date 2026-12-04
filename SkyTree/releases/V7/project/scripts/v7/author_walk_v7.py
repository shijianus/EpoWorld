"""Author the V7 continuous route around the reference-based central desk."""
import math,json
from mathutils import Vector

def apply(bpy,root):
    scene=bpy.context.scene;scene.frame_set(1);fp=bpy.data.objects['FP_Start']
    initial=fp.location.copy();initial_rot=fp.rotation_euler.copy()
    points=[
      ((initial.x,initial.y),(0,0,14.2)),((0,-24),(0,0,18)),((0,-15),(0,0,12)),
      ((0,-11.1),(0,0,9)),((4.248,-10.255),(0,0,8)),((7.849,-7.849),(0,0,9)),
      ((4.248,-10.255),(0,-3,5)),((0,-11.1),(0,-4.5,3.1)),
      ((0,-7.8),(0,-3,2.8)),((0,-5.5),(0,1,2.5)),((0,-2.8),(-1.4,.6,1.8)),
      ((1.55,-1.6),(-.65,.85,1.65)),((1.55,.15),(-.65,.85,1.65)),
      ((1.55,-1.6),(0,-4.4,2.15)),((0,-2.8),(0,-7,2.1)),
      ((0,-5.5),(0,-12,2.1)),((0,-10),(0,-30,4.0))]
    first,last,fps=5001,7400,60;holds={1:60,12:90}
    def ground(x,y):
        r=math.hypot(x,y);q=max(0,min(1,(r-35)/100))
        return 1.55*math.exp(-(r/34)**2)-1.55+q*(1.4*math.sin(x*.035)*math.cos(y*.029)+.6*math.sin(y*.06+x*.018))
    def eye(x,y):
        if abs(x)<1.85 and y>=-6.05:return 2.225
        if abs(x)<2.2 and -8.1<=y<-6.05:
            steps=[(-8.1,ground(x,-8.1)),(-7.55,.10),(-7.0,.275),(-6.56,.45),(-6.20,.625),(-6.05,.625)]
            for (a,z0),(b,z1) in zip(steps,steps[1:]):
                if a<=y<=b:return 1.6+z0+(z1-z0)*(y-a)/(b-a)
        return ground(x,y)+1.6
    def smooth(t):return t*t*(3-2*t)
    def arc(a,b):return a+(b-a+math.pi)%(2*math.pi)-math.pi
    def angles(p,target):
        dx,dy,dz=target[0]-p[0],target[1]-p[1],target[2]-eye(*p)
        return math.atan2(dy,dx),math.atan2(dz,math.hypot(dx,dy))
    lengths=[math.dist(a[0],b[0]) for a,b in zip(points,points[1:])]
    moving=last-first-sum(holds.values());exact=[x/sum(lengths)*moving for x in lengths]
    spans=[max(1,int(x)) for x in exact]
    for i in sorted(range(len(exact)),key=lambda j:exact[j]-spans[j],reverse=True)[:moving-sum(spans)]:spans[i]+=1
    rows={};cursor=first;current=angles(*points[0]);arrivals={0:first};segments=[];stop_rows=[]
    for i,span in enumerate(spans):
        a,b=points[i][0],points[i+1][0];target=angles(*points[i+1]);target=(arc(current[0],target[0]),target[1])
        for k in range(span+1):
            t=k/span;u=smooth(t);x=a[0]+(b[0]-a[0])*u;y=a[1]+(b[1]-a[1])*u
            yaw=current[0]+(target[0]-current[0])*u;pitch=current[1]+(target[1]-current[1])*u
            rows[cursor+k]=(x,y,eye(x,y),yaw,pitch)
        segments.append({'from_xy_m':list(a),'to_xy_m':list(b),'frames':[cursor,cursor+span]})
        cursor+=span;arrivals[i+1]=cursor;current=target
        if i+1 in holds:
            pause=holds[i+1];finish=current
            if i+1==12:
                next_angle=angles(b,points[i+2][1]);finish=(arc(current[0],next_angle[0]),next_angle[1])
            for k in range(pause+1):
                u=smooth(k/pause);rows[cursor+k]=(*b,eye(*b),current[0]+(finish[0]-current[0])*u,current[1]+(finish[1]-current[1])*u)
            stop_rows.append({'waypoint':i+1,'frames':[cursor,cursor+pause],'seconds':pause/fps})
            cursor+=pause;current=finish
    action=fp.animation_data.action
    for path in ('location','rotation_euler'):
        for axis in range(3):
            fc=next((c for c in action.fcurves if c.data_path==path and c.array_index==axis),None) or action.fcurves.new(path,index=axis)
            keep=[(float(k.co.x),float(k.co.y)) for k in fc.keyframe_points if k.co.x<first or k.co.x>last]
            values=[]
            for f,(x,y,z,yaw,pitch) in rows.items():
                values.append((float(f),float((x,y,z)[axis] if path=='location' else (math.pi/2+pitch,0,yaw-math.pi/2)[axis])))
            values=sorted(dict(keep+values).items());fc.keyframe_points.clear();fc.keyframe_points.add(len(values))
            fc.keyframe_points.foreach_set('co',[x for p in values for x in p])
            for k in fc.keyframe_points:k.interpolation='LINEAR'
            fc.update()
    for marker in list(scene.timeline_markers):
        if marker.name.startswith('WALK'):scene.timeline_markers.remove(marker)
    for name,index in [('WALK_Start',0),('WALK_Canopy_View',1),('WALK_Ring_Path',5),('WALK_Entry',8),('WALK_Reference_Interior',12),('WALK_Return',16)]:scene.timeline_markers.new(name,frame=arrivals[index])
    scene.timeline_markers.new('WALK_End',frame=last)
    fp.rotation_mode='XYZ';fp['walk_frame_start']=first;fp['walk_frame_end']=last
    scene.frame_set(1);fp.location=initial;fp.rotation_euler=initial_rot
    report={'version':'V7','camera':'FP_Start','frames':[first,last],'fps':fps,'duration_seconds':40,
      'eye_height_m':1.6,'interior_eye_z_m':2.225,'indoor_lane_x_m':1.55,
      'horizontal_distance_m':sum(lengths),'segments':segments,'stops':stop_rows,
      'route_basis':'Existing V5 cleared ring/entry route; new interior route passes right of the TV-reference central desk and returns along the same lane.',
      'scope':'Authored animation; fixed navigation mesh is regenerated separately. No claim of a general game physics controller or arbitrary zero collisions.'}
    (root/'reports/v7/camera_route_v7.json').write_text(json.dumps(report,ensure_ascii=False,indent=2)+'\n')
    return report
