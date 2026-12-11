import streamlit as st
import re, itertools, json, math
import pandas as pd
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle
from sympy import symbols, Symbol
from sympy.logic.boolalg import And, Or, Not, Xor, true, false, simplify_logic

st.set_page_config(page_title='ElectroAI Boolean V2.1', page_icon='⚡', layout='wide')
st.title('⚡ ElectroAI — Boolean V2.1')
st.caption('Conception logique • simplification • Karnaugh • brochage multi-CI • simulation')
st.warning('Outil pédagogique. Vérifie toujours les fiches techniques du fabricant avant un câblage réel.')

KEYWORDS={'NAND','NOR','XOR','XNOR','AND','OR','NOT'}
TOKEN = re.compile(r"\s*((?:NAND|NOR|XOR|XNOR|AND|OR|NOT)\b|[A-Za-z][A-Za-z0-9_]*|[()+*.&|!~^¬'’])", re.I)

class Parser:
    def __init__(self, text):
        self.tokens=[]; i=0
        while i < len(text):
            if not text[i:].strip(): break
            m=TOKEN.match(text,i)
            if not m: raise ValueError(f"Caractère non reconnu près de « {text[i:]} »")
            self.tokens.append(m.group(1)); i=m.end()
        self.i=0
    def peek(self): return self.tokens[self.i] if self.i<len(self.tokens) else None
    def take(self):
        x=self.peek()
        if x is not None: self.i+=1
        return x
    def parse(self):
        if not self.tokens: raise ValueError('Saisis une équation.')
        n=self.or_expr()
        if self.peek() is not None: raise ValueError(f'Élément inattendu : {self.peek()}')
        return n
    def or_expr(self):
        n=self.xor_expr()
        while self.peek() and self.peek().upper() in ('+','|','OR','NOR'):
            op=self.take().upper(); n=(('NOR' if op=='NOR' else 'OR'),n,self.xor_expr())
        return n
    def xor_expr(self):
        n=self.and_expr()
        while self.peek() and self.peek().upper() in ('^','XOR','XNOR'):
            op=self.take().upper(); n=(op if op in ('XOR','XNOR') else 'XOR',n,self.and_expr())
        return n
    def and_expr(self):
        n=self.unary()
        while self.peek() and self.peek().upper() in ('.','*','&','AND','NAND'):
            op=self.take().upper(); n=(('NAND' if op=='NAND' else 'AND'),n,self.unary())
        return n
    def unary(self):
        t=self.peek()
        if t and t.upper() in ('!','~','¬','NOT'):
            self.take(); n=('NOT',self.unary())
        elif t=='(':
            self.take(); n=self.or_expr()
            if self.take()!=')': raise ValueError('Parenthèse fermante manquante.')
        elif t and t.upper() in KEYWORDS:
            raise ValueError(f'Opérande attendu près de « {t} »')
        elif t and re.fullmatch(r'[A-Za-z][A-Za-z0-9_]*',t):
            self.take(); n=('VAR',t.upper())
        else: raise ValueError(f'Variable ou parenthèse attendue, reçu : {t}')
        while self.peek() in ("'",'’'):
            self.take(); n=('NOT',n)
        return n

def vars_of(n):
    if n[0]=='VAR': return {n[1]}
    out=set()
    for x in n[1:]:
        if isinstance(x,tuple): out |= vars_of(x)
    return out

def ev(n,v):
    if n[0]=='VAR': return bool(v[n[1]])
    if n[0]=='CONST': return bool(n[1])
    if n[0]=='NOT': return not ev(n[1],v)
    a,b=ev(n[1],v),ev(n[2],v)
    return {'AND':a and b,'OR':a or b,'XOR':a!=b,'XNOR':a==b,'NAND':not(a and b),'NOR':not(a or b)}[n[0]]

def to_sympy(n, syms):
    if n[0]=='VAR': return syms[n[1]]
    if n[0]=='NOT': return Not(to_sympy(n[1],syms))
    a,b=to_sympy(n[1],syms),to_sympy(n[2],syms)
    return {'AND':And(a,b),'OR':Or(a,b),'XOR':Xor(a,b),'XNOR':Not(Xor(a,b)), 'NAND':Not(And(a,b)), 'NOR':Not(Or(a,b))}[n[0]]

def from_sympy(x):
    if x==true: return ('CONST',1)
    if x==false: return ('CONST',0)
    if isinstance(x,Symbol): return ('VAR',str(x))
    if x.func==Not: return ('NOT',from_sympy(x.args[0]))
    if x.func==And or x.func==Or or x.func==Xor:
        op={And:'AND',Or:'OR',Xor:'XOR'}[x.func]
        args=[from_sympy(a) for a in x.args]
        n=args[0]
        for a in args[1:]: n=(op,n,a)
        return n
    raise ValueError(f'Expression simplifiée non gérée : {x}')

def fmt(n):
    if n[0]=='VAR': return n[1]
    if n[0]=='CONST': return str(n[1])
    if n[0]=='NOT':
        child=fmt(n[1]); return (child if n[1][0] in ('VAR','CONST','NOT') else f'({child})')+"'"
    op={'AND':' · ','OR':' + ','XOR':' ⊕ ','XNOR':' ⊙ ','NAND':' NAND ','NOR':' NOR '}[n[0]]
    return f'({fmt(n[1])}{op}{fmt(n[2])})'

# Quadruple gate pin maps (gate input A, input B, output). None means single-input inverter.
PINMAP={
 'NOT':('74HC04',[(1,None,2),(3,None,4),(5,None,6),(9,None,8),(11,None,10),(13,None,12)]),
 'AND':('74HC08',[(1,2,3),(4,5,6),(9,10,8),(12,13,11)]),
 'OR':('74HC32',[(1,2,3),(4,5,6),(9,10,8),(12,13,11)]),
 'XOR':('74HC86',[(1,2,3),(4,5,6),(9,10,8),(12,13,11)]),
 'NAND':('74HC00',[(1,2,3),(4,5,6),(9,10,8),(12,13,11)]),
 'NOR':('74HC02',[(2,3,1),(5,6,4),(8,9,10),(11,12,13)])
}

def make_gates(n):
    gates=[]; seen={}
    def walk(x):
        if x[0]=='VAR': return x[1]
        if x[0]=='CONST': return str(x[1])
        ins=[walk(y) for y in x[1:]]
        if x[0] in ('AND','OR','XOR','XNOR','NAND','NOR'): ins.sort()   # commutatif
        key=(x[0],tuple(ins))
        if key in seen: return seen[key]
        gid=f'G{len(gates)+1}'; gates.append({'id':gid,'type':x[0],'inputs':ins}); seen[key]=gid; return gid
    out=walk(n); return gates,out

def assign_pins(gates):
    counters={k:0 for k in PINMAP}; assignments={}
    for g in gates:
        typ=g['type']
        if typ not in PINMAP: continue
        ic,slots=PINMAP[typ]; idx=counters[typ]; chip=idx//len(slots); slot=slots[idx%len(slots)]; counters[typ]+=1
        assignments[g['id']]={'ic':ic,'chip':chip+1,'pins':slot}
    return assignments,counters

def draw(gates,out):
    if not gates:
        fig,ax=plt.subplots(figsize=(6,1.8)); ax.axis('off'); ax.text(.5,.5,f'S = {out}',ha='center',va='center',fontsize=18); return fig
    producers={g['id'] for g in gates}; depth={}
    for g in gates: depth[g['id']]=1+max([depth.get(x,0) for x in g['inputs']],default=0)
    cols={}
    for g in gates: cols.setdefault(depth[g['id']],[]).append(g)
    pos={}
    for dep,group in cols.items():
        for j,g in enumerate(group): pos[g['id']]=(dep*2.6,-(j-(len(group)-1)/2)*1.25)
    ins=sorted({x for g in gates for x in g['inputs'] if x not in producers and x not in ('0','1')})
    iy={x:-(i-(len(ins)-1)/2)*1.15 for i,x in enumerate(ins)}
    fig,ax=plt.subplots(figsize=(max(8,3*max(depth.values())+2),max(3,len(gates)*.72+1))); ax.axis('off')
    for x,y in iy.items(): ax.text(.05,y,x,ha='left',va='center',weight='bold',fontsize=12)
    for g in gates:
        x,y=pos[g['id']]; w,h=1.15,.7
        ax.add_patch(Rectangle((x-w/2,y-h/2),w,h,fill=False,lw=1.8)); ax.text(x,y,g['type'],ha='center',va='center',weight='bold',fontsize=8)
        for k,s in enumerate(g['inputs']):
            sx,sy=pos[s] if s in pos else (.55,iy.get(s,0))
            ty=y+(.16 if len(g['inputs'])==2 and k==0 else -.16 if len(g['inputs'])==2 else 0)
            ax.plot([sx+(w/2 if s in pos else .35),x-w/2],[sy,ty],color='#333',lw=1.3)
            ax.text((sx+x)/2,(sy+ty)/2+.06,s,fontsize=7,ha='center')
        if g['type']=='NOT': ax.add_patch(Circle((x+.64,y),.07,fill=False,lw=1.2))
        ax.text(x,y-.48,g['id'],ha='center',fontsize=7)
    if out in pos:
        x,y=pos[out]; ax.plot([x+.65,x+1.35],[y,y],color='#333',lw=1.5); ax.text(x+1.42,y,'S',va='center',weight='bold')
    else: ax.text(1.3,0,'S = '+out,weight='bold')
    ax.set_xlim(-.2,max(3,max(depth.values())*2.6+2)); ax.set_ylim(-max(2,len(gates)*.8),max(2,len(gates)*.8)); fig.tight_layout(); return fig

def kmap_frame(ast, variables):
    if len(variables) not in (2,3,4): return None
    n=len(variables); nr=2 if n<=3 else 4; nc=2 if n==2 else 4
    rowvars=variables[:1] if n==2 else (variables[:1] if n==3 else variables[:2])
    colvars=variables[1:] if n==2 else (variables[1:] if n==3 else variables[2:])
    def gray(k): return [i^(i>>1) for i in range(1<<k)]
    rows,cols=gray(len(rowvars)),gray(len(colvars)); data=[]
    for rv in rows:
        row=[]
        for cv in cols:
            bits=f'{rv:0{len(rowvars)}b}{cv:0{len(colvars)}b}'
            vals={v:int(b) for v,b in zip(variables,bits)}; row.append(int(ev(ast,vals)))
        data.append(row)
    return pd.DataFrame(data,index=[format(x,f'0{len(rowvars)}b') for x in rows],columns=[format(x,f'0{len(colvars)}b') for x in cols])

st.markdown('### 1. Saisis ton équation')
st.write("NON : `!A`, `~A`, `¬A`, `A'`  |  ET : `A.B`, `A*B`, `A AND B`  |  OU : `A+B`  |  XOR : `A^B`  |  NAND/NOR : mots-clés")
st.caption("Exemple : `A' . B + A . C`. Les ET doivent être écrits explicitement.")
expr=st.text_input('Équation booléenne', "(!A AND B) OR (A AND C)")
col1,col2=st.columns([1,1]); simplify=col1.checkbox('Simplifier automatiquement',value=True); show_kmap=col2.checkbox('Afficher la carte de Karnaugh',value=True)
if st.button('Analyser et générer le circuit',type='primary'):
    try:
        ast=Parser(expr).parse(); vs=sorted(vars_of(ast))
        if not vs: raise ValueError('L’équation doit contenir au moins une variable.')
        if len(vs)>8: raise ValueError('Maximum 8 variables pour la table de vérité.')
        syms={v:symbols(v) for v in vs}; simp_ast=from_sympy(simplify_logic(to_sympy(ast,syms),form='dnf')) if simplify else ast
        orig_gates,_=make_gates(ast); used_simplified=False
        if simplify:
            cand_gates,_=make_gates(simp_ast)
            if len(cand_gates)<len(orig_gates): used_simplified=True
            else: simp_ast=ast
        gates,out=make_gates(simp_ast); pins,counters=assign_pins(gates)
        truth=[]
        for bits in itertools.product([0,1],repeat=len(vs)):
            vv=dict(zip(vs,bits)); truth.append({**vv,'S':int(ev(ast,vv)),'S simplifiée':int(ev(simp_ast,vv))})
        st.session_state.result={'ast':ast,'simp':simp_ast,'vars':vs,'gates':gates,'out':out,'pins':pins,'counters':counters,'truth':truth,'expr':expr,'simplified':simplify,'used_simplified':used_simplified,'orig_count':len(orig_gates)}
    except Exception as e: st.error(str(e))

r=st.session_state.get('result')
if r:
    st.divider(); st.subheader('2. Résultat de l’analyse')
    a,b,c=st.columns(3); a.metric('Variables',len(r['vars'])); b.metric('Portes logiques',len(r['gates'])); c.metric('Circuits intégrés',sum(v for v in r['counters'].values()) and sum(math.ceil(v/len(PINMAP[k][1])) for k,v in r['counters'].items()) or 0)
    st.write('**Équation initiale :**',fmt(r['ast']))
    if r['used_simplified']: st.success('**Équation simplifiée :** '+fmt(r['simp']))
    elif r['simplified']: st.info("La forme simplifiée n'aurait pas réduit le nombre de portes : ton équation d'origine est conservée pour le schéma.")
    st.caption(f"Portes avant simplification : {r['orig_count']} • utilisées : {len(r['gates'])}")
    st.subheader('3. Schéma logique généré'); fig=draw(r['gates'],r['out']); st.pyplot(fig,use_container_width=True); plt.close(fig)
    st.subheader('4. Composants et brochage')
    component_rows=[]
    for typ,count in r['counters'].items():
        if count:
            ic,slots=PINMAP[typ]; component_rows.append({'CI':ic,'Fonction':typ,'Quantité de portes':count,'Nombre de boîtiers':math.ceil(count/len(slots)),'Boîtier':'DIP-14'})
    if component_rows: st.dataframe(pd.DataFrame(component_rows),hide_index=True,use_container_width=True)
    else: st.info('Aucun circuit intégré nécessaire : la sortie est directement une variable ou une constante.')
    for g in r['gates']:
        p=r['pins'][g['id']]; p1,p2,po=p['pins']; chip=f"{p['ic']} (CI {p['chip']})"
        if g['type']=='NOT': st.write(f"- **{g['id']} — {chip}** : {g['inputs'][0]} → broche {p1} ; sortie broche {po} → {g['id']}.")
        else: st.write(f"- **{g['id']} — {chip}** : {g['inputs'][0]} → broche {p1} ; {g['inputs'][1]} → broche {p2} ; sortie broche {po} → {g['id']}.")
    st.info('Pour les 74HC en DIP-14 : broche 14 = VCC et broche 7 = GND (à confirmer sur la fiche fabricant). Ajouter un condensateur 100 nF par CI entre VCC et GND. Ne jamais laisser une entrée CMOS inutilisée flottante. Prévoir une résistance série pour chaque LED.')
    st.subheader('5. Table de vérité'); st.dataframe(pd.DataFrame(r['truth']),hide_index=True,use_container_width=True)
    if show_kmap:
        km=kmap_frame(r['ast'],r['vars'])
        if km is not None:
            st.subheader('6. Carte de Karnaugh')
            nv=len(r['vars']); rn=''.join(r['vars'][:1] if nv<=3 else r['vars'][:2]); cn=''.join(r['vars'][1:] if nv<=3 else r['vars'][2:])
            st.caption(f'Lignes : {rn} • Colonnes : {cn} • ordre Gray (une seule variable change d’une case à l’autre, y compris entre la première et la dernière). Les cases à 1 sont colorées.')
            km2=km.copy(); km2.index.name=f'{rn} \\ {cn}'
            st.dataframe(km2.style.map(lambda v:'background-color:#2e7d32;color:white;font-weight:bold' if v==1 else 'color:#888'),use_container_width=True)
        else: st.info('La carte de Karnaugh est affichée pour 2 à 4 variables.')
    st.subheader('7. Simulation interactive')
    st.caption('Change les interrupteurs pour tester la sortie du circuit. La simulation utilise l’équation initiale.')
    sim={}
    cc=st.columns(min(4,len(r['vars'])))
    for i,v in enumerate(r['vars']): sim[v]=cc[i%len(cc)].toggle(v,value=False,key='sim_'+v)
    result=int(ev(r['ast'],sim)); st.metric('Sortie S',result,delta='Niveau logique haut' if result else 'Niveau logique bas')
    st.subheader('8. Export du projet')
    payload={'format':'ElectroAI-Boolean-v2','expression':r['expr'],'simplified_expression':fmt(r['simp']),'variables':r['vars'],'gates':r['gates'],'pin_assignments':r['pins'],'truth_table':r['truth'],'notes':'Brochage pédagogique à vérifier sur la fiche technique du fabricant.'}
    st.download_button('Télécharger le projet JSON',json.dumps(payload,indent=2,ensure_ascii=False),file_name='electroai_boolean_v2.json',mime='application/json')
    csv=pd.DataFrame(r['truth']).to_csv(index=False).encode('utf-8')
    st.download_button('Télécharger la table de vérité CSV',csv,file_name='table_verite.csv',mime='text/csv')
with st.expander('Exemples à tester'):
    st.code("A' . B + A . C\n(A + B') . C\nA XOR B\n(A NAND B) OR C\nA NOR B")
st.caption('ElectroAI Boolean V2.1 • local et gratuit • outil pédagogique non certifié.')
