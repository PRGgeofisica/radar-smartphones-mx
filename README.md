# Radar Compactos MX — Manuel & Jael

Aplicativo web instalable (**PWA**) + monitor automático en **GitHub Actions** para rastrear precios reales en México (con garantía nacional) de smartphones compactos de gama alta, incluyendo simulador de bonificación **Banamex** y comparativa anti-sobrepago entre generaciones 2026–2027.

- **Aplicativo (GitHub Pages):** https://prggeofisica.github.io/radar-smartphones-mx/
- **Línea Manuel:** iPhone 14 base → **Google Pixel 11 Pro (6.3")** / Pixel 10 Pro / Galaxy S26 / Xiaomi 17 (ergonomía para manos pequeñas, Gemini AI Pro, Google Drive + OneDrive/Office, sin gaming móvil).
- **Línea Jael:** Galaxy S23 base → **Samsung Galaxy S26 (6.3" · 167 g)** / **Xiaomi 17 (6.3")** / **Google Pixel 11 Pro y 11 (6.3")** / Galaxy S25 / Galaxy S27 (productividad administrativa pesada, Office/Drive, reuniones, 3–5 años de durabilidad).

## Cómo instalarlo como app en iPhone y Android

- **iPhone (Safari):** Abre https://prggeofisica.github.io/radar-smartphones-mx/ → toca **Compartir** → **Agregar a pantalla de inicio**.
- **Android / Galaxy S23 (Chrome):** Abre el mismo enlace → menú `⋮` → **Instalar aplicación** o **Agregar a la pantalla principal**.

## Cómo funciona el monitoreo automático

El workflow [`.github/workflows/monitor.yml`](.github/workflows/monitor.yml) ejecuta `scripts/monitor.py` **1 vez al día (10:00 AM CDMX)** — 100% gratis e ilimitado en repositorio público — y también puede lanzarse manualmente desde la pestaña *Actions* en días de Hot Sale o Buen Fin:

1. Consulta feeds RSS públicos y oficiales en México (**Promodescuentos Celulares/Tecnología/Hot**, **Xataka México**, **Google News MX** para ofertas y campañas **Banamex**).
2. Filtra automáticamente accesorios y modelos gigantes (`XL`, `Ultra`, `Plus`, `Fold`, `Flip`) para quedarse con **flagships compactos**.
3. Clasifica cada oferta por **Garantía MX** (`oficial`, `revisar`, `importado`, `reacondicionado`) y detecta menciones de **Banamex / MSI / cupones**.
4. Actualiza `docs/data/radar.json` y el histórico acumulado en `docs/data/history.json`, refrescando el aplicativo automáticamente.

## Activar notificaciones push gratis en iPhone (opcional, 2 minutos)

Si quieres recibir una alerta en cuanto un equipo compacto con garantía MX baje de tu meta (`$12,000–$15,000 MXN`):

1. Instala la app gratuita **ntfy** en tu iPhone (App Store).
2. Suscríbete a un tema privado único (por ejemplo: `radar-mx-manuel-8492`).
3. En este repositorio ve a **Settings → Secrets and variables → Actions → New repository secret**:
   - Nombre: `NTFY_TOPIC`
   - Valor: el nombre de tu tema privado.
4. *(Alternativa)* También soporta Telegram configurando los secretos `TELEGRAM_BOT_TOKEN` y `TELEGRAM_CHAT_ID`.
