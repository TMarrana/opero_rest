"""
WSGI config for config project.

It exposes the WSGI callable as a module-level variable named ``application``.

For more information on this file, see
https://docs.djangoproject.com/en/5.2/howto/deployment/wsgi/
"""

import os

from django.core.wsgi import get_wsgi_application

# O gunicorn entra por aqui: sem a variável definida, arranca em produção e nunca
# com DEBUG=True. O runserver e os testes definem-na antes (manage.py, pytest.ini).
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'config.settings.prod')

application = get_wsgi_application()
