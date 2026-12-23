import re,os,glob
def parse(t):
    st=[[]]
    for m in re.finditer(r'"((?:\\.|[^"\\])*)"|([()])|([^\s()"]+)',t):
        if m[2]=='(': st.append([])
        elif m[2]==')': x=st.pop(); st[-1].append(x)
        elif m[1] is not None: st[-1].append('"'+m[1])   # leading quote marks strings
        else: st[-1].append(m[3])
    return st[0][0]
def sub(n,k): return [x for x in n if isinstance(x,list) and x and x[0]==k]
def u(s): return s[1:] if s.startswith('"') else s
def load(S,lib):
    p=f'{S}/{lib}.kicad_sym'; fs=[p] if os.path.isfile(p) else glob.glob(f'{S}/{lib}.kicad_symdir/*.kicad_sym')
    d={}
    for f in fs:
        for s in sub(parse(open(f,encoding='utf8').read()),'symbol'): d[u(s[1])]=s
    return d
def flat(d,name):
    s=d[name]; e=sub(s,'extends')
    if not e: return s
    b=flat(d,u(e[0][1])); 
    props={u(p[1]):p for p in sub(b,'property')}; props.update({u(p[1]):p for p in sub(s,'property')})
    r=['symbol','"'+name]+[x for x in b[2:] if not(isinstance(x,list) and x[0] in('property','symbol'))]+list(props.values())
    bn=u(b[1])
    for q in sub(b,'symbol'): r.append(['symbol','"'+name+u(q[1])[len(bn):]]+q[2:])
    return r
def pins(s):
    o=[]
    for q in sub(s,'symbol'):
        for p in sub(q,'pin'):
            a=sub(p,'at')[0]; o.append((u(sub(p,'number')[0][1]),u(sub(p,'name')[0][1]),p[1],float(a[1]),float(a[2]),int(float(a[3])),bool(sub(p,'hide'))))
    return o
