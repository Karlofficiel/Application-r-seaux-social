from django.urls import reverse
from storages.backends.s3boto3 import S3Boto3Storage

class ProtectedS3Storage(S3Boto3Storage):
    default_acl=None
    file_overwrite=False
    querystring_auth=False
    def url(self,name,parameters=None,expire=None,http_method=None):
        return reverse("core:protected_media",kwargs={"filename":name})
