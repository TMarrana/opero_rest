"""
Repõe a base de demonstração (teste.opero.com.pt): apaga tudo e volta a
carregar o `demo`, com datas frescas e o grupo no endereço `teste`.

    python manage.py repor_demo

So corre numa base cujo nome acaba em `_demo` (por exemplo `opero_demo`).
Na base real recusa-se, para nunca apagar dados de clientes.

A palavra-passe das contas vem de OPERO_DEMO_PASSWORD; sem ela, gera-se uma
e imprime-se no fim (uma so vez). Se o comando falhar a meio, a base fica
vazia ou a meio: repetir o comando.
"""
import os
import secrets

from django.core.cache import cache
from django.core.management import call_command
from django.core.management.base import BaseCommand, CommandError
from django.db import connection

ENDERECO = "teste"


def eh_base_de_demonstracao(nome):
    return str(nome).endswith("_demo")


class Command(BaseCommand):
    help = "Apaga a base de demonstração e volta a carregar os dados inventados."

    def handle(self, *args, **options):
        nome = connection.settings_dict["NAME"]
        if not eh_base_de_demonstracao(nome):
            raise CommandError(
                f"A base «{nome}» não é uma base de demonstração: o repor_demo só corre numa base cujo nome acaba em _demo."
            )
        # No PostgreSQL, `?dbname=...` no DATABASE_URL sobrepoe-se ao NAME.
        for opcao in ("dbname", "service"):
            if opcao in (connection.settings_dict.get("OPTIONS") or {}):
                raise CommandError(
                    f"O DATABASE_URL tem «{opcao}» nas opções, que muda a base a que o Django se liga: "
                    "o repor_demo recusa-se a correr."
                )
        palavra = os.environ.get("OPERO_DEMO_PASSWORD")
        gerada = not palavra
        if gerada:
            palavra = secrets.token_urlsafe(9)
        call_command("flush", interactive=False, verbosity=0)
        cache.clear()  # contadores de tentativas falhadas e tokens do quiosque (tabela opero_cache)
        call_command("demo", forcar=True, endereco=ENDERECO, password=palavra, verbosity=0, stdout=self.stdout)
        self.stdout.write(self.style.SUCCESS(f"Demonstração reposta em {ENDERECO}."))
        if gerada:
            self.stdout.write(f"Palavra-passe: {palavra}")
