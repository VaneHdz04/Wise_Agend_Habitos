from flask import Blueprint, request
from firebase import db
from google.cloud import firestore

economia_bp = Blueprint("economia", __name__)

# RUTA PARA SUMAR MONEDAS (POST)
@economia_bp.route("/recompensar", methods=["POST"])
def recompensar_usuario():
    try:
        data = request.get_json()
        id_usuario = data.get("id_usuario")
        puntos = data.get("puntos", 5)

        if not id_usuario:
            return {"error": "ID de usuario requerido"}, 400

        user_ref = db.collection("usuarios").document(id_usuario)
        user_ref.set({"monedas": firestore.Increment(puntos)}, merge=True)

        return {"mensaje": "¡Éxito!", "puntos_ganados": puntos}, 200
    except Exception as e:
        return {"error": str(e)}, 500

# RUTA PARA CONSULTAR MONEDAS (GET)
@economia_bp.route("/monedas/<id_usuario>", methods=["GET"])
def obtener_monedas(id_usuario):
    try:
        user_doc = db.collection("usuarios").document(id_usuario).get()
        if user_doc.exists:
            return {"monedas": user_doc.to_dict().get("monedas", 0)}, 200
        return {"monedas": 0}, 200
    except Exception as e:
        return {"error": str(e)}, 500