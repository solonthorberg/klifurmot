import os

from channels.auth import AuthMiddlewareStack
from channels.routing import ProtocolTypeRouter, URLRouter
from channels.security.websocket import AllowedHostsOriginValidator
from django.conf import settings
from django.core.asgi import get_asgi_application

import scoring.routing

os.environ.setdefault("DJANGO_SETTINGS_MODULE", "klifurmot.settings")

django_asgi_app = get_asgi_application()

if settings.DEBUG:
    application = ProtocolTypeRouter(
        {
            "http": django_asgi_app,
            "websocket": AuthMiddlewareStack(
                URLRouter(scoring.routing.websocket_urlpatterns)
            ),
        }
    )
else:
    application = ProtocolTypeRouter(
        {
            "http": django_asgi_app,
            "websocket": AllowedHostsOriginValidator(
                AuthMiddlewareStack(URLRouter(scoring.routing.websocket_urlpatterns))
            ),
        }
    )
