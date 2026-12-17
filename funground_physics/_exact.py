"""Arithmetic that gives the same bits on every computer (FP-ADR-0017, Sprint 5).

The physics engines are deterministic, but the numbers we hand them must be too. Two things are not:
- the platform's maths library: `math.sin` and `math.cos` come from glibc natively and from musl in Pyodide, and
  they may round differently in the last bit (they do at 63 degrees);
- small numpy products: `np.dot`, `@` and `np.linalg.norm` may go through BLAS, which may fuse a multiply and
  an add into one rounding (FMA) on one machine and not on another.

IEEE 754 requires + - * / and sqrt to be correctly rounded, so they are the same everywhere. Everything here is
built from them, in plain Python (which never fuses operations). Pure Python: the 2D core may use it (FP-ADR-0014).
"""
from __future__ import annotations

import math
import struct

_TO_RADIANS = math.pi / 180

# fdlibm's kernels for |x| <= pi/4 (Sun Microsystems, freely redistributable): only + and *, so deterministic.
_S1, _S2, _S3 = -1.66666666666666324348e-01, 8.33333333332248946124e-03, -1.98412698298579493134e-04
_S4, _S5, _S6 = 2.75573137070700676789e-06, -2.50507602534068634195e-08, 1.58969099521155010221e-10
_C1, _C2, _C3 = 4.16666666666666019037e-02, -1.38888888888741095749e-03, 2.48015872894767294178e-05
_C4, _C5, _C6 = -2.75573143513906633035e-07, 2.08757232129817482790e-09, -1.13596475577881948265e-11


def _sin_kernel(x: float) -> float:
    z = x * x
    v = z * x
    r = _S2 + z * (_S3 + z * (_S4 + z * (_S5 + z * _S6)))
    return x + v * (_S1 + z * r)


def _cos_kernel(x: float) -> float:
    z = x * x
    r = z * (_C1 + z * (_C2 + z * (_C3 + z * (_C4 + z * (_C5 + z * _C6)))))
    ax = abs(x)
    if ax < 0.3:
        return 1.0 - (0.5 * z - z * r)
    if ax > 0.78125:
        qx = 0.28125
    else:                                   # x/4 with the low 32 bits of its mantissa cleared, as fdlibm does
        high = (struct.unpack("<q", struct.pack("<d", ax))[0] >> 32) - 0x00200000
        qx = struct.unpack("<d", struct.pack("<q", high << 32))[0]
    hz = 0.5 * z - qx
    return (1.0 - qx) - (hz - z * r)


def cos_sin_degrees(degrees: float) -> tuple[float, float]:
    """(cos, sin) of an angle in degrees, the same bits everywhere; exact at multiples of 90 degrees."""
    d = math.fmod(float(degrees), 360.0)             # fmod is exact
    quarter = round(d / 90.0)
    x = (d - quarter * 90.0) * _TO_RADIANS           # now |x| <= pi/4
    c, s = _cos_kernel(x), _sin_kernel(x)
    q = quarter % 4
    if q == 0:
        return c, s
    if q == 1:
        return -s, c
    if q == 2:
        return -c, -s
    return s, -c


# fdlibm's pi/2 in three parts, for reducing an angle in radians exactly enough (Cody and Waite).
_INV_PIO2 = 6.36619772367581382433e-01
_PIO2_1, _PIO2_2, _PIO2_3 = 1.57079632673412561417e+00, 6.07710050630396597660e-11, 2.02226624871116645580e-21


def cos_sin_radians(radians: float) -> tuple[float, float]:
    """(cos, sin) of an angle in radians, the same bits everywhere (FP-105): Box2D takes a rotation as these two."""
    x = float(radians)
    if x == 0.0:
        return 1.0, x
    if abs(x) > 2.0 ** 19:                           # far outside any angle a scene uses: reduce exactly first
        x = math.fmod(x, 2 * math.pi)
    n = int(round(x * _INV_PIO2))
    y = ((x - n * _PIO2_1) - n * _PIO2_2) - n * _PIO2_3   # now |y| <= pi/4, give or take an ulp
    c, s = _cos_kernel(y), _sin_kernel(y)
    q = n % 4
    if q == 0:
        return c, s
    if q == 1:
        return -s, c
    if q == 2:
        return -c, -s
    return s, -c


def dot(a, b) -> float:
    return float(a[0]) * float(b[0]) + float(a[1]) * float(b[1]) + float(a[2]) * float(b[2])


def norm(a) -> float:
    return math.sqrt(sum(float(v) * float(v) for v in a))


def cross(a, b) -> tuple[float, float, float]:
    a0, a1, a2 = (float(v) for v in a)
    b0, b1, b2 = (float(v) for v in b)
    return a1 * b2 - a2 * b1, a2 * b0 - a0 * b2, a0 * b1 - a1 * b0


def mat_vec(m, v) -> tuple[float, float, float]:
    """A 3 x 3 matrix (rows) times a vector."""
    return tuple(dot(row, v) for row in m)


# ---- reading angles back, and a learner's squashing (FP-105, SIM-3) --------------------------------------------
# fdlibm's atan and exp (Sun Microsystems, freely redistributable), in the same + - * / only. musl, and so Pyodide,
# uses these same algorithms; glibc rounds some results differently in the last bit (measured: atan2 on 18% of
# inputs). A body's angle is read back with atan2, so without this two machines see different angles.

def _from_high(high: int) -> float:
    """The double whose high 32 bits are `high` and low 32 bits zero: fdlibm's thresholds, exactly."""
    return struct.unpack("<d", struct.pack("<q", high << 32))[0]


_ATANHI = (4.63647609000806093515e-01, 7.85398163397448278999e-01, 9.82793723247329054082e-01,
           1.57079632679489655800e+00)
_ATANLO = (2.26987774529616870924e-17, 3.06161699786838301793e-17, 1.39033110312309984516e-17,
           6.12323399573676603587e-17)
_AT = (3.33333333333329318027e-01, -1.99999999998764832476e-01, 1.42857142725034663711e-01,
       -1.11111104054623557880e-01, 9.09088713343650656196e-02, -7.69187620504482999495e-02,
       6.66107313738753120669e-02, -5.83357013379057348645e-02, 4.97687799461593236017e-02,
       -3.65315727442169155270e-02, 1.62858201153657823623e-02)
_PI, _PI_LO, _PI_O_2, _PI_O_4 = 3.14159265358979311600e+00, 1.2246467991473531772e-16, 1.57079632679489655800e+00, \
    7.85398163397448278999e-01


def atan(x: float) -> float:
    """fdlibm's arctangent, in radians: the same bits everywhere. Odd, as fdlibm's is: atan(-0.0) is -0.0."""
    x = float(x)
    if x != x:
        return x + x
    ax = abs(x)
    if ax >= 2.0 ** 66:
        return math.copysign(_ATANHI[3] + _ATANLO[3], x)
    if ax < 0.4375:
        if ax < 2.0 ** -27:
            return x
        k, t = -1, ax
    elif ax < 1.1875:
        if ax < 0.6875:
            k, t = 0, (2.0 * ax - 1.0) / (2.0 + ax)
        else:
            k, t = 1, (ax - 1.0) / (ax + 1.0)
    elif ax < 2.4375:
        k, t = 2, (ax - 1.5) / (1.0 + 1.5 * ax)
    else:
        k, t = 3, -1.0 / ax
    z = t * t
    w = z * z
    a = _AT
    s1 = z * (a[0] + w * (a[2] + w * (a[4] + w * (a[6] + w * (a[8] + w * a[10])))))
    s2 = w * (a[1] + w * (a[3] + w * (a[5] + w * (a[7] + w * a[9]))))
    if k < 0:
        r = t - t * (s1 + s2)
    else:
        r = _ATANHI[k] - ((t * (s1 + s2) - _ATANLO[k]) - t)
    return math.copysign(r, x)


def atan2(y: float, x: float) -> float:
    """fdlibm's atan2(y, x), in radians: the same bits everywhere."""
    y, x = float(y), float(x)
    if x != x or y != y:
        return x + y
    if x == 1.0:
        return atan(y)
    m = (1 if math.copysign(1.0, y) < 0 else 0) | (2 if math.copysign(1.0, x) < 0 else 0)
    if y == 0.0:
        return (y, y, _PI, -_PI)[m]
    if x == 0.0:
        return -_PI_O_2 if y < 0 else _PI_O_2
    if math.isinf(x):
        if math.isinf(y):
            return (_PI_O_4, -_PI_O_4, 3.0 * _PI_O_4, -3.0 * _PI_O_4)[m]
        return (0.0, -0.0, _PI, -_PI)[m]
    if math.isinf(y):
        return -_PI_O_2 if y < 0 else _PI_O_2
    k = math.frexp(y)[1] - math.frexp(x)[1]
    if k > 60:
        z = _PI_O_2 + 0.5 * _PI_LO
    elif x < 0 and k < -60:
        z = 0.0
    else:
        z = atan(abs(y / x))
    if m == 0:
        return z
    if m == 1:
        return -z
    if m == 2:
        return _PI - (z - _PI_LO)
    return (z - _PI_LO) - _PI


def asin(x: float) -> float:
    """Arcsine in radians, from atan2 and sqrt: the same bits everywhere (within a few ulp of the true value)."""
    return atan2(x, math.sqrt((1.0 - x) * (1.0 + x)))


def acos(x: float) -> float:
    """Arccosine in radians, from atan2 and sqrt: the same bits everywhere (within a few ulp of the true value)."""
    return atan2(math.sqrt((1.0 - x) * (1.0 + x)), x)


_LN2_HI, _LN2_LO, _INV_LN2 = 6.93147180369123816490e-01, 1.90821492927058770002e-10, 1.44269504088896338700e+00
_P1, _P2, _P3 = 1.66666666666666019037e-01, -2.77777777770155933842e-03, 6.61375632143793436117e-05
_P4, _P5 = -1.65339022054652515390e-06, 4.13813679705723846039e-08
_HALF_LN2_ABOVE, _ONE_AND_HALF_LN2 = _from_high(0x3fd62e43), _from_high(0x3FF0A2B2)


def exp(x: float) -> float:
    """fdlibm's e to the x: the same bits everywhere."""
    x = float(x)
    if x != x:
        return x + x
    if x > 7.09782712893383973096e+02:
        return math.inf
    if x < -7.45133219101941108420e+02:
        return 0.0
    ax, negative = abs(x), x < 0
    hi = lo = 0.0
    if ax >= _HALF_LN2_ABOVE:
        if ax < _ONE_AND_HALF_LN2:
            hi = x + _LN2_HI if negative else x - _LN2_HI
            lo = -_LN2_LO if negative else _LN2_LO
            k = -1 if negative else 1
        else:
            k = int(_INV_LN2 * x + (-0.5 if negative else 0.5))
            hi = x - k * _LN2_HI
            lo = k * _LN2_LO
        x = hi - lo
    elif ax < 2.0 ** -28:
        return 1.0 + x
    else:
        k = 0
    t = x * x
    c = x - t * (_P1 + t * (_P2 + t * (_P3 + t * (_P4 + t * _P5))))
    if k == 0:
        return 1.0 - ((x * c) / (c - 2.0) - x)
    return math.ldexp(1.0 - ((lo - (x * c) / (2.0 - c)) - hi), k)


def tanh(x: float) -> float:
    """Hyperbolic tangent from exp: the same bits everywhere, within 1e-15 of the true value (not fdlibm's)."""
    x = float(x)
    ax = abs(x)
    if ax >= 22.0:
        return math.copysign(1.0, x)
    if ax < 2.0 ** -28:
        return x
    t = exp(-2.0 * ax)
    z = (1.0 - t) / (1.0 + t)
    return -z if x < 0 else z


def _words(x: float) -> tuple[int, int]:
    bits = struct.unpack("<q", struct.pack("<d", x))[0]
    return bits >> 32, bits & 0xFFFFFFFF


_LG = (6.666666666666735130e-01, 3.999999999940941908e-01, 2.857142874366239149e-01, 2.222219843214978396e-01,
       1.818357216161805012e-01, 1.531383769920937332e-01, 1.479819860511658591e-01)


def log(x: float) -> float:
    """fdlibm's natural logarithm: the same bits everywhere."""
    x = float(x)
    hx, lx = _words(x)
    k = 0
    if hx < 0x00100000:
        if ((hx & 0x7FFFFFFF) | lx) == 0:
            return -math.inf
        if hx < 0:
            return math.nan
        k -= 54
        x *= 1.80143985094819840000e+16
        hx = _words(x)[0]
    if hx >= 0x7FF00000:
        return x + x
    k += (hx >> 20) - 1023
    hx &= 0x000FFFFF
    i = (hx + 0x95F64) & 0x100000
    bits = struct.unpack("<q", struct.pack("<d", x))[0]
    x = struct.unpack("<d", struct.pack("<q", ((hx | (i ^ 0x3FF00000)) << 32) | (bits & 0xFFFFFFFF)))[0]
    k += i >> 20
    f = x - 1.0
    if (0x000FFFFF & (2 + hx)) < 3:
        if f == 0.0:
            return 0.0 if k == 0 else k * _LN2_HI + k * _LN2_LO
        r = f * f * (0.5 - 0.33333333333333333 * f)
        return f - r if k == 0 else k * _LN2_HI - ((r - k * _LN2_LO) - f)
    s = f / (2.0 + f)
    dk = float(k)
    z = s * s
    i = hx - 0x6147A
    w = z * z
    j = 0x6B851 - hx
    t1 = w * (_LG[1] + w * (_LG[3] + w * _LG[5]))
    t2 = z * (_LG[0] + w * (_LG[2] + w * (_LG[4] + w * _LG[6])))
    i |= j
    r = t2 + t1
    if i > 0:
        hfsq = 0.5 * f * f
        if k == 0:
            return f - (hfsq - s * (hfsq + r))
        return dk * _LN2_HI - ((hfsq - (s * (hfsq + r) + dk * _LN2_LO)) - f)
    if k == 0:
        return f - s * (f - r)
    return dk * _LN2_HI - ((s * (f - r) - dk * _LN2_LO) - f)


def gauss(rng, mu: float = 0.0, sigma: float = 1.0) -> float:
    """rng.gauss(mu, sigma), drawn as CPython's random.gauss draws it (the same calls to rng.random(), the same
    second value kept for the next call), but with this module's log, cos and sin: the same bits everywhere."""
    z = rng.gauss_next
    rng.gauss_next = None
    if z is None:
        x2pi = rng.random() * (2 * math.pi)
        g2rad = math.sqrt(-2.0 * log(1.0 - rng.random()))
        c, s = cos_sin_radians(x2pi)
        z = c * g2rad
        rng.gauss_next = s * g2rad
    return mu + z * sigma
