
import streamlit as st, re, itertools, json
import matplotlib.pyplot as plt
from matplotlib.patches import Rectangle, Circle

st.set_page_config(page_title="shemalogicelec", page_icon="⚡", layout="wide")
st.title("⚡ shemalogicelec V1 — ABC → circuit logique")
st.caption("Prototype gratuit, local et sans API. Convertit une expression en portes logiques, brochage indicatif et table de vérité.")
st.warning("Outil pédagogique : vérifie les fiches techniques exactes avant tout câblage réel.")

TOKEN = re.compile(r'\s*(AND|OR|NOT|XOR|[A-Za-z][A-Za-z0-9_]*|[()+*.&|!~^¬\'’])', re.I)

class Parser:
    def __init__(self,s):
        self.t=[]; i=0
        while i<len(s):
            if not s[i:].strip(): break
            m=TOKEN.match(s,i)
            if not m: raise ValueError(f"Caractère non reconnu près de « {s[i:]} »")
            self.t.append(m.group(1)); i=m.end()
        self.i=0
    def peek(self): return self.t[self.i] if self.i<len(self.t) else None
    def take(self):
        x=self.peek()
        if x is not None:self.i+=1
        return x
    def parse(self):
        if not self.t: raise ValueError("Saisis une équation.")
        n=self.or_expr()
        if self.peek() is not None: raise ValueError(f"Élément inattendu : {self.peek()}")
        return n
    def or_expr(self):
        n=self.xor_expr()
        while self.peek() and self.peek().upper() in ("+","|","OR"):
            self.take(); n=("OR",n,self.xor_expr())
        return n
    def xor_expr(self):
        n=self.and_expr()
        while self.peek() and self.peek().upper() in ("^","XOR"):
            self.take(); n=("XOR",n,self.and_expr())
        return n
    def and_expr(self):
        n=self.unary()
        while self.peek() and self.peek().upper() in (".","*","&","AND"):
            self.take(); n=("AND",n,self.unary())
        return n
    def unary(self):
        t=self.peek()
        if t and t.upper() in ("!","~","¬","NOT"):
            self.take(); n=("NOT",self.unary())
        elif t=="(":
            self.take(); n=self.or_expr()
            if self.take()!=")": raise ValueError("Parenthèse fermante manquante.")
        elif t and re.fullmatch(r"[A-Za-z][A-Za-z0-9_]*",t):
            self.take(); n=("VAR",t.upper())
        else: raise ValueError(f"Variable ou parenthèse attendue, reçu : {t}")
        while self.peek() in ("'","’"):
            self.take(); n=("NOT",n)
        return n

def vars_of(n):
    if n[0]=="VAR": return {n[1]}
    out=set()
    for x in n[1:]:
        if isinstance(x,tuple): out |= vars_of(x)
    return out

def ev(n,v):
    if n[0]=="VAR": return bool(v[n[1]])
    if n[0]=="NOT": return not ev(n[1],v)
    a,b=ev(n[1],v),ev(n[2],v)
    return (a and b) if n[0]=="AND" else ((a or b) if n[0]=="OR" else (a!=b))

def make_gates(n):
    gs=[]
    def walk(x):
        if x[0]=="VAR": return x[1]
        ins=[walk(y) for y in x[1:]]
        gid=f"G{len(gs)+1}"; gs.append({"id":gid,"type":x[0],"inputs":ins})
        return gid
    return gs,walk(n)

PM={
 "NOT":("74HC04",[(1,None,2),(3,None,4),(5,None,6),(9,None,8),(11,None,10),(13,None,12)]),
 "AND":("74HC08",[(1,2,3),(4,5,6),(9,10,8),(12,13,11)]),
 "OR":("74HC32",[(1,2,3),(4,5,6),(9,10,8),(12,13,11)]),
 "XOR":("74HC86",[(1,2,3),(4,5,6),(9,10,8),(12,13,11)])
}
def draw(gs,out):
    producer={g["id"] for g in gs}; depth={}
    for g in gs: depth[g["id"]]=1+max([depth.get(x,0) for x in g["inputs"]],default=0)
    cols={}
    for g in gs: cols.setdefault(depth[g["id"]],[]).append(g)
    pos={}
    for dep,group in cols.items():
        for j,g in enumerate(group): pos[g["id"]]=(dep*2.5,-(j-(len(group)-1)/2)*1.25)
    ins=sorted({x for g in gs for x in g["inputs"] if x not in producer})
    iy={x:-(i-(len(ins)-1)/2)*1.15 for i,x in enumerate(ins)}
    fig,ax=plt.subplots(figsize=(max(8,2.7*max(depth.values(),default=1)+2),max(3,len(gs)*.7+1)))
    ax.axis("off")
    for x,y in iy.items(): ax.text(.05,y,x,ha="left",va="center",weight="bold",fontsize=12)
    for g in gs:
        x,y=pos[g["id"]]; w,h=1.05,.68
        ax.add_patch(Rectangle((x-w/2,y-h/2),w,h,fill=False,lw=1.8))
        ax.text(x,y,g["type"],ha="center",va="center",weight="bold",fontsize=9)
        for k,s in enumerate(g["inputs"]):
            sx,sy=pos[s] if s in pos else (.65,iy[s])
            ty=y+(.15 if len(g["inputs"])==2 and k==0 else -.15 if len(g["inputs"])==2 else 0)
            ax.plot([sx+(w/2 if s in pos else .35),x-w/2],[sy,ty],color="#333",lw=1.4)
            ax.text((sx+x)/2,(sy+ty)/2+.07,s,fontsize=7,ha="center")
        if g["type"]=="NOT": ax.add_patch(Circle((x+.60,y),.07,fill=False,lw=1.3))
        ax.text(x,y-.48,g["id"],ha="center",fontsize=7)
    if out in pos:
        x,y=pos[out]; ax.plot([x+.6,x+1.25],[y,y],color="#333",lw=1.5)
        ax.text(x+1.35,y,"S = "+out,va="center",weight="bold")
    else: ax.text(1.3,0,"S = "+out,weight="bold")
    ax.set_xlim(-.2,max(3,max(depth.values(),default=1)*2.5+2)); ax.set_ylim(-max(2,len(gs)*.8),max(2,len(gs)*.8))
    fig.tight_layout(); return fig

st.markdown("### 1. Saisis l'équation")
st.write("NON : `!A`, `~A`, `¬A`, `A'`  |  ET : `A . B`, `A*B`, `A AND B`  |  OU : `A+B`, `A OR B`  |  XOR : `A^B`")
st.caption("Écris explicitement les ET : `A' . B + A . C` (pas de juxtaposition implicite `A'B`).")
expr=st.text_input("Équation booléenne", "(!A AND B) OR (A AND C)")
if st.button("Convertir en circuit",type="primary"):
    try:
        ast=Parser(expr).parse(); vs=sorted(vars_of(ast))
        if len(vs)>8: raise ValueError("Maximum 8 variables pour la table de vérité.")
        gs,out=make_gates(ast); used={k:0 for k in PM}; pins={}
        for g in gs:
            typ=g["type"]; ic,slots=PM[typ]; idx=used[typ]
            if idx>=len(slots): raise ValueError(f"Plus de portes {typ} que ne peut contenir un seul {ic}.")
            used[typ]+=1; pins[g["id"]]={"ic":ic,"pins":slots[idx]}
        st.session_state.res={"ast":ast,"vs":vs,"gs":gs,"out":out,"used":used,"pins":pins,"expr":expr}
    except Exception as e: st.error(str(e))

r=st.session_state.get("res")
if r:
    st.divider(); st.subheader("2. Schéma logique")
    st.pyplot(draw(r["gs"],r["out"]),use_container_width=True)
    a,b,c=st.columns(3); a.metric("Entrées",len(r["vs"])); b.metric("Portes",len(r["gs"])); c.metric("Familles de CI",sum(v>0 for v in r["used"].values()))
    st.subheader("3. Composants")
    comps=[]
    for typ,(ic,_) in PM.items():
        if r["used"][typ]: comps.append({"Référence":ic,"Fonction":typ,"Quantité":1,"Boîtier":"DIP-14"})
    st.table(comps)
    st.subheader("4. Câblage broche par broche")
    st.write("Pour les boîtiers DIP-14 74HC usuels : broche 14 = +5 V ; broche 7 = GND. Vérifie la fiche technique de la référence achetée.")
    output_pins={}
    for g in r["gs"]:
        ic=r["pins"][g["id"]]["ic"]; p1,p2,po=r["pins"][g["id"]]["pins"]
        output_pins[g["id"]]=f"{ic} broche {po}"
    for g in r["gs"]:
        ic=r["pins"][g["id"]]["ic"]; p1,p2,po=r["pins"][g["id"]]["pins"]
        if g["type"]=="NOT":
            st.write(f"- **{g['id']} ({ic})** : {g['inputs'][0]} → entrée broche {p1} ; sortie broche {po} → signal {g['id']}.")
        else:
            st.write(f"- **{g['id']} ({ic})** : {g['inputs'][0]} → broche {p1} ; {g['inputs'][1]} → broche {p2} ; sortie broche {po} → signal {g['id']}.")
    if r["out"] in output_pins: st.success("Sortie S : "+output_pins[r["out"]])
    else: st.success("Sortie S directement reliée à l'entrée "+r["out"])
    st.info("Alimentation : relier chaque broche 14 au +5 V et chaque broche 7 au GND. Ajouter idéalement 100 nF entre 14 et 7 sur chaque CI. Fixer les entrées inutilisées au niveau logique 0 ou 1 : ne pas les laisser flottantes. Pour une LED, ajouter une résistance série.")
    st.subheader("5. Table de vérité")
    import pandas as pd
    truth=[]
    for bits in itertools.product([0,1],repeat=len(r["vs"])):
        vv=dict(zip(r["vs"],bits)); truth.append({**vv,"S":int(ev(r["ast"],vv))})
    st.dataframe(pd.DataFrame(truth),hide_index=True,use_container_width=True)
    st.subheader("6. Export JSON")
    data={"format":"ElectroAI-Boolean-v1","expression":r["expr"],"variables":r["vs"],"output":r["out"],"gates":r["gs"],"components":comps,
          "pin_assignments":{gid:{"ic":v["ic"],"input_pins":v["pins"][:2],"output_pin":v["pins"][2]} for gid,v in r["pins"].items()},
          "power":{"VCC_pin":14,"GND_pin":7,"supply_V":5},"truth_table":truth}
    st.download_button("Télécharger le JSON",json.dumps(data,indent=2,ensure_ascii=False),file_name="electroai_boolean.json",mime="application/json")
with st.expander("Exemples"):
    st.code("(!A AND B) OR (A AND C)\nA' . B + A . C\n(A + B') . C\nA XOR B")
st.caption("ElectroAI Boolean v1 — outil pédagogique, brochage indicatif, non certifié.")
