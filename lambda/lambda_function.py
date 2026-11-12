
import json
import csv
import boto3
import io

s3 = boto3.client('s3')


def lambda_handler(event, context):

    # Configuración de buckets
    source_bucket = 'bld-tseed-workshop-input-semillero-2026-q4-b'
    source_key = 'sample_users.csv'

    dest_bucket = 'bld-tseed-workshop-output-semillero-2026-q4-b'
    dest_prefix = 'fredy_lopez/'

    try:
        # Obtener archivo CSV desde S3
        obj = s3.get_object(
            Bucket=source_bucket,
            Key=source_key
        )

        text = obj['Body'].read().decode('utf-8-sig')

        # Leer contenido CSV
        reader = csv.DictReader(io.StringIO(text))

        written = 0

        for row in reader:

            # Obtener identificador del usuario
            user_id = (row.get('user_id') or '').strip()

            if not user_id:
                print(f"Fila omitida por falta de user_id: {row}")
                continue

            # Convertir cada fila a JSON formateado
            json_data = json.dumps(
                row,
                ensure_ascii=False
            )

            # Crear archivo JSON independiente en S3
            s3.put_object(
                Bucket=dest_bucket,
                Key=f"{dest_prefix}{user_id}.json",
                Body=json_data.encode('utf-8'),
                ContentType='application/json; charset=utf-8'
            )

            written += 1

        return {
            'statusCode': 200,
            'body': json.dumps({
                'message': f'{written} archivos JSON creados correctamente',
                'source': f'{source_bucket}/{source_key}',
                'destination': f'{dest_bucket}/{dest_prefix}',
                'files_created': written
            }, ensure_ascii=False)
        }

    except Exception as e:

        print(f"Error procesando archivo CSV: {str(e)}")

        return {
            'statusCode': 500,
            'body': json.dumps({
                'message': 'Error procesando el archivo CSV',
                'error': str(e)
            }, ensure_ascii=False)
        }
