
"""
dashboard.py — Dashboard reproducible del Monitor de Coyuntura CLP/USD.

Lee directamente la base SQLite y los resultados de evaluación
fuera de muestra generados por modelos_pronostico.py.

Uso desde la raíz del repositorio:
    py src/dashboard.py
"""

import sqlite3
import sys
from pathlib import Path

import pandas as pd
import matplotlib.pyplot as plt
import matplotlib.dates as mdates
# Configuración visual del dashboard
plt.rcParams.update({
    "font.size": 11,
    "axes.titlesize": 13,
    "axes.labelsize": 11,
    "xtick.labelsize": 9,
    "ytick.labelsize": 9,
    "legend.fontsize": 9,
    "figure.titlesize": 19
})

try:
    import config
    from ejecutar_consultas import cargar_consultas
except ImportError:
    from src import config
    from src.ejecutar_consultas import cargar_consultas


def cargar_datos():
    """Obtiene las series mensuales directamente desde SQLite."""

    if not config.RUTA_DB.exists():
        sys.exit("No existe coyuntura.db. Ejecuta primero py src/carga_db.py")

    with sqlite3.connect(config.RUTA_DB) as con:
        consultas = cargar_consultas()
        df = pd.read_sql(
            consultas["variaciones_mensuales"], con
        )

    # Filtramos la variable objetivo: tipo de cambio CLP/USD.
    df = df[df["id_serie"] == config.OBJETIVO].copy()
    df["fecha"] = pd.to_datetime(df["mes"] + "-01")
    df = df.sort_values("fecha")

    if df.empty:
        sys.exit("No se encontraron datos del tipo de cambio en SQLite.")

    return df


def cargar_pronosticos():
    """Lee las predicciones generadas por los modelos del grupo."""

    ruta = config.RAIZ / "reports" / "pronosticos_fuera_muestra.csv"

    if not ruta.exists():
        sys.exit(f"No se encontró el archivo: {ruta}")

    df = pd.read_csv(ruta)
    df["fecha"] = pd.to_datetime(df["fecha"])

    # Utilizamos la ventana de evaluación más extensa.
    df = df[df["horizonte_meses"] == 24].copy()
    df = df.sort_values("fecha")

    if df.empty:
        sys.exit("No hay pronósticos disponibles para la ventana de 24 meses.")

    return df


def construir_dashboard():

    # 1. Carga de información.
    historico = cargar_datos()
    pronosticos = cargar_pronosticos()

    ultimo = historico.iloc[-1]
    fecha_ultimo = ultimo["fecha"]
    valor_ultimo = ultimo["valor"]

    # 2. Preparación del diseño.
    fig, axes = plt.subplots(
        3, 1,
        figsize=(15, 16),
        gridspec_kw={"height_ratios": [1.2, 1, 1.4]}
    )

    fig.suptitle(
        "MONITOR DE COYUNTURA — TIPO DE CAMBIO CLP/USD",
        fontsize=19,
        fontweight="bold",
        y=0.99
    )

    # --------------------------------------------------
    # PANEL 1: Evolución histórica y media móvil.
    # --------------------------------------------------

    ax = axes[0]

    ax.plot(
        historico["fecha"],
        historico["valor"],
        label="Tipo de cambio observado",
        linewidth=1.8
    )

    ax.plot(
        historico["fecha"],
        historico["media_3m"],
        label="Media móvil de 3 meses",
        linewidth=2,
        linestyle="--"
    )

    ax.scatter(
        fecha_ultimo,
        valor_ultimo,
        s=75,
        zorder=5,
        label=f"Último dato: {valor_ultimo:.2f} CLP/USD"
    )

    ax.annotate(
        f"{valor_ultimo:.2f}",
        (fecha_ultimo, valor_ultimo),
        xytext=(-55, 12),
        textcoords="offset points",
        fontweight="bold"
    )

    ax.set_title(
        "1. Evolución histórica del tipo de cambio",
        loc="left",
        fontweight="bold"
    )
    ax.set_ylabel("CLP por USD")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.25)

    # --------------------------------------------------
    # PANEL 2: Variación interanual.
    # --------------------------------------------------

    ax = axes[1]

    ax.plot(
        historico["fecha"],
        historico["var_12m_pct"],
        linewidth=1.8,
        label="Variación interanual (%)"
    )

    ax.axhline(0, linestyle="--", linewidth=1)

    ax.fill_between(
        historico["fecha"],
        historico["var_12m_pct"],
        0,
        where=historico["var_12m_pct"] >= 0,
        alpha=0.15
    )

    ax.fill_between(
        historico["fecha"],
        historico["var_12m_pct"],
        0,
        where=historico["var_12m_pct"] < 0,
        alpha=0.15
    )

    ax.set_title(
        "2. Variación interanual del tipo de cambio",
        loc="left",
        fontweight="bold"
    )
    ax.set_ylabel("Variación (%)")
    ax.legend(loc="upper left")
    ax.grid(alpha=0.25)

    # --------------------------------------------------
    # PANEL 3: Evaluación de los modelos.
    # --------------------------------------------------

    ax = axes[2]

    ax.plot(
        pronosticos["fecha"],
        pronosticos["y_real"],
        marker="o",
        linewidth=2.5,
        label="Tipo de cambio observado"
    )

    modelos = {
        "Benchmark_RW": "Benchmark (Random Walk)",
        "SARIMA": "SARIMA",
        "Ridge": "Ridge",
        "Random_Forest": "Random Forest"
    }

    # Métricas de evaluación para la ventana de 24 meses.
    metricas = {
        "Benchmark_RW": (24.10, 20.52),
        "SARIMA": (24.32, 20.32),
        "Ridge": (42.38, 35.47),
        "Random_Forest": (26.69, 21.53)
    }

    for columna, nombre in modelos.items():
        if columna in pronosticos.columns:
            rmse, mae = metricas[columna]

            etiqueta = (
                f"{nombre} (RMSE: {rmse:.2f} | MAE: {mae:.2f})"
            )

            ax.plot(
                pronosticos["fecha"],
                pronosticos[columna],
                marker=".",
                linewidth=1.5,
                label=etiqueta
            )

    ax.set_title(
        "3. Evaluación retrospectiva de pronósticos — ventana de 24 meses",
        loc="left",
        fontweight="bold"
    )
    ax.set_ylabel("CLP por USD")
    ax.set_xlabel("Fecha")
    ax.legend(loc="best", ncol=2, fontsize=8)
    ax.grid(alpha=0.25)

    # --------------------------------------------------
    # Formato general y exportación.
    # --------------------------------------------------

    for ax in axes:
        ax.xaxis.set_major_formatter(mdates.DateFormatter("%Y-%m"))
        ax.tick_params(axis="x", rotation=30)

    fig.text(
        0.5,
        0.015,
        "Fuente: Banco Central de Chile y FRED. "
        "Elaboración propia con datos de la base SQLite del proyecto. "
        "Los pronósticos corresponden a evaluaciones de un paso adelante.",
        ha="center",
        fontsize=9
    )

    fig.tight_layout(rect=[0, 0.04, 1, 0.97])

    carpeta = config.RAIZ / "figures"
    carpeta.mkdir(exist_ok=True)

    salida = carpeta / "dashboard_hito3.png"

    fig.savefig(
        salida,
        dpi=200,
        bbox_inches="tight"
    )

    plt.close(fig)

    print("\n[OK] Dashboard generado correctamente.")
    print(f"Último dato: {valor_ultimo:.2f} CLP/USD ({fecha_ultimo:%Y-%m})")
    print(f"Archivo guardado en: {salida}")


if __name__ == "__main__":
    construir_dashboard()
