# Meccanica acceleratore + freno a mano

> Questo documento descrive la **v1**. La versione attuale è la v2: vedi [hardware/README.md](../README.md).

Modello: [asnuovagen.blend](asnuovagen.blend). Le parti nuove sono generate da
[scripts/build_meccanica.py](scripts/build_meccanica.py), che è parametrico: si cambia una misura in testa al file e lo si
rilancia. [scripts/check_meccanica.py](scripts/check_meccanica.py) verifica le collisioni lungo tutta la corsa.

## Funzionamento
- **Freno:** spingendo la manopola in avanti il braccio ruota di **30°** sul perno in basso. Il potenziometro
  del freno è calettato **1:1** sul perno, tramite un manicotto stampato. 30° corrispondono a circa 450 punti ADC,
  sopra il minimo di 300 richiesto dalla calibrazione del firmware (`MIN_SPAN`).
- **Acceleratore:** la manopola ruota di **40°** in senso orario, visto dall'utente, attorno all'asse avanti/indietro
  (prima era 90°; ridotta per la barra sul dorso, che la manopola urterebbe oltre i 52° circa). Il potenziometro è anche
  qui 1:1 tramite manicotto stampato: 40° corrispondono a circa 600 punti ADC, sopra `MIN_SPAN`.
- **Bottone sul dorso:** alzando il dorso della mano si preme un bottone arcade Sanwa OBSF-30 (vedi sotto).
- **Ritorni e finecorsa**
  - Freno: **ammortizzatore RC** (coilover 1/10 tipo HSP 106004: 90 mm fra i fori, corsa 22, molla Ø17) sul lato
    destro, **inclinato di 46° in giù e in avanti**, montato direttamente fra il braccio e un tassello basso
    sull'angolo della piastra: niente leve intermedie, solo i due occhielli.
    Il braccio non è cambiato: nel vecchio foro del perno delle molle (sopra il mozzo) una vite M8×70 (`Fre_VitePerno`)
    stringe sul fianco destro un **attacco** stampato (`Fre_AttaccoAmm_DX`, spesso 15,4) con due fessure, una per
    ammortizzatore. L'attacco non può girare sulla vite: una **chiave** triangolare entra nella metà posteriore
    dell'asola a rombo del braccio (0,5 di gioco) e la coppia dei due ammortizzatori va sulle pareti a 45° dell'asola,
    non sull'attrito. Attorno alla M8 il lato interno copia il fianco inclinato del braccio (0,25 di gioco) e prende il
    posto della rondella destra, così il serraggio appoggia su tutta la faccia. Si monta infilando la chiave
    nell'asola, poi la vite.
    Frenando l'occhiello del freno va avanti e comprime l'ammortizzatore contro il **tassello** (`Base_TorrettaAmm`):
    un blocco pieno e basso (18 mm sopra la piastra) sull'angolo anteriore destro, che sporge 12,5 mm oltre il bordo.
    Lo fissa solo la vite d'angolo del banco (6 mm più lunga, in una lamatura); il fianco interno sta a 0,25 mm dal
    piede della culla, che gli impedisce di girare attorno alla vite. Niente viti in più nel banco. La piastra non cambia.
    Corsa: a 0°, 10°, 20° e 30° di freno l'ammortizzatore misura 88,5, 83,5, 77,9 e 71,8 mm. A riposo è già
    compresso di 1,5 mm, così tiene il braccio sul pad di riposo. A 30° il braccio va in battuta sul labbro anteriore
    della culla, prima del fondo corsa dell'ammortizzatore (68).
  - **Durezza.** Il rapporto forza alla manopola / forza dell'ammortizzatore sale da circa 0,24 a riposo a 0,33 a
    freno pieno (braccio di leva da 27 a 37 mm sul perno, contro i 110,4 della manopola): il freno indurisce verso
    fondo corsa. Con le molle RC di serie (circa 1 N/mm) il freno è leggero, sotto 1 kg
    alla manopola: per indurirlo si montano molle più dure o si stringe la ghiera, la geometria resta quella.
    `check_meccanica.py` controlla anche che nessuna parte stampata sia vuota o aperta (booleani falliti) e che le
    parti fisse non si compenetrino fra loro. Dal 7/12 misura anche il volume d'intersezione a riposo fra i pezzi
    stampati che girano insieme (stesso gruppo: es. manopola, adattatore, manovella), che le pose non confrontano.
  - **Culla del freno** (`Base_Culla`): un solo pezzo stampato che riunisce le due spalle dei cuscinetti, un ponte
    sotto il mozzo e due labbri raccordati, uno dietro (riposo) e uno davanti (finecorsa), nascosti sotto il braccio.
    Le facce dei labbri sono il braccio stesso sottratto lungo la corsa: gioco ~0,8 mm ovunque, tranne due **pad in
    TPU** (`Base_PadRiposo`, `Base_PadFinecorsa`, 26 mm di larghezza, ~2,5 mm di spessore) incastrati in tasche, che
    sono le sole parti che toccano, esattamente a 0° e a 30° (verificato da `check_meccanica.py`). I pad smorzano il
    colpo e si possono ristampare più spessi o più sottili per ritoccare la corsa. Le battute stanno a 20–35 mm dal
    perno: con 100 N sulla manopola il labbro anteriore prende ~550 N, per questo è pieno e largo alla base.
  - Acceleratore: un **tamburo** (`Acc_Tamburo`, Ø25) fra i due cuscinetti, al posto del tubo distanziale, in un
    vano aperto sopra e sui due lati. Il ritorno non lo fa più l'elastico (gola e fungo restano
    sul pezzo ma non si usano): sul lato destro c'è un secondo **ammortizzatore RC**, uguale a quello del freno e
    **verticale**. In alto lo spinge una **manovella** (`Acc_Manovella`) fissata sotto il manicotto della manopola
    con la stessa vite da legno, più lunga (4×20): un pezzo pieno, con una suola sotto il manicotto e una sola anima
    triangolare spessa 10 mm che sale sul lato destro fino alla testa con la fessura dell'occhiello (raggio 29
    dall'asse, 20° sopra l'orizzontale). La suola copia il fondo del manicotto con 0,15 mm di gioco e si infila dal
    basso. **Secondo attacco dietro:** la suola prosegue verso l'utente sotto la lamina fino a un pilastrino (x 10,
    y −27) che sale al fondo della lamina; una M3×20 a testa svasata scende dal lato del palmo, a filo, attraverso la
    lamina (5 mm) e si avvita in un dado M3 infilato di lato (da destra) nel pilastrino. Serve perché l'ammortizzatore
    spinge in su la testa, 30 mm davanti al manicotto: con la sola vite da legno, 3 mm dietro il bordo del manicotto
    (lungo 8), la vite lavorerebbe a strappo con ~10 volte la forza dell'ammortizzatore; con l'attacco a ~25 mm la
    forza sulla M3 è circa quella dell'ammortizzatore, e le due viti a 22 mm impediscono anche la rotazione. Sulla
    manopola già stampata il foro si fa a mano: manovella montata con la vite da legno, si fora Ø3,4 dal basso
    attraverso il pilastrino e si svasa dal lato del palmo. Sotto la lamina, dietro il ricciolo, non passano le dita. In basso l'ammortizzatore è attaccato
    allo stesso `Fre_AttaccoAmm_DX` del freno, dietro la vite M8. Tutto viaggia con il braccio del freno: gas e freno
    restano indipendenti. Girando il gas il lato destro scende: 88,5 → 78,6 → 68,7 mm a 0°, 20° e 40°.
    I finecorsa sono una chiavetta piena sul fondo del vano (36°, lunga 11 mm, sopra il tenone) che lavora in una
    cava del tamburo, con battute radiali a 0° e a 40°.
- **Nessun potenziometro riceve carichi.** Le forze passano dai cuscinetti alla base e al blocco; i potenziometri
  leggono solo la rotazione.

Per provare i movimenti in Blender si ruotano gli empty **Fre_Rotazione** (asse X, da 0 a −30°) e
**Acc_Rotazione** (asse Y, da 0 a 40°). I vincoli in Blender impediscono di superare la corsa.

## Cuscinetti e assi
| Asse | Supporto | Bloccaggio |
|---|---|---|
| Perno freno (vite M8×80) | 2 × 608ZZ nelle spalle della `Base_Culla` | pacco serrato fra la testa della vite (lato DX) e il dado autobloccante (lato SX): testa, distanziale, cuscinetto, distanziale, braccio, distanziale, cuscinetto, distanziale, rondella, dado. La punta prosegue per 6 mm nel manicotto del potenziometro. Il perno gira insieme al braccio. Il cuscinetto DX lavora sul gambo liscio, quello SX ha 4 mm su 7 sul filetto (inizia 22 mm prima della punta). |
| Albero acceleratore (vite M8×100) | 2 × 608ZZ in `Acc_Supporto`, a 35 mm di distanza | pacco serrato dalla testa della vite al dado: adattatore della manopola (con il distanziale da 21 mm fuso dentro, per fare spazio alle dita), distanziale A, cuscinetto, tamburo, cuscinetto, distanziale, dado. Il dado deve stare sul tratto filettato: con la M8×100 (b = 22 mm) il filetto inizia 78 mm sotto la testa, prima della faccia di serraggio (il cuscinetto posteriore ha 1,2 mm su 7 sul filetto). Il gambo liscio lavora nei cuscinetti; la spinta della frenata passa assialmente al cuscinetto anteriore. |

**Manicotti (al posto dei giunti flessibili):** stampati, Ø16 × 16 mm. Da un lato un foro da 8 profondo 8 per
l'M8, dall'altro un foro da 6 profondo 7 per l'albero del potenziometro, con due grani M3 (fori da 2,5 da
maschiare). Il potenziometro è fissato nella stessa parte che porta i cuscinetti, quindi l'allineamento è
garantito dalla stampa e non serve un giunto flessibile.

**Tolleranze:** fori +0,75 mm sul diametro (M8 → 8,75, M5 → 5,75, alberi dei potenziometri → 6,75, boccole M7 → 7,75,
viti da legno → 4,75), stesso gioco sul tenone nella forcella. Le sedi dei 608 sono a Ø23,15 mm (`SEAT`): a Ø22,15 i
cuscinetti non entravano nei pezzi stampati con ugello 0.8 e layer 0,67, quindi +0,5 mm tutto intorno (prova del 28/11).

**Viteria:** M8×80 parzialmente filettata per il perno freno, M8×70 per l'attacco degli ammortizzatori e M8×100
per l'albero acceleratore (allungato dai 21 mm della gola dell'adattatore), con dadi autobloccanti M8 uguali. M5×40
(cerniera della barra) e M5×50 (blocco acceleratore + torretta), M3 per gli occhielli degli ammortizzatori (fessure nel pieno, niente forcelle), i grani
M3×5 e le viti da legno 4×16 (una 4×20 per la manopola).

## Stile delle parti stampate (organico)
Tutte le parti stampate principali seguono lo stesso linguaggio morbido, generato dallo script:
- **Profili raccordati:** le sagome sono poligoni con gli angoli sostituiti da curve (`soften`). Restano quasi vivi solo
  gli angoli funzionali, per esempio la cima del braccio a filo del supporto.
- **Raccordi tondi** (`fillet`, 5 segmenti) su tutti gli spigoli esterni, convessi e concavi, applicati **prima** dei
  tagli funzionali. Sedi dei cuscinetti, fori, forcella, battute e tasche dei pad restano quindi precisi. Sugli spigoli
  che appoggiano sul piatto di stampa il raccordo è ridotto a un quinto, per non creare sbalzi.
- **Alleggerimenti ad asola** con lati a 45° (rombi e finestre a punta), così si stampano senza ponti.

| Parte | Raccordo | Volume |
|---|---|---|
| `Fre_Braccio` | profilo 12, asola a rombo, spigoli 2,5 | 83,7 cm³ |
| `Acc_Supporto` | profilo 6, spigoli 2,5 | 46,1 cm³ |
| `Acc_Torretta` | profilo 5, spigoli 2 | 18,9 cm³ |
| `Acc_Barra` | collo 6, spigoli 2 | 20,9 cm³ |
| `Acc_Manopola` | lamina 5 mm, bordi tondi (subsurf), foro del pollice raccordato 1,5 | 49,5 cm³ |
| `Base_Culla` | spigoli 3, piede tondo | 129,4 cm³ |
| `Base_TorrettaAmm` | spigoli 1,5 | 9,1 cm³ |
| `Fre_AttaccoAmm_DX` | spigoli 1 | 8,9 cm³ |
| `Acc_Manovella` | spigoli 2, forme raccordate | 21,2 cm³ |
| `Acc_SquadraBottone` | spigoli 2, gamba rastremata, braccio a goccia | 11,5 cm³ |
| `Base_PadRiposo`, `Base_PadFinecorsa` (TPU) | — | 1,0 / 0,9 cm³ |
| `Base_SupportoPot_Freno` | spigoli 1,5 (parete da 4 mm) | 7,3 cm³ |

## Stampa senza supporti
Ogni pezzo ha il suo orientamento di stampa nello script (`STAMPA` in `build_meccanica.py`, salvato come proprietà
`stampa` sull'oggetto). `check_meccanica.py` misura, in quell'orientamento, le superfici rivolte in basso oltre 45°
(sporgenze) e quelle parallele al piatto (ponti). I fori restano tondi: sono le sole sporgenze accettate.

| Pezzo | Sul piatto | Sporgenze / ponti (mm²) | Cosa resta |
|---|---|---|---|
| `Acc_Supporto` | in piedi sulla parete del potenziometro (sedi dei cuscinetti verticali) | 1053 / 768 (prima 2230) | anelli di 2–3,5 mm attorno alle sedi dei cuscinetti (sbalzi corti, niente supporti), ponticello di 18 mm sulla finestra superiore del vano (ci appoggia il dentino della torretta), fori |
| `Fre_Braccio` | capovolto, sulla faccia superiore | 1257 / 831 (prima 2370) | ponte di 22 mm sul fondo della forcella del tenone, fori |
| `Acc_Torretta` | capovolta, sul pannello | 215 / 44 | foro Ø30, fori, raccordi |
| `Acc_Barra` | sul fianco sinistro, tutto complanare | 66 / 7 (prima 640) | — |
| `Acc_Tamburo` | in piedi, sulla testata anteriore | 67 / 66 | gradino di 1,5 mm alla base del cono |
| `Base_TorrettaAmm` | sul fondo (appoggio sulla piastra) | 121 / 42 | fori orizzontali, sede del dado |
| `Fre_AttaccoAmm_DX` | sulla faccia esterna (chiave in alto) | 176 / 144 | fondo delle fessure, fori |
| `Acc_Manovella` | sul fondo (faccia sotto il manicotto) | 270 / 126 | testa sopra l'occhiello, sedi dei dadi, fori |
| `Acc_SquadraBottone` | capovolta, sulla faccia sopra del braccio | 420 / 359 | sopra le asole, pannello sull'incasso |
| `Acc_Manopola` | inclinata (7/12) | 1309 / 0 | nessuna faccia piana: supporti ad albero di Orca |
| `Base_Culla` | dritta, sul piede | 319 / 107 | sedi 608 orizzontali (tonde) |
| altri | — | < 100 | distanziali, pad, flangia, rondella, manicotti |

Cosa è cambiato per arrivarci:
- **Supporto:** smussi a 45° dove il vano del tamburo e la gabbia del potenziometro facevano da soffitto, fermandosi
  agli anelli d'appoggio dei cuscinetti; testa del tenone a 45°; finestra nel fondo e asole delle pareti a punta;
  chiavetta di fine corsa prolungata fino alla parete.
- **Braccio:** asola a rombo invece della finestra con diagonale; si stampa capovolto.
- **Tamburo:** flangia anteriore a cono 45°, gola spostata a y 44,3–48,5 con il fianco posteriore a 45°. Il fungo
  del vecchio elastico segue la gola.
- **Torretta:** traversino di riposo e suola con tetto a capanna; guancia anteriore più ripida.
- **Barra:** mozzo, costola, collo, orecchia e barra hanno tutti il fianco sinistro sullo stesso piano (x −15,6).

## Braccio del freno
`Fre_Braccio` è l'intersezione di un profilo laterale affusolato (`ARM_FRONT`/`ARM_BACK`) e di uno frontale (`ARM_HW`):
40 mm al perno, 26 al punto vita, 32 in cima a filo del blocco acceleratore. È alto **99,4 mm** (limite 100): dal fondo
del mozzo (r 14 attorno al perno, z −106,1) alla forcella (z −20,7). Il gruppo acceleratore resta dov'era; perno e base sono
saliti di 53,5 mm e tutte le quote basse (battuta di riposo, foro del vecchio perno delle molle, oggi dell'attacco degli ammortizzatori) seguono il perno, quindi coppie e
corse non cambiano. Ha un'asola passante a rombo (lati a 45°). Restano fissi: mozzo e foro del perno, forcella da 22,2 per il tenone con la vite M5, foro M8 sopra il mozzo (oggi per l'attacco degli ammortizzatori)
e battuta posteriore sul fermo. Il braccio originale è conservato nella collezione nascosta `Archivio`.

## Supporto dell'acceleratore
`Acc_Supporto` è l'intersezione di un profilo laterale (`SUP_SIDE`) e di uno frontale (`SUP_FRONT`), con naso e
tetto arrotondati. È alleggerito dal vano aperto fra i cuscinetti, da asole sulle pareti della gabbia e da una finestra nel fondo.

**Vano del tamburo**, fra i cuscinetti, aperto con una finestra sopra (18 mm) e due sui lati (alte 21 mm). Dietro il
cuscinetto anteriore resta uno spallamento di 4 mm, che regge la spinta della frenata. La gabbia posteriore resta
aperta sopra, così si raggiungono dado e grani del manicotto.

**Elastico:** non c'è più (ritorno con l'ammortizzatore sul lato destro); gola e fungo restano dov'erano.

**Robustezza**
- La chiavetta di finecorsa è un blocco pieno che sale dal fondo, proprio sopra il tenone. Le battute sono faccia
  contro faccia (facce radiali).
- Il potenziometro non riceve né l'urto di fine corsa né la spinta dell'ammortizzatore.

## Manopola (paletta)
`Acc_Manopola` è generata dallo script (sez. 4c). La manopola originale, con flangia e rondella, è conservata nella
collezione nascosta `Archivio` (`Acc_Manopola_originale`, `Acc_Flangia_originale`, `Acc_Rondella_originale`).
- **Forma (6/12, manopola dritta):** una lamina da 5 mm a sezione costante (`MAN_S`). L'appoggio del palmo è stato
  tolto: resta solo la parte dritta, con la cresta sotto le dita e il bordo anteriore che si arrotola fino al mozzo.
  In pianta è un rettangolo largo 112 mm con gli angoli raccordati: dietro raggio 12 (`MAN_RR`), davanti 14. Ha una
  bombatura trasversale di 2,5 mm e un foro ovale per il pollice all'estremità sinistra: 30×23 mm dal 7/12 (era
  26×19), con un anello di 7,5 mm (`MAN_BORDO_P`) e un collare sotto la lamina che lo porta da 5 a 7 mm di spessore
  (`POL_COLL`). È lunga 49 mm in Y.
- **Foro del pollice arretrato (7/12):** il pollice è sfalsato indietro rispetto alle dita, quindi il foro sta oltre il
  retro della lamina, in pianta a x −24, y −45 (`POL_XY`), con l'asse lungo lungo Y (`POL_ANG` = 90°). È su
  un'orecchia nel piano tangente al retro della lamina (stessa pendenza, 41°: il foro scende di qualche mm), disegnata
  come inviluppo dell'anello e del retro: dal bordo sinistro e dal retro arriva all'anello con due tratti dritti
  tangenti. L'angolo posteriore sinistro della lamina ora è raccordato r 12 come il destro.
- **Rotazione (7/12):** vista da sopra la paletta (lamina, spondina, anello del pollice) è ruotata di −25° attorno a
  Z, in senso orario, e spostata di +27,3 mm in X e −12,8 in Y (`MAN_ROT_Z`, `MAN_SPOST`). Il foro del pollice sta a
  sinistra dell'adattatore e il resto della mano a destra. Il manicotto sullo spinotto invece resta fermo e dritto
  (l'adattatore non cambia): la paletta ci si fonde sopra con il bordo arrotolato.
- **Posizione e vite:** fra lo spinotto dell'adattatore e il distanziale A ci sono 21 mm di gola, dove passano le
  dita: quanto i 3 cuscinetti 608 provati come spessori il 5/12 (le dita non ci stavano). Prima erano un distanziale
  stampato a parte (`Acc_Distanziale_C`); dal 7/12 sono fusi nell'adattatore. Manopola, barra sul
  dorso e testa della vite arretrano quindi di 21 mm (`SPESS_Y`, `MAN_DY` = −21). Il bullone è una M8×100.
- **Adattatore (`Acc_Adattatore`) e manopola intercambiabile (6/12, stretto per le dita):** uno spinotto piatto
  verticale stampato, 15,5 mm in X × 30,3 in Z (angoli r 3), lungo 13,8 dentro il ricciolo della manopola; dietro
  c'è un collo tondo Ø14 (foro M8 + 2,6) che fa da gola per le dita e, a 45°, si allarga a Ø20 per appoggiare sul
  distanziale A (7/12: è l'ex distanziale C fuso nell'adattatore; pezzo unico lungo 40,4 mm). Si infila sulla M8 fra
  la testa e il distanziale A. Davanti ha la sede esagonale della testa (13,75 sul piano, profonda 5,6) con i **piani sopra e sotto**: sono
  loro a bloccare la testa (gli spigoli escono di poco dai fianchi), quindi in montaggio la testa va girata con un
  piano in alto. Per serrare l'albero basta stringere il dado posteriore. La manopola abbraccia lo spinotto con un
  manicotto da 3 mm (circa 22,8 mm di larghezza invece del vecchio mozzo Ø35,6), che finisce al bordo del ricciolo,
  ed è tenuta da **una vite da legno 4×16 verticale da sotto** (x = 0, y = −5,1), con la testa svasata a filo del
  fondo del manicotto: entra nella parte bassa dello spinotto e si ferma 2 mm sotto il foro della M8. Per cambiare
  manopola si toglie la vite e la si sfila verso l'utente: l'albero resta montato. Una manopola nuova deve solo
  rispettare l'incastro (`ada_sez(TOL / 2)`) e il foro (`ADA_VY`). Stampa: in piedi sulla faccia anteriore.
- **Design unificato (6/12):** la manopola è un solo nastro da 5 mm con due anelli alle estremità (bordo
  `MAN_BORDO` = 5,5 attorno al bottone, 7,5 attorno al pollice dal 7/12): a sinistra l'angolo posteriore è concentrico al foro del pollice, a destra l'orecchia è
  concentrica al bottone 2. L'orecchia prosegue lungo tutta la spondina seguendone la cima, così il bordo superiore è
  un pezzo solo. Il manicotto sull'adattatore ha la sezione con angoli r 7 e, di fianco, un mento che sale verso il
  davanti. Tutti gli spigoli hanno lo stesso raccordo da 1,5 mm (vivi solo dentro le sedi funzionali).
- **Spondina destra con il secondo bottone:** il bordo destro della lamina si piega in su (raggio 4) e diventa una
  spondina verticale. La cima è orizzontale e si raccorda davanti e dietro. Nella spondina, a 56 mm dall'asse, c'è un
  secondo Sanwa OBSF-30 con l'asse lungo X e il pulsante verso la mano. La ghiera è incassata di 2 mm, così il
  pannello a scatto resta da 3. Senza l'appoggio del palmo il bottone sta dietro e sotto la manopola
  (`BTN2_YZ` = y −66, z 23), su un'orecchia piana che prolunga la spondina oltre il retro della lamina; la cima
  della spondina è a filo dell'orecchia (z 44). Dal 7/12 l'orecchia si piega di 25° sul retro della lamina
  (spigolo verticale raccordato) e resta **perpendicolare a X**, come la leva del freno: il bottone (`BTN2_W`,
  `BTN2_X`) si preme spostando la mano verso destra. Gira e frena con la manopola, quindi il cavo deve essere
  flessibile e avere un po' di gioco.
- **Stampa (7/12):** con l'orecchia piegata non c'è più una faccia piana da appoggiare: si stampa inclinata
  nell'orientamento con meno sporgenze (1309 mm²), con i supporti ad albero di Orca sul file
  `stl/senza_supporti/Acc_Manopola.stl`.

## Squadretta a L con il bottone sul dorso (prova, 7/12)
Alternativa alla barra, da provare: la barra con il bottone nella torretta resta montata e non cambia, poi si sceglie
quale tenere. Una squadretta stampata (`Acc_SquadraBottone`) è avvitata alla faccia esterna della spondina destra della
manopola, nel tratto piano fra il bottone 2 e il manicotto. Sale oltre la cima della spondina e un braccio orizzontale
(gamba rastremata con il fondo tondo, piega curva al posto del fazzoletto, braccio a goccia) porta sopra il dorso della mano un terzo Sanwa OBSF-30 (`Acc_Bottone3`) rivolto in
giù: alzando il dorso lo si preme. Gira e frena con la manopola, quindi sta sempre sopra la mano.
- Il bottone (centro a x 22, y −74) sta subito dietro la barra, verso il polso: le due soluzioni non si toccano a nessun
  angolo di gas e freno, neanche a barra premuta (verificato da `check_meccanica.py`).
- Pulsante a z 52 (circa come la faccia sotto della barra). La gamba ha due asole verticali: l'altezza si regola di
  ±6 mm senza ristampare (`SQ_PAN`, `SQ_REG`; più in basso la gamba toccherebbe la piega della lamina).
- Fissaggio: 2 viti M3×16 a testa svasata dal lato della mano (z 36, a ±7 mm dal centro della gamba) con rondella e
  dado autobloccante fuori dalla gamba. Nel modello la manopola ha i due fori Ø3,75 con la svasatura sul lato della
  mano; su quella già stampata si fanno a mano: si appoggia la squadretta, la si blocca con un morsetto e si fora
  attraverso le asole (in mezzo all'asola), poi si svasa leggermente dal lato della mano.
- Pannello da 3 mm con incasso per la ghiera, come il bottone 2. Il cavo gira con la manopola: flessibile e con gioco.

## Barra sul dorso e bottone arcade
Sopra il dorso della mano c'è una barra curva (`Acc_Barra`). Alzando il dorso la si spinge in su, e la barra preme un
bottone **Sanwa OBSF-30** (o compatibile da 30 mm a scatto).
- **La barra è concentrica all'asse dell'acceleratore** (faccia sotto a 48 mm dall'asse, `BAR_R`). La mano gira attorno
  allo stesso asse, quindi la distanza fra dorso e barra non cambia con il gas. La barra copre da circa 18° a sinistra a 50°
  a destra della verticale (`BAR_PHI`, tagliata a sinistra dal fianco piatto della leva), da y −28 a −4 (`BAR_Y`, segue l'eventuale avanzamento della manopola), cioè sopra le nocche.
- **Torretta** (`Acc_Torretta`): un pezzo stampato a parte, che scavalca il supporto a forcella. **`Acc_Supporto` resta
  intatto:** nessun foro e nessuna modifica. Il pezzo ha due guance ai lati e un pannello da 3 mm con il foro Ø30,2 per
  l'aggancio a scatto. Il bottone è orizzontale, con il pulsante verso l'utente, e il corpo con il microswitch sporge
  sopra il tetto del supporto. Tutta la torretta sta dietro y 26, quindi la manopola non la raggiunge mai.
- **Fissaggio senza forare il supporto** (gioco 0,2 mm ovunque):
  - le guance scendono lungo i fianchi fino alla vite che blocca il tenone del supporto nella forcella del braccio
    (`Fre_ViteBlocco`, ora **M5×50**). La stessa vite stringe insieme braccio, supporto e torretta;
  - una suola appoggia sul tetto, e un dentino scende nella finestra superiore del vano, già aperta. Così la
    torretta non può ruotare attorno alla vite;
  - montaggio: si appoggia la torretta dall'alto, si infila la M5×50 da destra attraverso gamba, braccio, tenone,
    braccio e gamba, poi rondella e dado autobloccante. Infine si monta la leva con la sua vite;
  - le gambe stanno dietro y 47, quindi dalle finestre laterali del vano si raggiunge ancora il tamburo.
- **Leva:** la barra è il braccio di una leva incernierata fra le guance (vite M5×40 dal lato SX, avvitata nel foro da
  4,2 mm della guancia DX, da filettare). Dietro la cerniera una costola tonda preme il centro del pulsante. Rapporto circa
  2,6:1: il bottone scatta alzando la barra di circa 5 mm.
- **Riposo:** il peso della barra e la molla del bottone tengono la leva appoggiata a un traversino fra le guance. A
  riposo la costola sta a 0,3 mm dal pulsante.
- **Fine corsa:** a 9,5° di leva (circa 9 mm alla barra), due orecchie della leva battono su due battute della
  torretta, ai lati del pulsante. Il pulsante è premuto di circa 3 mm, e la spinta della mano non va nel bottone.
  Le battute stanno lontane dalla cerniera, così la torretta riceve solo la forza della mano (con una battuta vicina
  alla cerniera la tirerebbe in su di circa 9 volte tanto).
- **Altezza:** è stimata, perché dipende dalla mano. Se la barra è troppo alta o troppo bassa si cambia `BAR_R` (e,
  se serve, `BAR_Y`) e si ristampa solo `Acc_Barra`.
- La leva viaggia con tutto il gruppo acceleratore sul braccio del freno: frenando, barra e mano restano allineate.
- `check_meccanica.py` verifica che la torretta non tocchi supporto e braccio, che la barra sia libera a
  riposo, che a fine corsa tocchi solo il bottone e le battute,
  e a che angolo la manopola la urterebbe (52°, oltre la corsa di 40°).

## Componenti da acquistare
| Q.tà | Componente |
|---|---|
| 4 | Cuscinetti 608ZZ (8×22×7) |
| 1 | Vite M8×80 testa esagonale **parzialmente filettata** (DIN 931, classe 8.8): perno freno |
| 1 | Vite M8×70 testa esagonale (`Fre_VitePerno`: stringe `Fre_AttaccoAmm_DX` sul braccio, nel foro sopra il mozzo; testa a DX) |
| 1 | Vite M8×100 testa esagonale parzialmente filettata (DIN 931, 8.8): albero acceleratore |
| 3 | Dadi M8 autobloccanti |
| 3 | Rondelle M8 (una sul perno freno; per la M8×70 una sotto la testa e una sotto il dado: fra braccio e attacco non serve più) |
| 4 | Grani M3×5 (fissano i manicotti) |
| 2 | Potenziometri B10K lineari Ø16, albero 6 mm **lungo 15 mm** (o 20 accorciato a 15), boccola M7 con dado |
| 1 | Vite **M5×50** + dado autobloccante M5 + rondella M5 (`Fre_ViteBlocco`: fissa il tenone del blocco acceleratore nella forcella in cima al braccio, e con lui le gambe della torretta del bottone) |
| 1 | Vite M5×40 (`Acc_PernoBarra`: cerniera della barra, avvitata nella guancia DX della torretta, senza dado) |
| 2 | Bottoni arcade Sanwa OBSF-30 (o compatibili Ø30 a scatto, pannello 3 mm): uno nella torretta (barra sul dorso), uno nella spondina della manopola. Per la prova della squadretta si sposta quello della torretta, oppure se ne compra un terzo |
| 2 | Viti M3×16 a testa svasata + rondelle + dadi autobloccanti M3 (squadretta del bottone sulla spondina) |
| 1 | Vite M3×20 a testa svasata + dado M3 (attacco posteriore della manovella: dalla lamina della manopola nel pilastrino) |
| 2 | Ammortizzatori RC 1/10 uguali (HSP 106004 / 166004 o compatibili): 90 mm fra i fori, corsa ≥ 22, occhielli spessi 5 con foro Ø3 |
| 2 | Viti M3×25 + dadi M3 (occhielli sul tassello e sulla manovella: dado in una sede esagonale) |
| 1 | Vite M3×20 (occhiello del freno sull'attacco, dall'esterno: filettata nell'attacco) |
| 1 | Vite M3×16 (occhiello basso del gas, da dietro: foro cieco nell'attacco; davanti c'è la M8) |
| 8 | Viti da legno 4×16 (pezzi sulla piastra; i 4 fori dell'ex ancora molle restano vuoti) |
| 1 | Vite da legno 4×20 (manopola sull'adattatore, attraverso la manovella) |
| 1 | Vite a testa svasata 4 mm per il banco, 6 mm più lunga delle altre (angolo anteriore DX: passa anche nel tassello dell'ammortizzatore) |
| 1 | Piastra di base stampata `Base_Piastra`, 134×147×12 mm (sostituisce il multistrato) |

## Parti da stampare
`Base_Culla`, `Base_SupportoPot_Freno`, `Base_TorrettaAmm`, `Base_PadRiposo` e `Base_PadFinecorsa` (in TPU),
`Acc_Supporto`, `Acc_Torretta`, `Acc_Barra`, `Acc_Tamburo`, `Acc_Giunto`, `Fre_Giunto` (manicotti), `Acc_Manopola` (con il mozzo), `Acc_Manovella`, `Fre_Braccio`, `Fre_AttaccoAmm_DX`,
4 distanziali `Fre_Distanziale_*`, `Acc_Distanziale_A/B`.
Sono tutte mesh chiuse (manifold), esportabili per lo slicer.
Gli STL, un file per pezzo, già orientati per la stampa (in mm, centrati, appoggiati a z = 0), si rigenerano in
`hardware/stl/` con `blender -b hardware/blender/asnuovagen.blend --python hardware/blender/scripts/export_stl.py`.
Brim consigliato su `Acc_Torretta` e `Fre_Braccio` (alti ~100 mm su poco appoggio), `Acc_Tamburo` e i pad TPU (in piedi).
`Acc_Manopola` (dal 7/12 meglio con i supporti ad albero di Orca sul file senza costole: inclinata, le costole
sarebbero 180 cm³) esce con i microsupporti già nel file (ugello 0.8, layer 0,67, linea 1,0, profilo Orca `pla067ly`):
costole verticali da una linea (1,2 mm) a griglia di 5 mm, solo dal piatto, un layer vuoto sotto il pezzo e 1 mm dalle
pareti, sotto il mozzo svasate a piramide. Si sostiene solo ciò che sporge oltre 50° dalla verticale (le rampe a 45°
no). In Orca: supporti dello slicer spenti, generatore pareti Arachne (o "rileva pareti sottili" con classic), brim.
La versione senza costole è in `hardware/stl/senza_supporti/`. Quali pezzi le ricevono: `SUPPORTI` in `export_stl.py`.

## Da rivedere più avanti
- Design estetico e verifica delle forze (spessori delle parti stampate).
- Gli ammortizzatori nel modello seguono la corsa (stelo e corpo scorrono, la molla si comprime), ma la rigidità delle molle RC è stimata: da verificare la durezza del freno con le molle vere.
- **Firmware:** oggi espone solo l'asse dell'acceleratore (X). Per il freno serve un secondo asse HID e la
  relativa calibrazione.
