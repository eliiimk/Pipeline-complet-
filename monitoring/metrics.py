from prometheus_client import Counter, Gauge, start_http_server

CONNECTOR_RUNS = Counter(
    "pipeline_connector_runs_total",
    "Nombre d'exécutions des connecteurs",
    ["connector", "status"],
)
CONNECTOR_ROWS = Counter(
    "pipeline_connector_rows_total",
    "Nombre de lignes récupérées ou fusionnées",
    ["connector", "stage"],
)
VALIDATION_REJECTS = Counter(
    "pipeline_validation_rejects_total",
    "Nombre de lignes rejetées par raison",
    ["source", "reason"],
)
DATA_FRESHNESS_SECONDS = Gauge(
    "pipeline_data_freshness_seconds",
    "Âge de la dernière donnée ingérée en secondes",
    ["connector"],
)


def start_metrics_server(port: int = 8000) -> None:
    start_http_server(port)
