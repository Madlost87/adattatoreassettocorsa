# Prossimi passi

Punto della situazione al 17 dicembre 2026. Da riprendere in quest'ordine.

## 1. Cablaggio

- [x] Fili collegati sulla leva secondo lo [schema](hardware/cablaggio/schema_dall_alto.png) (17 dicembre 2026):
  tre WAGO da 3: 3V3 dei potenziometri; GND dei potenziometri al GND accanto al 3V3; GND dei pulsanti al GND accanto a VIN.
  Gas su D34, freno su D35, marcia su su D25, marcia giù su D26. Potenziometri **B10K**.
- [ ] Condensatori da 100 nF vicino alla scheda: D34–GND e D35–GND (se non già messi).
- [ ] Col tester, USB staccata: 3V3 e GND **non** devono essere in corto, niente su VIN.

## 2. Prima accensione su Windows

Si fa dal PC Windows aprendo la repo con Claude Code e chiedendo «fammi partire tutto»: la procedura completa è in
[CLAUDE.md](CLAUDE.md). In breve:

- [x] Python, .NET 8 SDK e vJoy 2.2.2.0 installati; `pip install -r firmware/scripts/requirements.txt`.
- [x] Vecchio GasSetup chiuso (tiene occupata la porta COM).
- [x] `python firmware/scripts/scheda_v1.py stato`: la scheda risponde (COM3).
- [x] `python firmware/scripts/scheda_v1.py carica`: firmware 1.1.0 caricato (fa da solo il backup della scheda).
- [x] `python firmware/scripts/scheda_v1.py test --secondi 30`: gas, freno e pulsanti rispondono, valori stabili.
  Se qualcosa va storto: `python firmware/scripts/scheda_v1.py ripristina`.
- [x] GasSetup 1.1.0 compilato (`dotnet publish app/GasSetup/GasSetup.csproj -c Release -p:SelfContained=false`),
  con `vJoyInterface.dll` accanto.
- [x] In «Configure vJoy», dispositivo 1: assi X e Y, almeno 2 pulsanti (già così: X, Y, Z e 8 pulsanti).
- [x] Gas e freno calibrati e salvati sull'ESP32 (17 dicembre 2026).
- [x] Comandi assegnati in Assetto Corsa; prova in pista (17 dicembre 2026).
- [x] Avvio automatico: collegamento «GasSetup 1.1.0» con `--port COM3` in `shell:startup` e sul desktop.
- [ ] Log di GasSetup (quando e perché si chiude o perde la scheda), per capire subito un eventuale nuovo blocco.

## 3. Montaggio nella leva

- [x] Potenziometro del freno rimontato con la leva rilasciata a metà corsa, lontano da 0 e 4095.
- [x] Calibrazione rifatta dopo il montaggio.
- [ ] Ricontrollare la calibrazione quando la leva v3 stampata sostituisce quella attuale.

## 4. Installazione semplice per tutti

Obiettivo: chi scarica la repo collega la scheda, avvia un solo `Setup.exe`, calibra e gioca.

- [ ] GasSetup trova da solo la porta COM e usa la DLL installata con vJoy.
- [ ] `Setup.exe` installa l'app, avvia l'installazione di vJoy, attiva gli assi X e Y e offre l'avvio automatico.
- [ ] Calibrazione guidata passo per passo.
- [ ] GitHub Actions compila firmware e `Setup.exe` e li pubblica in una Release.

## 5. Firmware dal browser e guida

- [ ] Pagina web che carica il firmware con un clic (Chrome o Edge).
- [ ] Guida per chi parte da zero, con lo schema 3D. Consigliare la ESP32-S3 a chi deve ancora comprare la scheda:
  fa da gamepad USB, senza vJoy e senza app aperta durante il gioco.
- [ ] Scegliere una licenza per la repo.
