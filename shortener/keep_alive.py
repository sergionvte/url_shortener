"""Mantiene despierto el servicio en hostings que lo duermen sin tráfico (Render free).

Render duerme los web services gratuitos tras 15 min sin peticiones entrantes. Una
petición periódica a la URL pública lo evita. Tiene que ser la URL pública: una a
localhost no pasa por el proxy de Render y no cuenta como tráfico.

URL: `KEEP_ALIVE_URL` o, si está vacía, `RENDER_EXTERNAL_URL` (Render la define sola).
Sin ninguna de las dos (local, tests) o con `KEEP_ALIVE_INTERVAL=0`, no hace nada.

Lo arranca `gunicorn.conf.py` en el proceso maestro: un solo hilo por instancia, sea
cual sea el número de workers. Solo usa `os.environ`, sin cargar Django.
"""

from __future__ import annotations

import logging
import os
import threading
import urllib.request

logger = logging.getLogger("shortener.keep_alive")

DEFAULT_INTERVAL = 600  # s
MAX_INTERVAL = 840  # s; por debajo de los 15 min de inactividad de Render
_TIMEOUT = 30  # s; el primer arranque tras dormir puede tardar


def interval() -> int:
    """Segundos entre pings (`KEEP_ALIVE_INTERVAL`), acotado a 0..840. 0 = desactivado."""
    raw = os.environ.get("KEEP_ALIVE_INTERVAL", "").strip()
    try:
        value = int(raw) if raw else DEFAULT_INTERVAL
    except ValueError:
        logger.warning("KEEP_ALIVE_INTERVAL no es un entero: %r; uso %s", raw, DEFAULT_INTERVAL)
        value = DEFAULT_INTERVAL
    return max(0, min(value, MAX_INTERVAL))


def keep_alive_url() -> str | None:
    """URL a la que hacer ping, o None si el keep-alive está desactivado."""
    if interval() <= 0:
        return None
    base = (
        os.environ.get("KEEP_ALIVE_URL", "") or os.environ.get("RENDER_EXTERNAL_URL", "")
    ).strip()
    if not base:
        return None
    # Solo http(s): urllib también abriría file:// u otros esquemas.
    if not base.startswith(("https://", "http://")):
        logger.warning("keep-alive desactivado: URL no http(s): %r", base)
        return None
    return base.rstrip("/") + "/health/live"


def _ping(url: str) -> int:
    # El esquema ya se validó en keep_alive_url() (solo http/https).
    request = urllib.request.Request(url, headers={"User-Agent": "keep-alive"})  # noqa: S310
    with urllib.request.urlopen(request, timeout=_TIMEOUT) as response:  # noqa: S310
        return response.status


def run(url: str, every: float, stop: threading.Event | None = None) -> None:
    """Espera `every` segundos y hace ping, hasta que `stop` se active. Los fallos solo se registran."""
    stop = stop or threading.Event()
    while not stop.wait(every):
        try:
            logger.debug("keep-alive %s -> %s", url, _ping(url))
        except Exception as exc:  # red caída, 5xx, timeout...: se reintenta en la siguiente vuelta
            logger.warning("keep-alive %s falló: %s", url, exc)


def start() -> threading.Thread | None:
    """Lanza el bucle en un hilo daemon si hay URL configurada."""
    url = keep_alive_url()
    if url is None:
        return None
    thread = threading.Thread(target=run, args=(url, interval()), name="keep-alive", daemon=True)
    thread.start()
    return thread
