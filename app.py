import altair as alt
import streamlit as st

from finance import PERIODS_PER_YEAR, calculate_geometric_contributions


def format_euros(value: float) -> str:
    formatted = f"{value:,.2f}".replace(",", "X").replace(".", ",").replace("X", ".")
    return f"{formatted} €"


st.set_page_config(
    page_title="Calculadora de interés compuesto de David Sevilla Rivera",
    page_icon=":material/monitoring:",
    layout="wide",
)

st.markdown(
    """
    <style>
    @import url('https://fonts.googleapis.com/css2?family=Outfit:wght@400;500;600;700&display=swap');
    html, body, [class*="css"] { font-family: "Outfit", sans-serif; }
    .stApp { background: #0b111d; color: #edf3f8; }
    [data-testid="stHeader"] { background: #0b111d; }
    [data-testid="stMetric"] {
        background: #111b2b;
        border: 1px solid #263449;
        border-radius: 14px;
        padding: 1.1rem;
    }
    [data-testid="stMetricLabel"] { color: #9eacc0; }
    [data-testid="stMetricValue"] {
        color: #f7fafc;
        font-size: clamp(1.35rem, 2.1vw, 2rem);
        white-space: nowrap;
        overflow: visible;
    }
    .stTitle, h1, h2, h3 { color: #f7fafc; letter-spacing: -0.02em; }
    .stTextInput input, .stNumberInput input, .stSelectbox > div > div {
        background: #111b2b;
        color: #f7fafc;
        border-color: #263449;
    }
    </style>
    """,
    unsafe_allow_html=True,
)

st.title("Calculadora de interés compuesto de David Sevilla Rivera")

with st.container(border=True):
    first_row = st.columns(3)
    with first_row[0]:
        contribution = st.number_input("Aportación (€)", min_value=0.0, value=300.0, step=50.0, format="%.2f")
    with first_row[1]:
        periodicity = st.selectbox("Periodicidad", ["Semanal", "Mensual", "Trimestral", "Semestral", "Anual"], index=1)
    with first_row[2]:
        timing = st.segmented_control("Momento de la aportación", ["Pospagable", "Prepagable"], default="Pospagable")

    second_row = st.columns(3)
    with second_row[0]:
        growth_percent = st.number_input("Crecimiento/decrecimiento anual (%)", min_value=-99.99, value=0.0, step=0.1, format="%.2f")
    with second_row[1]:
        return_percent = st.number_input("Rentabilidad anual (%)", min_value=-99.99, value=7.0, step=0.1, format="%.2f")
    with second_row[2]:
        years = st.number_input("Plazo (años)", min_value=0.01, max_value=100.0, value=30.0, step=1.0, format="%.2f")

try:
    result = calculate_geometric_contributions(
        contribution=contribution,
        periodicity=periodicity,
        prepayable=timing == "Prepagable",
        growth_rate=growth_percent / 100,
        annual_return=return_percent / 100,
        years=years,
    )
except ValueError as error:
    st.error(str(error))
else:
    first_metric_row = st.columns(3)
    first_metric_row[0].metric("Capital final", format_euros(result.final_balance), border=True)
    first_metric_row[1].metric("Total aportado", format_euros(result.total_contributed), border=True)
    first_metric_row[2].metric("Intereses generados", format_euros(result.profit), border=True)

    periods_per_year = PERIODS_PER_YEAR[periodicity]
    chart_data = [
        {
            "Año": snapshot.period / periods_per_year,
            "Capital": snapshot.balance,
            "Aportado": snapshot.contributed,
            "Capital (€)": format_euros(snapshot.balance),
            "Aportado (€)": format_euros(snapshot.contributed),
        }
        for snapshot in result.history
        if snapshot.period % periods_per_year == 0 or snapshot.period == result.period_count
    ]
    source = alt.Chart(alt.Data(values=chart_data))
    hover = alt.selection_point(
        name="period_hover",
        nearest=True,
        on="pointermove",
        fields=["Año"],
        empty=False,
    )
    x_axis = alt.X("Año:Q", title="Años", axis=alt.Axis(tickMinStep=1, format=".0f", gridColor="#dfe5ec"))
    y_axis = alt.Y("Euros:Q", title="Euros", axis=alt.Axis(format=",.0f", gridColor="#dfe5ec"))
    series = ["Aportado", "Capital"]
    colors = ["#8b5cf6", "#38bdf8"]

    lines = (
        source.transform_fold(series, as_=["Serie", "Euros"])
        .mark_line(strokeWidth=2.5)
        .encode(
            x=x_axis,
            y=y_axis,
            color=alt.Color("Serie:N", title=None, scale=alt.Scale(domain=series, range=colors), legend=alt.Legend(orient="top", direction="horizontal")),
        )
    )
    areas = (
        source.transform_fold(series, as_=["Serie", "Euros"])
        .mark_area(opacity=0.10)
        .encode(
            x=x_axis,
            y=alt.Y("Euros:Q", stack=None),
            color=alt.Color("Serie:N", legend=None, scale=alt.Scale(domain=series, range=colors)),
        )
    )
    hover_points = (
        source.mark_point(opacity=0)
        .encode(
            x=x_axis,
            tooltip=[
                alt.Tooltip("Año:Q", title="Años", format=".0f"),
                alt.Tooltip("Capital (€):N", title="Capital"),
                alt.Tooltip("Aportado (€):N", title="Aportado"),
            ],
        )
        .add_params(hover)
    )
    cursor = (
        source.mark_rule(color="#6b7280", strokeDash=[4, 4])
        .encode(x=x_axis)
        .transform_filter(hover)
    )
    chart = (
        alt.layer(areas, lines, cursor, hover_points)
        .properties(height=380)
        .configure_view(stroke=None)
        .configure_axis(labelColor="#4b5563", titleColor="#374151")
        .configure(background="#ffffff")
    )
    st.altair_chart(chart, width="stretch", theme="streamlit", alt="Evolución anual del capital y de las aportaciones")
