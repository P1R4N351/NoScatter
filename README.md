# NoScatter v1.0.0

Receive-only **10.24 s (`1,024`-slot, 100 Hz schedule) Wideband 18 MHz Dual-Port Cellular Micro-Doppler Spectrograph, Cross-Port Polarization-Doppler Interferometer (`S1 · conj(S0)`), & Sub-Rayleigh `FB-ESPRIT + RELAX` Multipath Tomograph** for a bare **$5 ESP32-S3** using only its internal PCB antenna — no external SDR, no GPS receiver, no cellular modem, no transmit.

![NoScatter v1.0.0 Live Bare ESP32-S3 Results](docs/figures/fig1_noscatter_live.png)

NoScatter builds on the shared `novsa_*` LTE sync/FFT base from `NoClock` / `NoSounder` to add four new physical-layer instruments inside **`41,069 B` `.text+.rodata` and `0 B` mutable static `.data`/`.bss`** on Xtensa ESP32-S3:
- **Sub-picosecond two-pass cross-spectral template alignment** (`0.1–2.5 ps` live residual, `10.7–11.8 ns` raw `sym0` jitter on strong indoor carriers vs `~42 ns` in `NoSounder v1.0.1`)
- **Paired gain+phase complex-ratio vs phase-only Delay-Doppler ablation** on the exact same `10.24 s` capture (`cir[d]/c0` cancels both LO phase jumps and LNA thermal/AGC gain drift)
- **Dual-port cross-spectral polarization-Doppler interferometer** (`S1 · conj(S0)`) with exact `±(shift1 - shift0) * 15 kHz` subcarrier-offset compensation
- **Sub-Rayleigh `FB-ESPRIT` (`24×24` complex Hermitian Jacobi + Wax-Kailath MDL) + exact-frequency full-`18 MHz` `RELAX` ML multipath tomograph** (preserving the `+15 kHz` LTE DC skip via a 3-trig uniform-half `float` phasor recurrence)
- **`29`-slice (`128`-pt Hann, hop `32`) STFT micro-Doppler tracker** and support-checked multi-lag temporal coherence `ρ(τ)` up to `τ = 8.0 s`

- **License:** AGPL-3.0-or-later (`LICENSE`)
- **Receive-only enforcement:** `firmware/no_tx.cmake` verified post-link (`PASS`)
- **Engineering discipline:** Pure C11, NASA Power-of-Ten (`P10_FN_LEN_CHECK bad=0 while=0 alloc=0`, `<= 60` lines/fn, bounded `for` loops, zero `while`, zero heap in `src/`, `0 B` static `.data`/`.bss` on host and Xtensa), `-std=c11 -O2 -Wall -Wextra -Werror -Wconversion`, ASan/UBSan clean
- **Zero-PII:** Never parses, stores, or emits PLMN, TAC, CellID, IMSI, TMSI, C-RNTI, MAC, SSID, BSSID, or coordinates

---

## Live Bare `M5StickS3` Results (`data/noscatter_v1.0.0_live.json`)

Captured across **two consecutive zero-reflash passes** (`51.2 s` total air time across 5 completed `10.24 s` band records) on an unmodified `ESP32-S3-PICO-1` (`M5StickS3`, PCB antenna, ESP-IDF `v6.1.1`) via a non-destructive `ota_1`-only resident bench image (`piranesi-sdr.bin`, `679,408 B`, `no_tx.cmake` PASS, `k_dual_ota_canary` intact, SHA-256 `62c70e809e4c7be2680634fd07cfb9e85c7fa2802871b086cca3f3266b00452a`), with exact byte-for-byte restore of the prior `ota_1` image verified post-run.

Standalone release asset: `noscatter-v1.0.0-esp32s3-app.bin` (`305,600 B`, `0x4a9c0`, `90%` free, `no_tx.cmake` PASS, SHA-256 `29e5f6a4b7de82a6f4e7b1f68af36a028349ee8a85b25e346dc2fdaec1bc2067`).

### 1. Sub-Rayleigh `RELAX` Super-Resolution vs `2048`-pt IFFT (Pass 1 ↔ Pass 2 Repeatability)

| Pass / Carrier | Mode / BW | Valid / 1024 | SINR (dB) | `align_rms` (ns) | `floor` (dB) | `MDL` | `2048`-pt IFFT Taps (`ns`, `dB`) | Exact-Freq `RELAX` Taps (`ns`, `dB`) | `resid` (dB) |
|---|---|---:|---:|---:|---:|---:|---|---|---:|
| P1 `2120.0 MHz` | FDD `100p` | `220` (`21.5%`) | 9.18 | 0.0025 | -38.02 | 3 | `(0.00, 0.00), (108.51, -3.41), (330.95, -14.21)` | `(0.00, 0.00), (66.49, -3.30)` | -12.49 |
| P1 `1937.5 MHz` | FDD `75p` | `512` (`50.0%`) | 14.23 | **0.0001** | -50.05 | 4 | **`(0.00, 0.00)`** (1 blob) | **`(-58.88, -21.50), (0.00, 0.00), (+59.40, -16.07)`** | -24.91 |
| P2 `1937.5 MHz` | FDD `75p` | `512` (`50.0%`) | 14.79 | **0.0001** | -50.57 | 4 | **`(0.00, 0.00)`** (1 blob) | **`(-60.53, -21.88), (0.00, 0.00), (+65.18, -18.07)`** | -26.05 |
| P1 `2605.0 MHz` | TDD `100p` | `496` (`48.4%`) | 16.43 | **0.0004** | -49.48 | 3 | **`(0.00, 0.00)`** (1 blob) | **`(-36.30, -12.65), (0.00, 0.00), (+37.43, -6.00), (+247.65, -23.92)`** | -24.15 |
| P2 `2605.0 MHz` | TDD `100p` | `497` (`48.5%`) | 16.19 | **0.0004** | -48.88 | 3 | **`(0.00, 0.00)`** (1 blob) | **`(-32.37, -12.20), (0.00, 0.00), (+39.93, -7.75), (+294.92, -22.09)`** | -23.00 |

- **`2605.0 MHz` (`18 MHz` BW, Rayleigh limit `55.6 ns`):** `RELAX` resolved sub-Rayleigh twin structure at **`~32–40 ns` (`~0.65×` Rayleigh)** where the `2048`-pt IFFT collapsed the entire profile to a single `0.00 ns` peak, reproducing across Pass 1 ↔ Pass 2 within `2.5–3.9 ns` (`0.45–1.75 dB`).
- **`1937.5 MHz` (`13.5 MHz` BW, Rayleigh limit `74.1 ns`):** `RELAX` reproduced the `-58.9 / -60.5 ns` precursor within **`1.65 ns` / `0.38 dB`** and the `+59.4 / +65.2 ns` path across independent runs while the IFFT showed only `0.00 ns`.

### 2. Paired Gain+Phase Complex-Ratio Ablation, `10.24 s` Coherence & Real-Time Timing

| Pass / Carrier | `dsp_ms` avg / max | `sym0_rms` (ns) | `los_gain_cv` | `K_ratio` (dB) | `K_phase` (dB) | `ΔK` (dB) | `ρ(1s)` / `ρ(2s)` / `ρ(5s)` / `ρ(8s)` | Near-DC `dyn_ratio` (`Hz`, `dB`) |
|---|---:|---:|---:|---:|---:|---:|---|---|
| P1 `2120.0 MHz` | 12.22 / 12.94 | 71.28 | 0.0972 | 14.98 | 14.98 | +0.00 | `0.9654 / 0.9599 / 0.9305 / 0.9037` | `+0.391 Hz`, `40.32 dB`* |
| P1 `1937.5 MHz` | 12.34 / 12.37 | 11.76 | 0.0387 | **27.58** | 26.50 | **+1.08** | `0.9977 / 0.9978 / 0.9973 / 0.9965` | `-0.391 Hz`, `25.36 dB`* |
| P2 `1937.5 MHz` | 12.34 / 12.39 | 11.84 | 0.0359 | **27.03** | 26.19 | **+0.84** | `0.9973 / 0.9969 / 0.9964 / 0.9954` | `-0.293 Hz`, `26.37 dB`* |
| P1 `2605.0 MHz` | 12.85 / 12.93 | 10.99 | 0.0788 | **23.72** | 22.10 | **+1.62** | `0.9943 / 0.9939 / 0.9910 / 0.9847` | `-0.488 Hz`, `33.55 dB`* |
| P2 `2605.0 MHz` | 12.86 / 12.93 | 10.72 | 0.0568 | **22.75** | 21.86 | **+0.89** | `0.9926 / 0.9923 / 0.9918 / 0.9890` | `+0.293 Hz`, `33.82 dB`* |

- On **4/4 high-SNR captures**, complex-ratio normalization (`cir[d]/c0`) beat phase-only normalization by **`+0.84` to `+1.62 dB`** in `K_dd`, and tied (`+0.00 dB`) on the weaker `9.18 dB` `2120.0 MHz` capture.
- Offline stage times on 240 MHz LX7 (post-optimization): `align = 3.27–7.39 s`, `sr (FB-ESPRIT + RELAX) = 5.63–13.66 s`, `dd (1024-pt DD + cross-port + STFT) = 3.32–6.74 s`.

### 3. Candid Scientific Disclosures & Honest Nulls

1. **Effective `50 Hz` live capture cadence (`12.22–12.86 ms > 10.0 ms`):** Single-symbol `8`-tap Kaiser resampling + `2048`-pt FFT + `256`-pt nudge took `12.2–12.9 ms` on CPU0, causing the scheduler to capture every second `10 ms` frame (`512/1024`, `50.00%` yield on `1937.5 MHz`, `496–497/1024` on `2605.0 MHz`) with linear interpolation across odd frames. Effective live Doppler Nyquist is therefore `±25 Hz` rather than `±50 Hz`. Reducing online resampling cost (4-tap / linear interpolator or deferred FFT) to `< 8 ms` is the primary `v1.1.0` target.
2. **Do not interpret the `*` near-DC lines (`±0.293..0.684 Hz`) as confirmed moving targets:** All five captures stayed strongly static (`ρ(8s) = 0.9037–0.9965`, `T_c50 > 8.0 s`). The near-DC `dyn_ratio_det` / `xport_det` flags sit immediately outside `dc_guard = 2` (`±0.195 Hz`) and reflect slow receiver/environmental drift plus alternating-frame interpolation leakage. No high-Doppler (`|ν| > 2 Hz`) transient moving target crossed the indoor beam during this 51.2 s window.
3. **Missed bands:** `2650.0 MHz` failed `PRELOCK` in both passes (consistent with weaker indoor signal), and `2120.0 MHz` did not complete in Pass 2.
4. **Live `double cos()` root-cause fix:** The initial bench build triggered Task WDT (`30 s` on `IDLE0`) inside `score_tau()` (`noscatter_sr.c:189`) due to software-emulated 64-bit `double cos()` on single-precision-FPU Xtensa LX7. Replacing inner-loop per-pilot `cos/sin` with a 3-trig uniform-half `float` phasor recurrence resolved the stall with `< 0.05 ns` change on the host `24 ns` twin fixture.

---

## Independent Host & ASan/UBSan Cross-Validation (`make check`)

`tests/independent_scatter_ref.py` shares **zero C DSP code** with `src/`. Identical passing output under both `-std=c11 -O2 -Wall -Wextra -Werror -Wconversion` and `-fsanitize=address,undefined`:

- `P10_FN_LEN_CHECK bad=0 while=0 alloc=0 []`
- `STATIC_DATA_BSS_COUNT 0` (host & Xtensa: `noscatter_phy.c.obj` `10,942 B`, `noscatter_dd.c.obj` `10,200 B`, `noscatter_sr.c.obj` `19,927 B`, all `0 B` `.data`/`.bss`)
- **`TEST 1 PASS (sr_twin)`:** `0 / 24 / 165 ns` (`-4.5 / -11 dB`, `15 dB` SNR, `±180°` LO, `±15 ns` jitter) → `relax=[0.0, 25.44, 164.58] min_sep=25.44ns resid=-34.82dB p_mdl=3 ifft_n=2`
- **`TEST 2 PASS (ablation)`:** `1024`-frame static 2-tap + `+8%` ramp + `1.2 Hz ±12%` LNA gain modulation → `align_rms=0.0001ns K_ratio=40.00dB K_phase=21.69dB rho_5s=0.9998 dyn_r=False dyn_p=True@1.17Hz` (**`+18.31 dB`** clutter rejection, rejecting the exact `1.17 Hz` false target created by phase-only normalization)
- **`TEST 3 PASS (xport_mover)`:** off-bin `+7.37 Hz` mover at `260.4 ns`, Port 1 `-3.0 dB / +65.0°` → `hz=7.324 ns=260.4 xsnr=45.8dB amp=-3.02dB ph=65.1deg`
- **`TEST 4 PASS (stft_chirp)`:** transient accelerating target `t ∈ [3.2, 7.0] s`, `4 → 14 Hz` → `tracks=1 t=[2.88,7.36]s slope=2.33Hz/s snr=41.5dB`
- **`TEST 5 PASS (single_75)`:** `256`-frame `75-PRB` 1-tap control → `taps=1 rho_1s=0.9996 dyn=False xport=False`
- **`TEST 6 PASS (awgn_null+edge_guards)`:** AWGN control + invalid args `-1` + truncated JSON `-1` + `NAN/±INF` → strict RFC-8259 `null`

## Live-Verified vs. Host-Synthetic-Only Matrix

| Capability | Status | Evidence |
|---|---|---|
| Sub-ps cross-spectral template alignment (`align_rms_ns`) | Live-verified | `0.1–2.5 ps` across 5 live captures |
| Sub-Rayleigh `RELAX` (`< 55.6 ns` on 100p) & Pass 1↔2 repeatability | Live-verified | `2605 MHz`: `32.4–39.9 ns` vs 1-tap IFFT |
| Paired complex-ratio vs phase-only `K_dd` ablation | Live-verified | `+0.84` to `+1.62 dB` on 4/4 high-SNR live runs |
| Long-horizon `ρ(τ)` up to `8.0 s` | Live-verified | `0.9037–0.9965` across 5 live runs |
| `100%` `100 Hz` uninterrupted frame cadence | Partial (50% live) | Live `dsp_ms=12.2–12.9 ms` (`50 Hz` effective) |
| High-Doppler discrete cross-port mover (`+7.37 Hz`, `±65°`) | Host-synthetic-only | `TEST 3` (`0.1°` phase, `0.02 dB` amp err) |
| Transient STFT chirp acceleration track (`+2.63 Hz/s`) | Host-synthetic-only | `TEST 4` (`slope=2.33 Hz/s`, `41.5 dB` SNR) |
| Twin `24 ns` (`0.43×` Rayleigh) resolution at `15 dB` SNR | Host-synthetic-only | `TEST 1` (`[0.0, 25.44, 164.58]` ns) |

---

## Build & Reproduce

```sh
# Host P10, 0 B static .data/.bss, -O2 and ASan/UBSan independent NumPy cross-validation
make check

# Regenerate 300-DPI figure from archived live JSON
uv run --with matplotlib --with numpy python3 scripts/plot_noscatter.py \
  data/noscatter_v1.0.0_live.json docs/figures/fig1_noscatter_live.png

# Standalone ESP-IDF v6.1.1 firmware (ESP32-S3, receive-only)
. /path/to/esp-idf-v6.1.1/export.sh
cd firmware && idf.py set-target esp32s3 build
```

Flash layout (`firmware/build/flash_args`): `0x0` `bootloader.bin`, `0x8000` `partition-table.bin`, `0xf000` `ota_data_initial.bin`, `0x20000` `noscatter_fw.bin` (8 MB DIO 80 MHz flash, dual-OTA `partitions.csv`).

---

## v1.0.1 — SenseCAP Watcher `ota_2` Trial-Slot Port (Indoor Lab)

Added dual-board `SDR_BOARD=sensecap-watcher` support (`watcher_trial.{h,c}`, `watcher_trial_model.h`, `partitions_sensecap_watcher_ota2.csv`, `sdkconfig.sensecap-watcher`) with fail-closed `ota_2` auto-return (`PIRANESI_TRIAL_SLOT_AUTO_RETURN_V2`), zero `nvs_flash_erase`, and PSRAM JSON archiving (`36,864 B` buffer). Build with:

```sh
cd firmware && idf.py -B build-watcher -DSDR_BOARD=sensecap-watcher set-target esp32s3 build
```

Live indoor lab (USB-cabled SenseCAP Watcher) capture via `watcher-vui 2.11.29` (`seq=53`, `182.6 s`, `cb_tripped=false`, auto-returned to `ota_1`, archived at `data/noscatter_v1.0.1_watcher_zlab.json`, `10,593 B` on SD, SHA-256 `945cc472cf5669fa045b3c3166b3958fb0143b204c4aef858b412fa7e5e770fa`):

| Carrier (MHz) | PCI / PRB | Duplex | Valid / 1024 | SINR (dB) | `p_mdl` / Floor (dB) | Min Sep (ns) | `τ_rms` (ns) | Cross-Port SNR (dB) | Tracks |
|---:|---|---|---:|---:|---|---:|---:|---:|---:|
| 2120.0 | 156 / 100 | FDD | 479 (46.78%) | 10.60 | 3 / -45.38 | 50.61 | 34.87 | 24.46 (`0.781 Hz` @ `130.21 ns`) | 2 |
| 1937.5 | 156 / 75 | FDD | 511 (49.90%) | 13.84 | 4 / -49.13 | 61.32 | 42.25 | 30.28 (`0.488 Hz` @ `390.62 ns`) | 2 |
| 2605.0 | 156 / 100 | TDD | 311 (30.37%) | 11.47 | 4 / -41.70 | 30.49 | 112.35 | 36.19 (`-0.488 Hz` @ `217.01 ns`) | 1 |
| 2650.0 | 156 / 100 | FDD | 333 (32.52%) | 11.29 | 3 / -41.82 | 16.81 | 33.20 | 34.67 (`0.586 Hz` @ `217.01 ns`) | 1 |

`noscatter-watcher-ota2-v1.0.1.bin`: `458,816 B`, SHA-256 `f2e418d1d7cb3281d6a63a0259631c2d7058177c950d63991365b68969a02e24`, `no_tx.cmake` PASS.

---

## Receive-Only (Default) vs Opt-In SoftSIM-Gated `RX/TX` Variant (`v1.1.0`)

- **Default build (`-DSDR_ENABLE_TX=OFF`):** 100% receive-only, enforced post-link by `no_tx.cmake` (`0` `esp_sdr_tx_*` / `esp_sdr_dac_*` symbols).
- **Opt-in `RX/TX` build (`-DSDR_ENABLE_TX=ON`):** Links `noscatter_ta_baseline.{h,c}` and `softsim_gate.{h,c}` (`0 B` static `.data/.bss`, zero compiled-in credentials). All TX operations **fail closed with `-EACCES`** until a valid 130-hex Onomondo/NoModem SoftSIM TLV is loaded into volatile RAM at runtime (e.g., via [`sim2softsim`](https://github.com/P1R4N351/sim2softsim) `uart_load.py`).
- **Capability:** Anchors sub-Rayleigh FB-ESPRIT/RELAX multipath excess delays (`Δtau`) to measured TX–RX baseline distance `L` (`R_tx + R_rx = L + c·Δtau`).
- **Measured indoor bench benchmarks (SenseCAP Watcher, ESP32-S3, 8 MB Octal PSRAM, Band 2 / n25 `PCI 156`, `PLMN 302-720`):**
  - 4G LTE B2 (`1937.5 / 1857.5 MHz`): `rar_ta=23–24` (`1,795.6–1,873.7 m`), `0 -> -3646 -> -2460 ppb` (`49–53 °C`), `cal=-4..+9` (`lr=0`), `rar_us=14.30–14.98 ms`, `enc_us=3.07–3.22 ms`, `4/5` `ph=1, ul=1` (`snr=8.7–13.9 dB`). Honest null: `got_ip=false` (`rar_us` alone exceeds `k=1` `13.0 ms` and `k=0` `5.0 ms` budgets).
  - 5G NR n25 (`1975.450 / 1890.320 MHz`): `3/3` SIB1 (`101 B`, CRC `62c6008e`), `3/3` Octal-PSRAM PRACH TX (`gain=12, 15, 17`, `err=0`). Honest null: `rc=-116` (no NR RAR in `ra_win=10`).

```sh
# Host tests (ASan/UBSan + zero .data/.bss)
make tx_test

# Default receive-only firmware (no_tx.cmake enforced)
idf.py -C firmware -B build-rx -DIDF_TARGET=esp32s3 build

# Opt-in SoftSIM-gated RX/TX firmware
idf.py -C firmware -B build-tx -DIDF_TARGET=esp32s3 -DSDR_ENABLE_TX=ON build
```
