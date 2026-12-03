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


class RoleMiddleware:
    """Blocks pages a role may not use (menus are hidden too, this stops typed-in addresses)."""
    def __init__(self, get_response): self.get_response = get_response
    def __call__(self, request): return self.get_response(request)
    def process_view(self, request, view_func, view_args, view_kwargs):
        from . import roles
        from django.contrib import messages
        m = request.resolver_match
        if not request.user.is_authenticated or not m or m.namespace == 'admin': return None
        role = roles.role_of(request.user)
        if roles.can(role, m.url_name, view_kwargs): return None
        if request.headers.get('HX-Request'): return HttpResponse('<div class="ov"><div class="panel"><p>You do not have access to this.</p></div></div>', status=403)
        messages.error(request, 'You do not have access to that page.')
        return redirect(roles.HOME.get(role, 'login'))
