// Cali delle quote sul risultato esatto. Gira da solo (.github/workflows/quote.yml) e scrive quote.json:
//   {agg, uso:[mese, richieste], p:{"data|casa|fuori":{t, c:[[risultato, quota prima, quota adesso, operatori]]}}}
// Due letture per partita: la prima la sera prima (o la mattina), la seconda 1-2 ore prima del fischio, quando sono note le formazioni.
// Calo = quota scesa di almeno un quarto (mediana) su almeno 3 operatori, confrontando ogni operatore con se' stesso; quota di partenza fino a 30.
// La chiave sta solo nei segreti del progetto (ODDS_KEY). Le quote complete restano in .stato (memoria del controllo), mai pubblicate. Nessun nome di operatore.
import fs from 'fs';
const B=process.env.ODDS_BASE||'https://api.oddspapi.io/v4',K=process.env.ODDS_KEY,CALO=.75,MAXQ=30,MINOP=3,LIM=240;
const leggi=(f,d)=>{try{return JSON.parse(fs.readFileSync(f))}catch{return d}};
if(!K){console.log('Manca la chiave ODDS_KEY: nessun controllo.');process.exit(0)}
const adesso=process.env.ADESSO?new Date(process.env.ADESSO):new Date(),loc=d=>new Date(d).toLocaleString('sv-SE',{timeZone:'Europe/Rome'}).slice(0,16),ora=loc(adesso),oggi=ora.slice(0,10),mese=oggi.slice(0,7),H=+ora.slice(11,13),dom=new Date(Date.parse(oggi+'T12:00Z')+864e5).toISOString().slice(0,10);
fs.mkdirSync('.stato',{recursive:true});const S=leggi('.stato/stato.json',{f:{},l:{},m:null,g:{}}),O=leggi('quote.json',{agg:'',uso:[mese,0],p:{}}),CAL=leggi('rose.json').cal;
if(O.uso[0]!=mese)O.uso=[mese,0];
const chiedi=async(p,q)=>{if(O.uso[1]>=LIM)throw Error('limite del mese raggiunto');O.uso[1]++;const r=await fetch(`${B}/${p}?`+new URLSearchParams({...q,apiKey:K}),{signal:AbortSignal.timeout(120000)}).catch(e=>{throw Error(p+': servizio non raggiungibile')});await new Promise(r=>setTimeout(r,+(process.env.PAUSA??1500)));if(!r.ok)throw Error(`${p}: risposta ${r.status}`);return r.json()};
const elenco=j=>Array.isArray(j)?j:Object.values(j||{}).find(Array.isArray)||[];
// nomi delle squadre: i nostri e quelli del servizio non coincidono sempre
const AL={'Man City':'manchester city','Man United':'manchester united',"Nott'm Forest":'nottingham forest',QPR:'queens park rangers',Wolves:'wolverhampton','Ath Madrid':'atletico madrid','Ath Bilbao':'athletic bilbao',Betis:'real betis',Celta:'celta vigo',Sociedad:'real sociedad',Vallecano:'rayo vallecano',Santander:'racing santander','La Coruna':'deportivo coruna',Espanol:'espanyol','Ein Frankfurt':'eintracht frankfurt','FC Koln':'koln',"M'gladbach":'borussia monchengladbach','Paris SG':'paris saint germain',Inter:'inter milano','West Brom':'west bromwich albion','Virtus Entella':'entella',Verona:'hellas verona','Schalke 04':'schalke',Hamburg:'hamburger'};
const ALT={koln:['cologne','koeln'],'athletic bilbao':['athletic club'],'bayern munich':['bayern munchen','bayern'],'inter milano':['internazionale','inter milan','inter'],'paris saint germain':['psg'],'borussia monchengladbach':['monchengladbach','gladbach'],hamburger:['hamburg'],milan:['ac milan'],'deportivo coruna':['deportivo la coruna','rc deportivo'],roma:['as roma']};
const pul=s=>s.normalize('NFD').replace(/[\u0300-\u036f]/g,'').toLowerCase().replace(/ø/g,'o').replace(/[^a-z0-9]+/g,' ').replace(/\b(fc|ac|as|ssc|cf|sc|us|afc|calcio|cd|ud|rc|club|de|the|bc|cfc|1|04|05|1846|1899|1907|1909|1913|sv|vfb|vfl|tsg|ogc|aj|sco|ss|acf|rcd|fsv|ca)\b/g,' ').replace(/\s+/g,' ').trim();
const stessa=(n,x)=>{const a=pul(AL[n]||n),b=pul(x);if(!b)return false;const V=[a,...(ALT[(AL[n]||n).toLowerCase()]||[]).map(pul)];if(V.includes(b))return true;
 // "Hull" = "Hull City", ma "Milan" non e' "Inter Milan" e "Paris FC" non e' "Paris Saint Germain"
 return V.some(v=>v.length>3&&v!='milan'&&v!='paris'&&(b.startsWith(v+' ')||v.startsWith(b+' ')&&b.length>4&&!['manchester','real','west','sheffield','paris'].includes(b)))};
const GR='Inter,Milan,Juventus,Napoli,Roma,Lazio,Atalanta,Como,Man City,Man United,Liverpool,Arsenal,Chelsea,Tottenham,Real Madrid,Barcelona,Ath Madrid,Bayern Munich,Dortmund,Paris SG,Marseille'.split(','),PL={I1:30,E0:28,SP1:18,D1:16,F1:12,I2:8,E1:7},peso=c=>(PL[c[2]]||0)+10*GR.includes(c[4])+10*GR.includes(c[5]);
// sabato e domenica 6 partite, negli altri giorni 3, le piu' seguite: due letture ciascuna stanno nelle 250 richieste gratuite al mese
const scelte=g=>CAL.filter(c=>c[0]==g).sort((a,b)=>peso(b)-peso(a)).slice(0,[0,6].includes(new Date(g+'T12:00Z').getUTCDay())?6:3);
const min=c=>(Date.parse(c[0]+'T'+c[1]+'Z')-Date.parse(ora.replace(' ','T')+'Z'))/6e4,id=c=>[c[0],c[4],c[5]].join('|');
const partite=async D=>{if(D.every(([c])=>S.f[id(c)]))return;const q=`${oggi}_${H>=20?2:1}`;if(S.g.q!=q){const L=elenco(await chiedi('fixtures',{sportId:10,from:oggi,to:new Date(Date.parse(dom+'T12:00Z')+864e5).toISOString().slice(0,10)}));S.g={q};let n=0;
  for(const c of [...CAL.filter(c=>c[0]==oggi||c[0]==dom)]){const x=L.find(f=>{const t=f.startTime||f.startDate||f.date;return(!t||Math.abs(Date.parse(loc(t).replace(' ','T')+'Z')-Date.parse(c[0]+'T'+c[1]+'Z'))<36e5*3)&&stessa(c[4],f.participant1Name||'')&&stessa(c[5],f.participant2Name||'')});if(x){S.f[id(c)]=x.fixtureId;n++}}console.log(L.length,'partite dal servizio,',n,'riconosciute')}};
// risultato esatto a fine partita: {id mercato:{id esito:'2-1'}}
const mercati=async()=>{if(S.m&&Object.keys(S.m).length)return;S.m={};for(const m of elenco(await chiedi('markets',{}))){if(m.sportId!=null&&m.sportId!=10||!/correct score/i.test(m.marketName||'')||/half|1st|2nd|ht|period|corner|card|extra|set/i.test((m.marketName||''))||/^(p1|p2|1h|2h|ht)/i.test(m.period||''))continue;const o={};for(const e of m.outcomes||[]){const z=/^\D*(\d+)\s*[:\-–]\s*(\d+)\D*$/.exec(e.outcomeName||'');if(z&&+z[1]<7&&+z[2]<7)o[e.outcomeId]=+z[1]+'-'+ +z[2]}if(Object.keys(o).length>8)S.m[m.marketId]=o}console.log('mercati del risultato esatto:',Object.keys(S.m).length)};
const quote=async f=>{const j=await chiedi('odds',{fixtureId:f}),R={};Object.entries(j.bookmakerOdds||{}).forEach(([b,x])=>{for(const [m,o] of Object.entries(S.m))for(const [i,e] of Object.entries(x.markets?.[m]?.outcomes||{})){const p=e.players?.['0']||Object.values(e.players||{})[0],s=o[i];if(s&&p&&p.active!==false&&p.price>1)(R[b]??={})[s]=p.price}});for(const b in R)if(Object.keys(R[b]).length<8)delete R[b];return R};
const med=a=>{a=[...a].sort((x,y)=>x-y);const n=a.length;return n%2?a[(n-1)/2]:(a[n/2-1]+a[n/2])/2};
const cali=(A,Z)=>{const o=[],R=new Set(Object.values(A).flatMap(Object.keys));for(const r of R){const P=Object.keys(A).filter(b=>A[b][r]&&Z[b]?.[r]).map(b=>[A[b][r],Z[b][r]]);if(P.length<MINOP)continue;const a=med(P.map(z=>z[0])),z=med(P.map(z=>z[1])),k=med(P.map(z=>z[1]/z[0]));if(a<=MAXQ&&k<=CALO&&z<a)o.push([r,+a.toFixed(2),+z.toFixed(2),P.length,k])}return o.sort((p,q)=>p[4]-q[4]).slice(0,2).map(z=>z.slice(0,4))};
let err=null;
try{
 const D=[];
 if(H>=20)for(const c of scelte(dom))if(!S.l[id(c)])D.push([c,1]);
 for(const c of scelte(oggi)){const m=min(c);if(m<5)continue;if(!S.l[id(c)]){if(m>180)D.push([c,1])}else if(m<=115&&!S.l[id(c)].b)D.push([c,2])}
 if(D.length){await partite(D);await mercati();for(const [c,n] of D){const k=id(c),f=S.f[k];if(!f){console.log('non trovata:',k);continue}const q=await quote(f),nb=Object.keys(q).length;console.log(n==1?'prima lettura':'seconda lettura',k,nb,'operatori');if(nb<MINOP)continue;
  if(n==1)S.l[k]={a:q,t:ora};else{S.l[k].b=1;const C=cali(S.l[k].a,q);O.p[k]={t:ora,c:C};console.log('  cali:',JSON.stringify(C))}}}
 else console.log('Niente da leggere adesso.')
}catch(e){err=e.message;console.log('ERRORE',err)}
for(const o of [S.l,S.f,O.p])for(const k in o)if(k.slice(0,10)<oggi)delete o[k];
fs.writeFileSync('.stato/stato.json',JSON.stringify(S));
const prima=leggi('quote.json',null);O.agg=ora;if(!prima||JSON.stringify([prima.uso,prima.p])!=JSON.stringify([O.uso,O.p]))fs.writeFileSync('quote.json',JSON.stringify(O,null,0)+'\n');
if(err)process.exitCode=1;
