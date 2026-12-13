from django.forms import ModelForm
from shortener.models import Link

class NewLink(ModelForm):
    class Meta:
        model = Link
        fields = ["original_url", "alias"]

