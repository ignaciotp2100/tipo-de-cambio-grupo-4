"""
modelos_pronostico.py — Evaluación fuera de muestra de modelos CLP/USD (H = 6, 12, 24 meses).

Decisiones metodológicas:
- Evaluación estrictamente recursiva (expanding window) sin fuga de información ni
  look-ahead bias: en cada mes t de la ventana de prueba, los modelos se ajustan solo
  con datos estrictamente anteriores a t y las variables macro entran rezagadas (t-1, t-2, t-3).
- Modelos comparados:
  1) Benchmark Ingenuo (Random Walk): pronostica el último nivel observado (y_{t-1}).
  2) SARIMA univariado: modelo autorregresivo sobre la historia del tipo de cambio.
  3) Ridge: regresión lineal regularizada con variables macro nacionales e internacionales
     rezagadas, adecuada para evitar sobreajuste ante colinealidad entre series.
  4) Random Forest: modelo no lineal basado en árboles sobre rezagos macroeconómicos
     para capturar cambios de régimen y relaciones no lineales.
- Métricas reportadas por horizonte (6, 12 y 24 meses): RMSE, MAE y R².

Uso desde la raíz del repositorio:
    python src/modelos_pronostico.py
"""
import argparse
import sqlite3
import sys
import warnings
from pathlib import Path

warnings.filterwarnings("ignore")

import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestRegressor
from sklearn.linear_model import Ridge
from sklearn.metrics import mean_absolute_error, mean_squared_error, r2_score
from sklearn.pipeline import make_pipeline
from sklearn.preprocessing import StandardScaler
from statsmodels.tsa.statespace.sarimax import SARIMAX

try:
    import config
    from ejecutar_consultas import cargar_consultas
except ImportError:
    from src import config  # type: ignore
    from src.ejecutar_consultas import cargar_consultas  # type: ignore

HORIZONTES = [6, 12, 24]
MIN_TRAIN = 60  # Mínimo de meses históricos antes de iniciar la evaluación fuera de muestra


def construir_panel_mensual(db_path: str) -> pd.DataFrame:
    """Construye el panel mensual desde SQLite usando las consultas y transformaciones oficiales."""
    con = sqlite3.connect(db_path)
    consultas = cargar_consultas()
    df_var = pd.read_sql(consultas["variaciones_mensuales"], con)
    con.close()

    df_var["fecha"] = pd.to_datetime(df_var["mes"] + "-01")
    objetivo_nivel = (
        df_var[df_var["id_serie"] == config.OBJETIVO]
        .set_index("fecha")["valor"]
        .sort_index()
        .rename("y_nivel")
    )

    def valor_transf(row):
        t = config.TRANSFORMACION.get(row["id_serie"], "pct")
        if t == "dif":
            return row["dif_12m"]
        if t == "nivel":
            return row["valor"]
        return row["var_12m_pct"]

    df_var["transf"] = df_var.apply(valor_transf, axis=1)
    pivote = df_var.pivot(index="fecha", columns="id_serie", values="transf").sort_index()
    panel = pd.concat([objetivo_nivel, pivote], axis=1).dropna(subset=["y_nivel"])
    return panel.sort_index()


def construir_features(panel: pd.DataFrame, lags: list[int] = [1, 2, 3]) -> pd.DataFrame:
    """Genera rezagos estrictamente pasados para cada predictor y para el objetivo."""
    feats = pd.DataFrame(index=panel.index)
    feats["y_nivel"] = panel["y_nivel"]
    feats["y_lag1"] = panel["y_nivel"].shift(1)
    feats["y_var1m_lag1"] = panel["y_nivel"].pct_change().shift(1)

    exogenas = [c for c in panel.columns if c != "y_nivel"]
    for col in exogenas:
        s = panel[col].ffill()
        for k in lags:
            feats[f"{col}_lag{k}"] = s.shift(k)

    return feats.dropna()


def calcular_metricas(y_true: np.ndarray, y_pred: np.ndarray) -> dict[str, float]:
    rmse = float(np.sqrt(mean_squared_error(y_true, y_pred)))
    mae = float(mean_absolute_error(y_true, y_pred))
    r2 = float(r2_score(y_true, y_pred)) if len(y_true) > 1 else np.nan
    return {"rmse": rmse, "mae": mae, "r2": r2}


def evaluar_horizonte(panel: pd.DataFrame, feats: pd.DataFrame, h: int) -> tuple[list[dict], pd.DataFrame]:
    """Evalúa recursivamente los últimos h meses sin utilizar información futura."""
    indices_eval = feats.index[-h:]
    predicciones = {
        "Benchmark_RW": [],
        "SARIMA": [],
        "Ridge": [],
        "Random_Forest": [],
    }
    reales = []
    feature_cols = [c for c in feats.columns if c != "y_nivel"]

    for fecha_t in indices_eval:
        y_real = float(feats.loc[fecha_t, "y_nivel"])
        reales.append(y_real)

        # 1. Benchmark Ingenuo (Random Walk)
        rw_pred = float(feats.loc[fecha_t, "y_lag1"])
        predicciones["Benchmark_RW"].append(rw_pred)

        hist_nivel = panel.loc[panel.index < fecha_t, "y_nivel"].dropna()
        train_df = feats.loc[feats.index < fecha_t]

        # 2. SARIMA univariado
        if len(hist_nivel) >= MIN_TRAIN:
            try:
                mod_sarima = SARIMAX(
                    hist_nivel,
                    order=(1, 1, 1),
                    seasonal_order=(0, 0, 0, 0),
                    enforce_stationarity=False,
                    enforce_invertibility=False,
                ).fit(disp=False)
                sarima_pred = float(mod_sarima.forecast(steps=1).iloc[0])
            except Exception:
                sarima_pred = rw_pred
        else:
            sarima_pred = rw_pred
        predicciones["SARIMA"].append(sarima_pred)

        # 3. Ridge y 4. Random Forest con rezagos macroeconómicos
        if len(train_df) >= MIN_TRAIN:
            X_train = train_df[feature_cols].fillna(0.0)
            y_train = train_df["y_nivel"]
            x_test = feats.loc[[fecha_t], feature_cols].fillna(0.0)

            ridge = make_pipeline(StandardScaler(), Ridge(alpha=10.0))
            ridge.fit(X_train, y_train)
            predicciones["Ridge"].append(float(ridge.predict(x_test)[0]))

            rf = RandomForestRegressor(n_estimators=200, max_depth=6, random_state=42, n_jobs=-1)
            rf.fit(X_train, y_train)
            predicciones["Random_Forest"].append(float(rf.predict(x_test)[0]))
        else:
            predicciones["Ridge"].append(rw_pred)
            predicciones["Random_Forest"].append(rw_pred)

    y_true_arr = np.array(reales)
    filas_metricas = []
    for modelo, y_hat_list in predicciones.items():
        y_hat_arr = np.array(y_hat_list)
        m = calcular_metricas(y_true_arr, y_hat_arr)
        filas_metricas.append(
            {
                "horizonte_meses": h,
                "modelo": modelo,
                "n_obs_eval": len(y_true_arr),
                "rmse_clp": round(m["rmse"], 2),
                "mae_clp": round(m["mae"], 2),
                "r2": round(m["r2"], 4) if pd.notna(m["r2"]) else np.nan,
            }
        )

    df_preds = pd.DataFrame({"fecha": indices_eval, "horizonte_meses": h, "y_real": reales})
    for modelo, y_hat_list in predicciones.items():
        df_preds[modelo] = y_hat_list

    return filas_metricas, df_preds


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--db", default=str(config.RUTA_DB))
    args = parser.parse_args()

    if not Path(args.db).exists():
        sys.exit(f"No existe la base {args.db}. Ejecute primero python src/carga_db.py")

    panel = construir_panel_mensual(args.db)
    feats = construir_features(panel, lags=[1, 2, 3])

    todas_metricas: list[dict] = []
    todos_pronosticos: list[pd.DataFrame] = []

    for h in HORIZONTES:
        m_h, p_h = evaluar_horizonte(panel, feats, h)
        todas_metricas.extend(m_h)
        todos_pronosticos.append(p_h)

    (config.RAIZ / "reports").mkdir(exist_ok=True)
    df_metricas = pd.DataFrame(todas_metricas)
    df_pron = pd.concat(todos_pronosticos, ignore_index=True)

    ruta_m = config.RAIZ / "reports" / "metricas_pronostico.csv"
    ruta_p = config.RAIZ / "reports" / "pronosticos_fuera_muestra.csv"
    df_metricas.to_csv(ruta_m, index=False, encoding="utf-8")
    df_pron.to_csv(ruta_p, index=False, encoding="utf-8")

    print(df_metricas.to_string(index=False))
    print(f"\nListo: {ruta_m} y {ruta_p}")


if __name__ == "__main__":
    main()