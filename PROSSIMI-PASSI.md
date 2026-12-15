# Prossimi passi

Punto della situazione al 15 dicembre 2026. Da riprendere in quest'ordine.

## 1. Prova sul tavolo

- [ ] Collegare i fili con l'**USB staccata**, secondo lo [schema](hardware/cablaggio/schema_dall_alto.png):
  WAGO da 5 per i GND, WAGO da 3 per il 3V3, gas su D34, freno su D35, marcia su su D25, marcia giù su D26.
- [ ] Potenziometri **B10K**. Se ce n'è uno solo, va sul freno.
- [ ] Condensatori da 100 nF vicino alla scheda: D34–GND e D35–GND.
- [ ] Col tester: 3V3 e GND **non** devono essere in corto, niente su VIN.
- [ ] Collegare la DevKit V1 al PC Linux e controllare: `firmware/scripts/scheda_v1.py stato`.
- [ ] Caricare il firmware 1.1.0: `firmware/scripts/scheda_v1.py carica`.
- [ ] Muovere gas e freno e premere i pulsanti: `firmware/scripts/scheda_v1.py test`.
  A comandi fermi, i valori non devono muoversi premendo i pulsanti.
- [ ] Se qualcosa va storto: `firmware/scripts/scheda_v1.py ripristina` rimette la scheda com'era.
  Il backup è in `firmware/backup/`, **solo sul PC Linux**: non è su GitHub perché può contenere la password del Wi-Fi.

## 2. Prova su Windows

- [ ] Chiudere il vecchio GasSetup (tiene occupata la porta COM).
- [ ] Copiare `release/1.1.0/` e aggiungere `vJoyInterface.dll`, presa dalla cartella della versione vecchia.
- [ ] In «Configure vJoy», dispositivo 1: attivare l'asse Y.
- [ ] Calibrare gas e freno, salvare sull'ESP32, assegnare i comandi in Assetto Corsa e provare in pista.
- [ ] Aggiornare il collegamento dell'avvio automatico, se usato.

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
