<div align="center">

# ☀️ Transformer Efficiency Analysis for a 1 MW Grid-Connected PV Plant

### Daily & Annual Energy-Loss Evaluation of Three-Phase Step-Up Transformers

**A Python-based analytical model validated with a three-phase Proteus ISIS simulation**

<br>

![Python](https://img.shields.io/badge/Python-3.x-3776AB?style=for-the-badge&logo=python&logoColor=white)
![PVGIS](https://img.shields.io/badge/Solar_Data-PVGIS-F39C12?style=for-the-badge)
![Proteus](https://img.shields.io/badge/Circuit_Simulation-Proteus_ISIS-245A9B?style=for-the-badge)
![Power Systems](https://img.shields.io/badge/Domain-Power_Systems-2E8B57?style=for-the-badge)

</div>

---

## 📌 Project Overview

In grid-connected photovoltaic (PV) power plants, step-up transformers remain energized around the clock—even when the plant produces no active power at night. As a result, **core (no-load) losses continue for 24 hours**, while **copper (load-dependent) losses change with the PV generation profile**.

This project evaluates the daily and annual energy efficiency of three-phase step-up transformers serving a **1 MW AC photovoltaic plant in Muğla, Türkiye**. Hourly solar-generation data from **PVGIS** is used to model the plant's loading profile, estimate transformer losses, and compare three transformer configurations.

The analytical model is implemented in **Python** and its behavior is checked against a three-phase equivalent-circuit model in **Proteus ISIS**.

## 🎯 Objectives

- Calculate hourly transformer loading from the PV plant's AC generation profile.
- Model no-load core losses and load-dependent copper losses.
- Compare daily and annual energy efficiency for three transformer options.
- Determine the loading point at which transformer efficiency is maximized.
- Evaluate sensitivity to the ratio of core loss to copper loss.
- Validate the analytical calculations using a three-phase circuit simulation.
- Examine economic payback metrics as part of the analytical study.

## ⚙️ System Under Study

| Parameter | Specification |
|---|---|
| PV plant AC capacity | 1 MW |
| Location | Muğla, Türkiye |
| Transformer configuration | Three-phase step-up |
| Voltage ratio | 0.4 kV / 34.5 kV |
| Vector group | Dyn11 |
| Frequency | 50 Hz |
| Solar data source | PVGIS |
| Annual PV AC energy used in the study | 1,910.2 MWh |

## 🔍 Transformer Configurations

The study compares the following alternatives:

| Case | Rated power | Transformer type | Purpose of comparison |
|---|---:|---|---|
| **A** | 1,000 kVA | Standard core | Baseline configuration |
| **B** | 1,000 kVA | Low-loss amorphous core | Assess the effect of reduced core losses |
| **D** | 1,250 kVA | Oversized standard core | Assess the effect of transformer oversizing |

> **Note:** The proposal identifies these three cases but does not provide the final numerical loss or efficiency results. Those results should be added here when the simulations are complete.

---

## 🧮 Mathematical Model

The model uses the hourly PV AC output to calculate transformer loading and energy losses.

### 1. Per-unit loading factor

The inverter output is limited by its AC power rating. The transformer loading factor is therefore defined as:

\[
k(t)=\frac{\min\left(P_{\mathrm{PV,AC}}(t),P_{\mathrm{inv,max}}\right)}{S_r}
\]

Where:

- \(P_{\mathrm{PV,AC}}(t)\): PV plant AC output at hour \(t\)
- \(P_{\mathrm{inv,max}}\): Maximum inverter AC output (1,000 kW)
- \(S_r\): Transformer rated apparent power

### 2. Transformer losses

Total transformer losses consist of constant core losses and load-dependent copper losses:

\[
P_{\mathrm{loss}}(t)=P_{\mathrm{core}}+k(t)^2P_{\mathrm{cu}}
\]

Where:

- \(P_{\mathrm{core}}\): No-load core losses
- \(P_{\mathrm{cu}}\): Rated-load copper losses
- \(k(t)\): Per-unit transformer loading

### 3. Instantaneous efficiency

For a power factor of \(\cos\varphi\), instantaneous efficiency is calculated as:

\[
\eta(t)=
\frac{k(t)S_r\cos\varphi}
{k(t)S_r\cos\varphi+P_{\mathrm{core}}+k(t)^2P_{\mathrm{cu}}}
\]

### 4. Maximum-efficiency loading point

Maximum efficiency occurs when the variable copper loss equals the constant core loss:

\[
P_{\mathrm{core}}=k_{\mathrm{opt}}^2P_{\mathrm{cu}}
\]

Thus, the optimum per-unit loading is:

\[
\boxed{k_{\mathrm{opt}}=\sqrt{\frac{P_{\mathrm{core}}}{P_{\mathrm{cu}}}}}
\]

### 5. All-day and annual energy efficiency

Energy efficiency is evaluated over the full assessment period, accounting for energy delivered and energy lost:

\[
\eta_{\mathrm{period}}=
\frac{E_{\mathrm{out}}}
{E_{\mathrm{out}}+
N P_{\mathrm{core}}+
\displaystyle\sum_{t=1}^{N} k(t)^2P_{\mathrm{cu}}\Delta t}
\]

Where:

- \(E_{\mathrm{out}}\): Total energy delivered during the period
- \(N\): Number of hourly intervals (24 for a daily evaluation; 8,760 for an annual evaluation)
- \(\Delta t\): Time interval (1 hour)
- \(P_{\mathrm{core}}\): Constant core loss
- \(P_{\mathrm{cu}}\): Rated-load copper loss

For annual evaluation, the summation covers the full 8,760-hour year. Nighttime hours are included, so core losses continue to contribute even when PV generation is zero.

### 6. Per-phase equivalent-circuit parameters

For Proteus ISIS verification, the transformer parameters are converted to a per-phase basis:

\[
R_c=\frac{V_{\mathrm{ph}}^2}{P_{\mathrm{core}}/3}
\qquad
R_{\mathrm{eq}}=\frac{P_{\mathrm{cu}}/3}{I_{\mathrm{ph}}^2}
\]

These relations are used to represent the core-loss and copper-loss components in the equivalent circuit.

---

## 🖥️ Simulation & Verification

The project uses two complementary methods.

### Python — Analytical simulation

The Python model is designed to:

- Process hourly PV generation data from PVGIS.
- Calculate hourly transformer loading and losses.
- Generate load-duration curves.
- Evaluate sensitivity over:

\[
\frac{P_{\mathrm{core}}}{P_{\mathrm{cu}}}\in[0.05,\;0.40]
\]

- Compare the three transformer configurations.
- Evaluate daily and annual energy efficiency.
- Examine economic payback metrics.

### Proteus ISIS — Three-phase circuit verification

The analytical model is checked using a three-phase Wye–Delta transformer-bank simulation with the **TRAN-2P2S** transformer model.

Five operating points are evaluated:

| Test condition | Loading |
|---|---:|
| No-load | 0% |
| Part load | 25% |
| Half load | 50% |
| High load | 75% |
| Full load | 100% |

Per-phase wattmeter measurements are used to observe:

- \(P_{\mathrm{IN}}\): Input active power
- \(P_{\mathrm{CORE}}\): Core-loss component
- \(P_{\mathrm{CU}}\): Copper-loss component
- \(P_{\mathrm{OUT}}\): Output active power

This provides a circuit-level check of the loss model at selected loading conditions.

---

## 🧰 Tools & Technologies

| Tool / Data source | Role |
|---|---|
| **Python** | Analytical calculations and simulation |
| **PVGIS** | Hourly solar-generation data |
| **Proteus ISIS** | Three-phase equivalent-circuit simulation |
| **Power-system analysis** | Transformer loading, losses, and efficiency evaluation |

## 📊 Key Study Parameters

- **Annual PV AC energy:** 1,910.2 MWh
- **Daily evaluation window:** 24 hours
- **Annual evaluation window:** 8,760 hours
- **Inverter AC output limit:** 1,000 kW
- **Transformer alternatives:** 1,000 kVA standard, 1,000 kVA amorphous-core, and 1,250 kVA standard
- **Sensitivity range:** \(P_{\mathrm{core}}/P_{\mathrm{cu}} = 0.05\) to \(0.40\)

## 👥 Project Team

| Team member |
|---|
| Esmanur Yiğit |
| Enes Okcu |
| Yağmur Taş |
| Ulaş Cevher |

**Course:** EEE 3003 — Electromechanical Energy Conversion  
**Lecturer:** Rıdvan Keskin  
**Institution:** Muğla Sıtkı Koçman University  
**Project proposal date:** 9 December 2026

---

## 🚧 Project Status

This repository describes the project proposal and its mathematical and simulation methodology. The final comparative results, plots, and validation measurements can be added as the implementation is completed.

Suggested additions for a complete project repository:

- [ ] Python source code and dependency list
- [ ] PVGIS input data or instructions for obtaining it
- [ ] Proteus ISIS schematic
- [ ] Hourly loss and efficiency plots
- [ ] Daily and annual comparison of Cases A, B, and D
- [ ] Proteus measurement results
- [ ] Economic payback comparison

---

<div align="center">

**EEE 3003 · Electromechanical Energy Conversion**

*Transformer energy-efficiency analysis for grid-connected photovoltaic generation.*

</div>
