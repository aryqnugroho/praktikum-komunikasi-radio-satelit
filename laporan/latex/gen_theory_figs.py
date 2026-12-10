import math
import os
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import matplotlib.patches as patches

LATEX_DIR = os.path.dirname(os.path.abspath(__file__))
THEORY_DIR = os.path.join(LATEX_DIR, "theory_figs")

os.makedirs(THEORY_DIR, exist_ok=True)

plt.rcParams.update({
    "font.family": "serif",
    "font.serif": ["Times New Roman", "DejaVu Serif"],
    "font.size": 10,
    "axes.edgecolor": "#334155",
    "axes.linewidth": 0.9,
})


def make_fig2_geometry():
    fig, ax = plt.subplots(figsize=(7.2, 4.5), dpi=300)
    ax.set_xlim(-6.2, 6.2)
    ax.set_ylim(-0.4, 5.9)
    ax.set_aspect("equal")
    ax.axis("off")

    R_E = 3.1
    h = 1.45
    R_orb = R_E + h
    O = (0.0, 0.0)

    # Earth arc
    ang_e = np.linspace(np.radians(28), np.radians(152), 200)
    ax.plot(R_E * np.cos(ang_e), R_E * np.sin(ang_e), color="#0F172A", lw=2.0)
    ax.fill_between(R_E * np.cos(ang_e), 0, R_E * np.sin(ang_e), color="#E2E8F0", alpha=0.55)

    # Orbit arc
    ang_o = np.linspace(np.radians(28), np.radians(152), 200)
    ax.plot(R_orb * np.cos(ang_o), R_orb * np.sin(ang_o), color="#1D4ED8", lw=1.6, ls="--")

    # Ground station at 90 deg (top of Earth circle)
    GS = (0.0, R_E)
    ax.plot(*GS, marker="^", markersize=8, color="#0F172A", zorder=6)
    ax.text(0.18, R_E - 0.58, "Stasiun Bumi\n(PENS Surabaya)", fontsize=8.5, fontweight="bold",
            color="#0F172A", bbox=dict(boxstyle="square,pad=0.18", fc="#F1F5F9", ec="none"))

    # Local horizon tangent line at GS
    ax.plot([-5.1, 5.1], [R_E, R_E], color="#475569", lw=1.1, ls="-.")
    ax.text(-5.1, R_E - 0.28, "Horizon Lokal ($\\theta = 0^\\circ$, AOS)", fontsize=8.2, color="#334155")
    ax.text(2.8, R_E - 0.28, "Horizon Lokal ($\\theta = 0^\\circ$, LOS)", fontsize=8.2, color="#334155")

    # Satellite at angle 125 deg (approaching from West)
    sat_ang = np.radians(125)
    SAT = (R_orb * np.cos(sat_ang), R_orb * np.sin(sat_ang))
    ax.plot(*SAT, marker="s", markersize=8, color="#1D4ED8", zorder=7)
    ax.text(SAT[0] - 0.45, SAT[1] + 0.30, "Satelit LEO ($h = 550\\text{ km}$)", ha="right",
            fontsize=9, fontweight="bold", color="#1D4ED8")

    # Zenith point at 90 deg
    ZEN = (0.0, R_orb)
    ax.plot(*ZEN, marker="o", markersize=5.5, color="#15803D", zorder=7)
    ax.text(0.18, R_orb + 0.18, "TCA / Zenith ($\\theta = 90^\\circ$)", fontsize=8.5, fontweight="bold", color="#15803D")

    # Radii lines from O
    ax.plot([0, 0], [0, R_orb], color="#64748B", lw=1.0, ls=":")
    ax.plot([0, SAT[0]], [0, SAT[1]], color="#64748B", lw=1.1)
    ax.plot(0, 0, marker="o", markersize=5, color="#0F172A")
    ax.text(0.18, 0.08, "Pusat Bumi $O$", fontsize=8.5, fontweight="bold")

    # Labels R_E and R_E + h
    ax.text(0.16, R_E * 0.44, "$R_E = 6.371\\text{ km}$", fontsize=8.5, color="#334155")
    ax.text(SAT[0] * 0.45 - 0.85, SAT[1] * 0.45, "$r_{\\mathrm{orb}} = R_E + h$", fontsize=8.5,
            color="#334155", rotation=-55)

    # Slant range line GS -> SAT
    ax.plot([GS[0], SAT[0]], [GS[1], SAT[1]], color="#B91C1C", lw=1.7)
    mid_sr = ((GS[0] + SAT[0]) / 2, (GS[1] + SAT[1]) / 2)
    ax.text(mid_sr[0] + 0.35, mid_sr[1] + 0.35, "Slant Range $d(\\psi)$", fontsize=8.8,
            fontweight="bold", color="#B91C1C", ha="center",
            bbox=dict(boxstyle="square,pad=0.15", fc="#FFFFFF", ec="none", alpha=0.85))

    # Elevation angle arc at GS
    el_deg = math.degrees(math.atan2(SAT[1] - GS[1], GS[0] - SAT[0]))
    arc_el = patches.Arc(GS, 1.5, 1.5, angle=0, theta1=180 - el_deg, theta2=180, color="#15803D", lw=1.5)
    ax.add_patch(arc_el)
    ax.text(GS[0] - 1.05, GS[1] + 0.14, "$\\theta$", fontsize=10, fontweight="bold", color="#15803D")

    # Geocentric angle psi arc at O
    arc_psi = patches.Arc(O, 1.4, 1.4, angle=0, theta1=90, theta2=125, color="#1D4ED8", lw=1.4)
    ax.add_patch(arc_psi)
    ax.text(-0.38, 0.82, "$\\psi$", fontsize=10, fontweight="bold", color="#1D4ED8")

    # Velocity vector v_orb tangent at SAT
    vx = math.sin(sat_ang) * 1.1
    vy = -math.cos(sat_ang) * 1.1
    ax.annotate("", xy=(SAT[0] + vx, SAT[1] + vy), xytext=SAT,
                arrowprops=dict(arrowstyle="->", color="#0F172A", lw=1.6))
    ax.text(SAT[0] + vx + 0.08, SAT[1] + vy + 0.12, "$\\vec{v}_{\\mathrm{orb}}$", fontsize=9.5, fontweight="bold")

    ax.set_title("Geometri Lintasan Orbit Melingkar Satelit LEO terhadap Stasiun Bumi",
                 fontsize=11, fontweight="bold", color="#0F172A", pad=6)
    plt.tight_layout()
    plt.savefig(os.path.join(THEORY_DIR, "fig_teori2_geometri_leo.png"), dpi=300)
    plt.close(fig)


def make_fig3_curves():
    R_E = 6371.0
    MU = 398600.4418
    C_KM = 299792.458
    alt_km = 550.0
    r_orb = R_E + alt_km
    w_orb = math.sqrt(MU / r_orb) / r_orb
    psi_max = math.acos(R_E / r_orb)

    p = np.linspace(-1.0, 1.0, 400)
    psi = p * psi_max
    slant = np.sqrt(R_E**2 + r_orb**2 - 2.0 * R_E * r_orb * np.cos(psi))
    elev = np.degrees(np.arcsin(np.clip((r_orb * np.cos(psi) - R_E) / slant, -1.0, 1.0)))
    v_rad = (R_E * r_orb * w_orb * np.sin(psi)) / slant

    bands = [
        ("VHF 145,8 MHz", 145.8, "#15803D", "-"),
        ("UHF 437,0 MHz", 437.0, "#B45309", "--"),
        ("S-Band 2,2 GHz", 2200.0, "#1D4ED8", "-."),
    ]

    fig, (ax1, ax2) = plt.subplots(1, 2, figsize=(8.2, 3.6), dpi=300)

    # Subplot 1: Doppler S-Curve
    for lbl, fc, col, ls in bands:
        fd_khz = (-(v_rad / C_KM) * (fc * 1e6)) / 1000.0
        ax1.plot(p, fd_khz, label=lbl, color=col, ls=ls, lw=1.7)
    ax1.axhline(0, color="#64748B", lw=0.8, ls=":")
    ax1.axvline(0, color="#64748B", lw=0.8, ls=":")
    ax1.set_title("Kurva-S Pergeseran Doppler ($h = 550\\text{ km}$)", fontsize=10, fontweight="bold")
    ax1.set_xlabel("Progres Lintasan $p$ ($-1$ AOS $\\rightarrow$ $0$ Zenith $\\rightarrow$ $+1$ LOS)", fontsize=8.5)
    ax1.set_ylabel("Doppler Shift $f_d$ (kHz)", fontsize=9)
    ax1.grid(True, linestyle=":", alpha=0.6)
    ax1.legend(fontsize=8, loc="upper right", frameon=True)

    # Subplot 2: FSPL vs Elevation (approaching half p in [-1, 0])
    half_el = elev[:200]
    half_d = slant[:200]
    for lbl, fc, col, ls in bands:
        fspl = 20.0 * np.log10(half_d) + 20.0 * np.log10(fc) + 32.45
        ax2.plot(half_el, fspl, label=lbl, color=col, ls=ls, lw=1.7)
    ax2.set_title("Free-Space Path Loss vs Sudut Elevasi", fontsize=10, fontweight="bold")
    ax2.set_xlabel("Sudut Elevasi $\\theta$ (derajat)", fontsize=8.5)
    ax2.set_ylabel("FSPL (dB)", fontsize=9)
    ax2.grid(True, linestyle=":", alpha=0.6)
    ax2.legend(fontsize=8, loc="upper right", frameon=True)
    ax2.annotate("$\\Delta\\mathrm{FSPL} \\approx 13{,}8\\text{ dB}$", xy=(15, 165), fontsize=8.5,
                 bbox=dict(boxstyle="square,pad=0.25", fc="#FFFFFF", ec="#94A3B8", lw=0.7))

    plt.tight_layout()
    plt.savefig(os.path.join(THEORY_DIR, "fig_teori3_kurva_doppler_fspl.png"), dpi=300)
    plt.close(fig)


if __name__ == "__main__":
    make_fig2_geometry()
    make_fig3_curves()
    print("Theory figures ready.")
