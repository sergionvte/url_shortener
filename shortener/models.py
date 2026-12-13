from django.db import models
from django.conf import settings
import uuid, string, secrets
from django.urls import reverse

# Create your models here.
ALPHABET = string.ascii_letters + string.digits # a-z, A-Z, 0-9
CODE_LENGTH = 7

def generate_code() -> str:
    return ''.join(secrets.choice(ALPHABET) for _ in range(CODE_LENGTH))

class Link(models.Model):
    id = models.UUIDField(primary_key=True, default=uuid.uuid4, editable=False)
    code = models.CharField(max_length=10, unique=True, default=generate_code)
    original_url = models.URLField(max_length=2048)
    alias = models.CharField(max_length=30, null=False)
    clicks = models.PositiveIntegerField(default=0)
    created_at = models.DateTimeField(auto_now_add=True)
    last_clicked_at = models.DateTimeField(null=True, blank=True)

    def get_absolute_url(self):
        return reverse("redirection", args=[self.code])

    def __str__(self):
        return f'{self.alias} → {self.original_url}'

    @property
    def short_url(self) -> str:
        return f'{settings.SITE_URL}{self.get_absolute_url()}'
