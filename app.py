import streamlit as st
import pandas as pd
import altair as alt

# ======================================================
# CONFIGURAÇÃO GLOBAL
# ======================================================
st.set_page_config(
    page_title="Relatório Clínica Integrar",
    page_icon="📊",
    layout="wide"
)

# ======================================================
# CARREGAMENTO DE DADOS (ÚNICO)
# ======================================================
@st.cache_data
def carregar_dados():
    df = pd.read_csv("dados_clinica_integrar.csv", sep=",", decimal=".")
    
    # padronização de colunas
    df.columns = (
        df.columns
        .str.strip()
        .str.lower()
        .str.replace(" ", "_")
    )

    df["data"] = pd.to_datetime(df["data"])
    return df

df = carregar_dados()

# ======================================================
# SIDEBAR — NAVEGAÇÃO
# ======================================================
pagina = st.sidebar.radio(
    "Navegação",
    [
        "Visão Geral",
        "Atendimentos Diários",
        "Procedimentos por Dia",
        "Taxa de No-Show",
        "Financeiro",
        "Origem dos Pacientes"
    ]
)

# ======================================================
# VISÃO GERAL
# ======================================================
if pagina == "Visão Geral":
    st.title("📊 Relatório Mensal — Clínica Integrar")
    st.markdown(
        """
        Este relatório apresenta uma visão consolidada dos **atendimentos**,
        **financeiro** e **comparecimento** da clínica.
        """
    )

# ======================================================
# ATENDIMENTOS DIÁRIOS
# ======================================================
elif pagina == "Atendimentos Diários":
    st.title("📈 Atendimentos Diários")

    atendimentos_dia = (
        df
        .set_index("data")
        .resample("D")
        .size()
        .reset_index(name="atendimentos")
    )

    chart = (
        alt.Chart(atendimentos_dia)
        .mark_bar(size=20)
        .encode(
            x=alt.X("data:T", title="Dia"),
            y=alt.Y("atendimentos:Q", title="Atendimentos"),
            tooltip=["data:T", "atendimentos:Q"]
        )
    )

    st.altair_chart(chart, use_container_width=True, key="chart_atendimentos_dia")

# ======================================================
# PROCEDIMENTOS POR DIA
# ======================================================
elif pagina == "Procedimentos por Dia":
    st.title("📊 Procedimentos por Dia")

    df["mes"] = df["data"].dt.to_period("M").astype(str)

    mes = st.sidebar.selectbox(
        "Selecione o mês",
        sorted(df["mes"].unique()),
        key="mes_procedimentos"
    )

    df_mes = df[df["mes"] == mes]

    procedimentos = st.sidebar.multiselect(
        "Procedimentos",
        options=sorted(df_mes["procedimentos"].unique()),
        default=sorted(df_mes["procedimentos"].unique())[:2],
        key="multiselect_procedimentos"
    )

    df_filtrado = df_mes[df_mes["procedimentos"].isin(procedimentos)]

    df_plot = (
        df_filtrado
        .groupby([df_filtrado["data"].dt.date, "procedimentos"])
        .size()
        .reset_index(name="quantidade")
        .rename(columns={"data": "dia"})
    )

    chart = (
        alt.Chart(df_plot)
        .mark_bar(size=20)
        .encode(
            x=alt.X("dia:T", title="Dia"),
            y=alt.Y("quantidade:Q", title="Atendimentos"),
            color=alt.Color("procedimentos:N", legend=alt.Legend(title="Procedimento")),
            tooltip=["dia:T", "procedimentos:N", "quantidade:Q"]
        )
    )

    st.altair_chart(chart, use_container_width=True, key="chart_procedimentos_dia")

# ======================================================
# TAXA DE NO-SHOW
# ======================================================
elif pagina == "Taxa de No-Show":
    st.title("📉 Taxa de No-Show")

    df["taxa_de_no_show"] = df["taxa_de_no_show"].str.lower().str.strip()

    no_show = (
        df["taxa_de_no_show"]
        .value_counts()
        .reset_index()
    )

    no_show.columns = ["status", "quantidade"]
    no_show["percentual"] = no_show["quantidade"] / no_show["quantidade"].sum() * 100

    col1, col2 = st.columns(2)

    with col1:
        pie = (
            alt.Chart(no_show)
            .mark_arc(innerRadius=50)
            .encode(
                theta="quantidade:Q",
                color=alt.Color(
                    "status:N",
                    scale=alt.Scale(
                        domain=["compareceu", "não compareceu"],
                        range=["#2ecc71", "#e74c3c"]
                    )
                ),
                tooltip=["status:N", "quantidade:Q", "percentual:Q"]
            )
        )
        st.altair_chart(pie, use_container_width=True, key="chart_no_show")

    with col2:
        taxa = no_show.query("status == 'não compareceu'")["percentual"].values
        taxa = taxa[0] if len(taxa) else 0

        st.markdown(
            f"""
            ### Análise
            - **Taxa de no-show:** **{taxa:.1f}%**
            - Impacto direto no faturamento e agenda
            """
        )

# ======================================================
# FINANCEIRO
# ======================================================
elif pagina == "Financeiro":
    st.title("💳 Análise Financeira")

    df["mes"] = df["data"].dt.to_period("M").astype(str)

    mes = st.selectbox(
        "Selecione o mês",
        sorted(df["mes"].unique()),
        key="mes_financeiro"
    )

    df_mes = df[df["mes"] == mes]

    if df_mes.empty:
        st.warning("Não há dados financeiros para o mês selecionado.")
        st.stop()

    col1, col2 = st.columns(2)

    # -------------------------------
    # COLUNA 1 — % FORMA DE PAGAMENTO
    # -------------------------------
    with col1:
        pagamento = (
            df_mes
            .groupby("forma_de_pagamento", as_index=False)
            .agg(valor_total=("valor", "sum"))
        )

        pagamento["percentual"] = (
            pagamento["valor_total"] / pagamento["valor_total"].sum() * 100
        )

        pie_pag = (
            alt.Chart(pagamento)
            .mark_arc(innerRadius=55)
            .encode(
                theta=alt.Theta("percentual:Q", stack=True),
                color=alt.Color("forma_de_pagamento:N", legend=alt.Legend(title="Forma")),
                tooltip=[
                    alt.Tooltip("forma_de_pagamento:N", title="Forma"),
                    alt.Tooltip("valor_total:Q", title="Valor Total (R$)", format=",.2f"),
                    alt.Tooltip("percentual:Q", title="Percentual", format=".1f")
                ]
            )
        )

        st.altair_chart(pie_pag, use_container_width=True, key="chart_pagamento")
        st.caption("Percentual por Forma de Pagamento")

    # -------------------------------
    # COLUNA 2 — FATURAMENTO POR PROCEDIMENTO
    # -------------------------------
    with col2:
        faturamento_proc = (
            df_mes
            .groupby("procedimentos", as_index=False)
            .agg(valor_total=("valor", "sum"))
            .sort_values("valor_total", ascending=False)
        )

        pie_proc = (
            alt.Chart(faturamento_proc)
            .mark_arc(innerRadius=55)
            .encode(
                theta=alt.Theta("valor_total:Q", stack=True),
                color=alt.Color("procedimentos:N", legend=alt.Legend(title="Procedimento")),
                tooltip=[
                    alt.Tooltip("procedimentos:N", title="Procedimento"),
                    alt.Tooltip("valor_total:Q", title="Faturamento (R$)", format=",.2f")
                ]
            )
        )

        st.altair_chart(pie_proc, use_container_width=True, key="chart_procedimento")
        st.caption("Faturamento Total por Procedimento no Mês")

# ======================================================
# ORIGEM DOS PACIENTES
# ======================================================
elif pagina == "Origem dos Pacientes":
    st.title("📍 Origem dos Pacientes")
    st.markdown("Análise da **captação de pacientes** por canal")

    df["mes"] = df["data"].dt.to_period("M").astype(str)

    mes = st.selectbox(
        "Selecione o mês",
        sorted(df["mes"].unique()),
        key="mes_origem"
    )

    df_mes = df[df["mes"] == mes]

    if df_mes.empty:
        st.warning("Não há dados para o mês selecionado.")
        st.stop()

    origem_df = (
        df_mes
        .groupby("origem_do_paciente", as_index=False)
        .size()
        .rename(columns={"size": "quantidade"})
        .sort_values("quantidade", ascending=False)
    )

    origem_df["percentual"] = (
        origem_df["quantidade"] / origem_df["quantidade"].sum() * 100
    )

    col1, col2 = st.columns([2, 1])

    # -------------------------------
    # GRÁFICO
    # -------------------------------
    with col1:
        chart = (
            alt.Chart(origem_df)
            .mark_bar()
            .encode(
                x=alt.X(
                    "quantidade:Q",
                    title="Quantidade de Pacientes"
                ),
                y=alt.Y(
                    "origem_do_paciente:N",
                    sort="-x",
                    title="Origem"
                ),
                tooltip=[
                    alt.Tooltip("origem_do_paciente:N", title="Origem"),
                    alt.Tooltip("quantidade:Q", title="Quantidade"),
                    alt.Tooltip("percentual:Q", title="Percentual", format=".1f")
                ]
            )
        )

        st.altair_chart(chart, use_container_width=True, key="chart_origem")

    # -------------------------------
    # ANÁLISE EXECUTIVA
    # -------------------------------
    with col2:
        top_origem = origem_df.iloc[0]

        st.markdown(
            f"""
            ### Destaque do mês

            - **Principal origem:** {top_origem['origem_do_paciente']}
            - **Pacientes:** {int(top_origem['quantidade'])}
            - **Participação:** {top_origem['percentual']:.1f}%

            Essa métrica ajuda a direcionar **investimentos em marketing**
            e **parcerias estratégicas**.
            """
        )
