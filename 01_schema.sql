-- =====================================================================
-- PRF · Acidentes (agrupados por ocorrência) · Supabase / PostgreSQL
-- Rode no Supabase: SQL Editor > New query > cole tudo > Run
-- =====================================================================
-- Obs.: no Supabase o "banco" já existe (chama-se `postgres`). Em vez de
-- criar outro banco, criamos um SCHEMA dedicado: `prf`.

create schema if not exists prf;

-- ---------------------------------------------------------------------
-- Tabela principal: uma linha por ocorrência (chave = ano + id da PRF)
-- ---------------------------------------------------------------------
create table if not exists prf.acidentes (
    ano                     smallint      not null,
    id                      bigint        not null,
    data_inversa            date,
    dia_semana              text,
    horario                 time,
    uf                      char(2),
    br                      smallint,
    km                      numeric(8,1),
    municipio               text,
    causa_acidente          text,
    tipo_acidente           text,
    classificacao_acidente  text,
    fase_dia                text,
    sentido_via             text,
    condicao_metereologica  text,   -- (sic) nome original da PRF
    tipo_pista              text,
    tracado_via             text,
    uso_solo                text,
    pessoas                 integer,
    mortos                  integer,
    feridos_leves           integer,
    feridos_graves          integer,
    ilesos                  integer,
    ignorados               integer,
    feridos                 integer,
    veiculos                integer,
    latitude                double precision,
    longitude               double precision,
    regional                text,
    delegacia               text,
    uop                     text,
    primary key (ano, id)
);

-- Índices usados pelo app Streamlit
create index if not exists idx_acid_uf_ano  on prf.acidentes (uf, ano);
create index if not exists idx_acid_uf_br   on prf.acidentes (uf, br, km);
create index if not exists idx_acid_uf_mun  on prf.acidentes (uf, municipio);

-- ---------------------------------------------------------------------
-- Controle de cargas (qual ano foi carregado, quando e com quantas linhas)
-- ---------------------------------------------------------------------
create table if not exists prf.cargas (
    ano          smallint primary key,
    arquivo_id   text,
    linhas       integer     not null,
    carregado_em timestamptz not null default now()
);

-- ---------------------------------------------------------------------
-- Segurança: RLS ligado e SEM policies = a API pública (anon/authenticated)
-- não enxerga nada. O ETL e o Streamlit usam a conexão direta do Postgres
-- (usuário `postgres`), que ignora RLS.
-- ---------------------------------------------------------------------
alter table prf.acidentes enable row level security;
alter table prf.cargas    enable row level security;

-- ---------------------------------------------------------------------
-- Conferência rápida (rode depois do ETL)
-- ---------------------------------------------------------------------
-- select ano, count(*) acidentes, sum(mortos) mortos
--   from prf.acidentes where uf = 'CE' group by ano order by ano;
