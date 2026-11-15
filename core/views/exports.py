"""
Invitation export views — JPG (WhatsApp) and PDF (print).
Uses Playwright + Chromium to render the live invitation page.
"""
from django.conf import settings
from django.contrib.auth.decorators import login_required
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404

from core.features import necesita_flag
from core.models import Invitatie
from ._base import _get_accessible_events


def _get_inv(request, pk):
    accessible_ids = _get_accessible_events(request.user).values_list("id", flat=True)
    inv = get_object_or_404(Invitatie, pk=pk)
    if inv.id not in accessible_ids:
        raise Http404
    return inv


def _build_inv_url(inv):
    base = getattr(settings, "SITE_URL", "http://localhost:8000").rstrip("/")
    slug = inv.link_personalizat or str(inv.id)
    return f"{base}/inv/{slug}/"


def _render_page(url, *, fmt="jpeg", full_page=True, viewport_w=600, viewport_h=900):
    """Launch Playwright Chromium, render the URL, return bytes."""
    from playwright.sync_api import sync_playwright, Error as PWError
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(
            viewport={"width": viewport_w, "height": viewport_h},
            device_scale_factor=2,        # retina → sharper image
        )
        page = ctx.new_page()
        try:
            page.goto(url, wait_until="networkidle", timeout=30_000)
            # Hide password gate if present (editor is the one calling this, so auth is bypassed via session — but
            # this is a fresh context, so we request with ?export=1 which the view ignores)
            if fmt == "jpeg":
                result = page.screenshot(
                    type="jpeg",
                    quality=88,
                    full_page=full_page,
                )
            else:  # pdf
                result = page.pdf(
                    format="A5",
                    print_background=True,
                    margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
                )
        finally:
            browser.close()
    return result


@necesita_flag("export_invitatie")
@login_required
def export_jpg(request, pk):
    inv = _get_inv(request, pk)
    if not inv.sablon:
        raise Http404("Invitația nu are un șablon ales.")

    # Unlock the invitation in a server-side session so Playwright can render it
    # by appending ?_export_token= to the URL. Simplest: bypass password for export
    # by temporarily injecting the session key — not possible across processes.
    # Instead: render the public URL and inject session cookie via Playwright context.
    url = _build_inv_url(inv)

    # If password-protected, we need to pass the session cookie so Playwright can render
    # We do this by getting the current Django session key and passing it to Playwright
    session_key = request.session.session_key
    session_cookie_name = settings.SESSION_COOKIE_NAME

    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(
            viewport={"width": 600, "height": 900},
            device_scale_factor=2,
        )
        # Inject session cookie so password gate is skipped
        if session_key:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            ctx.add_cookies([{
                "name":   session_cookie_name,
                "value":  session_key,
                "domain": parsed.hostname,
                "path":   "/",
            }])
        page = ctx.new_page()
        page.goto(url, wait_until="networkidle", timeout=30_000)
        jpeg_bytes = page.screenshot(type="jpeg", quality=88, full_page=True)
        browser.close()

    slug = inv.link_personalizat or str(inv.id)
    filename = f"invitatie-{slug}.jpg"
    return HttpResponse(
        jpeg_bytes,
        content_type="image/jpeg",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )


@necesita_flag("export_invitatie")
@login_required
def export_pdf(request, pk):
    inv = _get_inv(request, pk)
    if not inv.sablon:
        raise Http404("Invitația nu are un șablon ales.")

    url = _build_inv_url(inv)
    session_key = request.session.session_key
    session_cookie_name = settings.SESSION_COOKIE_NAME

    from playwright.sync_api import sync_playwright
    with sync_playwright() as pw:
        browser = pw.chromium.launch(args=["--no-sandbox", "--disable-dev-shm-usage"])
        ctx = browser.new_context(viewport={"width": 600, "height": 900})
        if session_key:
            from urllib.parse import urlparse
            parsed = urlparse(url)
            ctx.add_cookies([{
                "name":   session_cookie_name,
                "value":  session_key,
                "domain": parsed.hostname,
                "path":   "/",
            }])
        page = ctx.new_page()
        page.goto(url, wait_until="networkidle", timeout=30_000)
        pdf_bytes = page.pdf(
            format="A5",
            print_background=True,
            margin={"top": "0", "bottom": "0", "left": "0", "right": "0"},
        )
        browser.close()

    slug = inv.link_personalizat or str(inv.id)
    filename = f"invitatie-{slug}.pdf"
    return HttpResponse(
        pdf_bytes,
        content_type="application/pdf",
        headers={"Content-Disposition": f'attachment; filename="{filename}"'},
    )
