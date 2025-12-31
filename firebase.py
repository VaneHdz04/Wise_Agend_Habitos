# firebase.py
import os
import json
import firebase_admin
from firebase_admin import credentials, firestore

# Verificamos si existe la variable de entorno (en Render)
firebase_keys_json = os.environ.get('FIREBASE_KEYS')

if firebase_keys_json:
    # Si existe, cargamos los datos desde el string JSON
    cred_dict = json.loads(firebase_keys_json)
    cred = credentials.Certificate(cred_dict)
else:
    # Si no existe (estamos en local), usamos el archivo físico
    cred = credentials.Certificate("serviceAccountKey.json")

# Evitar inicializar la app varias veces si Render recarga el código
if not firebase_admin._apps:
    firebase_admin.initialize_app(cred)

db = firestore.client()