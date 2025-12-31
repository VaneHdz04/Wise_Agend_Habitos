from flask import Blueprint, request
from firebase import db
import uuid
from datetime import datetime
from google.cloud.firestore_v1.base_query import FieldFilter

categorias_bp = Blueprint("categorias_habitos", __name__)

# =========================
# CREAR CATEGORÍA
# =========================
@categorias_bp.route("/categorias-habitos", methods=["POST"])
def crear_categoria():
    if not request.is_json:
        return {"error": "Content-Type debe ser application/json"}, 415

    data = request.get_json()
    if "nombre" not in data:
        return {"error": "Falta el campo nombre"}, 400

    categoria_id = f"ch_{uuid.uuid4().hex[:8]}"

    nueva_categoria = {
        "id_categoria": categoria_id,
        "nombre": data["nombre"].strip(),
        "color": data.get("color", "#9E9E9E"),
        "icono": data.get("icono", "category"),
        "id_usuario": data.get("id_usuario"),  
        "estado": "activa",
        "fecha_creacion": datetime.utcnow().isoformat()
    }

    db.collection("categorias_habitos").document(categoria_id).set(nueva_categoria)
    return {"mensaje": "Categoría creada correctamente", "id_categoria": categoria_id, "categoria": nueva_categoria}, 201

# =========================
# LISTAR CATEGORÍAS (Incluye conteo de hábitos)
# =========================
@categorias_bp.route("/categorias-habitos/<id_usuario>", methods=["GET"])
def listar_categorias(id_usuario):
    categorias = []

    # 1. Obtener Globales y del Usuario
    docs_globales = db.collection("categorias_habitos").where(filter=FieldFilter("id_usuario", "==", None)).where(filter=FieldFilter("estado", "==", "activa")).stream()
    docs_propios = db.collection("categorias_habitos").where(filter=FieldFilter("id_usuario", "==", id_usuario)).where(filter=FieldFilter("estado", "==", "activa")).stream()

    # Función auxiliar para procesar y contar
    def procesar_docs(docs):
        for doc in docs:
            cat = doc.to_dict()
            cat["id_categoria"] = doc.id
            
            # --- MEJORA: Contar hábitos asociados a esta categoría ---
            habitos_count = db.collection("habitos") \
                .where(filter=FieldFilter("id_usuario", "==", id_usuario)) \
                .where(filter=FieldFilter("id_categoria", "==", cat["nombre"])) \
                .where(filter=FieldFilter("estado_habito", "==", "activo")) \
                .get()
            
            cat["total_habitos"] = len(habitos_count)
            categorias.append(cat)

    procesar_docs(docs_globales)
    procesar_docs(docs_propios)

    categorias.sort(key=lambda c: c["nombre"].lower())
    return {"total": len(categorias), "categorias": categorias}, 200

# =========================
# EDITAR CATEGORÍA
# =========================
@categorias_bp.route("/categorias-habitos/<id_categoria>", methods=["PUT", "PATCH"])
def editar_categoria(id_categoria):
    if not request.is_json:
        return {"error": "Content-Type debe ser application/json"}, 415

    data = request.get_json()
    doc_ref = db.collection("categorias_habitos").document(id_categoria)

    if not doc_ref.get().exists:
        return {"error": "Categoría no encontrada"}, 404

    updates = {}
    if "nombre" in data: 
        updates["nombre"] = data["nombre"].strip()
    if "color" in data: 
        updates["color"] = data["color"]
    if "icono" in data: 
        updates["icono"] = data["icono"]
    if "estado" in data: 
        updates["estado"] = data["estado"]

    if updates:
        doc_ref.update(updates)

    return {"mensaje": "Categoría actualizada correctamente"}, 200

# =========================
# BORRAR CATEGORÍA (Con Validación de Uso)
# =========================
@categorias_bp.route("/categorias-habitos/<id_categoria>", methods=["DELETE"])
def borrar_categoria(id_categoria):
    doc_ref = db.collection("categorias_habitos").document(id_categoria)
    doc_snap = doc_ref.get()

    if not doc_snap.exists:
        return {"error": "Categoría no encontrada"}, 404

    categoria_data = doc_snap.to_dict()
    nombre_cat = categoria_data.get("nombre")
    id_user = categoria_data.get("id_usuario")

    # --- VALIDACIÓN CRÍTICA: Verificar si hay hábitos usando esta categoría ---
    habitos_en_uso = db.collection("habitos") \
        .where(filter=FieldFilter("id_categoria", "==", nombre_cat)) \
        .where(filter=FieldFilter("estado_habito", "==", "activo")) \
        .limit(1).get()

    if len(habitos_en_uso) > 0:
        return {
            "error": "Conflict", 
            "mensaje": f"No se puede eliminar la categoría '{nombre_cat}' porque tiene hábitos asociados."
        }, 409 # Código 409 indica conflicto de recursos

    # Si no está en uso, borrado lógico
    doc_ref.update({"estado": "inactiva"})
    return {"mensaje": "Categoría eliminada correctamente"}, 200