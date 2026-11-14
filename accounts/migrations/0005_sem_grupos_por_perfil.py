from django.db import migrations

# Os grupos da 0002 nunca tiveram permissões: a autorização vem de
# core.permissions e do perfil em cada casa (Fase 9).
GROUPS = ["Administrador", "Gerente", "Responsável de stock", "Colaborador"]


def apagar_grupos(apps, schema_editor):
    apps.get_model("auth", "Group").objects.filter(name__in=GROUPS, permissions__isnull=True).delete()


def criar_grupos(apps, schema_editor):
    Group = apps.get_model("auth", "Group")
    for name in GROUPS:
        Group.objects.get_or_create(name=name)


class Migration(migrations.Migration):
    dependencies = [("accounts", "0004_acesso_por_casa")]
    operations = [migrations.RunPython(apagar_grupos, criar_grupos)]
