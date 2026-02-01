from dash import html, dcc

def create_layout():
    return html.Div(className="page", children=[

        html.H1("EV Semantic Integrity Monitor"),
        html.P("Vehicle Domain Controller · SOC View"),

        html.Div(className="kpi-row", children=[
            kpi("Total ECUs", "total-ecus"),
            kpi("Anomalous ECUs", "anomalous-ecus"),
            kpi("Last Anomaly", "last-anomaly-time"),
        ]),

        html.Div(className="graph-row", children=[
            dcc.Graph(id="anomaly-trend"),
            dcc.Graph(id="violation-rate"),
        ]),

        html.H3("Active Semantic Alerts"),
        html.Div(id="alerts-list"),

        html.H3("AI Vehicle Advisory"),
        html.Pre(id="ai-analysis"),

        dcc.Interval(id="refresh", interval=2000),
    ])

def kpi(title, id_):
    return html.Div(className="kpi-card", children=[
        html.Div(title),
        html.Div(id=id_)
    ])
