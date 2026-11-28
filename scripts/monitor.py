#!/usr/bin/env python3
"""
Radar Smartphones MX — Monitor automático de precios y ofertas en México.
Líneas: Manuel (compacto + Gemini AI Pro + Drive/OneDrive) y Jael (compacto + Office/Drive + durabilidad).
Solo usa librería estándar de Python 3 para ejecución rápida y gratuita en GitHub Actions.
"""

from __future__ import annotations

import datetime as dt
import html
import json
import os
import re
import sys
import urllib.error
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = ROOT / "docs" / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)

RADAR_FILE = DATA_DIR / "radar.json"
HISTORY_FILE = DATA_DIR / "history.json"
ALERTS_LOG_FILE = DATA_DIR / "alerts_sent.json"

USER_AGENT = "RadarSmartphonesMX/1.0 (+https://github.com/PRGgeofisica/radar-smartphones-mx)"

# Catálogo maestro de smartphones compactos (manos pequeñas) con garantía oficial en México
MODELS = [
    {
        "id": "pixel-11-pro",
        "name": "Google Pixel 11 Pro",
        "brand": "Google",
        "generation": "Actual (Ago 2026)",
        "status": "activo",
        "lines": ["manuel", "jael"],
        "priority": {"manuel": 1, "jael": 3},
        "storage_base": "256 GB",
        "screen": '6.3" Super Actua OLED 120Hz',
        "weight_g": 199,
        "dimensions_mm": "152.8 × 72.0 × 8.5 mm",
        "chip": "Google Tensor G6 (TSMC) + Titan M3",
        "ram": "16 GB",
        "battery": "~4,950 mAh · Carga inalámbrica Pixelsnap",
        "updates": "7 años Android (hasta 2033)",
        "official_price_mxn": 27999,
        "target_price_mxn": 15000,
        "dream_price_mxn": 13000,
        "why_fits": "Tamaño compacto Pro (sin ser XL), integración total con Gemini AI Pro, mejores fotos automáticas y 256 GB de entrada.",
        "watch_out": "Verificar que sea versión oficial MX (Google Store / Liverpool / Amazon MX vendido por Amazon / Coppel / Telcel) para conservar garantía nacional.",
        "links": {
            "google_store": "https://store.google.com/mx/product/pixel_11_pro?hl=es-419",
            "amazon_mx": "https://www.amazon.com.mx/s?k=Google+Pixel+11+Pro&rh=p_6%3AAVANZADA",
            "amazon_clean": "https://www.amazon.com.mx/s?k=Google+Pixel+11+Pro",
            "keepa": "https://keepa.com/#!search/11-Google%20Pixel%2011%20Pro",
            "mercadolibre": "https://listado.mercadolibre.com.mx/google-pixel-11-pro#D[A:google%20pixel%2011%20pro]",
            "liverpool": "https://www.liverpool.com.mx/tienda?s=pixel+11+pro",
            "promodescuentos": "https://www.promodescuentos.com/search?q=pixel+11+pro",
        },
        "match_patterns": [r"\bpixel\s*11\s*pro\b"],
        "exclude_patterns": [r"\bxl\b", r"\bfold\b"],
    },
    {
        "id": "pixel-10-pro",
        "name": "Google Pixel 10 Pro",
        "brand": "Google",
        "generation": "Anterior (Ago 2025)",
        "status": "activo",
        "lines": ["manuel"],
        "priority": {"manuel": 2, "jael": 4},
        "storage_base": "128 / 256 GB",
        "screen": '6.3" Super Actua OLED 120Hz',
        "weight_g": 207,
        "dimensions_mm": "152.8 × 72.0 × 8.5 mm",
        "chip": "Google Tensor G5 (TSMC 3nm)",
        "ram": "16 GB",
        "battery": "4,870 mAh · Pixelsnap Qi2",
        "updates": "7 años Android (hasta 2032)",
        "official_price_mxn": 25999,
        "target_price_mxn": 13500,
        "dream_price_mxn": 11500,
        "why_fits": "Mismo tamaño compacto 6.3\", 16 GB RAM y cámaras Pro que el 11 Pro. Cuando baja a $12k–$13.5k MXN ofrece relación calidad-precio brutal.",
        "watch_out": "Evitar versión de 128 GB si puedes conseguir la de 256 GB por poca diferencia; revisar que no sea importado de EE. UU.",
        "links": {
            "google_store": "https://store.google.com/mx/product/pixel_10_pro?hl=es-419",
            "amazon_clean": "https://www.amazon.com.mx/s?k=Google+Pixel+10+Pro",
            "keepa": "https://keepa.com/#!search/11-Google%20Pixel%2010%20Pro",
            "mercadolibre": "https://listado.mercadolibre.com.mx/google-pixel-10-pro",
            "liverpool": "https://www.liverpool.com.mx/tienda?s=pixel+10+pro",
            "promodescuentos": "https://www.promodescuentos.com/search?q=pixel+10+pro",
        },
        "match_patterns": [r"\bpixel\s*10\s*pro\b"],
        "exclude_patterns": [r"\bxl\b", r"\bfold\b"],
    },
    {
        "id": "pixel-11",
        "name": "Google Pixel 11",
        "brand": "Google",
        "generation": "Actual (Ago 2026)",
        "status": "activo",
        "lines": ["manuel", "jael"],
        "priority": {"manuel": 3, "jael": 3},
        "storage_base": "256 GB",
        "screen": '6.3" OLED 120Hz',
        "weight_g": 195,
        "dimensions_mm": "152.8 × 72.0 × 8.5 mm",
        "chip": "Google Tensor G6 (TSMC)",
        "ram": "12 GB",
        "battery": "4,985 mAh · Carga 30W",
        "updates": "7 años Android (hasta 2033)",
        "official_price_mxn": 21999,
        "target_price_mxn": 13000,
        "dream_price_mxn": 11500,
        "why_fits": "Ya incluye cámara triple con telefoto, 256 GB base, batería grande de 4,985 mAh y suele desplomarse primero abajo de $13,000 MXN.",
        "watch_out": "12 GB de RAM vs 16 GB del Pro, y sin pantalla LTPO/telefoto 5x del Pro — aun así sobradísimo si no juegas.",
        "links": {
            "google_store": "https://store.google.com/mx/category/phones?hl=es-419",
            "amazon_clean": "https://www.amazon.com.mx/s?k=Google+Pixel+11+256GB",
            "keepa": "https://keepa.com/#!search/11-Google%20Pixel%2011",
            "mercadolibre": "https://listado.mercadolibre.com.mx/google-pixel-11",
            "liverpool": "https://www.liverpool.com.mx/tienda?s=pixel+11",
            "promodescuentos": "https://www.promodescuentos.com/search?q=pixel+11",
        },
        "match_patterns": [r"\bpixel\s*11\b(?!\s*pro)(?!\s*a)"],
        "exclude_patterns": [r"\bpro\b", r"\bxl\b", r"\bfold\b"],
    },
    {
        "id": "galaxy-s26",
        "name": "Samsung Galaxy S26",
        "brand": "Samsung",
        "generation": "Actual (Feb 2026)",
        "status": "activo",
        "lines": ["jael", "manuel"],
        "priority": {"manuel": 2, "jael": 1},
        "storage_base": "256 GB",
        "screen": '6.3" Dynamic AMOLED 2X 120Hz',
        "weight_g": 167,
        "dimensions_mm": "149.6 × 71.7 × 7.2 mm",
        "chip": "Snapdragon 8 Elite Gen 5 (3nm)",
        "ram": "12 GB",
        "battery": "4,300 mAh · Vapor Chamber +29%",
        "updates": "7 años Android (hasta 2033)",
        "official_price_mxn": 21999,
        "target_price_mxn": 14000,
        "dream_price_mxn": 12000,
        "why_fits": "El rey compacto ultraligero (167 g, igual que el S23 de Jael y más ligero que el iPhone 14). Integración nativa con Microsoft 365/OneDrive + Gemini AI y potencia para durar 4+ años.",
        "watch_out": "Cuando salga el Galaxy S27 en febrero 2027, el S26 suele caer a su punto más bajo con garantía oficial Samsung México.",
        "links": {
            "samsung_store": "https://www.samsung.com/mx/smartphones/galaxy-s26/",
            "amazon_clean": "https://www.amazon.com.mx/s?k=Samsung+Galaxy+S26+256GB",
            "keepa": "https://keepa.com/#!search/11-Samsung%20Galaxy%20S26",
            "mercadolibre": "https://listado.mercadolibre.com.mx/samsung-galaxy-s26",
            "liverpool": "https://www.liverpool.com.mx/tienda?s=galaxy+s26",
            "promodescuentos": "https://www.promodescuentos.com/search?q=galaxy+s26",
        },
        "match_patterns": [r"\b(?:samsung\s+)?(?:galaxy\s+)?s26\b(?!\s*(?:ultra|\+|plus|fe|edge))"],
        "exclude_patterns": [r"\bultra\b", r"\bs26\+", r"\bs26\s*plus\b", r"\bfe\b", r"\bedge\b"],
    },
    {
        "id": "galaxy-s25",
        "name": "Samsung Galaxy S25",
        "brand": "Samsung",
        "generation": "Anterior (Ene 2025)",
        "status": "activo",
        "lines": ["jael"],
        "priority": {"manuel": 4, "jael": 2},
        "storage_base": "128 / 256 GB",
        "screen": '6.2" Dynamic AMOLED 2X 120Hz',
        "weight_g": 162,
        "dimensions_mm": "146.9 × 70.5 × 7.2 mm",
        "chip": "Snapdragon 8 Elite (3nm)",
        "ram": "12 GB",
        "battery": "4,000 mAh",
        "updates": "7 años Android (hasta 2032)",
        "official_price_mxn": 19999,
        "target_price_mxn": 12000,
        "dream_price_mxn": 10500,
        "why_fits": "El más compacto y ligero de todos (162 g). Ideal para Jael si aparece en remate de liquidación de 256 GB abajo de $12,000 MXN.",
        "watch_out": "Preferir versión de 256 GB (la de 128 GB se llena rápido con archivos de oficina y WhatsApp) y verificar que sea nuevo sellado MX, no reacondicionado.",
        "links": {
            "samsung_store": "https://www.samsung.com/mx/smartphones/galaxy-s25/buy/",
            "amazon_clean": "https://www.amazon.com.mx/s?k=Samsung+Galaxy+S25+256GB",
            "keepa": "https://keepa.com/#!search/11-Samsung%20Galaxy%20S25",
            "mercadolibre": "https://listado.mercadolibre.com.mx/samsung-galaxy-s25",
            "liverpool": "https://www.liverpool.com.mx/tienda?s=galaxy+s25",
            "promodescuentos": "https://www.promodescuentos.com/search?q=galaxy+s25",
        },
        "match_patterns": [r"\b(?:samsung\s+)?(?:galaxy\s+)?s25\b(?!\s*(?:ultra|\+|plus|fe|edge))"],
        "exclude_patterns": [r"\bultra\b", r"\bs25\+", r"\bs25\s*plus\b", r"\bfe\b", r"\bedge\b"],
    },
    {
        "id": "xiaomi-17",
        "name": "Xiaomi 17 (Compacto)",
        "brand": "Xiaomi",
        "generation": "Actual (2026 MX)",
        "status": "activo",
        "lines": ["jael", "manuel"],
        "priority": {"manuel": 3, "jael": 2},
        "storage_base": "256 / 512 GB",
        "screen": '6.3" OLED 1.5K 120Hz',
        "weight_g": 191,
        "dimensions_mm": "Compacto 6.3\"",
        "chip": "Snapdragon 8 Elite Gen 5 (3nm)",
        "ram": "12 / 16 GB",
        "battery": "Batería silicio-carbono de altísima duración + carga rápida",
        "updates": "Soporte oficial Xiaomi México",
        "official_price_mxn": 21999,
        "target_price_mxn": 14500,
        "dream_price_mxn": 12500,
        "why_fits": "Alternativa compacta fuera de Samsung/Google: potencia Snapdragon tope, cámara Leica y batería gigantesca para aguantar jornadas pesadas de oficina y reuniones sin cargar a mediodía.",
        "watch_out": "Confirmar que sea versión Global/MX (mi.com/mx, Walmart MX, Amazon MX, Liverpool) y no versión China importada para conservar garantía nacional.",
        "links": {
            "xiaomi_store": "https://www.mi.com/mx/product/xiaomi-17/",
            "amazon_clean": "https://www.amazon.com.mx/s?k=Xiaomi+17+5G",
            "keepa": "https://keepa.com/#!search/11-Xiaomi%2017",
            "mercadolibre": "https://listado.mercadolibre.com.mx/xiaomi-17",
            "liverpool": "https://www.liverpool.com.mx/tienda?s=xiaomi+17",
            "promodescuentos": "https://www.promodescuentos.com/search?q=xiaomi+17",
        },
        "match_patterns": [r"\bxiaomi\s*17\b(?!\s*(?:ultra|pro\s*max|t))"],
        "exclude_patterns": [r"\bultra\b", r"\bpro\s*max\b", r"\bredmi\b", r"\bpoco\b"],
    },
    {
        "id": "galaxy-s27",
        "name": "Samsung Galaxy S27 (Radar 2027)",
        "brand": "Samsung",
        "generation": "Próximo (Feb 2027)",
        "status": "proximo",
        "lines": ["jael", "manuel"],
        "priority": {"manuel": 3, "jael": 2},
        "storage_base": "256 GB (esperado)",
        "screen": '6.3" Compacto (esperado)',
        "weight_g": 168,
        "dimensions_mm": "Compacto (~150 mm)",
        "chip": "Snapdragon 8 Elite Gen 6 (esperado)",
        "ram": "12 GB",
        "battery": "Por confirmar (vigilar salto a silicio-carbono)",
        "updates": "7 años Android (hasta 2034)",
        "official_price_mxn": 22999,
        "target_price_mxn": 15000,
        "dream_price_mxn": 13500,
        "why_fits": "Su salida en feb 2027 tiene doble beneficio: o trae salto real de batería, o desploma el precio del S26 al rango de $12k–$14k MXN.",
        "watch_out": "Evaluar si trae batería significativamente mayor (≥4,800 mAh) antes de pagar sobreprecio sobre el S26.",
        "links": {
            "samsung_store": "https://www.samsung.com/mx/smartphones/",
            "promodescuentos": "https://www.promodescuentos.com/search?q=galaxy+s27",
        },
        "match_patterns": [r"\b(?:samsung\s+)?(?:galaxy\s+)?s27\b(?!\s*(?:ultra|\+|plus|fe))"],
        "exclude_patterns": [r"\bultra\b", r"\bs27\+", r"\bplus\b", r"\bfe\b"],
    },
    {
        "id": "pixel-12-pro",
        "name": "Google Pixel 12 / 12 Pro (Radar 2027)",
        "brand": "Google",
        "generation": "Próximo (Ago 2027)",
        "status": "proximo",
        "lines": ["manuel", "jael"],
        "priority": {"manuel": 2, "jael": 4},
        "storage_base": "256 GB (esperado)",
        "screen": '6.3" Compacto Pro (esperado)',
        "weight_g": 198,
        "dimensions_mm": "Compacto (~153 mm)",
        "chip": "Google Tensor G7 (esperado)",
        "ram": "16 GB",
        "battery": "Por confirmar (vigilar batería + carga rápida)",
        "updates": "7 años Android (hasta 2034)",
        "official_price_mxn": 27999,
        "target_price_mxn": 15000,
        "dream_price_mxn": 13500,
        "why_fits": "Al lanzarse en agosto 2027 compararemos mejoras reales vs Pixel 11 Pro; si el cambio es menor, el Pixel 11 Pro será la compra maestra en Buen Fin 2027.",
        "watch_out": "No comprar de lanzamiento a precio lleno salvo cupón extremo + canje + Banamex.",
        "links": {
            "google_store": "https://store.google.com/mx/category/phones?hl=es-419",
            "promodescuentos": "https://www.promodescuentos.com/search?q=pixel+12",
        },
        "match_patterns": [r"\bpixel\s*12(?:\s*pro)?\b"],
        "exclude_patterns": [r"\bxl\b", r"\bfold\b"],
    },
]

# Feeds públicos oficiales (RSS sin scraping invasivo ni CAPTCHAs)
FEEDS = [
    {"name": "Promodescuentos Celulares", "type": "promodescuentos", "url": "https://www.promodescuentos.com/rss/grupo/celulares"},
    {"name": "Promodescuentos Tecnología", "type": "promodescuentos", "url": "https://www.promodescuentos.com/rss/grupo/tecnologia"},
    {"name": "Promodescuentos Hot", "type": "promodescuentos", "url": "https://www.promodescuentos.com/rss/hot"},
    {"name": "Promodescuentos Nuevas", "type": "promodescuentos", "url": "https://www.promodescuentos.com/rss/nuevas"},
    {"name": "Xataka México", "type": "news_deals", "url": "https://www.xataka.com.mx/feedburner.xml"},
    {
        "name": "Google News · Ofertas Pixel MX",
        "type": "news_deals",
        "url": "https://news.google.com/rss/search?q=(%22Pixel+11+Pro%22+OR+%22Pixel+10+Pro%22+OR+%22Pixel+11%22+OR+%22Pixel+12%22)+(oferta+OR+descuento+OR+precio+OR+remate)+Mexico&hl=es-419&gl=MX&ceid=MX:es-419",
    },
    {
        "name": "Google News · Ofertas Galaxy S MX",
        "type": "news_deals",
        "url": "https://news.google.com/rss/search?q=(%22Galaxy+S26%22+OR+%22Galaxy+S25%22+OR+%22Galaxy+S27%22)+(oferta+OR+descuento+OR+precio+OR+remate)+Mexico&hl=es-419&gl=MX&ceid=MX:es-419",
    },
    {
        "name": "Google News · Ofertas Xiaomi 17 MX",
        "type": "news_deals",
        "url": "https://news.google.com/rss/search?q=%22Xiaomi+17%22+(oferta+OR+descuento+OR+precio+OR+Mexico)&hl=es-419&gl=MX&ceid=MX:es-419",
    },
    {
        "name": "Google News · Promos Banamex MX",
        "type": "bank_promos",
        "url": "https://news.google.com/rss/search?q=(Banamex+OR+Citibanamex)+(bonificacion+OR+cashback+OR+descuento)+(Amazon+OR+%22Mercado+Libre%22+OR+Liverpool+OR+%22Hot+Sale%22+OR+%22Buen+Fin%22+OR+%22Prime+Day%22)&hl=es-419&gl=MX&ceid=MX:es-419",
    },
]

# Precios de referencia iniciales verificados en México (para que el histórico arranque con contexto real)
SEED_SNAPSHOTS = [
    {
        "id": "seed-s26-palacio-2026-11-28",
        "date": "2026-11-28",
        "model_id": "galaxy-s26",
        "model_name": "Samsung Galaxy S26",
        "title": "El Palacio de Hierro: Samsung Galaxy S26 desbloqueado (Black Friday 2026)",
        "store": "El Palacio de Hierro",
        "price_mxn": 15749,
        "warranty_mx": "oficial",
        "banamex_mention": False,
        "source": "Promodescuentos Celulares",
        "url": "https://www.promodescuentos.com/search?q=galaxy+s26",
        "lines": ["jael", "manuel"],
        "compact": True,
    },
    {
        "id": "seed-pixel11-amazon-2026-11-27",
        "date": "2026-11-27",
        "model_id": "pixel-11",
        "model_name": "Google Pixel 11",
        "title": "Referencia Black Friday MX: Google Pixel 11 256 GB en ofertas Amazon / ML",
        "store": "Amazon México",
        "price_mxn": 13850,
        "warranty_mx": "oficial",
        "banamex_mention": False,
        "source": "Referencia Mercado MX",
        "url": "https://www.amazon.com.mx/s?k=Google+Pixel+11+256GB",
        "lines": ["manuel", "jael"],
        "compact": True,
    },
    {
        "id": "seed-pixel10pro-ref-2026-11-28",
        "date": "2026-11-28",
        "model_id": "pixel-10-pro",
        "model_name": "Google Pixel 10 Pro",
        "title": "Referencia mercado MX: Google Pixel 10 Pro (verificar garantía nacional vs importado)",
        "store": "Doto / Mercado MX",
        "price_mxn": 15269,
        "warranty_mx": "revisar",
        "banamex_mention": False,
        "source": "Referencia Mercado MX",
        "url": "https://www.amazon.com.mx/s?k=Google+Pixel+10+Pro",
        "lines": ["manuel"],
        "compact": True,
    },
]

ACCESSORY_BLOCKLIST = re.compile(
    r"\b(funda|case|carcasa|mica|vidrio|templado|protector|cargador|cable|adaptador|watch|reloj|"
    r"buds|audifonos|audífonos|correa|soporte|tripie|tripié|power\s*bank|bateria\s*externa|"
    r"batería\s*externa|lente\s*externo|airtag|tag|tablet|tab\s*s|chromebook|googlebook)\b",
    re.IGNORECASE,
)

OFFICIAL_STORES = [
    "google store", "samsung", "xiaomi", "mi.com", "liverpool", "palacio de hierro", "coppel",
    "telcel", "at&t", "sears", "sanborns", "office depot", "costco",
    "walmart", "bodega aurrera", "suburbia", "best buy", "sam's", "sams",
]
VERIFY_STORES = ["amazon", "mercado libre", "mercadolibre", "doto", "telmov", "claro shop", "claroshop", "elektra"]
IMPORT_STORES = ["aliexpress", "ebay", "ubuy", "amazon ee", "amazon us", "amazon estados unidos", "importado", "importación", "shein", "temu", "tradingshenzhen"]

BANAMEX_RE = re.compile(r"\b(banamex|citibanamex|citi\s*banamex)\b", re.IGNORECASE)
BANK_PROMO_RE = re.compile(r"\b(banamex|citibanamex|bonificaci[oó]n|cashback|paypal|cup[oó]n|cupones|msi|meses sin intereses)\b", re.IGNORECASE)
REFURB_RE = re.compile(r"\b(reacondicionado|refurbished|usado|seminuevo|open\s*box|caja\s*abierta|renovado)\b", re.IGNORECASE)


def fetch_xml(url: str) -> bytes | None:
    req = urllib.request.Request(url, headers={"User-Agent": USER_AGENT, "Accept-Language": "es-MX,es;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=12) as resp:
            return resp.read()
    except Exception as exc:
        print(f"[WARN] No se pudo leer {url}: {exc}", file=sys.stderr)
        return None


def parse_price_mxn(raw_price: str | None, text: str) -> int | None:
    candidates: list[int] = []
    if raw_price:
        cleaned = re.sub(r"[^\d.]", "", raw_price.replace(",", ""))
        if cleaned:
            try:
                val = int(float(cleaned))
                if 5000 <= val <= 45000:
                    candidates.append(val)
            except ValueError:
                pass
    for match in re.finditer(r"(?:\$|MXN\s*\$?|pesos\s*)([0-9]{1,2}[,\.][0-9]{3})(?:\.[0-9]{2})?", text, re.IGNORECASE):
        num = int(re.sub(r"[^\d]", "", match.group(1)))
        if 5000 <= num <= 45000:
            candidates.append(num)
    for match in re.finditer(r"([0-9]{2},[0-9]{3})\s*pesos", text, re.IGNORECASE):
        num = int(match.group(1).replace(",", ""))
        if 5000 <= num <= 45000:
            candidates.append(num)
    return min(candidates) if candidates else None


def classify_warranty(store: str, text: str) -> str:
    combined = f"{store} {text}".lower()
    if any(k in combined for k in IMPORT_STORES):
        return "importado"
    if REFURB_RE.search(combined):
        return "reacondicionado"
    if any(k in combined for k in OFFICIAL_STORES):
        return "oficial"
    if any(k in combined for k in VERIFY_STORES):
        if "tienda oficial" in combined or "vendido por amazon" in combined or "enviado por amazon méxico" in combined:
            return "oficial"
        return "revisar"
    return "revisar"


def match_model(text: str) -> dict | None:
    if ACCESSORY_BLOCKLIST.search(text):
        return None
    low = text.lower()
    for model in MODELS:
        if any(re.search(pat, low, re.IGNORECASE) for pat in model["match_patterns"]):
            if any(re.search(ex, low, re.IGNORECASE) for ex in model["exclude_patterns"]):
                return None
            return model
    return None


def strip_html(raw: str) -> str:
    txt = re.sub(r"<[^>]+>", " ", raw or "")
    return re.sub(r"\s+", " ", html.unescape(txt)).strip()


def extract_store_from_title(title: str) -> str:
    for store in [
        "El Palacio de Hierro", "Liverpool", "Amazon", "Mercado Libre", "Google Store",
        "Samsung", "Coppel", "Telcel", "AT&T", "Sears", "Sanborns", "Office Depot",
        "Walmart", "Suburbia", "Costco", "Doto", "Telmov", "AliExpress", "eBay",
    ]:
        if store.lower() in title.lower():
            return store
    return "Tienda MX"


def parse_feed(feed: dict) -> tuple[list[dict], list[dict]]:
    """Devuelve (ofertas_modelos, promos_banamex)."""
    raw = fetch_xml(feed["url"])
    if not raw:
        return [], []
    try:
        root = ET.fromstring(raw)
    except ET.ParseError as exc:
        print(f"[WARN] XML inválido en {feed['name']}: {exc}", file=sys.stderr)
        return [], []

    deals: list[dict] = []
    bank_news: list[dict] = []

    for item in root.findall(".//item"):
        title = strip_html(item.findtext("title", ""))
        link = (item.findtext("link") or "").strip()
        pub_date = (item.findtext("pubDate") or "").strip()
        desc = strip_html(item.findtext("description", ""))

        merchant_attrib = {}
        for child in item:
            if child.tag.endswith("merchant"):
                merchant_attrib = child.attrib
                break

        store = merchant_attrib.get("name") or extract_store_from_title(f"{title} {desc}")
        raw_price = merchant_attrib.get("price")
        combined = f"{title} {desc}"

        if feed["type"] == "bank_promos":
            if BANAMEX_RE.search(combined):
                bank_news.append({
                    "title": title,
                    "url": link,
                    "pub_date": pub_date,
                    "source": feed["name"],
                })
            continue

        model = match_model(title) or match_model(combined)
        if not model:
            continue

        price = parse_price_mxn(raw_price, combined)
        warranty = classify_warranty(store, combined)
        temp_match = re.match(r"^\s*(-?\d+°)\s*-\s*", title)
        temperature = temp_match.group(1) if temp_match else None
        clean_title = re.sub(r"^\s*-?\d+°\s*-\s*", "", title).strip()

        kind = "oferta" if (feed["type"] == "promodescuentos" or price is not None) else "noticia"
        deals.append({
            "id": re.sub(r"[^a-zA-Z0-9]+", "-", f"{model['id']}-{clean_title[:48]}").strip("-").lower(),
            "date": dt.datetime.now(dt.timezone.utc).strftime("%Y-%m-%d"),
            "pub_date": pub_date,
            "kind": kind,
            "model_id": model["id"],
            "model_name": model["name"],
            "title": clean_title,
            "store": store,
            "price_mxn": price,
            "warranty_mx": warranty,
            "banamex_mention": bool(BANAMEX_RE.search(combined)),
            "bank_promo_mention": bool(BANK_PROMO_RE.search(combined)),
            "temperature": temperature,
            "source": feed["name"],
            "url": link,
            "lines": model["lines"],
            "compact": True,
        })

    return deals, bank_news


def load_json(path: Path, default):
    if path.exists():
        try:
            return json.loads(path.read_text(encoding="utf-8"))
        except Exception:
            return default
    return default


def send_optional_alerts(alerts: list[dict]) -> None:
    if not alerts:
        return
    sent_ids: set[str] = set(load_json(ALERTS_LOG_FILE, []))
    new_alerts = [a for a in alerts if a["id"] not in sent_ids]
    if not new_alerts:
        return

    ntfy_topic = os.environ.get("NTFY_TOPIC", "").strip()
    tg_token = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
    tg_chat = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

    for alert in new_alerts[:5]:
        price_str = f"${alert['price_mxn']:,} MXN" if alert.get("price_mxn") else "Revisar precio"
        lines_str = " / ".join(x.capitalize() for x in alert["lines"])
        msg = (
            f"🎯 {alert['model_name']} — {price_str}\n"
            f"Tienda: {alert['store']} (Garantía: {alert['warranty_mx']})\n"
            f"Línea: {lines_str}\n"
            f"{alert['title']}\n{alert['url']}"
        )
        if ntfy_topic:
            try:
                req = urllib.request.Request(
                    f"https://ntfy.sh/{urllib.parse.quote(ntfy_topic)}",
                    data=msg.encode("utf-8"),
                    headers={
                        "Title": f"Oferta Compacto MX: {alert['model_name']}",
                        "Priority": "high",
                        "Click": alert["url"],
                    },
                )
                urllib.request.urlopen(req, timeout=10)
                print(f"[INFO] Alerta ntfy enviada para {alert['id']}")
            except Exception as exc:
                print(f"[WARN] Error enviando alerta ntfy: {exc}", file=sys.stderr)

        if tg_token and tg_chat:
            try:
                payload = urllib.parse.urlencode({"chat_id": tg_chat, "text": msg}).encode("utf-8")
                req = urllib.request.Request(f"https://api.telegram.org/bot{tg_token}/sendMessage", data=payload)
                urllib.request.urlopen(req, timeout=10)
                print(f"[INFO] Alerta Telegram enviada para {alert['id']}")
            except Exception as exc:
                print(f"[WARN] Error enviando alerta Telegram: {exc}", file=sys.stderr)

        sent_ids.add(alert["id"])

    ALERTS_LOG_FILE.write_text(json.dumps(sorted(sent_ids)[-500:], ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    now_utc = dt.datetime.now(dt.timezone.utc)
    now_mx = now_utc - dt.timedelta(hours=6)

    all_deals: list[dict] = []
    all_bank_news: list[dict] = []
    feed_status: list[dict] = []

    for feed in FEEDS:
        deals, bank_news = parse_feed(feed)
        all_deals.extend(deals)
        all_bank_news.extend(bank_news)
        feed_status.append({
            "name": feed["name"],
            "deals_found": len(deals),
            "bank_items": len(bank_news),
        })

    # Deduplicar por URL y priorizar ofertas con precio + garantía MX
    seen_urls: set[str] = set()
    unique_deals: list[dict] = []
    for d in all_deals:
        key = d["url"] or d["id"]
        if key in seen_urls:
            continue
        seen_urls.add(key)
        unique_deals.append(d)

    warranty_rank = {"oficial": 0, "revisar": 1, "reacondicionado": 2, "importado": 3}
    unique_deals.sort(
        key=lambda d: (
            0 if d.get("kind") == "oferta" else 1,
            0 if d.get("price_mxn") else 1,
            warranty_rank.get(d.get("warranty_mx", "revisar"), 2),
            d.get("price_mxn") or 999999,
        )
    )

    # Actualizar historial persistente (solo entradas con precio válido y no importado/reacondicionado)
    history: list[dict] = load_json(HISTORY_FILE, [])
    if not history:
        history = list(SEED_SNAPSHOTS)

    existing_keys = {(h.get("date"), h.get("model_id"), h.get("store"), h.get("price_mxn")) for h in history}
    for d in unique_deals:
        if d.get("price_mxn"):
            k = (d["date"], d["model_id"], d["store"], d["price_mxn"])
            if k not in existing_keys:
                history.append({
                    "id": d["id"],
                    "date": d["date"],
                    "model_id": d["model_id"],
                    "model_name": d["model_name"],
                    "title": d["title"],
                    "store": d["store"],
                    "price_mxn": d["price_mxn"],
                    "warranty_mx": d["warranty_mx"],
                    "banamex_mention": d["banamex_mention"],
                    "source": d["source"],
                    "url": d["url"],
                    "lines": d["lines"],
                    "compact": True,
                })
                existing_keys.add(k)

    # Mantener orden cronológico reciente y tope razonable
    history = sorted(history, key=lambda x: (x.get("date", ""), -(x.get("price_mxn") or 999999)), reverse=True)[:1000]
    HISTORY_FILE.write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")

    # Calcular estadísticas por modelo (mejor precio con garantía MX, mínimo histórico, ofertas recientes)
    models_out: list[dict] = []
    trigger_alerts: list[dict] = []

    for model in MODELS:
        mid = model["id"]
        model_hist = [h for h in history if h["model_id"] == mid and h.get("price_mxn")]
        mx_valid = [h for h in model_hist if h.get("warranty_mx") in ("oficial", "revisar")]
        official_only = [h for h in model_hist if h.get("warranty_mx") == "oficial"]

        best_mx = min(mx_valid, key=lambda x: x["price_mxn"]) if mx_valid else None
        best_official = min(official_only, key=lambda x: x["price_mxn"]) if official_only else None
        latest_live = [d for d in unique_deals if d["model_id"] == mid]

        for d in latest_live:
            if (
                d.get("price_mxn")
                and d["warranty_mx"] in ("oficial", "revisar")
                and d["price_mxn"] <= model["target_price_mxn"]
            ):
                trigger_alerts.append(d)

        entry = dict(model)
        entry.pop("match_patterns", None)
        entry.pop("exclude_patterns", None)
        entry["best_mx_observed"] = best_mx
        entry["best_official_observed"] = best_official
        entry["observations_count"] = len(model_hist)
        entry["live_deals_count"] = len(latest_live)
        models_out.append(entry)

    # Deduplicar noticias Banamex
    seen_bank: set[str] = set()
    unique_bank: list[dict] = []
    for b in all_bank_news:
        if b["title"] not in seen_bank:
            seen_bank.add(b["title"])
            unique_bank.append(b)

    radar_payload = {
        "updated_at_utc": now_utc.strftime("%Y-%m-%dT%H:%M:%SZ"),
        "updated_at_mx": now_mx.strftime("%d/%m/%Y %H:%M hrs (CDMX)"),
        "profiles": {
            "manuel": {
                "name": "Manuel",
                "current_phone": 'iPhone 14 base (6.1" · 172 g)',
                "priority": "Ergonomía manos pequeñas, Gemini AI Pro, Google Drive + OneDrive/Office, videollamadas sin calentamiento, cero gaming móvil (usa Xbox / ROG Ally).",
                "target_range": "$12,000 – $15,000 MXN",
                "card": "Tarjeta de crédito Banamex",
                "top_pick": "Google Pixel 11 Pro (6.3\") / Galaxy S26 (6.3\")",
            },
            "jael": {
                "name": "Jael",
                "current_phone": 'Samsung Galaxy S23 base (6.1" · 168 g · ~3 años)',
                "priority": "Trabajo administrativo pesado (Office, Drive, archivos, reuniones), alta durabilidad (3–5 años sin trabarse) y formato compacto cómodo.",
                "target_range": "$12,000 – $15,000 MXN",
                "card": "Tarjeta de crédito Banamex",
                "top_pick": "Samsung Galaxy S26 (6.3\" · 167 g) / Galaxy S25 / S27",
            },
        },
        "models": models_out,
        "live_deals": unique_deals[:60],
        "recent_price_history": history[:80],
        "banamex_promos": unique_bank[:12],
        "feeds_status": feed_status,
        "calendar_2027": [
            {
                "month": "Febrero 2027",
                "event": "Lanzamiento Samsung Galaxy S27",
                "impact": "El Galaxy S26 (compacto ideal para Jael y alternativa para Manuel) entra en liquidación en Samsung MX, Liverpool y Amazon MX.",
                "lines": ["jael", "manuel"],
            },
            {
                "month": "Mayo 2027",
                "event": "Hot Sale México + Bonificación Banamex",
                "impact": "Históricamente el primer gran desplome del año: Banamex suele dar 10%–15% de bonificación en compras a MSI acumulable con cupones de tienda.",
                "lines": ["manuel", "jael"],
            },
            {
                "month": "Julio 2027",
                "event": "Amazon Prime Day México",
                "impact": "Excelente ventana para Pixel 11 Pro y Galaxy S26 vendidos por Amazon México (garantía oficial) + bonificación bancaria.",
                "lines": ["manuel", "jael"],
            },
            {
                "month": "Agosto 2027",
                "event": "Lanzamiento Google Pixel 12 / 12 Pro",
                "impact": "Momento clave para comparar specs reales: si Pixel 12 Pro es incremental, el Pixel 11 Pro se desploma al rango objetivo de $12k–$15k MXN.",
                "lines": ["manuel"],
            },
            {
                "month": "Noviembre 2027",
                "event": "El Buen Fin + Black Friday + Cyber Monday",
                "impact": "El piso anual más agresivo con combos Banamex (15%–20% bonificación) + cupones en Liverpool, Palacio de Hierro, Mercado Libre Oficial y Amazon MX.",
                "lines": ["manuel", "jael"],
            },
        ],
    }

    RADAR_FILE.write_text(json.dumps(radar_payload, ensure_ascii=False, indent=2), encoding="utf-8")
    send_optional_alerts(trigger_alerts)

    print(
        f"[OK] Radar actualizado ({radar_payload['updated_at_mx']}): "
        f"{len(unique_deals)} ofertas en vivo, {len(history)} registros históricos, "
        f"{len(unique_bank)} notas Banamex."
    )
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
