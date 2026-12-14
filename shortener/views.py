from django.utils import timezone
from django_ratelimit.decorators import ratelimit
from django.db.models import F
from django.http import HttpResponse
from django.shortcuts import render, redirect, get_object_or_404
from shortener.forms import NewLink
from shortener.models import Link


# Create your views here.
def index(request):
    links = Link.objects.order_by("-created_at")
    return render(request, "shortener/index.html", {"links": links})


@ratelimit(key="ip", rate="10/m", method="POST", block=True)
def new_link(request):
    if request.method == "POST":
        f = NewLink(request.POST)
        if f.is_valid():
            link = f.save()
            return redirect("index")

    else:
        f = NewLink()

    return render(request, "shortener/new-link.html", {"form": f})


def url_redirect(request, code: str):
    link = get_object_or_404(Link, code=code)
    Link.objects.filter(pk=link.pk).update(
        clicks=F("clicks") + 1,
        last_clicked_at=timezone.now(),
    )
    return redirect(link.original_url)


def health_live(request):
    """Ping del keep-alive (y de quien quiera): responde sin tocar la base de datos."""
    return HttpResponse("ok", content_type="text/plain")
