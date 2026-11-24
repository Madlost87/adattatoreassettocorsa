# Meccanica acceleratore + freno a mano

Modello: [asnuovagen.blend](asnuovagen.blend). Le parti nuove sono generate da
[scripts/build_meccanica.py](scripts/build_meccanica.py), che è parametrico: si cambia una misura in testa al file e lo si
rilancia. [scripts/check_meccanica.py](scripts/check_meccanica.py) verifica le collisioni lungo tutta la corsa.

## Funzionamento
- **Freno:** spingendo la manopola in avanti il braccio ruota di **30°** sul perno in basso. Il potenziometro
  del freno è calettato **1:1** sul perno, tramite un giunto flessibile. 30° corrispondono a circa 450 punti ADC,
  sopra il minimo di 300 richiesto dalla calibrazione del firmware (`MIN_SPAN`).
- **Acceleratore:** la manopola ruota di **90°** in senso orario, visto dall'utente, attorno all'asse avanti/indietro.
  Il potenziometro è anche qui 1:1 tramite giunto flessibile: 90° corrispondono a circa 1.350 punti ADC.
- **Ritorni e finecorsa**
  - Freno: una molla di compressione spinge il braccio contro il `Base_FermoRiposo`. A 30° il braccio va in
    battuta sulla guida della molla (`Base_TorrettaMolla`).
  - Acceleratore: una molla a trazione riporta la `Acc_LevaRitorno` a riposo. La leva va in battuta sulle pareti
    della gabbia a 0° e a 90°.
- **Nessun potenziometro riceve carichi.** Le forze passano dai cuscinetti alla base e al blocco; i potenziometri
  leggono solo la rotazione.

Per provare i movimenti in Blender si ruotano gli empty **Fre_Rotazione** (asse X, da 0 a −30°) e
**Acc_Rotazione** (asse Y, da 0 a 90°). I vincoli in Blender impediscono di superare la corsa.

## Cuscinetti e assi
| Asse | Supporto | Bloccaggio |
|---|---|---|
| Perno freno (barra M8) | 2 × 608ZZ nelle spalle `Base_Spalla_DX/SX` | pacco serrato da due dadi autobloccanti: dado, rondella, distanziale, cuscinetto, distanziale, braccio, … Il perno gira insieme al braccio. |
| Albero acceleratore (vite M8×90) | 2 × 608ZZ in `Acc_Supporto`, a 35 mm di distanza | pacco serrato dalla testa della vite al dado: manopola, distanziale, cuscinetto, tubo, cuscinetto, distanziale, leva. Il mozzo della leva è lungo 8 mm perché il dado deve stare sul tratto filettato (b = 22 mm, il filetto inizia 68 mm sotto la testa). Il gambo liscio lavora nei cuscinetti; la spinta della frenata passa assialmente al cuscinetto anteriore. |

**Tolleranze:** fori +0,5 mm sul diametro; sedi dei 608 a Ø22,15 mm (forzamento leggero, da verificare con una
stampa di prova).

## Componenti da acquistare
| Q.tà | Componente |
|---|---|
| 4 | Cuscinetti 608ZZ (8×22×7) |
| 1 | Barra filettata M8, 100 mm (perno freno) + 2 dadi M8 autobloccanti + 2 rondelle M8 |
| 1 | Vite M8×90 testa esagonale **parzialmente filettata** (DIN 931, classe 8.8) + 1 dado M8 autobloccante |
| 2 | Giunti flessibili 6×8 mm (Ø19, L25) |
| 2 | Potenziometri B10K lineari, albero 6 mm, boccola M7 con dado |
| 1 | Vite M5×50 + dado autobloccante M5 (fissa il blocco acceleratore alla forcella del braccio) |
| 1 | Molla di compressione: Ø esterno 20 mm, Ø interno ≥ 14 mm, L0 46 mm, **lunghezza a pacco ≤ 14 mm** (a fine corsa è compressa a 15 mm) |
| 1 | Molla a trazione: Ø 5–6 mm, L0 circa 20 mm tra i ganci, allungamento ≥ 40 mm (oppure un elastico) |
| 1 | Vite M3×20 + dado (perno di aggancio della molla dell'acceleratore) |
| 12 | Viti da legno 4×16 |
| 1 | Multistrato 18 mm, 146×126 mm |

## Parti da stampare
`Base_Spalla_DX`, `Base_Spalla_SX`, `Base_SupportoPot_Freno`, `Base_TorrettaMolla`, `Base_FermoRiposo`,
`Acc_Supporto`, `Acc_LevaRitorno`, `Acc_Manopola`, `Acc_Flangia`, `Acc_Rondella`, `Fre_Braccio`,
4 distanziali `Fre_Distanziale_*`, `Acc_Distanziale_A/B`, `Acc_Tubo`.
Sono tutte mesh chiuse (manifold), esportabili per lo slicer.

## Da rivedere più avanti
- Design estetico e verifica delle forze (spessori delle parti stampate, rigidità della torretta).
- Le molle nel modello sono solo rappresentative e non si deformano durante la simulazione.
- **Firmware:** oggi espone solo l'asse dell'acceleratore (X). Per il freno serve un secondo asse HID e la
  relativa calibrazione.
