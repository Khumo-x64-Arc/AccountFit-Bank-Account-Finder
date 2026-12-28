from django.conf import settings
from django.contrib import admin
from django.http import HttpResponse
from django.urls import include, path, re_path
from django.views.decorators.cache import never_cache


@never_cache
def web_app(request, *args):
    """Send Angular's index page for every address it routes itself."""
    index = settings.WEB_ROOT / "index.html"
    if not index.exists():
        return HttpResponse("The front end isn't built. Run npm install and npm run build in frontend/.", status=503, content_type="text/plain")
    return HttpResponse(index.read_text(encoding="utf-8"))


urlpatterns = [
    path("admin/", admin.site.urls),
    path("api/", include("banking.urls")),
    re_path(r"^(?!api/|admin/|static/).*$", web_app),
]
