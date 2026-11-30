"""Origin hints from a pending watch pairing, without fetching arbitrary URLs."""
from ipaddress import ip_address
from urllib.parse import urlsplit


def local_host(host):
    try:
        a = ip_address(host)
        return a.version == 4 and (a.is_private or a.is_loopback) and not a.is_unspecified
    except ValueError:
        return '.' not in host or host.endswith(('.local', '.lan', '.internal', '.home.arpa'))


def normalize_origin(raw):
    if not isinstance(raw, str) or not raw or len(raw) > 240:
        return ''
    if any(ord(ch) <= 32 or ord(ch) >= 127 for ch in raw):
        return ''
    try:
        u = urlsplit(raw)
        host = u.hostname or ''
        port = u.port
        if (u.scheme not in ('http','https') or not host or u.username is not None
                or u.password is not None or u.path not in ('','/') or u.query or u.fragment
                or port == 0 or ':' in host or any(not x or len(x)>63 or x.startswith('-') or x.endswith('-') for x in host.split('.'))
                or any(ch not in 'abcdefghijklmnopqrstuvwxyz0123456789.-' for ch in host)):
            return ''
        return u.scheme + '://' + host + (':' + str(port) if port is not None else (':80' if u.scheme == 'http' else ''))
    except (ValueError, TypeError):
        return ''


def pairing_origin(raw, request_host):
    origin = normalize_origin(raw)
    if not origin:
        return ''
    try:
        u = urlsplit(origin)
        actual = urlsplit('//' + request_host)
        if actual.hostname != u.hostname:
            return ''
        if actual.port is not None and actual.port != (u.port or 443):
            return ''
        if u.scheme == 'http' and not local_host(u.hostname):
            return ''
        return origin
    except (ValueError, TypeError):
        return ''


def fill_pair_origin(options, origin):
    if not origin:
        return
    u = urlsplit(origin)
    key = 'internal_url' if local_host(u.hostname) else 'external_url'
    if key == 'external_url' and u.scheme != 'https':
        return
    # An explicit configured origin is authoritative; never overwrite it.
    if not options.get(key):
        options[key] = origin
