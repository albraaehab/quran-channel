"""Islamic geometric (star-and-cross) strapwork pattern as inline SVG, built with Hankin's
polygons-in-contact method on the 4.8.8 (octagon-square) tiling."""
import math


def _rot(v, a):
    c, s = math.cos(a), math.sin(a)
    return (v[0] * c - v[1] * s, v[0] * s + v[1] * c)


def _intersect(p, d, q, e):
    den = d[0] * e[1] - d[1] * e[0]
    if abs(den) < 1e-9:
        return None
    t = ((q[0] - p[0]) * e[1] - (q[1] - p[1]) * e[0]) / den
    return (p[0] + d[0] * t, p[1] + d[1] * t)


def _hankin(poly, theta):
    """poly: CCW vertex list. Returns polylines (m_i -> meeting point -> m_{i+1}) for each corner."""
    n, out = len(poly), []
    mids, dirs = [], []
    for i in range(n):
        a, b = poly[i], poly[(i + 1) % n]
        mids.append(((a[0] + b[0]) / 2, (a[1] + b[1]) / 2))
        L = math.hypot(b[0] - a[0], b[1] - a[1])
        dirs.append(((b[0] - a[0]) / L, (b[1] - a[1]) / L))
    for i in range(n):
        j = (i + 1) % n
        ra = _rot(dirs[i], theta)                       # from m_i toward corner v_{i+1}
        rb = _rot((-dirs[j][0], -dirs[j][1]), -theta)   # from m_j back toward the same corner
        p = _intersect(mids[i], ra, mids[j], rb)
        if p:
            out.append([mids[i], p, mids[j]])
    return out


def _regular(cx, cy, R, n, start):
    return [(cx + R * math.cos(start + k * 2 * math.pi / n), cy + R * math.sin(start + k * 2 * math.pi / n)) for k in range(n)]


def pattern_paths(width, height, side=46, theta_deg=67.5, kind="8"):
    if kind == "12":
        return pattern_paths_12(width, height, side, theta_deg)
    s = side
    a = s * (1 + math.sqrt(2))                 # lattice period of the 4.8.8 tiling
    R8 = s / (2 * math.sin(math.pi / 8))
    th = math.radians(theta_deg)
    lines = []
    nx, ny = int(width / a) + 3, int(height / a) + 3
    for ix in range(-1, nx):
        for iy in range(-1, ny):
            cx, cy = ix * a, iy * a
            lines += _hankin(_regular(cx, cy, R8, 8, math.pi / 8), th)
            lines += _hankin(_regular(cx + a / 2, cy + a / 2, s / math.sqrt(2), 4, 0), th)
    return " ".join("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pl) for pl in lines)


def pattern_paths_12(width, height, side=30, theta_deg=70):
    """3.12.12 tiling (dodecagons + triangles) -> 12-point rosettes."""
    s = side
    a = s * (2 + math.sqrt(3))
    R12 = s / (2 * math.sin(math.pi / 12))
    rt = s / math.sqrt(3)
    th = math.radians(theta_deg)
    lines = []
    h = a * math.sqrt(3) / 2
    for j in range(-2, int(height / h) + 3):
        for i in range(-2, int(width / a) + 3):
            cx, cy = i * a + (j % 2) * a / 2, j * h
            lines += _hankin(_regular(cx, cy, R12, 12, math.pi / 12), th)
            # two triangles per lattice point (pointing down / up), centred between three dodecagons
            lines += _hankin(_regular(cx + a / 2, cy + h / 3, rt, 3, -math.pi / 2), th)
            lines += _hankin(_regular(cx, cy + 2 * h / 3, rt, 3, math.pi / 2), th)
    return " ".join("M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pl) for pl in lines)


def girih_svg(width, height, bg="#151515", strap="#4b4b4b", inner="#202020", side=46, strap_w=13, inner_w=6,
              kind="8", theta=None):
    d = pattern_paths(width, height, side, theta or (67.5 if kind == "8" else 70), kind)
    return f"""<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" viewBox="0 0 {width} {height}">
<defs>
 <filter id="emb" x="-5%" y="-5%" width="110%" height="110%">
  <feDropShadow dx="2.5" dy="3.5" stdDeviation="2" flood-color="#000" flood-opacity=".85"/>
  <feDropShadow dx="-1" dy="-1" stdDeviation=".6" flood-color="#fff" flood-opacity=".10"/>
 </filter>
 <radialGradient id="vig" cx="50%" cy="50%" r="75%"><stop offset="55%" stop-color="#000" stop-opacity="0"/>
  <stop offset="100%" stop-color="#000" stop-opacity=".55"/></radialGradient>
</defs>
<rect width="100%" height="100%" fill="{bg}"/>
<filter id="bev" x="-5%" y="-5%" width="110%" height="110%">
  <feGaussianBlur in="SourceAlpha" stdDeviation="1.6" result="b"/>
  <feSpecularLighting in="b" surfaceScale="3.5" specularConstant=".75" specularExponent="16" lighting-color="#ffffff" result="sp">
   <feDistantLight azimuth="235" elevation="42"/></feSpecularLighting>
  <feComposite in="sp" in2="SourceAlpha" operator="in" result="sp2"/>
  <feComposite in="SourceGraphic" in2="sp2" operator="arithmetic" k1="0" k2="1" k3=".55" k4="0"/>
 </filter>
<g filter="url(#emb)"><g filter="url(#bev)" fill="none" stroke-linejoin="miter" stroke-linecap="butt">
 <path d="{d}" stroke="{strap}" stroke-width="{strap_w}"/>
 <path d="{d}" stroke="{inner}" stroke-width="{inner_w}"/>
</g></g>
<rect width="100%" height="100%" fill="url(#vig)"/>
</svg>"""


if __name__ == "__main__":
    import sys
    open(sys.argv[1], "w").write(girih_svg(800, 450, kind=sys.argv[2] if len(sys.argv) > 2 else "8",
                                           side=int(sys.argv[3]) if len(sys.argv) > 3 else 46))
