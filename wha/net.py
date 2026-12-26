"""Open one address: no redirect to another one, and no proxy in between."""
import urllib.request


class NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, *args):
        return None         # urlopen then raises HTTPError, code 302


open_one = urllib.request.build_opener(
    NoRedirect, urllib.request.ProxyHandler({})).open
