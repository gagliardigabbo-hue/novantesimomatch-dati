"""Dati quotidiani del sito (vivo.json): assenti e risultati. Le rose e i nomi giusti vengono da rose.json.
  python3 dati.py partite ORE     partite che iniziano entro ORE (minimo 5), con gli assenti attuali, e risultati mancanti
  python3 dati.py rosa SQUADRA    nomi esatti dei giocatori
  python3 dati.py metti FILE      applica le modifiche, una per riga:
      Squadra|Giocatore|fuori|AAAA-MM-GG|motivo     fuori fino a quel giorno escluso (senza data: ? = 14 giorni)
      Squadra|Giocatore|squalificato                salta la prossima partita
      Squadra|Giocatore|dubbio|motivo               mostrato, ma non contato
      Squadra|Giocatore|ok                          torna disponibile
      risultato|AAAA-MM-GG|Casa|Fuori|gol casa|gol fuori
      quota|Casa|Fuori|1-1|8.00                     quota di un risultato esatto (partita non ancora iniziata)
      probabile|Squadra|Por;Dif,Dif,Dif;Cen,Cen;Att,Att      undici previsto per la prossima partita (reparti divisi da ; dal portiere all'attacco)
      ufficiale|Casa|Fuori|undici casa|panchina casa|undici fuori|panchina fuori      formazioni ufficiali uscite oggi (undici come sopra, panchina con virgole, anche vuota)
      controllato                                   nessuna novita': aggiorna solo l'ora del controllo
  Se una riga e' sbagliata non viene salvato niente."""
import json,sys,re,os,datetime as dt
from zoneinfo import ZoneInfo
R=os.path.dirname(os.path.abspath(__file__));F=R+'/vivo.json';Z=ZoneInfo('Europe/Rome');ora=dt.datetime.now(Z)
D=json.load(open(R+'/rose.json'));T=D['T'];CAL=D['cal']
V=json.load(open(F)) if os.path.exists(F) else dict(agg='',ass={},ris=[])
giorno=lambda s,n=0:(dt.date.fromisoformat(s)+dt.timedelta(n)).isoformat();oggi=ora.date().isoformat()
IT=' gennaio febbraio marzo aprile maggio giugno luglio agosto settembre ottobre novembre dicembre'.split(' ')
ita=lambda d:'stagione finita' if d[0]=='9' else f'rientro previsto {"l’" if d[8:] in("08","11") else "il "}{int(d[8:])} {IT[int(d[5:7])]}'
def dopo_prossima(t,da):
    m=[c for c in CAL if t in c[4:6] and c[0]>=da];return giorno(m[0][0],1) if m else giorno(da,8)
def base(t):  # assenti di partenza da squadre.json, gli squalificati diventano una data
    return {p[0]:[dopo_prossima(t,D['dal']) if p[2]=='S' else p[2],p[1]] for p in T[t]['p'] if len(p)>1}
def quando(c):return dt.datetime.fromisoformat(f'{c[0]}T{c[1]}').replace(tzinfo=Z)
cmd=sys.argv[1]
if cmd=='inizia':
    V=dict(agg=ora.isoformat(timespec='minutes'),ass={t:base(t) for t in T if T[t].get('p')},ris=[]);json.dump(V,open(F,'w'),ensure_ascii=False,indent=0);print(sum(map(len,V['ass'].values())),'assenti,',len(V['ass']),'squadre')
elif cmd=='rosa':print(', '.join(p[0]+(' ['+'; '.join(V['ass'].get(sys.argv[2],{})[p[0]])+']' if p[0] in V['ass'].get(sys.argv[2],{}) else '') for p in T[sys.argv[2]]['p']))
elif cmd=='partite':
    h=max(5,float(sys.argv[2]));print('Adesso',ora.strftime('%Y-%m-%d %H:%M'),'- ultimo controllo salvato',V['agg'])
    P=[c for c in CAL if ora<=quando(c)<=ora+dt.timedelta(hours=h)];print(len(P),'partite in arrivo')
    for c in P:
        print(c[0],c[1],c[2],c[4],'-',c[5])
        if all(T[t].get('p') for t in c[4:6]):print('    formazioni:','UFFICIALI inserite' if '|'.join([c[0],c[4],c[5]]) in V.get('uff',{}) else 'ufficiali mancanti; probabili: '+', '.join(t+' '+(V.get('xit',{}).get(t) or 'mancante') for t in c[4:6]))
        for t in c[4:6]:
            if T[t].get('p'):print('   ',t+':',', '.join(f'{n} [{s}] {m}' for n,(s,m) in V['ass'].get(t,{}).items() if s=='D' or s>c[0]) or 'nessuno')
    r={tuple(x[:3]) for x in V['ris']};M=[s for s in D.get('sto',[]) if s[5] is None and quando(s)+dt.timedelta(minutes=110)<ora and (s[0],s[3],s[4]) not in r]
    print(len(M),'risultati mancanti');[print('   ',s[0],s[2],s[3],'-',s[4]) for s in M]
    if CAL and CAL[-1][0]<giorno(oggi,3):print('ATTENZIONE: il calendario finisce il',CAL[-1][0])
elif cmd=='metti':
    E=[];n=0;S={(s[0],s[3],s[4]):s for s in D.get('sto',[])}
    for l in open(sys.argv[2]):
        l=l.strip()
        if not l:continue
        z=[x.strip() for x in l.split('|')]
        if z==['controllato']:n+=1;continue
        try:
            if z[0]=='risultato':
                k=tuple(z[1:4]);x,y=int(z[4]),int(z[5]);assert k in S,'partita non in archivio';assert quando(S[k])+dt.timedelta(minutes=100)<ora,'partita non finita';assert 0<=x<15 and 0<=y<15
                V['ris']=[q for q in V['ris'] if tuple(q[:3])!=k]+[[*k,x,y]];n+=1;continue
            if z[0]=='quota':
                h,a,e,o=z[1],z[2],z[3],float(z[4].replace(',','.'));m=[c for c in CAL if c[4]==h and c[5]==a and quando(c)>ora];assert m,'partita non trovata o iniziata';assert re.fullmatch(r'[0-5]-[0-5]',e) and 2<=o<=500,'quota non valida'
                q=V.setdefault('quo',{}).setdefault(h+'|'+a,dict(q={},t=oggi,d=m[0][0]))
                if q['t']!=oggi:q.update(q={},t=oggi)
                q['q'][e]=o;n+=1;continue
            if z[0] in('probabile','ufficiale'):
                def nomi(t,x,xi=True):
                    assert T.get(t,{}).get('p'),'squadra sconosciuta';L=[[n.strip() for n in l.split(',') if n.strip()] for l in x.split(';')];q=[n for l in L for n in l];no=[n for n in q if n not in {p[0] for p in T[t]['p']}]
                    if xi:assert not no,'non in rosa (usa: rosa '+t+'): '+', '.join(no);assert len(q)==11==len(set(q)) and len(L[0])==1 and 3<=len(L)<=6,'servono 11 nomi diversi, prima il portiere';return L
                    return q
                if z[0]=='probabile':V.setdefault('xi',{})[z[1]]=nomi(z[1],z[2]);V.setdefault('xit',{})[z[1]]=oggi
                else:
                    h,a=z[1:3];m=[c for c in CAL if c[4]==h and c[5]==a and c[0]==oggi];assert m,'partita di oggi non trovata'
                    V.setdefault('uff',{})[f'{oggi}|{h}|{a}']=[nomi(h,z[3]),nomi(h,z[4],0),nomi(a,z[5]),nomi(a,z[6],0)]
                n+=1;continue
            t,g,s=z[:3];assert T.get(t,{}).get('p'),'squadra sconosciuta';assert g in {p[0] for p in T[t]['p']},'giocatore non in rosa (usa: rosa '+t+')'
            A=V['ass'].setdefault(t,base(t))
            if s=='ok':A.pop(g,None)
            elif s=='squalificato':A[g]=[dopo_prossima(t,oggi),'squalificato']
            elif s=='dubbio':A[g]=['D','in dubbio'+(': '+z[3] if len(z)>3 and z[3] else '')]
            elif s=='fuori':
                m=z[4] if len(z)>4 and z[4] else 'infortunio'
                if z[3]=='?':A[g]=[giorno(oggi,14),m+', rientro da definire']
                else:
                    assert re.fullmatch(r'\d{4}-\d\d-\d\d',z[3]),'data';d=z[3] if z[3][0]=='9' else dt.date.fromisoformat(z[3]).isoformat();assert d>oggi,'data passata';A[g]=[d,m+', '+ita(d)]
            else:raise AssertionError('stato sconosciuto')
            n+=1
        except (AssertionError,IndexError,ValueError) as e:E.append(f'{l}  -> {e or type(e).__name__}')
    if E or not n:sys.exit('NIENTE SALVATO\n'+'\n'.join(E or ['file vuoto']))
    V['xit']={t:g for t,g in V.get('xit',{}).items() if g>=giorno(oggi,-5)};V['xi']={t:x for t,x in V.get('xi',{}).items() if t in V['xit']}
    V['uff']={k:v for k,v in V.get('uff',{}).items() if k[:10]>=giorno(oggi,-1)}
    V['quo']={k:v for k,v in V.get('quo',{}).items() if v['d']>=oggi}
    V['ass']={t:{g:v for g,v in a.items() if v[0]=='D' or v[0]>oggi} for t,a in V['ass'].items()};V['agg']=ora.isoformat(timespec='minutes')
    json.dump(V,open(F,'w'),ensure_ascii=False,indent=0);print(n,'righe applicate, totale assenti',sum(map(len,V['ass'].values())))
