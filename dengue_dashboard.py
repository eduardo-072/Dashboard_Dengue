#https://dadosabertos.saude.gov.br

import streamlit as st
import pandas as pd
import folium
from folium import Marker, Popup
from streamlit_folium import st_folium
import matplotlib.pyplot as plt
import matplotlib
matplotlib.use("Agg")  #rodar fora de ambientes gráficos
from pymongo import MongoClient
import json


MONGO_URI = "mongodb+srv://QZHUbXVvDQbHR4j6@cluster0.xxxxx.mongodb.net/dengue_db" 
DB_NAME = "dengue_db" 
COLLECTION_NAME = "casos_2015"

@st.cache_resource
def conectar_mongo():
    """Cria e retorna a conexão com o MongoDB Atlas."""
    client = MongoClient(MONGO_URI)
    return client


@st.cache_data
def carregar_dados():
    """Busca todos os documentos da coleção e retorna um DataFrame."""
    client = conectar_mongo()
    db = client[DB_NAME]
    collection = db[COLLECTION_NAME]
    dados = list(collection.find({}, {"_id": 0}))  # exclui o campo _id
    df = pd.DataFrame(dados)
    return df

#Mapeando regiões
REGIOES = {
    "Norte":        ["AC", "AM", "AP", "PA", "RO", "RR", "TO"],
    "Nordeste":     ["AL", "BA", "CE", "MA", "PB", "PE", "PI", "RN", "SE"],
    "Centro-Oeste": ["DF", "GO", "MS", "MT"],
    "Sudeste":      ["ES", "MG", "RJ", "SP"],
    "Sul":          ["PR", "RS", "SC"],
}

# Coordenadas do ponto central de cada região (latitude, longitude)
CENTROS_REGIOES = {
    "Norte":        (-3.4168,  -65.8561),
    "Nordeste":     (-8.8016,  -36.9542),
    "Centro-Oeste": (-15.8270, -52.2501),
    "Sudeste":      (-19.8157, -43.9542),
    "Sul":          (-27.2423, -50.2189),
}


def mapear_regiao(sigla_estado: str) -> str:
    """Retorna a região correspondente à sigla do estado."""
    for regiao, estados in REGIOES.items():
        if sigla_estado.upper() in estados:
            return regiao
    return "Desconhecido"


#Processando dados
def processar_dados(df: pd.DataFrame) -> pd.DataFrame:
    """
    Adiciona a coluna 'regiao' ao DataFrame.
    O DataFrame deve ter pelo menos as colunas:
        - 'estado' (sigla, ex: 'SP')
        - 'casos'  (número inteiro de casos registrados)
    """
    df["regiao"] = df["estado"].apply(mapear_regiao)
    return df


def total_por_regiao(df: pd.DataFrame) -> pd.DataFrame:
    """Retorna a soma total de casos agrupados por região."""
    return df.groupby("regiao")["casos"].sum().reset_index(name="total_casos")


def media_por_regiao(df: pd.DataFrame) -> pd.DataFrame:
    """
    Retorna a média de casos por região.
    A média é calculada sobre os estados de cada região.
    """
    media_estados = df.groupby(["regiao", "estado"])["casos"].sum().reset_index()
    return media_estados.groupby("regiao")["casos"].mean().reset_index(name="media_casos")

#Regiões com marcador 
def criar_mapa_regioes(totais: pd.DataFrame) -> folium.Map:
    """
    Cria um mapa do Brasil com um marcador no centro de cada região,
    exibindo o total de casos de dengue.
    """
    mapa = folium.Map(location=[-14.2350, -51.9253], zoom_start=4)

    for _, row in totais.iterrows():
        regiao = row["regiao"]
        total = int(row["total_casos"])
        lat, lon = CENTROS_REGIOES.get(regiao, (-14.2350, -51.9253))

        folium.CircleMarker(
            location=[lat, lon],
            radius=15,
            color="red",
            fill=True,
            fill_color="red",
            fill_opacity=0.6,
            popup=Popup(f"<b>{regiao}</b><br>Total de casos: {total:,}", max_width=200),
            tooltip=f"{regiao}: {total:,} casos",
        ).add_to(mapa)

    return mapa


#Gráfico
def criar_grafico_media(medias: pd.DataFrame) -> plt.Figure:
    """Gera um gráfico de barras com a média de casos por região."""
    fig, ax = plt.subplots(figsize=(8, 5))
    cores = ["#e63946", "#457b9d", "#2a9d8f", "#e9c46a", "#f4a261"]

    ax.bar(medias["regiao"], medias["media_casos"], color=cores)
    ax.set_title("Média de Casos de Dengue por Região (2015)", fontsize=14, fontweight="bold")
    ax.set_xlabel("Região")
    ax.set_ylabel("Média de Casos")
    ax.yaxis.set_major_formatter(plt.FuncFormatter(lambda x, _: f"{int(x):,}"))

    for bar, val in zip(ax.patches, medias["media_casos"]):
        ax.text(
            bar.get_x() + bar.get_width() / 2,
            bar.get_height() + 100,
            f"{int(val):,}",
            ha="center",
            va="bottom",
            fontsize=9,
        )

    plt.tight_layout()
    return fig

# Coordenadas de cidades por região (8 cidades cada)
CIDADES_REGIOES = {
    "Sul": [
        {"cidade": "Curitiba",       "estado": "PR", "lat": -25.4284, "lon": -49.2733, "casos": 4200},
        {"cidade": "Londrina",       "estado": "PR", "lat": -23.3045, "lon": -51.1696, "casos": 3100},
        {"cidade": "Maringá",        "estado": "PR", "lat": -23.4205, "lon": -51.9331, "casos": 2800},
        {"cidade": "Porto Alegre",   "estado": "RS", "lat": -30.0346, "lon": -51.2177, "casos": 1900},
        {"cidade": "Caxias do Sul",  "estado": "RS", "lat": -29.1678, "lon": -51.1794, "casos": 800},
        {"cidade": "Pelotas",        "estado": "RS", "lat": -31.7654, "lon": -52.3371, "casos": 700},
        {"cidade": "Florianópolis",  "estado": "SC", "lat": -27.5954, "lon": -48.5480, "casos": 1500},
        {"cidade": "Joinville",      "estado": "SC", "lat": -26.3044, "lon": -48.8487, "casos": 1200},
    ],
    "Sudeste": [
        {"cidade": "São Paulo",      "estado": "SP", "lat": -23.5505, "lon": -46.6333, "casos": 52000},
        {"cidade": "Campinas",       "estado": "SP", "lat": -22.9056, "lon": -47.0608, "casos": 18000},
        {"cidade": "Rio de Janeiro", "estado": "RJ", "lat": -22.9068, "lon": -43.1729, "casos": 41000},
        {"cidade": "Belo Horizonte", "estado": "MG", "lat": -19.9167, "lon": -43.9345, "casos": 25000},
        {"cidade": "Uberlândia",     "estado": "MG", "lat": -18.9186, "lon": -48.2772, "casos": 12000},
        {"cidade": "Vitória",        "estado": "ES", "lat": -20.3155, "lon": -40.3128, "casos": 9000},
        {"cidade": "Ribeirão Preto", "estado": "SP", "lat": -21.1775, "lon": -47.8103, "casos": 15000},
        {"cidade": "Niterói",        "estado": "RJ", "lat": -22.8833, "lon": -43.1036, "casos": 11000},
    ],
    "Nordeste": [
        {"cidade": "Salvador",       "estado": "BA", "lat": -12.9714, "lon": -38.5014, "casos": 31000},
        {"cidade": "Fortaleza",      "estado": "CE", "lat": -3.7172,  "lon": -38.5433, "casos": 47000},
        {"cidade": "Recife",         "estado": "PE", "lat": -8.0476,  "lon": -34.8770, "casos": 38000},
        {"cidade": "Maceió",         "estado": "AL", "lat": -9.6658,  "lon": -35.7350, "casos": 14000},
        {"cidade": "Natal",          "estado": "RN", "lat": -5.7945,  "lon": -35.2110, "casos": 16000},
        {"cidade": "Teresina",       "estado": "PI", "lat": -5.0892,  "lon": -42.8019, "casos": 19000},
        {"cidade": "São Luís",       "estado": "MA", "lat": -2.5297,  "lon": -44.3028, "casos": 21000},
        {"cidade": "João Pessoa",    "estado": "PB", "lat": -7.1195,  "lon": -34.8450, "casos": 13000},
    ],
    "Norte": [
        {"cidade": "Manaus",         "estado": "AM", "lat": -3.1190,  "lon": -60.0217, "casos": 22000},
        {"cidade": "Belém",          "estado": "PA", "lat": -1.4558,  "lon": -48.5044, "casos": 19000},
        {"cidade": "Porto Velho",    "estado": "RO", "lat": -8.7612,  "lon": -63.9004, "casos": 8000},
        {"cidade": "Macapá",         "estado": "AP", "lat": 0.0349,   "lon": -51.0694, "casos": 5000},
        {"cidade": "Rio Branco",     "estado": "AC", "lat": -9.9754,  "lon": -67.8249, "casos": 6000},
        {"cidade": "Boa Vista",      "estado": "RR", "lat": 2.8235,   "lon": -60.6758, "casos": 4000},
        {"cidade": "Palmas",         "estado": "TO", "lat": -10.2491, "lon": -48.3243, "casos": 7000},
        {"cidade": "Santarém",       "estado": "PA", "lat": -2.4426,  "lon": -54.7082, "casos": 5500},
    ],
    "Centro-Oeste": [
        {"cidade": "Brasília",       "estado": "DF", "lat": -15.7801, "lon": -47.9292, "casos": 34000},
        {"cidade": "Goiânia",        "estado": "GO", "lat": -16.6869, "lon": -49.2648, "casos": 28000},
        {"cidade": "Campo Grande",   "estado": "MS", "lat": -20.4697, "lon": -54.6201, "casos": 17000},
        {"cidade": "Cuiabá",         "estado": "MT", "lat": -15.5989, "lon": -56.0949, "casos": 14000},
        {"cidade": "Anápolis",       "estado": "GO", "lat": -16.3281, "lon": -48.9530, "casos": 9000},
        {"cidade": "Dourados",       "estado": "MS", "lat": -22.2233, "lon": -54.8058, "casos": 7000},
        {"cidade": "Rondonópolis",   "estado": "MT", "lat": -16.4727, "lon": -54.6361, "casos": 8000},
        {"cidade": "Aparecida de Goiânia", "estado": "GO", "lat": -16.8236, "lon": -49.2438, "casos": 10000},
    ],
}


def criar_mapa_cidades(regiao: str) -> folium.Map:
    """
    Cria um mapa com marcadores nas 8 maiores cidades da região selecionada,
    exibindo o número de casos de dengue em cada cidade.
    """
    cidades = CIDADES_REGIOES.get(regiao, [])
    if not cidades:
        return folium.Map(location=[-14.2350, -51.9253], zoom_start=4)

    lat_centro = sum(c["lat"] for c in cidades) / len(cidades)
    lon_centro = sum(c["lon"] for c in cidades) / len(cidades)
    mapa = folium.Map(location=[lat_centro, lon_centro], zoom_start=5)

    for cidade in cidades:
        folium.Marker(
            location=[cidade["lat"], cidade["lon"]],
            popup=Popup(
                f"<b>{cidade['cidade']} - {cidade['estado']}</b><br>"
                f"Casos: {cidade['casos']:,}",
                max_width=200,
            ),
            tooltip=f"{cidade['cidade']}: {cidade['casos']:,} casos",
            icon=folium.Icon(color="red", icon="info-sign"),
        ).add_to(mapa)

    return mapa

CSV_PATH = "DENGBR15.csv"


@st.cache_data
def carregar_csv_e_importar():
    """
    Lê o CSV do DATASUS, agrupa por estado e importa no MongoDB.
    Retorna o DataFrame já agrupado.
    """
    try:
        client = conectar_mongo()
        db = client[DB_NAME]
        collection = db[COLLECTION_NAME]

        # Se já tiver dados no MongoDB, não reimporta
        if collection.count_documents({}) > 0:
            st.sidebar.info("Dados já existem no MongoDB, pulando importação do CSV.")
            dados = list(collection.find({}, {"_id": 0}))
            return pd.DataFrame(dados)

        # Lê o CSV original (cada linha = 1 caso individual)
        df_raw = pd.read_csv(
            CSV_PATH,
            encoding="latin1",
            low_memory=False,
            usecols=["SG_UF_NOT", "NU_ANO"]
        )

        # Agrupa por estado e conta os casos
        df_estados = df_raw.groupby("SG_UF_NOT").size().reset_index(name="casos")
        df_estados.columns = ["estado", "casos"]
        df_estados = df_estados.dropna()

        # Salva o JSON de entrega
        dados_json = df_estados.to_dict(orient="records")
        with open("dengue_2015.json", "w", encoding="utf-8") as f:
            json.dump(dados_json, f, ensure_ascii=False, indent=2)

        # Importa no MongoDB
        collection.delete_many({})
        collection.insert_many(dados_json)
        st.sidebar.success(f"CSV importado! {len(dados_json)} estados inseridos no MongoDB.")

        return df_estados

    except FileNotFoundError:
        st.sidebar.error(f"Arquivo '{CSV_PATH}' não encontrado. Coloque-o na mesma pasta do script.")
        st.stop()
    except Exception as e:
        st.sidebar.error(f"Erro ao processar CSV: {e}")
        st.stop()

def main():
    st.set_page_config(
        page_title="Dengue Brasil 2015",
        page_icon="🦟",
        layout="wide",
    )

    st.title("🦟 Casos de Dengue no Brasil — 2015")
    st.markdown(
        "**Fonte dos dados:** SINAN/DATASUS — "
        "[dadosabertos.saude.gov.br](https://dadosabertos.saude.gov.br)"
    )
    st.divider()

    # ── Carregamento dos dados ──────────────────────────────────────────────
    usar_exemplo = st.sidebar.checkbox(
        "Usar dados de exemplo (sem CSV/MongoDB)", value=False
    )

    if usar_exemplo:
        st.sidebar.info("Usando dados de exemplo.")
        DADOS_EXEMPLO = [
            {"estado": "AM", "casos": 22000}, {"estado": "PA", "casos": 24500},
            {"estado": "RO", "casos": 8000},  {"estado": "AP", "casos": 5000},
            {"estado": "AC", "casos": 6000},  {"estado": "RR", "casos": 4000},
            {"estado": "TO", "casos": 7500},  {"estado": "BA", "casos": 35000},
            {"estado": "CE", "casos": 49000}, {"estado": "PE", "casos": 40000},
            {"estado": "AL", "casos": 14000}, {"estado": "RN", "casos": 16000},
            {"estado": "PI", "casos": 19000}, {"estado": "MA", "casos": 21000},
            {"estado": "PB", "casos": 13000}, {"estado": "SE", "casos": 10000},
            {"estado": "DF", "casos": 34000}, {"estado": "GO", "casos": 47000},
            {"estado": "MS", "casos": 24000}, {"estado": "MT", "casos": 22000},
            {"estado": "SP", "casos": 105000}, {"estado": "RJ", "casos": 56000},
            {"estado": "MG", "casos": 62000}, {"estado": "ES", "casos": 13000},
            {"estado": "PR", "casos": 10100}, {"estado": "RS", "casos": 3400},
            {"estado": "SC", "casos": 2700},
        ]
        df = pd.DataFrame(DADOS_EXEMPLO)
    else:
        st.sidebar.info("Lendo CSV e conectando ao MongoDB Atlas...")
        df = carregar_csv_e_importar()

    # ── Processamento ───────────────────────────────────────────────────────
    df = processar_dados(df)
    totais = total_por_regiao(df)
    medias = media_por_regiao(df)

    # ── Métricas resumidas ──────────────────────────────────────────────────
    col1, col2, col3 = st.columns(3)
    col1.metric("Total de casos no Brasil", f"{df['casos'].sum():,}")
    col2.metric("Estados monitorados", df["estado"].nunique())
    col3.metric("Região com mais casos", totais.loc[totais["total_casos"].idxmax(), "regiao"])

    st.divider()

    # ── Layout em duas colunas ──────────────────────────────────────────────
    col_esq, col_dir = st.columns(2)

    with col_esq:
        st.subheader("🗺️ Mapa 1 — Total de casos por região")
        mapa_regioes = criar_mapa_regioes(totais)
        st_folium(mapa_regioes, width=600, height=420, key="mapa_regioes")

    with col_dir:
        st.subheader("📊 Gráfico — Média de casos por região")
        fig = criar_grafico_media(medias)
        st.pyplot(fig)

    st.divider()

    # ── Tabela de totais ────────────────────────────────────────────────────
    st.subheader("📋 Tabela — Total e Média de Casos por Região")
    tabela = totais.merge(medias, on="regiao")
    tabela.columns = ["Região", "Total de Casos", "Média por Estado"]
    tabela["Total de Casos"] = tabela["Total de Casos"].apply(lambda x: f"{int(x):,}")
    tabela["Média por Estado"] = tabela["Média por Estado"].apply(lambda x: f"{int(x):,}")
    st.dataframe(tabela, use_container_width=True, hide_index=True)

    st.divider()

    # ── Mapa 2 — Cidades da região escolhida ───────────────────────────────
    st.subheader("🏙️ Mapa 2 — Casos por cidade em uma região")
    regiao_escolhida = st.selectbox(
        "Escolha uma região para ver os casos por cidade:",
        options=list(CIDADES_REGIOES.keys()),
        index=0,
    )

    mapa_cidades = criar_mapa_cidades(regiao_escolhida)
    st_folium(mapa_cidades, width=900, height=500, key="mapa_cidades")

    st.caption(
        "ℹ️ Os casos por cidade são estimativas ilustrativas. "
        "Substitua pelos dados reais do seu banco de dados."
    )


# =============================================================================
# EXECUÇÃO
# =============================================================================
if __name__ == "__main__":
    main()