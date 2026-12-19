#!/usr/bin/env python3
"""
ETL · PRF Dados Abertos  ->  Supabase (PostgreSQL)

1. Lê a página de dados abertos da PRF e descobre, para cada ano, o link do
   "Documento CSV de Acidentes AAAA (Agrupados por ocorrência)".
2. Baixa o arquivo (Google Drive), descompacta se for .zip e limpa os dados.
3. Grava em prf.acidentes (apaga o ano e reinsere, então é seguro reexecutar).

Uso:
    python etl_prf.py                       # todos os anos
    python etl_prf.py --anos 2025 2026      # só alguns anos
    python etl_prf.py --pular-existentes    # pula anos já carregados (exceto o ano atual)
    python etl_prf.py --de 2020 --ate 2025  # um período
    python etl_prf.py --listar              # só mostra os links encontrados

Requer a variável DATABASE_URL (veja .env.example).
"""
import argparse
import io
import os
import re
import sys
import tempfile
import time
import zipfile
from datetime import date
from pathlib import Path

import gdown
import pandas as pd
import psycopg2
import requests
from bs4 import BeautifulSoup
from psycopg2.extras import execute_values

try:
    from dotenv import load_dotenv
    load_dotenv()
except ImportError:
    pass

PAGINA = "https://www.gov.br/prf/pt-br/acesso-a-informacao/dados-abertos/dados-abertos-da-prf"
PADRAO = re.compile(r"Acidentes\s+(\d{4})\s+\(Agrupados por ocorr", re.I)

COLUNAS = [
    "id", "data_inversa", "dia_semana", "horario", "uf", "br", "km", "municipio",
    "causa_acidente", "tipo_acidente", "classificacao_acidente", "fase_dia",
    "sentido_via", "condicao_metereologica", "tipo_pista", "tracado_via", "uso_solo",
    "pessoas", "mortos", "feridos_leves", "feridos_graves", "ilesos", "ignorados",
    "feridos", "veiculos", "latitude", "longitude", "regional", "delegacia", "uop",
]
TEXTO = ["dia_semana", "uf", "municipio", "causa_acidente", "tipo_acidente",
         "classificacao_acidente", "fase_dia", "sentido_via", "condicao_metereologica",
         "tipo_pista", "tracado_via", "uso_solo", "regional", "delegacia", "uop"]
INTEIROS = ["br", "pessoas", "mortos", "feridos_leves", "feridos_graves",
            "ilesos", "ignorados", "feridos", "veiculos"]
# nomes alternativos que a PRF usou em anos diferentes
ALIAS = {"km_": "km", "condicao_meteorologica": "condicao_metereologica",
         "causa_principal_acidente": "causa_acidente"}


# ----------------------------------------------------------------- download
def listar_arquivos() -> dict[int, str]:
    """Retorna {ano: id_do_arquivo_no_google_drive} para 'Agrupados por ocorrência'."""
    r = requests.get(PAGINA, headers={"User-Agent": "Mozilla/5.0"}, timeout=60)
    r.raise_for_status()
    soup = BeautifulSoup(r.text, "html.parser")
    achados = {}
    for tr in soup.find_all("tr"):
        celulas = tr.find_all(["td", "th"])
        if len(celulas) < 2:
            continue
        m = PADRAO.search(celulas[0].get_text(" ", strip=True))
        a = tr.find("a", href=re.compile(r"drive\.google\.com/file/d/"))
        if m and a:  # o 1º link da linha é o do próprio ano
            achados[int(m.group(1))] = re.search(r"/file/d/([^/?]+)", a["href"]).group(1)
    return dict(sorted(achados.items()))


def baixar(ano: int, file_id: str, pasta: Path) -> Path:
    destino = pasta / f"acidentes_{ano}.bin"
    for tentativa in range(1, 4):
        try:
            if gdown.download(id=file_id, output=str(destino), quiet=False):
                return destino
        except Exception as e:  # cota do Drive, rede etc.
            print(f"   tentativa {tentativa} falhou: {e}")
        time.sleep(5 * tentativa)
    raise RuntimeError(f"Não consegui baixar {ano}. Baixe manualmente e use --arquivo.")


# ------------------------------------------------------------------ limpeza
def ler_csv(caminho: Path) -> pd.DataFrame:
    if zipfile.is_zipfile(caminho):
        with zipfile.ZipFile(caminho) as z:
            nome = next(n for n in z.namelist() if n.lower().endswith(".csv"))
            bruto = z.read(nome)
    else:
        bruto = Path(caminho).read_bytes()
    try:
        texto = bruto.decode("utf-8-sig")
    except UnicodeDecodeError:
        texto = bruto.decode("latin-1")
    return pd.read_csv(io.StringIO(texto), sep=";", dtype=str, keep_default_na=False)


def numero(s: pd.Series) -> pd.Series:
    return pd.to_numeric(s.str.strip().str.replace(",", ".", regex=False), errors="coerce")


def limpar(df: pd.DataFrame) -> pd.DataFrame:
    df.columns = [ALIAS.get(c.strip().lower(), c.strip().lower()) for c in df.columns]
    for c in COLUNAS + ["km"]:
        if c not in df.columns:
            df[c] = None
    out = pd.DataFrame(index=df.index)
    out["id"] = pd.to_numeric(df["id"], errors="coerce").astype("Int64")
    d = df["data_inversa"].str.strip()
    out["data_inversa"] = pd.to_datetime(d, format="%Y-%m-%d", errors="coerce").fillna(
        pd.to_datetime(d, format="%d/%m/%Y", errors="coerce")).dt.date
    out["horario"] = pd.to_datetime(df["horario"].str.strip(), format="%H:%M:%S",
                                    errors="coerce").dt.time
    for c in TEXTO:
        s = df[c].astype("string").str.strip().replace("", pd.NA)
        out[c] = s.str.upper() if c in ("uf", "municipio") else s
    out["uf"] = out["uf"].str[:2]
    for c in INTEIROS:
        out[c] = numero(df[c]).round().astype("Int64")
    out["km"] = numero(df["km"])
    lat, lon = numero(df["latitude"]), numero(df["longitude"])
    ok = lat.between(-34, 6) & lon.between(-75, -33)  # só coordenadas dentro do Brasil
    out["latitude"], out["longitude"] = lat.where(ok), lon.where(ok)
    out = out.dropna(subset=["id"]).drop_duplicates("id")
    return out[COLUNAS]


# --------------------------------------------------------------------- carga
def carregar(conn, ano: int, file_id: str, df: pd.DataFrame) -> int:
    colunas = [[None if pd.isna(v) else v for v in df[c].tolist()] for c in COLUNAS]
    linhas = [(ano, *r) for r in zip(*colunas)]
    sql = f"insert into prf.acidentes (ano, {', '.join(COLUNAS)}) values %s on conflict (ano, id) do nothing"
    with conn.cursor() as cur:
        cur.execute("delete from prf.acidentes where ano = %s", (ano,))
        execute_values(cur, sql, linhas, page_size=5000)
        cur.execute(
            """insert into prf.cargas (ano, arquivo_id, linhas) values (%s, %s, %s)
               on conflict (ano) do update
               set arquivo_id = excluded.arquivo_id, linhas = excluded.linhas, carregado_em = now()""",
            (ano, file_id, len(linhas)))
    conn.commit()
    return len(linhas)


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--anos", type=int, nargs="*", help="anos a carregar (padrão: todos)")
    ap.add_argument("--de", type=int, help="primeiro ano do período (ex.: 2020)")
    ap.add_argument("--ate", type=int, help="último ano do período (ex.: 2025)")
    ap.add_argument("--pular-existentes", action="store_true")
    ap.add_argument("--listar", action="store_true", help="apenas lista os links encontrados")
    args = ap.parse_args()

    arquivos = listar_arquivos()
    if not arquivos:
        sys.exit("Nenhum link encontrado: a estrutura da página da PRF pode ter mudado.")
    anos = args.anos or [a for a in arquivos
                         if (args.de is None or a >= args.de) and (args.ate is None or a <= args.ate)]
    if args.listar:
        for a, fid in arquivos.items():
            print(a, f"https://drive.google.com/file/d/{fid}/view")
        return

    url = os.environ.get("DATABASE_URL") or sys.exit("Defina DATABASE_URL (veja .env.example).")
    conn = psycopg2.connect(url)
    with conn.cursor() as cur:
        cur.execute("select ano from prf.cargas")
        ja = {r[0] for r in cur.fetchall()}

    with tempfile.TemporaryDirectory() as tmp:
        for ano in anos:
            if ano not in arquivos:
                print(f"{ano}: sem arquivo na página, ignorando")
                continue
            if args.pular_existentes and ano in ja and ano != date.today().year:
                print(f"{ano}: já carregado, pulando")
                continue
            print(f"{ano}: baixando (arquivos grandes podem levar alguns minutos)...")
            try:
                bruto = ler_csv(baixar(ano, arquivos[ano], Path(tmp)))
                df = limpar(bruto)
                n = carregar(conn, ano, arquivos[ano], df)
                print(f"{ano}: {n:,} ocorrências gravadas".replace(",", "."))
            except Exception as e:
                conn.rollback()
                print(f"{ano}: ERRO -> {e}")
    conn.close()


if __name__ == "__main__":
    main()