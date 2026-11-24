# Meccanica acceleratore + freno a mano

Modello: [asnuovagen.blend](asnuovagen.blend). Le parti nuove sono generate da
[scripts/build_meccanica.py](scripts/build_meccanica.py), che è parametrico: si cambia una misura in testa al file e lo si
rilancia. [scripts/check_meccanica.py](scripts/check_meccanica.py) verifica le collisioni lungo tutta la corsa.

## Funzionamento
- **Freno:** spingendo la manopola in avanti il braccio ruota di **30°** sul perno in basso. Il potenziometro
  del freno è calettato **1:1** sul perno, tramite un manicotto stampato. 30° corrispondono a circa 450 punti ADC,
  sopra il minimo di 300 richiesto dalla calibrazione del firmware (`MIN_SPAN`).
- **Acceleratore:** la manopola ruota di **90°** in senso orario, visto dall'utente, attorno all'asse avanti/indietro.
  Il potenziometro è anche qui 1:1 tramite manicotto stampato: 90° corrispondono a circa 1.350 punti ADC.
- **Ritorni e finecorsa**
  - Freno: una molla di compressione spinge il braccio contro il `Base_FermoRiposo`. A 30° il braccio va in
    battuta sulla guida della molla (`Base_TorrettaMolla`).
  - Acceleratore: un **tamburo** (`Acc_Tamburo`) sull'albero, chiuso nella gabbia sotto un coperchio. Il ritorno lo
    fa un elastico ad anello, agganciato a un nottolino nella gola del tamburo e a un fungo sul fondo della gabbia:
    girando la manopola l'elastico si avvolge sulla gola. I finecorsa sono un dente da 30° che batte, faccia contro
    faccia, su due spallette radiali nel fondo della gabbia, a 0° e a 90°.
- **Nessun potenziometro riceve carichi.** Le forze passano dai cuscinetti alla base e al blocco; i potenziometri
  leggono solo la rotazione.

Per provare i movimenti in Blender si ruotano gli empty **Fre_Rotazione** (asse X, da 0 a −30°) e
**Acc_Rotazione** (asse Y, da 0 a 90°). I vincoli in Blender impediscono di superare la corsa.

## Cuscinetti e assi
| Asse | Supporto | Bloccaggio |
|---|---|---|
| Perno freno (barra M8) | 2 × 608ZZ nelle spalle `Base_Spalla_DX/SX` | pacco serrato da due dadi autobloccanti: dado, rondella, distanziale, cuscinetto, distanziale, braccio, … Il perno gira insieme al braccio. |
| Albero acceleratore (vite M8×80) | 2 × 608ZZ in `Acc_Supporto`, a 35 mm di distanza | pacco serrato dalla testa della vite al dado: manopola, distanziale, cuscinetto, tubo, cuscinetto, tamburo (il suo spallamento fa da distanziale), dado incassato nella sede esagonale del tamburo. Il dado deve stare sul tratto filettato: con la M8×80 (b = 22 mm) il filetto inizia 58 mm sotto la testa, prima della faccia di serraggio. Il gambo liscio lavora nei cuscinetti; la spinta della frenata passa assialmente al cuscinetto anteriore. |

**Manicotti (al posto dei giunti flessibili):** stampati, Ø16 × 16 mm. Da un lato un foro da 8 profondo 8 per
l'M8, dall'altro un foro da 6 profondo 7 per l'albero del potenziometro, con due grani M3 (fori da 2,5 da
maschiare). Il potenziometro è fissato nella stessa parte che porta i cuscinetti, quindi l'allineamento è
garantito dalla stampa e non serve un giunto flessibile.

**Tolleranze:** fori +0,5 mm sul diametro; sedi dei 608 a Ø22,15 mm (forzamento leggero, da verificare con una
stampa di prova).

## Braccio del freno
`Fre_Braccio` è generato dallo script (sezione 0b) in stile hard surface. È l'intersezione di un profilo
laterale affusolato (`ARM_FRONT`/`ARM_BACK`) e di uno frontale (`ARM_HW`): 40 mm al perno, 26 al punto vita,
32 in cima a filo del blocco acceleratore. Ha un traliccio a tre campate di finestre passanti, una scanalatura a V
sul dorso e sul fronte e smussi da 1 mm su tutti gli spigoli. Volume 96,6 cm³ contro i 131,6 dell'originale (−27%).
Restano fissi: mozzo e foro del perno, forcella da 22,2 per il tenone con foro M5, piano verticale della molla e
battuta posteriore sul fermo. Il braccio originale è conservato nella collezione nascosta `Archivio`.

## Supporto dell'acceleratore
`Acc_Supporto` segue lo stesso linguaggio del braccio:
- **Forma:** intersezione di profilo laterale (`SUP_SIDE`) e frontale (`SUP_FRONT`). Il naso è smussato e il fondo
  inclinato prosegue il dorso del braccio. Il tetto ha gli spigoli tagliati e una scanalatura a V.
- **Alleggerimento:** tasche sui fianchi (4,5 mm di parete attorno al foro dell'albero), finestre a traliccio sulle
  pareti della gabbia, una finestra nel fondo.
- **Peso:** volume 62,1 cm³ contro 75,9 (−18%); il coperchio pesa 3,6 cm³ in più.

La gabbia è chiusa dal **coperchio a slitta** `Acc_Coperchio`: entra da dietro in due guide ricavate nelle pareti,
va in battuta sul blocco dei cuscinetti e si ferma con una vite M3 svasata nella parete del potenziometro.

**Cambio dell'elastico:** si svita la vite, si sfila il coperchio all'indietro, si sgancia l'elastico dal fungo e dal
nottolino e si mette quello nuovo. Non serve smontare nient'altro. Dalla stessa apertura si raggiungono anche i
grani del manicotto.

**Robustezza**
- Il dado posteriore è incassato nella sede esagonale del tamburo, quindi non può svitarsi e il tamburo non può
  slittare sull'albero.
- I finecorsa lavorano faccia contro faccia (dente radiale contro spallette radiali), non su uno spigolo.
- Nessun carico arriva al potenziometro.

## Componenti da acquistare
| Q.tà | Componente |
|---|---|
| 4 | Cuscinetti 608ZZ (8×22×7) |
| 1 | Barra filettata M8, 96 mm (perno freno) + 2 dadi M8 autobloccanti + 2 rondelle M8 |
| 1 | Vite M8×80 testa esagonale **parzialmente filettata** (DIN 931, classe 8.8) + 1 dado M8 autobloccante |
| 4 | Grani M3×5 (fissano i manicotti) |
| 2 | Potenziometri B10K lineari Ø16, albero 6 mm **lungo 15 mm** (o 20 accorciato a 15), boccola M7 con dado |
| 1 | Vite M5×40 + dado autobloccante M5 (fissa il blocco acceleratore alla forcella del braccio) |
| 1 | Molla di compressione: Ø esterno 20 mm, Ø interno ≥ 14 mm, L0 46 mm, **lunghezza a pacco ≤ 14 mm** (a fine corsa è compressa a 15 mm) |
| 2+ | Elastici per capelli piccoli in gomma (Ø circa 10–15 mm) oppure O-ring NBR 10×1,5: uno montato, gli altri di ricambio |
| 1 | Vite M3×8 a testa svasata (coperchio) |
| 12 | Viti da legno 4×16 |
| 1 | Multistrato 18 mm, 136×126 mm |

## Parti da stampare
`Base_Spalla_DX`, `Base_Spalla_SX`, `Base_SupportoPot_Freno`, `Base_TorrettaMolla`, `Base_FermoRiposo`,
`Acc_Supporto`, `Acc_Coperchio`, `Acc_Tamburo`, `Acc_Giunto`, `Fre_Giunto` (manicotti), `Acc_Manopola`, `Acc_Flangia`, `Acc_Rondella`, `Fre_Braccio`,
4 distanziali `Fre_Distanziale_*`, `Acc_Distanziale_A`, `Acc_Tubo`.
Sono tutte mesh chiuse (manifold), esportabili per lo slicer.

## Da rivedere più avanti
- Design estetico e verifica delle forze (spessori delle parti stampate, rigidità della torretta).
- Le molle nel modello sono solo rappresentative e non si deformano durante la simulazione.
- **Firmware:** oggi espone solo l'asse dell'acceleratore (X). Per il freno serve un secondo asse HID e la
  relativa calibrazione.
