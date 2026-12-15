# SETUP GAS: freno, acceleratore e cambio a mano per Assetto Corsa

Un joystick costruito da zero per guidare con una mano sola: **si spinge** la leva per frenare, **si ruota** la manopola per
accelerare e due pulsanti arcade cambiano marcia. Qui ci sono i pezzi da stampare in 3D, il cablaggio, il firmware
dell'ESP32 e l'app per Windows.

![Schema di cablaggio](hardware/cablaggio/schema_dall_alto.png)

## Come funziona

```text
2 potenziometri + 2 pulsanti → ESP32 DevKit V1 → cavo USB (seriale) → GasSetup.exe → vJoy → Assetto Corsa
```

| Comando | Movimento | Pin ESP32 | Nel gioco |
|---|---|---|---|
| Acceleratore | rotazione della manopola, 0–40° | GPIO34 | asse X |
| Freno | spinta della leva, 0–30° | GPIO35 | asse Y |
| Marcia su | pulsante 1 | GPIO25 | pulsante 1 |
| Marcia giù | pulsante 2 | GPIO26 | pulsante 2 |

I lati dei potenziometri vanno a **3V3** e **GND** (mai a VIN, che porta 5 V), l'altro capo dei pulsanti a GND.

## Stato del progetto (15 dicembre 2026)

| Parte | Stato |
|---|---|
| Meccanica v2 | modello finito, 0 collisioni nel controllo automatico, STL pronti; montaggio ancora da provare |
| Cablaggio | schema 3D pronto, pin controllati contro il firmware |
| Firmware 1.0.0 (solo gas) | funzionante sulla DevKit V1 |
| Firmware 1.1.0 (gas + freno) | compilato, **non ancora provato sulla scheda** |
| GasSetup 1.1.0 | compilato, **non ancora provato su Windows** |

Cosa fare adesso: [PROSSIMI-PASSI.md](PROSSIMI-PASSI.md).

## Cosa c'è nella repo

| Cartella | Contenuto |
|---|---|
| [hardware/](hardware/README.md) | meccanica in Blender, STL, lista dei pezzi, cablaggio 3D |
| [hardware/cablaggio/](hardware/cablaggio/) | immagini dello schema di collegamento |
| [firmware/](firmware/) | programma dell'ESP32 (PlatformIO, ESP-IDF) |
| [app/](app/) | GasSetup, l'app Windows per calibrare e far vedere il joystick al gioco (.NET 8) |
| [docs/devkit-v1.md](docs/devkit-v1.md) | guida alla DevKit V1: build, vJoy, calibrazione, avvio automatico |
| [docs/esp32-s3.md](docs/esp32-s3.md) | variante ESP32-S3 con USB nativo, non in uso al momento |
| [openspec/](openspec/) | specifica iniziale di novembre, superata dal progetto attuale |

## Costruirlo

1. **Stampare e montare** i pezzi: [hardware/README.md](hardware/README.md).
2. **Collegare i fili** seguendo lo schema qui sopra, con l'USB staccata.
3. **Compilare e caricare il firmware:**

   ```bash
   cd firmware
   pio run -e esp32-wroom-32
   ```

   Primo caricamento su una scheda nuova: indirizzi in [docs/devkit-v1.md](docs/devkit-v1.md).
4. **Su Windows** installare vJoy (dispositivo 1 con assi X e Y e 2 pulsanti) e GasSetup, poi calibrare gas e freno.
5. **In Assetto Corsa** assegnare X al gas, Y al freno e i pulsanti 1 e 2 alle marce. GasSetup resta aperto mentre si gioca.

Un Setup automatico per Windows e il caricamento del firmware dal browser sono previsti, vedi
[PROSSIMI-PASSI.md](PROSSIMI-PASSI.md).
