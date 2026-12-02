from django.http import HttpResponse
from django.shortcuts import redirect
from django.urls import reverse
from django.utils.cache import add_never_cache_headers

class LoginRequiredMiddleware:
    """Every page needs a login, except the login/activate/setup pages, /admin/ (own login) and static files."""
    def __init__(self, get_response): self.get_response = get_response
    def __call__(self, request):
        login = reverse('login')
        open_paths = {login, reverse('activate'), reverse('setup')}
        if not request.user.is_authenticated and request.path not in open_paths and not request.path.startswith(('/admin/', '/static/')):
            if request.headers.get('HX-Request'):  # expired session inside an HTMX drawer
                r = HttpResponse(); r['HX-Redirect'] = login; return r
            return redirect(f'{login}?next={request.path}')
        response = self.get_response(request)
        if request.user.is_authenticated: add_never_cache_headers(response)  # back button can't reveal data after logout
        return response
