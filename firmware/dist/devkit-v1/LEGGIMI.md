# Firmware 1.1.0 per ESP32 DevKit V1 (gas + freno)

Compilato da `firmware/src/main.c` con `pio run -e esp32-wroom-32`. Non contiene credenziali: il Wi-Fi si salva sulla
scheda, non nel firmware. Controllo: `SHA256SUMS`.

| File | Indirizzo | Quando |
|---|---|---|
| `firmware.bin` | `0x20000` | sempre: `python firmware/scripts/scheda_v1.py carica` scrive solo questo |
| `bootloader.bin` | `0x1000` | solo su una scheda nuova |
| `partitions.bin` | `0x8000` | solo su una scheda nuova |
| `ota_data_initial.bin` | `0xf000` | solo su una scheda nuova |
