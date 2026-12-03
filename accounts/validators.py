from django.core.exceptions import ValidationError
from PIL import Image, UnidentifiedImageError
from django.conf import settings

MAX_IMAGE_BYTES = 10 * 1024 * 1024
ALLOWED_IMAGE_FORMATS = {"JPEG", "PNG", "WEBP"}

def validate_image(upload):
    if upload.size > getattr(settings,"MAX_UPLOAD_SIZE",MAX_IMAGE_BYTES):
        raise ValidationError("L’image doit faire 10 Mo ou moins.")
    try:
        image = Image.open(upload)
        image.verify()
        if image.format not in ALLOWED_IMAGE_FORMATS:
            raise ValidationError("Format accepté : JPEG, PNG ou WebP.")
    except (UnidentifiedImageError, OSError):
        raise ValidationError("Le fichier envoyé n’est pas une image valide.")
    finally:
        upload.seek(0)
