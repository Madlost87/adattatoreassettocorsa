# Istruzioni per Claude Code

Rispondi in **italiano**, con parole semplici: l'utente costruisce e prova, non è uno sviluppatore Windows.

## Il progetto

Joystick per Assetto Corsa da usare con una mano: si **spinge** la leva per frenare (0–30°), si **ruota** la manopola per
accelerare (0–40°), due pulsanti arcade cambiano marcia.

```text
2 potenziometri B10K + 2 pulsanti → ESP32 DevKit V1 → USB seriale (CP210x) → GasSetup.exe → vJoy → Assetto Corsa
```

| Comando | Pin ESP32 | vJoy, dispositivo 1 |
|---|---|---|
| Gas (centrale del potenziometro) | GPIO34 | asse X |
| Freno (centrale del potenziometro) | GPIO35 | asse Y |
| Marcia su | GPIO25 | pulsante 1 |
| Marcia giù | GPIO26 | pulsante 2 |

Cablaggio ([schema](hardware/cablaggio/schema_dall_alto.png)): 3V3 ai due potenziometri con un WAGO; GND dei potenziometri
al GND **accanto al 3V3**; GND dei pulsanti all'altro GND, **accanto a VIN**. Ognuno ha il suo WAGO da 3.

## Stato al 17 dicembre 2026

- **Cablaggio sulla leva: finito** dall'utente.
- Sul PC Windows: Python 3.12, .NET 8 SDK (8.0.428) e i requisiti di `firmware/scripts/` installati; vJoy già presente,
  dispositivo 1 con assi X, Y, Z e 8 pulsanti.
- Sulla scheda c'è il **firmware 1.1.0** (gas + freno), caricato e verificato il 17 dicembre 2026. Il backup completo
  della scheda col firmware 1.0.0 è in `firmware/backup/` (solo sul PC, mai su Git).
- **GasSetup 1.1.0** compilato sul PC e funzionante con vJoy: gas e freno calibrati e salvati sull'ESP32.
  Compilato con `-p:SelfContained=false` (exe da circa 270 KB, usa il .NET 8 installato) invece dei 150 MB autonomi.
- Il potenziometro del freno va montato con la leva rilasciata a metà corsa (circa 2000 ADC): se a riposo legge vicino
  a 0 o 4095 la leva lo porta fuori scala e la calibrazione dà «intervallo troppo piccolo».
- Provato in Assetto Corsa: gas, freno e marce funzionano. Una volta si è bloccato tutto perché GasSetup si era chiuso
  (nessun crash, nessuno scollegamento USB): era stato avviato dalla sessione di Claude, che può chiuderlo con sé.
- **Avvio automatico attivo**: collegamento «GasSetup 1.1.0» in `shell:startup` e sul desktop, con `--port COM3`
  (parte ridotto a icona e si riconnette da solo). Il vecchio GasSetup 1.0.0 resta nella cartella del vecchio lavoro.

## «Fammi partire tutto»: la procedura su Windows

Fai un passo alla volta, di' all'utente cosa stai facendo e fermati se qualcosa non torna. Spunta i passi fatti in
[PROSSIMI-PASSI.md](PROSSIMI-PASSI.md).

1. **Programmi necessari.** Controlla prima cosa c'è già (`python --version`, `dotnet --list-sdks`,
   `Test-Path "C:\Program Files\vJoy\x64\vJoyInterface.dll"`). Installa solo quello che manca e solo dopo il sì
   dell'utente: Python 3 (`winget install Python.Python.3.12`), .NET 8 SDK (`winget install Microsoft.DotNet.SDK.8`),
   vJoy 2.2.2.0 (installer da https://github.com/BrunnerInnovation/vJoy/releases, lo lancia l'utente: chiede i permessi
   di amministratore). Poi `python -m pip install -r firmware/scripts/requirements.txt`.
2. **Liberare la porta.** Il vecchio GasSetup tiene occupata la COM: chiedi all'utente di chiuderlo
   (`Get-Process GasSetup -ErrorAction SilentlyContinue`).
3. **Trovare la scheda.** `python firmware/scripts/scheda_v1.py porte`, poi `python firmware/scripts/scheda_v1.py stato`.
   Deve rispondere `SETUP-GAS,1.0.0,UART`. Nessuna porta → cavo USB solo ricarica o manca il driver CP210x
   (Silicon Labs «CP210x Universal Windows Driver»).
4. **Caricare il firmware 1.1.0.** Chiedi un **sì esplicito** all'utente in chat, poi
   `python firmware/scripts/scheda_v1.py carica --si`. Lo script fa da solo il backup completo della scheda se non ne
   trova uno (circa un minuto, in `firmware/backup/`), poi scrive solo l'applicazione: calibrazione del gas e Wi-Fi
   restano. Alla fine `stato` deve mostrare `SETUP-GAS,1.1.0,UART`.
5. **Provare i sensori.** Lancia `python firmware/scripts/scheda_v1.py test --secondi 30` e chiedi all'utente di muovere
   gas e freno da un estremo all'altro e di premere i due pulsanti. Servono: gas almeno 300 conteggi di escursione,
   freno almeno 200, tutti e due i pulsanti visti; a comandi fermi i valori non devono saltare quando si premono i pulsanti.
   Valori fermi a 0 o 4095 → filo del centrale o del 3V3/GND staccato. Pulsante mai visto → filo su D25/D26 o GND pulsanti.
6. **Compilare GasSetup 1.1.0.** `dotnet publish app/GasSetup/GasSetup.csproj -c Release`. L'eseguibile esce in
   `app/GasSetup/bin/Release/net8.0-windows/win-x64/publish/GasSetup.exe`. Chiedi all'utente dove sta il vecchio
   GasSetup: rinomina il vecchio in `GasSetup-1.0.0.exe`, copia lì il nuovo e accanto metti `vJoyInterface.dll`
   (quella della cartella vecchia o `C:\Program Files\vJoy\x64\vJoyInterface.dll`).
7. **vJoy.** In «Configure vJoy», dispositivo 1: assi **X e Y**, **2 pulsanti**, Apply. Lo fa l'utente; guidalo tu.
8. **Calibrare.** In GasSetup: porta COM → Connetti. Calibrazione gas: a riposo «Imposta 0%», manopola a fondo
   «Imposta 100%», «Salva sull'ESP32». Stessa cosa nella calibrazione freno. Vanno bene entrambi i versi di rotazione.
9. **Avvio automatico.** Se esiste il collegamento in `shell:startup`, deve puntare al nuovo exe con `--port COMx`
   (la porta vista al passo 3). Dettagli in [docs/devkit-v1.md](docs/devkit-v1.md).
10. **Assetto Corsa.** Comandi: gas = asse X di vJoy, freno = asse Y, marcia su = pulsante 1, marcia giù = pulsante 2.
    GasSetup resta aperto (anche ridotto a icona) mentre si gioca.

Se il firmware nuovo dà problemi: `python firmware/scripts/scheda_v1.py ripristina` rimette la scheda com'era, usando il
backup di questa scheda. Chiedi prima il sì all'utente.

## Regole

- **Mai scrivere sulla scheda** (carica, ripristina, esptool) senza un sì esplicito dell'utente in chat.
- **Mai avviare GasSetup dalla shell di Claude** (`Start-Process` e simili): può chiudersi insieme alla sessione e
  bloccare il gioco. Lo avvia l'utente (desktop o avvio automatico); se serve davvero, staccalo con
  `Invoke-CimMethod Win32_Process Create`. Prima di leggere la scheda dalla COM, GasSetup va chiuso: tiene la porta.
- La repo su GitHub è **pubblica**. Mai su Git: `firmware/backup/` (contiene il Wi-Fi salvato sulla scheda),
  `release/`, `app/**/bin/`, `hardware/stl/*/piatto_*.stl`, password, indirizzi IP, dati personali.
- Commit e push solo quando l'utente lo chiede. Dopo le prove riuscite aggiorna [PROSSIMI-PASSI.md](PROSSIMI-PASSI.md) e la
  tabella «Stato del progetto» nel [README](README.md), poi proponi il commit.
- Cambia solo i pezzi che l'utente nomina: molti sono già stampati.

## Dove sono le cose

| Cosa | Dove |
|---|---|
| Firmware (ESP-IDF con PlatformIO, `pio run -e esp32-wroom-32`) | [firmware/](firmware/), sorgente in `firmware/src/main.c` |
| Firmware già compilato per la DevKit V1 | [firmware/dist/devkit-v1/](firmware/dist/devkit-v1/) |
| Script della scheda (Windows e Linux) | [firmware/scripts/scheda_v1.py](firmware/scripts/scheda_v1.py) |
| App Windows GasSetup (.NET 8, WinForms) | [app/GasSetup/](app/GasSetup/) |
| Comandi seriali, vJoy, avvio automatico | [docs/devkit-v1.md](docs/devkit-v1.md) |
| Meccanica: leva v2 e leva v3 (il disegno più recente, STL pronti) | [hardware/](hardware/README.md), [v3](hardware/v3-tolleranze-e-montaggio.md) |
| Foglio e video della v3 per chi non conosce il progetto | [hardware/presentazione/](hardware/presentazione/) |
| Cosa resta da fare | [PROSSIMI-PASSI.md](PROSSIMI-PASSI.md) |
