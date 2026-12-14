"""Instantánea de la demo y « Réinitialiser » (volver al instantáneo).

Estructura (settings.DEMO_DIR, por defecto <BASE_DIR>/demo):
    demo/db_demo.sqlite3         base de datos viva de la demo (si es SQLite)
    demo/media/                  ficheros subidos en la demo
    demo/instantane/db.sqlite3   copia de referencia de la base   (o db.dump si es PostgreSQL)
    demo/instantane/media/       copia de referencia de los ficheros
    demo/mail_choix.json         a quién llegan los correos de la demo
    demo/logs/                   logs propios de la demo
"""
import datetime
import json
import os
import shutil
import subprocess
import tempfile
from pathlib import Path

from django.conf import settings
from django.db import connections


def demo_dir():
    return Path(getattr(settings, "DEMO_DIR", Path(settings.BASE_DIR) / "demo"))


def _db():
    return settings.DATABASES["default"]


def _es_sqlite():
    return "sqlite3" in _db()["ENGINE"]


def _comprobar_demo():
    """Nunca se toca una base que no sea la de la demo."""
    if not getattr(settings, "DEMO", False):
        raise RuntimeError("Esto solo se ejecuta con los settings de la demo (DEMO = True).")
    if _es_sqlite():
        nombre = Path(_db()["NAME"]).resolve()
        if demo_dir().resolve() not in nombre.parents:
            raise RuntimeError(f"La base {nombre} no está dentro de {demo_dir()}: no es la de la demo.")
    elif "demo" not in str(_db().get("NAME", "")).lower():
        raise RuntimeError("La base PostgreSQL de la demo tiene que llevar « demo » en el nombre.")


def _pg_env():
    d = _db()
    env = {**os.environ, "PGPASSWORD": str(d.get("PASSWORD", ""))}
    args = ["-h", d.get("HOST") or "localhost", "-p", str(d.get("PORT") or 5432), "-U", d.get("USER", ""), "-d", d["NAME"]]
    return env, args


def instantane():
    """Guarda el estado actual de la demo como referencia."""
    _comprobar_demo()
    ins = demo_dir() / "instantane"
    ins.mkdir(parents=True, exist_ok=True)
    connections.close_all()
    if _es_sqlite():
        import sqlite3
        src = sqlite3.connect(_db()["NAME"])
        dst = sqlite3.connect(ins / "db.sqlite3.tmp")
        src.backup(dst)          # copia coherente aunque haya escrituras
        dst.close()
        src.close()
        os.replace(ins / "db.sqlite3.tmp", ins / "db.sqlite3")
    else:
        env, args = _pg_env()
        subprocess.run(["pg_dump", "-Fc", "-f", str(ins / "db.dump")] + args, env=env, check=True)
    media = Path(settings.MEDIA_ROOT)
    if (ins / "media").exists():
        shutil.rmtree(ins / "media")
    if media.exists():
        shutil.copytree(media, ins / "media")
    (ins / "fecha.txt").write_text(datetime.datetime.now().isoformat(timespec="seconds"), encoding="utf-8")
    return ins


def reinitialiser():
    """Deja la demo exactamente como en el instantáneo (base y ficheros)."""
    _comprobar_demo()
    ins = demo_dir() / "instantane"
    if not ins.exists():
        raise RuntimeError("No hay instantáneo: python manage.py demo_instantane --settings=…settings_demo")
    connections.close_all()
    if _es_sqlite():
        dest = Path(_db()["NAME"])
        fd, tmp = tempfile.mkstemp(dir=dest.parent, suffix=".tmp")
        os.close(fd)
        shutil.copyfile(ins / "db.sqlite3", tmp)
        os.replace(tmp, dest)    # atómico: nadie ve una base a medias
        for extra in ("-wal", "-shm", "-journal"):
            p = Path(str(dest) + extra)
            if p.exists():
                p.unlink()
    else:
        env, args = _pg_env()
        subprocess.run(["pg_restore", "--clean", "--if-exists", "--no-owner"] + args + [str(ins / "db.dump")], env=env, check=True)
    media = Path(settings.MEDIA_ROOT)
    if media.exists():
        shutil.rmtree(media)
    if (ins / "media").exists():
        shutil.copytree(ins / "media", media)
    else:
        media.mkdir(parents=True, exist_ok=True)
    estado = demo_dir() / "ultimo_reinicio.json"
    estado.write_text(json.dumps({"fecha": datetime.datetime.now().isoformat(timespec="seconds")}), encoding="utf-8")
    return True
