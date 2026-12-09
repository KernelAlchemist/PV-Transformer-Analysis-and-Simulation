#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
PV Power Plant Transformer Loss & Economic Analysis — Clean Minimalist GUI
Requirements: numpy, matplotlib, tkinter (optional: pandas for PVGIS CSV)
Usage:
    python pv_trafo_gui.py          # Launch clean minimalist GUI
    python pv_trafo_gui.py --test   # Headless verification + PNG export
Note: Default transformer & economic figures are baseline assumptions; replace with catalog/market quotes.
"""
import csv
import math
import os
import sys
import tempfile
import numpy as np

try:
    import tkinter as tk
    from tkinter import filedialog, messagebox, ttk
except ImportError:
    tk = None

from matplotlib.figure import Figure

# ----------------------------------------------------------------- Constants & Minimalist Palette
T = 8760
MONTH_DAYS = [31, 28, 31, 30, 31, 30, 31, 31, 30, 31, 30, 31]
MONTH_CUM = np.cumsum([0] + MONTH_DAYS)
MONTHS_EN = ["Jan", "Feb", "Mar", "Apr", "May", "Jun", "Jul", "Aug", "Sep", "Oct", "Nov", "Dec"]
KT = np.array([0.74, 0.80, 0.86, 0.91, 0.94, 0.97, 0.99, 0.98, 0.96, 0.90, 0.80, 0.72])
TA = np.array([7, 8, 11, 15, 20, 25, 28, 28, 23, 18, 12, 8], dtype=float)

SC = ("A", "B", "D")
COL = {"A": "#2563EB", "B": "#D97706", "D": "#0D9488"}  # Cobalt, Warm Ochre, Forest Teal
NAME = {
    "A": "A: Standard",
    "B": "B: Low-Loss (Amorphous)",
    "D": "D: Oversized Unit",
}

# Clean Light-Minimalist Studio Palette
UI = {
    "bg": "#F8FAFC",          # Soft alabaster canvas
    "panel": "#F1F5F9",       # Subtle sidebar surface
    "card": "#FFFFFF",        # Pure white elevated cards
    "card_alt": "#F8FAFC",    # Input & hover surface
    "border": "#E2E8F0",      # Crisp 1px hairline border
    "text": "#0F172A",        # Deep slate ink
    "muted": "#64748B",       # Muted cool gray labels
    "accent": "#0F172A",      # Restrained charcoal primary accent
    "primary": "#2563EB",     # Clean cobalt action button
    "primary_hov": "#1D4ED8",
    "success": "#059669",     # Muted emerald
    "danger": "#DC2626",      # Muted crimson
    "grid": "#E2E8F0",        # Subtle chart gridlines
}

# (key, label, min, max, default, step, unit)
GROUPS = [
    ("PV Plant (Synthetic Solar Model)", [
        ("lat", "Latitude", 30, 45, 37.2, 0.1, "°"),
        ("kwp", "DC Installed Capacity", 500, 3000, 1200, 50, "kWp"),
        ("pinv", "Inverter AC Limit", 500, 2000, 1000, 50, "kW"),
        ("tilt", "Module Tilt Angle", 0, 60, 30, 1, "°"),
        ("azim", "Azimuth (0=South, +West)", -90, 90, 0, 5, "°"),
        ("loss", "System Losses", 0, 30, 14, 0.5, "%"),
        ("inveff", "Inverter Efficiency", 90, 100, 98, 0.1, "%"),
        ("sky", "Clearness Multiplier", 0.6, 1.2, 1.0, 0.01, "-"),
        ("sigma", "Cloud Variability", 0, 0.4, 0.18, 0.01, "-"),
        ("seed", "Random Seed", 0, 99, 1, 1, "-"),
        ("csvkwp", "PVGIS CSV Reference kWp", 100, 5000, 1200, 50, "kWp"),
    ]),
    ("Day Selection & Load PF", [
        ("doy", "Selected Day of Year", 1, 365, 172, 1, "day"),
        ("cosphi", "Power Factor cosφ", 0.8, 1.0, 1.0, 0.01, "-"),
    ]),
    ("Transformer A (Standard Reference)", [
        ("SnA", "Rated Power Sn", 250, 3150, 1000, 50, "kVA"),
        ("PfeA", "No-Load Core Loss PFe", 0.2, 5, 1.7, 0.05, "kW"),
        ("PcuA", "Full-Load Copper Loss PCu", 2, 30, 10.5, 0.1, "kW"),
        ("i0A", "No-Load Current i0", 0.1, 3, 1.0, 0.05, "%"),
        ("ukA", "Short-Circuit Impedance uk", 3, 10, 6.0, 0.1, "%"),
    ]),
    ("Transformer B (Low-Loss, Sn = A)", [
        ("PfeB", "No-Load Core Loss PFe", 0.1, 5, 0.5, 0.05, "kW"),
        ("PcuB", "Full-Load Copper Loss PCu", 2, 30, 10.5, 0.1, "kW"),
        ("i0B", "No-Load Current i0", 0.05, 3, 0.25, 0.05, "%"),
    ]),
    ("Transformer D (Oversized Capacity)", [
        ("SnD", "Rated Power Sn", 250, 3150, 1250, 50, "kVA"),
        ("PfeD", "No-Load Core Loss PFe", 0.2, 6, 2.0, 0.05, "kW"),
        ("PcuD", "Full-Load Copper Loss PCu", 2, 35, 12.5, 0.1, "kW"),
        ("i0D", "No-Load Current i0", 0.1, 3, 0.9, 0.05, "%"),
        ("ukD", "Short-Circuit Impedance uk", 3, 10, 6.0, 0.1, "%"),
    ]),
    ("Nominal Voltages", [
        ("vhv", "HV Grid Voltage", 6, 36, 34.5, 0.5, "kV"),
        ("vlv", "LV Inverter Voltage", 0.38, 0.69, 0.4, 0.01, "kV"),
    ]),
    ("Economics (Assumptions)", [
        ("lam", "Energy Tariff λ", 0.5, 10, 3.0, 0.1, "TL/kWh"),
        ("rate", "Discount Rate r", 1, 30, 10, 0.5, "%"),
        ("N", "Project Lifetime N", 5, 40, 25, 1, "yr"),
        ("prA", "Transformer A CAPEX", 5e5, 5e6, 1.5e6, 5e4, "TL"),
        ("prB", "Transformer B CAPEX", 5e5, 5e6, 1.95e6, 5e4, "TL"),
        ("prD", "Transformer D CAPEX", 5e5, 5e6, 1.8e6, 5e4, "TL"),
    ]),
]
PV_KEYS = ("lat", "kwp", "pinv", "tilt", "azim", "loss", "inveff", "sky", "sigma", "seed", "csvkwp")


# ------------------------------------------------------------------ Simulation Engine
def pv_profile(p):
    """Synthetic hourly AC power profile (kW), 8760 hours. Used when no PVGIS CSV is loaded."""
    n = np.arange(T)
    doy = n // 24 + 1
    hr = n % 24 + 0.5
    lat, tilt, az = map(math.radians, (p["lat"], p["tilt"], p["azim"]))
    dec = math.radians(23.45) * np.sin(2 * np.pi * (284 + doy) / 365)
    w = np.radians(15 * (hr - 12))
    cosz = np.clip(np.sin(lat) * np.sin(dec) + np.cos(lat) * np.cos(dec) * np.cos(w), 0, 1)
    cosi = (
        np.sin(dec) * np.sin(lat) * math.cos(tilt)
        - np.sin(dec) * np.cos(lat) * math.sin(tilt) * math.cos(az)
        + np.cos(dec) * np.cos(lat) * math.cos(tilt) * np.cos(w)
        + np.cos(dec) * np.sin(lat) * math.sin(tilt) * math.cos(az) * np.cos(w)
        + np.cos(dec) * math.sin(tilt) * math.sin(az) * np.sin(w)
    )
    cosi = np.clip(cosi, 0, None)
    zdeg = np.degrees(np.arccos(np.clip(cosz, 0, 1)))
    am = 1 / (cosz + 0.50572 * (96.07995 - zdeg) ** -1.6364 + 1e-9)
    i0n = 1361 * (1 + 0.033 * np.cos(2 * np.pi * doy / 365))
    tb = 0.7 ** (am ** 0.678)
    dni = np.where(cosz > 0.02, i0n * tb, 0)
    dhi = np.where(cosz > 0.02, i0n * cosz * (0.2710 - 0.2939 * tb), 0).clip(0)
    mon = np.searchsorted(MONTH_CUM, doy - 1, side="right") - 1
    rng = np.random.default_rng(int(p["seed"]))
    fday = (
        np.clip(KT * p["sky"], 0, 1.05)[np.searchsorted(MONTH_CUM, np.arange(365), side="right") - 1]
        + p["sigma"] * rng.standard_normal(365)
    )
    f = np.clip(fday, 0.12, 1.0)[doy - 1]
    beam = dni * f ** 1.1
    dif = dhi * (0.5 + 0.5 * f)
    ghi = beam * cosz + dif
    g = beam * cosi + dif * (1 + math.cos(tilt)) / 2 + 0.2 * ghi * (1 - math.cos(tilt)) / 2
    ta = TA[mon] + 5 * np.sin(2 * np.pi * (hr - 9) / 24)
    tc = ta + 0.03 * g
    pdc = p["kwp"] * g / 1000 * (1 - 0.004 * (tc - 25)) * (1 - p["loss"] / 100)
    return np.minimum(pdc * p["inveff"] / 100, p["pinv"]).clip(0)


def load_pvgis(path):
    """Parse PVGIS hourly CSV into an 8760-hour average AC power series (kW)."""
    import pandas as pd

    with open(path, encoding="utf-8", errors="ignore") as fh:
        lines = fh.read().splitlines()
    i0 = next(i for i, l in enumerate(lines) if l.startswith("time"))
    rows = []
    for l in lines[i0 + 1 :]:
        if not l or not l[0].isdigit():
            break
        rows.append(l.split(","))
    df = pd.DataFrame(rows, columns=lines[i0].split(","))
    s = pd.Series(df["P"].astype(float).values / 1000.0, index=pd.to_datetime(df["time"], format="%Y%m%d:%H%M"))
    s = s[~((s.index.month == 2) & (s.index.day == 29))]
    g = s.groupby([s.index.month, s.index.day, s.index.hour]).mean().values
    if len(g) != T:
        raise ValueError(f"Expected 8760 hourly records, found {len(g)}")
    return g


def scen(p, k):
    if k == "A":
        return p["SnA"], p["PfeA"], p["PcuA"], p["i0A"], p["ukA"]
    if k == "B":
        return p["SnA"], p["PfeB"], p["PcuB"], p["i0B"], p["ukA"]
    return p["SnD"], p["PfeD"], p["PcuD"], p["i0D"], p["ukD"]


def eta_x(x, Sn, Pfe, Pcu, cos):
    return x * Sn * cos / (x * Sn * cos + Pfe + x ** 2 * Pcu)


def analyze(p, pac, sens_mode="a"):
    cos = p["cosphi"]
    d0 = (int(p["doy"]) - 1) * 24
    idx = MONTH_CUM[:-1] * 24
    R = {}
    for k in SC:
        Sn, Pfe, Pcu, i0, uk = scen(p, k)
        x = pac / cos / Sn
        cu = Pcu * x ** 2
        Eout, Efe, Ecu = pac.sum(), Pfe * T, cu.sum()
        xd = x[d0 : d0 + 24]
        ld = Pfe + Pcu * xd ** 2
        Eo_d = pac[d0 : d0 + 24].sum()
        on = x > 0
        R[k] = dict(
            Sn=Sn,
            Pfe=Pfe,
            Pcu=Pcu,
            i0=i0,
            uk=uk,
            x=x,
            xopt=math.sqrt(Pfe / Pcu),
            Eout=Eout,
            Efe=Efe,
            Ecu=Ecu,
            Eloss=Efe + Ecu,
            eta=Eout / (Eout + Efe + Ecu),
            xmean=x[on].mean() if on.any() else 0,
            xmax=x.max(),
            hover=int((x > 1).sum()),
            hon=int(on.sum()),
            xd=xd,
            loss_h=ld,
            Eo_d=Eo_d,
            loss_d=ld.sum(),
            eta_d=Eo_d / (Eo_d + ld.sum()) if Eo_d > 0 else 0,
            mon_fe=np.array(MONTH_DAYS) * 24 * Pfe / 1000,
            mon_cu=np.add.reduceat(cu, idx) / 1000,
        )
    r, N, lam = p["rate"] / 100, p["N"], p["lam"]
    ann = N if r == 0 else (1 - (1 + r) ** -N) / r
    for k in SC:
        c = R[k]
        c["cost"] = c["Eloss"] * lam
        c["price"] = p["pr" + k]
        c["toc"] = c["price"] + c["cost"] * ann
        c["dE"] = R["A"]["Eloss"] - c["Eloss"]
        c["gain"] = R["A"]["cost"] - c["cost"]
        c["spb"] = (c["price"] - R["A"]["price"]) / c["gain"] if c["gain"] > 1e-9 else float("inf")
        c["be"] = c["gain"] * ann

    S2 = (R["A"]["x"] ** 2).sum()
    PcuA, PfeA = R["A"]["Pcu"], R["A"]["Pfe"]
    rs = np.linspace(0.05, 0.40, 71)
    if sens_mode == "a":
        E = (rs * PcuA * T + PcuA * S2) / 1000
    else:
        C = PfeA * PcuA
        E = (np.sqrt(C * rs) * T + np.sqrt(C / rs) * S2) / 1000
    R["sens"] = dict(r=rs, E=E, ropt=S2 / T, mode=sens_mode)
    return R


def date_str(doy):
    m = int(np.searchsorted(MONTH_CUM, doy - 1, side="right"))
    return f"{doy - MONTH_CUM[m - 1]} {MONTHS_EN[m - 1]}"


def kpi_rows(R):
    f = lambda fn: [fn(R[k]) for k in SC]
    inf = lambda v: "∞ (No savings)" if v == float("inf") else f"{v:.1f} yr"
    return [
        ("Rated Power Sn [kVA]", f(lambda c: f"{c['Sn']:.0f}")),
        ("Core / Copper Loss PFe / PCu [kW]", f(lambda c: f"{c['Pfe']:.2f} / {c['Pcu']:.2f}")),
        ("Loss Ratio PFe / PCu", f(lambda c: f"{c['Pfe'] / c['Pcu']:.3f}")),
        ("Optimal Load Factor x_opt = √(PFe/PCu) [%]", f(lambda c: f"{c['xopt'] * 100:.1f}")),
        ("Mean Active-Hour Loading [%]", f(lambda c: f"{c['xmean'] * 100:.1f}")),
        ("Peak Loading [%] / Overload Hours (x > 1)", f(lambda c: f"{c['xmax'] * 100:.1f} / {c['hover']}")),
        ("Annual Output Energy [MWh]", f(lambda c: f"{c['Eout'] / 1000:.1f}")),
        ("Annual Core Loss EFe [MWh]", f(lambda c: f"{c['Efe'] / 1000:.2f}")),
        ("Annual Copper Loss ECu [MWh]", f(lambda c: f"{c['Ecu'] / 1000:.2f}")),
        ("Annual Total Loss [MWh]", f(lambda c: f"{c['Eloss'] / 1000:.2f}")),
        ("Annual Loss Share [%]", f(lambda c: f"{c['Eloss'] / (c['Eout'] + c['Eloss']) * 100:.3f}")),
        ("Annual All-Year Efficiency [%]", f(lambda c: f"{c['eta'] * 100:.3f}")),
        ("Selected Day Output [kWh]", f(lambda c: f"{c['Eo_d']:.0f}")),
        ("Selected Day Total Loss [kWh] (Fe + Cu)", f(lambda c: f"{c['loss_d']:.1f}")),
        ("Selected Day All-Day Efficiency [%]", f(lambda c: f"{c['eta_d'] * 100:.3f}")),
        ("Annual Loss Reduction vs. A [kWh]", f(lambda c: f"{c['dE']:.0f}")),
        ("Annual Loss Cost [TL]", f(lambda c: f"{c['cost']:,.0f}")),
        ("Annual Cost Savings vs. A [TL]", f(lambda c: f"{c['gain']:,.0f}")),
        ("Simple Payback Period (SPB)", f(lambda c: "—" if c is R["A"] else inf(c["spb"]))),
        ("Total Cost of Ownership — TOC [TL]", f(lambda c: f"{c['toc']:,.0f}")),
        ("Break-Even CAPEX Premium vs. A [TL]", f(lambda c: "—" if c is R["A"] else f"{c['be']:,.0f}")),
    ]


def eq_text(R, p):
    out = [
        "EQUIVALENT CIRCUIT PARAMETERS (Per-Unit on Sn Base & HV Ohms)\n"
        "For MATLAB / Simulink Three-Phase Transformer (Two Windings) Block\n"
        + "-" * 74
        + "\n"
    ]
    for k in SC:
        c = R[k]
        Sn = c["Sn"]
        rpu = c["Pcu"] / Sn
        xpu = math.sqrt(max((c["uk"] / 100) ** 2 - rpu ** 2, 0))
        fe = c["Pfe"] / Sn
        im = math.sqrt(max((c["i0"] / 100) ** 2 - fe ** 2, 1e-12))
        zb = p["vhv"] ** 2 * 1000 / Sn
        out.append(
            f"{NAME[k]}   (Sn = {Sn:.0f} kVA, HV/LV = {p['vhv']:.1f} / {p['vlv']:.2f} kV)\n"
            f"  Winding Resistance & Leakage (pu) : R_eq = {rpu:.5f} pu   |   X_eq = {xpu:.5f} pu\n"
            f"  Split Windings (Primary = Sec)    : R1 = R2 = {rpu / 2:.5f} pu,  L1 = L2 = {xpu / 2:.5f} pu\n"
            f"  Magnetizing Branch (pu)           : Rm = {Sn / c['Pfe']:.1f} pu      |   Xm = {1 / im:.1f} pu   (i0={c['i0']}%, uk={c['uk']}%)\n"
            f"  HV Base Impedance Z_b = {zb:.1f} Ω   : R_eq = {rpu * zb:.3f} Ω    |   X_eq = {xpu * zb:.3f} Ω (HV-referred)\n"
            f"  Per-Phase Core Resistance Rc (HV) : {(p['vhv'] * 1000 / math.sqrt(3)) ** 2 / (c['Pfe'] * 1000 / 3):,.0f} Ω\n"
        )
    return "\n".join(out)


# ------------------------------------------------------------------ Clean Light-Mode Plots
def draw_dashboard(fig, p, R, mode_label=""):
    fig.clear()
    fig.patch.set_facecolor(UI["bg"])
    ax = fig.subplots(2, 3)
    cos = p["cosphi"]
    doy = int(p["doy"])
    h = np.arange(24)

    for a in ax.flat:
        a.set_facecolor(UI["card"])
        a.grid(True, linestyle="--", linewidth=0.6, color=UI["grid"], alpha=0.9)
        a.set_axisbelow(True)
        a.tick_params(colors=UI["muted"], labelsize=8)
        a.xaxis.label.set_color(UI["muted"])
        a.yaxis.label.set_color(UI["muted"])
        a.title.set_color(UI["text"])
        a.title.set_fontsize(9.5)
        a.title.set_fontweight("bold")
        for spine in ("top", "right"):
            a.spines[spine].set_visible(False)
        for spine in ("bottom", "left"):
            a.spines[spine].set_color("#CBD5E1")

    def style_legend(axis, loc="best"):
        leg = axis.legend(fontsize=7, frameon=True, facecolor="#FFFFFF", edgecolor="#E2E8F0", framealpha=0.95, loc=loc)
        for txt in leg.get_texts():
            txt.set_color(UI["text"])

    # 1. Selected Day Load Profile
    a = ax[0, 0]
    a.bar(h, R["A"]["xd"] * 100, color=COL["A"], alpha=0.22, edgecolor=COL["A"], lw=0.8, width=0.72, label="A / B Loading")
    a.step(h, R["D"]["xd"] * 100, where="mid", color=COL["D"], lw=1.8, label="D Loading")
    a.set(title=f"Daily Load Profile ({date_str(doy)})", xlabel="Hour of Day", ylabel="Loading x (%)")
    style_legend(a)

    # 2. Instantaneous Efficiency Curve
    a = ax[0, 1]
    xs = np.linspace(0.02, 1.2, 300)
    for k in SC:
        c = R[k]
        a.plot(xs * 100, eta_x(xs, c["Sn"], c["Pfe"], c["Pcu"], cos) * 100, color=COL[k], lw=1.8, label=NAME[k])
        a.axvline(c["xopt"] * 100, color=COL[k], ls=":", lw=1.1, alpha=0.85)
    xo = R["A"]["xd"][R["A"]["xd"] > 0]
    a.scatter(
        xo * 100,
        eta_x(xo, R["A"]["Sn"], R["A"]["Pfe"], R["A"]["Pcu"], cos) * 100,
        s=18,
        c="#FFFFFF",
        edgecolors=COL["A"],
        linewidths=1.2,
        zorder=4,
        label="A: Selected Day Pts",
    )
    a.set(title="Efficiency Curve η(x) & Optimal x_opt", xlabel="Loading (%)", ylabel="Efficiency (%)", ylim=(96, 100))
    style_legend(a, loc="lower right")

    # 3. Load Duration Curve
    a = ax[0, 2]
    for k in ("A", "D"):
        a.plot(np.arange(T), np.sort(R[k]["x"])[::-1] * 100, color=COL[k], lw=1.8, label=f"Load Duration {k}")
    for k in SC:
        a.axhline(R[k]["xopt"] * 100, color=COL[k], ls="--", lw=1.0, alpha=0.8, label=f"x_opt {k}")
    a.axhline(100, color="#94A3B8", ls=":", lw=0.9)
    a.set(title="Annual Load Duration Curve", xlabel="Duration (Hours / Year)", ylabel="Loading (%)", xlim=(0, T))
    style_legend(a)

    # 4. Monthly Loss Breakdown
    a = ax[1, 0]
    m = np.arange(12)
    w = 0.27
    for i, k in enumerate(SC):
        a.bar(m + (i - 1) * w, R[k]["mon_fe"], w, color=COL[k], alpha=0.28, hatch="//", edgecolor=COL[k], lw=0.5)
        a.bar(m + (i - 1) * w, R[k]["mon_cu"], w, bottom=R[k]["mon_fe"], color=COL[k], alpha=0.88, label=NAME[k])
    a.set_xticks(m)
    a.set_xticklabels(MONTHS_EN, fontsize=7.5)
    a.set(title="Monthly Losses (Hatched: Core, Solid: Copper)", ylabel="Energy Loss (MWh)")
    style_legend(a)

    # 5. Sensitivity Sweep
    a = ax[1, 1]
    s = R["sens"]
    a.plot(s["r"], s["E"], color="#334155", lw=1.8, label="PFe/PCu Sweep (Load A)")
    for k in SC:
        a.plot(R[k]["Pfe"] / R[k]["Pcu"], R[k]["Eloss"] / 1000, "o", ms=6.5, color=COL[k], label=f"Unit {k}")
    if s["mode"] == "b":
        ro = s["ropt"]
        Eo = np.interp(ro, s["r"], s["E"])
        a.axvline(ro, color=UI["danger"], ls="--", lw=1.1, label=f"Optimum r = mean(x²) = {ro:.3f}")
        a.plot(ro, Eo, "*", color=UI["danger"], ms=11)
    a.set(title="Sensitivity: Annual Loss vs. PFe/PCu" + mode_label, xlabel="PFe / PCu Ratio", ylabel="Annual Loss (MWh)")
    style_legend(a)

    # 6. Hourly Loss on Selected Day
    a = ax[1, 2]
    for k in SC:
        a.step(
            h,
            R[k]["loss_h"],
            where="mid",
            color=COL[k],
            lw=1.8,
            label=f"{k}: η_day = {R[k]['eta_d'] * 100:.2f}%",
        )
    a.set(title="Hourly Loss on Selected Day (24/7 Core Loss)", xlabel="Hour of Day", ylabel="Power Loss (kW)")
    style_legend(a)


def selftest():
    p = {k[0]: k[4] for _, g in GROUPS for k in g}
    pac = pv_profile(p)
    R = analyze(p, pac, "b")
    print(f"Annual PV Yield: {pac.sum() / 1000:.0f} MWh  |  {pac.sum() / p['kwp']:.0f} kWh/kWp  |  Peak {pac.max():.0f} kW")
    print("x_opt A/B (%):", [round(R[k]["xopt"] * 100, 1) for k in "AB"])
    for r_, v in kpi_rows(R)[9:15]:
        print(f"{r_:45s}", v)
    print("r_opt (sens b):", round(R["sens"]["ropt"], 3))
    fig = Figure(figsize=(15, 8), constrained_layout=True)
    draw_dashboard(fig, p, R, " (b)")
    out_png = os.path.join(tempfile.gettempdir(), "dashboard_test.png")
    fig.savefig(out_png, dpi=100, facecolor=UI["bg"])
    print(f"Saved preview to: {out_png}")
    print(eq_text(R, p)[:420])
    print("OK")


# -------------------------------------------------------------------- Clean Minimalist GUI
class App:
    def __init__(self, root):
        self.root = root
        root.title("PV Transformer Analytics")
        root.geometry("1540x920")
        root.configure(bg=UI["bg"])

        self.vars = {}
        self.job = None
        self.pvkey = None
        self.pac = None
        self.csv = None
        self.sens = tk.StringVar(value="a")
        self.src = tk.StringVar(value="syn")

        self.setup_styles()
        self.build_topbar()

        pw = ttk.PanedWindow(root, orient="horizontal")
        pw.pack(fill="both", expand=True, padx=12, pady=(0, 12))

        left = ttk.Frame(pw, width=370, style="Panel.TFrame")
        pw.add(left, weight=0)

        right = ttk.Frame(pw, style="Bg.TFrame")
        pw.add(right, weight=1)

        self.build_left(left)
        self.build_right(right)
        self.update()

    def setup_styles(self):
        st = ttk.Style()
        try:
            st.theme_use("clam")
        except tk.TclError:
            pass

        st.configure(".", background=UI["bg"], foreground=UI["text"], font=("Segoe UI", 9))
        st.configure("Bg.TFrame", background=UI["bg"])
        st.configure("Panel.TFrame", background=UI["panel"])
        st.configure("Card.TFrame", background=UI["card"])

        st.configure(
            "Card.TLabelframe",
            background=UI["card"],
            foreground=UI["text"],
            bordercolor=UI["border"],
            relief="solid",
            borderwidth=1,
        )
        st.configure(
            "Card.TLabelframe.Label",
            background=UI["card"],
            foreground=UI["text"],
            font=("Segoe UI", 9, "bold"),
        )

        st.configure("TLabel", background=UI["card"], foreground=UI["text"])
        st.configure("Muted.TLabel", background=UI["card"], foreground=UI["muted"], font=("Segoe UI", 8))

        st.configure("TRadiobutton", background=UI["card"], foreground=UI["text"], indicatorcolor="#FFFFFF")
        st.map("TRadiobutton", indicatorcolor=[("selected", UI["primary"])], background=[("active", UI["card"])])

        st.configure(
            "Primary.TButton",
            background=UI["primary"],
            foreground="#FFFFFF",
            borderwidth=0,
            padding=(12, 6),
            font=("Segoe UI", 9, "bold"),
        )
        st.map("Primary.TButton", background=[("active", UI["primary_hov"])])

        st.configure(
            "Ghost.TButton",
            background="#FFFFFF",
            foreground=UI["text"],
            bordercolor="#CBD5E1",
            borderwidth=1,
            padding=(10, 5),
            font=("Segoe UI", 8),
        )
        st.map("Ghost.TButton", background=[("active", UI["panel"])])

        st.configure(
            "TEntry",
            fieldbackground="#FFFFFF",
            foreground=UI["text"],
            insertcolor=UI["text"],
            bordercolor="#CBD5E1",
        )
        st.configure(
            "TScale",
            background=UI["card"],
            troughcolor="#E2E8F0",
            sliderlength=14,
            borderwidth=0,
        )

        st.configure("TNotebook", background=UI["bg"], borderwidth=0, tabmargins=[0, 2, 0, 0])
        st.configure(
            "TNotebook.Tab",
            background=UI["panel"],
            foreground=UI["muted"],
            padding=(16, 8),
            font=("Segoe UI", 9, "bold"),
            borderwidth=0,
        )
        st.map(
            "TNotebook.Tab",
            background=[("selected", UI["card"]), ("active", "#E2E8F0")],
            foreground=[("selected", UI["text"]), ("active", UI["text"])],
        )

        st.configure(
            "Treeview",
            background=UI["card"],
            foreground=UI["text"],
            fieldbackground=UI["card"],
            rowheight=28,
            bordercolor=UI["border"],
            borderwidth=1,
            font=("Segoe UI", 9),
        )
        st.configure(
            "Treeview.Heading",
            background=UI["panel"],
            foreground=UI["text"],
            font=("Segoe UI", 9, "bold"),
            borderwidth=1,
            relief="flat",
        )
        st.map("Treeview", background=[("selected", "#DBEAFE")], foreground=[("selected", UI["text"])])

        st.configure(
            "Vertical.TScrollbar",
            background="#CBD5E1",
            troughcolor=UI["panel"],
            borderwidth=0,
            arrowcolor=UI["muted"],
        )

    # ---- Top Application Header Bar
    def build_topbar(self):
        bar = tk.Frame(self.root, bg=UI["card"], height=52, highlightbackground=UI["border"], highlightthickness=1)
        bar.pack(fill="x", padx=12, pady=(12, 10))
        bar.pack_propagate(False)

        left_box = tk.Frame(bar, bg=UI["card"])
        left_box.pack(side="left", padx=16)
        tk.Label(
            left_box,
            text="PV Transformer Analytics",
            bg=UI["card"],
            fg=UI["text"],
            font=("Segoe UI", 11, "bold"),
        ).pack(side="left")
        tk.Label(
            left_box,
            text="   •   Loss, Efficiency & Lifecycle Cost Simulation",
            bg=UI["card"],
            fg=UI["muted"],
            font=("Segoe UI", 9),
        ).pack(side="left")

        right_box = tk.Frame(bar, bg=UI["card"])
        right_box.pack(side="right", padx=14)
        ttk.Button(right_box, text="Export PNG", style="Primary.TButton", command=self.save_png).pack(
            side="right", padx=4
        )
        ttk.Button(right_box, text="Export CSV", style="Ghost.TButton", command=self.save_csv).pack(
            side="right", padx=4
        )
        ttk.Button(right_box, text="Reset Defaults", style="Ghost.TButton", command=self.reset).pack(
            side="right", padx=4
        )

    # ---- Left Scrollable Parameter Sidebar
    def build_left(self, parent):
        cv = tk.Canvas(parent, width=355, bg=UI["panel"], highlightthickness=0)
        sb = ttk.Scrollbar(parent, command=cv.yview)
        cv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        cv.pack(side="left", fill="both", expand=True)

        fr = tk.Frame(cv, bg=UI["panel"])
        win = cv.create_window((0, 0), window=fr, anchor="nw")
        fr.bind("<Configure>", lambda e: cv.configure(scrollregion=cv.bbox("all")))
        cv.bind("<Configure>", lambda e: cv.itemconfigure(win, width=e.width))

        def wheel(e):
            cv.yview_scroll(-1 if (e.delta > 0 or e.num == 4) else 1, "units")

        evs = ("<MouseWheel>", "<Button-4>", "<Button-5>")
        parent.bind("<Enter>", lambda e: [cv.bind_all(ev, wheel) for ev in evs])
        parent.bind("<Leave>", lambda e: [cv.unbind_all(ev) for ev in evs])

        for title, params in GROUPS:
            lf = ttk.LabelFrame(fr, text=f"  {title}  ", style="Card.TLabelframe", padding=8)
            lf.pack(fill="x", padx=4, pady=4)

            if title.startswith("PV Plant"):
                ttk.Radiobutton(
                    lf, text="Synthetic Clear-Sky + Cloud Model", variable=self.src, value="syn", command=self.schedule
                ).pack(anchor="w", pady=(0, 3))
                row = ttk.Frame(lf, style="Card.TFrame")
                row.pack(fill="x", pady=(0, 6))
                ttk.Radiobutton(row, text="PVGIS CSV", variable=self.src, value="csv", command=self.use_csv).pack(
                    side="left"
                )
                ttk.Button(row, text="Load CSV...", style="Ghost.TButton", command=self.pick_csv).pack(
                    side="left", padx=6
                )
                self.csvlbl = ttk.Label(row, text="(none)", style="Muted.TLabel")
                self.csvlbl.pack(side="left")

            for key, lab, lo, hi, dv, st, un in params:
                v = tk.DoubleVar(value=dv)
                self.vars[key] = v
                r = ttk.Frame(lf, style="Card.TFrame")
                r.pack(fill="x", pady=2)
                ttk.Label(r, text=f"{lab} [{un}]", style="Muted.TLabel").pack(anchor="w")
                r2 = ttk.Frame(r, style="Card.TFrame")
                r2.pack(fill="x")
                sc = ttk.Scale(
                    r2,
                    from_=lo,
                    to=hi,
                    variable=v,
                    command=lambda val, v=v, st=st, lo=lo: self.snap(v, val, st, lo),
                )
                sc.pack(side="left", fill="x", expand=True)
                e = ttk.Entry(r2, textvariable=v, width=9, justify="right")
                e.pack(side="left", padx=(6, 0))
                e.bind("<Return>", self.schedule)
                e.bind("<FocusOut>", self.schedule)

            if title.startswith("Day Selection"):
                b = ttk.Frame(lf, style="Card.TFrame")
                b.pack(fill="x", pady=(6, 2))
                for t, d in (("21 Mar", 80), ("21 Jun", 172), ("23 Sep", 266), ("21 Dec", 355)):
                    ttk.Button(
                        b,
                        text=t,
                        width=7,
                        style="Ghost.TButton",
                        command=lambda d=d: (self.vars["doy"].set(d), self.schedule()),
                    ).pack(side="left", padx=2, expand=True)

            if title.startswith("Transformer A"):
                ttk.Label(
                    lf,
                    text="Note: Transformer B inherits Sn and uk from Unit A.",
                    style="Muted.TLabel",
                ).pack(anchor="w", pady=(4, 0))

        lf = ttk.LabelFrame(fr, text="  Sensitivity Sweep Mode (PFe / PCu)  ", style="Card.TLabelframe", padding=8)
        lf.pack(fill="x", padx=4, pady=(4, 8))
        ttk.Radiobutton(
            lf, text="(a) Fixed PCu, varying PFe", variable=self.sens, value="a", command=self.schedule
        ).pack(anchor="w")
        ttk.Radiobutton(
            lf,
            text="(b) Constant PFe · PCu (true optimum)",
            variable=self.sens,
            value="b",
            command=self.schedule,
        ).pack(anchor="w", pady=(3, 0))

    def snap(self, v, val, st, lo):
        v.set(round(round((float(val) - lo) / st) * st + lo, 6))
        self.schedule()

    def reset(self):
        for _, g in GROUPS:
            for k in g:
                self.vars[k[0]].set(k[4])
        self.schedule()

    # ---- Right Minimalist Workspace
    def build_right(self, parent):
        # 1. Clean 4-Card KPI Summary Strip
        kpi_strip = tk.Frame(parent, bg=UI["bg"])
        kpi_strip.pack(fill="x", padx=(10, 0), pady=(0, 10))
        self.kpi_cards = {}
        card_defs = [
            ("yield", "ANNUAL PV GENERATION", COL["A"]),
            ("clip", "INVERTER CLIPPING", COL["B"]),
            ("best", "LOWEST TOTAL LOSS UNIT", COL["D"]),
            ("ropt", "OPTIMAL PFe/PCu RATIO", "#475569"),
        ]
        for idx, (cid, title, stripe_col) in enumerate(card_defs):
            card = tk.Frame(
                kpi_strip,
                bg=UI["card"],
                highlightbackground=UI["border"],
                highlightthickness=1,
            )
            card.pack(side="left", fill="both", expand=True, padx=(0 if idx == 0 else 10, 0))

            # Subtle 3px top accent rule
            tk.Frame(card, bg=stripe_col, height=3).pack(fill="x")

            body = tk.Frame(card, bg=UI["card"], padx=14, pady=9)
            body.pack(fill="both", expand=True)
            tk.Label(body, text=title, bg=UI["card"], fg=UI["muted"], font=("Segoe UI", 8, "bold")).pack(anchor="w")
            val_lbl = tk.Label(body, text="—", bg=UI["card"], fg=UI["text"], font=("Segoe UI", 14, "bold"))
            val_lbl.pack(anchor="w", pady=(2, 0))
            sub_lbl = tk.Label(body, text="—", bg=UI["card"], fg=UI["muted"], font=("Segoe UI", 8))
            sub_lbl.pack(anchor="w")
            self.kpi_cards[cid] = (val_lbl, sub_lbl)

        # 2. Tabbed Views
        nb = ttk.Notebook(parent)
        nb.pack(fill="both", expand=True, padx=(10, 0))

        # Tab 1: Visual Charts Dashboard
        t1 = ttk.Frame(nb, style="Bg.TFrame")
        nb.add(t1, text="  Analytics Dashboard  ")
        from matplotlib.backends.backend_tkagg import FigureCanvasTkAgg, NavigationToolbar2Tk

        self.fig = Figure(constrained_layout=True, facecolor=UI["bg"])
        self.cv = FigureCanvasTkAgg(self.fig, master=t1)
        tb = NavigationToolbar2Tk(self.cv, t1)
        tb.config(background=UI["card"])
        for child in tb.winfo_children():
            try:
                child.config(background=UI["card"])
            except tk.TclError:
                pass
        tb.pack(side="bottom", fill="x")
        self.cv.get_tk_widget().pack(fill="both", expand=True)

        # Tab 2: Detailed KPI Comparison Table
        t2 = ttk.Frame(nb, style="Card.TFrame")
        nb.add(t2, text="  KPI & Economic Matrix  ")
        self.tv = ttk.Treeview(t2, columns=("m",) + SC, show="headings")
        for c, t, w in (
            ("m", "Performance / Economic Metric", 380),
            ("A", NAME["A"], 190),
            ("B", NAME["B"], 190),
            ("D", NAME["D"], 190),
        ):
            self.tv.heading(c, text=t)
            self.tv.column(c, width=w, anchor="w" if c == "m" else "center")
        self.tv.tag_configure("even", background="#FFFFFF")
        self.tv.tag_configure("odd", background="#F8FAFC")
        sb = ttk.Scrollbar(t2, command=self.tv.yview)
        self.tv.configure(yscrollcommand=sb.set)
        sb.pack(side="right", fill="y")
        self.tv.pack(fill="both", expand=True, padx=8, pady=8)

        # Tab 3: Simulink Verification
        t3 = ttk.Frame(nb, style="Card.TFrame")
        nb.add(t3, text="  Simulink Validation  ")
        self.build_sim(t3)

        # Tab 4: Equivalent Circuit Parameters
        t4 = ttk.Frame(nb, style="Card.TFrame")
        nb.add(t4, text="  Equivalent Circuit (pu / Ω)  ")
        self.eq = tk.Text(
            t4,
            font=("Consolas", 10),
            bg="#FFFFFF",
            fg=UI["text"],
            insertbackground=UI["text"],
            relief="flat",
            padx=18,
            pady=18,
            wrap="none",
        )
        self.eq.pack(fill="both", expand=True)

    def build_sim(self, t):
        wrap = ttk.Frame(t, style="Card.TFrame", padding=18)
        wrap.pack(fill="both", expand=True)

        top = ttk.Frame(wrap, style="Card.TFrame")
        top.pack(fill="x", pady=(0, 14))
        ttk.Label(top, text="Target Transformer:", font=("Segoe UI", 9, "bold")).pack(side="left", padx=(0, 8))
        self.simsc = tk.StringVar(value="A")
        cb = ttk.Combobox(top, textvariable=self.simsc, values=list(SC), width=5, state="readonly")
        cb.pack(side="left")
        cb.bind("<<ComboboxSelected>>", self.schedule)
        ttk.Label(
            top,
            text="   Enter Simulink measured losses (kW) below. Relative error < 3.0% highlights in green.",
            style="Muted.TLabel",
        ).pack(side="left")

        g = ttk.Frame(wrap, style="Card.TFrame")
        g.pack(anchor="w")
        headers = ("Load Factor x [%]", "Analytical Loss [kW]", "Analytical η [%]", "Simulink Loss [kW]", "Relative Error [%]")
        for j, h in enumerate(headers):
            ttk.Label(g, text=h, foreground=UI["text"], font=("Segoe UI", 9, "bold")).grid(
                row=0, column=j, padx=14, pady=6
            )

        self.loads = [10, 25, 50, 75, 100]
        self.simv = []
        self.simlbl = []
        for i, x in enumerate(self.loads, 1):
            ttk.Label(g, text=f"{x}%", font=("Segoe UI", 9, "bold")).grid(row=i, column=0, pady=5)
            la = ttk.Label(g)
            lb = ttk.Label(g)
            le = ttk.Label(g, font=("Segoe UI", 9, "bold"))
            la.grid(row=i, column=1)
            lb.grid(row=i, column=2)
            le.grid(row=i, column=4)
            sv = tk.StringVar()
            sv.trace_add("write", self.schedule)
            self.simv.append(sv)
            ttk.Entry(g, textvariable=sv, width=12, justify="center").grid(row=i, column=3, padx=14, pady=4)
            self.simlbl.append((la, lb, le))

    # ---- PVGIS Data Source
    def pick_csv(self):
        f = filedialog.askopenfilename(filetypes=[("PVGIS CSV", "*.csv"), ("All Files", "*.*")])
        if not f:
            return
        try:
            self.csv = load_pvgis(f)
            self.csvlbl.config(text=os.path.basename(f)[-20:])
            self.src.set("csv")
            self.pvkey = None
            self.schedule()
        except Exception as ex:
            messagebox.showerror("PVGIS CSV Error", f"Failed to parse CSV file:\n{ex}")

    def use_csv(self):
        if self.csv is None:
            self.pick_csv()
        else:
            self.schedule()

    # ---- Debounced Recalculation
    def params(self):
        try:
            return {k: float(v.get()) for k, v in self.vars.items()}
        except tk.TclError:
            return None

    def schedule(self, *_):
        if self.job:
            self.root.after_cancel(self.job)
        self.job = self.root.after(70, self.update)

    def update(self):
        self.job = None
        p = self.params()
        if p is None:
            return
        key = (self.src.get(),) + tuple(p[k] for k in PV_KEYS)
        if key != self.pvkey:
            if self.src.get() == "csv" and self.csv is not None:
                self.pac = np.minimum(self.csv * p["kwp"] / p["csvkwp"], p["pinv"])
            else:
                self.pac = pv_profile(p)
            self.pvkey = key

        R = analyze(p, self.pac, self.sens.get())
        self.R, self.p = R, p

        draw_dashboard(self.fig, p, R, " (a)" if self.sens.get() == "a" else " (b)")
        self.cv.draw_idle()

        # Refresh KPI Summary Cards
        ann_mwh = self.pac.sum() / 1000.0
        spec_yield = self.pac.sum() / p["kwp"]
        clip_hrs = int((self.pac >= p["pinv"] - 1e-6).sum())
        best_k = min(SC, key=lambda k: R[k]["Eloss"])
        best_spb = R[best_k]["spb"]

        self.kpi_cards["yield"][0].config(text=f"{ann_mwh:,.1f} MWh")
        self.kpi_cards["yield"][1].config(text=f"Specific Yield: {spec_yield:,.0f} kWh/kWp")

        self.kpi_cards["clip"][0].config(text=f"{clip_hrs} hrs/yr")
        self.kpi_cards["clip"][1].config(text=f"DC/AC Ratio: {p['kwp'] / p['pinv']:.2f}")

        self.kpi_cards["best"][0].config(text=f"Unit {best_k} ({R[best_k]['eta'] * 100:.2f}%)")
        spb_str = "Reference Unit" if best_k == "A" else (f"SPB: {best_spb:.1f} yr" if best_spb < 1e6 else "No payback")
        self.kpi_cards["best"][1].config(text=f"Loss: {R[best_k]['Eloss'] / 1000:.2f} MWh  |  {spb_str}")

        self.kpi_cards["ropt"][0].config(text=f"{R['sens']['ropt']:.3f}")
        self.kpi_cards["ropt"][1].config(text=f"Optimal x_opt = √r = {math.sqrt(R['sens']['ropt']) * 100:.1f}%")

        # Refresh Treeview Table
        self.tv.delete(*self.tv.get_children())
        for idx, (lab, vals) in enumerate(kpi_rows(R)):
            self.tv.insert("", "end", values=(lab, *vals), tags=("even" if idx % 2 == 0 else "odd",))

        # Refresh Equivalent Circuit Text
        self.eq.delete("1.0", "end")
        self.eq.insert("1.0", eq_text(R, p))

        # Refresh Simulink Comparison Table
        c = self.simsc.get()
        cc = R[c]
        for i, x in enumerate(self.loads):
            xl = x / 100.0
            loss = cc["Pfe"] + cc["Pcu"] * xl ** 2
            la, lb, le = self.simlbl[i]
            la.config(text=f"{loss:.3f}")
            lb.config(text=f"{eta_x(xl, cc['Sn'], cc['Pfe'], cc['Pcu'], p['cosphi']) * 100:.3f}")
            try:
                e = (float(self.simv[i].get().replace(",", ".")) - loss) / loss * 100
                le.config(text=f"{e:+.2f}%", foreground=UI["success"] if abs(e) < 3 else UI["danger"])
            except ValueError:
                le.config(text="—", foreground=UI["muted"])

    def save_png(self):
        f = filedialog.asksaveasfilename(defaultextension=".png", filetypes=[("PNG Image", "*.png")])
        if f:
            self.fig.savefig(f, dpi=220, facecolor=UI["bg"])

    def save_csv(self):
        f = filedialog.asksaveasfilename(defaultextension=".csv", filetypes=[("CSV File", "*.csv")])
        if not f:
            return
        with open(f, "w", newline="", encoding="utf-8-sig") as fh:
            w = csv.writer(fh, delimiter=";")
            w.writerow(["Metric", *SC])
            for lab, vals in kpi_rows(self.R):
                w.writerow([lab, *vals])


if __name__ == "__main__":
    if "--test" in sys.argv:
        selftest()
    else:
        import matplotlib

        matplotlib.use("TkAgg")
        root = tk.Tk()
        App(root)
        root.mainloop()