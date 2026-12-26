"""script.py: shared reading of web/project.json and script/<part>.txt  (line: id|role|[direction]|text, *word* = highlighted)"""
import json,os,re,glob
PR=json.load(open('web/project.json',encoding='utf8'));ROLES=PR['roles'];NARR=PR.get('narrator',next(iter(ROLES)))
norm=lambda w:re.sub(r'[\W_]+','',w.lower().replace('ё','е'))
def J(p,d=None):return json.load(open(p,encoding='utf8')) if os.path.exists(p) else ({} if d is None else d)
def rows(ep,role=None):  # ep 'all' = every part, for recording one role in one go
    F=sorted(glob.glob('script/*.txt')) if ep=='all' else [f'script/{ep}.txt'];o=[]
    for f in F:
        for r in open(f,encoding='utf8'):
            r=r.rstrip('\r\n')
            if not r.strip() or r[0]=='#':continue
            q=r.split('|',3)
            if len(q)!=4 or q[1] not in ROLES:raise SystemExit(f'{f}: bad line (id|role|[direction]|text): {r}')
            if role in(None,q[1]):o.append(q)
    return o
def take(ep,s):  # take name -> (file stem, rows it contains). 21 -> s1_21 ; 'all-l_31' -> role l of all parts
    n=s if isinstance(s,str) and '-' in s else f'{ep}_{s}';h=n.rsplit('_',1)[0];e,_,r=h.partition('-');return n,rows(e,r or None)
def words(R):return [(norm(w),q[0],q[1]) for q in R for w in q[3].split() if norm(w)]
def align(E,H):  # expected words vs recognised -> time per expected word
    import difflib;H=[h for h in H if norm(h[0])];m=[None]*len(E);S=difflib.SequenceMatcher(None,[e[0] for e in E],[norm(h[0]) for h in H],autojunk=False);bad=[]
    for t,a,b,c,d in S.get_opcodes():
        if t=='equal':
            for i in range(b-a):m[a+i]=(H[c+i][1],H[c+i][2])
        else:
            bad.append((E[min(a,len(E)-1)][1],' '.join(e[0] for e in E[a:b]),' '.join(norm(h[0]) for h in H[c:d])))
            if t=='replace' and b-a<6:
                t0,t1=H[c][1],H[d-1][2]
                for i in range(b-a):m[a+i]=(t0+(t1-t0)*i/(b-a),t0+(t1-t0)*(i+1)/(b-a))
    return m,S.ratio(),bad
