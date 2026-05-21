import pandas as pd
import dash
from dash import dcc, html, Input, Output, dash_table
import plotly.express as px

# =============================
# CARGA Y TRANSFORMACIÓN DE DATOS
# =============================
archivo = "COSTO_ENERGIA_BAJIO.xlsx"
raw = pd.read_excel(archivo, header=None, engine="openpyxl")

# Estados/municipios
estados = raw.iloc[5:, 0].reset_index(drop=True)

# Construcción de columnas dinámicas
registros = []

for col in range(1, raw.shape[1], 3):
    anio = raw.iloc[2, col]
    mes = raw.iloc[3, col]

    for offset in range(3):
        if col + offset >= raw.shape[1]:
            continue

        indicador = raw.iloc[4, col + offset]

        for fila in range(5, raw.shape[0]):
            registros.append({
                "estado": raw.iloc[fila, 0],
                "anio": str(anio),
                "mes": str(mes),
                "indicador": str(indicador),
                "valor": pd.to_numeric(
                    raw.iloc[fila, col + offset],
                    errors="coerce"
                )
            })

# DataFrame limpio
df = pd.DataFrame(registros)
df.dropna(subset=["valor"], inplace=True)

# Orden de meses
orden_meses = [
    "Enero", "Febrero", "Marzo", "Abril",
    "Mayo", "Junio", "Julio", "Agosto",
    "Septiembre", "Octubre", "Noviembre", "Diciembre"
]

df["mes"] = pd.Categorical(
    df["mes"],
    categories=orden_meses,
    ordered=True
)

# =============================
# DASH APP
# =============================
app = dash.Dash(__name__)
app.title = "Dashboard Costos Energía Bajío"

app.layout = html.Div([

    html.H1(
        "Dashboard Comparativo de Costos de Energía Industrial",
        style={"textAlign": "center"}
    ),

    html.H4(
        "Región Bajío | Pesos por 100 KW",
        style={
            "textAlign": "center",
            "color": "gray"
        }
    ),

    html.Div([

        dcc.Dropdown(
            id="estado-filter",
            options=[{"label": "Todos", "value": "Todos"}] +
                    [{"label": e, "value": e}
                     for e in sorted(df["estado"].unique())],
            value="Todos",
            clearable=False
        ),

        dcc.Dropdown(
            id="anio-filter",
            options=[{"label": "Todos", "value": "Todos"}] +
                    [{"label": a, "value": a}
                     for a in sorted(df["anio"].unique())],
            value="Todos",
            clearable=False
        ),

        dcc.Dropdown(
            id="indicador-filter",
            options=[{"label": "Todos", "value": "Todos"}] +
                    [{"label": i, "value": i}
                     for i in sorted(df["indicador"].unique())],
            value="Todos",
            clearable=False
        ),

        dcc.Dropdown(
            id="grafica-filter",
            options=[
                {"label": "Barras por Estado", "value": "barras"},
                {"label": "Evolución Anual", "value": "linea"},
                {"label": "Comparación Mensual", "value": "mensual"},
                {"label": "Distribución por Indicador", "value": "box"}
            ],
            value="barras",
            clearable=False
        )

    ], style={
        "display": "grid",
        "gridTemplateColumns": "repeat(4, 1fr)",
        "gap": "10px",
        "margin": "20px"
    }),

    html.Div(
        id="metricas",
        style={
            "display": "flex",
            "justifyContent": "space-around",
            "marginBottom": "20px"
        }
    ),

    dcc.Graph(id="grafica-principal"),

    html.H3("Tabla Comparativa"),

    dash_table.DataTable(
        id="tabla-datos",
        page_size=15,
        style_table={"overflowX": "auto"},
        style_cell={"textAlign": "center"},
        style_header={"fontWeight": "bold"}
    )

])

# =============================
# CALLBACK
# =============================
@app.callback(
    Output("metricas", "children"),
    Output("grafica-principal", "figure"),
    Output("tabla-datos", "data"),
    Output("tabla-datos", "columns"),
    Input("estado-filter", "value"),
    Input("anio-filter", "value"),
    Input("indicador-filter", "value"),
    Input("grafica-filter", "value")
)

def actualizar_dashboard(
    estado,
    anio,
    indicador,
    tipo_grafica
):

    dff = df.copy()

    if estado != "Todos":
        dff = dff[dff["estado"] == estado]

    if anio != "Todos":
        dff = dff[dff["anio"] == anio]

    if indicador != "Todos":
        dff = dff[dff["indicador"] == indicador]

    # =============================
    # MÉTRICAS
    # =============================
    promedio = round(dff["valor"].mean(), 4)
    maximo = round(dff["valor"].max(), 4)
    minimo = round(dff["valor"].min(), 4)
    observaciones = len(dff)

    metricas = []

    for titulo, valor in [
        ("Promedio", promedio),
        ("Máximo", maximo),
        ("Mínimo", minimo),
        ("Observaciones", observaciones)
    ]:

        metricas.append(

            html.Div([

                html.H4(titulo),
                html.H2(valor)

            ], style={

                "border": "1px solid #ccc",
                "padding": "15px",
                "borderRadius": "10px",
                "width": "22%",
                "textAlign": "center",
                "boxShadow": "2px 2px 5px rgba(0,0,0,0.1)"

            })

        )

    # =============================
    # GRÁFICAS
    # =============================
    if tipo_grafica == "barras":

        tabla = dff.groupby(
            ["estado", "indicador"],
            as_index=False,
            observed=False
        )["valor"].mean()

        fig = px.bar(
            tabla,
            x="estado",
            y="valor",
            color="indicador",
            barmode="group",
            title="Promedio de Costos por Estado"
        )

    elif tipo_grafica == "linea":

        tabla = dff.groupby(
            ["anio", "estado"],
            as_index=False,
            observed=False
        )["valor"].mean()

        fig = px.line(
            tabla,
            x="anio",
            y="valor",
            color="estado",
            markers=True,
            title="Evolución Promedio por Año"
        )

    elif tipo_grafica == "mensual":

        tabla = dff.groupby(
            ["mes", "estado"],
            as_index=False,
            observed=False
        )["valor"].mean()

        fig = px.bar(
            tabla,
            x="mes",
            y="valor",
            color="estado",
            barmode="group",
            title="Comparación Mensual"
        )

    else:

        fig = px.box(
            dff,
            x="indicador",
            y="valor",
            color="indicador",
            title="Distribución por Indicador"
        )

    # =============================
    # TABLA
    # =============================
    tabla_datos = dff.sort_values(["anio", "mes"])

    return (
        metricas,
        fig,
        tabla_datos.to_dict("records"),
        [{"name": c, "id": c} for c in tabla_datos.columns]
    )

# =============================
# EJECUCIÓN
# =============================
if __name__ == "__main__":
    app.run(host="0.0.0.0", port=10000)
