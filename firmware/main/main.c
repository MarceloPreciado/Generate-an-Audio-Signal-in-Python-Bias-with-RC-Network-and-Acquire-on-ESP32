/*
 * ESP32 ADC Continuous Sampling Example
 * Adapted from assignment listing.
 * Captures two ADC channels (GPIO34 and GPIO35) and prints values over UART.
 */

#include <string.h>
#include <stdio.h>
#include "sdkconfig.h"
#include "esp_log.h"
#include "freertos/FreeRTOS.h"
#include "freertos/task.h"
#include "freertos/semphr.h"
#include "esp_adc/adc_continuous.h"

#define EXAMPLE_ADC_UNIT          ADC_UNIT_1
#define EXAMPLE_ADC_CONV_MODE     ADC_CONV_SINGLE_UNIT_1
#define EXAMPLE_ADC_ATTEN         ADC_ATTEN_DB_0
#define EXAMPLE_ADC_BIT_WIDTH     SOC_ADC_DIGI_MAX_BITWIDTH

#if CONFIG_IDF_TARGET_ESP32 || CONFIG_IDF_TARGET_ESP32S2
#define EXAMPLE_ADC_OUTPUT_TYPE   ADC_DIGI_OUTPUT_FORMAT_TYPE1
#define EXAMPLE_ADC_GET_CHANNEL(p) ((p)->type1.channel)
#define EXAMPLE_ADC_GET_DATA(p)   ((p)->type1.data)
#else
#define EXAMPLE_ADC_OUTPUT_TYPE   ADC_DIGI_OUTPUT_FORMAT_TYPE2
#define EXAMPLE_ADC_GET_CHANNEL(p) ((p)->type2.channel)
#define EXAMPLE_ADC_GET_DATA(p)   ((p)->type2.data)
#endif

#define EXAMPLE_READ_LEN          256
#define SAMPLE_FREQ_HZ            (48 * 1000)   // 48 kHz
#define PATTERN_NUM               2            // two channels
#define FS_PER_CH                 (SAMPLE_FREQ_HZ / PATTERN_NUM)
#define PRINT_RATE_HZ             200          // desired print lines per second
#define PRINT_DECIM               (FS_PER_CH / PRINT_RATE_HZ)

static const char *TAG = "adc_example";
static TaskHandle_t s_task_handle;
static uint32_t last6 = 0, last7 = 0;
static bool have6 = false, have7 = false;
static uint32_t print_cnt = 0;

static bool IRAM_ATTR s_conv_done_cb(adc_continuous_handle_t handle,
                                      const adc_continuous_evt_data_t *edata,
                                      void *user_data)
{
    BaseType_t mustYield = pdFALSE;
    vTaskNotifyGiveFromISR(s_task_handle, &mustYield);
    return (mustYield == pdTRUE);
}

static void continuous_adc_init(adc_channel_t *channel, uint8_t channel_num,
                               adc_continuous_handle_t *out_handle)
{
    adc_continuous_handle_t handle = NULL;
    adc_continuous_handle_cfg_t adc_cfg = {
        .max_store_buf_size = 1024,
        .conv_frame_size = EXAMPLE_READ_LEN,
    };
    ESP_ERROR_CHECK(adc_continuous_new_handle(&adc_cfg, &handle));

    adc_continuous_config_t dig_cfg = {
        .sample_freq_hz = SAMPLE_FREQ_HZ,
        .conv_mode = EXAMPLE_ADC_CONV_MODE,
        .format = EXAMPLE_ADC_OUTPUT_TYPE,
    };

    adc_digi_pattern_config_t adc_pattern[SOC_ADC_PATT_LEN_MAX] = {0};
    dig_cfg.pattern_num = channel_num;
    for (int i = 0; i < channel_num; i++) {
        adc_pattern[i].atten = EXAMPLE_ADC_ATTEN;
        adc_pattern[i].channel = channel[i] & 0x7;
        adc_pattern[i].unit = EXAMPLE_ADC_UNIT;
        adc_pattern[i].bit_width = EXAMPLE_ADC_BIT_WIDTH;
        ESP_LOGI(TAG, "adc_pattern[%d] channel=%d", i, adc_pattern[i].channel);
    }
    dig_cfg.adc_pattern = adc_pattern;
    ESP_ERROR_CHECK(adc_continuous_config(handle, &dig_cfg));
    *out_handle = handle;
}

void app_main(void)
{
    ESP_LOGI(TAG, "Starting ADC continuous example");
    s_task_handle = xTaskGetCurrentTaskHandle();

    // Channels: GPIO34 (ADC1_CH6) and GPIO35 (ADC1_CH7)
    adc_channel_t channel[2] = {ADC_CHANNEL_6, ADC_CHANNEL_7};
    adc_continuous_handle_t handle = NULL;
    continuous_adc_init(channel, sizeof(channel) / sizeof(adc_channel_t), &handle);

    adc_continuous_evt_cbs_t cbs = {.on_conv_done = s_conv_done_cb};
    ESP_ERROR_CHECK(adc_continuous_register_event_callbacks(handle, &cbs, NULL));
    ESP_ERROR_CHECK(adc_continuous_start(handle));

    uint8_t result[EXAMPLE_READ_LEN] = {0};
    while (1) {
        ulTaskNotifyTake(pdTRUE, portMAX_DELAY);
        while (1) {
            uint32_t ret_num = 0;
            esp_err_t ret = adc_continuous_read(handle, result, EXAMPLE_READ_LEN, &ret_num, 0);
            if (ret == ESP_OK) {
                for (int i = 0; i < ret_num; i += SOC_ADC_DIGI_RESULT_BYTES) {
                    adc_digi_output_data_t *p = (adc_digi_output_data_t *)&result[i];
                    uint32_t chan = EXAMPLE_ADC_GET_CHANNEL(p);
                    uint32_t data = EXAMPLE_ADC_GET_DATA(p);
                    if (chan == 6) { last6 = data; have6 = true; }
                    else if (chan == 7) { last7 = data; have7 = true; }
                    if (have6 && have7) {
                        if ((print_cnt++ % PRINT_DECIM) == 0) {
                            printf("%u %u\n", last6, last7);
                        }
                        have6 = have7 = false;
                    }
                }
                vTaskDelay(1);
            } else if (ret == ESP_ERR_TIMEOUT) {
                break;
            }
        }
    }
    // Cleanup (never reached in this example)
    ESP_ERROR_CHECK(adc_continuous_stop(handle));
    ESP_ERROR_CHECK(adc_continuous_deinit(handle));
}
