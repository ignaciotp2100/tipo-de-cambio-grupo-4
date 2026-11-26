# Lectura de coyuntura (borrador generado desde la base)

**Periodo analizado:** 2010-01 a 2026-10. Cifras desde `sql/03_consultas_hito2.sql`.

## 1. Donde esta el dolar
- Ultimo promedio mensual (2026-10): **982 CLP/USD**; variacion en 12 meses: **2.97 %**.
- Maximo del periodo: 1,001 (2025-01); minimo: 463 (2011-07).
- Lectura de los episodios: El mínimo de julio de 2011 coincide con el auge del súper-ciclo del cobre y la debilidad global del dólar tras la crisis financiera global. En contraste, el máximo de enero de 2025 (1.001 CLP/USD) y el nivel cercano a los 982 CLP/USD en octubre de 2026 reflejan un régimen cambiario más alto tras los choques internos de 2019–2022, notando un entorno internacional de tasas de interés más restrictivas y la fortaleza del dólar global.

## 2. Mecanismos (correlaciones, mismo mes)
| Mecanismo | Correlacion | Signo esperado | evaluación frente a la teoría
|---|---|---|
| Cobre vs dolar (var. interanual) | -0.67 | negativo | coincide con la teoría al ver que al mayor precio del cobre, mejor son los términos de intercambio y fortalecen el peso.
| Diferencial TPM-Fed vs dolar (niveles) | -0.25 | negativo |  coincide con la teoría, pues un diferencial menor reduce el atractivo relativo en pesos en comparacion al dólar.
| VIX vs dolar (var. interanual) | 0.41 | positivo | mayor volatilidad financiera global impulsa refugio en dólares, coincide con la teoria planteada
| Diferencial TPM–Fed vs. dólar (niveles) | -0.25 | negativo | coincide con la teoría, pues un diferencial menor reduce el atractivo relativo en pesos en comparacion al dólar.
| Dólar global (`DTWEXBGS`, var. % a/a) | +0,73 | positivo | Coincide con la teoría, con una mayor fortaleza multilateral del USD se traspasa al CLP/USD. 

## 3. Que variables se adelantan al dolar
Mayor correlacion absoluta con algun rezago: **Dólar global (índice amplio), Precio del cobre refinado BML, Exportaciones de bienes** (detalle en `reports/correlaciones_rezagadas.csv`).
El dólar global  y el cobre entregan señales rapidas en el corto plazo, pero las exportaciones y la balanza comercial reflejan desfases más largos que se pueden asociar a flujos y liquidación del comercio exterior.
