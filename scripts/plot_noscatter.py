#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Generate 300-DPI 4-panel figure from live NoScatter v1.0.0 JSON."""
import json
import sys
import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np


def reject_nonfinite(val):
    raise ValueError(f"Nonfinite JSON constant: {val}")


def main() -> int:
    in_path = sys.argv[1] if len(sys.argv) > 1 else "data/noscatter_v1.0.0_live.json"
    out_path = sys.argv[2] if len(sys.argv) > 2 else "docs/figures/fig1_noscatter_live.png"
    with open(in_path, "r") as fp:
        doc = json.load(fp, parse_constant=reject_nonfinite)
    bands = [b for b in doc["bands"] if b.get("ok")]
    if not bands:
        raise RuntimeError("No valid bands in JSON")

    labels = [f"{b['f_khz']/1000:.1f} MHz\n({'TDD' if b['tdd'] else 'FDD'} {b['nprb']}p)" for b in bands]
    x = np.arange(len(bands))

    plt.rcParams.update({
        "font.size": 9,
        "axes.titlesize": 10,
        "axes.titleweight": "bold",
        "axes.grid": True,
        "grid.alpha": 0.25,
    })
    fig, axes = plt.subplots(2, 2, figsize=(12.2, 8.2), dpi=300)
    fig.suptitle(
        "NoScatter v1.0.0 — Bare ESP32-S3 10.24 s Wideband Dual-Port Sounding & Sub-Rayleigh RELAX Tomography",
        fontsize=11.5, fontweight="bold", y=0.98
    )

    # Panel A: Gain+Phase Complex-Ratio vs Phase-Only Ablation (K_dd)
    ax = axes[0, 0]
    w = 0.34
    k_r = [b["dd"]["k_ratio_db"] for b in bands]
    k_p = [b["dd"]["k_phase_db"] for b in bands]
    b1 = ax.bar(x - w / 2, k_r, width=w, color="#1f6f8b", label="Complex ratio (gain + phase)")
    b2 = ax.bar(x + w / 2, k_p, width=w, color="#d97706", label="Phase-only (uncorrected gain)")
    ax.set_xticks(x)
    ax.set_xticklabels(labels)
    ax.set_ylabel("Delay-Doppler Rician K_dd (dB)")
    ax.set_title("A. Paired Gain+Phase vs Phase-Only Ablation")
    ax.legend(frameon=True, fontsize=8, loc="upper right")
    for rect in list(b1) + list(b2):
        h = rect.get_height()
        ax.text(rect.get_x() + rect.get_width() / 2, h + 0.5, f"{h:.1f}", ha="center", va="bottom", fontsize=7)
    ax.set_ylim(min(0, min(k_r + k_p) - 3), max(k_r + k_p) + 6)

    # Panel B: Conventional IFFT vs Sub-Rayleigh RELAX Taps
    ax = axes[0, 1]
    colors = ["#1f6f8b", "#0d9488", "#b45309", "#7c3aed"]
    for i, b in enumerate(bands):
        it = b["sr"]["ifft_taps"]
        rt = b["sr"]["relax_taps"]
        y_base = i * 2.0
        for t in it:
            ax.plot([t["ns"], t["ns"]], [y_base + 0.25, y_base + 0.25 + max(0.05, 0.7 * (1.0 + t["db"] / 26.0))],
                    color="#94a3b8", lw=2.2, alpha=0.85, label="IFFT PDP peak" if (i == 0 and t is it[0]) else None)
        for t in rt:
            ax.plot([t["ns"], t["ns"]], [y_base - 0.1, y_base - 0.1 + max(0.08, 0.85 * (1.0 + t["db"] / 26.0))],
                    color=colors[i % len(colors)], lw=2.0, marker="o", ms=3.8,
                    label="RELAX ML tap" if (i == 0 and t is rt[0]) else None)
    ax.set_yticks([i * 2.0 + 0.35 for i in range(len(bands))])
    ax.set_yticklabels([f"{b['f_khz']/1000:.1f} MHz\n(MDL={b['sr']['p_mdl']}, R={len(b['sr']['relax_taps'])})" for b in bands])
    ax.set_xlabel("Excess delay relative to strongest path (ns)")
    ax.set_title("B. 2048-pt IFFT vs Exact-Freq RELAX Multipath Taps")
    ax.legend(frameon=True, fontsize=8, loc="upper right")

    # Panel C: Multi-lag temporal coherence rho(tau) up to 8.0 s
    ax = axes[1, 0]
    lags = [1.0, 2.0, 5.0, 8.0]
    for i, b in enumerate(bands):
        rhos = [b["dd"]["rho_1s"], b["dd"]["rho_2s"], b["dd"]["rho_5s"], b["dd"]["rho_8s"]]
        pts = [(l, r) for l, r in zip(lags, rhos) if r is not None]
        if pts:
            ax.plot([p[0] for p in pts], [p[1] for p in pts], marker="o", lw=1.8,
                    color=colors[i % len(colors)], label=f"{b['f_khz']/1000:.1f} MHz")
    ax.set_xlabel("Temporal lag τ (s)")
    ax.set_ylabel("Support-checked complex coherence |ρ(τ)|")
    ax.set_ylim(0.85, 1.02)
    ax.set_xticks(lags)
    ax.set_title("C. 10.24 s Multi-Lag Channel Coherence ρ(τ)")
    ax.legend(frameon=True, fontsize=8, loc="lower left")

    # Panel D: Online 100 Hz DSP budget & Sub-ps alignment residual
    ax = axes[1, 1]
    dsp_avg = [b["dsp_ms_avg"] for b in bands]
    dsp_max = [b["dsp_ms_max"] for b in bands]
    al_rms = [b["align_rms_ns"] * 1000.0 for b in bands]  # ps
    ax.bar(x - 0.18, dsp_avg, width=0.32, color="#2563eb", label="DSP avg (ms)")
    ax.bar(x + 0.18, dsp_max, width=0.32, color="#60a5fa", label="DSP max (ms)")
    ax.axhline(10.0, color="#dc2626", ls="--", lw=1.2, label="100 Hz budget (10 ms)")
    ax.set_xticks(x)
    ax.set_xticklabels([f"{b['f_khz']/1000:.1f} MHz\n({b['valid_pct']:.1f}% ok)" for b in bands])
    ax.set_ylabel("Online per-frame DSP time (ms)")
    ax.set_title("D. 100 Hz Real-Time Budget & Alignment (ps)")
    ax2 = ax.twinx()
    ax2.plot(x, al_rms, color="#0f172a", marker="D", ls=":", lw=1.5, label="align_rms (ps)")
    ax2.set_ylabel("Post-align residual (ps)")
    ax.set_ylim(0, 16.5)
    ax2.set_ylim(0, 3.2)
    h1, l1 = ax.get_legend_handles_labels()
    h2, l2 = ax2.get_legend_handles_labels()
    ax.legend(h1 + h2, l1 + l2, frameon=True, fontsize=7.5, loc="upper right", ncol=2)

    fig.tight_layout(rect=[0, 0.02, 1, 0.94])
    fig.text(
        0.5, 0.005,
        "Receive-only (no_tx.cmake PASS). Bare ESP32-S3-PICO-1 PCB antenna, zero external SDR, zero PII. Live data: " + in_path,
        ha="center", fontsize=7.5, color="#475569"
    )
    fig.savefig(out_path, dpi=300)
    print(f"WROTE {out_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
