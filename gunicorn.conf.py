"""Configuración de gunicorn. La carga sola al arrancar desde la raíz del repo
(`gunicorn config.wsgi --bind 0.0.0.0:$PORT` en Render)."""

from shortener import keep_alive


def when_ready(server):
    # En el proceso maestro: un solo hilo de keep-alive aunque haya varios workers,
    # y nunca con `manage.py runserver` ni en los tests.
    if keep_alive.start() is not None:
        server.log.info("keep-alive activo: GET %s cada %ss", keep_alive.keep_alive_url(), keep_alive.interval())
