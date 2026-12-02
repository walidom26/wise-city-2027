// Original WISE CITY vehicle GLB generator. Run with Node.js (no dependencies).
const fs = require("fs");
const path = require("path");
const OUT = process.argv[2] || "assets/models/generated_fleet";
const TAU = Math.PI * 2;
function makeVehicle(cfg) {
  const mats = [
    {name:"Pearlescent automotive paint",baseColorFactor:cfg.paint, metallicFactor:0.82,roughnessFactor:0.22},
    {name:"Smoked laminated glass",baseColorFactor:[0.035,0.065,0.085,0.88],metallicFactor:0.28,roughnessFactor:0.12,alphaMode:"BLEND",doubleSided:true},
    {name:"Satin black trim",baseColorFactor:[0.018,0.022,0.028,1],metallicFactor:0.35,roughnessFactor:0.31},
    {name:"Rubber",baseColorFactor:[0.012,0.014,0.017,1],metallicFactor:0,roughnessFactor:0.88},
    {name:"Brushed alloy",baseColorFactor:[0.52,0.57,0.62,1],metallicFactor:0.94,roughnessFactor:0.2},
    {name:"LED optics",baseColorFactor:[0.83,0.91,1,1],emissiveFactor:[0.72,0.82,1],metallicFactor:0.1,roughnessFactor:0.14},
    {name:"Rear light",baseColorFactor:[0.62,0.018,0.025,1],emissiveFactor:[0.32,0.004,0.006],roughnessFactor:0.2}
  ];
  const groups = mats.map(()=>({p:[],i:[]}));
  function tri(m,a,b,c){const g=groups[m],n=g.p.length/3;g.p.push(...a,...b,...c);g.i.push(n,n+1,n+2);}
  function quad(m,a,b,c,d){tri(m,a,b,c);tri(m,a,c,d);}
  function box(m,c,s){const [x,y,z]=c,[w,h,l]=s;const x0=x-w/2,x1=x+w/2,y0=y-h/2,y1=y+h/2,z0=z-l/2,z1=z+l/2;
    const v=[[x0,y0,z0],[x1,y0,z0],[x1,y1,z0],[x0,y1,z0],[x0,y0,z1],[x1,y0,z1],[x1,y1,z1],[x0,y1,z1]];
    [[0,3,2,1],[4,5,6,7],[0,4,7,3],[1,2,6,5],[0,1,5,4],[3,7,6,2]].forEach(f=>quad(m,...f.map(i=>v[i])));
  }
  function loft(m,sections,segments=24){ // section: [z,width,bottomY,topY,topWidth]
    const rings=sections.map(([z,w,bot,top,tw])=>Array.from({length:segments},(_,j)=>{const a=TAU*j/segments;const c=Math.cos(a),s=Math.sin(a);return [w*c,bot+(top-bot)*(s+1)/2,z];}));
    for(let r=0;r<rings.length-1;r++)for(let j=0;j<segments;j++){const k=(j+1)%segments;quad(m,rings[r][j],rings[r][k],rings[r+1][k],rings[r+1][j]);}
    const cap=(ring,reverse)=>{for(let j=1;j<segments-1;j++)reverse?tri(m,ring[0],ring[j+1],ring[j]):tri(m,ring[0],ring[j],ring[j+1]);};cap(rings[0],true);cap(rings[rings.length-1],false);
  }
  function cylinderX(m,x,y,z,r,len,segments=24){const a=[],b=[];for(let j=0;j<segments;j++){const t=TAU*j/segments;a.push([x-len/2,y+r*Math.cos(t),z+r*Math.sin(t)]);b.push([x+len/2,y+r*Math.cos(t),z+r*Math.sin(t)]);}
    for(let j=0;j<segments;j++){const k=(j+1)%segments;quad(m,a[j],b[j],b[k],a[k]);}
    for(let j=1;j<segments-1;j++){tri(m,[x-len/2,y,z],a[j+1],a[j]);tri(m,[x+len/2,y,z],b[j],b[j+1]);}
  }
  function panel(m,a,b,c,d){quad(m,a,b,c,d);}
  const L=cfg.length,W=cfg.width,H=cfg.height, wheelR=cfg.wheelR;
  loft(0,[[-L*.50,W*.39,.48,.92,W*.39],[-L*.43,W*.48,.43,1.08,W*.48],[-L*.18,W*.50,.42,1.12,W*.50],[L*.18,W*.50,.42,1.12,W*.50],[L*.43,W*.47,.44,1.04,W*.47],[L*.50,W*.38,.52,.91,W*.38]],32);
  // Sculpted upper cabin, tapered at front and rear.
  const cabFront=-L*.27,cabRear=L*.24, roofY=H*.88;
  loft(0,[[cabFront,W*.34,.99,roofY*.91,W*.30],[-L*.12,W*.37,1.02,roofY,W*.34],[L*.12,W*.35,1.02,roofY,W*.33],[cabRear,W*.29,.98,roofY*.88,W*.26]],24);
  // Panoramic windshield and rear glass.
  panel(1,[-W*.31,1.02,cabFront+.045],[W*.31,1.02,cabFront+.045],[W*.275,roofY*.87,-L*.105],[-W*.275,roofY*.87,-L*.105]);
  panel(1,[-W*.265,roofY*.86,L*.105],[W*.265,roofY*.86,L*.105],[W*.25,1.00,cabRear-.035],[-W*.25,1.00,cabRear-.035]);
  // Side glazing with a divided rear quarter.
  for(const side of [-1,1]){
    const x=side*W*.365;
    panel(1,[x,1.035,-L*.235],[x,1.035,-L*.035],[side*W*.335,roofY*.91,-L*.07],[side*W*.315,roofY*.88,-L*.205]);
    panel(1,[x,1.035,-L*.005],[x,1.035,L*.205],[side*W*.29,roofY*.86,L*.18],[side*W*.33,roofY*.90,L*.015]);
    // beltline chrome, door handles, mirrors
    box(4,[side*W*.497,.88,-.02],[.018,.025,L*.43]);
    for(const z of [-L*.13,L*.13])box(2,[side*W*.50,.91,z],[.025,.035,.14]);
    box(2,[side*W*.48,1.13,-L*.22],[.16,.09,.19]);
    // wheel arch trim and wheels
    for(const z of [-L*.31,L*.31]){
      cylinderX(3,side*W*.47,wheelR,z,wheelR,.20,32);
      cylinderX(4,side*(W*.47+.105),wheelR,z,wheelR*.57,.018,32);
      cylinderX(2,side*(W*.47+.117),wheelR,z,wheelR*.29,.022,24);
      for(let k=0;k<10;k++){const a=TAU*k/10;box(4,[side*(W*.47+.13),wheelR+Math.cos(a)*wheelR*.34,z+Math.sin(a)*wheelR*.34],[.018,.035,.11]);}
      // wheel arch accent arcs
      for(let k=0;k<15;k++){const a=Math.PI*k/14;const yy=wheelR+Math.cos(a)*(wheelR+.045),zz=z+Math.sin(a)*(wheelR+.045);box(2,[side*W*.505,yy,zz],[.025,.035,.055]);}
    }
  }
  // Front/rear fascia, grille, lower intakes, lamps and exhausts.
  box(2,[0,.61,-L*.492],[W*.72,.18,.07]);
  box(2,[0,.64,-L*.505],[W*.42,.12,.035]);
  for(const side of [-1,1]){
    box(5,[side*W*.32,.82,-L*.505],[.30,.075,.035]);
    box(2,[side*W*.34,.62,-L*.50],[.24,.055,.045]);
    box(6,[side*W*.34,.79,L*.495],[.28,.085,.035]);
    cylinderX(4,side*W*.30,.50,L*.49,.045,.08,16);
  }
  box(4,[0,.57,-L*.508],[W*.30,.018,.018]);
  box(2,[0,.58,L*.505],[W*.42,.08,.04]);
  // Hood creases and roof details.
  for(const side of [-1,1]){
    box(4,[side*W*.22,1.075,-L*.37],[.018,.012,L*.20]);
    box(2,[side*W*.12,roofY+.012,.02],[.018,.012,L*.32]);
  }
  // Cabin interior hints: seats and dashboard visible through glass.
  for(const row of [-.13,.12])for(const side of [-1,1]){
    box(2,[side*W*.16,.79,row],[.22,.30,.20]);
    box(2,[side*W*.16,.94,row-.065],[.22,.10,.06]);
  }
  box(2,[0,.88,-L*.19],[W*.54,.09,.12]);
  // Door seam lines as fine satin strips.
  for(const side of [-1,1])for(const z of [-.02,.10])box(2,[side*W*.501,.76,z],[.012,.008,.22]);
  // Build indexed normals by accumulating face normals over shared positions.
  const meshes=[];
  for(let mi=0;mi<groups.length;mi++){
    const g=groups[mi];if(!g.p.length)continue;
    const map=new Map(),pos=[],idx=[];
    for(let k=0;k<g.p.length;k+=3){const key=g.p[k].toFixed(5)+","+g.p[k+1].toFixed(5)+","+g.p[k+2].toFixed(5);let n=map.get(key);if(n===undefined){n=pos.length/3;map.set(key,n);pos.push(g.p[k],g.p[k+1],g.p[k+2]);}idx.push(n);}
    const normals=new Array(pos.length).fill(0);
    for(let k=0;k<idx.length;k+=3){const ia=idx[k]*3,ib=idx[k+1]*3,ic=idx[k+2]*3;
      const ax=pos[ib]-pos[ia],ay=pos[ib+1]-pos[ia+1],az=pos[ib+2]-pos[ia+2],bx=pos[ic]-pos[ia],by=pos[ic+1]-pos[ia+1],bz=pos[ic+2]-pos[ia+2];
      const nx=ay*bz-az*by,ny=az*bx-ax*bz,nz=ax*by-ay*bx;
      for(const q of [ia,ib,ic]){normals[q]+=nx;normals[q+1]+=ny;normals[q+2]+=nz;}
    }
    for(let k=0;k<normals.length;k+=3){const l=Math.hypot(normals[k],normals[k+1],normals[k+2])||1;normals[k]/=l;normals[k+1]/=l;normals[k+2]/=l;}
    meshes.push({material:mi,positions:pos,normals,indices:idx});
  }
  return {mats,meshes};
}
function glb(model){
  const chunks=[],views=[],accessors=[];let offset=0;
  function append(arr,componentType,type,target,minmax){const bytes=Buffer.alloc(arr.length*(componentType===5126?4:4));arr.forEach((v,i)=>componentType===5126?bytes.writeFloatLE(v,i*4):bytes.writeUInt32LE(v,i*4));const start=offset;chunks.push(bytes);offset+=bytes.length;views.push({buffer:0,byteOffset:start,byteLength:bytes.length,target});const a={bufferView:views.length-1,componentType,count:arr.length/(type==="VEC3"?3:1),type};if(minmax){a.min=minmax[0];a.max=minmax[1];}accessors.push(a);return accessors.length-1;}
  const primitives=[];
  for(const m of model.meshes){const p=m.positions,n=m.normals,i=m.indices;const min=[0,1,2].map(k=>Math.min(...p.filter((_,j)=>j%3===k))),max=[0,1,2].map(k=>Math.max(...p.filter((_,j)=>j%3===k)));
    const pa=append(p,5126,"VEC3",34962,[min,max]),na=append(n,5126,"VEC3",34962),ia=append(i,5125,"SCALAR",34963);
    primitives.push({attributes:{POSITION:pa,NORMAL:na},indices:ia,material:m.material,mode:4});
  }
  const bin=Buffer.concat(chunks);const doc={asset:{version:"2.0",generator:"WISE CITY RP Original Vehicle Studio 1.0"},scene:0,scenes:[{nodes:[0]}],nodes:[{name:"WISE_CITY_"+model.name,mesh:0}],meshes:[{name:model.name,primitives}],materials:model.mats.map(x=>({name:x.name,pbrMetallicRoughness:{baseColorFactor:x.baseColorFactor,metallicFactor:x.metallicFactor??0,roughnessFactor:x.roughnessFactor??.5},...(x.emissiveFactor?{emissiveFactor:x.emissiveFactor}:{}),...(x.alphaMode?{alphaMode:x.alphaMode}:{}),...(x.doubleSided?{doubleSided:true}:{})}))],buffers:[{byteLength:bin.length}],bufferViews:views,accessors};
  let json=Buffer.from(JSON.stringify(doc));const jp=(4-json.length%4)%4,bp=(4-bin.length%4)%4;json=Buffer.concat([json,Buffer.alloc(jp,0x20)]);const bpad=bp?Buffer.concat([bin,Buffer.alloc(bp)]):bin;const total=12+8+json.length+8+bpad.length;const out=Buffer.alloc(total);out.write("glTF",0);out.writeUInt32LE(2,4);out.writeUInt32LE(total,8);out.writeUInt32LE(json.length,12);out.writeUInt32LE(0x4e4f534a,16);json.copy(out,20);const bo=20+json.length;out.writeUInt32LE(bpad.length,bo);out.writeUInt32LE(0x004e4942,bo+4);bpad.copy(out,bo+8);return out;
}
const variants=[
{name:"wise_executive_sedan",paint:[.055,.12,.22,1],length:4.95,width:1.88,height:1.48,wheelR:.36},
{name:"wise_luxury_suv",paint:[.12,.15,.17,1],length:4.82,width:1.98,height:1.78,wheelR:.40},
{name:"wise_gt_coupe",paint:[.48,.055,.035,1],length:4.55,width:1.94,height:1.34,wheelR:.35}
];
fs.mkdirSync(OUT,{recursive:true});
for(const v of variants){const m=makeVehicle(v);const b=glb({...m,name:v.name});fs.writeFileSync(path.join(OUT,v.name+".glb"),b);console.log(v.name,b.length);}
