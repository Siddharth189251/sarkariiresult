"""Template context shared by public pages."""
from urllib.parse import urlencode

from django.conf import settings


def seo(request):
    """Return one configured canonical origin, never an untrusted Host header.

    Only pagination changes the canonical URL; campaign and filter parameters do
    not create duplicate, indexable URLs.
    """
    query = {}
    page = request.GET.get('page')
    if page and page.isdigit() and int(page) > 1:
        query['page'] = page
    canonical_url = f"{settings.SITE_URL}{request.path}"
    if query:
        canonical_url = f"{canonical_url}?{urlencode(query)}"
    return {'site_url': settings.SITE_URL, 'canonical_url': canonical_url}
