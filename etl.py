"""Pipeline ETL: API -> pandas -> PostgreSQL (fonte para o Power BI)."""

import json
import logging
import os
import sys
from datetime import datetime, timezone

import pandas as pd
import requests
from dotenv import load_dotenv
from requests.adapters import HTTPAdapter
from sqlalchemy import create_engine, inspect, text
from sqlalchemy.engine import URL
from urllib3.util.retry import Retry

TABELA = "tb_dados_api"

log = logging.getLogger("etl")


def ler_variavel(nome, padrao=None):
    """Lê uma variável de ambiente e falha cedo se uma obrigatória faltar."""
    valor = os.getenv(nome, padrao)
    if not valor:
        raise RuntimeError(f"Variável de ambiente obrigatória não definida: {nome}")
    return valor


def extrair_dados_api():
    """Extrai os dados brutos da API, repetindo em caso de falhas temporárias."""
    url = ler_variavel("API_URL")
    headers = {"Authorization": f"Bearer {ler_variavel('API_TOKEN')}"}
    tentativas = Retry(
        total=3, backoff_factor=2, status_forcelist=(429, 500, 502, 503, 504)
    )

    with requests.Session() as sessao:
        adaptador = HTTPAdapter(max_retries=tentativas)
        sessao.mount("https://", adaptador)
        sessao.mount("http://", adaptador)
        resposta = sessao.get(url, headers=headers, timeout=30)
        resposta.raise_for_status()
        dados = resposta.json()

    if not isinstance(dados, list):
        raise ValueError(
            f"A API deveria retornar uma lista de registros, mas retornou {type(dados).__name__}"
        )
    # Achata objetos aninhados: {"cliente": {"id": 1}} vira a coluna cliente_id
    return pd.json_normalize(dados, sep="_")


def transformar_dados(df):
    """Limpa e padroniza os dados."""
    if df.empty:
        raise ValueError("A API não retornou registros; a tabela atual foi preservada")

    # Listas e objetos não podem ser comparados nem gravados direto: viram texto JSON
    df = df.apply(
        lambda coluna: coluna.map(
            lambda v: json.dumps(v, ensure_ascii=False, sort_keys=True)
            if isinstance(v, (list, dict))
            else v
        )
    )
    df = df.drop_duplicates().copy()

    if "valor" in df.columns:
        convertido = pd.to_numeric(df["valor"], errors="coerce")
        invalidos = int((convertido.isna() & df["valor"].notna()).sum())
        if invalidos:
            log.warning("%d valor(es) não numérico(s) em 'valor' ficaram vazios", invalidos)
        # float sempre, para a coluna não nascer inteira e arredondar centavos depois
        df["valor"] = convertido.astype("float64")

    df["data_atualizacao"] = datetime.now(timezone.utc)
    return df


def criar_engine():
    """Monta a conexão; URL.create aceita senhas com @, :, / e outros símbolos."""
    url = URL.create(
        "postgresql+psycopg2",
        username=ler_variavel("DB_USER"),
        password=ler_variavel("DB_PASSWORD"),
        host=ler_variavel("DB_HOST", "localhost"),
        port=int(ler_variavel("DB_PORT", "5432")),
        database=ler_variavel("DB_NAME"),
    )
    return create_engine(url)


def carregar_no_postgres(df, engine):
    """Substitui o conteúdo da tabela em uma única transação.

    TRUNCATE mantém a tabela, então views, índices e permissões continuam valendo.
    Se a carga falhar, o PostgreSQL desfaz tudo e os dados anteriores permanecem.
    """
    with engine.begin() as conexao:
        if inspect(conexao).has_table(TABELA):
            conexao.execute(text(f"TRUNCATE TABLE {TABELA}"))
        df.to_sql(TABELA, conexao, if_exists="append", index=False, chunksize=1000)


def main():
    load_dotenv()
    logging.basicConfig(
        level=logging.INFO, format="%(asctime)s %(levelname)s %(message)s"
    )
    try:
        log.info("Iniciando o pipeline ETL")
        dados = transformar_dados(extrair_dados_api())
        carregar_no_postgres(dados, criar_engine())
        log.info("Sincronização concluída: %d registro(s)", len(dados))
        return 0
    except Exception:
        log.exception("Falha na execução do pipeline")
        return 1  # código de erro para o Agendador de Tarefas / cron perceber


if __name__ == "__main__":
    sys.exit(main())
