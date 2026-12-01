from pathlib import Path

import pandas as pd
import plotly.express as px
import plotly.graph_objects as go
import streamlit as st
import math

import functions

st.set_page_config(
    page_title="Projeto de Exploração e Análise Visual de Dados",
    page_icon=":material/bar_chart:",
    layout="wide"
)

st.markdown(
    """
    <style>
    .block-container { padding-bottom: 0px; }
    </style>
    """,
    unsafe_allow_html=True,
)

with st.bottom:
    st.html(
        "<p style='text-align: center; font-size: 0.8rem; opacity: 0.7; margin: 0;'>"
        "© 2026 Desenvolvido por Rhonner Ramírez no Departamento de Geotecnia - "
        "EESC/USP · All rights reserved</p>"
    )

st.html(
    "<h1 style='text-align: center; font-size: 1.2rem;'>"
    "PROJETO DE EXPLORAÇÃO E ANÁLISE VISUAL DE DADOS 📊</h1>"
)
st.html(
    "<h1 style='text-align: center; font-size: 1.0rem;'>"
    "Análise de Dados Aplicada à Otimização de Projetos de Fundações para "
    "Redução das Emissões de CO₂ e da Demanda de Energia Primária</h1>"
)

geojson_path = Path("brazil-states.geojson")
url = "https://raw.githubusercontent.com/codeforamerica/click_that_hood/main/public/data/brazil-states.geojson"
palettes = {
    "Azul (padrão)":              ["#e8eef7", "#bdd7ee", "#6baed6", "#2171b5", "#08306b"],
    "Viridis (daltonismo geral)": ["#fde725", "#5ec962", "#21918c", "#3b528b", "#440154"],
    "Cividis (vermelho-verde)":   ["#ffea46", "#bcaf6f", "#7d7c78", "#414d6b", "#00204d"],
    "Laranja-marrom":             ["#ffffd4", "#fed98e", "#fe9929", "#d95f0e", "#993404"],
    "Tons de cinza":              ["#f0f0f0", "#bdbdbd", "#969696", "#636363", "#252525"],
}

@st.cache_data
def load_df(file):
    return pd.read_excel(file)
df = load_df("df.xlsx")
df = df.astype({
    "UF": "category",
    "Tf": "category"
})
data = df["UF"].value_counts().to_dict()

with st.expander("Dataset", expanded=False):
    st.dataframe(df)
    row_count, column_count = df.shape
    categoric_var = len(df.select_dtypes("category").columns)
    numeric_var = len(df.columns.difference(df.select_dtypes("category").columns))
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Observações", f"{row_count:,}", border=True)
    col2.metric("Variáveis", f"{column_count:,}", border=True)
    col3.metric("Variáveis categóricas", f"{categoric_var:,}", border=True)
    col4.metric("Variáveis numéricas", f"{numeric_var:,}", border=True)

ufs_dict = df["UF"].value_counts().to_dict()
variable_names = {
    "UF": "Unidade Federativa",
    "Np": "Número de pavimentos total",
    "Ned": "Número de edificações",
    "At": "Área do pavimento térreo",
    "Tf": "Tipo de fundação",
    "Ar": "Área do radier",
    "er": "Espessura do radier",
    "Vr": "Volume do radier",
    "fckr": "Resistência à compressão característica do radier",
    "Mat60r": "Massa de aço de telas CA-60 do radier",
    "Mab50r": "Massa de aço de barras CA-50 do radier",
    "Mab60r": "Massa de aço de barras CA-60 do radier",
    "Ve": "Volume das estacas",
    "fcke": "Resistência à compressão característica das estacas",
    "Mab50e": "Massa de aço de barras CA-50 da estaca",
    "Mab60e": "Massa de aço de barras CA-60 da estaca",
    "fck": "Resistência à compressão do concreto",
    "ECO2_min": "Emissão de CO₂ total mínima (kg)",
    "ECO2_max": "Emissão de CO₂ total máxima (kg)",
}

tab1, tab2 = st.tabs(["Visão geral", "Análise visual"])
fig2 = px.bar(
    x = ufs_dict.keys(),
    y = ufs_dict.values(),
    labels = {"x": "Unidades Federativas", "y": "Frequência"}
)

with tab1:
    proof_help = "  \n".join(
        f"**{code}**: {description}"
        for code, description in variable_names.items()
    )
    variavel = st.pills("Variável", tuple(variable_names), default="UF", help=proof_help)

    if variavel == "UF":
        palette_name = st.radio(
            "Paleta de cores",
            list(palettes),
            horizontal=True,
            help="Viridis e Cividis foram desenhadas para serem legíveis por pessoas com daltonismo.",
        )
        col1, col2 = st.columns(2)
        with col1, st.spinner("Gerando mapa..."):
            fig = functions.build_map(data, geojson_path, url, palette_name, palettes)
            st.plotly_chart(fig, width="stretch", height=475, key="1")
        with col2:
            st.plotly_chart(fig2, width="stretch", height=475, key="2")
    elif variavel == "fck":
        Tf_Ned = df.groupby("Tf", observed=True)["Ned"].sum().sort_values(ascending=False).to_dict()
        fck = df["fck"].value_counts()
        fig_fck = px.bar(
            x = fck.index,
            y = fck.values,
            labels = {"x": variable_names["fck"], "y": "Frequência"}
        )
        st.plotly_chart(fig_fck, width="stretch", height=475)
    else:
        nbins = st.slider(label="Bins", min_value=5, max_value=10, value=10, step=1)
        fig = px.histogram(df, x=variavel, nbins=nbins, barmode="overlay", opacity=0.7)
        fig.update_layout(bargap=0.05, xaxis_title=variable_names[variavel], yaxis_title="Frequência", height=400)
        st.plotly_chart(fig, width="stretch")

with tab2:
    tab1, tab2, tab3, tab4, tab5 = st.tabs(["Localização dos projetos", "Tipo de fundação e número de edificações", "Tipo de fundação e impacto ambiental", "Impacto ambiental por UF", "Impacto ambiental e número de pavimentos"])
    with tab1:
        palette_name = st.radio(
            "Paleta de cores",
            list(palettes),
            horizontal=True,
            help="Viridis e Cividis foram desenhadas para serem legíveis por pessoas com daltonismo.", key="5"
        )
        col1, col2 = st.columns(2)
        with col1, st.spinner("Gerando mapa..."):
            fig = functions.build_map(data, geojson_path, url, palette_name, palettes)
            st.plotly_chart(fig, width="stretch", height=475, key="3")
        with col2:
            st.plotly_chart(fig2, width="stretch", height=475, key="4")
    with tab2:
        Tf_Ned = df.groupby("Tf", observed=True)["Ned"].sum().sort_values(ascending=False).to_dict()
        fig3 = px.bar(
            x = Tf_Ned.keys(),
            y = Tf_Ned.values(),
            labels = {"x": "Tipo de fundação", "y": "Número de edificações"}
        )
        st.plotly_chart(fig3, width="stretch", height=475)
    with tab3:
        labels = {
            "Np": "Número de pavimentos",
            "ECO2_min": "Emissão de CO₂ total mínima (kg)",
            "ECO2_max": "Emissão de CO₂ total máxima (kg)",
        }
        col = st.selectbox("Variável", list(labels), format_func=labels.get)
        fig = px.violin(
            df, x="Tf", y=col,
            box=True,
            points="all",
            labels={"Tf": "Tipo de fundação", col: labels[col]},
        )
        grid_color = fig.layout.template.layout.yaxis.gridcolor
        fig.update_traces(
            spanmode="hard",
            jitter=0.4,
            pointpos=0,
            marker={"size": 4, "opacity": 1},
        )
        fig.update_yaxes(
            rangemode="nonnegative",
            showgrid=True, gridcolor=grid_color, gridwidth=1,
            minor={
                "dtick": 1 if col == "Np" else None,  # no minor grid for the CO₂ columns
                "showgrid": col == "Np",
                "gridcolor": grid_color, "gridwidth": 1,
            },
        )
        st.plotly_chart(fig, width="stretch", height=475, key="violin_variables")
    with tab4:
        palette_name = st.radio( "Paleta de cores", list(palettes), horizontal=True, help="Viridis e Cividis foram desenhadas para serem legíveis por pessoas com daltonismo.", key="rad_1")
        col1, col2 = st.columns(2)
        MAP_HEIGHT = 550  # single source of truth; lower it if it's still clipped
        with col1:
            labels_2 = {
                "ECO2_min": "Emissão de CO₂ total mínima (kg)",
                "ECO2_max": "Emissão de CO₂ total máxima (kg)",
                "pop": "População",
            }
            eco2 = st.selectbox("Variável", list(labels_2), format_func=labels_2.get)
            if eco2 != "pop":
                data = df.groupby(["UF"], observed=True)[eco2].sum().sort_values(ascending=False)
                title = variable_names[eco2]
                bins = [-1, 0, 1_000_000, 2_000_000, 5_000_000, float("inf")]
                labels = ["0", "Até 1 mi", "1–2 mi", "2–5 mi", "5 mi ou mais"]

                lo = math.floor(data.min() / 1_000_000)
                hi = math.ceil(data.max() / 1_000_000)
                eco2_min, eco2_max = st.slider(
                        "Faixa de ECO₂ (milhões de kg)", min_value=lo, max_value=hi, value=(lo, hi)
                    )
                data = data[(data >= eco2_min * 1_000_000) & (data <= eco2_max * 1_000_000)]

                bar_df = (
                        data.sort_values(ascending=False)
                        .rename_axis("UF")
                        .reset_index(name="valor")
                    )
                bar_df["UF"] = bar_df["UF"].astype(str)  # avoids categorical ordering/empty categories

                fig5 = px.bar(
                        bar_df,
                        x="UF",
                        y="valor",
                        labels={"UF": "Unidades Federativas", "valor": title},
                    )
            else:
                populacao = pd.read_excel(
                    "populacao-brasil-2022.xlsx",
                    sheet_name="banco-dados",
                    names=["UF", "UF_sigla", "pop"],
                )
                pop_by_uf = populacao.groupby("UF_sigla", observed=True)["pop"].sum()
                lo = math.floor(pop_by_uf.min() / 1_000_000)
                hi = math.ceil(pop_by_uf.max() / 1_000_000)
                pop_min, pop_max = st.slider(
                    "Faixa de população (milhões)", min_value=lo, max_value=hi, value=(lo, hi)
                )
                data = pop_by_uf[
                    (pop_by_uf >= pop_min * 1_000_000) & (pop_by_uf <= pop_max * 1_000_000)
                ]
                title = "População"
                bins = [-1, 2_000_000, 4_000_000, 8_000_000, 15_000_000, float("inf")]
                labels = ["Até 2 mi", "2–4 mi", "4–8 mi", "8–15 mi", "Mais de 15 mi"]
            with st.spinner("Gerando mapa..."):
                fig = functions.build_map_2(
                    data=data,
                    geojson_path=geojson_path,
                    url=url,
                    palette_name=palette_name,
                    palettes=palettes,
                    title=title,
                    bins=bins,
                    labels=labels,
                    height=MAP_HEIGHT,
                )
                st.plotly_chart(fig, width="stretch", key="map_3")
        with col2:
            if eco2 != "pop":
                st.plotly_chart(fig5, width="stretch", height=475, key="map_5")
            else:
                fig5 = px.bar(
                    x = pop_by_uf[(pop_by_uf <= pop_max * 1000000) & (pop_by_uf >= pop_min * 1000000)].sort_values(ascending=False).index,
                    y = pop_by_uf[(pop_by_uf <= pop_max * 1000000) & (pop_by_uf >= pop_min * 1000000)].sort_values(ascending=False).values,
                    labels = {"x": "Unidades Federativas", "y": "População"}
                )
                st.plotly_chart(fig5, width="stretch", height=600, key="map_5")
        with tab5:
            eco2_radio = st.radio("ECO₂", ("Mínima", "Máxima"), horizontal=True)
            if eco2_radio == "Mínima":
                eco2_radio = "ECO2_min"
            else:
                eco2_radio = "ECO2_max"
            ned_radio = st.radio("Normalizar pelo número de edificações", ("Não", "Sim"), horizontal=True)
            if ned_radio == "Não":
                y = df[eco2_radio]
            else:
                y = df[eco2_radio] / df["Ned"]
            fig6 = px.scatter(
                x=df["Np"],
                y=y,
                color=df["Tf"],
                symbol=df["Tf"],
                size=df["Ned"],
                size_max=30,
                color_discrete_map={
                    "RA": "tomato",
                    "ES": "lime",
                    "RE": "cornflowerblue",
                },
                symbol_map={
                    "RA": "circle",
                    "ES": "square",
                    "RE": "diamond",
                },
                labels={
                    "x": variable_names["Np"],
                    "y": variable_names[eco2_radio],
                    "color": variable_names["Tf"],
                    "symbol": variable_names["Tf"],
                },
            )
            fig6.update_xaxes(dtick=1)
            fig6.update_traces(marker_sizemin=3)
            st.plotly_chart(fig6, width="stretch", height=500, key="map_6")
