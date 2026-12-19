"""Onde a estrada é mais perigosa · PRF · Streamlit + Supabase + Plotly (v2 interativa)"""
import html as _h
import math
import os
from datetime import date

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1  # noqa: F401  (st.components.v1.html)
from plotly.subplots import make_subplots
from sqlalchemy import create_engine, text

st.set_page_config(page_title="Onde a estrada é mais perigosa", page_icon="🛣️",
                   layout="wide", initial_sidebar_state="collapsed")

T = "prf.acidentes"
UF_TXT = {
    "AC": "no Acre", "AL": "em Alagoas", "AP": "no Amapá", "AM": "no Amazonas", "BA": "na Bahia",
    "CE": "no Ceará", "DF": "no Distrito Federal", "ES": "no Espírito Santo", "GO": "em Goiás",
    "MA": "no Maranhão", "MT": "em Mato Grosso", "MS": "em Mato Grosso do Sul",
    "MG": "em Minas Gerais", "PA": "no Pará", "PB": "na Paraíba", "PR": "no Paraná",
    "PE": "em Pernambuco", "PI": "no Piauí", "RJ": "no Rio de Janeiro",
    "RN": "no Rio Grande do Norte", "RS": "no Rio Grande do Sul", "RO": "em Rondônia",
    "RR": "em Roraima", "SC": "em Santa Catarina", "SP": "em São Paulo", "SE": "em Sergipe",
    "TO": "no Tocantins"}
DIAS = ["Dom", "Seg", "Ter", "Qua", "Qui", "Sex", "Sáb"]
PAL = ["#f3d9a4", "#e8a33d", "#d0612c", "#a8281d", "#5e1510"]
INK, SOFT, LINE = "#1e1a16", "#6a6158", "#ddd5c8"

CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700;9..144,800&family=Inter:wght@400;500;600;700&display=swap');
:root{--bg:#f3f0ea;--card:#fbf9f5;--ink:#1e1a16;--soft:#6a6158;--line:#ddd5c8;--c0:#e9e3d8;--c1:#f3d9a4;--c2:#e8a33d;--c3:#d0612c;--c4:#a8281d;--c5:#5e1510}
header[data-testid=stHeader],footer,#MainMenu,[data-testid=stToolbar],[data-testid=stHeaderActionElements]{display:none!important}
.stApp{background:var(--bg);color:var(--ink);font-family:Inter,system-ui,sans-serif;font-size:17px}
.block-container{max-width:1240px;padding:16px clamp(16px,4vw,40px) 64px!important}
.stMarkdown h1,.stMarkdown h2,.stMarkdown h3{font-family:Fraunces,Georgia,serif;font-weight:700;line-height:1.06;letter-spacing:-.01em;margin:0 0 .45em;padding:0;color:var(--ink)}
.stMarkdown h1{font-size:clamp(40px,6vw,76px);font-weight:800}
.stMarkdown h2{font-size:clamp(28px,4.2vw,44px)}
.stMarkdown h3{font-size:22px}
.stMarkdown p{margin:0}
.eb{font-size:14px;font-weight:600;color:var(--c4);margin-bottom:12px}
.lede{font-size:clamp(16px,1.9vw,19px);color:var(--soft);line-height:1.5;margin:0 0 14px}
.src{font-size:13px;color:var(--soft)}
.sec{padding-top:clamp(36px,6vw,72px);margin-top:clamp(20px,3vw,40px);border-top:1px solid var(--line)}
.cont{display:flex;align-items:baseline;gap:10px;margin:18px 0 0;font-size:15px;color:var(--soft)}
.cont b{font-family:Fraunces,serif;font-size:clamp(34px,5vw,52px);color:var(--c4);line-height:1}
.kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-top:24px}
.kpis b{display:block;font-family:Fraunces,serif;font-size:clamp(26px,3.6vw,40px);line-height:1;font-weight:800}
.kpis span{font-size:14px;color:var(--soft)}
.badge{display:inline-block;font-size:12px;font-weight:700;padding:2px 8px;border-radius:999px;margin-left:6px;vertical-align:middle}
.up{background:#f6d5cf;color:var(--c4)}.down{background:#d9ecd5;color:#2f6b2a}
.nav{display:flex;gap:2px;overflow-x:auto;margin:6px 0 0;scrollbar-width:none}
.nav a{flex:none;font-size:14px;font-weight:600;color:var(--soft)!important;text-decoration:none;padding:10px 12px;border-radius:999px;white-space:nowrap}
.nav a:hover{background:var(--ink);color:var(--bg)!important}
.ins{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:12px;margin:14px 0}
.ins div,.let div{background:var(--card);border-radius:12px;padding:14px 16px;font-size:14px;color:var(--soft)}
.ins b,.let b{display:block;font-family:Fraunces,serif;font-size:clamp(26px,3.6vw,38px);line-height:1.05;color:var(--ink)}
.let{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:12px;margin-top:14px}
.ficha{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:12px;margin:14px 0}
.ficha div{background:var(--card);border-radius:12px;padding:14px 16px;font-size:14px;color:var(--soft)}
.ficha b{display:block;font-family:Fraunces,serif;font-size:clamp(24px,3.4vw,36px);line-height:1.05;color:var(--ink)}
.note{border-left:3px solid var(--c2);padding:4px 0 4px 14px;margin:18px 0;color:var(--soft);font-size:15px}
[data-testid=stPlotlyChart]{background:var(--card);border-radius:14px;padding:6px}
div[data-baseweb=select]>div,.stTextInput input{border-radius:999px!important;border:1px solid var(--ink)!important;background:var(--card)!important;font-weight:600}
[data-testid^=stBaseButton-segmented_control]{border-radius:999px!important;font-weight:600;border:1px solid var(--line)!important;background:transparent!important;color:var(--ink)!important}
[data-testid=stBaseButton-segmented_controlActive]{background:var(--ink)!important;color:var(--bg)!important;border-color:var(--ink)!important}
.stButton>button{border-radius:999px;border:1px solid var(--ink);font-weight:600;background:transparent;color:var(--ink)}
.stButton>button:hover{background:var(--ink);color:var(--bg);border-color:var(--ink)}
button[data-baseweb=tab]{font-weight:600}
div[data-baseweb=tab-highlight]{background:var(--c4)!important}
label[data-testid=stWidgetLabel] p{font-size:13px;font-weight:600;color:var(--soft)}
@media(max-width:820px){.ins,.ficha{grid-template-columns:repeat(2,minmax(0,1fr))}}
</style>"""

# ------------------------------------------------------------------ helpers
esc = _h.escape


def H(s: str) -> str:
    return "\n".join(l.strip() for l in s.splitlines() if l.strip())


def show(s: str):
    st.markdown(H(s), unsafe_allow_html=True)


def nf(n, d=0) -> str:
    return f"{float(n):,.{d}f}".replace(",", "X").replace(".", ",").replace("X", ".")


def nome(s) -> str:
    t = str(s).title()
    for w in ("De", "Da", "Do", "Dos", "Das", "E"):
        t = t.replace(f" {w} ", f" {w.lower()} ")
    return t


@st.cache_resource
def engine():
    url = st.secrets.get("DATABASE_URL") if hasattr(st, "secrets") else None
    url = url or os.environ["DATABASE_URL"]
    url = url.replace("postgresql://", "postgresql+psycopg2://", 1)
    return create_engine(url, pool_size=3, pool_pre_ping=True)


@st.cache_data(ttl=3600, show_spinner=False)
def q(sql: str, **p) -> pd.DataFrame:
    with engine().connect() as c:
        return pd.read_sql(text(sql), c, params=p)


def lay(fig, h=340, **k):
    base = dict(
        height=h, margin=dict(l=8, r=8, t=30, b=8), paper_bgcolor="rgba(0,0,0,0)", plot_bgcolor="rgba(0,0,0,0)",
        font=dict(family="Inter, sans-serif", color=INK, size=13),
        hoverlabel=dict(bgcolor=INK, font_color="#f3f0ea", font_size=13),
        legend=dict(orientation="h", y=1.14, x=0))
    base.update(k)  # permite sobrescrever margin, bargap etc.
    fig.update_layout(**base)
    fig.update_xaxes(gridcolor=LINE, zeroline=False)
    fig.update_yaxes(gridcolor=LINE, zeroline=False)
    # sem "apagar" as barras não selecionadas depois de um clique
    fig.update_traces(selected=dict(marker=dict(opacity=1)), unselected=dict(marker=dict(opacity=1)),
                      selector=dict(type="bar"))
    return fig


def plot(fig, key=None, on_click=None, **kw):
    cfg = {"displayModeBar": False}
    if on_click:
        st.plotly_chart(fig, key=key, on_select=on_click, selection_mode="points", config=cfg, width="stretch")
    else:
        st.plotly_chart(fig, key=key, config=cfg, width="stretch")


def _ponto(key):
    try:
        pts = st.session_state[key]["selection"]["points"]
        return pts[0] if pts else None
    except Exception:
        return None


def pick_ano():
    p = _ponto("g_tempo")
    if p:
        st.session_state["ano"] = int(p["x"])


def pick_cidade():
    p = _ponto("g_rank")
    if p:
        st.session_state["cidade"] = str(p["y"]).upper()


def pick_trecho():
    p = _ponto("g_km")
    if p:
        st.session_state["trecho"] = int(p["x"])


def sorteia():
    c = st.session_state.get("_cands") or []
    if c:
        st.session_state["cidade"] = c[int(pd.Timestamp.now().value) % len(c)]


# ------------------------------------------------------------------ figuras
def limpa_coords(df):
    """Tira coordenadas impossíveis (0,0, invertidas, de outro estado) que desenquadram o mapa."""
    d = df[df.latitude.between(-34, 6) & df.longitude.between(-75, -28)]
    d = d[(d.latitude != 0) & (d.longitude != 0)]
    if len(d) < 20:
        return d
    # fica com o miolo da nuvem de pontos: corta 0,5% de cada ponta e uma folga de 0,3°
    la0, la1 = d.latitude.quantile([.005, .995])
    lo0, lo1 = d.longitude.quantile([.005, .995])
    return d[d.latitude.between(la0 - .3, la1 + .3) & d.longitude.between(lo0 - .3, lo1 + .3)]


UF_COD = {"RO": 11, "AC": 12, "AM": 13, "RR": 14, "PA": 15, "AP": 16, "TO": 17, "MA": 21, "PI": 22, "CE": 23,
          "RN": 24, "PB": 25, "PE": 26, "AL": 27, "SE": 28, "BA": 29, "MG": 31, "ES": 32, "RJ": 33, "SP": 35,
          "PR": 41, "SC": 42, "RS": 43, "MS": 50, "MT": 51, "GO": 52, "DF": 53}


def _ajusta_aneis(geo):
    """Deixa os polígonos no sentido que o D3 espera (externo horário) e arredonda as coordenadas
    para ~100 m, o que deixa o arquivo bem menor sem mudar o desenho."""
    def area(r):  # shoelace: positivo = anti-horário
        return sum(x0 * y1 - x1 * y0 for (x0, y0), (x1, y1) in zip(r, r[1:]))

    def anel(r, externo):
        r = [[round(x, 3), round(y, 3)] for x, y in r]
        r = [p for k, p in enumerate(r) if k == 0 or p != r[k - 1]]
        if len(r) < 4:
            return None
        anti = area(r) > 0
        return r[::-1] if (externo and anti) or (not externo and not anti) else r

    def poligono(poly):
        rs = [anel(r, k == 0) for k, r in enumerate(poly)]
        return [r for r in rs if r] if rs[0] else None

    for f in geo["features"]:
        g = f["geometry"]
        if g["type"] == "Polygon":
            g["coordinates"] = poligono(g["coordinates"]) or g["coordinates"]
        elif g["type"] == "MultiPolygon":
            g["coordinates"] = [p for p in (poligono(p) for p in g["coordinates"]) if p] or g["coordinates"]
    return geo


@st.cache_data(ttl=30 * 86400, show_spinner=False)
def malha_uf(uf: str):
    """Contorno dos municípios do estado. Fica em cache por 30 dias.
    Fonte principal: malha do IBGE publicada no projeto geodata-br (GitHub); reserva: API do IBGE."""
    import requests
    cod = UF_COD.get(uf)
    if not cod:
        return None
    try:
        geo = requests.get(f"https://raw.githubusercontent.com/tbrugz/geodata-br/master/geojson/geojs-{cod}-mun.json",
                           timeout=30).json()
        for f in geo["features"]:
            f["properties"] = {"nome": f["properties"].get("name", "")}
        return _ajusta_aneis(geo)
    except Exception:
        pass
    try:
        geo = requests.get(f"https://servicodados.ibge.gov.br/api/v3/malhas/estados/{cod}",
                           params={"formato": "application/vnd.geo+json", "intrarregiao": "municipio",
                                   "qualidade": "minima"}, timeout=30).json()
        nomes = requests.get(f"https://servicodados.ibge.gov.br/api/v1/localidades/estados/{cod}/municipios",
                             timeout=30).json()
        nm = {str(m["id"]): m["nome"] for m in nomes}
        for f in geo["features"]:
            f["properties"] = {"nome": nm.get(str(f["properties"].get("codarea")), "")}
        return _ajusta_aneis(geo)
    except Exception:
        return None


MAPA_HTML = """<!doctype html><html lang="pt-BR" translate="no"><head><meta charset="utf-8">
<style>
:root{--bg:#0b0b0d;--card:#0b0b0d;--ink:#f2efe9;--soft:#a39d94;--line:#2c2c33;--c0:#16161b}
*{box-sizing:border-box}body{margin:0;font:14px Inter,system-ui,sans-serif;color:var(--ink);background:transparent}
.box{background:var(--card);border-radius:14px;padding:10px 10px 6px;position:relative}
.top{display:flex;flex-wrap:wrap;gap:6px 16px;align-items:center;justify-content:space-between;margin:0 4px 6px}
.lg{display:flex;gap:14px;flex-wrap:wrap}
.lg button{all:unset;cursor:pointer;display:inline-flex;gap:7px;align-items:center;font-size:13px;color:var(--soft);padding:3px 2px}
.lg button[aria-pressed=false]{opacity:.35;text-decoration:line-through}
.lg i{display:inline-block;border-radius:50%}
.zm{display:flex;gap:4px}
.zm button{width:30px;height:30px;border-radius:999px;border:1px solid #3a3a44;background:#16161b;color:var(--ink);font-weight:700;cursor:pointer}
svg{width:100%;height:auto;display:block;touch-action:none;cursor:grab}
svg:active{cursor:grabbing}
.mu{fill:#16161b;stroke:#3d4a5c;stroke-width:.8;vector-effect:non-scaling-stroke}
.mu:hover{fill:#232a36;stroke:#7fa3c9}
.uf{fill:none;stroke:#bcae99;stroke-width:1.2;vector-effect:non-scaling-stroke;pointer-events:none}
.tip{position:absolute;pointer-events:none;background:#f2efe9;color:#0b0b0d;padding:8px 10px;border-radius:8px;font-size:13px;line-height:1.4;opacity:0;max-width:230px;transition:opacity .1s;z-index:2}
.src{font-size:12px;color:var(--soft);margin:4px 4px 0}
</style></head><body><div class="box">
<div class="top"><div class="lg" id="lg"></div>
<div class="zm"><button id="zi" aria-label="Aproximar">+</button><button id="zo" aria-label="Afastar">−</button><button id="zr" aria-label="Ver o estado inteiro">⟲</button></div></div>
<svg id="m" role="img" aria-label="Mapa dos acidentes"></svg><div class="tip" id="tip"></div>
<div class="src" id="src"></div></div>
<script src="https://cdnjs.cloudflare.com/ajax/libs/d3/7.8.5/d3.min.js"></script>
<script>
const P=__PTS__, G=__GEO__, MODO="__MODO__";
const PAL=["#f3d9a4","#e8a33d","#d0612c","#a8281d","#5e1510"];
const W=600,H=600, svg=d3.select("#m").attr("viewBox",`0 0 ${W} ${H}`), tip=document.getElementById("tip");
// O IBGE segue o padrão GeoJSON (anti-horário); o D3 quer horário. Se a área der "o mundo inteiro", inverte os anéis.
if(G) G.features.forEach(f=>{ if(d3.geoArea(f)>2*Math.PI){ const g=f.geometry;
  const inv=poly=>poly.forEach(r=>r.reverse());
  if(g.type==="Polygon") inv(g.coordinates); else if(g.type==="MultiPolygon") g.coordinates.forEach(inv); } });
const alvo=G||{type:"MultiPoint",coordinates:P.map(p=>[p[0],p[1]])};
const pr=d3.geoMercator().fitExtent([[10,10],[W-10,H-10]],alvo), path=d3.geoPath(pr);
const g=svg.append("g");
const esc=s=>String(s??"").replace(/[&<>"]/g,c=>({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
const nf=n=>Number(n).toLocaleString("pt-BR");
function mostra(h,e){ const r=document.querySelector(".box").getBoundingClientRect(); tip.innerHTML=h; tip.style.opacity=1;
  tip.style.left=Math.min(e.clientX-r.left+14,r.width-240)+"px"; tip.style.top=(e.clientY-r.top+14)+"px"; }
const some=()=>tip.style.opacity=0;
if(G){
  g.append("g").selectAll("path").data(G.features).join("path").attr("class","mu").attr("d",path)
   .on("mousemove",(e,f)=>{ if(MODO!=="Calor"&&e.target===e.currentTarget){ const n=P.filter(p=>p[3]===f.properties.nome); 
      mostra(`<b>${esc(f.properties.nome)}</b><br>${nf(n.length)} acidentes · ${nf(d3.sum(n,p=>p[2]))} mortes`,e);} })
   .on("mouseleave",some);
}
const xy=p=>pr([p[0],p[1]]);
// a PRF grava sem acento ("CANINDE"); o IBGE com ("Canindé"): compara sem acento e mostra o nome do IBGE
const sa=t=>String(t||"").normalize("NFD").replace(/[\u0300-\u036f]/g,"").toLowerCase().trim();
if(G){ const nm=new Map(G.features.map(f=>[sa(f.properties.nome),f.properties.nome])); P.forEach(p=>{ p[3]=nm.get(sa(p[3]))||p[3]; }); }
let K=1;
if(MODO==="Calor"){
  // escala logarítmica: sem ela, Fortaleza "apaga" o resto do estado
  const cont=d3.contourDensity().x(p=>xy(p)[0]).y(p=>xy(p)[1]).weight(p=>1+4*p[2]).size([W,H]).bandwidth(7).contours(P);
  const th=d3.range(9).map(i=>cont.max*Math.pow(.5,8-i)*.9);
  const cor=d3.scaleSequentialLog(d3.interpolateRgbBasis(["#3b0f70","#8c2981","#de4968","#fe9f6d","#fcfdbf"])).domain([th[0],cont.max]);
  g.append("g").style("pointer-events","none").selectAll("path").data(th.map(t=>cont(t))).join("path")
   .attr("d",d3.geoPath()).attr("fill",d=>cor(d.value)).attr("fill-opacity",.8);
  document.getElementById("lg").innerHTML=`<span style="font-size:13px;color:#a39d94">Quanto mais claro, mais acidentes: cada faixa tem o dobro da anterior (mortes pesam 5×)</span>`;
}else{
  const sem=P.filter(p=>!(p[2]>0)), com=P.filter(p=>p[2]>0);
  const camada=(d,r,cor,op)=>g.append("g").selectAll("circle").data(d).join("circle")
    .attr("cx",p=>xy(p)[0]).attr("cy",p=>xy(p)[1]).attr("r",r).attr("fill",cor).attr("fill-opacity",op)
    .attr("stroke","#0b0b0d").attr("stroke-width",.5).attr("data-r",r).style("cursor","pointer")
    .on("mousemove",(e,p)=>{ d3.select(e.currentTarget).attr("r",r*1.8/K);
       mostra(`<b>${esc(p[3])}</b><br>${esc(p[4])} · ${esc(p[5])}<br>${esc(p[6])}<br>${p[2]>0?`<b>${nf(p[2])} morte(s)</b>`:"sem mortes"}`,e); })
    .on("mouseleave",e=>{ d3.select(e.currentTarget).attr("r",r/K); some(); });
  const cs=camada(sem,2.4,"#ffb238",.7), cc=camada(com,4.4,"#ff3b30",.95);
  const on={s:true,c:true};
  const lg=document.getElementById("lg");
  lg.innerHTML=`<button data-k="s" aria-pressed="true"><i style="width:8px;height:8px;background:#ffb238"></i>Sem morte (${nf(sem.length)})</button>
    <button data-k="c" aria-pressed="true"><i style="width:11px;height:11px;background:#ff3b30"></i>Com morte (${nf(com.length)})</button>`;
  lg.querySelectorAll("button").forEach(b=>b.onclick=()=>{ const k=b.dataset.k; on[k]=!on[k]; b.setAttribute("aria-pressed",on[k]);
    (k==="s"?cs:cc).attr("display",on[k]?null:"none"); });
  g.node().__redim=()=>{ cs.attr("r",2.6/K); cc.attr("r",4.2/K); };
}
// nomes das cidades com mais acidentes, para o leitor se localizar
let rot=null;
if(G){ const cont=d3.rollup(P,v=>v.length,p=>p[3]);
  // até 7 nomes, pulando os que ficariam em cima de outro já escrito
  const top=[], cand=G.features.filter(f=>cont.get(f.properties.nome)).sort((a,b)=>cont.get(b.properties.nome)-cont.get(a.properties.nome));
  for(const f of cand){ const [x,y]=path.centroid(f); if(top.every(t=>{ const [x2,y2]=path.centroid(t); return Math.abs(x-x2)>70||Math.abs(y-y2)>22; })) top.push(f); if(top.length>=7) break; }
  rot=g.append("g").style("pointer-events","none").selectAll("text").data(top).join("text")
    .attr("transform",f=>`translate(${path.centroid(f)})`).attr("dy",-9).attr("text-anchor","middle")
    .attr("font-size",12).attr("font-weight",700).attr("fill","#ffffff")
    .attr("paint-order","stroke").attr("stroke","#0b0b0d").attr("stroke-width",3.5).attr("stroke-linejoin","round")
    .text(f=>f.properties.nome); }
const zoom=d3.zoom().scaleExtent([1,12]).translateExtent([[0,0],[W,H]])
  .filter(e=>e.type!=="wheel"||e.ctrlKey||e.metaKey)
  .on("zoom",e=>{ K=e.transform.k; g.attr("transform",e.transform); if(g.node().__redim) g.node().__redim();
    if(rot) rot.attr("font-size",12/K).attr("stroke-width",3.5/K).attr("dy",-9/K); });
svg.call(zoom);
document.getElementById("zi").onclick=()=>svg.transition().call(zoom.scaleBy,1.6);
document.getElementById("zo").onclick=()=>svg.transition().call(zoom.scaleBy,1/1.6);
document.getElementById("zr").onclick=()=>svg.transition().call(zoom.transform,d3.zoomIdentity);
document.getElementById("src").textContent="Arraste para mover · botões + e − (ou Ctrl + rolar) para zoom"+(G?" · malha: IBGE (geodata-br)":"");
</script></body></html>"""


def mapa_html(df, geo, modo):
    import json
    cols = ["longitude", "latitude", "mortos", "municipio", "data", "via", "causa"]
    d = df[cols].copy()
    d["mortos"] = d.mortos.fillna(0).astype(int)
    d["longitude"] = d.longitude.round(4)
    d["latitude"] = d.latitude.round(4)
    pts = json.dumps(d.astype(object).where(d.notna(), "").values.tolist(), ensure_ascii=False)
    g = json.dumps(geo, ensure_ascii=False) if geo else "null"
    return (MAPA_HTML.replace("__PTS__", pts.replace("</", "<\\/")).replace("__GEO__", g.replace("</", "<\\/"))
            .replace("__MODO__", modo))


def fig_tempo(serie, ano):
    f = make_subplots(specs=[[{"secondary_y": True}]])
    cor = [PAL[3] if a == ano else PAL[0] for a in serie.ano]
    pat = ["/" if a == date.today().year else "" for a in serie.ano]
    f.add_bar(x=serie.ano, y=serie.ac, name="Acidentes", marker=dict(color=cor, pattern=dict(shape=pat), line=dict(width=0)),
              hovertemplate="<b>%{x}</b><br>%{y:,} acidentes<extra></extra>")
    f.add_scatter(x=serie.ano, y=serie.mo, name="Mortes", mode="lines+markers", line=dict(color=PAL[4], width=3),
                  marker=dict(size=[12 if a == ano else 6 for a in serie.ano]),
                  hovertemplate="<b>%{x}</b><br>%{y:,} mortes<extra></extra>", secondary_y=True)
    f.update_xaxes(type="category")
    f.update_yaxes(title_text="Acidentes", secondary_y=False)
    f.update_yaxes(title_text="Mortes", secondary_y=True, showgrid=False)
    return lay(f, 330, bargap=.25)


def fig_rank(m, col, rot, cidade):
    d = m.sort_values(col, ascending=False).head(st.session_state.get("topn", 12)).copy()
    d["n"] = d.municipio.map(nome)
    cor = [PAL[4] if x == cidade else PAL[2] if i < 3 else PAL[1] for i, x in enumerate(d.municipio)]
    f = go.Figure(go.Bar(x=d[col], y=d.n, orientation="h", marker_color=cor, text=d[col].map(nf), textposition="outside",
                         customdata=d[["ac", "mo", "fe"]], cliponaxis=False,
                         hovertemplate="<b>%{y}</b><br>%{customdata[0]} acidentes<br>%{customdata[1]} mortes<br>%{customdata[2]} feridos<extra></extra>"))
    f.update_yaxes(autorange="reversed", showgrid=False)
    f.update_xaxes(title=rot.capitalize())
    return lay(f, 70 + 32 * len(d), margin=dict(l=8, r=40, t=10, b=8))


def fig_corrida(df):
    f = px.bar(df, x="mo", y="mun", animation_frame="ano", orientation="h", range_x=[0, max(1, df.mo.max() * 1.1)],
               color="mo", color_continuous_scale=PAL, category_orders={"mun": df.drop_duplicates("mun").mun.tolist()},
               labels={"mo": "Mortes", "mun": ""})
    f.update_yaxes(autorange="reversed", showgrid=False)
    f.update_layout(coloraxis_showscale=False)
    f.layout.updatemenus[0].buttons[0].label = "▶ Animar"
    f.layout.updatemenus[0].buttons[1].label = "⏸ Pausar"
    return lay(f, 480, margin=dict(l=8, r=8, t=10, b=70))


def fig_km(full, col, rot, sel):
    top = set(full[full[col] > 0].nlargest(5, col).trecho)
    cor = [PAL[4] if t == sel else PAL[3] if t in top else PAL[0] for t in full.trecho]
    f = go.Figure(go.Bar(x=full.trecho, y=full[col], marker_color=cor, customdata=full[["ac", "mo"]],
                         hovertemplate="<b>km %{x} a %{x}+10</b><br>%{customdata[0]} acidentes<br>%{customdata[1]} mortes<extra></extra>"))
    f.update_xaxes(title="km da rodovia", dtick=50)
    f.update_yaxes(title=rot.capitalize())
    return lay(f, 320, bargap=.1)


def fig_heat(dh, col, rot):
    z = dh.pivot(index="d", columns="h", values=col).reindex(index=range(7), columns=range(24)).fillna(0)
    f = go.Figure(go.Heatmap(z=z.values, x=[f"{h}h" for h in range(24)], y=DIAS, xgap=2, ygap=2, colorscale=PAL,
                             colorbar=dict(title=rot.capitalize(), thickness=10),
                             hovertemplate="<b>%{y} às %{x}</b><br>%{z} " + rot + "<extra></extra>"))
    f.update_yaxes(autorange="reversed", showgrid=False)
    f.update_xaxes(showgrid=False)
    return lay(f, 330)


def fig_barh(df, titulo, total):
    f = go.Figure(go.Bar(x=df.n, y=df.c, orientation="h", marker_color=PAL[3],
                         text=[f"{nf(v / total * 100, 1)}%" for v in df.n], textposition="outside", cliponaxis=False,
                         hovertemplate="<b>%{y}</b><br>%{x:,} acidentes<extra></extra>"))
    f.update_yaxes(autorange="reversed", showgrid=False, automargin=True)
    return lay(f, 60 + 38 * len(df), margin=dict(l=8, r=50, t=10, b=8), title=dict(text=titulo, x=0))


# ------------------------------------------------------------------ filtros
st.markdown(CSS, unsafe_allow_html=True)
# a página é em português: impede o tradutor do navegador de "traduzir" (Calor -> Calorias)
st.components.v1.html("""<script>const d=window.parent.document;d.documentElement.lang="pt-BR";
d.documentElement.setAttribute("translate","no");d.documentElement.classList.add("notranslate");
if(!d.querySelector('meta[name=google]')){const m=d.createElement("meta");m.name="google";m.content="notranslate";d.head.appendChild(m);}</script>""", height=0)
ufs = q(f"select distinct uf from {T} where uf is not null order by 1").uf.str.strip().tolist()
if not ufs:
    st.error("A tabela prf.acidentes está vazia. Rode `python etl_prf.py` primeiro.")
    st.stop()

f1, f2, f3 = st.columns([1.1, 2.3, 1.2])
uf = f1.selectbox("Estado", ufs, index=ufs.index("CE") if "CE" in ufs else 0, key="uf")
serie = q(f"""select ano, count(*)::int ac, coalesce(sum(mortos),0)::int mo
              from {T} where uf=:uf group by ano order by ano""", uf=uf)
anos = serie.ano.tolist()
if st.session_state.get("ano") not in anos:
    st.session_state["ano"] = anos[-1]
ano = f2.select_slider("Ano em destaque (ou clique numa barra do gráfico de 20 anos)", options=anos, key="ano") if len(anos) > 1 else anos[0]
med = f3.segmented_control("Medida", ["Mortes", "Acidentes"], default="Mortes", key="med") or "Mortes"
col, rot = ("mo", "mortes") if med == "Mortes" else ("ac", "acidentes")
uf_txt = UF_TXT.get(uf, f"em {uf}")

# ------------------------------------------------------------------ dados do ano
tot = q(f"""select count(*)::int ac, coalesce(sum(mortos),0)::int mo, min(data_inversa) d0, max(data_inversa) d1
            from {T} where uf=:uf and ano=:ano""", uf=uf, ano=ano).iloc[0]
m = q(f"""select municipio, count(*)::int ac, coalesce(sum(mortos),0)::int mo, coalesce(sum(feridos),0)::int fe
          from {T} where uf=:uf and ano=:ano and municipio is not null group by 1
          order by mo desc, ac desc""", uf=uf, ano=ano)
dias = ((tot.d1 - tot.d0).days + 1) if pd.notna(tot.d0) else 365
entre = nf(dias / tot.mo, 1) if tot.mo else "—"
ant = serie[serie.ano == ano - 1]
badge = ""
if not ant.empty and ant.mo.iloc[0]:
    v = (tot.mo / ant.mo.iloc[0] - 1) * 100
    badge = f'<span class="badge {"up" if v > 0 else "down"}">{v:+.0f}% vs {ano - 1}</span>'.replace(".", ",")
parcial = " · ano em andamento" if ano == date.today().year else ""

# ------------------------------------------------------------------ hero
show('''<nav class="nav"><a href="#tempo" target="_self">20 anos</a><a href="#parte1" target="_self">1 · Onde</a>
<a href="#parte2" target="_self">2 · Trechos</a><a href="#parte3" target="_self">3 · Quando</a>
<a href="#parte4" target="_self">4 · Por quê</a><a href="#tabela" target="_self">Tabela</a></nav>''')
hc1, hc2 = st.columns([1, 1.15], gap="large")
with hc1:
    show(f'''<div style="padding-top:clamp(24px,4vw,56px)"><div class="eb">Rodovias federais {esc(uf_txt)} · {ano}{parcial}</div>
<h1>Onde a estrada é mais perigosa {esc(uf_txt)}</h1>
<p class="lede">Explore o mapa: passe o mouse em um ponto, dê zoom e alterne entre pontos e calor. Os pontos escuros tiveram morte.</p>
<div class="cont"><b>{int((m.mo > 0).sum())}</b><span>de {len(m)} municípios tiveram mortes em rodovia federal</span></div>
<div class="kpis"><div><b>{nf(tot.ac)}</b><span>acidentes</span></div><div><b>{nf(tot.mo)}</b><span>mortes {badge}</span></div>
<div><b>{entre}</b><span>dias entre uma morte e outra, em média</span></div></div></div>''')
with hc2:
    mc1, mc2 = st.columns(2)
    modo = mc1.segmented_control("Mapa", ["Pontos", "Calor"], default="Pontos", key="mapmodo",
                                 format_func=lambda o: "Mapa de calor" if o == "Calor" else o) or "Pontos"
    so_morte = mc2.toggle("Só acidentes com morte", key="somorte")
    pts = q(f"""select latitude, longitude, mortos, municipio, data_inversa::text data, causa_acidente causa,
                'BR-' || lpad(br::text,3,'0') || ' km ' || coalesce(km::text,'?') via
                from {T} where uf=:uf and ano=:ano and latitude is not null {"and mortos>0" if so_morte else ""}
                order by random() limit 8000""", uf=uf, ano=ano)
    tot_pts = len(pts)
    pts = limpa_coords(pts)
    if pts.empty:
        st.info("Sem coordenadas para este filtro.")
    else:
        pts["tipo"] = pts.mortos.gt(0).map({True: "Com morte", False: "Sem morte"})
        pts["peso"] = 1 + 4 * pts.mortos.fillna(0)
        pts["municipio"] = pts.municipio.map(nome)
        st.components.v1.html(mapa_html(pts, malha_uf(uf), modo), height=700)
        fora = tot_pts - len(pts)
        st.caption(f"{nf(len(pts))} acidentes com coordenadas (amostra de até 8 mil)"
                   + (f" · {nf(fora)} pontos com coordenada fora do estado foram retirados." if fora else "."))

# ------------------------------------------------------------------ 20 anos
pico = serie.loc[serie.mo.idxmax()]
show(f'''<section class="sec" id="tempo"><div class="eb">A escala · série histórica</div>
<h2>{nf(serie.mo.sum())} mortes desde {serie.ano.min()}</h2>
<p class="lede">O ano mais letal foi {int(pico.ano)}, com {nf(pico.mo)} mortes. <b>Clique numa barra</b> para trocar o ano de toda a página.</p></section>''')
plot(fig_tempo(serie, ano), key="g_tempo", on_click=pick_ano)

# ------------------------------------------------------------------ parte 1
lider = nome(m.municipio.iloc[0]) if len(m) else "—"
show(f'''<section class="sec" id="parte1"><div class="eb">Parte 1 · Onde o risco é maior</div>
<h2>{esc(lider)} lidera as mortes em {ano}</h2>
<p class="lede">Clique em uma barra para abrir a ficha do município, ou veja a corrida dos 10 maiores ao longo dos anos.</p></section>''')
if m.empty:
    st.info("Sem municípios para este filtro.")
else:
    cidades = m.municipio.tolist()
    st.session_state["_cands"] = m[m.mo > 0].municipio.tolist()
    if st.session_state.get("cidade") not in cidades:
        st.session_state["cidade"] = cidades[0]
    t1, t2 = st.tabs(["Ranking do ano", "Corrida de barras"])
    with t1:
        st.slider("Quantos municípios mostrar", 5, 25, 12, key="topn")
        plot(fig_rank(m, col, rot, st.session_state["cidade"]), key="g_rank", on_click=pick_cidade)
    with t2:
        cor_df = q(f"""select ano, municipio mun, coalesce(sum(mortos),0)::int mo from {T}
                       where uf=:uf and municipio is not null group by 1,2""", uf=uf)
        top10 = cor_df.groupby("mun").mo.sum().nlargest(10).index
        grade = pd.MultiIndex.from_product([anos, top10], names=["ano", "mun"]).to_frame(index=False)
        cor_df = grade.merge(cor_df, how="left", on=["ano", "mun"]).fillna({"mo": 0})
        cor_df["mun"] = cor_df.mun.map(nome)
        cor_df["ord"] = cor_df.groupby("mun").mo.transform("sum")
        plot(fig_corrida(cor_df.sort_values(["ano", "ord"], ascending=[True, False])), key="g_corrida")

    k1, k2, k3 = st.columns([2, 1, 2])
    cidade = k1.selectbox("Município em foco", cidades, format_func=nome, key="cidade")
    k2.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
    k2.button("🎲 Surpreenda-me", on_click=sorteia)
    st.session_state["comp"] = [c for c in st.session_state.get("comp", []) if c in cidades and c != cidade]
    comp = k3.multiselect("Comparar com (até 3)", [c for c in cidades if c != cidade], max_selections=3,
                          format_func=nome, key="comp")
    sel = [cidade] + comp
    hist = q(f"""select municipio, ano, count(*)::int ac, coalesce(sum(mortos),0)::int mo, coalesce(sum(feridos),0)::int fe
                 from {T} where uf=:uf and municipio = any(:ms) group by 1,2 order by 2""", uf=uf, ms=sel)
    h0 = hist[hist.municipio == cidade]
    r = m[m.municipio == cidade].iloc[0]
    rbr = q(f"select distinct br from {T} where uf=:uf and municipio=:m and br is not null order by 1", uf=uf, m=cidade)
    pos = int(m.index[m.municipio == cidade][0]) + 1
    show(f'''<h3>{esc(nome(cidade))}</h3>
<p class="lede">{pos}º em mortes em {ano}, entre {len(m)} municípios. Rodovias: {", ".join(f"BR-{int(b):03d}" for b in rbr.br) or "—"}.</p>
<div class="ficha"><div><b>{nf(r.ac)}</b>acidentes em {ano}</div><div><b>{nf(r.mo)}</b>mortes em {ano}</div>
<div><b>{nf(r.fe)}</b>feridos em {ano}</div><div><b>{nf(h0.ac.sum())}</b>acidentes na série toda</div></div>''')
    if comp:
        hist["n"] = hist.municipio.map(nome)
        f = px.line(hist, x="ano", y="mo", color="n", markers=True, labels={"mo": "Mortes", "ano": "", "n": ""},
                    color_discrete_sequence=[PAL[4], PAL[2], PAL[1], "#6a6158"])
        f.update_traces(line=dict(width=3))
        f.update_xaxes(type="category")
        plot(lay(f, 320))
    else:
        f = make_subplots(specs=[[{"secondary_y": True}]])
        f.add_bar(x=h0.ano, y=h0.mo, name="Mortes", marker_color=[PAL[4] if a == ano else PAL[2] for a in h0.ano],
                  hovertemplate="<b>%{x}</b><br>%{y} mortes<extra></extra>")
        f.add_scatter(x=h0.ano, y=h0.ac, name="Acidentes", mode="lines+markers", line=dict(color=PAL[1], width=2),
                      hovertemplate="<b>%{x}</b><br>%{y} acidentes<extra></extra>", secondary_y=True)
        f.update_xaxes(type="category")
        f.update_yaxes(showgrid=False, secondary_y=True)
        plot(lay(f, 300, bargap=.25))

# ------------------------------------------------------------------ parte 2
brs = q(f"select br, count(*)::int n from {T} where uf=:uf and br is not null group by br order by n desc limit 8", uf=uf)
show(f'''<section class="sec" id="parte2"><div class="eb">Parte 2 · Os quilômetros mais perigosos</div>
<h2>Os trechos de 10 km com mais {rot}</h2>
<p class="lede">Cada barra é um trecho de 10 km. <b>Clique numa barra</b> para ver o que acontece ali.</p></section>''')
if brs.empty:
    st.info("Sem dados de rodovia para este estado.")
else:
    p1, p2 = st.columns([2, 1.2])
    rotulos = [f"BR-{int(b):03d}" for b in brs.br]
    if st.session_state.get("brsel") not in rotulos:
        st.session_state.pop("brsel", None)
    br = int((p1.segmented_control("Rodovia", rotulos, default=rotulos[0], key="brsel") or rotulos[0])[3:])
    periodo = p2.segmented_control("Período", ["Todos os anos", "Só o ano selecionado"], default="Todos os anos", key="per") or "Todos os anos"
    so_ano = periodo != "Todos os anos"
    pr = dict(uf=uf, br=br, **({"ano": ano} if so_ano else {}))
    fa = "and ano=:ano" if so_ano else ""
    kdf = q(f"""select (floor(km/10)*10)::int trecho, count(*)::int ac, coalesce(sum(mortos),0)::int mo
                from {T} where uf=:uf and br=:br and km is not null {fa} group by 1 order by 1""", **pr)
    if kdf.empty:
        st.info("Sem quilometragem registrada para esta seleção.")
    else:
        full = pd.DataFrame({"trecho": range(0, int(kdf.trecho.max()) + 10, 10)}).merge(kdf, how="left", on="trecho").fillna(0)
        if st.session_state.get("trecho") not in set(full.trecho):
            st.session_state["trecho"] = int(full.nlargest(1, col).trecho.iloc[0])
        sel_t = st.session_state["trecho"]
        plot(fig_km(full, col, rot, sel_t), key="g_km", on_click=pick_trecho)
        det = q(f"""select data_inversa::text data, municipio, coalesce(causa_acidente,'—') causa,
                    coalesce(tipo_acidente,'—') tipo, mortos, feridos
                    from {T} where uf=:uf and br=:br and km >= :k0 and km < :k1 {fa}
                    order by mortos desc nulls last, data_inversa desc limit 200""", k0=sel_t, k1=sel_t + 10, **pr)
        show(f'<h3>BR-{br:03d}, km {sel_t} a {sel_t + 10}</h3>')
        if det.empty:
            st.caption("Nenhum acidente neste trecho.")
        else:
            show(f'<p class="lede">{nf(len(det))} acidentes · {nf(det.mortos.sum())} mortes · causa mais comum: <b>{esc(det.causa.mode().iloc[0])}</b></p>')
            det["municipio"] = det.municipio.map(nome)
            st.dataframe(det.rename(columns=str.capitalize), hide_index=True, width="stretch", height=260)

# ------------------------------------------------------------------ parte 3
dh = q(f"""select extract(dow from data_inversa)::int d, extract(hour from horario)::int h,
           count(*)::int ac, coalesce(sum(mortos),0)::int mo
           from {T} where uf=:uf and ano=:ano and horario is not null and data_inversa is not null group by 1,2""", uf=uf, ano=ano)
show('<section class="sec" id="parte3"><div class="eb">Parte 3 · Quando acontece</div>'
     f'<h2>Mapa de calor da semana em {ano}</h2><p class="lede">Cada célula é um dia da semana em uma hora do dia. Passe o mouse para ver o valor.</p></section>')
if dh.empty:
    st.info("Sem horários registrados.")
else:
    plot(fig_heat(dh, col, rot), key="g_heat")
    pd_, ph_ = dh.groupby("d")[col].sum(), dh.groupby("h")[col].sum()
    madr = ph_[ph_.index < 6].sum() / (ph_.sum() or 1) * 100
    show(f'''<div class="ins"><div><b>{DIAS[int(pd_.idxmax())]}</b>dia com mais {rot}</div>
<div><b>{int(ph_.idxmax())}h</b>hora com mais {rot}</div><div><b>{nf(madr, 0)}%</b>das {rot} ocorrem de madrugada (0h–5h)</div></div>''')

# ------------------------------------------------------------------ parte 4
show(f'<section class="sec" id="parte4"><div class="eb">Parte 4 · Por quê</div><h2>As causas por trás dos acidentes</h2></section>')
base = st.segmented_control("Base", ["Com morte", "Todos os acidentes"], default="Com morte", key="base") or "Com morte"
fm = "and mortos>0" if base == "Com morte" else ""
tn = q(f"select count(*)::int n from {T} where uf=:uf and ano=:ano {fm}", uf=uf, ano=ano).n.iloc[0] or 1
causas = q(f"""select causa_acidente c, count(*)::int n from {T} where uf=:uf and ano=:ano {fm} and causa_acidente is not null
               group by 1 order by 2 desc limit 8""", uf=uf, ano=ano)
tipos = q(f"""select tipo_acidente c, count(*)::int n from {T} where uf=:uf and ano=:ano {fm} and tipo_acidente is not null
              group by 1 order by 2 desc limit 8""", uf=uf, ano=ano)
blocos = q(f"""select causa_acidente causa, tipo_acidente tipo, count(*)::int n from {T}
               where uf=:uf and ano=:ano {fm} and causa_acidente is not null and tipo_acidente is not null
               group by 1,2 order by 3 desc limit 80""", uf=uf, ano=ano)
if causas.empty:
    st.info("Sem causas registradas para este filtro.")
else:
    show(f'<p class="lede">{nf(tn)} acidentes na base escolhida em {ano}. A causa nº 1 é <b>{esc(causas.c.iloc[0].lower())}</b>.</p>')
    ta, tb_, tc = st.tabs(["Causas", "Tipos de acidente", "Mapa de blocos"])
    with ta:
        plot(fig_barh(causas, "Principais causas (% da base)", tn))
    with tb_:
        plot(fig_barh(tipos, "Tipos de acidente (% da base)", tn))
    with tc:
        f = px.treemap(blocos, path=[px.Constant("Todas as causas"), "causa", "tipo"], values="n",
                       color="n", color_continuous_scale=PAL)
        f.update_traces(hovertemplate="<b>%{label}</b><br>%{value} acidentes<extra></extra>")
        f.update_layout(coloraxis_showscale=False)
        plot(lay(f, 460, margin=dict(l=0, r=0, t=10, b=0)))

# ------------------------------------------------------------------ tabela
show(f'<section class="sec" id="tabela"><div class="eb">Tabela completa</div><h2>Os {len(m)} municípios em {ano}</h2></section>')
busca = st.text_input("Buscar município", placeholder="Digite o nome da cidade", key="busca")
tb = m[m.municipio.str.contains(busca.strip(), case=False, regex=False)] if busca.strip() else m
vis = tb.assign(municipio=tb.municipio.map(nome)).rename(
    columns={"municipio": "Município", "ac": "Acidentes", "mo": "Mortes", "fe": "Feridos"})
st.dataframe(vis, hide_index=True, width="stretch", height=420, column_config={
    "Mortes": st.column_config.ProgressColumn("Mortes", format="%d", min_value=0, max_value=int(max(m.mo.max(), 1))),
    "Acidentes": st.column_config.ProgressColumn("Acidentes", format="%d", min_value=0, max_value=int(max(m.ac.max(), 1)))})
st.download_button("⬇ Baixar CSV", vis.to_csv(index=False, sep=";").encode("utf-8-sig"),
                   file_name=f"prf_{uf}_{ano}.csv", mime="text/csv")
show(f'<p class="src" style="margin-top:24px">Fonte: PRF · Dados Abertos (acidentes agrupados por ocorrência), {serie.ano.min()} a {serie.ano.max()}. Só rodovias federais.</p>')