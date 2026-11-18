"""03 · Prototipo del estimador jerárquico y de la regresión, con validación cruzada de 5 pliegues.

Pliegue = hash del hogar (columna fold), así los viajes de un hogar nunca quedan
a la vez en entrenamiento y en prueba.
Produce docs/prototipo_estimador.md y tablas/validacion_*.csv.
"""
import numpy as np
import pandas as pd
from comun import LIMPIO, DOCS, TABLAS, fmt

MINIMO = 30
v = pd.read_csv(LIMPIO / "viajes_bogota.csv", dtype={"zat_ori": str, "zat_des": str, "upl_ori": str, "upl_des": str})
v = v[v["excluido_motivo"].isna()].reset_index(drop=True)
NIVELES = [["utam_ori", "utam_des", "modo_grupo", "franja"], ["upl_ori", "upl_des", "modo_grupo", "franja"],
           ["upl_ori", "modo_grupo", "franja", "rango_dist"], ["modo_grupo", "franja", "rango_dist"],
           ["modo_grupo", "rango_dist"]]
BASE = ["modo_grupo", "franja"]


def stats(df, cols):
    g = df.groupby(cols)["duracion_min"]
    return pd.concat([g.size().rename("n"), g.quantile(0.1).rename("p10"),
                      g.median().rename("p50"), g.quantile(0.9).rename("p90")], axis=1).reset_index()


def jerarquico(tr, te, minimo=MINIMO):
    out = pd.DataFrame({"p10": np.nan, "p50": np.nan, "p90": np.nan, "nivel": np.nan, "n": np.nan}, index=te.index)
    for k, cols in enumerate(NIVELES, start=1):
        s = te[cols].merge(stats(tr, cols), on=cols, how="left").set_index(te.index)
        usar = out["nivel"].isna() & (s["n"] >= minimo)
        out.loc[usar, ["p10", "p50", "p90", "n"]] = s.loc[usar, ["p10", "p50", "p90", "n"]]
        out.loc[usar, "nivel"] = k
    return out


def base(tr, te):
    s = te[BASE].merge(stats(tr, BASE), on=BASE, how="left").set_index(te.index)
    return s[["p10", "p50", "p90"]]


def diseno(df, cats):
    x = [np.ones(len(df)), np.log(df["distancia_km"].clip(lower=0.1))]
    for c, niveles in cats.items():
        for lv in niveles[1:]:
            x.append((df[c] == lv).to_numpy(float))
    ld = np.log(df["distancia_km"].clip(lower=0.1)).to_numpy()
    for lv in cats["modo_grupo"][1:]:                       # pendiente de distancia propia de cada modo
        x.append((df["modo_grupo"] == lv).to_numpy(float) * ld)
    return np.column_stack(x)


def regresion(tr, te):
    cats = {c: sorted(tr[c].dropna().unique()) for c in ["modo_grupo", "franja", "upl_ori", "upl_des"]}
    X, y = diseno(tr, cats), np.log(tr["duracion_min"].to_numpy())
    beta, *_ = np.linalg.lstsq(X, y, rcond=None)
    res = pd.Series(y - X @ beta, index=tr.index)
    q = res.groupby(tr["modo_grupo"]).quantile([0.1, 0.5, 0.9]).unstack()   # intervalo por modo
    pred = diseno(te, cats) @ beta
    qq = q.reindex(te["modo_grupo"]).to_numpy()
    return pd.DataFrame({"p10": np.exp(pred + qq[:, 0]), "p50": np.exp(pred + qq[:, 1]),
                         "p90": np.exp(pred + qq[:, 2])}, index=te.index)


preds = []
for f in range(5):
    tr, te = v[v["fold"] != f], v[v["fold"] == f]
    for nombre, p in [("jerarquico", jerarquico(tr, te)), ("linea_base", base(tr, te)), ("regresion", regresion(tr, te))]:
        p = p.copy(); p["modelo"] = nombre; p["fold"] = f
        p[["duracion_min", "modo_grupo", "franja"]] = te[["duracion_min", "modo_grupo", "franja"]]
        preds.append(p)
P = pd.concat(preds)
P["err"] = (P["p50"] - P["duracion_min"]).abs()
P["cubre"] = (P["duracion_min"] >= P["p10"]) & (P["duracion_min"] <= P["p90"])
P["ancho"] = P["p90"] - P["p10"]


def resumen(df, por):
    g = df.groupby(por)
    return pd.DataFrame({"viajes": g.size(), "error_abs_medio": g["err"].mean(), "error_abs_mediano": g["err"].median(),
                         "cobertura": g["cubre"].mean(), "ancho_mediano": g["ancho"].median()}).round(3)


r_mod = resumen(P, "modelo")
r_modo = resumen(P, ["modo_grupo", "modelo"]).reset_index()
r_niv = resumen(P[P["modelo"] == "jerarquico"], "nivel")
r_mod.to_csv(TABLAS / "validacion_por_modelo.csv"); r_modo.to_csv(TABLAS / "validacion_por_modo.csv", index=False)
r_niv.to_csv(TABLAS / "validacion_jerarquico_por_nivel.csv")

# El mejor de los dos por modo, comparando el error absoluto mediano
cmp = r_modo.pivot(index="modo_grupo", columns="modelo", values="error_abs_mediano")
cob = r_modo.pivot(index="modo_grupo", columns="modelo", values="cobertura")

md = ["# Prototipo del estimador: validación cruzada de 5 pliegues", "",
      f"Base: {fmt(len(v))} viajes limpios dentro de Bogotá. Pliegues por hogar. Mínimo del jerárquico: {MINIMO} viajes.", "",
      "Modelos: **línea base** (mediana por modo y franja); **jerárquico** (cinco niveles del plan); **regresión** "
      "(log de la duración sobre log de la distancia, modo, franja y efectos fijos de UPL de origen y destino, con una pendiente de distancia por modo; "
      "el intervalo sale de los percentiles 10 y 90 de los residuos de cada modo).", "",
      "## Resultado general", "",
      "| Modelo | Error absoluto medio (min) | Error absoluto mediano (min) | Cobertura P10-P90 | Ancho mediano del intervalo (min) |",
      "| --- | --- | --- | --- | --- |"]
for m, r in r_mod.iterrows():
    md.append(f"| {m} | {fmt(r.error_abs_medio, 1)} | {fmt(r.error_abs_mediano, 1)} | {fmt(100*r.cobertura, 1)} % | {fmt(r.ancho_mediano, 1)} |")
md += ["", "## Error absoluto mediano por modo (minutos)", "",
       "| Modo | Línea base | Jerárquico | Regresión | Cobertura jerárquico | Cobertura regresión |", "| --- | --- | --- | --- | --- | --- |"]
for g, r in cmp.iterrows():
    md.append(f"| {g} | {fmt(r.linea_base, 1)} | {fmt(r.jerarquico, 1)} | {fmt(r.regresion, 1)} | "
              f"{fmt(100*cob.loc[g, 'jerarquico'])} % | {fmt(100*cob.loc[g, 'regresion'])} % |")
md += ["", "## Jerárquico por nivel usado", "",
       "| Nivel | Viajes de prueba | Error absoluto mediano (min) | Cobertura |", "| --- | --- | --- | --- |"]
for k, r in r_niv.iterrows():
    md.append(f"| {int(k)} | {fmt(r.viajes)} | {fmt(r.error_abs_mediano, 1)} | {fmt(100*r.cobertura, 1)} % |")
j, rg = r_mod.loc["jerarquico"], r_mod.loc["regresion"]
dif = abs(j.error_abs_mediano - rg.error_abs_mediano)
m5 = (v["duracion_min"] % 5 == 0).mean()
md += ["", "## Lectura", "",
       (f"- Jerárquico y regresión empatan en la práctica (error absoluto mediano {fmt(j.error_abs_mediano, 1)} y {fmt(rg.error_abs_mediano, 1)} minutos): "
        "el jerárquico sigue como principal, como dice el plan, y la regresión queda como comparación." if dif < 1 else
        f"- Diferencia de {fmt(dif, 1)} minutos en el error absoluto mediano entre jerárquico y regresión: revisar cuál queda como principal."),
       f"- Ambos mejoran la línea base en unos {fmt(r_mod.loc['linea_base'].error_abs_mediano - min(j.error_abs_mediano, rg.error_abs_mediano))} minutos de error mediano.",
       f"- Cobertura: jerárquico {fmt(100*j.cobertura, 1)} %, regresión {fmt(100*rg.cobertura, 1)} % (meta 80 % ± 10).",
       f"- El {fmt(100*m5)} % de las duraciones declaradas es múltiplo de 5 minutos; ese redondeo pone un piso al error que ningún modelo puede bajar.",
       "- Es un prototipo para decidir rápido: la Persona 3 debe revisarlo, agregar pruebas unitarias y repetirlo con mínimos de 20 y 50."]
(DOCS / "prototipo_estimador.md").write_text("\n".join(md), encoding="utf-8")
print("\n".join(md))
