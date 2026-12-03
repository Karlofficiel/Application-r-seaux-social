from .base import *
DEBUG = True
EMAIL_BACKEND = env("EMAIL_BACKEND", default="django.core.mail.backends.console.EmailBackend")
CHANNEL_LAYER_BACKEND = env("CHANNEL_LAYER_BACKEND", default="channels.layers.InMemoryChannelLayer")
CHANNEL_LAYERS = {
    "default": {
        "BACKEND": CHANNEL_LAYER_BACKEND,
        "CONFIG": {} if CHANNEL_LAYER_BACKEND.endswith("InMemoryChannelLayer") else {"hosts": [REDIS_URL]},
    }
}
