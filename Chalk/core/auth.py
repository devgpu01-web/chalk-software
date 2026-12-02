from django.contrib.auth.views import LoginView
from django.core.cache import cache

class ThrottledLogin(LoginView):
    """Login page that locks for 5 minutes after 5 wrong passwords."""
    template_name = 'core/login.html'
    redirect_authenticated_user = True
    _key = 'login-fails'

    def post(self, request, *a, **k):
        if cache.get(self._key, 0) >= 5:
            form = self.get_form(); form.add_error(None, 'Too many attempts. Please wait 5 minutes and try again.')
            return self.render_to_response(self.get_context_data(form=form))
        return super().post(request, *a, **k)

    def form_invalid(self, form):
        cache.set(self._key, cache.get(self._key, 0) + 1, 300)
        return super().form_invalid(form)

    def form_valid(self, form):
        cache.delete(self._key)
        return super().form_valid(form)
