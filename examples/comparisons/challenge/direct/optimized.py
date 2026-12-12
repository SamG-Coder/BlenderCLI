"""Parametric fastback. Metres. +X toward nose, -Y driver's side."""
import bpy, math, bmesh
from functools import cache
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector, Matrix
D=bpy.data
scene=bpy.context.scene
for ob in list(scene.objects): D.objects.remove(ob,do_unlink=True)
def group(n):
    global coll
    coll=D.collections.new(n)
    scene.collection.children.link(coll)
def link(n,data):
    o=D.objects.new(n,data)
    coll.objects.link(o)
    return o
def mat(n,c,m=0,r=.35,coat=0,glow=0):
    mtl=D.materials.new(n)
    mtl.diffuse_color=(*c,1)
    if not mtl.use_nodes: mtl.use_nodes=True
    bs=mtl.node_tree.nodes['Principled BSDF']
    for k,v in [('Base Color',(*c,1)),('Metallic',m),('Roughness',r),('Coat Weight',coat),('Coat Roughness',.095),('Emission Color',(*c,1)),('Emission Strength',glow)]:
        bs.inputs[k].default_value=v
    return mtl
paint=mat('Deep petrol • clearcoat',(.002,.058,.068),.82,.161,.485)
cream=mat('Old ivory',(.98,.741,.445),.17,.23,.6)
rubber=mat('Tyre rubber',(.021,.017,.015),.02,.52)
groove=mat('Grooves',(.004,.003,.003),0,.68)
black=mat('Black enamel',(.009,.008,.007),.53,.26)
shadow=mat('Recess',(.0015,.001,.001),.32,.961)
chrome=mat('Polished chrome',(.78,.765,.75),.98,.105)
steel=mat('Machined alloy',(.59,.56,.53),.95,.24)
gun=mat('Gunmetal',(.051,.045,.042),.96,.24)
leather=mat('Black leather',(.021,.017,.014),0,.425)
walnut=mat('Steering rim',(.195,.074,.027),.1,.34,.45)
amber=mat('Amber',(.81,.168,.002),.67,.162,.43,.15)
red=mat('Tail lamps',(.42,.009,.002),.32,.21,.73)
glass=mat('Smoked glass',(.015,.024,.021),.34,.106,.09)
lens=mat('Prismatic lens',(.327,.297,.249),.91,.193,.241,.108)
def transparency(m,col):
    nt=m.node_tree
    tr=nt.nodes.new('ShaderNodeBsdfTransparent')
    tr.inputs[0].default_value=(*col,1)
    add=nt.nodes.new('ShaderNodeAddShader')
    nt.links.new(tr.outputs[0],add.inputs[0])
    nt.links.new(nt.nodes['Principled BSDF'].outputs[0],add.inputs[1])
    nt.links.new(add.outputs[0],nt.nodes['Material Output'].inputs[0])
transparency(glass,(.381,.403,.394))
def mesh(n,vs,fs,ma,smooth=True,bev=0,recalc=False):
    me=D.meshes.new(n)
    me.from_pydata(vs,[],fs,shade_flat=not smooth)
    if recalc:
        bm=bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=bm.faces[:])
        bm.to_mesh(me)
        bm.free()
    me.update()
    me.materials.append(ma)
    ob=link(n,me)
    if bev:
        b=ob.modifiers.new('Rolled edges','BEVEL')
        b.width=bev
        b.segments=4
        b.harden_normals=True
        ob.modifiers.new('Weighted normals','WEIGHTED_NORMAL')
    return ob
def grid(n,rows,ma,loop=False,smooth=True):
    w=len(rows[0])
    fs=[]
    for j in range(len(rows)-1):
        for i in range(w if loop else w-1):
            a=j*w+i
            b=j*w+(i+1)%w
            fs.append((a,b,b+w,a+w))
    return mesh(n,sum(rows,[]),fs,ma,smooth)
def rng(n,a=0,b=1):
    return [a+(b-a)*i/n for i in range(n+1)]
def ang(n):
    return [2*pi*i/n for i in range(n)]
def line(n,p,r,ma,loop=False):
    cu=D.curves.new(n,'CURVE')
    cu.dimensions='3D'
    cu.bevel_depth=r
    cu.bevel_resolution=3
    spl=cu.splines.new('POLY')
    spl.points.add(len(p)-1)
    for a,b in zip(spl.points,p): a.co=(*b,1)
    spl.use_cyclic_u=loop
    cu.materials.append(ma)
    return link(n,cu)
def box(n,p,d,ma,b=.01,ry=0):
    vs=[(x*d[0]/2,y*d[1]/2,z*d[2]/2) for z in [-1,1] for x,y in [(-1,-1),(1,-1),(1,1),(-1,1)]]
    ob=mesh(n,vs,[(3,2,1,0),(4,5,6,7)]+[(i,(i+1)%4,(i+1)%4+4,i+4) for i in range(4)],ma,False,b)
    ob.location=p
    ob.rotation_euler[1]=ry
    return ob
def ball(n,p,d,ma):
    return grid(n,[[(p[0]+d[0]*cos(a)*cos(b),p[1]+d[1]*sin(a)*cos(b),p[2]+d[2]*sin(b)) for a in ang(48)] for b in rng(24,-pi/2,pi/2)],ma,True)
def gauss(x,w):return exp(-(x/w)**2)
def smooth(t):
    if t <= 0: return 0
    if t >= 1: return 1
    return t*t*(3-2*t)
def spline(data,x):
    if x<=data[0][0]: return data[0][1]
    if x>=data[-1][0]: return data[-1][1]
    def slope(i):
        x0,y0=data[max(0,i-1)]
        x1,y1=data[min(len(data)-1,i+1)]
        return (y1-y0)/(x1-x0)
    for i,((a,b),(c,d)) in enumerate(zip(data,data[1:])):
        if x<=c:
            t=(x-a)/(c-a)
            return b+(d-b)*smooth(t)+(c-a)*t*(1-t)*((1-t)*slope(i)-t*slope(i+1))
def sp(x,e):return math.copysign(abs(x)**e,x)
def oval(w,h,e=.42,num=96):
    return [(w*sp(cos(a),e),h*sp(sin(a),e)) for a in ang(num)]
def skin(n,f,w,h,e,ma):
    return grid(n,[[f(u*k,v*k) for u,v in oval(w,h,e)] for k in rng(15,.00001,1)],ma,True)
group('01   /   Coachwork')
A=1.39
R=.401
x0=-2.235
x1=2.24
@cache
def width(x):return .943+.056*gauss((x+1.4),.63)+.058*gauss(x-1.48,.477)-.072*smooth((-x-1.91)/.34)-.021*smooth((x-2.05)/.2)
@cache
def deck(x):return spline([(-2.235,.867),(-2.15,.954),(-1.8,1.002),(-1.48,1.028),(-.87,1.021),(-.3,1.006),(.66,.998),(1.33,.952),(1.79,.89),(2.16,.809),(2.24,.782)],x)
@cache
def ridge(x):return .055*gauss(x+1.41,.62)+.042*gauss(x-1.53,.39)+.012
def crown(x,y):
    a=abs(y)
    bulge=.055*smooth((x-.49)/.43)*smooth((2.165-x)/.52)*(1-smooth((a-.125)/.16))
    return deck(x)+.011*(1-(a/.8)**2)+ridge(x)*smooth((a-.55)/.257)+bulge
def bend(x,y,z):
    if -1.95 <= x <= 1.91: return x
    return x+smooth((x-1.91)/.33)*(.052-.123*(abs(y)/.966)**1.39-.071*smooth((abs(y)-.859)/.118)-.058*smooth((z-.728)/.086)*smooth((abs(y)-.673)/.247)-.226*((max(.436-z,0))/.224)**1.93)+.132*smooth((-x-1.95)/.285)*(y/.93)**2
def top(x,y,d=0):
    z=crown(x,y)
    return bend(x,y,z),y,z+d
@cache
def waist(x):return crown(x,.807)-.164
def sidewidth(x,z):
    return width(x)-.05*(1-smooth((z-.224)/.525))-.177*(1-smooth((z-.119)/.358))+.003*gauss(z-.57,.145)+.008*gauss(z-(waist(x)-.038),.076)
def side(x,z,s,d=0):
    y=s*(sidewidth(x,z)+d)
    return bend(x,y,z),y,z
def bottom(x):return .175+.151*smooth((-x-1.79)/.445)+.076*smooth((x-1.835)/.405)
def low(x):
    a=abs(abs(x)-A)
    return R+sqrt(max(0,.446**2-a**2)) if a<=.4460001 else bottom(x)
def section(x,s,lo):
    z0=waist(x)
    # Roll the upper shoulder gracefully around each arch
    z0=max(z0,lo+.015)
    y0=sidewidth(x,z0)
    p=[side(x,z,s) for z in rng(31,lo,z0)]
    for t in rng(22,0,pi/2)[1:]:
        y=.807+(y0-.807)*cos(t)
        z=z0+(crown(x,.807)-z0)*sin(t)
        p.append((bend(x,y,z),s*y,z))
    return p
xs=rng(36,x0,-A-.446)
for j,c in enumerate([-A,A]):
    xs.extend([c-.446*cos(a) for a in rng(104,0,pi)])
    xs.extend(rng(101 if j==0 else 36,c+.446,A-.446 if j==0 else x1))
xs=sorted(set(xs))
grid('Bonnet and rear deck',[[top(x,y) for y in rng(110,-.807,.807)] for x in xs],paint)
grid('Single ivory stripe',[[top(x,y,.0018) for y in rng(6,.122,.219)] for x in xs if x>.38],cream)
for s in (-1,1):
    for k,(a,b) in enumerate([(x0,-A-.446),(-A-.446,-A+.446),(-A+.446,A-.446),(A-.446,A+.446),(A+.446,x1)]):
        xx=[a]+[x for x in xs if a+.000001<x<b-.000001]+[b]
        grid('Sculpted flank', [section(x,s,low(x) if k%2 else bottom(x)) for x in xx],paint)
    for c in (-A,A):
        p=[(c-.446,z) for z in rng(12,bottom(c-.446),R)]+[(c-.446*cos(a),R+.446*sin(a)) for a in rng(102,0,pi)]+[(c+.446,z) for z in rng(12,R,bottom(c+.446))]
        line('Wheel lip',[side(x,z,s,.001) for x,z in p],.0087,paint)
        grid('Wing return',[[side(x,z,s,d) for x,z in p] for d in [0,-.026]],paint)
        grid('Wheel well',[[side(x,z,s,d) for x,z in p] for d in [-.026,-.47]],shadow)
    line('Bonnet shutline',[top(x,s*(.649+.05*(x-.56)/1.68),.001) for x in rng(100,.56,x1)],.003,shadow)
    for offset,m in [(.0,shadow),(.006,paint)]:
        line('Door sill',[side(x,.332+offset,s,.002) for x in rng(80,-.625,.655)],.0045,m)
    for x in [-.625,.655]:
        line('Door gap',[side(x-.042*sin(pi*t),.333+(waist(x)-.333)*t,s,.002) for t in rng(42)]+section(x,s,bottom(x))[31:],.00285,shadow)
    x=-.455
    y=s*sidewidth(x,.888)
    box('Handle socket',(x,y,.888),(.223,.023,.038),black,.011)
    box('Pull',(x,s*(abs(y)+.017),.897),(.204,.036,.026),chrome,.012)
    ball('Door lock',(-.531,s*(sidewidth(-.531,.818)+.002),.818),(.018,.008,.018),chrome)
box('Chassis',(0,0,.317),(4.2,1.28,.284),shadow,.096)
# Close both transverse sections with curved panels
for x in [x0,x1]:
    half=section(x,1,bottom(x))[::-1]
    middle=[top(x,y) for y in rng(72,0,.807)]
    # ring perimeter, from top center clockwise along side and bottom
    edge=middle+half[1:]+[(0,y,bottom(x)) for y in rng(44,half[-1][1],0)[1:]]
    edge+= [(a,-b,z) for a,b,z in edge[-2:0:-1]]
    grid('Front valance' if x>0 else 'Rear valance',[[(bend(x,y*k,.514+(z-.514)*k),y*k,.514+(z-.514)*k) for _,y,z in edge] for k in rng(65,0,1)],paint,True)

group('02   /   Greenhouse and cabin')
nose=.088
rear=-1.913
def roof(x):
    return spline([(rear,crown(rear,.807)),(-1.59,1.18),(-1.14,1.341),(-.73,1.435),(-.33,1.467),(-.07,1.466),(.088,1.462)],x)
def upper(v):return .57-(.57-nose)*v
def cab(x,v,s=1,d=0):
    base=crown(x,.807)
    h=roof(x)
    z=base+(h-base)*v
    y=.807-.337*(z-base)+.013*sin(pi*v)
    return (x,s*(y+d),z)
def front(v,t,d=0):
    x,y,z=cab(upper(v),v)
    return x+(.128-.074*v)*(1-t*t)+d,y*t,z+(.043*v-.011)*(1-t*t)+d
def cap(x,t,d=0):
    _,y,z=cab(x,1)
    u=smooth((x-rear)/.56)
    return x+.054*smooth((x+.33)/.418)*(1-t*t),y*t,z+((.092-.059*smooth((x+.139)/.227))*u-.011*(1-u))*(1-t**4)-(.011*(1-u))*(1-t*t)+d
def sideglass(u,v,s,d=0):
    # Radiused quarter-light corners
    u+=.037*exp(-((u-.038)/.053)**2)*(exp(-((v-.072)/.112)**2)+exp(-((v-.933)/.135)**2))
    u-=.017*exp(-((u-.956)/.025)**2)*(exp(-((v-.072)/.065)**2)+exp(-((v-.933)/.077)**2))
    return cab(-1.145+(upper(v)+1.145)*u,v,s,d)
def frame(n,f,u0,u1,v0,v1,r,ma):
    p=[f(u,v0) for u in rng(69,u0,u1)]+[f(u1,v) for v in rng(23,v0,v1)]+[f(u,v1) for u in rng(69,u1,u0)]+[f(u0,v) for v in rng(23,v1,v0)]
    return line(n,p,r,ma,True)
for s in (-1,1):
    grid('Flying buttress',[[cab(x,v,s) for x in rng(50,rear,-1.145)] for v in rng(28)],paint)
    for ua,ub,va,vb,m in [(0,1,0,.072,paint),(0,1,.933,1,paint),(-.032,.038,.072,.933,paint),(.956,1.012,.072,.933,paint),(.038,.956,.072,.933,glass)]:
        grid('Side glass' if m==glass else 'Window surround',[[sideglass(u,v,s) for u in rng(70,ua,ub)] for v in rng(31,va,vb)],m)
    for d,r,m in [(0,.016,black),(.011,.008,chrome)]:
        frame('Drip rail',lambda u,v:sideglass(u,v,s,d),.038,.956,.073,.933,r,m)
    for u,r,m,d in [(0,.023,black,0),(-.019,.007,chrome,.017),(.019,.006,chrome,.017)]:
        line('B pillar',[cab(-.616-.027*v+u,v,s,d) for v in rng(33,.068,.94)],r,m)
    line('Pillar seam',[cab(upper(v)-.023,v,s,.003) for v in rng(29)],.0025,black)
    # rear quarter ventilation
    grid('Extractor recess',[[cab(x,v,s,.004) for x in rng(24,-1.435,-1.201)] for v in rng(14,.31,.84)],black)
    for i in range(6):
        x=-1.433+i*.043
        line('Extractor vane',[cab(x-.011*v,v,s,.009) for v in rng(21,.315,.885)],.0055,gun)
    line('Belt moulding',[cab(x,0,s,.001) for x in rng(74,-1.214,.559)],.007,chrome)
for ua,ub,va,vb,m in [(-1,1,0,.061,paint),(-1,1,.951,1,paint),(-1,-.946,.061,.951,paint),(.946,1,.061,.951,paint),(-.946,.946,.061,.951,glass)]:
    grid('Windscreen' if m==glass else 'Windscreen surround',[[front(v,u) for u in rng(57,ua,ub)] for v in rng(20,va,vb)],m)
for d,r,m in [(0,.017,black),(.009,.0085,chrome)]:
    frame('Screen trim',lambda u,v:front(v,u,d),-.946,.946,.061,.951,r,m)
for xa,xb,ta,tb,m in [(rear,-1.794,-1,1,paint),(-1.794,-.852,-1,-.794,paint),(-1.794,-.852,.794,1,paint),(-1.794,-.852,-.794,.794,glass),(-.852,nose,-1,1,paint)]:
    grid('Backlight' if m==glass else 'Roof',[[cap(x,t) for t in rng(60,ta,tb)] for x in rng(55,xa,xb)],m)
frame('Rear screen trim',cap,-1.794,-.852,-.794,.794,.009,chrome)
grid('Roof stripe',[[cap(x,y/cab(x,1)[1],.0017) for y in rng(7,.132,.228)] for x in rng(51,-.852,nose)],cream)
for s in [-1,1]:
    # side mirrors
    x,y,z=top(.413,.806*s)
    ball('Mirror plinth',(x,y,z+.012),(.061,.036,.015),chrome)
    line('Mirror stem',[(x,y,z+.012),(x-.016,y+s*.038,z+.031),(x-.059,y+s*.103,z+.089)],.015,chrome)
    pos=(x-.083,y+s*.112,z+.096)
    ball('Bullet mirror',pos,(.055,.069,.067),chrome)
    line('Mirror bezel',[(pos[0]-.013,pos[1]+.068*cos(a),pos[2]+.066*sin(a)) for a in ang(56)],.0035,chrome,True)
    # cockpit
    y=s*.386
    box('Bucket',(-.362,y,1.122),(.194,.49,.435),leather,.09,-.205)
    for i in range(5):box('Vertical pleat',(-.273,y+.072*(i-2),1.121),(.042,.071,.373),leather,.021,-.205)
    for i in [-1,1]:box('Seat bolster',(-.293,y+i*.199,1.12),(.146,.108,.394),leather,.053,-.207)
    box('Sun visor',(.068,y,1.394),(.044,.481,.064),leather,.015)
    box('Inner door',(-.293,s*.79,1.021),(1.67,.049,.074),leather,.02)
    # Wiper arms and blades
    def wipe(t,v,d=.014):return front(v,t,d)
    u=.42+s*.475
    line('Wiper arm',[wipe(u,.076),wipe(u-.055,.106),wipe(u-.51,.157)],.008,black)
    line('Wiper spine',[wipe(u,.086,.02),wipe(u-.055,.119,.02),wipe(u-.51,.165,.02)],.004,chrome)
    line('Blade',[wipe(t,.12+.014*sin((u-t)*5)) for t in rng(28,u-.78,u-.203)],.007,black)
    for sign in [-1,1]:
        line('Wiper bridge',[wipe(u-.5,.163,.023),wipe(u-.5+sign*.175,.148,.023),wipe(u-.5+sign*.259,.128,.026)],.004,steel)
    ball('Wiper pivot',wipe(u,.075),(.023,.023,.017),black)
box('Rear bench',(-1.146,0,1.056),(.279,1.398,.17),leather,.062)
box('Dashboard',(.372,0,1.015),(.366,1.411,.096),leather,.041)
box('Interior mirror',(.205,0,1.341),(.038,.274,.079),black,.018)
line('Mount',[(.204,0,1.345),(.193,0,1.442)],.009,gun)
line('Wood steering wheel',[(.223-.052*sin(a),.389+.195*cos(a),1.009+.166*sin(a)) for a in ang(84)],.015,walnut,True)
for i in [-1,1]:line('Steering spoke',[(.212,.389,1.04),(.219,.389+i*.19,1.08)],.012,steel)

def turn(n,coord,profile,ma,N=96,smooth=True):
    return grid(n,[[coord(d,r*cos(a),r*sin(a)) for a in ang(N)] for d,r in profile],ma,True,smooth)
def torus(n,coord,d,r,b,ma,N=96):
    return turn(n,coord,[(d+b*sin(t),r+b*cos(t)) for t in rng(10,0,2*pi)],ma,N)
def disc(n,coord,d,r,h,ma,N=72):
    return turn(n,coord,[(d,.00001),(d,r*.998),(d,r),(d+h,r),(d+h,r*.998),(d+h,.00001)],ma,N)
for axle in [-1,1]:
  for s in [-1,1]:
    group('03   /   '+('Front' if axle==1 else 'Rear')+' • '+('near' if s<0 else 'far'))
    cx=axle*A
    def W(d,x,z):return (cx+x,s*(.928+d*1.19),R+z)
    profile=[(-.297,.289),(-.299,.321),(-.293,.357),(-.276,.382),(-.258,.394),(-.24,.399)]
    for d in [-.209,-.163,-.117,-.071]:
        profile+=[(d-.008,.401),(d-.005,.4),(d-.003,.389),(d+.003,.389),(d+.005,.4),(d+.008,.401)]
    profile += [(-.045,.398),(-.032,.394),(-.017,.383),(-.006,.363),(0,.336),(-.003,.326),(-.009,.312),(-.006,.301),(-.01,.285),(-.297,.289)]
    turn('Radial tyre',W,profile,rubber,132)
    for r,d,sz in [(.315,-.006,.0016),(.365,-.006,.0017),(.353,-.002,.0014),(.333,0,.001)]:
        torus('Sidewall rib',W,d,r,sz,rubber)
    # Embossed sidewall texture around the tyre bead
    marks=[]; fs=[]
    for t in ang(344):
        k=len(marks)
        for r,a0 in [(.355,-.003),(.355,.003),(.373,.007),(.373,.002)]:
            marks.append(W(-.002+.0013-(r-.355)*.466,r*cos(t+a0),r*sin(t+a0)))
        fs.append((k,k+1,k+2,k+3))
    mesh('Sidewall knurl',marks,fs,groove)
    # shoulder cuts, shallow transverse channels
    verts=[]; faces=[]
    for a in ang(93):
        for j,(d0,d1) in enumerate([(-.259,-.211),(-.204,-.168),(-.158,-.122),(-.112,-.076),(-.066,-.009)]):
            for d,t in zip(rng(6,d0,d1),rng(6)):
                r=spline([(-.26,.395),(-.241,.400),(-.217,.402),(-.076,.402),(-.045,.3988),(-.032,.395),(-.017,.384),(-.01,.372)],d)
                b=a+.012*(j%2)+.024*t*(-1 if j<2 else 1)
                if t:
                    k=len(verts)
                    faces.append((k-2,k-1,k+1,k))
                verts.extend([W(d,r*cos(b+da),r*sin(b+da)) for da in [-.006,.006]])
    mesh('Tread sipes',verts,faces,groove)
    turn('Rolled rim',W,[(-.269,.265),(-.277,.287),(-.248,.295),(-.003,.303),(.003,.3),(.006,.295),(.004,.289),(-.012,.284),(-.027,.279),(-.038,.27),(-.051,.263),(-.055,.244),(-.25,.25),(-.269,.265)],chrome,124)
    for r,d,sz in [(.302,.001,.004),(.289,.004,.0028),(.274,-.03,.002),(.249,-.052,.004)]:
        torus('Rim detail',W,d,r,sz,chrome)
    turn('Bolt ring',W,[(-.054,.246),(-.051,.27)],steel,120)
    for a in ang(36):
        def bolt(d,x,z):return W(d,.259*cos(a)+x,.259*sin(a)+z)
        disc('Rim stud',bolt,-.052,.0063,.006,gun,8)
        disc('Stud cap',bolt,-.046,.0048,.002,chrome,6)
    disc('Brake disc',W,-.157,.207,.024,gun)
    torus('Rotor',W,-.135,.199,.004,steel)
    for r in [.137,.145,.166,.179,.188]:torus('Machining',W,-.133,r,.0007,steel)
    box('Caliper',W(-.129,.151,.063),(.082,.061,.163),black,.021,.33)
    for a in ang(5):
        a+=1.36
        def spoke(r,t,d):return W(d,r*cos(a)-t*sin(a),r*sin(a)+t*cos(a))
        v=[]; f=[]
        rows=[(.056,.039,-.015),(.091,.031,-.016),(.136,.028,-.03),(.2,.034,-.052),(.24,.049,-.054),(.258,.052,-.044)]
        for j,(r,w,d) in enumerate(rows):
            idx=len(v)
            for t,b in [(-w,d-.041),(-w,d),(-w+.006,d+.005),(.0,d+.008),(w-.006,d+.005),(w,d),(w,d-.041)]:
                v.append(spoke(r,t,b))
            if j:
                for k in range(7):
                    ka=idx+k;kb=idx+(k+1)%7
                    f.append((ka-7,kb-7,kb,ka))
            if j==0 or j==len(rows)-1:f.append(tuple(range(idx,idx+7)))
        mesh('Forged spoke',v,f,steel,False,.003,True)
        for i in [-1,1]:
            line('Polished bevel',[spoke(r,i*(w-.004),d+.0047) for r,w,d in rows],.0024,chrome)
    turn('Hub',W,[(-.097,.001),(-.096,.091),(-.025,.095),(-.016,.09),(-.01,.082),(-.01,.001)],steel)
    for a in ang(5):
        a+=1.36+pi/5
        def lug(d,x,z):return W(d,.066*cos(a)+x,.066*sin(a)+z)
        disc('Lug well',lug,-.011,.017,.003,black,24)
        disc('Nut',lug,-.008,.011,.012,chrome,6)
    disc('Hub cap',W,-.015,.043,.034,chrome)
    disc('Inset',W,.019,.036,.002,steel)
    torus('Cap ring',W,.02,.04,.0024,chrome)

group('04   /   Fascia and brightwork')
def grille(y,z,d=.014):
    z=z+.613
    return bend(x1,y,z)+d,y,z
skin('Grille well',grille,.924,.139,.415,shadow)
for w,h,r,m,d in [(.934,.145,.015,paint,.019),(.918,.138,.009,black,.019),(.909,.128,.0027,gun,.021)]:
    line('Grille surround',[grille(y,z,d) for y,z in oval(w,h,.397,152)],r,m,True)
for z in rng(11,-.114,.114):
    w=.918*(1-(abs(z)/.135)**5)**.2
    line('Grille louvre',[grille(y,z,.025) for y in rng(69,-w,w)],.00227,gun)
for y in rng(10,-.572,.572):
    line('Grille post',[grille(y,z,.021) for z in rng(13,-.124,.124)],.0027,black)
for s in [-1,1]:
    for pos in [.589,.799]:
        def lamp(d,y,z):
            return (bend(x1,s*pos,.616)+d-.019-.144*s*pos*y,s*pos+y,.616+z)
        disc('Bucket',lamp,-.018,.115,.059,black)
        torus('Headlight trim',lamp,.041,.108,.009,black)
        torus('Silver bezel',lamp,.048,.099,.004,chrome)
        turn('Sealed beam',lamp,[(.046+.026*cos(t),.097*sin(t)) for t in rng(27,0,pi/2)],lens)
        torus('Lens edge',lamp,.054,.093,.0025,chrome)
        for y in rng(29,-.09,.09):
            z1=sqrt(.094**2-y*y)
            line('Fresnel flute',[lamp(.046+.026*sqrt(1-(z*z+y*y)/.097**2),y,z) for z in rng(21,-z1,z1)],.00135,chrome)
        for z in [-.031,-.028,0,.016,.035]:
            w=sqrt(.094**2-z*z)
            line('Refractor',[lamp(.046+.026*sqrt(1-(z*z+y*y)/.097**2),y,z) for y in rng(23,-w,w)],.00135,chrome)
        ball('Filament',lamp(.072,0,-.018),(.004,.018,.007),chrome)
    def signal(y,z,d=.015):
        z+=.323
        y+=s*.724
        return (bend(x1,y,z)+d,y,z)
    skin('Signal housing',signal,.108,.041,.37,black)
    line('Signal trim',[signal(y,z,.018) for y,z in oval(.101,.037,.37)],.0032,chrome,True)
    skin('Amber lens',lambda y,z:signal(y,z,.021),.094,.032,.34,amber)
    for y in rng(21,-.086,.086):
        line('Indicator fluting',[signal(y,z,.023) for z in rng(7,-.029,.029)],.00173,amber)
    filament=mat('Amber reflector',(.972,.301,.022),.6,.3,.23,.71)
    ball('Signal bulb',signal(0,0,.024),(.004,.017,.009),filament)
    box('Rear lamp',(-2.208,s*.562,.662),(.055,.46,.097),black,.027)
    for i in range(3):box('Tail lamp lens',(-2.239,s*(.437+.127*i),.662),(.024,.117,.076),red,.011)
def intake(y,z,d=.009):
    z+=.311
    return bend(x1,y,z)+d,y,z
skin('Lower air intake',intake,.531,.068,.35,shadow)
line('Inlet lip',[intake(y,z,.011) for y,z in oval(.535,.071,.35)],.006,paint,True)
for y in rng(4,-.46,.46):
    line('Inlet vane',[intake(y,z,.012) for z in rng(15,-.057,.057)],.005,black)
for s in [-1,1]:
    z=.423 if s==1 else .64
    x=x1 if s==1 else x0
    def bfront(y):
        return bend(x,y,z)+s*(.086 if s==1 else .025)
    # Sweep rounded, slightly flattened chrome bars around the corners
    path=[(bfront(y),y) for y in rng(83,-.863,.863)]
    wing=[(bfront(.863)-s*.103*(1-cos(t)),.863+.106*sin(t)) for t in rng(20,0,pi/2)[1:]]
    wing+= [(bfront(.863)-s*d,.969 if s==1 else .986) for d in rng(11,.105,.335 if s==1 else .246)]
    path=[(x,-y) for x,y in wing[::-1]]+path+wing
    rows=[]
    for i,(x,y) in enumerate(path):
        a,b=path[max(0,i-1)]
        c,d=path[min(len(path)-1,i+1)]
        n=atan2(d-b,c-a)
        f=min(1,(i+.01)/4,(len(path)-.99-i)/4)**.42
        rows.append([(x+sin(n)*u*f,y-cos(n)*u*f,z+v*f) for u,v in oval(.035,.031,.855,40)])
    grid('Chrome bumper',rows,chrome,True)
group('05   /   Photography')
floor=mat('Warm studio concrete',(.319,.278,.257),0,.288)
nt=floor.node_tree
noise=nt.nodes.new('ShaderNodeTexNoise')
noise.inputs['Scale'].default_value=74
noise.inputs['Detail'].default_value=4
tex=nt.nodes.new('ShaderNodeTexCoord')
nt.links.new(tex.outputs['Object'],noise.inputs['Vector'])
bump=nt.nodes.new('ShaderNodeBump')
bump.inputs['Strength'].default_value=.381
bump.inputs['Distance'].default_value=.0031
nt.links.new(noise.outputs[0],bump.inputs['Height'])
nt.links.new(bump.outputs[0],nt.nodes['Principled BSDF'].inputs['Normal'])
az=.61072
el=.153
v=Vector((cos(az),-sin(az),0))
u=Vector((sin(az),cos(az),0))
Z=Vector((0,0,1))
wall=mat('Studio wall',(.337,.276,.244),0,.72,0,.127)
box('Floor',(0,0,-.025),(75,75,.05),floor,0)
p=-v*6.75
ob=box('Backdrop',p+Z*5,(.05,50,10),wall,0)
ob.rotation_euler[2]=-az
def light(n,p,q,size,h,power,color=(1,.917,.847)):
    l=D.lights.new(n,'AREA')
    l.shape='RECTANGLE'
    l.size=size;l.size_y=h
    l.energy=power;l.color=color
    o=link(n,l)
    o.location=p
    o.rotation_euler=(Vector(q)-Vector(p)).to_track_quat('-Z','Y').to_euler()
light('Upper left strip',(-.14,-3.63,4.54),(0,0,.6),2.76,.83,194)
light('Upper right strip',(4.2,4.75,3.8),(0,0,.6),3.53,.71,312)
light('Rear softbox',(-4,-2.5,4.36),(0,0,1),2.66,1.31,389)
light('Front light',(4.6,-2.15,2.96),(.1,0,.5),2.07,1.36,224)
light('Strip',(-3,-5,1.63),(-.54,0,.88),4,.55,44)
light('Backdrop wash',-v*2.7+Z*3,-v*6+Z,7,2.7,338)
def glossflag(m,weight):
    nt=m.node_tree
    path=nt.nodes.new('ShaderNodeLightPath')
    atten=nt.nodes.new('ShaderNodeMixRGB')
    bs=nt.nodes['Principled BSDF']
    rgb=bs.inputs[0].default_value[:]
    atten.inputs[1].default_value=rgb
    atten.inputs[2].default_value=tuple(c*weight for c in rgb)
    nt.links.new(path.outputs['Is Glossy Ray'],atten.inputs[0])
    nt.links.new(atten.outputs[0],bs.inputs[0])
glossflag(floor,.481)
noise2=nt.nodes.new('ShaderNodeTexNoise')
nt.links.new(tex.outputs['Object'],noise2.inputs['Vector'])
noise2.inputs['Scale'].default_value=5
noise2.inputs['Detail'].default_value=6
mixer=nt.nodes.new('ShaderNodeMixRGB')
mixer.blend_type='MULTIPLY'
mixer.inputs[0].default_value=.57
bs=nt.nodes['Principled BSDF']
nt.links.new(bs.inputs[0].links[0].from_socket,mixer.inputs[1])
nt.links.new(noise2.outputs[0],mixer.inputs[2])
nt.links.new(mixer.outputs[0],bs.inputs[0])
glossflag(wall,.096)
light('Side card',(-.64,-4,2.47),(0,0,.75),1.91,.71,29)
light('Reflector',(5.74,1.95,1.19),(1.1,0,.51),1.35,.81,66)
light('Reflector low',(5.37,.94,.24),(1.7,0,.5),1.13,.24,13)
light('Cabin fill',(.52,-2.31,1.74),(-.26,0,1.1),.9,.43,27)
light('Fender rim',(1.71,-3.5,2.81),(1.5,-.74,.82),1.02,.68,53)
scene.world=D.worlds.new('Soft fill')
scene.world.color=(.106,.091,.081)
cam=link('Hero camera',D.cameras.new('Studio lens'))
cam.location=(v*cos(el)+Z*sin(el))*9.1054
cam.rotation_euler=(-cam.location).to_track_quat('-Z','Y').to_euler()
cam.data.lens=3124/1536*36
cam.data.shift_x=(768-651.2)/1536
cam.data.shift_y=(735.89-512)/1536
scene.camera=cam
scene.render.engine='CYCLES'
scene.cycles.device='CPU'
scene.cycles.samples=16
scene.cycles.use_denoising=True
scene.cycles.max_bounces=6
scene.cycles.transparent_max_bounces=12
scene.render.resolution_x=1536
scene.render.resolution_y=1024
scene.render.resolution_percentage=100
scene.render.image_settings.file_format='PNG'
scene.view_settings.view_transform='AgX'
scene.view_settings.look='AgX - Medium High Contrast'
scene.render.filepath='//final.png'
bpy.context.view_layer.update()
