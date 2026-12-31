"""Minimal Mie scattering code for homogeneous spheres (numpy only).

Follows Bohren & Huffman (1983) BHMIE: downward recurrence for the
logarithmic derivative D_n(mx), upward recurrence for Riccati-Bessel psi/xi.
Returns Qext, Qsca, Qabs, g, and (optionally) the phase function so an
upscatter fraction can be computed.

Convention: refractive index m = n + i k (k >= 0 absorbing).
"""
import numpy as np


def mie_coeffs(m, x):
    nstop = int(x + 4.0 * x ** (1 / 3) + 2)
    mx = m * x
    nmx = int(max(nstop, abs(mx)) + 16)
    D = np.zeros(nmx + 1, dtype=complex)
    for n in range(nmx, 0, -1):
        D[n - 1] = n / mx - 1.0 / (D[n] + n / mx)
    psi0, psi1 = np.cos(x), np.sin(x)
    chi0, chi1 = -np.sin(x), np.cos(x)
    xi1 = complex(psi1, -chi1)
    a = np.zeros(nstop, dtype=complex)
    b = np.zeros(nstop, dtype=complex)
    for n in range(1, nstop + 1):
        psi = (2 * n - 1) / x * psi1 - psi0
        chi = (2 * n - 1) / x * chi1 - chi0
        xi = complex(psi, -chi)
        da = D[n] / m + n / x
        db = D[n] * m + n / x
        a[n - 1] = (da * psi - psi1) / (da * xi - xi1)
        b[n - 1] = (db * psi - psi1) / (db * xi - xi1)
        psi0, psi1 = psi1, psi
        chi0, chi1 = chi1, chi
        xi1 = complex(psi1, -chi1)
    return a, b


def mie(m, x):
    """Return Qext, Qsca, Qabs, g for size parameter x and index m."""
    if x < 1e-6:
        return 0.0, 0.0, 0.0, 0.0
    a, b = mie_coeffs(m, x)
    n = np.arange(1, len(a) + 1)
    qext = 2 / x ** 2 * np.sum((2 * n + 1) * (a + b).real)
    qsca = 2 / x ** 2 * np.sum((2 * n + 1) * (abs(a) ** 2 + abs(b) ** 2))
    g1 = np.sum(n[:-1] * (n[:-1] + 2) / (n[:-1] + 1)
                * (a[:-1] * a[1:].conj() + b[:-1] * b[1:].conj()).real)
    g2 = np.sum((2 * n + 1) / (n * (n + 1)) * (a * b.conj()).real)
    g = 4 / (x ** 2 * qsca) * (g1 + g2) if qsca > 0 else 0.0
    return qext, qsca, qext - qsca, g


def phase_function(m, x, mu):
    """Unpolarized scattered intensity (|S1|^2+|S2|^2)/2 at cos(theta)=mu."""
    a, b = mie_coeffs(m, x)
    mu = np.asarray(mu, dtype=float)
    pi0 = np.zeros_like(mu)
    pi1 = np.ones_like(mu)
    S1 = np.zeros_like(mu, dtype=complex)
    S2 = np.zeros_like(mu, dtype=complex)
    for n in range(1, len(a) + 1):
        tau = n * mu * pi1 - (n + 1) * pi0
        f = (2 * n + 1) / (n * (n + 1))
        S1 += f * (a[n - 1] * pi1 + b[n - 1] * tau)
        S2 += f * (a[n - 1] * tau + b[n - 1] * pi1)
        pi0, pi1 = pi1, ((2 * n + 1) * mu * pi1 - (n + 1) * pi0) / n
    return 0.5 * (abs(S1) ** 2 + abs(S2) ** 2)


def upscatter_fraction(m, x, nmu=721):
    """Global-mean upscatter fraction (Wiscombe & Grams 1976).

    For incident directions uniformly distributed in mu0 over the sunlit
    hemisphere (the correct weighting for a global mean of an optically thin
    layer), the probability that scattering through angle Theta sends the
    photon into the upward hemisphere is Theta/pi. Rayleigh/isotropic -> 0.5.
    """
    mu = np.linspace(-1, 1, nmu)
    p = phase_function(m, x, mu)
    theta = np.arccos(mu)
    return np.trapezoid(p * theta / np.pi, mu) / np.trapezoid(p, mu)


def backscatter_fraction(m, x, nmu=721):
    """Hemispheric backscatter fraction b (scattering angles > 90 deg)."""
    mu = np.linspace(-1, 1, nmu)
    p = phase_function(m, x, mu)
    tot = np.trapezoid(p, mu)
    back = np.trapezoid(p[mu <= 0], mu[mu <= 0])
    return back / tot


if __name__ == "__main__":
    # Validation 1: Rayleigh limit, Qsca -> (8/3) x^4 |(m^2-1)/(m^2+2)|^2
    m, x = 1.77 + 0j, 0.05
    q = mie(m, x)
    ray = 8 / 3 * x ** 4 * abs((m ** 2 - 1) / (m ** 2 + 2)) ** 2
    print(f"Rayleigh check: Mie Qsca={q[1]:.6e}  analytic={ray:.6e}  ratio={q[1]/ray:.4f}")
    # Validation 2: Bohren & Huffman Appendix A test case
    # x=3 (water drop, m=1.33+1e-8i... ) published BHMIE sample: refmed=1,
    # m=1.55, x=5.213 -> Qext=3.10543, Qsca=3.10543, Qback=2.92534
    q = mie(1.55 + 0j, 5.213)
    print(f"BHMIE sample (m=1.55, x=5.213): Qext={q[0]:.5f} Qsca={q[1]:.5f} g={q[3]:.4f}  [published Qext=Qsca=3.10543]")
    # Validation 3: large-x limit Qext -> 2
    print("x=200, m=1.33:", [round(v, 3) for v in mie(1.33 + 0j, 200.0)])
    # Rayleigh backscatter fraction should be 0.5
    print("backscatter fraction x=0.01:", round(backscatter_fraction(1.5 + 0j, 0.01), 4))
    print("upscatter fraction x=0.01 (expect 0.5):", round(upscatter_fraction(1.5 + 0j, 0.01), 4))
