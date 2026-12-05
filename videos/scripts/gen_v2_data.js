const fs=require('fs');
const html=fs.readFileSync('../../v2/index.html','utf8');
const eng=html.split('/* ---------- search engine ---------- */')[1].split('/* ---------- board ---------- */')[0];
const FILES='abcdefghijkl',K=[[-2,-1],[-2,1],[-1,-2],[-1,2],[1,-2],[1,2],[2,-1],[2,1]];
const nbrs=n=>{const a=[];for(let s=0;s<n*n;s++){const r=Math.floor(s/n),c=s%n;a.push(K.map(([p,q])=>[r+p,c+q]).filter(([y,x])=>y>=0&&x>=0&&y<n&&x<n).map(([y,x])=>y*n+x))}return a};
const {precheck,search}=new Function('FILES','K','performance',eng+';return{precheck,search}')(FILES,K,performance);
let seed=+process.argv[2]||12345;const rnd=()=>{seed|=0;seed=seed+0x6D2B79F5|0;let t=Math.imul(seed^seed>>>15,1|seed);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296};
const N=8,nb=nbrs(N),light=s=>(Math.floor(s/N)+s%N)%2===0;
const run=(st,bl,limit,record)=>{const s=search({n:N,nbr:nb,st,bl,alg:'wb',closed:false,limit,record});let r;while(!(r=s.step(1e9)));return r};
const balBlocks=k=>{const pool=[...Array(N*N).keys()],bl=new Set(),ex=rnd()<.5?0:1;for(let j=0;j<k;j++){const c=pool.filter(s=>light(s)===((j+ex)%2===0));const x=c[Math.floor(rnd()*c.length)];pool.splice(pool.indexOf(x),1);bl.add(x)}return bl};
const out={};
// scene: baseline + easy detour from same start
const start=26; // c5
const base=run(start,new Set(),1e6,false);out.base={start,path:base.path,nodes:base.nodes};
for(;;){const bl=balBlocks(3);if(bl.has(start)||precheck(N,nb,start,bl,false))continue;const r=run(start,bl,1e6,false);if(r.res==='ok'&&r.nodes<80){out.easy={start,blocks:[...bl],path:r.path,nodes:r.nodes,bt:r.bt};break}}
// scene: hard but solvable
for(let tries=0;;tries++){const bl=balBlocks(4);const st=Math.floor(rnd()*64);if(bl.has(st)||precheck(N,nb,st,bl,false))continue;const r=run(st,bl,3e5,false);
  if(r.res==='ok'&&r.nodes>8000&&r.nodes<120000){const rr=run(st,bl,3e5,true);const b0=run(st,new Set(),1e6,false);out.hard={start:st,blocks:[...bl],ev:rr.ev,path:rr.path,nodes:rr.nodes,bt:rr.bt,base:b0.nodes,trunc:rr.trunc};break}}
// scene: impossible by colour
{const lights=[...Array(64).keys()].filter(s=>light(s)&&s!==start);const bl=new Set();while(bl.size<3){bl.add(lights[Math.floor(rnd()*lights.length)])}
 const li=[...Array(64).keys()].filter(s=>!bl.has(s)&&light(s)).length;out.imp={start,blocks:[...bl],li,dk:64-3-li,msg:precheck(N,nb,start,bl,false)}}
// experiment
const rows=[];for(let k=0;k<=8;k++){const row={k,found:0,imp:0,gave:0,eff:[],ms:[]};
 for(let t=0;t<25;t++){const bl=balBlocks(k);const pool=[...Array(64).keys()].filter(s=>!bl.has(s));let li=0,dk=0;pool.forEach(s=>light(s)?li++:dk++);
  const want=li>dk?true:dk>li?false:null,c=pool.filter(s=>want===null||light(s)===want),st=c[Math.floor(rnd()*c.length)];
  if(precheck(N,nb,st,bl,false)){row.imp++;continue}
  const r=run(st,bl,1e6,false);if(r.res==='ok')row.found++;else if(r.res==='imp')row.imp++;else row.gave++;row.eff.push(r.res==='limit'?1e6:r.nodes);row.ms.push(r.ms)}
 const q=(a,p)=>{const s=a.slice().sort((x,y)=>x-y);return s[Math.min(s.length-1,Math.max(0,Math.ceil(p*s.length)-1))]};
 rows.push({k,found:row.found,imp:row.imp,gave:row.gave,n:row.eff.length,med:q(row.eff,.5),p90:q(row.eff,.9),p90ms:q(row.ms,.9),medms:q(row.ms,.5)})}
out.exp=rows;
fs.writeFileSync('data.json',JSON.stringify(out));
console.log('base',out.base.nodes,'easy',out.easy.nodes,out.easy.blocks,'hard',out.hard.nodes,out.hard.bt,'ev',out.hard.ev.length,'base',out.hard.base,'imp',out.imp.msg);
rows.forEach(r=>console.log(JSON.stringify(r)));
