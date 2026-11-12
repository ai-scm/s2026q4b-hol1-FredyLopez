# Taller HandsOnLab1 – Pipeline de datos en AWS

**Autor:** Fredy López

## 1\. Descripción del proyecto

Este proyecto implementa un pipeline de procesamiento y consulta de datos utilizando servicios de Amazon Web Services (AWS).

El objetivo es procesar un archivo CSV almacenado en Amazon S3, transformar cada uno de sus registros en archivos JSON independientes mediante una función AWS Lambda, catalogar los datos utilizando AWS Glue y finalmente realizar consultas SQL con Amazon Athena.

La solución permite demostrar un flujo básico de procesamiento de datos y los conceptos fundamentales de un Data Lake en AWS.

## 2\. Arquitectura de la solución

El pipeline implementado sigue el siguiente flujo:

![Architecture](./imagenes/hold1-architecture.png)

### Servicios utilizados

| Servicio | Función |
| --- | --- |
| Amazon S3 | Almacenamiento de archivos CSV y JSON. |
| AWS Lambda | Procesamiento y transformación del CSV. |
| AWS IAM | Administración de permisos de acceso. |
| AWS Glue Crawler | Descubrimiento automático de la estructura de los JSON. |
| AWS Glue Data Catalog | Almacenamiento de metadatos y definición de tablas. |
| Amazon Athena | Ejecución de consultas SQL directamente sobre los datos de S3. |

## 3\. Almacenamiento en Amazon S3

Se utilizaron dos buckets:

**Bucket de entrada:**

`bld-tseed-workshop-input-semillero-2026-q4-b`

Contiene el archivo original:

`sample_users.csv`

![alt text](./imagenes/01-s3-input.png)

**Bucket de salida:**

`bld-tseed-workshop-output-semillero-2026-q4-b`

Contiene los archivos JSON generados por Lambda dentro del prefijo:

`fredy_lopez/`

También se configuró una ubicación independiente para almacenar los resultados de Athena:

`athena-results/`

![alt text](./imagenes/03-s3-output.png)

## 4\. Procesamiento con AWS Lambda

Se desarrolló una función Lambda en Python utilizando las librerías `boto3`, `csv`, `json` e `io`.

### Funcionamiento

1. Se obtiene el archivo `sample_users.csv` desde el bucket de entrada.
2. Se decodifica el contenido utilizando UTF-8 con soporte para BOM.
3. Se utiliza `csv.DictReader` para leer los registros del archivo.
4. Se obtiene el identificador `user_id` de cada registro.
5. Se omiten las filas que no contienen un identificador válido.
6. Cada registro se convierte en un objeto JSON compacto.
7. Se genera un archivo JSON independiente por usuario.
8. Los archivos se almacenan en el bucket de salida bajo el prefijo `fredy_lopez/`.

El nombre de cada archivo se construye utilizando el identificador del usuario.

Ejemplo:

text

```text
fredy_lopez/
├── 1.json
├── 2.json
├── 3.json
└── ...
```

Se utiliza `ensure_ascii=False` para conservar correctamente caracteres especiales y tildes.

Además, los JSON se generan sin indentación, de manera que cada archivo contiene un único documento JSON en una sola línea, facilitando su lectura posterior con Athena.

El código completo se encuentra en:

`lambda/lambda_function.py`

![alt text](./imagenes/02-lambda.png)

## 5\. Configuración de permisos IAM

Se configuraron permisos específicos para permitir que cada servicio acceda únicamente a los recursos necesarios.

### Rol de ejecución de Lambda

Se agregó una política inline con los siguientes permisos:

- `s3:GetObject`: permite leer el archivo CSV de entrada.
- `s3:PutObject`: permite escribir archivos JSON en el prefijo `fredy_lopez/` del bucket de salida.

Archivo de referencia:

`iam/lambda-s3-policy.json`

### Rol de AWS Glue

Se creó un rol de servicio para Glue y se le asignó la política administrada `AWSGlueServiceRole`.

Adicionalmente, se agregó una política inline con:

- `s3:ListBucket`: permite listar el contenido del bucket de salida.
- `s3:GetObject`: permite leer los archivos JSON del prefijo `fredy_lopez/`.

Archivo de referencia:

`iam/glue-s3-policy.json`



## 6\. Catalogación de datos con AWS Glue

Se creó una base de datos en AWS Glue Data Catalog con el nombre:

`bld-tseed-workshop-fredylopez`

Posteriormente, se configuró un crawler con las siguientes características:

| Parámetro | Configuración |
| --- | --- |
| Nombre | crawler-fredy-lopez |
| Fuente | Amazon S3 |
| Ruta | s3://bld-tseed-workshop-output-semillero-2026-q4-b/fredy\_lopez/ |
| Rol IAM | AWSGlueServiceRole-FredyLopez |
| Base de datos destino | bld-tseed-workshop-fredylopez |
| Ejecución | On demand |

![alt text](./imagenes/crawler-configuration.png)

### Funcionamiento del crawler

El crawler examina los archivos JSON almacenados en S3, identifica su estructura y descubre los nombres de los campos.

Con esta información genera una tabla dentro del Glue Data Catalog.

La tabla creada fue:

`fredy_lopez`

El crawler permite automatizar el descubrimiento de metadatos sin necesidad de definir manualmente cada columna.

La tabla contiene la definición de los datos almacenados en S3; no representa una copia física de los archivos.

![alt text](./imagenes/table-glue.png)


## 7\. Consultas con Amazon Athena

Se utilizó Amazon Athena para ejecutar consultas SQL sobre los archivos JSON almacenados en S3.

Se configuró la ubicación de resultados:

`s3://bld-tseed-workshop-output-semillero-2026-q4-b/athena-results/`

El origen de datos utilizado fue `AwsDataCatalog`.

La base de datos y tabla consultadas fueron:

- Base de datos: `bld-tseed-workshop-fredylopez`
- Tabla: `fredy_lopez`

![alt text](./imagenes/athena.png)

### Consulta 1. Visualización general

Permite comprobar que Athena puede leer correctamente los archivos JSON y visualizar las columnas disponibles.

sql

```sql
SELECT *
FROM "AwsDataCatalog"."bld-tseed-workshop-fredylopez"."fredy_lopez";
```

Resultado exportado: `resultados/consulta1_general.csv`

### Consulta 2. Conteo de registros

Permite conocer la cantidad total de registros disponibles en la tabla.

sql

```sql
SELECT COUNT(*) AS total_usuarios
FROM "AwsDataCatalog"."bld-tseed-workshop-fredylopez"."fredy_lopez";
```

Resultado exportado: `resultados/consulta2_conteo.csv`

### Consulta 3. Personas de Bogotá con educación Bachelor

Permite filtrar los registros que contienen Bogotá en la columna `city` y Bachelor en la columna `education`.

sql

```sql
SELECT *
FROM "AwsDataCatalog"."bld-tseed-workshop-fredylopez"."fredy_lopez"
WHERE city LIKE '%Bogotá%'
  AND education LIKE '%Bachelor%';
```

Resultado exportado: `resultados/consulta3_bogota_bachelor.csv`

### Consulta 4. Personas mayores de 35 años que hablan inglés

Permite identificar usuarios mayores de 35 años que tienen el idioma English registrado.

sql

```sql
SELECT *
FROM "AwsDataCatalog"."bld-tseed-workshop-fredylopez"."fredy_lopez"
WHERE TRY_CAST(age AS INTEGER) > 35
  AND languages LIKE '%English%';
```

Se utiliza `TRY_CAST` para convertir la columna `age` a un valor numérico durante la consulta, debido a que el crawler puede catalogarla como `string`.

El operador `LIKE` permite buscar English incluso cuando existen varios idiomas registrados en el mismo campo.

Resultado exportado: `resultados/consulta4_ingles_mayores_35.csv`

Los archivos CSV exportados se encuentran disponibles en la carpeta `resultados/`.

## 8\. Estructura del repositorio

text

```text
aws-data-pipeline-fredy-lopez/
│
├── README.md
├── lambda/
│   └── lambda_function.py
├── iam/
│   ├── lambda-s3-policy.json
│   └── glue-s3-policy.json
├── sql/
│   ├── consulta1_general.sql
│   ├── consulta2_conteo.sql
│   ├── consulta3_bogota_bachelor.sql
│   └── consulta4_ingles_mayores_35.sql
├── resultados/
│   ├── consulta1_general.csv
│   ├── consulta2_conteo.csv
│   ├── consulta3_bogota_bachelor.csv
│   └── consulta4_ingles_mayores_35.csv
└── imagenes/
    ├── 01-s3-input.png
    ├── 02-lambda.png
    ├── 03-s3-output.png
    ├── 04-iam.png
    ├── 05-glue-database.png
    ├── 06-glue-crawler.png
    ├── 07-glue-table.png
    ├── 08-athena-configuracion.png
    └── 09-athena-consultas.png
```

## 9\. Resultados obtenidos

Se implementó satisfactoriamente el pipeline de procesamiento de datos en AWS.

Se consiguió:

- Leer un archivo CSV desde Amazon S3.
- Transformar cada registro válido en un archivo JSON independiente mediante Lambda.
- Almacenar los JSON en un segundo bucket de S3.
- Configurar permisos IAM para los servicios involucrados.
- Crear una base de datos y una tabla mediante AWS Glue.
- Ejecutar un crawler para descubrir automáticamente el esquema de los archivos.
- Consultar los datos mediante sentencias SQL en Amazon Athena.
- Exportar los resultados de las consultas en formato CSV.

## 10\. Conclusiones

El laboratorio permitió implementar un flujo básico de procesamiento y análisis de datos utilizando servicios administrados de AWS.

Se comprendió la función de Amazon S3 como almacenamiento, AWS Lambda como herramienta de procesamiento, AWS Glue como servicio de catalogación y Amazon Athena como motor de consultas SQL.

También se comprobó la importancia de configurar correctamente los permisos IAM y de mantener una estructura de datos compatible con las herramientas de análisis.

Esta arquitectura representa una implementación introductoria de un Data Lake en AWS y permite comprender cómo diferentes servicios pueden integrarse para construir pipelines de datos.

---

**Autor:** Fredy López\
**Proyecto:** Taller HandsOnLab1 – AWS Data Pipeline