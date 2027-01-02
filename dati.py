"""Dati quotidiani del sito (vivo.json): assenti e risultati. Le rose e i nomi giusti vengono da rose.json.
  python3 dati.py partite ORE     partite che iniziano entro ORE (minimo 5), con gli assenti attuali, e risultati mancanti
  python3 dati.py rosa SQUADRA    nomi esatti dei giocatori
  python3 dati.py arbitri         partite dei prossimi 5 giorni senza arbitro e nomi esatti degli arbitri con le statistiche
  python3 dati.py metti FILE      applica le modifiche, una per riga:
      Squadra|Giocatore|fuori|AAAA-MM-GG|motivo     fuori fino a quel giorno escluso (senza data: ? = 14 giorni)
      Squadra|Giocatore|squalificato                salta la prossima partita
      Squadra|Giocatore|dubbio|motivo               mostrato, ma non contato
      Squadra|Giocatore|ok                          torna disponibile
      risultato|AAAA-MM-GG|Casa|Fuori|gol casa|gol fuori
      statistiche|AAAA-MM-GG|Casa|Fuori|corner casa|corner fuori|tiri in porta casa|tiri in porta fuori      a partita finita (90 minuti)
      giocatore|AAAA-MM-GG|Casa|Fuori|Nome|segna o ammonito|si, no o assente      esito di un pronostico su un giocatore (autogol = no; assente = non ha giocato)
      arbitro|Casa|Fuori|Nome                       arbitro designato (nome esatto da: dati.py arbitri). Va in squadre.json: il sito ricalcola i cartellini
      quota|Casa|Fuori|1-1|8.00                     quota di un risultato esatto (partita non ancora iniziata)
      probabile|Squadra|Por;Dif,Dif,Dif;Cen,Cen;Att,Att      undici previsto per la prossima partita (reparti divisi da ; dal portiere all'attacco)
      ufficiale|Casa|Fuori|undici casa|panchina casa|undici fuori|panchina fuori      formazioni ufficiali uscite oggi (undici come sopra, panchina con virgole, anche vuota). Un titolare che non e' in rosa si scrive lo stesso, con nome e cognome come nella distinta (massimo 4 per squadra)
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
def simile(n,P):  # nome della rosa che sembra lo stesso giocatore scritto in un altro modo
    import unicodedata,difflib
    k=lambda x:re.sub('[^a-z ]','',''.join(c for c in unicodedata.normalize('NFD',x.lower().replace('ø','o').replace('ł','l').replace('ı','i').replace('đ','d')) if not unicodedata.combining(c))).split()
    a=k(n)
    for p in P:
        b=k(p[0])
        if a and b and (a==b or a[-1]==b[-1] or set(a)<=set(b) or set(b)<=set(a) or difflib.SequenceMatcher(None,a[-1],b[-1]).ratio()>.84):return p[0]
def quando(c):return dt.datetime.fromisoformat(f'{c[0]}T{c[1]}').replace(tzinfo=Z)
def da_controllare():  # pronostici fotografati (pro) su statistiche e giocatori, partita finita, esito non ancora inserito
    o=[]
    for k,x in V.get('pro',{}).items():
        c=next((s for s in D.get('sto',[])+CAL if (s[0],s[3],s[4])==tuple(k.split('|')) or (s[0],s[4],s[5])==tuple(k.split('|'))),None)
        if not c or quando(c)+dt.timedelta(minutes=110)>ora:continue
        a=V.get('sta',{}).get(k,{});st=any(z[0][0] in 'sc' for z in x[4]) and 'c' not in a;gi=[(z[0][0],z[0][3:]) for z in x[4] if z[0][0] in 'my' and z[0] not in a.get('g',{})]
        if st or gi:o.append((k,st,gi))
    return o
SQ=R+'/squadre.json'
def arb_tab(Q,lega):  # arbitri con statistiche per quel campionato
    r=Q['club']['ref'];return r.get(r.get(lega,''),{})
def arb_nome(n,tab):  # nome esatto della tabella: stesso cognome e, se serve, stessa iniziale del nome
    import unicodedata
    k=lambda x:re.sub('[^a-z ]','',''.join(c for c in unicodedata.normalize('NFD',x.lower()) if not unicodedata.combining(c))).split()
    a=k(n);e=[t for t in tab if sorted(k(t))==sorted(a)]
    if e:return e[0]
    e=[t for t in tab if k(t)[:len(a)]==a]  # cognome scritto per intero, es. Di Marco
    if len(e)==1:return e[0]
    lun=lambda w:[x for x in w if len(x)>2];P=[]
    for t in tab:
        b=k(t);com=set(lun(a))&set(lun(b))
        if not com:continue
        ia=[x[0] for x in a if x not in com];ib=[x[0] for x in b if x not in com]
        if not ia or not ib or set(ia)&set(ib):P.append((len(''.join(com)),t))
    P.sort(reverse=True);return P[0][1] if P and (len(P)==1 or P[0][0]>P[1][0]) else None
cmd=sys.argv[1]
if cmd=='inizia':
    V=dict(agg=ora.isoformat(timespec='minutes'),ass={t:base(t) for t in T if T[t].get('p')},ris=[]);json.dump(V,open(F,'w'),ensure_ascii=False,indent=0);print(sum(map(len,V['ass'].values())),'assenti,',len(V['ass']),'squadre')
elif cmd=='rosa':print(', '.join(p[0]+(' ['+'; '.join(V['ass'].get(sys.argv[2],{})[p[0]])+']' if p[0] in V['ass'].get(sys.argv[2],{}) else '') for p in T[sys.argv[2]]['p']))
elif cmd=='arbitri':
    Q=json.load(open(SQ));A=Q['meta']['arbitri'];P=[c for c in CAL if ora<=quando(c)<=ora+dt.timedelta(days=5)];M=[c for c in P if c[4]+'|'+c[5] not in A]
    print(len(P),'partite nei prossimi 5 giorni,',len(M),'senza arbitro');[print('   ',c[0],c[1],c[2],c[4],'-',c[5]) for c in M]
    for l in sorted({c[2] for c in M}):print(l,'nomi:',', '.join(arb_tab(Q,l)) or 'nessuna statistica: scrivi nome e cognome')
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
    q=da_controllare();print(len(q),'pronostici da controllare a partita finita')
    for k,st,gi in q:print('   ',k.replace('|',' ')+': '+'; '.join((['corner e tiri in porta delle due squadre'] if st else [])+[f"{n} {'segna' if c=='m' else 'ammonito'}?" for c,n in gi]))
    if CAL and CAL[-1][0]<giorno(oggi,3):print('ATTENZIONE: il calendario finisce il',CAL[-1][0])
elif cmd=='metti':
    E=[];n=0;AR=None;S={(s[0],s[3],s[4]):s for s in D.get('sto',[])}
    for l in open(sys.argv[2]):
        l=l.strip()
        if not l:continue
        z=[x.strip() for x in l.split('|')]
        if z==['controllato']:n+=1;continue
        try:
            if z[0]=='risultato':
                k=tuple(z[1:4]);x,y=int(z[4]),int(z[5]);assert k in S,'partita non in archivio';assert quando(S[k])+dt.timedelta(minutes=100)<ora,'partita non finita';assert 0<=x<15 and 0<=y<15
                V['ris']=[q for q in V['ris'] if tuple(q[:3])!=k]+[[*k,x,y]];n+=1;continue
            if z[0] in('statistiche','giocatore'):
                k='|'.join(z[1:4]);assert k in V.get('pro',{}),'partita non fotografata';c=next((s for s in D.get('sto',[])+CAL if (s[0],s[3],s[4])==tuple(z[1:4]) or (s[0],s[4],s[5])==tuple(z[1:4])),None);assert c and quando(c)+dt.timedelta(minutes=100)<ora,'partita non finita'
                if z[0]=='statistiche':
                    v=[int(x) for x in z[4:8]];assert len(v)==4 and all(0<=x<=30 for x in v),'servono 4 numeri';q=dict(c=v[:2],s=v[2:])
                else:
                    e=[x[0] for x in V['pro'][k][4] if x[0][0]=={'segna':'m','ammonito':'y'}.get(z[5]) and x[0][3:]==z[4]];assert e,'pronostico non trovato';assert z[6] in('si','no','assente'),'si, no o assente'
                    q=dict(g={**V.get('sta',{}).get(k,{}).get('g',{}),e[0]:{'si':1,'no':0,'assente':-1}[z[6]]})
                V.setdefault('sta',{}).setdefault(k,{}).update(q);n+=1;continue
            if z[0]=='arbitro':
                h,a,n_=z[1:4];m=[c for c in CAL if c[4]==h and c[5]==a and quando(c)>ora];assert m,'partita non trovata o iniziata';assert len(n_)>3 and re.fullmatch(r"[^\d|<>]{4,45}",n_),'nome non valido'
                AR=AR or json.load(open(SQ));t=arb_tab(AR,m[0][2]);v=arb_nome(n_,t) if t else n_
                if not v:print('SENZA STATISTICHE',h,a+':',n_)
                AR['meta']['arbitri'][h+'|'+a]=v or n_;n+=1;continue
            if z[0]=='quota':
                h,a,e,o=z[1],z[2],z[3],float(z[4].replace(',','.'));m=[c for c in CAL if c[4]==h and c[5]==a and quando(c)>ora];assert m,'partita non trovata o iniziata';assert re.fullmatch(r'[0-5]-[0-5]',e) and 2<=o<=500,'quota non valida'
                q=V.setdefault('quo',{}).setdefault(h+'|'+a,dict(q={},t=oggi,d=m[0][0]))
                if q['t']!=oggi:q.update(q={},t=oggi)
                q['q'][e]=o;n+=1;continue
            if z[0] in('probabile','ufficiale'):
                def nomi(t,x,xi=True):
                    assert T.get(t,{}).get('p'),'squadra sconosciuta';L=[[n.strip() for n in l.split(',') if n.strip()] for l in x.split(';')];q=[n for l in L for n in l];no=[n for n in q if n not in {p[0] for p in T[t]['p']}]
                    if xi:
                        if z[0]=='ufficiale':  # un titolare vero che manca dalla rosa (giovane o appena arrivato) non blocca la partita: compare col suo nome
                            for n in no:
                                if n[0]=='*':continue
                                v=simile(n,T[t]['p']);assert not v,f'{n} in rosa si chiama {v} (se e\' un altro giocatore scrivi *{n})'
                            assert len(no)<=4,'troppi nomi non in rosa (usa: rosa '+t+'): '+', '.join(no)
                            if no:print('NUOVI (non in rosa)',t+':',', '.join(n.lstrip('*') for n in no))
                            L=[[n.lstrip('*') for n in l] for l in L];q=[n for l in L for n in l]
                        else:assert not no,'non in rosa (usa: rosa '+t+'): '+', '.join(no)
                        assert len(q)==11==len(set(q)) and len(L[0])==1 and 3<=len(L)<=6,'servono 11 nomi diversi, prima il portiere';return L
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
    V['sta']={k:v for k,v in V.get('sta',{}).items() if k in V.get('pro',{})}
    V['quo']={k:v for k,v in V.get('quo',{}).items() if v['d']>=oggi}
    V['ass']={t:{g:v for g,v in a.items() if v[0]=='D' or v[0]>oggi} for t,a in V['ass'].items()};V['agg']=ora.isoformat(timespec='minutes')
    if AR:json.dump(AR,open(SQ,'w'),ensure_ascii=False,separators=(',',':'))
    json.dump(V,open(F,'w'),ensure_ascii=False,indent=0);print(n,'righe applicate, totale assenti',sum(map(len,V['ass'].values())))
