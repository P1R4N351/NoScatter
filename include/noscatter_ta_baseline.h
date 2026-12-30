/* SPDX-License-Identifier: AGPL-3.0-or-later */
/* NoScatter v1.1.0: opt-in SoftSIM-gated TA baseline anchor for bistatic scatterometry. */
#ifndef NOSCATTER_TA_BASELINE_H_
#define NOSCATTER_TA_BASELINE_H_

#include <stdint.h>
#include "softsim_gate.h"

int noscatter_bistatic_sum_m(const softsim_gate_t *g, uint16_t rar_ta,
			     float excess_delay_ns, float *sum_range_m);

#endif /* NOSCATTER_TA_BASELINE_H_ */
