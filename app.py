"""Onde a estrada é mais perigosa · PRF · Streamlit + Supabase (HTML + CSS)"""
import html as _h
import math
import os
from datetime import date

import pandas as pd
import streamlit as st
from sqlalchemy import create_engine, text

st.set_page_config(page_title="Onde a estrada é mais perigosa", page_icon="🛣️",
                   layout="wide", initial_sidebar_state="collapsed")

T = "prf.acidentes"
UF_TXT = {  # preposição + nome
    "AC": "no Acre", "AL": "em Alagoas", "AP": "no Amapá", "AM": "no Amazonas", "BA": "na Bahia",
    "CE": "no Ceará", "DF": "no Distrito Federal", "ES": "no Espírito Santo", "GO": "em Goiás",
    "MA": "no Maranhão", "MT": "em Mato Grosso", "MS": "em Mato Grosso do Sul",
    "MG": "em Minas Gerais", "PA": "no Pará", "PB": "na Paraíba", "PR": "no Paraná",
    "PE": "em Pernambuco", "PI": "no Piauí", "RJ": "no Rio de Janeiro",
    "RN": "no Rio Grande do Norte", "RS": "no Rio Grande do Sul", "RO": "em Rondônia",
    "RR": "em Roraima", "SC": "em Santa Catarina", "SP": "em São Paulo", "SE": "em Sergipe",
    "TO": "no Tocantins"}
DIAS = [("dom", "Domingo"), ("seg", "Segunda"), ("ter", "Terça"), ("qua", "Quarta"),
        ("qui", "Quinta"), ("sex", "Sexta"), ("sáb", "Sábado")]

# ------------------------------------------------------------------ CSS
CSS = """<style>
@import url('https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,500;9..144,700;9..144,800&family=Inter:wght@400;500;600;700&display=swap');
:root{--bg:#f3f0ea;--card:#fbf9f5;--ink:#1e1a16;--soft:#6a6158;--line:#ddd5c8;--c0:#e9e3d8;--c1:#f3d9a4;--c2:#e8a33d;--c3:#d0612c;--c4:#a8281d;--c5:#5e1510}
header[data-testid=stHeader],footer,#MainMenu,[data-testid=stToolbar],[data-testid=stHeaderActionElements]{display:none!important}
.stApp{background:var(--bg);color:var(--ink);font-family:Inter,system-ui,sans-serif;font-size:17px}
.block-container{max-width:1240px;padding:16px clamp(16px,4vw,40px) 64px!important}
.stMarkdown h1,.stMarkdown h2,.stMarkdown h3{font-family:Fraunces,Georgia,serif;font-weight:700;line-height:1.06;letter-spacing:-.01em;margin:0 0 .45em;padding:0;color:var(--ink)}
.stMarkdown h1{font-size:clamp(44px,7vw,84px);font-weight:800}
.stMarkdown h2{font-size:clamp(30px,4.6vw,48px)}
.stMarkdown h3{font-size:24px}
.stMarkdown p{margin:0}
.eb{font-size:14px;font-weight:600;color:var(--c4);margin-bottom:12px}
.lede{font-size:clamp(17px,2vw,20px);color:var(--soft);line-height:1.5;margin:0 0 14px}
.src{font-size:13px;color:var(--soft)}
.sec{padding-top:clamp(40px,7vw,88px);margin-top:clamp(24px,4vw,48px);border-top:1px solid var(--line)}
.two{display:grid;grid-template-columns:minmax(0,.95fr) minmax(0,1.05fr);gap:clamp(24px,5vw,64px);align-items:center}
.cont{display:flex;align-items:baseline;gap:10px;margin:18px 0 0;font-size:15px;color:var(--soft)}
.cont b{font-family:Fraunces,serif;font-size:clamp(34px,5vw,52px);color:var(--c4);line-height:1}
.kpis{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:14px;margin-top:26px}
.kpis b{display:block;font-family:Fraunces,serif;font-size:clamp(28px,4vw,44px);line-height:1;font-weight:800}
.kpis span{font-size:14px;color:var(--soft)}
.cue{display:inline-block;margin-top:26px;font-size:14px;font-weight:600;color:var(--soft)!important;text-decoration:none;animation:cue 1.8s ease-in-out infinite}
@keyframes cue{50%{transform:translateY(5px)}}
.nav{display:flex;gap:2px;overflow-x:auto;margin:6px 0 0;scrollbar-width:none}
.nav a{flex:none;font-size:14px;font-weight:600;color:var(--soft)!important;text-decoration:none;padding:10px 12px;border-radius:999px;white-space:nowrap}
.nav a:hover{background:var(--ink);color:var(--bg)!important}
.map{width:100%;aspect-ratio:1/1.02;display:block}
.map .n{fill:var(--c2);opacity:.55}.map .f{fill:var(--c5);opacity:.92}
.lay{display:flex;gap:16px;flex-wrap:wrap;font-size:13px;color:var(--soft);margin-top:12px}
.lay i{display:inline-block;border-radius:50%;margin-right:6px;vertical-align:middle}
.let{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;margin-top:22px}
.let div{background:var(--card);border-radius:12px;padding:16px}
.let b{display:block;font-family:Fraunces,serif;font-size:clamp(30px,4.4vw,44px);line-height:1}
.let span{font-size:14px;color:var(--soft)}
.chart h3{font-size:18px;margin:0 0 8px}
.yrs{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:3px;align-items:end;height:150px}
.yrs>div{display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;font-size:11px;color:var(--soft)}
.yrs i{width:100%;border-radius:3px 3px 0 0;background:var(--c1);display:block}
.yrs.mo i{background:var(--c3)}
.yrs .sel i{outline:2px solid var(--ink);outline-offset:1px}
.yrs .parc i{background-image:repeating-linear-gradient(45deg,transparent 0 4px,rgba(255,255,255,.55) 4px 7px)}
.yx{display:flex;justify-content:space-between;font-size:12px;color:var(--soft);border-top:1px solid var(--ink);padding-top:5px;margin-bottom:24px}
.rank .r{display:grid;grid-template-columns:minmax(0,10em) minmax(0,1fr) 3.6em;gap:10px;align-items:center;margin:8px 0;font-size:15px}
.rank .t{height:14px;background:var(--c0);border-radius:3px;overflow:hidden}
.rank .t i{display:block;height:100%;background:var(--c4)}
.rank b{text-align:right}
.note{border-left:3px solid var(--c2);padding:4px 0 4px 14px;margin:22px 0;color:var(--soft);font-size:15px}
.lg{display:flex;flex-wrap:wrap;gap:6px 14px;font-size:13px;color:var(--soft);margin:6px 0 2px}
.lg i{width:14px;height:10px;border-radius:2px;display:inline-block;margin-right:6px}
.bars{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:2px;align-items:end;height:180px;margin-top:12px}
.bars>div{display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;min-width:0;font-size:11px;font-weight:600;color:var(--c4)}
.bars i{display:block;width:100%;background:var(--c1);border-radius:2px 2px 0 0}
.bars .top i{background:var(--c4)}
.bars>div:hover i{filter:brightness(.8)}
.bars.h{gap:3px;height:200px}
.ends{display:flex;justify-content:space-between;font-size:13px;color:var(--soft);border-top:1px solid var(--ink);padding-top:6px}
.tops{display:grid;grid-template-columns:repeat(5,minmax(0,1fr));gap:10px;margin-top:14px}
.tops div,.dd div{background:var(--card);border-radius:10px;padding:12px;font-size:14px;color:var(--soft)}
.tops b{display:block;font-family:Fraunces,serif;font-size:22px;color:var(--ink)}
.dd{display:grid;grid-template-columns:repeat(7,minmax(0,1fr));gap:10px;margin-top:20px}
.dd div{text-align:center}
.dd b{display:block;font-family:Fraunces,serif;font-size:26px;color:var(--ink)}
.dd .on{outline:2px solid var(--c4)}
.ficha{display:grid;grid-template-columns:minmax(0,1.1fr) minmax(0,.9fr);gap:clamp(20px,4vw,48px);margin-top:18px;background:var(--card);border-radius:16px;padding:clamp(18px,3vw,32px)}
.spark{display:grid;grid-auto-flow:column;grid-auto-columns:minmax(0,1fr);gap:3px;height:130px;align-items:end;margin:14px 0 6px}
.spark>div{display:flex;flex-direction:column;justify-content:flex-end;align-items:center;height:100%;font-size:11px;color:var(--soft)}
.spark i{width:100%;background:var(--c3);border-radius:3px 3px 0 0}
.g{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px;align-content:start}
.g b{display:block;font-family:Fraunces,serif;font-size:clamp(28px,4vw,40px);line-height:1}
.g span{font-size:14px;color:var(--soft)}
.scroll{overflow-x:auto;margin-top:12px}
table.tb{width:100%;border-collapse:collapse;font-size:15px}
.tb th{text-align:right;font-weight:600;color:var(--soft);border-bottom:1px solid var(--ink);padding:8px 10px;font-size:13px}
.tb td{text-align:right;padding:9px 10px;border-bottom:1px solid var(--line)}
.tb th:first-child,.tb td:first-child{text-align:left}
.tb tbody tr:hover{background:var(--card)}
div[data-baseweb=select]>div,.stTextInput input{border-radius:999px!important;border:1px solid var(--ink)!important;background:var(--card)!important;font-weight:600}
[data-testid^=stBaseButton-segmented_control]{border-radius:999px!important;font-weight:600;border:1px solid var(--line)!important;background:transparent!important;color:var(--ink)!important}
[data-testid=stBaseButton-segmented_controlActive]{background:var(--ink)!important;color:var(--bg)!important;border-color:var(--ink)!important}
label[data-testid=stWidgetLabel] p{font-size:13px;font-weight:600;color:var(--soft)}
@media(max-width:820px){.two,.ficha{grid-template-columns:minmax(0,1fr)}.tops{grid-template-columns:repeat(2,minmax(0,1fr))}.dd{grid-template-columns:repeat(4,minmax(0,1fr))}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>"""


# ------------------------------------------------------------------ helpers
esc = _h.escape


def H(s: str) -> str:  # remove linhas vazias/indentação: o Markdown quebraria o bloco HTML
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
    url = url.replace("postgresql://", "postgresql+psycopg2://", 1)  # força o driver psycopg2
    return create_engine(url, pool_size=3, pool_pre_ping=True)


@st.cache_data(ttl=3600, show_spinner=False)
def q(sql: str, **p) -> pd.DataFrame:
    with engine().connect() as c:
        return pd.read_sql(text(sql), c, params=p)


def barras(rows):
    mx = max([v for _, v, _ in rows] or [1]) or 1
    return "".join(f'<div class="r"><span>{esc(l)}</span><span class="t"><i style="width:{v / mx * 100:.1f}%"></i></span><b>{esc(t)}</b></div>'
                   for l, v, t in rows)


def anos_html(df, col, cls, ano):
    mx = df[col].max() or 1
    b = "".join(f'<div class="{"sel" if a == ano else ""} {"parc" if a == date.today().year else ""}">'
                f'<i style="height:{v / mx * 85:.1f}%"></i><span>{str(a)[2:]}</span></div>'
                for a, v in zip(df.ano, df[col]))
    return f'<div class="yrs {cls}">{b}</div><div class="yx"><span>{df.ano.min()}</span><span>{df.ano.max()}</span></div>'


def mapa_svg(df) -> str:
    if df.empty:
        return ""
    k = math.cos(math.radians(df.latitude.mean()))
    x, y = df.longitude * k, -df.latitude
    x0, x1, y0, y1 = x.quantile(.01), x.quantile(.99), y.quantile(.01), y.quantile(.99)
    keep = x.between(x0, x1) & y.between(y0, y1)
    s = 600 / (x1 - x0 or 1)
    w, h = 600, (y1 - y0) * s
    pts = pd.DataFrame({"x": (x[keep] - x0) * s, "y": (y[keep] - y0) * s, "f": df.mortos[keep] > 0}).sort_values("f")
    c = "".join(f'<circle cx="{a:.1f}" cy="{b:.1f}" r="{3.4 if f else 1.9}" class="{"f" if f else "n"}"/>'
                for a, b, f in zip(pts.x, pts.y, pts.f))
    return f'<svg class="map" viewBox="0 0 {w:.0f} {h:.0f}" role="img" aria-label="Um ponto para cada acidente">{c}</svg>'


def strip(df, col):
    full = pd.DataFrame({"trecho": range(0, int(df.trecho.max()) + 10, 10)}).merge(
        df.drop(columns="br"), how="left", on="trecho").fillna(0)
    top = full[full[col] > 0].nlargest(5, col)
    ids = set(top.trecho)
    mx = full[col].max() or 1
    bars = "".join(f'<div class="{"top" if t in ids else ""}">'
                   f'{"<span>" + str(int(v)) + "</span>" if t in ids else ""}'
                   f'<i style="height:{v / mx * 82:.1f}%"></i></div>' for t, v in zip(full.trecho, full[col]))
    return full, top, bars


# ------------------------------------------------------------------ filtros
st.markdown(CSS, unsafe_allow_html=True)
ufs = q(f"select distinct uf from {T} where uf is not null order by 1").uf.str.strip().tolist()
if not ufs:
    st.error("A tabela prf.acidentes está vazia. Rode `python etl_prf.py` primeiro.")
    st.stop()

f1, f2, f3 = st.columns([1.2, 1, 1.4])
uf = f1.selectbox("Estado", ufs, index=ufs.index("CE") if "CE" in ufs else 0)
serie = q(f"""select ano, count(*)::int ac, coalesce(sum(mortos),0)::int mo
              from {T} where uf=:uf group by ano order by ano""", uf=uf)
ano = f2.selectbox("Ano em destaque", serie.ano.tolist()[::-1])
med = f3.segmented_control("Medida", ["Mortes", "Acidentes"], default="Mortes") or "Mortes"
col, rot = ("mo", "mortes") if med == "Mortes" else ("ac", "acidentes")
uf_txt = UF_TXT.get(uf, f"em {uf}")
uf_nome = uf_txt.split(" ", 1)[1]

# ------------------------------------------------------------------ dados do ano
tot = q(f"""select count(*)::int ac, coalesce(sum(mortos),0)::int mo, min(data_inversa) d0, max(data_inversa) d1
            from {T} where uf=:uf and ano=:ano""", uf=uf, ano=ano).iloc[0]
m = q(f"""select municipio, count(*)::int ac, coalesce(sum(mortos),0)::int mo, coalesce(sum(feridos),0)::int fe
          from {T} where uf=:uf and ano=:ano and municipio is not null group by 1
          order by mo desc, ac desc""", uf=uf, ano=ano)
pts = q(f"""select latitude, longitude, mortos from {T}
            where uf=:uf and ano=:ano and latitude is not null order by random() limit 6000""", uf=uf, ano=ano)
dias = ((tot.d1 - tot.d0).days + 1) if pd.notna(tot.d0) else 365
entre = nf(dias / tot.mo, 1) if tot.mo else "—"
parcial = " · ano em andamento" if ano == date.today().year else ""

show(f'''<nav class="nav"><a href="#tempo" target="_self">20 anos</a><a href="#parte1" target="_self">1 · Onde</a>
<a href="#parte2" target="_self">2 · Trechos</a><a href="#parte3" target="_self">3 · Quando</a>
<a href="#parte4" target="_self">4 · Por quê</a><a href="#cidade" target="_self">Sua cidade</a>
<a href="#tabela" target="_self">Tabela</a></nav>
<header class="two" style="padding:clamp(32px,5vw,64px) 0"><div>
<div class="eb">Rodovias federais {esc(uf_txt)} · {ano}{parcial}</div>
<h1>Onde a estrada é mais perigosa {esc(uf_txt)}</h1>
<p class="lede">Cada ponto é um acidente nas BRs. Os escuros tiveram morte.</p>
<div class="cont"><b>{(m.mo > 0).sum()}</b><span>de {len(m)} municípios tiveram mortes em rodovia federal</span></div>
<div class="kpis"><div><b>{nf(tot.ac)}</b><span>acidentes</span></div><div><b>{nf(tot.mo)}</b><span>mortes</span></div>
<div><b>{entre}</b><span>dias entre uma morte e outra, em média</span></div></div>
<a class="cue" href="#tempo" target="_self">↓ Role para ver</a></div>
<div>{mapa_svg(pts)}<div class="lay"><span><i style="width:8px;height:8px;background:var(--c2)"></i>Acidente</span>
<span><i style="width:10px;height:10px;background:var(--c5)"></i>Acidente com morte</span></div>
<p class="src">{nf(len(pts))} acidentes com coordenadas (amostra de até 6 mil).</p></div></header>''')

# ------------------------------------------------------------------ 20 anos
pico = serie.loc[serie.mo.idxmax()]
ant = serie[serie.ano == ano - 1]
var = ""
if not ant.empty and ant.mo.iloc[0]:
    var = f"{(tot.mo / ant.mo.iloc[0] - 1) * 100:+.0f}%".replace(".", ",")
show(f'''<section class="sec" id="tempo"><div class="two" style="align-items:start"><div>
<div class="eb">A escala · série histórica</div><h2>{nf(serie.mo.sum())} mortes desde {serie.ano.min()}</h2>
<p class="lede">O ano mais letal foi {int(pico.ano)}, com {nf(pico.mo)} mortes em {nf(pico.ac)} acidentes.</p>
<div class="let"><div><b>{nf(tot.mo)}</b><span>mortes em {ano}</span></div>
<div><b>{var or "—"}</b><span>mortes vs. {ano - 1}</span></div></div></div>
<div class="chart"><h3>Acidentes por ano</h3>{anos_html(serie, "ac", "", ano)}
<h3>Mortes por ano</h3>{anos_html(serie, "mo", "mo", ano)}
<p class="src">Contorno: ano em destaque. Listrado: ano em andamento.</p></div></div></section>''')

# ------------------------------------------------------------------ parte 1
top = m.head(10)
lider = nome(m.municipio.iloc[0]) if len(m) else "—"
show(f'''<section class="sec" id="parte1"><div class="eb">Parte 1 · Onde o risco é maior</div>
<h2>{esc(lider)} lidera as mortes em {ano}</h2>
<p class="lede">Os 10 municípios com mais mortes em rodovias federais {esc(uf_txt)}.</p>
<div class="rank">{barras([(nome(r.municipio), r.mo, nf(r.mo)) for r in top.itertuples()])}</div>
<p class="note">Os dados da PRF cobrem só rodovias federais. Acidentes em rodovias estaduais e vias municipais não entram.</p></section>''')

# ------------------------------------------------------------------ parte 2
brs = q(f"select br, count(*)::int n from {T} where uf=:uf and br is not null group by br order by n desc limit 8", uf=uf)
show('<section class="sec" id="parte2"><div class="eb">Parte 2 · Os quilômetros mais perigosos</div>'
     '<h2>Os trechos de 10 km com mais ' + rot + '</h2>'
     '<p class="lede">Cada barra é um trecho de 10 km, do km 0 até o fim da rodovia, somando todos os anos.</p></section>')
if brs.empty:
    st.info("Sem dados de rodovia para este estado.")
else:
    rotulos = [f"BR-{int(b):03d}" for b in brs.br]
    sel = st.segmented_control("Rodovia", rotulos, default=rotulos[0]) or rotulos[0]
    br = int(sel[3:])
    kdf = q(f"""select br, (floor(km/10)*10)::int trecho, count(*)::int ac, coalesce(sum(mortos),0)::int mo
                from {T} where uf=:uf and br=:br and km is not null group by 1,2 order by 2""", uf=uf, br=br)
    if kdf.empty:
        st.info("Sem quilometragem registrada para esta rodovia.")
    else:
        full, topk, bars = strip(kdf, col)
        cards = "".join(f'<div><b>km {int(t)}–{int(t) + 10}</b>{int(v)} {rot}</div>' for t, v in zip(topk.trecho, topk[col]))
        show(f'''<div class="lg"><span><i style="background:var(--c4)"></i>5 trechos mais perigosos</span>
<span><i style="background:var(--c1)"></i>demais</span></div>
<div class="bars">{bars}</div><div class="ends"><span>km 0</span><span>km {int(full.trecho.max())}</span></div>
<div class="tops">{cards}</div>''')

# ------------------------------------------------------------------ parte 3
hh = q(f"""select extract(hour from horario)::int h, count(*)::int ac, coalesce(sum(mortos),0)::int mo
           from {T} where uf=:uf and ano=:ano and horario is not null group by 1""", uf=uf, ano=ano)
hh = hh.set_index("h").reindex(range(24), fill_value=0)
dd = q(f"""select lower(dia_semana) d, count(*)::int ac, coalesce(sum(mortos),0)::int mo
           from {T} where uf=:uf and ano=:ano and dia_semana is not null group by 1""", uf=uf, ano=ano)
dd["k"] = dd.d.str[:3].replace({"sab": "sáb"})
dd = dd.groupby("k")[["ac", "mo"]].sum().reindex([k for k, _ in DIAS], fill_value=0)
hmx, hpk = (hh[col].max() or 1), hh[col].idxmax()
dpk = dd[col].idxmax()
hbars = "".join(f'<div class="{"top" if h == hpk else ""}"><i style="height:{v / hmx * 88:.1f}%"></i></div>' for h, v in hh[col].items())
dcards = "".join(f'<div class="{"on" if k == dpk else ""}"><b>{nf(dd.loc[k, col])}</b>{n}</div>' for k, n in DIAS)
show(f'''<section class="sec" id="parte3"><div class="eb">Parte 3 · Quando acontece</div>
<h2>O pior horário é às {hpk}h</h2>
<p class="lede">{rot.capitalize()} por hora do dia em {ano}. O dia mais crítico é {dict(DIAS)[dpk].lower()}.</p>
<div class="bars h">{hbars}</div><div class="ends"><span>0h</span><span>6h</span><span>12h</span><span>18h</span><span>23h</span></div>
<div class="dd">{dcards}</div></section>''')

# ------------------------------------------------------------------ parte 4
fat = q(f"select count(*)::int n from {T} where uf=:uf and ano=:ano and mortos>0", uf=uf, ano=ano).n.iloc[0] or 1
causas = q(f"""select causa_acidente c, count(*)::int n from {T}
               where uf=:uf and ano=:ano and mortos>0 and causa_acidente is not null group by 1 order by 2 desc limit 8""", uf=uf, ano=ano)
tipos = q(f"""select tipo_acidente c, count(*)::int n from {T}
              where uf=:uf and ano=:ano and mortos>0 and tipo_acidente is not null group by 1 order by 2 desc limit 8""", uf=uf, ano=ano)
h4 = f"Causa nº 1: {causas.c.iloc[0].lower()}" if len(causas) else "Causas dos acidentes com morte"
show(f'''<section class="sec" id="parte4"><div class="eb">Parte 4 · Por quê</div><h2>{esc(h4)}</h2>
<p class="lede">{nf(fat)} acidentes com morte em {ano}. As categorias de causa mudaram ao longo dos anos na PRF.</p>
<div class="two" style="align-items:start"><div class="rank"><h3>Causas</h3>
{barras([(r.c, r.n, nf(r.n / fat * 100, 1) + "%") for r in causas.itertuples()])}</div>
<div class="rank"><h3>Tipos de acidente</h3>{barras([(r.c, r.n, nf(r.n)) for r in tipos.itertuples()])}</div></div></section>''')

# ------------------------------------------------------------------ sua cidade
show('<section class="sec" id="cidade"><div class="eb">Sua cidade</div><h2>Como está o seu município</h2></section>')
if m.empty:
    st.info("Sem municípios para este filtro.")
else:
    cid = st.selectbox("Município", m.municipio.tolist(), format_func=nome)
    hist = q(f"""select ano, count(*)::int ac, coalesce(sum(mortos),0)::int mo from {T}
                 where uf=:uf and municipio=:m group by ano order by ano""", uf=uf, m=cid)
    rbr = q(f"select distinct br from {T} where uf=:uf and municipio=:m and br is not null order by 1", uf=uf, m=cid)
    pos = int(m.index[m.municipio == cid][0]) + 1
    r = m[m.municipio == cid].iloc[0]
    mx = max(hist.mo.max(), 1)
    spark = "".join(f'<div><span>{int(v) or ""}</span><i style="height:{v / mx * 70:.0f}%{";background:var(--c5)" if a == ano else ""}"></i>'
                    f'<span>{str(a)[2:]}</span></div>' for a, v in zip(hist.ano, hist.mo))
    show(f'''<div class="ficha"><div><h3>{esc(nome(cid))}</h3>
<p class="lede">{pos}º em mortes em {ano}, entre {len(m)} municípios. Rodovias: {", ".join(f"BR-{int(b):03d}" for b in rbr.br)}.</p>
<div class="spark">{spark}</div><div class="src">Mortes por ano · {nf(hist.mo.sum())} no total</div></div>
<div class="g"><div><b>{nf(r.ac)}</b><span>acidentes em {ano}</span></div><div><b>{nf(r.mo)}</b><span>mortes em {ano}</span></div>
<div><b>{nf(r.fe)}</b><span>feridos em {ano}</span></div><div><b>{nf(hist.ac.sum())}</b><span>acidentes na série toda</span></div></div></div>''')

# ------------------------------------------------------------------ tabela
show(f'<section class="sec" id="tabela"><div class="eb">Tabela completa</div><h2>Os {len(m)} municípios em {ano}</h2></section>')
busca = st.text_input("Buscar município", placeholder="Digite o nome da cidade")
tb = m[m.municipio.str.contains(busca.strip(), case=False, regex=False)] if busca.strip() else m
linhas = "".join(f"<tr><td>{esc(nome(r.municipio))}</td><td>{nf(r.ac)}</td><td>{nf(r.mo)}</td><td>{nf(r.fe)}</td></tr>"
                 for r in tb.head(400).itertuples())
show(f'''<div class="scroll"><table class="tb"><thead><tr><th>Município</th><th>Acidentes</th><th>Mortes</th><th>Feridos</th></tr></thead>
<tbody>{linhas}</tbody></table></div><p class="src" style="margin-top:10px">{len(tb)} municípios.</p>
<p class="src" style="margin-top:28px">Fonte: PRF · Dados Abertos (acidentes agrupados por ocorrência), {serie.ano.min()} a {serie.ano.max()}.</p>''')