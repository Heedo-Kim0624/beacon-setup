/**
 * 비콘 근태관리 - 독립 Advertising 펌웨어
 *
 * nRF52840 DK + SoftDevice S140
 * 전원 인가 시 자동으로 BLE 광고 시작
 * Device Name: "nRF5U"
 * Advertising Interval: 200ms
 * Type: Non-connectable undirected
 */

#include <stdbool.h>
#include <stdint.h>
#include <string.h>

#include "nordic_common.h"
#include "nrf.h"
#include "nrf_sdh.h"
#include "nrf_sdh_ble.h"
#include "nrf_sdh_soc.h"
#include "ble.h"
#include "ble_advdata.h"
#include "app_error.h"
#include "app_timer.h"
#include "nrf_pwr_mgmt.h"
#include "nrf_log.h"
#include "nrf_log_ctrl.h"
#include "nrf_log_default_backends.h"

// ============================================================
// 설정값 (필요시 수정)
// ============================================================

#define DEVICE_NAME             "nRF5U"            // 비콘 인식번호 (앱과 동일)
#define APP_BLE_CONN_CFG_TAG    1                   // SoftDevice BLE 설정 태그
#define NON_CONNECTABLE_ADV_INTERVAL  320           // 광고 간격 (320 * 0.625ms = 200ms)
#define APP_BEACON_INFO_LENGTH  0x06                // 비콘 커스텀 데이터 길이
#define APP_COMPANY_IDENTIFIER  0xFFFF              // 테스트용 Company ID

// 비콘 커스텀 데이터 (인식번호 등 자유롭게 수정 가능)
static uint8_t m_beacon_info[APP_BEACON_INFO_LENGTH] =
{
    0x01,       // 비콘 타입
    0x00,       // 비콘 번호 (0x00 = 1호기)
    0x00, 0x01, // Major: 0x0001
    0x00, 0x01  // Minor: 0x0001
};

// ============================================================
// 전역 변수
// ============================================================

static ble_gap_adv_params_t m_adv_params;
static uint8_t              m_adv_handle = BLE_GAP_ADV_SET_HANDLE_NOT_SET;
static uint8_t              m_enc_advdata[BLE_GAP_ADV_SET_DATA_SIZE_MAX];
static uint8_t              m_enc_srdata[BLE_GAP_ADV_SET_DATA_SIZE_MAX];

static ble_gap_adv_data_t m_adv_data =
{
    .adv_data =
    {
        .p_data = m_enc_advdata,
        .len    = BLE_GAP_ADV_SET_DATA_SIZE_MAX
    },
    .scan_rsp_data =
    {
        .p_data = m_enc_srdata,
        .len    = BLE_GAP_ADV_SET_DATA_SIZE_MAX
    }
};

// ============================================================
// BLE 이벤트 핸들러
// ============================================================

static void ble_evt_handler(ble_evt_t const * p_ble_evt, void * p_context)
{
    // Non-connectable이므로 연결 이벤트 처리 불필요
}

// ============================================================
// 초기화 함수들
// ============================================================

static void log_init(void)
{
    ret_code_t err_code = NRF_LOG_INIT(NULL);
    APP_ERROR_CHECK(err_code);
    NRF_LOG_DEFAULT_BACKENDS_INIT();
}

static void timers_init(void)
{
    ret_code_t err_code = app_timer_init();
    APP_ERROR_CHECK(err_code);
}

static void power_management_init(void)
{
    ret_code_t err_code = nrf_pwr_mgmt_init();
    APP_ERROR_CHECK(err_code);
}

static void ble_stack_init(void)
{
    ret_code_t err_code;

    err_code = nrf_sdh_enable_request();
    APP_ERROR_CHECK(err_code);

    uint32_t ram_start = 0;
    err_code = nrf_sdh_ble_default_cfg_set(APP_BLE_CONN_CFG_TAG, &ram_start);
    APP_ERROR_CHECK(err_code);

    err_code = nrf_sdh_ble_enable(&ram_start);
    APP_ERROR_CHECK(err_code);

    NRF_SDH_BLE_OBSERVER(m_ble_observer, 3, ble_evt_handler, NULL);
}

static void gap_params_init(void)
{
    ret_code_t              err_code;
    ble_gap_conn_sec_mode_t sec_mode;

    BLE_GAP_CONN_SEC_MODE_SET_OPEN(&sec_mode);

    err_code = sd_ble_gap_device_name_set(&sec_mode,
                                          (const uint8_t *)DEVICE_NAME,
                                          strlen(DEVICE_NAME));
    APP_ERROR_CHECK(err_code);
}

static void advertising_init(void)
{
    ret_code_t    err_code;
    ble_advdata_t advdata;
    ble_advdata_t srdata;

    ble_advdata_manuf_data_t manuf_specific_data;
    manuf_specific_data.company_identifier = APP_COMPANY_IDENTIFIER;
    manuf_specific_data.data.p_data = m_beacon_info;
    manuf_specific_data.data.size   = APP_BEACON_INFO_LENGTH;

    memset(&advdata, 0, sizeof(advdata));
    advdata.name_type             = BLE_ADVDATA_NO_NAME;
    advdata.flags                 = BLE_GAP_ADV_FLAG_BR_EDR_NOT_SUPPORTED
                                  | BLE_GAP_ADV_FLAG_LE_GENERAL_DISC_MODE;
    advdata.p_manuf_specific_data = &manuf_specific_data;

    memset(&srdata, 0, sizeof(srdata));
    srdata.name_type = BLE_ADVDATA_FULL_NAME;

    memset(&m_adv_params, 0, sizeof(m_adv_params));
    m_adv_params.properties.type  = BLE_GAP_ADV_TYPE_NONCONNECTABLE_SCANNABLE_UNDIRECTED;
    m_adv_params.p_peer_addr      = NULL;
    m_adv_params.filter_policy    = BLE_GAP_ADV_FP_ANY;
    m_adv_params.interval         = NON_CONNECTABLE_ADV_INTERVAL;
    m_adv_params.duration         = 0;  // 무제한

    err_code = ble_advdata_encode(&advdata, m_adv_data.adv_data.p_data,
                                  &m_adv_data.adv_data.len);
    APP_ERROR_CHECK(err_code);

    err_code = ble_advdata_encode(&srdata, m_adv_data.scan_rsp_data.p_data,
                                  &m_adv_data.scan_rsp_data.len);
    APP_ERROR_CHECK(err_code);

    err_code = sd_ble_gap_adv_set_configure(&m_adv_handle, &m_adv_data, &m_adv_params);
    APP_ERROR_CHECK(err_code);
}

static void advertising_start(void)
{
    ret_code_t err_code;

    err_code = sd_ble_gap_adv_start(m_adv_handle, APP_BLE_CONN_CFG_TAG);
    APP_ERROR_CHECK(err_code);

    NRF_LOG_INFO("=== Beacon Advertising Started ===");
    NRF_LOG_INFO("Device Name: %s", DEVICE_NAME);
    NRF_LOG_INFO("Interval: 200ms");
}

static void idle_state_handle(void)
{
    if (NRF_LOG_PROCESS() == false)
    {
        nrf_pwr_mgmt_run();
    }
}

// ============================================================
// 메인 함수
// ============================================================

int main(void)
{
    log_init();
    timers_init();
    power_management_init();
    ble_stack_init();
    gap_params_init();
    advertising_init();
    advertising_start();

    NRF_LOG_INFO("Beacon Attendance Firmware Started.");

    for (;;)
    {
        idle_state_handle();
    }
}
