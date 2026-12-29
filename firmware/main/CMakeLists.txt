idf_component_register(
    SRCS "app_main.c"
         "../../src/novsa_dsp.c"
         "../../src/novsa_sync.c"
         "../../src/noscatter_phy.c"
         "../../src/noscatter_dd.c"
         "../../src/noscatter_sr.c"
    INCLUDE_DIRS "." "../../include"
    REQUIRES esp_sdr nvs_flash app_update esp_partition esp_timer
)
target_compile_options(${COMPONENT_LIB} PRIVATE -Wall -Wextra -Werror)
