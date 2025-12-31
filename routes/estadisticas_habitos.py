from flask import Blueprint, request, jsonify
from firebase import db
from datetime import datetime, timedelta
from google.cloud.firestore_v1.base_query import FieldFilter

estadisticas_bp = Blueprint("estadisticas_habitos", __name__)

# ==========================================
# NUEVO: REGISTRAR O ACTUALIZAR AVANCE
# ==========================================
@estadisticas_bp.route("/habitos/registrar_avance", methods=["POST"])
def registrar_avance():
    data = request.get_json()
    id_habito = data.get('habit_id')
    progreso = data.get('porcentaje')
    # Si viene 'fecha' la usamos, si no, usamos hoy
    fecha_registro = data.get('fecha') or datetime.now().strftime("%Y-%m-%d")

    # Buscamos el registro de ESE día específico
    query = db.collection("seguimiento_habitos") \
        .where(filter=FieldFilter("id_habito", "==", id_habito)) \
        .where(filter=FieldFilter("fecha", "==", fecha_registro)) \
        .limit(1).get()

    if query:
        db.collection("seguimiento_habitos").document(query[0].id).update({
            "progreso": progreso / 100,
            "completado": progreso >= 100
        })
    else:
        db.collection("seguimiento_habitos").add({
            "id_habito": id_habito,
            "fecha": fecha_registro,
            "progreso": progreso / 100,
            "completado": progreso >= 100
        })
    return jsonify({"message": "Avance guardado"}), 200

# ==========================================
# GET: ESTADÍSTICAS (CON PORCENTAJE ACTUAL)
# ==========================================
@estadisticas_bp.route("/habitos/estadisticas/<id_habito>", methods=["GET"])
def estadisticas_habito(id_habito):
    try:
        hoy_str = datetime.now().strftime("%Y-%m-%d")
        
        # 1. Obtener todos los días completados para las rachas
        docs = db.collection("seguimiento_habitos") \
            .where(filter=FieldFilter("id_habito", "==", id_habito)) \
            .where(filter=FieldFilter("progreso", ">=", 1)) \
            .stream()

        fechas = sorted([
            datetime.strptime(d.to_dict()["fecha"], "%Y-%m-%d").date()
            for d in docs
        ])

        # 2. Obtener el progreso de HOY específicamente para el Slider de Flutter
        doc_hoy = db.collection("seguimiento_habitos") \
            .where(filter=FieldFilter("id_habito", "==", id_habito)) \
            .where(filter=FieldFilter("fecha", "==", hoy_str)) \
            .limit(1).get()
        
        porcentaje_hoy = 0.0
        if doc_hoy:
            # Convertimos el decimal (0.75) de nuevo a entero (75.0) para el Slider
            porcentaje_hoy = doc_hoy[0].to_dict().get("progreso", 0) * 100

        if not fechas:
            return {
                "racha_actual": 0,
                "racha_maxima": 0,
                "dias_completados": 0,
                "ultimo_dia": None,
                "porcentaje_avance": porcentaje_hoy # Importante para Flutter
            }, 200

        # --- Lógica de rachas que ya tenías ---
        racha_actual = 0
        racha_maxima = 0
        racha_temp = 1
        hoy = datetime.now().date()
        ayer = hoy - timedelta(days=1)

        for i in range(1, len(fechas)):
            if fechas[i] == fechas[i - 1] + timedelta(days=1):
                racha_temp += 1
            else:
                racha_maxima = max(racha_maxima, racha_temp)
                racha_temp = 1
        racha_maxima = max(racha_maxima, racha_temp)

        if fechas[-1] == hoy or fechas[-1] == ayer:
            racha_actual = 1
            for i in range(len(fechas) - 1, 0, -1):
                if fechas[i] == fechas[i - 1] + timedelta(days=1):
                    racha_actual += 1
                else:
                    break
        
        return {
            "racha_actual": racha_actual,
            "racha_maxima": racha_maxima,
            "dias_completados": len(fechas),
            "ultimo_dia": fechas[-1].isoformat(),
            "porcentaje_avance": porcentaje_hoy # Enviamos el dato real a la app
        }, 200
        
    except Exception as e:
        print(f"Error en estadisticas: {e}")
        return {
            "racha_actual": 0, "racha_maxima": 0, "dias_completados": 0,
            "ultimo_dia": None, "porcentaje_avance": 0,
            "mensaje": str(e)
        }, 200