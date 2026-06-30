"""
==========================================================================
 TUGAS PENGENDALIAN PROSES
 Sistem 1 : Kontrol Rasio (blending air + larutan bahan kimia)
 Sistem 2 : Kontrol Bertingkat / Cascade (heat exchanger - loop suhu & flow)
 Penulis  : (kelompok)
 Library  : python-control, numpy, scipy, matplotlib
==========================================================================
Output:
  - Seluruh metrik performansi dan margin kestabilan dicetak ke konsol
  - Seluruh grafik disimpan ke folder ./figs
"""
import numpy as np
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import control as ct

plt.rcParams.update({
    "font.size": 11, "axes.grid": True, "grid.alpha": 0.35,
    "figure.dpi": 130, "savefig.dpi": 130, "lines.linewidth": 1.9,
    "axes.titlesize": 12, "axes.titleweight": "bold",
})
FIG = "figs"
C1, C2, C3, C4 = "#1f4e79", "#c0392b", "#2e7d32", "#8e44ad"

def metrik_step(t, y, y0=0.0, yf=None, tol=0.02):
    """Hitung metrik performansi respons step: tr, ts, Mp, ess."""
    y = np.asarray(y); t = np.asarray(t)
    if yf is None:
        yf = y[-1]
    span = yf - y0
    # rise time 10%-90%
    try:
        t10 = t[np.where(y >= y0 + 0.10*span)[0][0]]
        t90 = t[np.where(y >= y0 + 0.90*span)[0][0]]
        tr = t90 - t10
    except IndexError:
        tr = np.nan
    # overshoot
    ypk = np.max(y)
    Mp = max(0.0, (ypk - yf)/abs(span))*100 if span != 0 else 0.0
    tpk = t[np.argmax(y)]
    # settling time (band +-tol)
    band = tol*abs(span)
    idx_out = np.where(np.abs(y - yf) > band)[0]
    ts = t[idx_out[-1]] if len(idx_out) else 0.0
    ess = yf - (y0 + span)   # relatif terhadap target span
    return dict(tr=tr, ts=ts, Mp=Mp, tpk=tpk, yf=yf, ypk=ypk)

def print_metrik(nama, m, target=1.0):
    print(f"  [{nama}]  tr(10-90%)={m['tr']:.3f}s  ts(2%)={m['ts']:.3f}s  "
          f"Mp={m['Mp']:.2f}%  y_final={m['yf']:.4f}  ess={target-m['yf']:+.4f}")

def margins(L, nama):
    gm, pm, wcg, wcp = ct.margin(L)
    gm_db = 20*np.log10(gm) if gm not in (0, np.inf) else np.inf
    print(f"  [{nama}] GM={gm_db:.2f} dB (@ {wcg:.3f} rad/s)   "
          f"PM={pm:.2f} deg (@ {wcp:.3f} rad/s)")
    return gm, pm, wcg, wcp

# ========================================================================
#  SISTEM 1 : KONTROL RASIO
#  Kasus: blending air (water) dengan larutan bahan kimia untuk
#  menghasilkan larutan kerja berkonsentrasi tetap.
#  Air         = wild stream (terukur, tak terkendali, laju berubah).
#  Bahan kimia = manipulated stream, didosis agar (kimia/air) = R konstan.
#  Loop dosing bahan kimia dimodelkan FOPDT (loop aliran cepat).
# ========================================================================
print("="*74)
print(" SISTEM 1 : KONTROL RASIO  (blending air + larutan bahan kimia)")
print("="*74)

Kp1, tau1, theta1 = 1.0, 2.0, 0.5      # proses loop dosing bahan kimia
# Padé orde-1 untuk dead time
num_d, den_d = ct.pade(theta1, 1)
Gdead1 = ct.tf(num_d, den_d)
Gp1 = ct.tf([Kp1], [tau1, 1]) * Gdead1
print(f"Proses loop dosing bahan kimia (FOPDT): K={Kp1}, tau={tau1}s, theta={theta1}s")

# Kontroler PI loop dosing -> tuning IMC (lambda = theta)
lam1 = 0.5
Kc1 = tau1/(Kp1*(lam1+theta1))
Ti1 = tau1
Gc1 = ct.tf([Kc1*Ti1, Kc1], [Ti1, 0])
print(f"Kontroler PI dosing (IMC, lambda={lam1}): Kc={Kc1:.3f}, Ti={Ti1:.3f}s")

L1 = ct.series(Gc1, Gp1)               # open loop
T1 = ct.feedback(L1, 1)                # closed loop setpoint
print("\n-- Kestabilan loop dosing bahan kimia --")
poles1 = ct.poles(T1)
print("  Pole closed-loop:", np.round(poles1, 3))
print("  Stabil semua pole Re<0 :", bool(np.all(np.real(poles1) < 0)))
gm1, pm1, wcg1, wcp1 = margins(L1, "Open-loop dosing")

print("\n-- Performansi loop dosing (respons step setpoint) --")
t1 = np.linspace(0, 12, 2400)
_, y1 = ct.step_response(T1, t1)
m1 = metrik_step(t1, y1, 0.0, 1.0)
print_metrik("Step SP dosing", m1, target=1.0)

# --- Simulasi RASIO end-to-end: laju air berubah, bahan kimia mengikuti,
#     rasio (kimia/air) dijaga konstan. Satuan laju: m^3/jam.
R = 0.10                                 # rasio target = bahan kimia : air = 1:10
tA = np.linspace(0, 40, 4000)
F_air = np.ones_like(tA)*50.0            # laju air awal 50 m^3/jam
F_air[tA >= 10] = 60.0                   # naik ke 60 pada t=10 (gangguan beban)
F_air[tA >= 25] = 40.0                   # turun ke 40 pada t=25
F_kim_sp = R*F_air                       # output ratio station = setpoint bahan kimia
# respons aktual dosing bahan kimia thd setpoint yg berubah (sistem linier T1)
resp_fb = ct.forced_response(T1, tA, F_kim_sp); F_kim = resp_fb.outputs
ratio_actual = F_kim/F_air

# ========================================================================
#  SISTEM 2 : KONTROL CASCADE  (heat exchanger)
#  Inner loop  : aliran steam (cepat)   G2 = 1/(s+1)
#  Outer loop  : suhu keluaran (lambat) G1 = 2/(10s+1) e^{-1s}
#  Gangguan d  : fluktuasi tekanan header steam -> masuk di keluaran G2
# ========================================================================
print("\n"+"="*74)
print(" SISTEM 2 : KONTROL CASCADE  (heat exchanger: loop suhu & flow)")
print("="*74)

# --- Proses
G2 = ct.tf([1.0], [1.0, 1.0])                      # inner: steam flow
K1o, tau1o, theta1o = 2.0, 10.0, 1.0
nd2, dd2 = ct.pade(theta1o, 1)
G1 = ct.tf([K1o], [tau1o, 1.0]) * ct.tf(nd2, dd2)  # outer: suhu
print(f"Inner (flow) : G2 = 1/(s+1)")
print(f"Outer (suhu) : G1 = {K1o}/({tau1o}s+1) e^-{theta1o}s")

# --- Kontroler SLAVE (inner) PI : cancel pole inner, loop cepat
Ti2c = 1.0
Kc2c = 5.0
Gc2 = ct.tf([Kc2c*Ti2c, Kc2c], [Ti2c, 0])
L_in = ct.series(Gc2, G2)
T_in = ct.feedback(L_in, 1)            # inner closed loop
print(f"\nSlave PI  : Kc={Kc2c}, Ti={Ti2c}s")
print("-- Kestabilan inner loop --")
pin = ct.poles(T_in)
print("  Pole inner:", np.round(pin, 3), " stabil:", bool(np.all(np.real(pin) < 0)))
gm_in, pm_in, wcg_in, wcp_in = margins(L_in, "Open-loop inner")
t_in = np.linspace(0, 4, 1600)
_, y_in = ct.step_response(T_in, t_in)
m_in = metrik_step(t_in, y_in, 0.0, ct.dcgain(T_in))
print_metrik("Step SP inner", m_in, target=float(ct.dcgain(T_in)))

# --- Kontroler MASTER (outer) PI : proses efektif = G1 * T_in
P_eff = ct.series(G1, T_in)            # dilihat master
# tuning IMC pada aproksimasi FOPDT: K=2, tau=10, theta~1.2
Kc1m = 10.0/(2.0*(1.2+1.2))
Ti1m = 10.0
Gc1m = ct.tf([Kc1m*Ti1m, Kc1m], [Ti1m, 0])
L_out = ct.series(Gc1m, P_eff)
T_out = ct.feedback(L_out, 1)
print(f"\nMaster PI : Kc={Kc1m:.3f}, Ti={Ti1m}s")
print("-- Kestabilan outer loop (cascade penuh) --")
pout = ct.poles(T_out)
print("  Stabil:", bool(np.all(np.real(pout) < 0)))
gm_out, pm_out, wcg_out, wcp_out = margins(L_out, "Open-loop outer cascade")

t_o = np.linspace(0, 80, 4000)
_, y_o = ct.step_response(T_out, t_o)
m_o = metrik_step(t_o, y_o, 0.0, float(ct.dcgain(T_out)))
print("\n-- Performansi cascade (step setpoint suhu) --")
print_metrik("Step SP suhu (cascade)", m_o, target=float(ct.dcgain(T_out)))

# ========================================================================
#  PERBANDINGAN : CASCADE vs SINGLE LOOP (terhadap gangguan inner)
# ========================================================================
print("\n"+"="*74)
print(" PERBANDINGAN CASCADE vs SINGLE LOOP (rejeksi gangguan steam)")
print("="*74)

# --- SINGLE LOOP : satu PI suhu mengendalikan G1*G2 langsung
P_single = ct.series(G1, G2)
# IMC FOPDT: K=2, tau=10, theta~2 (pole inner + dead time)
Kc_s = 10.0/(2.0*(2.0+2.0))
Ti_s = 10.0
Gc_s = ct.tf([Kc_s*Ti_s, Kc_s], [Ti_s, 0])
L_s = ct.series(Gc_s, P_single)
T_s = ct.feedback(L_s, 1)
print(f"Single-loop PI : Kc={Kc_s:.3f}, Ti={Ti_s}s")
ps = ct.poles(T_s)
print("  Stabil:", bool(np.all(np.real(ps) < 0)))
gm_s, pm_s, wcg_s, wcp_s = margins(L_s, "Open-loop single")

# --- Fungsi transfer GANGGUAN d -> output y (d masuk di keluaran G2)
# CASCADE: inner loop ikut menahan d.
#   y = G1 * (d + G2*Gc2*(Gc1*(r - y) - y_in_meas...)) -> turunkan via blok
#   Gangguan->y cascade : Gd_cas = G1 / (1 + Gc2 G2 + G1 G2 Gc2 Gc1)
num_cas = G1
den_cas = 1 + ct.series(Gc2, G2) + ct.series(G1, G2, Gc2, Gc1m)
Gd_cas = ct.minreal(ct.series(num_cas, ct.feedback(1, den_cas-1)) , verbose=False)
# Lebih aman: bentuk eksplisit Gd = G1/(1+Gc2 G2 + Gc1 Gc2 G2 G1)
Gd_cas = ct.minreal(G1 / (1 + ct.series(Gc2,G2) + ct.series(Gc1m,Gc2,G2,G1)), verbose=False)
# SINGLE: d->y : Gd_s = G1/(1 + Gc_s G2 G1)
Gd_s = ct.minreal(G1 / (1 + ct.series(Gc_s, G2, G1)), verbose=False)

td = np.linspace(0, 80, 5000)
_, yd_cas = ct.step_response(Gd_cas, td)   # respons thd step gangguan unit
_, yd_s   = ct.step_response(Gd_s, td)

# metrik rejeksi gangguan: puncak deviasi & waktu pulih (kembali ke <2% puncak single)
peak_cas = np.max(np.abs(yd_cas)); peak_s = np.max(np.abs(yd_s))
def recovery(t,y,tol_abs):
    idx = np.where(np.abs(y) > tol_abs)[0]
    return t[idx[-1]] if len(idx) else 0.0
band = 0.02*peak_s
rec_cas = recovery(td, yd_cas, band); rec_s = recovery(td, yd_s, band)
# IAE
IAE_cas = np.trapezoid(np.abs(yd_cas), td); IAE_s = np.trapezoid(np.abs(yd_s), td)
print(f"\nRejeksi gangguan steam (step unit pada aliran steam):")
print(f"  Puncak deviasi suhu : single={peak_s:.3f}  cascade={peak_cas:.3f}  "
      f"(reduksi {100*(1-peak_cas/peak_s):.1f}%)")
print(f"  Waktu pulih (2%)    : single={rec_s:.2f}s  cascade={rec_cas:.2f}s")
print(f"  IAE                 : single={IAE_s:.3f}  cascade={IAE_cas:.3f}  "
      f"(reduksi {100*(1-IAE_cas/IAE_s):.1f}%)")

# ========================================================================
#  GRAFIK
# ========================================================================
# ---- S1: respons step loop dosing bahan kimia
plt.figure(figsize=(6.4,4.0))
plt.plot(t1, y1, color=C1)
plt.axhline(1.0, ls="--", c="grey"); plt.axhline(1.02, ls=":", c="grey"); plt.axhline(0.98, ls=":", c="grey")
plt.title("Sistem 1 - Respons Step Loop Dosing Bahan Kimia")
plt.xlabel("waktu (s)"); plt.ylabel("aliran bahan kimia (ternormalisasi)")
plt.tight_layout(); plt.savefig(f"{FIG}/s1_step.png"); plt.close()

# ---- S1: root locus
plt.figure(figsize=(5.6,4.6))
ct.root_locus(L1, plot=True, grid=False)
plt.title("Sistem 1 - Root Locus Loop Dosing Bahan Kimia")
plt.xlabel("Re"); plt.ylabel("Im"); plt.tight_layout(); plt.savefig(f"{FIG}/s1_rlocus.png"); plt.close()

# ---- S1: bode
plt.figure(figsize=(6.2,5.0))
ct.bode_plot(L1, dB=True, margins=True)
plt.tight_layout(); plt.savefig(f"{FIG}/s1_bode.png"); plt.close()

# ---- S1: tracking rasio
fig, ax = plt.subplots(2,1, figsize=(6.6,5.4), sharex=True)
ax[0].plot(tA, F_air, color=C2, label="Air (wild stream)")
ax[0].plot(tA, F_kim_sp, ls="--", color=C3, label="Setpoint bahan kimia = R·F_air")
ax[0].plot(tA, F_kim, color=C1, label="Bahan kimia (aktual)")
ax[0].set_ylabel("laju alir (m³/jam)"); ax[0].legend(loc="center right", fontsize=8.5)
ax[0].set_title("Sistem 1 - Kinerja Kontrol Rasio Air + Bahan Kimia (R = 0.1)")
ax[1].plot(tA, ratio_actual, color=C4, label="rasio aktual (kimia/air)")
ax[1].axhline(R, ls="--", c="grey", label="rasio target = 0.1")
ax[1].set_ylim(0.07,0.13); ax[1].set_ylabel("kimia / air"); ax[1].set_xlabel("waktu (s)")
ax[1].legend(loc="upper right", fontsize=9)
plt.tight_layout(); plt.savefig(f"{FIG}/s1_ratio.png"); plt.close()

# ---- S2: inner step
plt.figure(figsize=(6.4,3.8))
plt.plot(t_in, y_in, color=C3)
plt.axhline(float(ct.dcgain(T_in)), ls="--", c="grey")
plt.title("Sistem 2 - Respons Step Inner Loop (aliran steam)")
plt.xlabel("waktu (s)"); plt.ylabel("aliran steam (ternorm.)")
plt.tight_layout(); plt.savefig(f"{FIG}/s2_inner_step.png"); plt.close()

# ---- S2: cascade outer step
plt.figure(figsize=(6.4,3.8))
plt.plot(t_o, y_o, color=C1)
plt.axhline(float(ct.dcgain(T_out)), ls="--", c="grey")
plt.title("Sistem 2 - Respons Step Setpoint Suhu (Cascade)")
plt.xlabel("waktu (s)"); plt.ylabel("suhu keluaran (ternorm.)")
plt.tight_layout(); plt.savefig(f"{FIG}/s2_outer_step.png"); plt.close()

# ---- S2: root locus inner & outer
fig, ax = plt.subplots(1,2, figsize=(9.6,4.2))
plt.sca(ax[0]); ct.root_locus(L_in, plot=True, grid=False); ax[0].set_title("Inner loop")
plt.sca(ax[1]); ct.root_locus(L_out, plot=True, grid=False); ax[1].set_title("Outer loop (cascade)")
for a in ax: a.set_xlabel("Re"); a.set_ylabel("Im")
plt.suptitle("Sistem 2 - Root Locus", fontweight="bold")
plt.tight_layout(); plt.savefig(f"{FIG}/s2_rlocus.png"); plt.close()

# ---- S2: bode outer
plt.figure(figsize=(6.2,5.0))
ct.bode_plot(L_out, dB=True, margins=True)
plt.tight_layout(); plt.savefig(f"{FIG}/s2_bode.png"); plt.close()

# ---- S2: perbandingan rejeksi gangguan
plt.figure(figsize=(6.8,4.2))
plt.plot(td, yd_s, color=C2, label=f"Single loop (puncak {peak_s:.2f})")
plt.plot(td, yd_cas, color=C1, label=f"Cascade (puncak {peak_cas:.2f})")
plt.axhline(0, ls="--", c="grey")
plt.title("Sistem 2 - Rejeksi Gangguan Aliran Steam: Cascade vs Single Loop")
plt.xlabel("waktu (s)"); plt.ylabel("deviasi suhu keluaran")
plt.legend(loc="upper right"); plt.tight_layout()
plt.savefig(f"{FIG}/s2_compare.png"); plt.close()

# simpan ringkasan angka untuk dokumen
import json
ringkas = dict(
  s1=dict(Kc=Kc1,Ti=Ti1,GM_dB=20*np.log10(gm1),PM=pm1,tr=m1['tr'],ts=m1['ts'],Mp=m1['Mp'],yf=m1['yf']),
  s2_inner=dict(Kc=Kc2c,Ti=Ti2c,GM_dB=20*np.log10(gm_in),PM=pm_in,tr=m_in['tr'],ts=m_in['ts'],Mp=m_in['Mp']),
  s2_outer=dict(Kc=Kc1m,Ti=Ti1m,GM_dB=20*np.log10(gm_out),PM=pm_out,tr=m_o['tr'],ts=m_o['ts'],Mp=m_o['Mp'],yf=m_o['yf']),
  s2_single=dict(Kc=Kc_s,Ti=Ti_s,GM_dB=20*np.log10(gm_s),PM=pm_s),
  reject=dict(peak_single=peak_s,peak_cas=peak_cas,red_peak=100*(1-peak_cas/peak_s),
              IAE_single=IAE_s,IAE_cas=IAE_cas,red_IAE=100*(1-IAE_cas/IAE_s),
              rec_single=rec_s,rec_cas=rec_cas),
)
with open("ringkas.json","w") as f: json.dump(ringkas,f,indent=2,default=float)
print("\n>>> Semua grafik & ringkasan tersimpan.")
