/* SPDX-License-Identifier: AGPL-3.0-or-later */
/* NoScatter v1.0.0 host verifier CLI (zero synthesizer code in C). */
#include "noscatter.h"

#include <math.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>

static int read_all_f32(FILE *fp, float *dst, size_t n)
{
	return (fread(dst, sizeof(float), n, fp) == n) ? 0 : -1;
}

static int run_from_file(const char *path)
{
	FILE *fp = fopen(path, "rb");
	if (!fp) { fprintf(stderr, "open fail: %s\n", path); return 2; }
	int32_t hdr[6] = { 0 };
	if (fread(hdr, sizeof(int32_t), 6, fp) != 6) {
		fclose(fp); fprintf(stderr, "hdr read fail\n"); return 2;
	}
	const int nprb = hdr[0], pci = hdr[1], ports = hdr[2], n_frames = hdr[3];
	const uint32_t f_khz = (uint32_t)hdr[4];
	const int mode = hdr[5];
	if (!novsa_valid_nprb(nprb) || ports < 1 || ports > 2 ||
	    n_frames < 16 || n_frames > NOSCATTER_N_FRAMES) {
		fclose(fp); fprintf(stderr, "bad hdr\n"); return 2;
	}
	noscatter_ws_t *ws = (noscatter_ws_t *)calloc(1, sizeof(*ws));
	if (!ws) { fclose(fp); fprintf(stderr, "oom\n"); return 3; }
	noscatter_ws_init(ws);
	const int n_crs = 2 * nprb;
	for (int p = 0; p < ports; p++) {
		for (int k = 0; k < n_frames; k++) {
			if (read_all_f32(fp, ws->h_re[p][k], (size_t)n_crs) != 0 ||
			    read_all_f32(fp, ws->h_im[p][k], (size_t)n_crs) != 0) {
				free(ws); fclose(fp); fprintf(stderr, "data read fail\n"); return 2;
			}
		}
	}
	fclose(fp);
	for (int k = 0; k < n_frames; k++) {
		ws->frame_ok[k] = 1U;
		ws->frame_sinr_db[k] = 20.0f;
		ws->frame_sym0_ns[k] = 0.0f;
	}
	novsa_cell_t cell;
	memset(&cell, 0, sizeof(cell));
	cell.ok = true; cell.mib_ok = true; cell.pci = pci;
	cell.nprb = nprb; cell.ports = ports; cell.tdd = (mode == 1);
	noscatter_band_res_t res;
	const int rc = noscatter_analyze_band(ws, &cell, f_khz, n_frames, 0.010, &res);
	free(ws);
	if (rc != 0) {
		printf("{\"ok\":false,\"rc\":%d}\n", rc);
		return 0;
	}
	char buf[8192];
	if (noscatter_format_band_json(&res, buf, (int)sizeof(buf)) < 0) {
		fprintf(stderr, "json overflow\n"); return 4;
	}
	puts(buf);
	return 0;
}

static int run_edge_guards(void)
{
	noscatter_ws_t *ws = (noscatter_ws_t *)calloc(1, sizeof(*ws));
	if (!ws) return 3;
	noscatter_band_res_t res;
	novsa_cell_t cell;
	memset(&res, 0, sizeof(res));
	memset(&cell, 0, sizeof(cell));
	cell.nprb = 100; cell.ports = 2;
	int fails = 0;
	if (noscatter_analyze_band(NULL, &cell, 2120000U, 128, 0.010, &res) != -1) fails++;
	if (noscatter_analyze_band(ws, &cell, 2120000U, 8, 0.010, &res) != -1) fails++;
	if (noscatter_analyze_band(ws, &cell, 2120000U, 1025, 0.010, &res) != -1) fails++;
	cell.nprb = 33;
	if (noscatter_analyze_band(ws, &cell, 2120000U, 128, 0.010, &res) != -1) fails++;
	char tiny[128];
	res.sr.min_sep_ns = NAN;
	res.dd.rho_8s = INFINITY;
	res.dd.xport_phase_deg = -INFINITY;
	if (noscatter_format_band_json(&res, tiny, (int)sizeof(tiny)) != -1) fails++;
	char big[4096];
	if (noscatter_format_band_json(&res, big, (int)sizeof(big)) < 0) fails++;
	else printf("%s\n", big);
	free(ws);
	return (fails == 0) ? 0 : 1;
}

int main(int argc, char **argv)
{
	if (argc == 2 && strcmp(argv[1], "--edge-guards") == 0) return run_edge_guards();
	if (argc == 2) return run_from_file(argv[1]);
	fprintf(stderr, "usage: %s <fixture.bin|--edge-guards>\n", argv[0]);
	return 2;
}
