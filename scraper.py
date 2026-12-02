import json
import os
import re
import ssl
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from html import unescape

HEADERS = {
    "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/125.0 Safari/537.36",
    "Accept-Language": "es-ES,es;q=0.9",
}

CTX = ssl.create_default_context()
CTX.check_hostname = False
CTX.verify_mode = ssl.CERT_NONE

# Los 21 municipios de Gran Canaria + Cabildo + Gobierno de Canarias
INSTITUCIONES_GC = [
    ("Ayuntamiento de Agaete", ["agaete"]),
    ("Ayuntamiento de Agüimes", ["agüimes", "aguimes"]),
    ("Ayuntamiento de Artenara", ["artenara"]),
    ("Ayuntamiento de Arucas", ["arucas"]),
    ("Ayuntamiento de Firgas", ["firgas"]),
    ("Ayuntamiento de Gáldar", ["gáldar", "galdar"]),
    ("Ayuntamiento de Ingenio", ["ingenio"]),
    ("Ayuntamiento de La Aldea de San Nicolás", ["aldea de san nicolás", "aldea de san nicolas"]),
    ("Ayuntamiento de Las Palmas de Gran Canaria", ["las palmas de gran canaria"]),
    ("Ayuntamiento de Mogán", ["mogán", "mogan"]),
    ("Ayuntamiento de Moya", ["villa de moya", "ayuntamiento de moya"]),
    ("Ayuntamiento de San Bartolomé de Tirajana", ["san bartolomé de tirajana", "san bartolome de tirajana", "maspalomas"]),
    ("Ayuntamiento de Santa Brígida", ["santa brígida", "santa brigida"]),
    ("Ayuntamiento de Santa Lucía de Tirajana", ["santa lucía de tirajana", "santa lucia de tirajana"]),
    ("Ayuntamiento de Santa María de Guía", ["santa maría de guía", "santa maria de guia"]),
    ("Ayuntamiento de Tejeda", ["tejeda"]),
    ("Ayuntamiento de Telde", ["telde"]),
    ("Ayuntamiento de Teror", ["teror"]),
    ("Ayuntamiento de Valleseco", ["valleseco"]),
    ("Ayuntamiento de Valsequillo", ["valsequillo"]),
    ("Ayuntamiento de Vega de San Mateo", ["vega de san mateo", "san mateo"]),
    ("Cabildo Insular de Gran Canaria", ["cabildo insular de gran canaria", "cabildo de gran canaria"]),
    ("Gobierno de Canarias", ["gobierno de canarias", "consejería", "consejeria", "servicio canario de la salud", "cuerpo administrativo", "cuerpo auxiliar"]),
]

OTRAS_ISLAS = [
    "tenerife", "la laguna", "santa cruz de tenerife", "arona", "adeje", "granadilla",
    "la orotava", "puerto de la cruz", "lanzarote", "arrecife", "teguise", "tías",
    "fuerteventura", "puerto del rosario", "la oliva", "pájara", "la palma",
    "santa cruz de la palma", "los llanos de aridane", "la gomera", "el hierro"
]

# Sedes municipales de Gran Canaria (Portales directos y plataformas STA)
SEDES_MUNICIPALES = [
    ("Ayuntamiento de Las Palmas de Gran Canaria", "https://www.laspalmasgc.es/es/ayuntamiento/empleo-publico/convocatorias-en-curso/"),
    ("Cabildo Insular de Gran Canaria", "https://sede.grancanaria.com/tablon-de-anuncios"),
    ("Ayuntamiento de San Bartolomé de Tirajana", "https://www.maspalomas.com/oposicionesyempleo"),
    ("Ayuntamiento de Agüimes", "https://oat.aguimes.es/sta/CarpetaPublic/doEvent?APP_CODE=STA&PAGE_CODE=PTS_EMPLEO"),
    ("Ayuntamiento de Ingenio", "https://ingenio.sedelectronica.es/board"),
    ("Ayuntamiento de Telde", "https://telde.sedelectronica.es/board"),
    ("Ayuntamiento de Santa Lucía de Tirajana", "https://santaluciagc.sedelectronica.es/board"),
    ("Ayuntamiento de Arucas", "https://arucas.sedelectronica.es/board"),
    ("Ayuntamiento de Gáldar", "https://galdar.sedelectronica.es/board"),
    ("Ayuntamiento de Mogán", "https://mogan.sedelectronica.es/board"),
    ("Ayuntamiento de Teror", "https://teror.sedelectronica.es/board"),
    ("Ayuntamiento de Santa Brígida", "https://santabrigida.sedelectronica.es/board"),
    ("Ayuntamiento de Santa María de Guía", "https://santamariadeguia.sedelectronica.es/board"),
    ("Ayuntamiento de Firgas", "https://firgas.sedelectronica.es/board"),
    ("Ayuntamiento de Valsequillo", "https://valsequillogc.sedelectronica.es/board"),
    ("Ayuntamiento de Vega de San Mateo", "https://vegadesanmateo.sedelectronica.es/board"),
    ("Ayuntamiento de Moya", "https://villademoya.sedelectronica.es/board"),
    ("Ayuntamiento de Agaete", "https://agaete.sedelectronica.es/board"),
    ("Ayuntamiento de La Aldea de San Nicolás", "https://laaldeadesannicolas.sedelectronica.es/board"),
    ("Ayuntamiento de Tejeda", "https://tejeda.sedelectronica.es/board"),
    ("Ayuntamiento de Artenara", "https://artenara.sedelectronica.es/board"),
    ("Ayuntamiento de Valleseco", "https://valleseco.sedelectronica.es/board"),
]

PALABRAS_EMPLEO = [
    "oposic", "convocatoria", "plaza", "plazas", "administrativo", "auxiliar",
    "lista de reserva", "bolsa", "selectivo", "informát", "tecnologías de la información",
    "bases específicas", "bases generales", "tribunal calificador", "admitidos", "tag", "gestor"
]


def descargar(url: str) -> str:
    req = urllib.request.Request(url, headers=HEADERS)
    with urllib.request.urlopen(req, timeout=20, context=CTX) as r:
        raw = r.read()
        for enc in ("utf-8", "latin-1", "iso-8859-1"):
            try:
                return raw.decode(enc)
            except UnicodeDecodeError:
                continue
        return raw.decode("utf-8", errors="ignore")


def detectar_institucion(texto: str, por_defecto: str = "") -> str:
    t = texto.lower()
    for nombre, patrones in INSTITUCIONES_GC:
        if any(p in t for p in patrones):
            return nombre
    return por_defecto


def detectar_categoria(texto: str) -> str:
    t = texto.lower()
    if "auxiliar administrativo" in t or ("auxiliar" in t and ("c2" in t or "administración general" in t)):
        return "Auxiliar Administrativo (C2)"
    if "administrativo" in t or "gestor/a administrativo" in t:
        return "Administrativo (C1)"
    if any(k in t for k in ["tecnologías de la información", "informática", "informatica", "sistemas", "analista"]):
        return "Informática / TIC"
    if "lista de reserva" in t or "bolsa" in t:
        return "Bolsa / Lista de reserva"
    return "Empleo Público General"


def detectar_estado(texto: str) -> str:
    t = texto.lower()
    if any(k in t for k in ["finalizado", "concluido", "nombramiento", "adjudicación de destinos", "toma de posesión", "plazo de presentación de solicitudes cerrado", "formaliza la contratación"]):
        return "Pasada / Finalizada"
    if any(k in t for k in ["bases específicas", "bases generales", "apertura de plazo", "plazo abierto", "convocatoria mediante turno libre"]):
        return "Abierta"
    return "En curso"


def es_sobre_empleo(texto: str) -> bool:
    t = texto.lower()
    return any(k in t for k in PALABRAS_EMPLEO)


def raspear_sedes_municipales():
    items = []
    for institucion, base_url in SEDES_MUNICIPALES:
        try:
            html = descargar(base_url)
            # Extraer enlaces y bloques de texto relevantes
            enlaces = re.findall(r'<a[^>]+href=["\']([^"\']+)["\'][^>]*>(.*?)</a>', html, flags=re.I | re.S)
            vistos = set()
            for href, inner in enlaces:
                titulo = re.sub(r"<[^>]+>", " ", inner)
                titulo = re.sub(r"\s+", " ", unescape(titulo)).strip()
                if len(titulo) < 15 or len(titulo) > 260:
                    continue
                if not es_sobre_empleo(titulo):
                    continue

                url_abs = urllib.parse.urljoin(base_url, href)
                if url_abs in vistos:
                    continue
                vistos.add(url_abs)

                items.append({
                    "id": f"{institucion}::{titulo[:80]}",
                    "titulo": titulo,
                    "institucion": institucion,
                    "categoria": detectar_categoria(titulo),
                    "estado": detectar_estado(titulo),
                    "fuente": "Sede / Tablón Municipal",
                    "fecha": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                    "resumen": f"Publicación detectada en la sede oficial de {institucion}.",
                    "url": url_abs,
                })
        except Exception as e:
            print(f"Aviso en {institucion}: {e}")
    return items


def raspear_gobcan():
    items = []
    url_base = "https://www.gobiernodecanarias.org/administracionespublicas/funcionpublica/acceso/convocatorias-en-curso/"
    try:
        html = descargar(url_base)
        enlaces = re.findall(r'<a[^>]+href=["\']([^"\']*convocatorias-en-curso/[^"\']+)["\'][^>]*>(.*?)</a>', html, flags=re.I | re.S)
        vistos = set()
        for href, inner in enlaces:
            titulo = re.sub(r"<[^>]+>", " ", inner)
            titulo = re.sub(r"\s+", " ", unescape(titulo)).strip()
            if len(titulo) < 10:
                continue
            url_abs = urllib.parse.urljoin(url_base, href)
            if url_abs in vistos or url_abs.rstrip("/") == url_base.rstrip("/"):
                continue
            vistos.add(url_abs)

            estado = "En curso"
            if any(y in url_abs for y in ["2021", "2022", "2023", "estabilizacion"]):
                estado = "Pasada / Finalizada"

            items.append({
                "id": url_abs,
                "titulo": titulo,
                "institucion": "Gobierno de Canarias",
                "categoria": detectar_categoria(titulo),
                "estado": estado,
                "fuente": "Función Pública Canarias",
                "fecha": datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                "resumen": "Proceso registrado en Función Pública del Gobierno de Canarias.",
                "url": url_abs,
            })
    except Exception as e:
        print(f"Aviso GobCan: {e}")
    return items


def raspear_rss_oficiales():
    items = []
    feeds = [
        ("BOE - Empleo Público", "https://www.boe.es/rss/canal.php?c=2B"),
        ("BOC - Oposiciones y Concursos", "https://www.gobiernodecanarias.org/boc/rss/seccion2.xml"),
        ("BOC - Administración Local", "https://www.gobiernodecanarias.org/boc/rss/seccion5.xml"),
    ]
    for fuente, url_rss in feeds:
        try:
            xml_txt = descargar(url_rss)
            root = ET.fromstring(xml_txt)
            for item in root.findall(".//item"):
                titulo = unescape((item.findtext("title") or "").strip())
                enlace = (item.findtext("link") or "").strip()
                desc = re.sub(r"<[^>]+>", " ", unescape(item.findtext("description") or "")).strip()
                pub = (item.findtext("pubDate") or "").strip()
                completo = f"{titulo} {desc}"

                if any(isla in completo.lower() for isla in OTRAS_ISLAS):
                    continue

                inst = detectar_institucion(completo, por_defecto="")
                if not inst:
                    continue
                if not es_sobre_empleo(completo):
                    continue

                items.append({
                    "id": enlace or f"{inst}::{titulo[:80]}",
                    "titulo": titulo,
                    "institucion": inst,
                    "categoria": detectar_categoria(completo),
                    "estado": detectar_estado(completo),
                    "fuente": fuente,
                    "fecha": pub[:16] if pub else datetime.now(timezone.utc).strftime("%Y-%m-%d"),
                    "resumen": desc[:260] + ("..." if len(desc) > 260 else ""),
                    "url": enlace,
                })
        except Exception as e:
            print(f"Aviso RSS {fuente}: {e}")
    return items


def cargar_historial():
    if os.path.exists("oposiciones.json"):
        try:
            with open("oposiciones.json", "r", encoding="utf-8") as f:
                return json.load(f).get("convocatorias", [])
        except Exception:
            pass
    return []


def main():
    mapa = {}

    # 1. Conservar historial acumulado
    for item in cargar_historial():
        clave = item.get("id") or item.get("url") or item.get("titulo")
        if clave:
            mapa[clave] = item

    # 2. Raspear las 21 sedes municipales + Cabildo
    for item in raspear_sedes_municipales():
        mapa[item["id"]] = item

    # 3. Raspear Gobierno de Canarias
    for item in raspear_gobcan():
        mapa[item["id"]] = item

    # 4. Raspear BOE y BOC
    for item in raspear_rss_oficiales():
        mapa[item["id"]] = item

    lista_final = list(mapa.values())
    prioridad = {"Abierta": 0, "En curso": 1, "Pasada / Finalizada": 2}
    lista_final.sort(key=lambda x: (prioridad.get(x.get("estado", ""), 3), x.get("institucion", "")))

    salida = {
        "actualizado_utc": datetime.now(timezone.utc).strftime("%Y-%m-%d %H:%M UTC"),
        "total": len(lista_final),
        "convocatorias": lista_final,
    }

    with open("oposiciones.json", "w", encoding="utf-8") as f:
        json.dump(salida, f, ensure_ascii=False, indent=2)

    print(f"Total convocatorias guardadas: {len(lista_final)}")


if __name__ == "__main__":
    main()
