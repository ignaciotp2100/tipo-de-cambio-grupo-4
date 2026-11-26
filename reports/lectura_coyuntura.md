# Lectura de coyuntura (borrador generado desde la base)

**Periodo analizado:** 2010-01 a 2026-10. Cifras desde `sql/03_consultas_hito2.sql`.

## 1. Donde esta el dolar
- Ultimo promedio mensual (2026-10): **982 CLP/USD**; variacion en 12 meses: **2.97 %**.
- Maximo del periodo: 1,001 (2025-01); minimo: 463 (2011-07).
- COMPLETAR: que episodios explican maximos y minimos.

## 2. Mecanismos (correlaciones, mismo mes)
| Mecanismo | Correlacion | Signo esperado |
|---|---|---|
| Cobre vs dolar (var. interanual) | -0.67 | negativo |
| Diferencial TPM-Fed vs dolar (niveles) | -0.25 | negativo |
| VIX vs dolar (var. interanual) | 0.41 | positivo |
- COMPLETAR: coincide cada signo con la teoria? Correlacion no es causalidad ni capacidad predictiva.

## 3. Que variables se adelantan al dolar
Mayor correlacion absoluta con algun rezago: **Dólar global (índice amplio), Precio del cobre refinado BML, Exportaciones de bienes** (detalle en `reports/correlaciones_rezagadas.csv`).
- COMPLETAR: interpretacion para los horizontes de proyeccion.
