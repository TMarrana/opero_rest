"""Cada servico le o seu ficheiro de ambiente: o da demonstracao nunca pode
herdar o `.env` real (senao uma variavel em falta liga-o, em silencio, a base
real)."""
import importlib
import shutil
import subprocess
from pathlib import Path

import environ
import pytest


def _ler_base(monkeypatch, ficheiro):
    chamadas = []
    monkeypatch.setattr(environ.Env, "read_env", classmethod(lambda cls, *a, **k: chamadas.append(a[0])))
    if ficheiro is None:
        monkeypatch.delenv("OPERO_ENV_FILE", raising=False)
    else:
        monkeypatch.setenv("OPERO_ENV_FILE", str(ficheiro))
    import config.settings.base as base

    try:
        importlib.reload(base)
    finally:
        monkeypatch.undo()
        importlib.reload(base)
    return base, chamadas


def test_sem_variavel_le_o_env_da_aplicacao(monkeypatch):
    base, chamadas = _ler_base(monkeypatch, None)
    assert Path(chamadas[0]) == base.BASE_DIR / ".env"


def test_com_variavel_le_so_esse_ficheiro(monkeypatch, tmp_path):
    ficheiro = tmp_path / ".env.demo"
    _, chamadas = _ler_base(monkeypatch, ficheiro)
    assert [Path(c) for c in chamadas] == [ficheiro]


@pytest.mark.skipif(shutil.which("git") is None, reason="sem git")
def test_env_demo_fica_fora_do_git():
    raiz = Path(__file__).resolve().parent.parent

    def ignorado(nome):
        return subprocess.run(["git", "check-ignore", "-q", nome], cwd=raiz).returncode == 0

    assert ignorado(".env.demo")
    assert not ignorado(".env.example")
