"""Distance from a stationary gauge to a translated gauge in the board plane."""
from math import cos, hypot, radians, sin


def projected(pp, phi):
    x, y = pp
    c, s = cos(phi), sin(phi)
    return x*c - y*s, x*s + y*c


def distance(p, q):
    """Shortest distance between segment pq and the closed positive x-axis."""
    x, y = p
    a, b = q
    dx, dy = a-x, b-y
    if y*b < 0 and x - y*dx/dy >= 0:
        return 0.
    u = dx*dx + dy*dy
    t = min(1., max(0., -(x*dx + y*dy)/u)) if u else 0.
    return min(hypot(min(x, 0.), y), hypot(min(a, 0.), b), hypot(x+t*dx, y+t*dy))


def gauge(item, catalog):
    x, y, phi, family = item
    length, width = catalog[family]
    e = 0. if length == width else 1.5 if length >= 500 else 3. if length > 200 else 6.
    return x, y, phi, (length-width)/2, width/2, radians(e)


def clearance(target, other, toward_tip, catalog):
    x, y, phi, h, r, alpha = gauge(target, catalog)
    a, b, psi, k, s, beta = gauge(other, catalog)
    dx, dy = projected((a-x, b-y), phi)
    if not toward_tip:
        dx, dy = -dx, -dy
    # The rear endpoint is where the swept half-line starts.
    dx += h
    u = k*cos(phi-psi)
    v = k*sin(phi-psi)
    gap = distance((dx-u, dy-v), (dx+u, dy+v)) - r - s
    # Worst-case change of the segment in the moving coordinate frame.
    bound = 12 + 2*sin(alpha/2)*(hypot(a-x, b-y) + k) + 2*sin(beta/2)*k
    return gap, bound


def evaluate(table, key, side, catalog):
    contacts, changes = [], []
    for other, item in table.items():
        if other == key:
            continue
        gap, bound = clearance(table[key], item, side == "tip", catalog)
        if gap <= 0:
            contacts.append(other)
        changes.append(abs(gap)-bound)
    return sorted(contacts), min(changes)
