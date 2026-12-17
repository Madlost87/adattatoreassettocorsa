# SETUP GAS: freno, acceleratore e cambio a mano per Assetto Corsa

**Freno, gas e cambio in una mano sola.** Un controller per Assetto Corsa progettato da zero: si stampa in 3D, si monta con
viteria comune e si collega al PC con un ESP32.

![La leva v2](hardware/immagini/leva_v2.jpg)

## La leva v2

<img src="hardware/immagini/leva_v2_movimento.gif" alt="Gas e freno in movimento" width="480">

- **Gas:** si ruota la manopola con il pollice nell'anello, 0–40°.
- **Freno:** si spinge la leva in avanti, 0–30°.
- **Cambio:** due pulsanti arcade, uno per il mignolo e uno sul dorso della mano.
- **Ritorno con ammortizzatori veri:** due coilover da auto RC 1/10, uno per il gas e uno per il freno.
- **Rotazioni su cuscinetti:** quattro 608, quelli degli skateboard.
- **Pochi pezzi:** 12 parti stampate e un telaio unico da avvitare al banco.

![Vista posteriore con i due ammortizzatori](hardware/immagini/leva_v2_retro.jpg)

*Immagini generate dal modello Blender, non foto: i colori sono indicativi.*
Modello, STL e lista dei pezzi: [hardware/](hardware/README.md).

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

![Schema di cablaggio](hardware/cablaggio/schema_dall_alto.png)

I lati dei potenziometri vanno a **3V3** e al **GND accanto al 3V3** (mai a VIN, che porta 5 V); l'altro capo dei pulsanti va
all'altro GND, quello accanto a VIN. I due gruppi hanno ciascuno il suo WAGO da 3.

## Stato del progetto (15 dicembre 2026)

| Parte | Stato |
|---|---|
| Meccanica v2 | modello finito, 0 collisioni nel controllo automatico, STL pronti; montaggio ancora da provare |
| Cablaggio | fatto sulla leva (17 dicembre 2026), schema 3D con pin controllati contro il firmware |
| Firmware 1.0.0 (solo gas) | funzionante sulla DevKit V1 |
| Firmware 1.1.0 (gas + freno) | compilato (anche in `firmware/dist/devkit-v1/`), **non ancora provato sulla scheda** |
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
2. **Collegare i fili** seguendo lo [schema](hardware/cablaggio/schema_dall_alto.png), con l'USB staccata.
3. **Caricare il firmware** già compilato, da Windows o da Linux (fa prima il backup della scheda):

   ```bash
   python -m pip install -r firmware/scripts/requirements.txt
   python firmware/scripts/scheda_v1.py carica
   ```

   Per ricompilarlo: `pio run -e esp32-wroom-32` nella cartella `firmware`. Primo caricamento su una scheda nuova:
   indirizzi in [docs/devkit-v1.md](docs/devkit-v1.md). Con Claude Code basta chiedere «fammi partire tutto»:
   la procedura è in [CLAUDE.md](CLAUDE.md).
4. **Su Windows** installare vJoy (dispositivo 1 con assi X e Y e 2 pulsanti) e GasSetup, poi calibrare gas e freno.
5. **In Assetto Corsa** assegnare X al gas, Y al freno e i pulsanti 1 e 2 alle marce. GasSetup resta aperto mentre si gioca.

Un Setup automatico per Windows e il caricamento del firmware dal browser sono previsti, vedi
[PROSSIMI-PASSI.md](PROSSIMI-PASSI.md).
