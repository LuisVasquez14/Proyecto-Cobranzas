"""
load_ubigeo.py
==============
Carga los ubigeos completos del Perú (25 departamentos, 196 provincias,
1874 distritos) en las tablas departments / provinces / districts.

Fuente: github.com/ernestorivero/Ubigeo-Peru  (JSON separados por nivel)

Uso:
    # Desde la raíz del proyecto:
    python -m app.scripts.load_ubigeo

    # O directamente:
    python load_ubigeo.py
"""

import json
import sys
import urllib.request
from pathlib import Path
from sqlalchemy.orm import Session

# ── Ajusta este import si tu estructura de carpetas es diferente ─────────────
try:
    from app.db.database import SessionLocal
    from app.models.location import Department, Province, District
except ModuleNotFoundError:
    # Fallback: añadir raíz del proyecto al path
    sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
    from app.db.database import SessionLocal
    from app.models.location import Department, Province, District

# ── URLs del repositorio ernestorivero/Ubigeo-Peru ───────────────────────────
BASE_URL = "https://raw.githubusercontent.com/ernestorivero/Ubigeo-Peru/master/json"
URL_DEPARTAMENTOS = f"{BASE_URL}/ubigeo_peru_2016_departamentos.json"
URL_PROVINCIAS    = f"{BASE_URL}/ubigeo_peru_2016_provincias.json"
URL_DISTRITOS     = f"{BASE_URL}/ubigeo_peru_2016_distritos.json"

# Ruta opcional de caché local (se usa si no hay internet)
CACHE_DIR = Path(__file__).resolve().parent / ".ubigeo_cache"


# ── Helpers de descarga ───────────────────────────────────────────────────────

def _fetch_json(url: str, cache_name: str) -> list[dict]:
    """Descarga JSON desde una URL o lo lee del caché local."""
    cache_file = CACHE_DIR / cache_name
    CACHE_DIR.mkdir(exist_ok=True)

    if cache_file.exists():
        print(f"  [caché] {cache_name}")
        with open(cache_file, "r", encoding="utf-8") as f:
            return json.load(f)

    print(f"  [descargando] {url}")
    try:
        with urllib.request.urlopen(url, timeout=15) as resp:
            raw = resp.read().decode("utf-8")
    except Exception as e:
        raise RuntimeError(
            f"No se pudo descargar {url}.\n"
            f"Verifica tu conexión o coloca el archivo en: {cache_file}\n"
            f"Error: {e}"
        )

    data = json.loads(raw)
    with open(cache_file, "w", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)
    return data



def _build_nested(departamentos, provincias, distritos) -> list[dict]:
    """
    Convierte los 3 JSON planos de ernestorivero/Ubigeo-Peru al formato anidado.
    Formato real del repo:
      departamentos: [{ "id": "01", "name": "Amazonas" }, ...]
      provincias:    [{ "id": "0101", "name": "Chachapoyas", "department_id": "01" }, ...]
      distritos:     [{ "id": "010101", "name": "Chachapoyas", "province_id": "0101" }, ...]
    """
    tree: dict[str, dict] = {}

    for dep in departamentos:
        tree[dep["id"]] = {
            "code": dep["id"],
            "name": dep["name"].strip().upper(),
            "provinces": {},
        }

    for prov in provincias:
        dep_id  = prov["department_id"]
        prov_id = prov["id"]
        if dep_id not in tree:
            continue
        tree[dep_id]["provinces"][prov_id] = {
            "code": prov_id,
            "name": prov["name"].strip().upper(),
            "districts": [],
        }

    for dist in distritos:
        prov_id = dist["province_id"]
        dep_id  = prov_id[:2]
        if dep_id in tree and prov_id in tree[dep_id]["provinces"]:
            tree[dep_id]["provinces"][prov_id]["districts"].append({
                "code": dist["id"],
                "name": dist["name"].strip().upper(),
            })

    result = []
    for dep_node in tree.values():
        dep_node["provinces"] = list(dep_node["provinces"].values())
        result.append(dep_node)

    return sorted(result, key=lambda d: d["code"])



# ── DB helpers ────────────────────────────────────────────────────────────────

def _upsert_department(db: Session, code: str, name: str) -> Department:
    obj = db.query(Department).filter(Department.code == code).first()
    if obj:
        obj.name = name
        return obj
    obj = Department(code=code, name=name)
    db.add(obj)
    db.flush()
    return obj


def _upsert_province(db: Session, department_id: int, code: str, name: str) -> Province:
    obj = db.query(Province).filter(Province.code == code).first()
    if obj:
        obj.department_id = department_id
        obj.name = name
        return obj
    obj = Province(department_id=department_id, code=code, name=name)
    db.add(obj)
    db.flush()
    return obj


def _upsert_district(db: Session, province_id: int, code: str, name: str) -> District:
    obj = db.query(District).filter(District.code == code).first()
    if obj:
        obj.province_id = province_id
        obj.name = name
        return obj
    obj = District(province_id=province_id, code=code, name=name)
    db.add(obj)
    db.flush()
    return obj


# ── Seed principal ────────────────────────────────────────────────────────────

def seed(use_local_json: Path | None = None):
    """
    Parámetros:
        use_local_json: si pasas un Path a tu ubigeo_peru.json propio,
                        lo usa en vez de descargar desde GitHub.
    """
    if use_local_json:
        print(f"\n→ Usando JSON local: {use_local_json}")
        with open(use_local_json, "r", encoding="utf-8") as f:
            nested = json.load(f)
    else:
        print("\n→ Descargando ubigeos desde GitHub (ernestorivero/Ubigeo-Peru)...")
        departamentos = _fetch_json(URL_DEPARTAMENTOS, "departamentos.json")
        provincias    = _fetch_json(URL_PROVINCIAS,    "provincias.json")
        distritos     = _fetch_json(URL_DISTRITOS,     "distritos.json")

        print("→ Construyendo estructura anidada...")
        nested = _build_nested(departamentos, provincias, distritos)

    print(f"→ {len(nested)} departamentos encontrados")

    db = SessionLocal()
    deps_ok = provs_ok = dists_ok = 0

    try:
        for dep_data in nested:
            dep = _upsert_department(db, dep_data["code"], dep_data["name"])
            deps_ok += 1

            for prov_data in dep_data.get("provinces", []):
                prov = _upsert_province(db, dep.id, prov_data["code"], prov_data["name"])
                provs_ok += 1

                for dist_data in prov_data.get("districts", []):
                    _upsert_district(db, prov.id, dist_data["code"], dist_data["name"])
                    dists_ok += 1

        db.commit()
        print(f"\n✅ Carga completada:")
        print(f"   Departamentos : {deps_ok}")
        print(f"   Provincias    : {provs_ok}")
        print(f"   Distritos     : {dists_ok}")

    except Exception as e:
        db.rollback()
        print(f"\n❌ Error durante la carga: {e}")
        raise
    finally:
        db.close()


# ── Entrypoint ────────────────────────────────────────────────────────────────

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Carga ubigeos del Perú a la base de datos")
    parser.add_argument(
        "--local",
        type=Path,
        default=None,
        metavar="ARCHIVO.json",
        help="Usar un JSON local en vez de descargar desde GitHub",
    )
    args = parser.parse_args()

    seed(use_local_json=args.local)