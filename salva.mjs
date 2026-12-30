// Fotografa i pronostici delle partite di oggi e domani non ancora iniziate, con lo stesso modello dell'analisi del sito.
//   node salva.mjs CARTELLA_DEL_SITO      scrive "pro" in vivo.json: {"data|casa|fuori":[ora del salvataggio,p1,pX,p2,[[codice,p],[codice,p]]]}
// Una partita iniziata non cambia piu'. I due pronostici extra: i due piu' probabili fra mercati diversi, almeno 65%, coerenti con l'esito 1X2 scelto; la doppia chance solo se manca altro.
import fs from 'fs';import vm from 'vm';import path from 'path';import {fileURLToPath} from 'url';
const S=process.argv[2],Q=path.dirname(fileURLToPath(import.meta.url)),F=Q+'/vivo.json',V=JSON.parse(fs.readFileSync(F)),D=JSON.parse(fs.readFileSync(S+'/squadre.json'));
const finto=()=>new Proxy(function(){},{get:(t,k)=>k===Symbol.toPrimitive?()=>'':k==='checked'?t.checked??false:k==='value'?t.value??'':k==='length'?0:k===Symbol.iterator?function*(){}:k==='then'?undefined:t[k]??(t[k]=finto()),set:(t,k,v)=>{t[k]=v;return true},apply:()=>finto(),construct:()=>finto()}),E={};
const doc=new Proxy({getElementById:i=>E[i]??=finto(),querySelectorAll:()=>[],querySelector:()=>null,addEventListener(){},hidden:false,documentElement:finto(),body:finto()},{get:(t,k)=>t[k]??finto()});
const box={document:doc,localStorage:{getItem:()=>null,setItem(){}},location:{hash:'',search:'',pathname:'/'},history:{replaceState(){}},navigator:{},matchMedia:()=>({matches:false,addEventListener(){}}),addEventListener(){},scrollTo(){},scrollY:0,setTimeout:()=>0,clearTimeout(){},setInterval:()=>0,fetch:()=>new Promise(()=>{}),AbortSignal:{},URLSearchParams,Intl,Date,Math,JSON,console:{warn(){},error(){},log(){}},Promise,Map,Set,Object,Array,Number,String,Symbol};
box.window=box;box.globalThis=box;vm.createContext(box);
const A=fs.readFileSync(S+'/app.js','utf8'),H='window.archivio_=';if(!A.includes(H))throw Error('app.js cambiato: aggiornare salva.mjs');
vm.runInContext(A.replace(H,"window.__f=(d,v)=>{D=d;mode='club';CL=(D.cal||[]).filter(z=>D.club.T[z[4]]&&D.club.T[z[5]]);KR=D.meta.arbitri;vivo(v);return prossime().map(m=>{const x=dado(m[4],m[5]);return {m:m.slice(0,6),G:x.G,p:x.p}})};"+H),box);
const ora=new Date().toLocaleString('sv-SE',{timeZone:'Europe/Rome'}).slice(0,16),oggi=ora.slice(0,10),dom=new Date(Date.parse(oggi+'T12:00Z')+864e5).toISOString().slice(0,10),r4=x=>+x.toFixed(4);
V.pro??={};let n=0;
for(const {m,G,p} of box.__f(D,JSON.parse(JSON.stringify(V)))){const [d,o,l,,h,a]=m;if(d>dom||d+' '+o<=ora)continue;
 const s=f=>{let t=0;G.forEach((r,i)=>r.forEach((q,j)=>{if(f(i,j))t+=q}));return t},e=p.indexOf(Math.max(...p));
 const T=[['o1.5',s((i,j)=>i+j>1),'g'],['u3.5',s((i,j)=>i+j<4),'g'],['o2.5',s((i,j)=>i+j>2),'g'],['u2.5',s((i,j)=>i+j<3),'g'],['GG',s((i,j)=>i&&j),'b'],['NG',s((i,j)=>!(i&&j)),'b'],['H1',s(i=>i>0),'s'],['A1',s((i,j)=>j>0),'s'],...(e==0||e==1?[['1X',p[0]+p[1],'d']]:[]),...(e==2||e==1?[['X2',p[1]+p[2],'d']]:[])].filter(z=>z[1]>=.65).sort((x,y)=>(x[2]=='d')-(y[2]=='d')||y[1]-x[1]),X=[];
 for(const z of T)if(X.length<2&&!X.some(q=>q[2]==z[2]))X.push(z);
 V.pro[[d,h,a].join('|')]=[ora,...p.map(r4),X.map(z=>[z[0],r4(z[1])])];n++}
const lim=new Date(Date.parse(oggi+'T12:00Z')-60*864e5).toISOString().slice(0,10);for(const k in V.pro)if(k<lim)delete V.pro[k];
fs.writeFileSync(F,JSON.stringify(V,null,0));console.log(n,'partite fotografate,',Object.keys(V.pro).length,'in archivio');
