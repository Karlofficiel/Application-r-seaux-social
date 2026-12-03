from io import BytesIO
from PIL import Image, ImageOps
from django.core.files.base import ContentFile

def clean_image(upload, max_size=(2200, 2200), quality=86):
    image = Image.open(upload)
    image = ImageOps.exif_transpose(image)
    if image.mode not in ("RGB", "L"):
        image = image.convert("RGB")
    image.thumbnail(max_size, Image.Resampling.LANCZOS)
    output = BytesIO()
    image.save(output, format="JPEG", quality=quality, optimize=True)
    output.seek(0)
    stem = upload.name.rsplit(".", 1)[0][:80]
    return ContentFile(output.read(), name=f"{stem}.jpg")

def client_ip(request):
    return request.META.get("REMOTE_ADDR")

def safe_back(request, fallback="/"):
    from django.utils.http import url_has_allowed_host_and_scheme
    value=request.META.get("HTTP_REFERER","")
    if value and url_has_allowed_host_and_scheme(value,allowed_hosts={request.get_host()},require_https=request.is_secure()):return value
    return fallback
