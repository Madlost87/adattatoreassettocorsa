/* SETUP GAS: native USB on ESP32-S3, serial bridge on ESP32. */
#include <stdatomic.h>
#include <stdio.h>
#include <string.h>
#include "driver/gpio.h"
#include "esp_adc/adc_oneshot.h"
#include "esp_log.h"
#include "esp_ota_ops.h"
#include "esp_wifi.h"
#include "esp_event.h"
#include "esp_netif.h"
#include "esp_http_server.h"
#include "mbedtls/base64.h"
#include "nvs_flash.h"
#include "nvs.h"
#include "assi.h"
#include "version.h"

#if CONFIG_IDF_TARGET_ESP32S3
#include "tinyusb.h"
#include "class/hid/hid_device.h"
#include "tusb.h"
#include "tusb_cdc_acm.h"
#define POT_ADC_CHANNEL ADC_CHANNEL_3  /* GPIO4 */
#define BRAKE_ADC_CHANNEL ADC_CHANNEL_6  /* GPIO7 */
#define UP_GPIO GPIO_NUM_5
#define DOWN_GPIO GPIO_NUM_6
#else
#include "driver/uart.h"
#define POT_ADC_CHANNEL ADC_CHANNEL_6  /* GPIO34, ADC1 for Wi-Fi coexistence */
#define BRAKE_ADC_CHANNEL ADC_CHANNEL_7  /* GPIO35, ADC1 */
#define UP_GPIO GPIO_NUM_25
#define DOWN_GPIO GPIO_NUM_26
#endif
#define ADC_FAILURE_LIMIT 10
typedef struct __attribute__((packed)) { uint16_t adc_min, adc_max; uint8_t valid, debounce; } settings_t;
/* Separate NVS record: the gas calibration written by 1.0.0 stays valid, also after a rollback. */
typedef struct __attribute__((packed)) { uint16_t adc_min, adc_max; uint8_t valid; } brake_settings_t;
typedef struct __attribute__((packed)) { uint16_t x, y; uint8_t buttons; } game_report_t;
static settings_t cfg = {.debounce=5}; static adc_oneshot_unit_handle_t adc; static game_report_t report;
static brake_settings_t brake_cfg;
static atomic_int adc_raw = -1, brake_raw = -1;
static uint32_t up_count, down_count; static const char *TAG="setup-gas";
static char wifi_ssid[33], wifi_pass[65], ota_pass[33];

#if CONFIG_IDF_TARGET_ESP32S3
/* Gamepad: X is the throttle, Y the brake; buttons 1 and 2 are paddle up/down. */
/* Keep the USB axis range within the positive signed 16-bit range Windows accepts. */
static const uint8_t hid_report_descriptor[] = {
  0x05,0x01,0x09,0x05,0xA1,0x01, 0x09,0x30,0x09,0x31,0x16,0x00,0x00,0x26,0xff,0x7f,0x75,0x10,0x95,0x02,0x81,0x02,
  0x05,0x09,0x19,0x01,0x29,0x02,0x15,0x00,0x25,0x01,0x75,0x01,0x95,0x02,0x81,0x02,0x75,0x06,0x95,0x01,0x81,0x03,0xC0
};

/* Espressif's stock descriptor covers CDC but not HID.  Supply the complete
   native-USB composite layout explicitly: CDC (interfaces 0/1) + gamepad (2). */
enum { ITF_CDC = 0, ITF_CDC_DATA, ITF_HID, ITF_COUNT };
enum { EP_CDC_NOTIF = 0x81, EP_CDC_OUT = 0x02, EP_CDC_IN = 0x82, EP_HID_IN = 0x83 };
#define USB_CONFIG_TOTAL_LEN (TUD_CONFIG_DESC_LEN + TUD_CDC_DESC_LEN + TUD_HID_DESC_LEN)
static const uint8_t usb_configuration_descriptor[] = {
  TUD_CONFIG_DESCRIPTOR(1, ITF_COUNT, 0, USB_CONFIG_TOTAL_LEN, 0, 100),
  TUD_CDC_DESCRIPTOR(ITF_CDC, 4, EP_CDC_NOTIF, 8, EP_CDC_OUT, EP_CDC_IN, 64),
  TUD_HID_DESCRIPTOR(ITF_HID, 0, HID_ITF_PROTOCOL_NONE, sizeof(hid_report_descriptor), EP_HID_IN, 16, 1),
};
uint8_t const *tud_hid_descriptor_report_cb(uint8_t instance) { (void)instance; return hid_report_descriptor; }
uint16_t tud_hid_get_report_cb(uint8_t i,uint8_t id,hid_report_type_t t,uint8_t*b,uint16_t n){(void)i;(void)id;(void)t;(void)b;(void)n;return 0;}
void tud_hid_set_report_cb(uint8_t i,uint8_t id,hid_report_type_t t,uint8_t const*b,uint16_t n){(void)i;(void)id;(void)t;(void)b;(void)n;}

#endif

static void load_settings(void) { nvs_handle_t h; size_t n=sizeof cfg; if(nvs_open("gas",NVS_READONLY,&h)==ESP_OK){ nvs_get_blob(h,"settings",&cfg,&n); nvs_close(h); } if(cfg.debounce<2||cfg.debounce>30) cfg.debounce=5; if(abs((int)cfg.adc_max-(int)cfg.adc_min)<GAS_MIN_SPAN) cfg.valid=0; }
static void save_settings(void) { nvs_handle_t h; if(nvs_open("gas",NVS_READWRITE,&h)==ESP_OK){nvs_set_blob(h,"settings",&cfg,sizeof cfg);nvs_commit(h);nvs_close(h);} }
static void load_brake(void) {
  nvs_handle_t h;
  size_t n = sizeof brake_cfg;
  if (nvs_open("gas", NVS_READONLY, &h) == ESP_OK) {
    if (nvs_get_blob(h, "brake", &brake_cfg, &n) != ESP_OK || n != sizeof brake_cfg) memset(&brake_cfg, 0, sizeof brake_cfg);
    nvs_close(h);
  }
  if (abs((int)brake_cfg.adc_max - (int)brake_cfg.adc_min) < BRAKE_MIN_SPAN) brake_cfg.valid = 0;
}
static void save_brake(void) {
  nvs_handle_t h;
  if (nvs_open("gas", NVS_READWRITE, &h) == ESP_OK) {
    nvs_set_blob(h, "brake", &brake_cfg, sizeof brake_cfg);
    nvs_commit(h);
    nvs_close(h);
  }
}
static void load_wifi(void) { nvs_handle_t h; size_t n; if(nvs_open("net",NVS_READONLY,&h)==ESP_OK){n=sizeof wifi_ssid;nvs_get_str(h,"ssid",wifi_ssid,&n);n=sizeof wifi_pass;nvs_get_str(h,"pass",wifi_pass,&n);n=sizeof ota_pass;nvs_get_str(h,"ota",ota_pass,&n);nvs_close(h);} }
static void save_wifi(void) { nvs_handle_t h; if(nvs_open("net",NVS_READWRITE,&h)==ESP_OK){nvs_set_str(h,"ssid",wifi_ssid);nvs_set_str(h,"pass",wifi_pass);nvs_set_str(h,"ota",ota_pass);nvs_commit(h);nvs_close(h);} }
static int read_adc(adc_channel_t channel, int samples) {
  int sum = 0;
  int count = 0;
  for (int i = 0; i < samples; i++) {
    int sample;
    if (adc_oneshot_read(adc, channel, &sample) == ESP_OK) {
      sum += sample;
      count++;
    }
  }
  return count ? sum / count : -1;
}

typedef struct { int q8, missed; } axis_filter_t;

/* Returns the filtered count, or -1 after ADC_FAILURE_LIMIT consecutive failures. */
static int filter_axis(axis_filter_t *f, int raw, int weight) {
  if (raw >= 0) {
    f->missed = 0;
    f->q8 = filter_q8(f->q8, raw, weight);
  } else if (f->missed < ADC_FAILURE_LIMIT) {
    f->missed++;
  }
  if (f->missed >= ADC_FAILURE_LIMIT) {
    f->q8 = 0;
    return -1;
  }
  return (f->q8 + 128) / 256;
}
static void reply(const char *s) {
#if CONFIG_IDF_TARGET_ESP32S3
  tud_cdc_write(s, strlen(s));
  tud_cdc_write_flush();
#else
  uart_write_bytes(UART_NUM_0, s, strlen(s));
#endif
}
static void command(char *s) {
  int raw=atomic_load(&adc_raw); char o[180];
  if(!strcmp(s,"ID?")) {
#if CONFIG_IDF_TARGET_ESP32S3
    reply("SETUP-GAS," GAS_FIRMWARE_VERSION "\r\n");
#else
    reply("SETUP-GAS," GAS_FIRMWARE_VERSION ",UART\r\n");
#endif
  }
  else if(!strcmp(s,"GET")){snprintf(o,sizeof o,"OK ADC=%d GAS=%u CAL=%u MIN=%u MAX=%u DEBOUNCE=%u SAVED=%u UP=%lu DOWN=%lu BTN=%u\r\n",raw,report.x,cfg.valid,cfg.adc_min,cfg.adc_max,cfg.debounce,cfg.debounce,(unsigned long)up_count,(unsigned long)down_count,(unsigned)report.buttons);reply(o);}
  /* Short line for the 50 Hz bridge. GET is kept unchanged for GasSetup 1.0.0. */
  else if (!strcmp(s, "STATE")) {
    snprintf(o, sizeof o, "STATE %d %u %u %d %u %u %u %lu %lu %u\r\n",
             raw, report.x, cfg.valid, atomic_load(&brake_raw), report.y, brake_cfg.valid,
             cfg.debounce, (unsigned long)up_count, (unsigned long)down_count, (unsigned)report.buttons);
    reply(o);
  }
  else if (!strcmp(s, "BRAKE?")) {
    snprintf(o, sizeof o, "OK BRAKE ADC=%d VALUE=%u CAL=%u MIN=%u MAX=%u\r\n",
             atomic_load(&brake_raw), report.y, brake_cfg.valid, brake_cfg.adc_min, brake_cfg.adc_max);
    reply(o);
  }
  else if (!strcmp(s, "BRAKE ZERO") || !strcmp(s, "BRAKE FULL")) {
    int value = atomic_load(&brake_raw);
    if (value < 0) { reply("ERR ADC FRENO NON DISPONIBILE\r\n"); return; }
    if (!strcmp(s, "BRAKE ZERO")) { brake_cfg.adc_min = value; reply("OK FRENO ZERO ACQUISITO\r\n"); }
    else { brake_cfg.adc_max = value; reply("OK FRENO FULL ACQUISITO\r\n"); }
  }
  else if (!strcmp(s, "BRAKE SAVE")) {
    brake_cfg.valid = abs((int)brake_cfg.adc_max - (int)brake_cfg.adc_min) >= BRAKE_MIN_SPAN;
    if (brake_cfg.valid) { save_brake(); reply("OK CALIBRAZIONE FRENO SALVATA\r\n"); }
    else reply("ERR FRENO: INTERVALLO TROPPO PICCOLO\r\n");
  }
  else if (!strcmp(s, "BRAKE CLEAR")) { brake_cfg.valid = 0; save_brake(); reply("OK CALIBRAZIONE FRENO CANCELLATA\r\n"); }
  else if(!strcmp(s,"CAL ZERO")){
    if(raw<0){reply("ERR ADC NON DISPONIBILE\r\n");return;}
    cfg.adc_min=raw;reply("OK ZERO ACQUISITO\r\n");
  }
  else if(!strcmp(s,"CAL FULL")){
    if(raw<0){reply("ERR ADC NON DISPONIBILE\r\n");return;}
    cfg.adc_max=raw;reply("OK FULL ACQUISITO\r\n");
  }
  else if(!strcmp(s,"CAL SAVE")){cfg.valid=(abs((int)cfg.adc_max-(int)cfg.adc_min)>=GAS_MIN_SPAN);if(cfg.valid){save_settings();reply("OK CALIBRAZIONE SALVATA\r\n");}else reply("ERR INTERVALLO TROPPO PICCOLO\r\n");}
  else if(!strcmp(s,"CAL CLEAR")){cfg.valid=0;save_settings();reply("OK CALIBRAZIONE CANCELLATA\r\n");}
  else if(!strncmp(s,"DEBOUNCE ",9)){int d=atoi(s+9);if(d>=2&&d<=30){cfg.debounce=d;reply("OK FILTRO ATTIVO\r\n");}else reply("ERR DEBOUNCE 2..30\r\n");}
  else if(!strcmp(s,"DEBOUNCE SAVE")){save_settings();reply("OK FILTRO SALVATO\r\n");}
  else if(!strcmp(s,"COUNTERS CLEAR")){up_count=down_count=0;reply("OK CONTATORI AZZERATI\r\n");}
  else if(!strncmp(s,"WIFI SSID ",10)){strlcpy(wifi_ssid,s+10,sizeof wifi_ssid);reply("OK SSID IN RAM\r\n");}
  else if(!strncmp(s,"WIFI PASS ",10)){strlcpy(wifi_pass,s+10,sizeof wifi_pass);reply("OK PASSWORD IN RAM\r\n");}
  else if(!strncmp(s,"OTA PASS ",9)){strlcpy(ota_pass,s+9,sizeof ota_pass);reply("OK PASSWORD OTA IN RAM\r\n");}
  else if(!strcmp(s,"WIFI SAVE")){save_wifi();reply("OK RETE SALVATA; RIAVVIA\r\n");}
  else reply("ERR COMANDO: ID? GET STATE BRAKE? CAL|BRAKE ZERO|FULL|SAVE|CLEAR DEBOUNCE n|SAVE COUNTERS CLEAR\r\n");
}
static esp_err_t ota_handler(httpd_req_t *r) { char auth[128]={0}, expected[100], decoded[80]={0}; size_t n=httpd_req_get_hdr_value_len(r,"Authorization"), out=0; if(n>=sizeof auth || httpd_req_get_hdr_value_str(r,"Authorization",auth,sizeof auth)!=ESP_OK) return httpd_resp_send_err(r,HTTPD_401_UNAUTHORIZED,"auth richiesta"); snprintf(expected,sizeof expected,"gas:%s",ota_pass); if(!ota_pass[0] || strncmp(auth,"Basic ",6)||mbedtls_base64_decode((unsigned char*)decoded,sizeof decoded,&out,(const unsigned char*)auth+6,strlen(auth+6))||out!=strlen(expected)||memcmp(decoded,expected,out)) return httpd_resp_send_err(r,HTTPD_401_UNAUTHORIZED,"auth errata");
  const esp_partition_t *next=esp_ota_get_next_update_partition(NULL); esp_ota_handle_t h; if(esp_ota_begin(next,OTA_SIZE_UNKNOWN,&h)!=ESP_OK)return httpd_resp_send_err(r,HTTPD_500_INTERNAL_SERVER_ERROR,"slot OTA"); char buf[1024]; int left=r->content_len; while(left){int got=httpd_req_recv(r,buf,left>sizeof buf?sizeof buf:left);if(got<=0){esp_ota_abort(h);return httpd_resp_send_err(r,HTTPD_500_INTERNAL_SERVER_ERROR,"upload interrotto");}if(esp_ota_write(h,buf,got)!=ESP_OK){esp_ota_abort(h);return httpd_resp_send_err(r,HTTPD_500_INTERNAL_SERVER_ERROR,"scrittura");}left-=got;} if(esp_ota_end(h)!=ESP_OK||esp_ota_set_boot_partition(next)!=ESP_OK)return httpd_resp_send_err(r,HTTPD_500_INTERNAL_SERVER_ERROR,"immagine non valida"); httpd_resp_sendstr(r,"OK; riavvio nello slot inattivo\n");vTaskDelay(pdMS_TO_TICKS(300));esp_restart();return ESP_OK; }
static esp_err_t version_handler(httpd_req_t *r) { return httpd_resp_sendstr(r,GAS_FIRMWARE_VERSION); }
static void wifi_ota_start(void) { if(!wifi_ssid[0]) return; esp_netif_init();esp_event_loop_create_default();esp_netif_create_default_wifi_sta();wifi_init_config_t wi=WIFI_INIT_CONFIG_DEFAULT();esp_wifi_init(&wi);wifi_config_t c={0};strlcpy((char*)c.sta.ssid,wifi_ssid,sizeof c.sta.ssid);strlcpy((char*)c.sta.password,wifi_pass,sizeof c.sta.password);esp_wifi_set_mode(WIFI_MODE_STA);esp_wifi_set_config(WIFI_IF_STA,&c);esp_wifi_start();esp_wifi_connect();httpd_config_t hc=HTTPD_DEFAULT_CONFIG();httpd_handle_t server; if(httpd_start(&server,&hc)==ESP_OK){httpd_uri_t u={.uri="/update",.method=HTTP_POST,.handler=ota_handler};httpd_uri_t v={.uri="/version",.method=HTTP_GET,.handler=version_handler};httpd_register_uri_handler(server,&u);httpd_register_uri_handler(server,&v);} }
/* Read bounded batches so incoming commands cannot starve the input task. */
static void serial_task(void *arg) {
  (void)arg;
  char line[80];
  size_t length = 0;
  bool overflow = false;
#if CONFIG_IDF_TARGET_ESP32S3
  bool announced = false;
#endif
  while (1) {
#if CONFIG_IDF_TARGET_ESP32S3
    if (!announced && tud_mounted()) {
      reply("SETUP-GAS CDC PRONTA\r\n");
      announced = true;
    }
#endif
    for (int i = 0; i < 128; i++) {
      uint8_t byte;
#if CONFIG_IDF_TARGET_ESP32S3
      if (!tud_cdc_available() || tud_cdc_read(&byte, 1) != 1) break;
#else
      if (uart_read_bytes(UART_NUM_0, &byte, 1, 0) != 1) break;
#endif
      if (byte == '\r' || byte == '\n') {
        if (length && !overflow) {
          line[length] = 0;
          command(line);
        }
        length = 0;
        overflow = false;
      } else if (length < sizeof line - 1) {
        line[length++] = byte;
      } else {
        overflow = true;
      }
    }
    vTaskDelay(pdMS_TO_TICKS(2));
  }
}
static void input_task(void *arg) {
 (void)arg;
 uint8_t stable[2]={1,1}, last[2]={1,1}, ticks[2]={0,0};
 axis_filter_t gas = {0}, brake = {0};
 while (1) {
  int raw = read_adc(POT_ADC_CHANNEL, 4);
  atomic_store(&adc_raw, raw);
  int value = filter_axis(&gas, raw, 8);
  report.x = cfg.valid && value >= 0 ? axis_value(value, cfg.adc_min, cfg.adc_max, GAS_MIN_SPAN, 0) : 0;
  /* The brake uses a tenth of the pot travel: average more to keep it still. */
  raw = read_adc(BRAKE_ADC_CHANNEL, 8);
  atomic_store(&brake_raw, raw);
  value = filter_axis(&brake, raw, 16);
  report.y = brake_cfg.valid && value >= 0
      ? axis_value(value, brake_cfg.adc_min, brake_cfg.adc_max, BRAKE_MIN_SPAN, BRAKE_DEADZONE_PERCENT) : 0;
 uint8_t pins[2]={gpio_get_level(UP_GPIO),gpio_get_level(DOWN_GPIO)};for(int i=0;i<2;i++){if(pins[i]!=last[i]){last[i]=pins[i];ticks[i]=0;}else if(ticks[i]<cfg.debounce)ticks[i]++;if(ticks[i]==cfg.debounce&&stable[i]!=pins[i]){stable[i]=pins[i];if(!stable[i]){if(i)down_count++;else up_count++;}}} report.buttons=(!stable[0])|((!stable[1])<<1);
#if CONFIG_IDF_TARGET_ESP32S3
  if (tud_hid_ready()) {
    game_report_t usb_report = { .x = report.x >> 1, .y = report.y >> 1, .buttons = report.buttons };
    tud_hid_report(0, &usb_report, sizeof usb_report);
  }
#endif
  vTaskDelay(pdMS_TO_TICKS(1));
 }
}
void app_main(void) {
 ESP_ERROR_CHECK(nvs_flash_init()); load_settings();load_brake();load_wifi(); gpio_config_t io={.pin_bit_mask=(1ULL<<UP_GPIO)|(1ULL<<DOWN_GPIO),.mode=GPIO_MODE_INPUT,.pull_up_en=1};gpio_config(&io);
 adc_oneshot_unit_init_cfg_t u={.unit_id=ADC_UNIT_1};adc_oneshot_new_unit(&u,&adc);adc_oneshot_chan_cfg_t ac={.atten=ADC_ATTEN_DB_12,.bitwidth=ADC_BITWIDTH_DEFAULT};ESP_ERROR_CHECK(adc_oneshot_config_channel(adc,POT_ADC_CHANNEL,&ac));ESP_ERROR_CHECK(adc_oneshot_config_channel(adc,BRAKE_ADC_CHANNEL,&ac));
#if CONFIG_IDF_TARGET_ESP32S3
 tinyusb_config_t usb={.configuration_descriptor=usb_configuration_descriptor};ESP_ERROR_CHECK(tinyusb_driver_install(&usb));
#else
 const uart_config_t uart = {
   .baud_rate = 115200, .data_bits = UART_DATA_8_BITS, .parity = UART_PARITY_DISABLE,
   .stop_bits = UART_STOP_BITS_1, .flow_ctrl = UART_HW_FLOWCTRL_DISABLE,
   .source_clk = UART_SCLK_DEFAULT,
 };
 ESP_ERROR_CHECK(uart_param_config(UART_NUM_0, &uart));
 ESP_ERROR_CHECK(uart_set_pin(UART_NUM_0, GPIO_NUM_1, GPIO_NUM_3, UART_PIN_NO_CHANGE, UART_PIN_NO_CHANGE));
 ESP_ERROR_CHECK(uart_driver_install(UART_NUM_0, 1024, 512, 0, NULL, 0));
#endif
 ESP_LOGI(TAG,"%s ready; boot partition validated",GAS_FIRMWARE_VERSION); esp_ota_mark_app_valid_cancel_rollback(); wifi_ota_start(); xTaskCreate(serial_task,"serial",4096,NULL,11,NULL);xTaskCreate(input_task,"input",4096,NULL,10,NULL);
}
