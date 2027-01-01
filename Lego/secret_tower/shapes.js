// Draws the pieces that are not plain bricks. Sizes are studs; a plate is P high. x is mirrored in the scene.
function special(p,P,colour,mat){const[g,c,x,y,z,w,h,d,s]=p,H=h*P,G=new THREE.Group(),kind=s.replace(/[+-][xz]$/,''),dir=s.slice(-2);
 const add=(geo,m,X,Y,Z)=>{const q=new THREE.Mesh(geo,m||mat(c));q.position.set(X||0,Y||0,Z||0);q.castShadow=q.receiveShadow=true;G.add(q);return q};
 const box=(a,b,e,X,Y,Z,m)=>add(new THREE.BoxGeometry(a,b,e),m,X,Y,Z),stud=(X,Y,Z,m)=>add(new THREE.CylinderGeometry(.3,.3,.2,16),m,X,Y+.1,Z);
 const ext=(pts,len,hole)=>{const q=new THREE.Shape();pts.forEach((v,i)=>i?q.lineTo(v[0],v[1]):q.moveTo(v[0],v[1]));if(hole)hole(q);const e=new THREE.ExtrudeGeometry(q,{depth:len,bevelEnabled:false,curveSegments:24});e.translate(0,0,-len/2);return e};
 if(kind=='slope'||kind=='steep'){const len=(dir[1]=='x'?d:w)-.04,m=add(ext([[-.98,-H/2],[.98,-H/2],[.98,H/2-.02],[0,H/2-.02],[-.98,-H/2+.18]],len));
  // profile's low side is local -x; turn it to face the way the piece slopes
  m.rotation.y={'-x':Math.PI,'+x':0,'-z':-Math.PI/2,'+z':Math.PI/2}[dir];
  const lo=dir[0]=='-'?-1:1;for(let i=0;i<(dir[1]=='x'?d:w);i++)dir[1]=='x'?stud(lo*.5,H/2,i+.5-d/2):stud(i+.5-w/2,H/2,-lo*.5)}
 else if(kind=='side'){const X=dir[1]=='x',k=dir[0]=='+'?1:-1;box(X?w-.03:w-.04,H-.04,X?d-.04:d-.03,0,0,0);   // on its side: studs point left, right, front or back
  for(let i=0;i<(X?d:w);i++)for(let j=0;j<Math.round(h/2.5);j++){const q=stud(0,0,0),v=j+.5-H/2;if(X){q.rotation.z=Math.PI/2;q.position.set(-k*(w/2+.1),v,i+.5-d/2)}else{q.rotation.x=Math.PI/2;q.position.set(i+.5-w/2,v,k*(d/2+.1))}}}
 else if(kind=='arch'){add(ext([[-w/2+.02,-H/2],[-w/2+1,-H/2]],d-.04,q=>{q.absellipse(0,-H/2,w/2-1,H-.8*.55,Math.PI,0,true);q.lineTo(w/2-.02,-H/2);q.lineTo(w/2-.02,H/2-.02);q.lineTo(-w/2+.02,H/2-.02)}));for(let i=0;i<w;i++)stud(i+.5-w/2,H/2,0)}
 else if(kind=='window'){const t=w<d,L=t?d:w,D=2,In=new THREE.Group(),b=(a,q,e,X,Y,Z,m)=>{const k=box(a,q,e,X,Y,Z,m);G.remove(k);In.add(k)};
  b(L-.04,.4,D-.04,0,-H/2+.2,0);b(L-.04,.4,D-.04,0,H/2-.22,0);b(.35,H-.05,D-.04,-L/2+.2,0,0);b(.35,H-.05,D-.04,L/2-.2,0,0);
  const sm=mat(c=='red'?'gold':'yellow'),W=L/2-.42;for(const k of[-1,1]){const X=k*(W/2+.03),Z=-.78;for(const e of[-1,1]){b(.16,H-.85,.16,X+e*(W/2-.08),0,Z,sm);b(W,.16,.16,X,e*(H/2-.5),Z,sm)}if(c=='red')for(const e of[-1,1]){for(const v of[-.62,.62]){const l=box(.1,1.75,.1,X,v,Z,sm);G.remove(l);l.rotation.z=e*.72;In.add(l)}}else b(W,.16,.16,X,0,Z,sm)}
  if(t)In.rotation.y=x<6?-Math.PI/2:Math.PI/2;else if(z>5)In.rotation.y=Math.PI;G.add(In);for(let i=0;i<w;i++)for(let j=0;j<d;j++)stud(i+.5-w/2,H/2,j+.5-d/2)}
 else if(kind=='frame'){const t=w<d,L=t?d:w,In=new THREE.Group(),b=(a,q,X,Y)=>{const k=box(a,q,.96,X,Y,0);G.remove(k);In.add(k)};b(L-.04,.35,0,-H/2+.18);b(L-.04,.35,0,H/2-.2);b(.28,H-.05,-L/2+.16,0);b(.28,H-.05,L/2-.16,0);if(t)In.rotation.y=Math.PI/2;G.add(In);for(let i=0;i<L;i++)t?stud(0,H/2,i+.5-L/2):stud(i+.5-L/2,H/2,0)}
 else if(kind=='door'||kind=='bars'){const t=w<d,L=3.3,T=H-.85,In=new THREE.Group(),b=(a,q,e,X,Y,Z)=>{const k=box(a,q,e,X,Y,Z||0);G.remove(k);In.add(k)};
  if(kind=='door'){b(L,T*.55,.22,L/2,-T*.225);for(const X of[.17,L/2,L-.17])b(.3,T*.45,.22,X,T*.275);for(const Y of[.08,.27,.47])b(L,.3,.22,L/2,T*Y);const k=add(new THREE.CylinderGeometry(.22,.22,.6,14));G.remove(k);k.rotation.x=Math.PI/2;k.position.set(L-.4,-.2,0);In.add(k)}
  else{for(const X of[.1,1.13,2.17,L-.1])b(.2,T,.2,X,0);for(const Y of[-.49,-.17,.17,.49])b(L,.2,.2,L/2,T*Y);b(.7,.7,.26,L-.5,-.2)}
  if(t){In.position.set(0,0,-L/2);In.rotation.y=-Math.PI/2}else In.position.set(-L/2,0,-.1);G.add(In);G.userData.hinge=In;G.userData.turn=t?-Math.PI/2:0}
 else if(kind=='ice'){const sh=[[-8,-H/2],[8,-H/2],[8,H/2-1.2],[7,H/2-1.2],[7,H/2-.02],[-7,H/2-.02],[-7,H/2-1.2],[-8,H/2-1.2]],e=ext(sh,1.6,q=>{const o=new THREE.Path();o.moveTo(-4,-H/2+.4);o.lineTo(4,-H/2+.4);o.lineTo(4,1.6);o.absarc(0,1.6,4,0,Math.PI,false);o.lineTo(-4,-H/2+.4);q.holes.push(o)});add(e,null,0,0,-.6);
  for(const k of[-1,1]){box(3.6,1.2,3.9,k*6.15,-H/2+.6,0);box(.9,H-2.4,3.4,k*7.5,-.9,.2);for(const[X,q,m]of[[6.2,8,1],[5,5.6,1]]){const t=ext([[-.38,0],[.38,0],[.38,q-1.2],[0,q],[-.38,q-1.2]],.12);add(t,mat('ice dark'),k*X,-H/2+1.6,-1.46)}}
  for(let i=0;i<14;i++)stud(i-6.5,H/2,-.6)}
 else if(kind=='plant'){add(new THREE.CylinderGeometry(.42,.42,.4,14),null,0,-H/2+.2,0);for(let i=0;i<6;i++){const a=i*Math.PI/3+.3,r=1.35,m=box(1.5,.18,.3,Math.cos(a)*.75,.1+(i%2)*.15,Math.sin(a)*.75);m.rotation.y=-a;add(new THREE.SphereGeometry(.36,10,8),null,Math.cos(a)*r,.3+(i%2)*.15,Math.sin(a)*r)}add(new THREE.SphereGeometry(.4,10,8),null,0,.65,0)}
 else if(kind=='dish'){add(new THREE.ConeGeometry(2,1,36),null,0,-H/2+.55,0);stud(0,-H/2+.9,0)}
 else if(kind=='ladder'){const run=d-.4,len=Math.hypot(run,H),In=new THREE.Group(),b=(a,q,e,X,Y)=>{const k=box(a,q,e,X,Y,0);G.remove(k);In.add(k)};b(.22,len,.6,-1,0);b(.22,len,.6,1,0);for(let i=0;i<14;i++)b(2,.2,.25,0,(i+.5)/14*len-len/2);In.rotation.x=Math.atan2(run,H);G.add(In)}
 return G}
