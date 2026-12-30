/* SPDX-License-Identifier: AGPL-3.0-or-later */
/* Host verification for SoftSIM-gated RX/TX variant (synthetic dummy TLV only). */
#include <errno.h>
#include <math.h>
#include <stdbool.h>
#include <stdint.h>
#include <stdio.h>
#include <string.h>

#include "softsim_gate.h"
#include "noscatter_ta_baseline.h"

static const char DUMMY_TLV[] =
    "0112080910101000000010"
    "021498000000000000000001"
    "032011111111111111111111111111111111"
    "042022222222222222222222222222222222"
    "050400000000";

static int g_fails;
static void chk(bool ok, const char *msg)
{
    printf("  %-56s %s\n", msg, ok ? "ok" : "FAIL");
    if (!ok) g_fails++;
}
static bool nearf(float a, float b, float tol) { return fabsf(a - b) <= tol; }

int main(void)
{

    softsim_gate_t g = {0};
    float sum_m = 0.0f;
    chk(noscatter_bistatic_sum_m(&g, 23, 155.69f, &sum_m) == -EACCES, "unarmed gate rejects baseline");
    chk(softsim_gate_load_hex(&g, DUMMY_TLV, sizeof(DUMMY_TLV) - 1U) == 0, "valid dummy TLV arms gate");
    chk(noscatter_bistatic_sum_m(&g, 23, 155.69f, &sum_m) == 0, "TA=23 + 155.69 ns anchored");
    chk(nearf(sum_m, 1842.31f, 0.3f), "bistatic sum equals L + c*dtau");
    softsim_gate_clear(&g);
    chk(noscatter_bistatic_sum_m(&g, 23, 0.0f, &sum_m) == -EACCES, "clear disarms gate");
    printf("NoScatter_TX_VARIANT_TEST fails=%d\n", g_fails);
    return g_fails ? 1 : 0;
}
