#!/usr/bin/env python3
# SPDX-License-Identifier: AGPL-3.0-or-later
"""Independent NumPy forward-channel cross-validation for NoScatter v1.0.0.

Shares ZERO C DSP code with src/. Validates every JSON output under strict
RFC-8259 parsing (rejecting NaN / Infinity).
"""
import json
import math
import os
import struct
import subprocess
import sys
import tempfile
import numpy as np


def reject_nonfinite(val):
    raise ValueError(f"Nonfinite JSON constant: {val}")


def crs_freqs_hz(nprb: int, shift: int) -> np.ndarray:
    half = 6 * nprb
    k = 6 * np.arange(2 * nprb) + shift
    sc = np.where(k < half, k - half, 1 + k - half)
    return sc.astype(np.float64) * 15000.0


def run_bin(exe: str, nprb: int, pci: int, ports: int, f_khz: int, h_arr: np.ndarray, mode: int = 0) -> dict:
    # h_arr shape: (ports, n_frames, 2*nprb) complex
    _, n_frames, n_crs = h_arr.shape
    with tempfile.NamedTemporaryFile(suffix=".bin", delete=False) as tf:
        path = tf.name
        tf.write(struct.pack("<6i", nprb, pci, ports, n_frames, f_khz, mode))
        for p in range(ports):
            for k in range(n_frames):
                tf.write(h_arr[p, k].real.astype(np.float32).tobytes())
                tf.write(h_arr[p, k].imag.astype(np.float32).tobytes())
    try:
        out = subprocess.check_output([exe, path], text=True, stderr=subprocess.STDOUT)
    finally:
        os.unlink(path)
    return json.loads(out.strip(), parse_constant=reject_nonfinite)


def add_awgn(h: np.ndarray, snr_db: float, rng: np.random.Generator) -> np.ndarray:
    sig_p = np.mean(np.abs(h) ** 2)
    sigma = math.sqrt(sig_p / (10.0 ** (snr_db / 10.0)) / 2.0)
    return h + sigma * (rng.standard_normal(h.shape) + 1j * rng.standard_normal(h.shape))


def test_sr_twin(exe: str) -> None:
    rng = np.random.default_rng(101)
    nprb, pci, nf = 100, 156, 128
    sh0 = pci % 6
    fm = crs_freqs_hz(nprb, sh0)
    taps = [(0.0, 1.0 + 0j), (24.0, 10 ** (-4.5 / 20.0) * np.exp(1j * 0.9)), (165.0, 10 ** (-11.0 / 20.0) * np.exp(-1j * 1.4))]
    h_base = np.zeros(2 * nprb, dtype=np.complex128)
    for t_ns, amp in taps:
        h_base += amp * np.exp(-1j * 2.0 * np.pi * fm * (t_ns * 1e-9))
    h = np.zeros((1, nf, 2 * nprb), dtype=np.complex128)
    for k in range(nf):
        lo = np.exp(1j * rng.uniform(-np.pi, np.pi))
        jit_s = rng.uniform(-15.0, 15.0) * 1e-9
        h[0, k] = lo * h_base * np.exp(-1j * 2.0 * np.pi * fm * jit_s)
    h = add_awgn(h, 15.0, rng)
    r = run_bin(exe, nprb, pci, 1, 2120000, h)
    assert r["ok"], r
    rt = r["sr"]["relax_taps"]
    assert len(rt) == 3, f"expected 3 relax taps, got {rt}"
    exp_taus = [0.0, 24.0, 165.0]
    got_taus = [x["ns"] for x in rt]
    max_err = max(abs(a - b) for a, b in zip(got_taus, exp_taus))
    assert max_err < 1.5, f"tap err {max_err:.2f} ns: {got_taus}"
    assert abs(r["sr"]["min_sep_ns"] - 24.0) < 1.5, r["sr"]
    assert r["sr"]["resid_db"] < -25.0, r["sr"]
    assert r["sr"]["p_mdl"] >= 3, r["sr"]
    assert len(r["sr"]["ifft_taps"]) <= 2, f"expected IFFT to merge 0/24ns: {r['sr']['ifft_taps']}"
    print(f"TEST 1 PASS (sr_twin): relax={got_taus} min_sep={r['sr']['min_sep_ns']:.2f}ns resid={r['sr']['resid_db']:.2f}dB p_mdl={r['sr']['p_mdl']} ifft_n={len(r['sr']['ifft_taps'])}")


def test_ablation(exe: str) -> None:
    rng = np.random.default_rng(202)
    nprb, pci, nf = 100, 156, 1024
    sh0 = pci % 6
    fm = crs_freqs_hz(nprb, sh0)
    h_base = np.exp(-1j * 2.0 * np.pi * fm * 0.0) + 10 ** (-6.0 / 20.0) * np.exp(-1j * 2.0 * np.pi * fm * 90e-9)
    h = np.zeros((1, nf, 2 * nprb), dtype=np.complex128)
    for k in range(nf):
        t = k * 0.010
        gain = 1.0 + 0.08 * (k / (nf - 1)) + 0.12 * math.sin(2.0 * math.pi * 1.2 * t)
        lo = np.exp(1j * rng.uniform(-np.pi, np.pi))
        jit_s = rng.uniform(-25.0, 25.0) * 1e-9
        h[0, k] = gain * lo * h_base * np.exp(-1j * 2.0 * np.pi * fm * jit_s)
    h = add_awgn(h, 22.0, rng)
    r = run_bin(exe, nprb, pci, 1, 2120000, h)
    assert r["ok"], r
    dd = r["dd"]
    assert r["align_rms_ns"] < 0.05, r["align_rms_ns"]
    assert not dd["dyn_ratio_det"], dd
    assert dd["k_ratio_db"] > 25.0, dd
    assert dd["rho_5s"] > 0.98, dd
    assert dd["dyn_phase_det"], dd
    assert dd["k_ratio_db"] > dd["k_phase_db"] + 3.0, dd
    print(f"TEST 2 PASS (ablation): align_rms={r['align_rms_ns']:.4f}ns K_ratio={dd['k_ratio_db']:.2f}dB K_phase={dd['k_phase_db']:.2f}dB rho_5s={dd['rho_5s']:.4f} dyn_r={dd['dyn_ratio_det']} dyn_p={dd['dyn_phase_det']}@{dd['dyn_phase_hz']:.2f}Hz")


def test_xport_mover(exe: str) -> None:
    rng = np.random.default_rng(303)
    nprb, pci, nf = 100, 156, 1024
    sh0 = pci % 6
    sh1 = (3 + (pci % 6)) % 6
    f0 = crs_freqs_hz(nprb, sh0)
    f1 = crs_freqs_hz(nprb, sh1)
    tau_m = 260.4167e-9
    nu = 7.37
    amp_m = 10 ** (-22.0 / 20.0)
    p1_ratio = 10 ** (-3.0 / 20.0) * np.exp(1j * math.radians(65.0))
    h = np.zeros((2, nf, 2 * nprb), dtype=np.complex128)
    for k in range(nf):
        t = k * 0.010
        lo = np.exp(1j * rng.uniform(-np.pi, np.pi))
        jit_s = rng.uniform(-15.0, 15.0) * 1e-9
        mv0 = amp_m * np.exp(1j * 2.0 * np.pi * nu * t) * np.exp(-1j * 2.0 * np.pi * f0 * tau_m)
        mv1 = p1_ratio * amp_m * np.exp(1j * 2.0 * np.pi * nu * t) * np.exp(-1j * 2.0 * np.pi * f1 * tau_m)
        h[0, k] = lo * (1.0 + mv0) * np.exp(-1j * 2.0 * np.pi * f0 * jit_s)
        h[1, k] = lo * (1.0 + mv1) * np.exp(-1j * 2.0 * np.pi * f1 * jit_s)
    h[0] = add_awgn(h[0], 20.0, rng)
    h[1] = add_awgn(h[1], 20.0, rng)
    r = run_bin(exe, nprb, pci, 2, 2120000, h)
    assert r["ok"], r
    dd = r["dd"]
    assert dd["xport_det"], dd
    assert abs(dd["xport_hz"] - nu) <= 0.12, dd
    assert abs(dd["xport_amp_db"] - (-3.0)) <= 1.5, dd
    perr = abs((dd["xport_phase_deg"] - 65.0 + 180.0) % 360.0 - 180.0)
    assert perr <= 12.0, dd
    print(f"TEST 3 PASS (xport_mover): hz={dd['xport_hz']:.3f} (exp 7.37) ns={dd['xport_ns']:.1f} xsnr={dd['xport_snr_db']:.1f}dB amp={dd['xport_amp_db']:.2f}dB ph={dd['xport_phase_deg']:.1f}deg")


def test_stft_chirp(exe: str) -> None:
    rng = np.random.default_rng(404)
    nprb, pci, nf = 100, 156, 1024
    sh0 = pci % 6
    fm = crs_freqs_hz(nprb, sh0)
    tau_m = 173.611e-9
    amp_m = 10 ** (-18.0 / 20.0)
    h = np.zeros((1, nf, 2 * nprb), dtype=np.complex128)
    for k in range(nf):
        t = k * 0.010
        lo = np.exp(1j * rng.uniform(-np.pi, np.pi))
        jit_s = rng.uniform(-10.0, 10.0) * 1e-9
        mv = 0.0
        if 3.2 <= t <= 7.0:
            u = t - 3.2
            slope = (14.0 - 4.0) / (7.0 - 3.2)
            ph = 2.0 * np.pi * (4.0 * u + 0.5 * slope * u * u)
            mv = amp_m * np.exp(1j * ph) * np.exp(-1j * 2.0 * np.pi * fm * tau_m)
        h[0, k] = lo * (1.0 + mv) * np.exp(-1j * 2.0 * np.pi * fm * jit_s)
    h = add_awgn(h, 20.0, rng)
    r = run_bin(exe, nprb, pci, 1, 2120000, h)
    assert r["ok"], r
    tr = r["tracks"]
    assert len(tr) >= 1, f"no track: {r['slices']}"
    best = max(tr, key=lambda x: x["snr"])
    assert 2.2 <= best["t0"] <= 4.2, best
    assert 6.0 <= best["t1"] <= 8.0, best
    assert best["slope"] > 1.5, best
    print(f"TEST 4 PASS (stft_chirp): tracks={len(tr)} t=[{best['t0']:.2f},{best['t1']:.2f}]s slope={best['slope']:.2f}Hz/s snr={best['snr']:.1f}dB")


def test_single_75(exe: str) -> None:
    rng = np.random.default_rng(505)
    nprb, pci, nf = 75, 156, 256
    sh0 = pci % 6
    sh1 = (3 + (pci % 6)) % 6
    f0 = crs_freqs_hz(nprb, sh0)
    f1 = crs_freqs_hz(nprb, sh1)
    h = np.zeros((2, nf, 2 * nprb), dtype=np.complex128)
    for k in range(nf):
        lo = np.exp(1j * rng.uniform(-np.pi, np.pi))
        jit_s = rng.uniform(-15.0, 15.0) * 1e-9
        h[0, k] = lo * np.exp(-1j * 2.0 * np.pi * f0 * jit_s)
        h[1, k] = lo * np.exp(-1j * 2.0 * np.pi * f1 * jit_s)
    h[0] = add_awgn(h[0], 20.0, rng)
    h[1] = add_awgn(h[1], 20.0, rng)
    r = run_bin(exe, nprb, pci, 2, 1937500, h)
    assert r["ok"], r
    assert r["sr"]["n_taps_relax"] if "n_taps_relax" in r["sr"] else len(r["sr"]["relax_taps"]) == 1, r["sr"]
    assert not r["dd"]["dyn_ratio_det"], r["dd"]
    assert not r["dd"]["xport_det"], r["dd"]
    assert r["dd"]["rho_1s"] > 0.98, r["dd"]
    print(f"TEST 5 PASS (single_75): taps={len(r['sr']['relax_taps'])} rho_1s={r['dd']['rho_1s']:.4f} dyn={r['dd']['dyn_ratio_det']} xport={r['dd']['xport_det']}")


def test_awgn_and_guards(exe: str) -> None:
    rng = np.random.default_rng(606)
    nprb, pci, nf = 100, 156, 128
    h = (rng.standard_normal((1, nf, 2 * nprb)) + 1j * rng.standard_normal((1, nf, 2 * nprb)))
    r = run_bin(exe, nprb, pci, 1, 2120000, h)
    # Pure AWGN should not produce a bogus strong cross-port mover or tight low-residual fit
    if r["ok"]:
        assert r["sr"]["resid_db"] > -3.0, f"AWGN residual impossibly low: {r['sr']}"
        assert not r["dd"]["xport_det"], r["dd"]
    out = subprocess.check_output([exe, "--edge-guards"], text=True)
    j = json.loads(out.strip(), parse_constant=reject_nonfinite)
    assert j["sr"]["min_sep_ns"] is None
    assert j["dd"]["rho_8s"] is None
    assert j["dd"]["xport_phase_deg"] is None
    print(f"TEST 6 PASS (awgn_null+edge_guards): awgn_ok={r['ok']} strict_null=OK")


def main() -> int:
    exe = sys.argv[1] if len(sys.argv) > 1 else "./noscatter_verify"
    test_sr_twin(exe)
    test_ablation(exe)
    test_xport_mover(exe)
    test_stft_chirp(exe)
    test_single_75(exe)
    test_awgn_and_guards(exe)
    print("ALL 6 NOSCATTER INDEPENDENT CHECKS PASSED")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
