import bpy, math
from math import sin,cos,pi,sqrt,exp,atan2
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def group(name):
    global col
    col=bpy.data.collections.new(name)
    sc.collection.children.link(col)
def mat(name,color,metal=0,rough=.28,coat=0):
    m=bpy.data.materials.new(name)
    m.diffuse_color=(*color,1)
    m.use_nodes=True
    p=m.node_tree.nodes.get('Principled BSDF')
    for i,v in [('Base Color',(*color,1)),('Metallic',metal),('Roughness',rough),('Coat Weight',coat),('Coat Roughness',.074)]:
        p.inputs[i].default_value=v
    return m
paint=mat('Petrol teal • lacquer',(.004,.059,.069),.77,.179,.54)
cream=mat('Ivory stripe',(.97,.718,.444),.12,.23,.5)
chrome=mat('Polished nickel',(.84,.82,.8),.96,.135)
alloy=mat('Machined aluminium',(.52,.48,.446),.86,.245)
black=mat('Recesses',(.004,.004,.005),0,.55)
rubber=mat('Tyre',(.014,.011,.011),.03,.49)
trim=mat('Black trim',(.022,.02,.018),.32,.33)
leather=mat('Charcoal hide',(.018,.016,.014),0,.45)
light=mat('Fluted reflector',(.67,.624,.54),.9,.184,.45)
amber=mat('Amber lens',(.92,.17,.009),.41,.177,.68)
wood=mat('Walnut',(.31,.114,.039),.1,.24)
glass=mat('Smoked glass',(.033,.045,.042),.002,.36,0)
glass.node_tree.nodes.get('Principled BSDF').inputs['Alpha'].default_value=.626
glass.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.048
black.node_tree.nodes.get('Principled BSDF').inputs['Specular IOR Level'].default_value=.052
grille=mat('Anodised bars',(.052,.043,.036),.76,.34)
def mesh(n,vs,fs,m,smooth=True,bev=0):
    data=bpy.data.meshes.new(n)
    data.from_pydata(vs,[],fs)
    data.update()
    o=bpy.data.objects.new(n,data)
    col.objects.link(o)
    data.materials.append(m)
    if smooth: data.polygons.foreach_set('use_smooth',[True]*len(fs))
    if bev:
        mod=o.modifiers.new('Rounded edges','BEVEL')
        mod.width=bev
        mod.segments=4
        o.modifiers.new('Normals','WEIGHTED_NORMAL')
    return o
def grid(n,rows,m,wrap=False,smooth=True):
    a=len(rows[0]); fs=[]
    for j in range(len(rows)-1):
        for i in range(a if wrap else a-1):
            k=j*a+i; b=j*a+(i+1)%a
            fs.append((k,b,b+a,k+a))
    return mesh(n,[p for row in rows for p in row],fs,m,smooth)
def lines(n,paths,m,r=.005,loop=False):
    d=bpy.data.curves.new(n,'CURVE')
    d.dimensions='3D';d.bevel_depth=r;d.bevel_resolution=3;d.use_fill_caps=True
    for path in paths:
        s=d.splines.new('POLY')
        s.points.add(len(path)-1)
        s.points.foreach_set('co',[a for p in path for a in (*p,1)])
        s.use_cyclic_u=loop
    o=bpy.data.objects.new(n,d);col.objects.link(o);d.materials.append(m)
    return o
def line(n,p,m,r=.005,loop=False):return lines(n,[p],m,r,loop)
def box(n,c,d,m,b=.01,angle=0):
    vs=[(x*d[0]/2,y*d[1]/2,z*d[2]/2) for x in (-1,1) for y in (-1,1) for z in (-1,1)]
    o=mesh(n,vs,[(0,1,3,2),(6,7,5,4),(4,5,1,0),(2,3,7,6),(0,2,6,4),(5,7,3,1)],m,False,b)
    o.location=c;o.rotation_euler.y=angle
    return o
def seq(a,b,n=40):return [a+(b-a)*i/n for i in range(n+1)]
def angles(n=64):return seq(0,2*pi,n)[:-1]
def oval(n,c,s,m):
    x,y,z=c;u,v,w=s
    return grid(n,[[(x+u*cos(t)*cos(a),y+v*cos(t)*sin(a),z+w*sin(t)) for a in angles(40)] for t in seq(-pi/2,pi/2,22)],m,True)
def interp(x,pts):
    if x<=pts[0][0]:return pts[0][1]
    for i in range(len(pts)-1):
        a,b=pts[i];c,d=pts[i+1]
        if x<=c:
            u,v=pts[max(0,i-1)];w,h=pts[min(i+2,len(pts)-1)]
            t=(x-a)/(c-a)
            return b+(d-b)*t*t*(3-2*t)+(c-a)*t*(1-t)*((1-t)*(d-v)/(c-u)-t*(h-b)/(w-a))
    return pts[-1][1]
def roundpoly(pts,count=3):
    for _ in range(count):
        pts=[tuple(a*t+b*(1-t) for a,b in zip(p,q)) for p,q in zip(pts,pts[1:]+pts[:1]) for t in (.77,.23)]
    return pts
def patch(n,pts,m):
    center=tuple(sum(c)/len(c) for c in zip(*pts))
    return mesh(n,[center]+pts,[(0,i+1,(i+1)%len(pts)+1) for i in range(len(pts))],m)
group('01   Coachwork')
front=1.47; rear=-1.38; axle=.376
xf=2.25; xr=-2.35
def arch(x):return min(abs(x-front),abs(x-rear))
def low(x):
    d=arch(x)
    if d<=.411:return axle+sqrt(max(0,.411**2-d*d))
    return max(.142+.144*max(0,(abs(x)-1.9)*2.2)**2+.02*exp(-((x-2.103)/.193)**2),axle-.245*sqrt(min(1,(d-.411)/.13)))
def shoulder(x):
    return interp(x,[(-2.35,.751),(-2.2,.877),(-1.64,.932),(-1.32,.943),(-.86,.912),(-.2,.901),(.49,.922),(1.4,.942),(1.83,.903),(2.15,.796),(2.25,.73)])
def wid(x):
    return interp(x,[(-2.35,.81),(-2.13,.951),(-1.42,.998),(-.64,.927),(.45,.919),(1.37,.992),(1.78,.972),(2.14,.92),(2.25,.884)])
def side(x,z):
    h=shoulder(x)
    return wid(x)-.082*max(0,(.49-z)/.36)**2-.058*((z-.625)/.42)**2-.101*max(0,(z-h+.138)/.138)**3+.023*exp(-((arch(x)-.24)/.29)**2)*exp(-((z-low(x))/.065)**2)
def roofline(x):
    return interp(x,[(-2.35,.77),(-2.15,.903),(-1.8,.956),(-1.26,.988),(-.27,.979),(.47,.97),(1.3,.918),(1.95,.81),(2.25,.728)])
def deck(x,u):
    s=shoulder(x); w=side(x,s)
    v=abs(u); h=roofline(x)
    scoop=.038*exp(-((x-1.17)/.77)**4)/(1+exp((v-.375)*45))
    return x+max(0,(x-2.015)/.235)**2*(.102-.106*(w/.87)**1.33),w*u,h+(s-h)*v**4+.016*(1-v*v)+scoop
xs=sorted(set(seq(xr,xf,230)+[c+s*.411*cos(a) for c in (front,rear) for s in (-1,1) for a in seq(0,pi/2,48)]+[c+s*(.411+d) for c in (front,rear) for s in (-1,1) for d in (.0001,.001,.003,.007,.014,.022,.035,.05,.08,.11,.13)]))
xs=sorted({round(x,6) for x in xs})
grid('Bonnet & rear deck',[[deck(x,u) for u in seq(-1,1,100)] for x in xs],paint)
for s in (-1,1):
    def sx(x,z):
        y=side(x,z)
        f=max(0,(x-2.015)/.235)**2
        return (x+f*(.102-.106*(abs(y)/.87)**1.33-.098*max(0,(.41-z)/.22)**2),s*y,z)
    grid('Flared quarter panels',[[sx(x,z) for z in seq(low(x),shoulder(x),32)] for x in xs],paint)
    grid('Inner fenders',[[sx(x,low(x)),(x,s*.535,low(x))] for x in xs],black)
    for c in (front,rear):
        sub=[x for x in xs if abs(x-c)<.53]
        line('Rolled wheel opening',[sx(x,low(x)) for x in sub],paint,.006)
    def door(x,z):return x,s*(side(x,z)+.001),z
    path=[(.43,.921),(.365,.846),(.309,.491),(.34,.244),(.335,.233),(-.78,.236),(-.842,.273),(-.949,.49),(-.94,.783),(-.88,.918)]
    path=roundpoly(path,3)
    line('Door shut', [door(*p) for p in path],black,.0029)
    line('Sill trim',[door(x,.223) for x in seq(-.773,.332)],trim,.003)
    line('Bonnet gaps',[deck(x,s*.845) for x in seq(.51,xf,80)],black,.003)
    oval('Handle recess',door(-.761,.802),(.115,.009,.024),trim)
    line('Pull handle',[(-.761+t,s*(side(-.761+t,.802)+.023-.017*(t/.09)**4),.804) for t in seq(-.09,.09)],chrome,.011)
    oval('Lock',door(-.831,.742),(.017,.011,.019),chrome)
    oval('Key',(-.831,s*(side(-.831,.742)+.011),.742),(.003,.002,.01),trim)
def stripe(x,y):
    _,w,_=deck(x,1)
    return deck(x,0)[0],y,deck(x,y/w)[2]+.0015
grid('Single offset stripe',[[stripe(x,y) for y in seq(-.116,-.022,8)] for x in xs],cream)
box('Chassis',(0,0,.17),(3.95,1.14,.112),black,.044)
group('02   Fastback & glass')
def top(x):
    return interp(x,[(-2.15,.868),(-1.74,1.041),(-1.21,1.284),(-.751,1.409),(-.32,1.422),(-.112,1.402),(-.045,1.378),(.5,.965),(.59,.9)])
def edge(z):return .778-.286*(z-.93)-.069*(z-.93)**2
def canopy(x,u,offset=0):
    z=top(x)
    return x,u*edge(z),z+.042*(1-u*u)+offset
def cover(a,b,m,name):
    grid(name,[[canopy(x,u) for u in seq(-1,1,52)] for x in seq(a,b,70)],m)
cover(-2.15,-1.86,paint,'Tail')
cover(-1.86,-.95,glass,'Rear glass')
cover(-.95,-.06,paint,'Crown')
cover(-.06,.518,glass,'Windscreen')
cover(.518,.59,paint,'Cowl')
for a,b in [(-2.15,-1.86),(-.95,-.06)]:
    grid('Ivory',[[canopy(x,y/edge(top(x)),.0025) for y in (-.116,-.022)] for x in seq(a,b)],cream)
for x in [-1.86,-.95,-.06,.508]:
    line('Weatherstrip',[canopy(x,u) for u in seq(-1,1)],trim,.014)
    line('Window surround',[canopy(x,u,.01) for u in seq(-1,1)],chrome,.006)
for s in [-1,1]:
    def window(x,z,d=0):return x,s*(edge(z)+d),z
    def pane(x,v,d=0):return window(x,.978+v*(top(x)-.978),d)
    def region(a,b,m):
        grid('Window' if m==glass else 'Pillar',[[window(x,z) for z in seq(.864 if m==paint else .978,top(x),20)] for x in seq(a,b,60)],m)
    region(-2.15,-1.254,paint)
    region(-1.254,.409,glass)
    region(.409,.59,paint)
    grid('Belt',[[window(x,z) for z in seq(.86,.978,10)] for x in seq(-1.254,.409)],paint)
    grid('Roof side rail',[[pane(x,t,.001) for t in seq(.941,1,5)] for x in seq(-1.254,.409,100)],paint)
    win=[(-1.254,1.081),(-1.253,1.21),(-1.176,top(-1.176)-.031)]+[(x,top(x)-.029) for x in seq(-1.12,.352,60)]+[(.405,.999),(.392,.978),(.31,.978),(-1.077,.978),(-1.24,1.01)]
    win=roundpoly(win,2)
    line('Gasket',[window(x,z,.003) for x,z in win],trim,.015,True)
    line('Brightwork',[window(x,z,.017) for x,z in win],chrome,.006,True)
    for a,b,d in [(-.86,-.688,.012),(.38,-.116,.019),(-1.259,-1.229,.013)]:
        line('Divider',[window(a+t*(b-a),.98+t*(top(b)-1),.003) for t in seq(0,1)],trim,d+.007)
        line('Divider trim',[window(a+t*(b-a),.98+t*(top(b)-1),d+.006) for t in seq(0,1)],chrome,d*.49)
    line('A pillar',[canopy(x,s) for x in seq(-.111,.531)],paint,.021)
    line('Windshield trim',[canopy(x,s*.966,.011) for x in seq(-.059,.511)],chrome,.008)
    line('Sail',[canopy(x,s) for x in seq(-2.065,-.91)],paint,.015)
    for i in range(6):
        a=-1.599+i*.046
        line('Louvres',[window(a+.048*t,1.011+(top(a+.043)-1.063)*t,.009) for t in seq(0,1,8)],black,.017)
    box('Seat cushion',(-.41,s*.37,.596),(.51,.565,.167),leather,.07)
    box('Backrest',(-.58,s*.37,.914),(.213,.51,.63),leather,.098,-.196)
    for i in range(-3,4):
        box('Pleats',(-.476,s*.37+i*.06,.911),(.065,.063,.543),leather,.029,-.196)
    line('Mirror arm',[(.196,s*.817,.914),(.177,s*.866,.935),(.268,s*.97,1.031)],chrome,.013)
    oval('Mount',(.19,s*.832,.916),(.068,.04,.019),chrome)
    oval('Bullet mirror',(.268,s*.97,1.039),(.066,.07,.066),chrome)
    oval('Mirror glass',(.223,s*.97,1.039),(.024,.058,.053),alloy)
    y=s*.34
    line('Wiper arm',[(.51,y+.277,.997),(.477,y,1.06),(.45,y-.137,1.075)],chrome,.005)
    line('Blade',[canopy(.464,y+u,.024) for u in seq(-.346,.314)],trim,.009)
box('Rear bench',(-1.136,0,.878),(.26,1.42,.344),leather,.089,-.23)
box('Dashboard',(.272,0,.893),(.464,1.46,.164),leather,.045)
box('Mirror',(.004,0,1.326),(.046,.312,.072),trim,.023)
line('Stalk',[(0,0,1.326),(-.078,0,1.45)],trim,.009)
line('Steering wheel',[(-.054+sin(t)*.049,.388+cos(t)*.174,.969+sin(t)*.161) for t in angles()],wood,.013,True)
group('03   Front clip')
def face(y,z,d=0):return 2.356-.106*(abs(y)/.87)**1.33-.098*max(0,(.41-z)/.22)**2+d,y,z
def rr(w,h,r,cy,cz):
    return [(cy+sy*(w-r)+r*cos(t),cz+sz*(h-r)+r*sin(t)) for i,(sy,sz) in enumerate([(1,1),(-1,1),(-1,-1),(1,-1)]) for t in seq(i*pi/2,(i+1)*pi/2,12)]
def panel(name,w,h,r,y,z,m,d,lip,b):
    ring=rr(w,h,r,y,z)
    dense=[]
    for p,q in zip(ring,ring[1:]+ring[:1]):
        length=max(abs(p[0]-q[0]),abs(p[1]-q[1]))
        dense.extend([(p[0]+(q[0]-p[0])*k,p[1]+(q[1]-p[1])*k) for k in seq(0,1,1+int(length/.026))[:-1]])
    ring=dense
    grid(name,[[face(y+(a-y)*t,z+(c-z)*t,d) for a,c in ring] for t in seq(.0001,1,20)],m,True)
    line(name+' bezel',[face(a,c,d+.002) for a,c in ring],lip,b,True)
def nose(t,u):
    y=.873*u
    z=low(xf)+(shoulder(xf)-low(xf))*t
    z+=t*(deck(xf,u)[2]-shoulder(xf))
    y=u*side(xf,z)
    return face(y,z,-.004)
grid('Nose',[[nose(t,u) for u in seq(-1,1,128)] for t in seq(0,1,48)],paint)
grid('Bonnet leading edge',[[deck(xf,u),nose(1,u)] for u in seq(-1,1,128)],paint)
grid('Stripe lip',[[stripe(xf,y),face(y,.751)] for y in (-.116,-.022)],cream)
for s in (-1,1):
    grid('Corner return',[[nose(t,s),sx(xf,nose(t,s)[2])] for t in seq(0,1)],paint)
def lower(u,t):
    x,y,z=nose(0,u)
    k=abs(u)**5
    return x-(.272-.138*k)*t,y*(1-.077*t),z-(.087-.003*k)*sin(t*pi/2)
grid('Lower valance',[[lower(u,t) for u in seq(-1,1,100)] for t in seq(0,1,24)],paint)
for s in (-1,1):
    def rolled(t,v):
        x=xf-.235*t
        p=Vector(lower(s,t)); q=Vector(sx(x,low(x)))
        return p.lerp(q,v)+Vector((.015*t,s*.012*t,-.013*t))*sin(v*pi)
    grid('Valance ends',[[rolled(t,v) for v in seq(0,1,14)] for t in seq(0,1,36)],paint)
panel('Grille',.843,.133,.094,0,.583,black,.016,trim,.009)
panel('Air intake',.487,.051,.024,0,.329,black,.004,trim,.005)
for z in seq(.472,.693,12):
    line('Grille bar',[face(y,z,.025) for y in seq(-.533,.533)],grille,.0024)
for y in seq(-.446,.446,6):
    line('Support',[face(y,z,.018) for z in (.46,.694)],trim,.003)
for s in (-1,1):
    panel('Indicator',.091,.032,.01,s*.649,.34,amber,.018,chrome,.004)
    for y in seq(.574,.724,18):
        line('Prisms',[face(y*s,z,.022) for z in (.312,.36)],amber,.002)
    for y in (s*.509,s*.723):
        z=.58
        def lamp(a,r,d):return face(y+r*cos(a),z+r*sin(a),d)
        for r,d,m,b in [(.099,.028,black,.013),(.088,.039,chrome,.005),(.082,.039,trim,.003)]:
            line('Headlamp bezel',[lamp(a,r,d) for a in angles()],m,b,True)
        grid('Sealed beam',[[lamp(a,.082*sin(t),.038+.028*cos(t)) for a in angles(80)] for t in seq(0,pi/2,21)],light,True)
        lines('Fluted optic',[[face(y+u,z+v,.039+.028*sqrt(max(0,1-(u*u+v*v)/.082**2))) for v in seq(-sqrt(.081**2-u*u),sqrt(.081**2-u*u),35)] for u in seq(-.08,.08,34)],alloy,.00167)
        oval('Bulb',face(y,z,.066),(.005,.019,.013),chrome)
bumper=[face(y,.412,.056) for y in seq(-.85,.85,76)]
for s in [-1,1]:
    ends=[(2.315-.105*(1-cos(t)),s*(.85+.071*sin(t)),.412) for t in seq(0,pi/2,15)]+[(2.085,s*.935,.411),(2.039,s*.932,.423)]
    bumper=ends[::-1]+bumper if s<0 else bumper+ends
line('Blade bumper',bumper,chrome,.028)
for s in (-1,1):
    oval('Blade ends',(2.039,s*.932,.423),(.027,.027,.028),chrome)
    oval('Bumper bolt',(2.074,s*.96,.421),(.006,.005,.006),alloy)
    line('Bonnet return seam',[deck(xf,s*.845),nose(1,s*.845),nose(.96,s*.745)],black,.0026)
line('Bonnet lip',[nose(.998,u) for u in seq(-1,1,128)],paint,.0046)
line('Rear bumper',[(-2.084,-.964,.615),(-2.237,-.942,.626),(-2.35,-.87,.63),(-2.396,-.75,.63),(-2.396,.75,.63),(-2.35,.87,.63),(-2.145,.94,.643)],chrome,.031)
box('Tail panel',(-2.332,0,.543),(.092,1.6,.46),paint,.045)
red=mat('Ruby taillights',(.38,.007,.003),.32,.185,.58)
box('Tail recess',(-2.384,0,.67),(.037,1.42,.157),trim,.018)
for s in [-1,1]:
    for i in range(3):
        y=s*(.391+i*.113)
        box('Tail surround',(-2.406,y,.686),(.025,.09,.11),chrome,.011)
        box('Tail lens',(-2.422,y,.686),(.021,.076,.097),red,.01)
    oval('Bumper ends',(-2.084,s*.964,.615),(.035,.032,.031),chrome)
    oval('Bolt',(-2.123,s*.99,.617),(.008,.007,.008),alloy)
for s in (-1,1):
    for c in (rear,front):
        group('04   '+('Front' if c>0 else 'Rear')+(' left' if s==1 else ' right'))
        def wheel(r,a,d):return (c+r*cos(a),s*(.972+1.18*d),axle+r*sin(a))
        def lathe(n,profile,m,res=96):
            return grid(n,[[wheel(r,a,d) for a in angles(res)] for r,d in profile],m,True)
        def hoop(n,r,d,m,h):return line(n,[wheel(r,a,d) for a in angles(100)],m,h,True)
        lathe('Sidewall',[(.274,-.22),(.275,-.019),(.28,-.003),(.306,.003),(.33,.0055),(.348,.002),(.369,-.015),(.381,-.041),(.381,-.215),(.37,-.237),(.347,-.256),(.304,-.26),(.27,-.243)],rubber,144)
        for r,d in [(.307,.003),(.312,.003),(.356,-.004),(.359,-.0065)]:
            hoop('Sidewall ridge',r,d,rubber,.0016)
        for d in seq(-.189,-.065,4):hoop('Tread channels',.383,d,black,.005)
        lines('Tyre sipes',[[wheel(r,a+offset,d) for r,offset,d in [(.355,0,-.006),(.369,.006,-.016),(.383,.014,-.041),(.383,.048,-.12),(.383,.014,-.215),(.37,.006,-.237),(.36,0,-.25)]] for a in angles(76)],black,.0027)
        lathe('Deep dish rim',[(.27,-.246),(.289,-.245),(.289,-.235),(.288,-.004),(.282,.003),(.274,.005),(.27,.001),(.267,-.005),(.261,-.041),(.257,-.046),(.243,-.048),(.24,-.061),(.237,-.24)],chrome)
        hoop('Lip',.277,.004,alloy,.003)
        hoop('Inner bevel',.26,-.042,alloy,.004)
        lathe('Brake disc',[(0,-.143),(.189,-.143),(.192,-.136),(.192,-.118),(.19,-.113),(.057,-.113),(.05,-.076),(0,-.076)],alloy)
        lathe('Hub',[(0,-.092),(.068,-.092),(.075,-.055),(.072,-.042),(.054,-.034),(.043,-.027),(.043,-.007),(.036,-.002),(0,-.002)],chrome)
        hoop('Cap',.035,-.002,alloy,.003)
        for a in angles(5):
            a+=.171
            profile=[(.05,.027,-.038),(.096,.019,-.043),(.181,.028,-.028),(.214,.042,-.029),(.24,.052,-.047),(.249,.052,-.072)]
            vs=[]
            for r,w,d in profile:
                for t,k in [(-1,-.028),(-1,-.004),(-.858,0),(.858,0),(1,-.004),(1,-.028)]:
                    vs.append(wheel(sqrt(r*r+(w*t)**2),a+atan2(w*t,r),d+k))
            fs=[(i*6+j,i*6+(j+1)%6,(i+1)*6+(j+1)%6,(i+1)*6+j) for i in range(len(profile)-1) for j in range(6)]
            mesh('Forged spoke',vs,fs,alloy,False,.0031)
            for k in (-.875,.875):
                line('Polished edge',[wheel(sqrt(r*r+(w*k)**2),a+atan2(w*k,r),d) for r,w,d in profile],chrome,.0026)
            oval('Seat',wheel(.055,a+pi/5,-.035),(.016,.011,.016),trim)
            oval('Lug',wheel(.055,a+pi/5,-.026),(.01,.013,.01),chrome)
        def studs(n,r,d,w,m,count):
            vs=[];fs=[]
            for a in angles(count):
                center=Vector(wheel(r,a,d));k=len(vs)
                for h,v in [(0,w),(.003,w),(.004,w*.68)]:
                    for b in angles(6):vs.append(center+Vector((v*cos(b),s*h,v*sin(b))))
                for i in range(12):
                    j=(i//6)*6+(i+1)%6
                    fs.append((k+i,k+j,k+j+6,k+i+6))
                fs.append(tuple(range(k+12,k+18)))
            mesh(n,vs,fs,m,False)
        studs('Rim fasteners',.25,-.046,.0067,trim,35)
        studs('Disc drilling',.178,-.115,.0045,trim,44)
group('05   Studio')
floor=mat('Warm cement',(.37,.305,.27),0,.285)
nt=floor.node_tree
def node(t):return nt.nodes.new(t)
def link(a,b):nt.links.new(a,b)
p=nt.nodes.get('Principled BSDF')
noise=node('ShaderNodeTexNoise');noise.inputs['Scale'].default_value=19;noise.inputs['Detail'].default_value=6
link(node('ShaderNodeTexCoord').outputs['Object'],noise.inputs[0])
ramp=node('ShaderNodeValToRGB')
ramp.color_ramp.elements[0].color=(.125,.101,.09,1)
ramp.color_ramp.elements[1].color=(.396,.321,.284,1)
link(noise.outputs[0],ramp.inputs[0]);mix=node('ShaderNodeMixRGB');mix.inputs[2].default_value=(.092,.083,.075,1)
link(ramp.outputs[0],mix.inputs[1]);link(node('ShaderNodeLightPath').outputs['Is Glossy Ray'],mix.inputs[0]);link(mix.outputs[0],p.inputs['Base Color'])
bump=node('ShaderNodeBump');bump.inputs['Strength'].default_value=.23;bump.inputs['Distance'].default_value=.002
link(noise.outputs[0],bump.inputs['Height']);link(bump.outputs[0],p.inputs['Normal'])
box('Floor',(0,0,-.052),(50,50,.1),floor,0)
a=.555
back=mat('Backdrop',(.312,.249,.217),0,.84)
def studio(x,y,z):return x*sin(a)-y*cos(a),x*cos(a)+y*sin(a),z
grid('Studio sweep',[[studio(x,y,z) for x in (-24,24)] for y,z in [(3,-.01)]+[(3+2*sin(t),1.99-2*cos(t)) for t in seq(.01,pi/2)]+[(5,12)]],back).visible_glossy=False
def aim(o,v):o.rotation_euler=Vector(v).to_track_quat('-Z','Y').to_euler()
def area(n,loc,power,w,h,target=(0,0,.57),color=(1,.917,.843)):
    data=bpy.data.lights.new(n,'AREA')
    data.shape='RECTANGLE';data.size=w;data.size_y=h;data.energy=power;data.color=color
    o=bpy.data.objects.new(n,data);col.objects.link(o);o.location=loc;aim(o,Vector(target)-Vector(loc))
area('Key',(-.6,-3.4,4.8),265,4.4,.71)
area('Rim sparkle',(3,-4.65,1.05),72,.41,1.45)
area('Front strip',(4,-2.9,2.621),162,2.9,.4)
area('Edge',(-3.58,.924,3.687),352,3.74,.73)
area('Overhead',(1,2.73,4.7),178,4.32,1.08)
area('Headlight reflection',(4.404,2.9,1.535),78,2.4,.214)
area('Low fill',(4,-1.4,.71),19,2.74,.21)
area('Wheel strip',(-2,-3.1,1.9),65,3.85,.213)
area('Reflection panel',(-3.4,-1.8,2.3),21,.46,1.92)
area('Background',studio(.15,1.01,3.2),210,6,2.2,studio(0,5,1.32))
world=bpy.data.worlds.new('Studio ambient');sc.world=world;world.use_nodes=True
world.node_tree.nodes.get('Background').inputs[0].default_value=(.137,.128,.116,1)
for x,y,z,w,h in [(-8,0,1.8,10,3.6),(0,-8,1.09,14,2.18),(1,8,1.09,14,2.18)]:
    o=box('Flag',(x,y,z),(.01,w,h) if x==-5 else (w,.01,h),black,0)
    o.visible_camera=False;o.visible_shadow=False;o.visible_diffuse=False
cam=bpy.data.cameras.new('Portrait lens')
camera=bpy.data.objects.new('Hero',cam);col.objects.link(camera);sc.camera=camera
camera.location=studio(0,-8.75,1.535)
aim(camera,studio(0,1,-.09))
cam.lens=3140*36/1536
cam.shift_x=(768-668)/1536
cam.shift_y=(446-512)/1536
sc.render.engine='CYCLES'
sc.cycles.device='CPU';sc.cycles.samples=16;sc.cycles.use_denoising=True
sc.cycles.max_bounces=6
sc.render.resolution_x=1536;sc.render.resolution_y=1024;sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
