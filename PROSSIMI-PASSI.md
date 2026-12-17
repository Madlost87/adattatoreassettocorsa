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

- [ ] Python, .NET 8 SDK e vJoy 2.2.2.0 installati; `pip install -r firmware/scripts/requirements.txt`.
- [ ] Vecchio GasSetup chiuso (tiene occupata la porta COM).
- [ ] `python firmware/scripts/scheda_v1.py stato`: la scheda risponde.
- [ ] `python firmware/scripts/scheda_v1.py carica`: firmware 1.1.0 caricato (fa da solo il backup della scheda).
- [ ] `python firmware/scripts/scheda_v1.py test --secondi 30`: gas, freno e pulsanti rispondono, valori stabili.
  Se qualcosa va storto: `python firmware/scripts/scheda_v1.py ripristina`.
- [ ] GasSetup 1.1.0 compilato (`dotnet publish app/GasSetup/GasSetup.csproj -c Release`), con `vJoyInterface.dll` accanto.
- [ ] In «Configure vJoy», dispositivo 1: assi X e Y, 2 pulsanti.
- [ ] Gas e freno calibrati e salvati sull'ESP32; comandi assegnati in Assetto Corsa; prova in pista.
- [ ] Collegamento dell'avvio automatico aggiornato, se usato.

## 3. Montaggio nella leva

- [ ] Montare tenendo la corsa dei potenziometri lontana dai loro estremi.
- [ ] Rifare la calibrazione.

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
