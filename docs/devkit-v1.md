# ESP32 DevKit V1 (ESP32 classico, CP210x, 4 MB)

Il target `esp32-wroom-32` usa il connettore USB della scheda per il protocollo
seriale e GasSetup per la calibrazione e il joystick virtuale. Il target
`esp32-s3-supermini` continua a usare USB HID + CDC direttamente.

| Collegamento | ESP32 classico |
|---|---|
| Centrale del potenziometro gas | GPIO34 (ADC1) |
| Centrale del potenziometro freno | GPIO35 (ADC1), dal firmware 1.1.0 |
| Laterali dei due potenziometri | 3V3 e il GND accanto al 3V3 (mai VIN/5V) |
| Marcia su, contatto NO | GPIO25 |
| Marcia giù, contatto NO | GPIO26 |
| COM dei due pulsanti | il GND accanto a VIN |

Compilazione con `pio run -e esp32-wroom-32` dalla directory `firmware`.
Il target usa la tabella a due slot OTA da 4 MB e UART0 a 115200 8N1.
Il primo flash scrive bootloader a `0x1000`, tabella a `0x8000`, dati OTA
iniziali a `0xf000` e applicazione a `0x20000`. Selezionare la porta
soltanto dopo aver verificato che appartiene alla nuova scheda.

In Windows, GasSetup riconosce la risposta `SETUP-GAS,<versione>,UART` e usa
vJoy 2.2.2.0, dispositivo 1, asse X e pulsanti 1/2. Tenere l'app connessa
durante il gioco. Può restare ridotta a icona. Il pacchetto dell'app usa
la DLL x64 dello SDK vJoy nella stessa cartella dell'eseguibile.
Il driver va installato separatamente.

Per calibrare, acquisire il riposo e il massimo reali con **Imposta 0%** e
**Imposta 100%**, poi premere **Salva sull'ESP32**. Per il gioco assegnare X
al gas, pulsante 1 a marcia su e pulsante 2 a marcia giù. Il ponte azzera
l'asse e rilascia i tasti dopo 150 ms senza campioni validi o quando si
disconnette. Il campo seriale `BTN` è una maschera: 1 = su, 2 = giù.

L'OTA Wi-Fi usa la stessa configurazione del SuperMini. Impostare credenziali
e password OTA sulla nuova scheda prima di utilizzarlo.

## Freno (firmware e GasSetup 1.1.0)

Schema 3D: `hardware/blender/cablaggio.blend`, immagini in `hardware/cablaggio/`.
Si rigenera con `hardware/blender/scripts/build_cablaggio.py`, che legge i pin dal firmware, e le immagini con `render_cablaggio.py`.

Il freno è l'asse **Y** di vJoy: abilitarlo in *Configure vJoy*, dispositivo 1. Senza asse Y
il gas continua a funzionare e GasSetup lo segnala. La calibrazione del freno è separata da
quella del gas, che resta valida dopo l'aggiornamento. Corsa minima: 200 conteggi ADC.
Agli estremi c'è una zona morta del 2%.

```text
STATE                              -> riga breve usata dal ponte (GET resta invariato)
BRAKE?                             -> ADC, valore e calibrazione del freno
BRAKE ZERO | FULL | SAVE | CLEAR   -> calibrazione del freno
```

Script per la DevKit V1 (`firmware/scripts/scheda_v1.py`, Windows e Linux, `pip install -r firmware/scripts/requirements.txt`):
`porte`, `stato`, `test [--secondi N]`, `backup`, `carica` (scrive solo l'applicazione, prima fa il backup se manca) e
`ripristina` (rimette il backup completo della flash). La porta si trova da sola, altrimenti `--port COM3`.
Senza PlatformIO, `carica` usa il firmware già compilato in `firmware/dist/devkit-v1/`.
Il backup è in `firmware/backup/`, escluso da Git perché può contenere credenziali Wi-Fi.
La versione 1.1.0 è compilata ma non ancora provata sulla scheda.

## Avvio automatico e ricollegamento USB

Su Windows installare vJoy e assegnare una volta asse X, pulsante 1 e pulsante 2
del dispositivo vJoy in Assetto Corsa. Lasciare i file di GasSetup nella loro
cartella. Per attivare l'avvio al login:

1. Individuare la COM della nuova scheda in GasSetup o in Gestione dispositivi.
2. Premere **Win + R**, digitare `shell:startup` e premere Invio.
3. Creare un collegamento. Nel campo **Destinazione** inserire il percorso
   completo dell'eseguibile tra virgolette, seguito da `--port COM3` (sostituire
   `COM3` con la porta effettiva).

Esempio di destinazione:

```text
"C:\SimRacing\GasSetup\GasSetup.exe" --port COM3
```

GasSetup parte ridotto a icona e attende la porta indicata. Quando viene collegata
la scheda, l'app verifica il protocollo SETUP GAS e attiva il ponte vJoy per la
versione seriale. Dopo uno scollegamento resta in attesa e si riconnette sulla
stessa COM. Per cambiare porta, aggiornare il collegamento. Il pulsante
**Disconnetti** sospende la riconnessione automatica fino a una connessione
manuale sulla porta configurata o al riavvio dell'app.
