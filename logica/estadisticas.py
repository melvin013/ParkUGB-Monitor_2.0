"""Estadísticas del historial de ocupación."""
import pandas as pd


def a_dataframe(filas):
    if not filas:
        return pd.DataFrame(columns=["hora", "ocupados", "total", "pct"])
    df = pd.DataFrame(filas)
    df["hora"] = pd.to_datetime(df["hora"])
    df["pct"] = (df["ocupados"] / df["total"] * 100).round(1)
    return df.sort_values("hora").reset_index(drop=True)


def ocupacion_por_hora(df):
    if df.empty:
        return pd.Series(dtype=float)
    return df.groupby(df["hora"].dt.hour)["pct"].mean().round(1)


def hora_pico(df):
    por_hora = ocupacion_por_hora(df)
    if por_hora.empty:
        return None
    h = int(por_hora.idxmax())
    return h, float(por_hora.max())
