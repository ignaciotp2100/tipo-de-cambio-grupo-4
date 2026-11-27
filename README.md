# Monitor de Coyuntura: proyección del tipo de cambio CLP/USD

Ciencia de Datos para Economía · Escuela de Ingeniería Comercial, UDP
**Integrantes:** Carla Arias · Ignacio Toledo · Tahiris Carrillo
**Repositorio:** https://github.com/ignaciotp2100/tipo-de-cambio-grupo-4


## 1. Descripción

* **Variable objetivo:** tipo de cambio observado (CLP por USD), Banco Central de Chile (`F073.TCO.PRE.Z.D`).
* **Pregunta de proyección:** ¿en qué medida incorporar variables económicas nacionales e internacionales mejora la
proyección del tipo de cambio frente a un modelo basado solo en su historia? (muestras de 6, 12 y 24 meses).
* **Estado (Hito 3):** extracción de datos desde APIs, base de datos relacional poblada, consultas SQL, estimación y evaluación de modelos de pronóstico y desarrollo de un dashboard reproducible en Python.


## 2. Requisitos

* Python 3.10 o superior.
* Git.
* Credenciales de las API del Banco Central de Chile y FRED.
  
Crear un entorno virtual desde la raíz del repositorio:
```bash
python -m venv .venv
```

Activar el entorno virtual según el sistema operativo:
- Windows (PowerShell):
```powershell
.\.venv\Scripts\Activate.ps1
```
- Windows (Git Bash):
```bash
source .venv/Scripts/activate
```
- Linux o macOS:
 ```bash
source .venv/bin/activate
```

Instalar las dependencias necesarias
```bash
python -m pip install -r requirements.txt
```


## 3. Credenciales

Cada integrante debe crear su propio archivo .env a partir de .env.example y completar las credenciales necesarias para acceder al APIs.

* Banco Central de Chile: https://si3.bcentral.cl/Siete/es/Siete/API
* FRED: https://fred.stlouisfed.org/docs/api/api\_key.html
  
El archivo .env debe mantenerse local y no debe subirse al repositorio.

Utilizar .env.example como plantilla, sin incluir claves reales ni credenciales personales.

## 4. Reproducción 
Ejecutar los siguientes comandos desde la raíz del repositorio, con el entorno virtual activado.

* 1) Verificar el catálogo de series:
```bash
python src/verificar_catalogo.py
```

* 2) Cargar la base de datos:

La carga utiliza como fecha de corte el día de ejecución si no se especifica
--hasta. Para reproducir una carga con una fecha determinada, se debe indicar
explícitamente.
```bash
python src/carga_db.py
```

Para utilizar una fecha de corte específica:
```bash
python src/carga_db.py --hasta AAAA-MM-DD
```

La carga debe realizarse sin la opción --demo. Se espera una
confirmación [OK] por serie y ningún [ERROR]

* 3) Verificar la integridad de la base de datos:
```bash
python src/verificar_base.py
```

Para verificar la base hasta una fecha específica:
```bash
python src/verificar_base.py --hasta AAAA-MM-DD
```

* 4) Ejecutar las consultas SQL:
```bash
python src/ejecutar_consultas.py
```

**La fecha de corte corresponde al día de ejecución de la carga, salvo que se indique lo contrario mediante --hasta. La base de datos se genera localmente y no se incluye en el repositorio**

### 5) Generar los resultados de los modelos de pronóstico

Ejecutar el script de modelos para generar las métricas y los pronósticos
fuera de muestra:

```bash
python src/modelos_pronostico.py
```

Los resultados se guardan en la carpeta `reports/`:

- `metricas_pronostico.csv`: métricas de evaluación de los modelos.
- `pronosticos_fuera_muestra.csv`: valores observados y pronosticados
  para las ventanas de evaluación de 6, 12 y 24 meses.

### 6) Generar el dashboard en Python

Una vez cargada la base de datos y generados los resultados de los modelos,
ejecutar:

```bash
python src/dashboard.py
```

El dashboard utiliza los datos de la base SQLite y los resultados
de evaluación de los modelos.

La imagen se genera automáticamente en:

```text
figures/dashboard_hito3.png
```

No es necesario crear ni modificar manualmente la imagen.
Para actualizarla, basta con volver a ejecutar el script.


## 5. Estructura del proyecto
* src/config.py: catálogo de 14 series y sus razones económicas.
* src/extraccion.py: descarga de datos desde las APIs del Banco Central
  de Chile y FRED.
* src/carga_db.py: creación y carga de la base SQLite.
* src/verificar_catalogo.py: comprobación del catálogo contra las APIs.
* src/verificar_base.py: revisión de la integridad de la base de datos.
* src/ejecutar_consultas.py: ejecución de las consultas SQL del Hito 2.
* src/analisis_coyuntura.py: análisis, gráficos e informe opcionales.
* sql/01_esquema.sql: definición de las tablas temas, series y observaciones.
* sql/03_consultas_hito2.sql: consultas con JOIN, GROUP BY y funciones de
  ventana con PARTITION BY.
* src/modelos_pronostico.py: estimación y evaluación de los modelos de pronóstico.
* src/dashboard.py: generación del dashboard en Python a partir de SQLite y
  los resultados de pronóstico.
* reports/metricas_pronostico.csv: métricas de evaluación de los modelos.
* reports/pronosticos_fuera_muestra.csv: resultados de pronósticos fuera de muestra.
*figures/dashboard_hito3.png: dashboard generado automáticamente.
  

## 6. Base de datos

Tres tablas relacionadas (`sql/01_esquema.sql`): `temas` (clave `id_tema`), `series` (clave `id_serie` = código en la API,
con `id_tema` foráneo) y `observaciones` (clave compuesta `id_serie, fecha`, con `id_serie` foráneo).


## 7. Catálogo de series (14)

|Tema|Series|Fuente|
|-|-|-|
|Sector externo|Tipo de cambio (objetivo), cobre, petróleo WTI, exportaciones, balanza comercial|BCCh, FRED|
|Política monetaria|TPM, Fed Funds, bono EE.UU. 10 años|BCCh, FRED|
|Actividad|Imacec|BCCh|
|Precios|IPC Chile (variación mensual)|BCCh|
|Internacional|Dólar global, VIX, S\&P 500, IPC EE.UU.|FRED|

La razón económica y el signo esperado de cada serie están en `src/config.py` (diccionario `RAZON`).
El tema *Mercado laboral* queda sin series a propósito: no hay un canal directo hacia el tipo de cambio.


## 8. Decisiones y limitaciones

* **Mensualización en SQL:** las series diarias se promedian por mes con `GROUP BY`; la variación a 12 meses usa
`LAG(valor, 12) OVER (PARTITION BY id_serie ORDER BY mes)`: la partición evita mezclar series y el 12 equivale a un año
. Solo se reporta si existe el mismo mes del año anterior (sin huecos).
* **Transformaciones:** niveles/índices en variación % interanual; tasas en diferencia en puntos porcentuales.
* **Rezagos de publicación:** Imacec (~35 días), IPC y comercio exterior (~8 días) se publican con retraso; en la fase de
pronóstico se usará solo la información disponible a cada fecha (sin *look-ahead bias*).
* **S&P 500:** FRED entrega ~10 años de historia por licencia (excepción al mínimo de 10 años).
* **Banco Mundial:** se eliminó de las fuentes respecto del Hito 1 porque ninguna serie lo justificaba.
* **Importaciones:** se reemplazan por la balanza comercial (exportaciones − importaciones) para evitar redundancia.
