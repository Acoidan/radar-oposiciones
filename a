import json
import re
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone

HEADERS = {
    "User-Agent": "Mozilla/5.0 (compatible; RadarOposicionesCanarias/1.0)"
}

# Fuentes oficiales públicas (RSS del BOC y portales)
FUENTES = [
    {
        "nombre": "BOC - Oposiciones y Concursos",
        "url": "https://www.gobiernodecanarias.org/boc/rss/seccion2.xml",
        "tipo": "rss",
    },
    {
        "nombre": "BOC - Administración Local (Anuncios)",
        "url": "https://www.gobiernodecanarias.org/boc/rss/seccion5.xml",
        "tipo": "rss",
    },
]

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
    ("Gobierno de Canarias", ["consejería", "consejeria", "servicio canario de la salud", "gobierno de canarias", "presidencia del gobierno"]),
]

PALABRAS_CLAVE_INTERES = [
    "administrativo",
    "auxiliar administrativo",
    "tecnologías de la información",
    "informática",
    "convocatoria",
    "proceso selectivo",
    "oposición",
    "concurso-oposición",
    "lista de reserva",
    "bolsa de empleo",
    "plaza",
    "plazas",
]

# Descartar convocatorias de otras islas si no son del Gobierno de Canarias
OTRAS_ISLAS = [
    "tenerife", "la laguna", "santa cruz de tenerife", "arona", "adeje", "granadilla",
    "la orotava", "puerto de la cruz", "lanzarote", "arrecife", "teguise", "tías",
    "fuerteventura", "puerto del rosario", "la oliva", "pájara", "la palma",
    "santa cruz de la palma", "los llanos de aridane", "la gomera", "el hierro"
]


def detectar_institucion(texto: str) -> str:
    t = texto.lower()
    for nombre, patrones in INSTITUCIONES_GC:
        if any(p in t for p in patrones):
            return nombre
    return "Otra entidad pública (Canarias)"


def detectar_categoria(texto: str) -> str:
    t = texto.lower()
    if "auxiliar administrativo" in t:
        return "Auxiliar Administrativo (C2)"
    if "administrativo" in t:
        return "Administrativo (C1)"
    if "tecnologías de la información" in t or "informática" in t or "sistemas" in t:
        return "Informática / TIC"
    if "lista de reserva" in t or "bolsa" in t:
        return "Bolsa / Lista de reserva"
    return "Empleo Público General"


def detectar_estado(texto: str) -> str:
    t = texto.lower()
    if any(k in t for k in ["convocatoria", "bases específicas", "bases generales", "apertura de plazo", "plazo de presentación"]):
        return "Posible plazo abierto / Convocatoria"
    if any(k in t for k in ["admitidos", "excluidos", "tribunal", "primer ejercicio", "segundo ejercicio", "tercer ejercicio", "calificaciones"]):
        return "En curso (fase examen/listas)"
    return "Publicación oficial"


def es_relevante_gran_canaria(texto: str, institucion: str) -> bool:
    t = texto.lower()
    # Si pertenece a un municipio/cabildo de otra isla, descartar
    if institucion == "Otra entidad pública (Canarias)" and any(isla in t for isla in OTRAS_ISLAS):
        return False
    # Verificar que trate sobre empleo público / oposiciones
    return any(k in t for k in PALABRAS_CLAVE_INTERES)


def leer_rss(url: str):
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20) as resp:
        xml_data = resp.read()
    root = ET.fromstring(xml_data)
    items = []
    for item in root.findall(".//item"):
        titulo = (item.findtext("title") or "").strip()
        enlace = (item.findtext("link") or "").strip()
        descripcion = re.sub(r"<[^>]+>", "", (item.findtext("description") or "")).strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        items.append({
            "titulo": titulo,
            "enlace": enlace,
            "descripcion": descripcion,
            "fecha_publicacion": pub_date,
        })
    return items


def main():
    resultados = []
    vistos = set()

    for fuente in FUENTES:
        try:
            entradas = leer_rss(fuente["url"])
            for e in entradas:
                texto_completo = f"{e['titulo']} {e['descripcion']}"
                institucion = detectar_institucion(texto_completo)
                if not es_relevante_gran_canaria(texto_completo, institucion):
                    continue
                clave = e["enlace"] or e["titulo"]
                if clave in vistos:
                    continue
                vistos.add(clave)

                resultados.append({
                    "titulo": e["titulo"],
                    "institucion": institucion,
                    "categoria": detectar_categoria(texto_completo),
                    "estado": detectar_estado(texto_completo),
                    "fuente": fuente["nombre"],
                    "fecha": e["fecha_publicacion"],
                    "resumen": e["descripcion"][:280] + ("..." if len(e["descripcion"]) > 280 else ""),
                    "url": e["enlace"],
                })
        except Exception as err:
            print(f"Error consultando {fuente['nombre']}: {err}")

    salida = {
        "actualizado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total": len(resultados),
        "convocatorias": resultados,
    }

    with open("oposiciones.json", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)

    print(f"Guardadas {len(resultados)} convocatorias en oposiciones.json")


if __name__ == "__main__":
    main()
