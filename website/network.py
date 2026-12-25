"""Helpers for reading request metadata behind Render's proxy."""


def get_client_ip(request):
    """Return the visitor's IP address.

    Behind Render (and Cloudflare) ``REMOTE_ADDR`` is the proxy, not the
    visitor, so every visitor would share one rate-limit bucket. The proxy
    passes the real address in these headers; the first non-empty one wins.
    """
    for header in ("HTTP_TRUE_CLIENT_IP", "HTTP_CF_CONNECTING_IP"):
        value = request.META.get(header, "").strip()
        if value:
            return value

    forwarded_for = request.META.get("HTTP_X_FORWARDED_FOR", "")
    if forwarded_for:
        first_hop = forwarded_for.split(",")[0].strip()
        if first_hop:
            return first_hop

    return request.META.get("REMOTE_ADDR", "unknown")
