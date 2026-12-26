"""Open one address and never follow a redirect to another one."""
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None         # urlopen then raises HTTPError, code 302


open_one = urllib.request.build_opener(NoRedirect).open
