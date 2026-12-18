"""The Content Security Policy: which places a page may load scripts, styles, fonts and pictures from.

If a script ever got into a page, the browser would refuse to run it, because scripts may come from this site only.
Change it here when the site starts to use something new from another website.
"""

FONTS_CSS = "https://fonts.googleapis.com"  # The Onest font (base.html and the admin)
FONTS = "https://fonts.gstatic.com"

POLICY = "; ".join(
    [
        "default-src 'self'",
        "script-src 'self'",  # Only our own files: Chart.js, crew.js and the rest. No inline scripts.
        f"style-src 'self' {FONTS_CSS} 'unsafe-inline'",  # For older browsers that know only this line
        f"style-src-elem 'self' {FONTS_CSS}",  # No <style> blocks
        "style-src-attr 'unsafe-inline'",  # style="..." on a few elements, such as the week grid
        f"font-src 'self' {FONTS}",
        "img-src 'self' data:",  # data: for the small pictures of the admin
        "connect-src 'self'",  # Free times and the suburb list
        "object-src 'none'",
        "base-uri 'self'",
        "form-action 'self'",
        "frame-ancestors 'none'",  # No other website may show ours in a frame
    ]
)


class ContentSecurityPolicyMiddleware:
    def __init__(self, get_response):
        self.get_response = get_response

    def __call__(self, request):
        response = self.get_response(request)
        response.headers.setdefault("Content-Security-Policy", POLICY)
        return response
