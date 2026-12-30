/* SPDX-License-Identifier: AGPL-3.0-or-later */
/* NoScatter v1.1.0: metric bistatic baseline R_tx+R_rx = L + c*dtau (0 B .data/.bss). */
#include "noscatter_ta_baseline.h"

#include <errno.h>
#include <math.h>

int noscatter_bistatic_sum_m(const softsim_gate_t *g, uint16_t rar_ta,
			     float excess_delay_ns, float *sum_range_m)
{
	const int rc = softsim_gate_require_tx(g);
	if (rc != 0) return rc;
	if (!sum_range_m || rar_ta > 1282U || !isfinite(excess_delay_ns) || excess_delay_ns < 0.0f) {
		return -EINVAL;
	}
	*sum_range_m = softsim_ta_to_range_m(rar_ta) + excess_delay_ns * 0.299792458f;
	return 0;
}
