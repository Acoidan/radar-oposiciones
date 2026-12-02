import json
import os
import re
import ssl
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import unescape

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/124.0 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9",
}

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

URL_GOBCAN_CURSO = "https://www.gobiernodecanarias.org/administracionespublicas/funcionpublica/acceso/convocatorias-en-curso/"
URL_BOC_RSS = [
    ("BOC - Oposiciones y Concursos", "https://www.gobiernodecanarias.org/boc/rss/seccion2.xml"),
    ("BOC - Administración Local", "https://www.gobiernodecanarias.org/boc/rss/seccion5.xml"),
]
URL_BOE_OPOSICIONES = "https://www.boe.es/rss/canal.php?c=2B"

INSTITUCIONES_GC = [
    ("Ayuntamiento de Las Palmas de Gran Canaria", ["las palmas de gran canaria"]),
    ("Cabildo Insular de Gran Canaria", ["cabildo insular de gran canaria", "cabildo de gran canaria"]),
    ("Ayuntamiento de Telde", ["ayuntamiento de telde"]),
    ("Ayuntamiento de Santa Lucía de Tirajana", ["santa lucía de tirajana", "santa lucia de tirajana"]),
    ("Ayuntamiento de San Bartolomé de Tirajana", ["san bartolomé de tirajana", "san bartolome de tirajana"]),
    ("Ayuntamiento de Arucas", ["ayuntamiento de arucas"]),
    ("Ayuntamiento de Ingenio", ["ayuntamiento de ingenio"]),
    ("Ayuntamiento de Agüimes", ["ayuntamiento de agüimes", "ayuntamiento de aguimes"]),
    ("Ayuntamiento de Gáldar", ["ayuntamiento de gáldar", "ayuntamiento de galdar"]),
    ("Ayuntamiento de Mogán", ["ayuntamiento de mogán", "ayuntamiento de mogan"]),
    ("Ayuntamiento de La Aldea de San Nicolás", ["aldea de san nicolás", "aldea de san nicolas"]),
    ("Ayuntamiento de Teror", ["ayuntamiento de teror"]),
    ("Ayuntamiento de Santa Brígida", ["santa brígida", "santa brigida"]),
    ("Ayuntamiento de Guía", ["santa maría de guía", "santa maria de guia"]),
    ("Ayuntamiento de Firgas", ["ayuntamiento de firgas"]),
    ("Ayuntamiento de Valsequillo", ["ayuntamiento de valsequillo"]),
    ("Ayuntamiento de Vega de San Mateo", ["vega de san mateo"]),
    ("Ayuntamiento de Moya", ["villa de moya", "ayuntamiento de moya"]),
    ("Ayuntamiento de Tejeda", ["ayuntamiento de tejeda"]),
    ("Ayuntamiento de Artenara", ["ayuntamiento de artenara"]),
    ("Ayuntamiento de Valleseco", ["ayuntamiento de valleseco"]),
    ("Gobierno de Canarias", ["gobierno de canarias", "consejería", "consejeria", "servicio canario de la salud", "cuerpo administrativo", "cuerpo auxiliar", "tecnologías de la información"]),
]

OTRAS_ISLAS = [
    "tenerife", "la laguna", "santa cruz de tenerife", "arona", "adeje", "granadilla",
    "la orotava", "puerto de la cruz", "lanzarote", "arrecife", "teguise", "tías",
    "fuerteventura", "puerto del rosario", "la oliva", "pájara", "la palma",
    "santa cruz de la palma", "los llanos de aridane", "la gomera", "el hierro"
]


def descargar(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=25, context=CTX) as r:
        raw = r.read()
        for enc in ("utf-8", "latin-1", "iso-8859-1"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="ignore")


def detectar_institucion(texto: str, por_defecto: str = "Gobierno de Canarias") -> str:
    t = texto.lower()
    for nombre, patrones in INSTITUCIONES_GC:
        if any(p in t for p in patrones):
            return nombre
    return por_defecto


def detectar_categoria(texto: str) -> str:
    t = texto.lower()
    if "auxiliar administrativo" in t or "auxiliar" in t and "c2" in t:
        return "Auxiliar Administrativo (C2)"
    if "administrativo" in t:
        return "Administrativo (C1)"
    if any(k in t for k in ["tecnologías de la información", "informática", "informatica", "sistemas", "analista"]):
        return "Informática / TIC"
    if "lista de reserva" in t or "bolsa" in t:
        return "Bolsa / Lista de reserva"
    return "Empleo Público General"


def detectar_estado(texto: str) -> str:
    t = texto.lower()
    if any(k in t for k in ["finalizado", "concluido", "nombramiento", "adjudicación de destinos", "toma de posesión", "cerrado"]):
        return "Pasada / Finalizada"
    if any(k in t for k in ["plazo abierto", "apertura de plazo", "presentación de solicitudes", "convocatoria", "bases específicas"]):
        return "Abierta"
    if any(k in t for k in ["admitidos", "excluidos", "tribunal", "primer ejercicio", "segundo ejercicio", "tercer ejercicio", "calificaciones", "en curso", "listado"]):
        return "En curso"
    return "En curso"


def raspear_gobcan_convocatorias():
    encontradas = []
    try:
        html = descargar(URL_GOBCAN_CURSO)
        # Buscar enlaces a fichas de convocatorias en curso
        enlaces = re.findall(r'<a[^>]+href=["\']([^"\']*convocatorias-en-curso/[^"\']+)["\'][^>]*>(.*?)</a>', html, flags=re.I | re.S)
        vistos_url = set()
        for href, texto_html in enlaces:
            titulo = re.sub(r"<[^>]+>", " ", texto_html)
            titulo = re.sub(r"\s+", " ", unescape(titulo)).strip()
            if len(titulo) < 8:
                continue
            if href.startswith("/"):
                url = "https://www.gobiernodecanarias.org" + href
            elif href.startswith("http"):
                url = href
            else:
                url = URL_GOBCAN_CURSO + href

            if url in vistos_url or url.rstrip("/") == URL_GOBCAN_CURSO.rstrip("/"):
                continue
            vistos_url.add(url)

            estado = "En curso"
            if "2022" in url or "2023" in url or "estabilizacion" in url.lower():
                estado = "Pasada / Finalizada"

            encontradas.append({
                "id": url,
                "titulo": titulo,
                "institucion": "Gobierno de Canarias",
                "categoria": detectar_categoria(titulo),
                "estado": estado,
                "fuente": "Función Pública Canarias",
                "fecha": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                "resumen": "Proceso selectivo registrado en el portal de Función Pública del Gobierno de Canarias.",
                "url": url,
            })
    except Exception as e:
        print(f"Aviso raspeando GobCan: {e}")
    return encontradas


def raspear_rss(nombre_fuente: str, url_rss: str, filtrar_gc_estricto: bool = True):
    encontradas = []
    try:
        xml_txt = descargar(url_rss)
        root = ET.fromstring(xml_txt)
        for item in root.findall(".//item"):
            titulo = unescape((item.findtext("title") or "").strip())
            enlace = (item.findtext("link") or "").strip()
            desc = re.sub(r"<[^>]+>", " ", unescape(item.findtext("description") or "")).strip()
            pub = (item.findtext("pubDate") or "").strip()
            completo = f"{titulo} {desc}".lower()

            if filtrar_gc_estricto:
                es_gc = any(p in completo for _, pats in INSTITUCIONES_GC for p in pats) or "gran canaria" in completo or "las palmas" in completo
                es_otra = any(isla in completo for isla in OTRAS_ISLAS)
                if not es_gc or es_otra:
                    continue

            if not any(k in completo for k in ["oposic", "convocatoria", "plaza", "administrativo", "auxiliar", "reserva", "bolsa", "selectivo", "informát"]):
                continue

            inst = detectar_institucion(completo, por_defecto="Entidad Pública (Gran Canaria)")
            encontradas.append({
                "id": enlace or titulo,
                "titulo": titulo,
                "institucion": inst,
                "categoria": detectar_categoria(completo),
                "estado": detectar_estado(completo),
                "fuente": nombre_fuente,
                "fecha": pub[:16] if pub else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                "resumen": desc[:260] + ("..." if len(desc) > 260 else ""),
                "url": enlace,
            })
    except Exception as e:
        print(f"Aviso leyendo RSS {nombre_fuente}: {e}")
    return encontradas


def cargar_historial():
    if os.path.exists("oposiciones.json"):
        try:
            with open("oposiciones.json", "r", encoding="utf-8") as f:
                data = json.load(f)
                return data.get("convocatorias", [])
        except Exception:
            pass
    return []


def semillas_base():
    return [
        {
            "id": "cabildo-gc-adm-local-2026",
            "titulo": "Convocatoria 1 plaza de Administración Local (Turno Libre)",
            "institucion": "Cabildo Insular de Gran Canaria",
            "categoria": "Administrativo (C1)",
            "estado": "Abierta",
            "fuente": "BOE / Cabildo GC",
            "fecha": "2026-11-20",
            "resumen": "Plazo de presentación de solicitudes abierto hasta el 21 de diciembre de 2026.",
            "url": "https://cabildo.grancanaria.com/web/portal/empleo-publico",
        },
        {
            "id": "gobcan-admin-c1-2026",
            "titulo": "Cuerpo Administrativo (Subgrupo C1) — Turno Libre",
            "institucion": "Gobierno de Canarias",
            "categoria": "Administrativo (C1)",
            "estado": "En curso",
            "fuente": "Función Pública Canarias",
            "fecha": "2026-10-17",
            "resumen": "Plazo de inscripción cerrado. Ejercicio único celebrado; proceso en fase de revisión y plantillas.",
            "url": "https://www.gobiernodecanarias.org/administracionespublicas/funcionpublica/acceso/convocatorias-en-curso/",
        },
        {
            "id": "gobcan-tic-2026",
            "titulo": "Cuerpo Superior / Gestión — Tecnologías de la Información (Turno Libre)",
            "institucion": "Gobierno de Canarias",
            "categoria": "Informática / TIC",
            "estado": "En curso",
            "fuente": "Función Pública Canarias",
            "fecha": "2026-11-25",
            "resumen": "Inscripción cerrada en abril de 2026. Actualmente en fase de tercer ejercicio.",
            "url": "https://www.gobiernodecanarias.org/administracionespublicas/funcionpublica/acceso/convocatorias-en-curso/2026/Acceso_libre/ficha/TECNOLOGIAS-DE-LA-INFORMACION-Turno-Libre-00001/",
        },
        {
            "id": "lpgc-aux-c2-2026",
            "titulo": "Plazas de Auxiliar Administrativo (Subgrupo C2)",
            "institucion": "Ayuntamiento de Las Palmas de Gran Canaria",
            "categoria": "Auxiliar Administrativo (C2)",
            "estado": "Pasada / Finalizada",
            "fuente": "Ayto. Las Palmas GC",
            "fecha": "2026-11-16",
            "resumen": "Plazo cerrado y ejercicio celebrado en noviembre de 2026.",
            "url": "https://www.laspalmasgc.es/es/la-ciudad/empleo-publico/",
        },
    ]


def main():
    mapa = {}

    # 1. Mantener historial previo guardado en oposiciones.json
    for item in cargar_historial():
        clave = item.get("id") or item.get("url") or item.get("titulo")
        if clave:
            mapa[clave] = item

    # 2. Asegurar referencias clave si el archivo estaba vacío
    if not mapa:
        for item in semillas_base():
            mapa[item["id"]] = item

    # 3. Raspear Gobierno de Canarias (Convocatorias en curso)
    for item in raspear_gobcan_convocatorias():
        mapa[item["id"]] = item

    # 4. Raspear BOC (Oposiciones y Administración Local)
    for nombre, url in URL_BOC_RSS:
        for item in raspear_rss(nombre, url, filtrar_gc_estricto=False):
            mapa[item["id"]] = item

    # 5. Raspear BOE (Oposiciones locales de Gran Canaria)
    for item in raspear_rss("BOE - Empleo Público", URL_BOE_OPOSICIONES, filtrar_gc_estricto=True):
        mapa[item["id"]] = item

    lista_final = list(mapa.values())
    # Ordenar poniendo primero las Abiertas, luego En curso y luego Pasadas
    prioridad = {"Abierta": 0, "En curso": 1, "Pasada / Finalizada": 2}
    lista_final.sort(key=lambda x: (prioridad.get(x.get("estado", ""), 3), x.get("institucion", "")))

    salida = {
        "actualizado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total": len(lista_final),
        "convocatorias": lista_final,
    }

    with open("oposiciones.json", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)

    print(f"Total en oposiciones.json: {len(lista_final)}")


if __name__ == "__main__":
    main()
