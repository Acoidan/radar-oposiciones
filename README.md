# Radar Oposiciones Canarias (Gran Canaria)

Aplicación web móvil y rastreador automático para consultar y filtrar convocatorias de empleo público, oposiciones y bolsas/listas de reserva vinculadas al **Gobierno de Canarias**, el **Cabildo Insular de Gran Canaria** y los **21 ayuntamientos de Gran Canaria**, manteniendo un historial clasificado por estado (**Abierta**, **En curso** y **Pasada / Finalizada**).

## Características principales

* **Interfaz móvil con filtros y paginación:**
  * Búsqueda por puesto, institución o palabra clave.
  * Filtros rápidos por temática (*Administrativo / Auxiliar*, *Informática / TIC*, *Bolsas / Reservas*).
  * Filtro por **institución** (Gobierno de Canarias, Cabildo Insular de Gran Canaria y los 21 municipios de la isla) y por **estado** (*Abierta*, *En curso*, *Pasada / Finalizada*).
  * Paginación de **15 resultados por página** y botón **Sincronizar** para forzar la lectura de los últimos datos.
  * Lista compatible con **Añadir a pantalla de inicio** en el navegador móvil.
* **Actualización automática en segundo plano (GitHub Actions):**
  * Un flujo programado ejecuta `scraper.py` de forma periódica (y permite lanzarlo manualmente mediante `workflow_dispatch`).
  * Combina el rastreo de sedes/tablones oficiales, el portal de convocatorias en curso de Función Pública de Canarias y feeds oficiales (BOE / BOC), conservando el historial previo en `oposiciones.json`.

## Estructura del proyecto

* `index.html`: interfaz web móvil (`GitHub Pages`) que consume `oposiciones.json` y renderiza los filtros, KPIs y paginación.
* `scraper.py`: script en Python que recolecta, clasifica por institución, categoría y estado, y actualiza `oposiciones.json`.
* `oposiciones.json`: archivo JSON generado automáticamente con el historial y los procesos detectados.
* `.github/workflows/actualizar.yml`: automatización de GitHub Actions que ejecuta el rastreador y guarda los cambios en el repositorio.

## Puesta en marcha

1. **Sube los archivos** (`index.html`, `scraper.py` y `.github/workflows/actualizar.yml`) a la rama `main` del repositorio.
2. **Ejecuta el flujo de trabajo** desde la pestaña **Actions** (`Actualizar Oposiciones Gran Canaria` → *Run workflow*) para generar o refrescar `oposiciones.json`.
3. **Activa GitHub Pages** en **Settings → Pages**, seleccionando la rama `main` y la carpeta `/ (root)`.
4. **Abre la URL de GitHub Pages en el móvil** (`https://<usuario>.github.io/<repositorio>/`) y guárdala como acceso directo en la pantalla de inicio.

## Aviso sobre los datos

Los resultados proceden de fuentes públicas oficiales (portales institucionales, tablones y boletines) y de clasificaciones automáticas por palabras clave. Antes de presentar solicitudes o dar por cerrado un plazo, conviene verificar siempre la resolución o publicación original en el enlace oficial correspondiente.
