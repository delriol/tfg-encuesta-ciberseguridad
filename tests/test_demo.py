"""Pruebas de la copia de demostración (MODO_DEMO).

La demo es otra instancia, con su propia base, para mostrar el sistema sin
tocar los datos reales. Se verifica que no cambie nada de la encuesta real.
"""
from werkzeug.security import check_password_hash

from app import db
from app.catalogo import FECHA_CIERRE, FECHA_CIERRE_DEMO, cargar_catalogo, sembrar_base
from app.estado import PRUEBA, estado_encuesta
from app.models import Configuracion, UsuarioAdmin

AVISO = "Versión de demostración"


def _cierre():
    return db.session.get(Configuracion, 1).fecha_cierre.replace(tzinfo=FECHA_CIERRE.tzinfo)


def test_sembrar_base_real_mantiene_cierre_16_11(app):
    sembrar_base()
    assert _cierre() == FECHA_CIERRE


def test_sembrar_base_demo_queda_en_prueba_y_abierta(app):
    sembrar_base(demo=True)
    cargar_catalogo()
    assert _cierre() == FECHA_CIERRE_DEMO
    assert estado_encuesta() == PRUEBA


def test_sin_demo_no_hay_aviso_ni_noindex(app, client):
    sembrar_base()
    cargar_catalogo()
    resp = client.get("/")
    assert AVISO not in resp.get_data(as_text=True)
    assert "X-Robots-Tag" not in resp.headers


def test_demo_muestra_aviso_y_noindex(app, client):
    app.config["MODO_DEMO"] = True
    sembrar_base(demo=True)
    cargar_catalogo()
    resp = client.get("/")
    html = resp.get_data(as_text=True)
    assert AVISO in html
    assert "Modo prueba" not in html  # el aviso de demo reemplaza al de prueba
    assert resp.headers["X-Robots-Tag"] == "noindex, nofollow"


def test_preparar_base_demo_crea_admin(app, monkeypatch):
    app.config["MODO_DEMO"] = True
    monkeypatch.setenv("DEMO_ADMIN_USUARIO", "demo")
    monkeypatch.setenv("DEMO_ADMIN_CLAVE", "clave-de-demo-123")
    res = app.test_cli_runner().invoke(args=["preparar-base"])
    assert res.exit_code == 0, res.output
    u = UsuarioAdmin.query.filter_by(usuario="demo").one()
    assert check_password_hash(u.hash_clave, "clave-de-demo-123")
    assert _cierre() == FECHA_CIERRE_DEMO


def test_preparar_base_real_ignora_variables_de_demo(app, monkeypatch):
    monkeypatch.setenv("DEMO_ADMIN_USUARIO", "demo")
    monkeypatch.setenv("DEMO_ADMIN_CLAVE", "clave-de-demo-123")
    res = app.test_cli_runner().invoke(args=["preparar-base"])
    assert res.exit_code == 0, res.output
    assert UsuarioAdmin.query.count() == 0
    assert _cierre() == FECHA_CIERRE
