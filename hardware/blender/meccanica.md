# Meccanica acceleratore + freno a mano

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
  - Freno: **due molle a trazione dietro il braccio** (lato utente), che tirano il braccio verso di te contro il
    labbro posteriore della `Base_Culla`. Sono agganciate alle estremità di un perno (vite M8×80) che attraversa il braccio nella zona
    piena sopra il mozzo, ai due lati (x = ±27,5), e a un secondo perno uguale sul supporto `Base_AncoraMolle`. Il supporto è
    posizionato in automatico perpendicolare al raggio del braccio, cioè dove le molle danno più coppia.
    Lunghezza gancio-gancio: 52 mm a riposo (4 mm di precarico), 67,5 mm a 30°. Le molle sono libere lungo tutta
    la corsa (verificato da `check_meccanica.py`). A 30° il braccio va in battuta sul labbro anteriore della culla.
  - **Durezza e tendimolla.** Con molle da 5 N/mm il freno parte da 1,1 kg a riposo e arriva a **5 kg alla manopola a
    fine corsa** (regolazione a metà). Il perno posteriore delle molle attraversa un **carrello** (`Base_Carrello`) che
    scorre in un tunnel di `Base_AncoraMolle`, lungo l'asse delle molle. Una vite M5×40 entra dal retro, si avvita in un
    dado autobloccante chiuso nel carrello e ha un **pomello zigrinato** stampato (`Base_Pomello`) dal lato utente:
    girandolo il carrello arretra o avanza di 8 mm in tutto e cambia il precarico, senza attrezzi.

    | Regolazione | a riposo | a 15° | a 30° | molle (gancio-gancio) |
    |---|---|---|---|---|
    | −3 mm (morbido) | 0,3 kg | 2,5 kg | 4,2 kg | 49 → 64,5 mm |
    | 0 (nominale) | 1,1 kg | 3,3 kg | 4,9 kg | 52 → 67,5 mm |
    | +5 mm (duro) | 2,6 kg | 4,7 kg | 6,2 kg | 57 → 72,5 mm |

    Calcolo: coppia delle due molle sul perno (gancio a 30,7 mm, braccio di leva reale a ogni angolo) divisa per la
    distanza perno-manopola (110,4 mm). La vite passa 8,5 mm sopra il perno delle molle, quindi non lo incrocia;
    la verifica controlla carrello, vite e tunnel in tutte e tre le posizioni.
    `check_meccanica.py` controlla anche che nessuna parte stampata sia vuota o aperta (booleani falliti) e che le
    parti fisse non si compenetrino fra loro.
  - **Culla del freno** (`Base_Culla`): un solo pezzo stampato che riunisce le due spalle dei cuscinetti, un ponte
    sotto il mozzo e due labbri raccordati, uno dietro (riposo) e uno davanti (finecorsa), nascosti sotto il braccio.
    Le facce dei labbri sono il braccio stesso sottratto lungo la corsa: gioco ~0,8 mm ovunque, tranne due **pad in
    TPU** (`Base_PadRiposo`, `Base_PadFinecorsa`, 26 mm di larghezza, ~2,5 mm di spessore) incastrati in tasche, che
    sono le sole parti che toccano, esattamente a 0° e a 30° (verificato da `check_meccanica.py`). I pad smorzano il
    colpo e si possono ristampare più spessi o più sottili per ritoccare la corsa. Le battute stanno a 20–35 mm dal
    perno: con 100 N sulla manopola il labbro anteriore prende ~550 N, per questo è pieno e largo alla base.
  - Acceleratore: un **tamburo** (`Acc_Tamburo`, Ø25) fra i due cuscinetti, al posto del tubo distanziale, in un
    vano aperto sopra e sui due lati. Il ritorno lo fa un elastico ad anello, agganciato a un nottolino nella gola
    del tamburo e a un fungo sul fondo del vano: girando la manopola l'elastico si avvolge sulla gola (raggio 9, y 44,3–48,5).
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
| Albero acceleratore (vite M8×100) | 2 × 608ZZ in `Acc_Supporto`, a 35 mm di distanza | pacco serrato dalla testa della vite al dado: adattatore della manopola, distanziale stampato `Acc_Distanziale_C` (21 mm, per fare spazio alle dita), distanziale A, cuscinetto, tamburo, cuscinetto, distanziale, dado. Il dado deve stare sul tratto filettato: con la M8×100 (b = 22 mm) il filetto inizia 78 mm sotto la testa, prima della faccia di serraggio (il cuscinetto posteriore ha 1,2 mm su 7 sul filetto). Il gambo liscio lavora nei cuscinetti; la spinta della frenata passa assialmente al cuscinetto anteriore. |

**Manicotti (al posto dei giunti flessibili):** stampati, Ø16 × 16 mm. Da un lato un foro da 8 profondo 8 per
l'M8, dall'altro un foro da 6 profondo 7 per l'albero del potenziometro, con due grani M3 (fori da 2,5 da
maschiare). Il potenziometro è fissato nella stessa parte che porta i cuscinetti, quindi l'allineamento è
garantito dalla stampa e non serve un giunto flessibile.

**Tolleranze:** fori +0,75 mm sul diametro (M8 → 8,75, M5 → 5,75, alberi dei potenziometri → 6,75, boccole M7 → 7,75,
viti da legno → 4,75), stesso gioco sul tenone nella forcella. Le sedi dei 608 sono a Ø23,15 mm (`SEAT`): a Ø22,15 i
cuscinetti non entravano nei pezzi stampati con ugello 0.8 e layer 0,67, quindi +0,5 mm tutto intorno (prova del 28/11).

**Viteria unificata:** le viti grosse sono M8×80 parzialmente filettate (perno freno, due perni delle molle) più una
M8×100 per l'albero acceleratore (allungato dal distanziale C), con dadi autobloccanti M8 uguali. Restano due M5×40 uguali (tendimolla e cerniera della barra sul dorso) e una M5×50 (blocco acceleratore + torretta), i grani M3×5
e le viti da legno 4×16.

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
| `Acc_Manopola` | lamina 5 mm, bordi tondi (subsurf), foro del pollice raccordato 1,5 | 69,6 cm³ |
| `Base_Culla` | spigoli 3, piede tondo | 129,4 cm³ |
| `Base_AncoraMolle` | spigoli 3, piede tondo | 45,5 cm³ |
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
| `Base_AncoraMolle` | dritta, sul piede | 484 / 21 (prima 830) | fascia superiore del tunnel larga 10 mm (serve per il dado del carrello), asole del perno |
| `Base_Carrello` | sul fondo, tetto a capanna in alto | 209 / 52 | fori |
| `Acc_Manopola` | sul fianco destro | 1995 / 324 | lamina curva: servono supporti sotto la S, pochi ponti |
| `Base_Culla` | dritta, sul piede | 319 / 107 | sedi 608 orizzontali (tonde) |
| altri | — | < 100 | distanziali, pad, flangia, rondella, manicotti, pomello |

Cosa è cambiato per arrivarci:
- **Supporto:** smussi a 45° dove il vano del tamburo e la gabbia del potenziometro facevano da soffitto, fermandosi
  agli anelli d'appoggio dei cuscinetti; testa del tenone a 45°; finestra nel fondo e asole delle pareti a punta;
  chiavetta di fine corsa prolungata fino alla parete.
- **Braccio:** asola a rombo invece della finestra con diagonale; si stampa capovolto.
- **Tamburo:** flangia anteriore a cono 45°, gola spostata a y 44,3–48,5 con il fianco posteriore a 45°. Il fungo
  dell'elastico segue la gola.
- **Torretta:** traversino di riposo e suola con tetto a capanna; guancia anteriore più ripida.
- **Barra:** mozzo, costola, collo, orecchia e barra hanno tutti il fianco sinistro sullo stesso piano (x −15,6).
- **Ancoraggio molle e carrello:** tunnel e carrello con tetto a capanna (fianchi a 45°).

## Braccio del freno
`Fre_Braccio` è l'intersezione di un profilo laterale affusolato (`ARM_FRONT`/`ARM_BACK`) e di uno frontale (`ARM_HW`):
40 mm al perno, 26 al punto vita, 32 in cima a filo del blocco acceleratore. È alto **99,4 mm** (limite 100): dal fondo
del mozzo (r 14 attorno al perno, z −106,1) alla forcella (z −20,7). Il gruppo acceleratore resta dov'era; perno e base sono
saliti di 53,5 mm e tutte le quote basse (battuta di riposo, perno delle molle) seguono il perno, quindi coppie e
corse non cambiano. Ha un'asola passante a rombo (lati a 45°). Restano fissi: mozzo e foro del perno, forcella da 22,2 per il tenone con la vite M5, foro del perno delle molle
e battuta posteriore sul fermo. Il braccio originale è conservato nella collezione nascosta `Archivio`.

## Supporto dell'acceleratore
`Acc_Supporto` è l'intersezione di un profilo laterale (`SUP_SIDE`) e di uno frontale (`SUP_FRONT`), con naso e
tetto arrotondati. È alleggerito dal vano aperto fra i cuscinetti, da asole sulle pareti della gabbia e da una finestra nel fondo.

**Vano del tamburo**, fra i cuscinetti, aperto con una finestra sopra (18 mm) e due sui lati (alte 21 mm). Dietro il
cuscinetto anteriore resta uno spallamento di 4 mm, che regge la spinta della frenata. La gabbia posteriore resta
aperta sopra, così si raggiungono dado e grani del manicotto.

**Cambio dell'elastico:** dalla finestra laterale si sgancia l'elastico dal fungo e dal nottolino e si mette quello
nuovo. Non servono attrezzi.

**Robustezza**
- La chiavetta di finecorsa è un blocco pieno che sale dal fondo, proprio sopra il tenone. Le battute sono faccia
  contro faccia (facce radiali).
- Il potenziometro non riceve né l'urto di fine corsa né la tirata dell'elastico.

## Manopola (paletta)
`Acc_Manopola` è generata dallo script (sez. 4c). La manopola originale, con flangia e rondella, è conservata nella
collezione nascosta `Archivio` (`Acc_Manopola_originale`, `Acc_Flangia_originale`, `Acc_Rondella_originale`).
- **Forma:** una lamina da 5 mm a sezione costante, piegata a S (`MAN_S`). Il palmo sta sulla rampa, la cresta sotto
  le dita, e il bordo anteriore si arrotola fino al mozzo. In pianta è un rettangolo largo 112 mm con gli angoli
  raccordati: dietro raggio 25 (`MAN_RR`), davanti 14. Ha una bombatura trasversale di 2,5 mm e un foro ovale per il
  pollice (26×19 mm, a sinistra sulla rampa, bordo raccordato). È lunga 80 mm in Y.
- **Posizione e vite:** fra l'adattatore e il distanziale A c'è un distanziale stampato `Acc_Distanziale_C`, Ø22 × 21
  mm: è lungo come i 3 cuscinetti 608 provati come spessori il 5/12 (le dita non ci stavano). Manopola, barra sul
  dorso e testa della vite arretrano quindi di 21 mm (`SPESS_Y`, `MAN_DY` = −21). Il bullone è una M8×100.
- **Adattatore (`Acc_Adattatore`) e manopola intercambiabile:** un blocco esagonale stampato (24 sul piano, lungo
  19,4) si infila sulla M8 fra la testa e il distanziale C. Davanti ha la sede esagonale della testa (13,75 sul piano,
  profonda 5,6), quindi per serrare l'albero basta stringere il dado posteriore. La manopola ha un mozzo Ø35,6 con
  l'incastro esagonale (24,75) e si infila sull'adattatore. È tenuta da 2 viti da legno 4×16 dall'alto, a x = ±8
  (passano accanto alla M8), con la testa svasata in una lamatura del mozzo. Per cambiare manopola si tolgono le 2
  viti e la si sfila verso l'utente: l'albero resta montato. Una manopola nuova deve solo rispettare l'incastro
  (`ADA_AF` + gioco) e i due fori (`ADA_VX`, `ADA_VY`).
- **Spondina destra con il secondo bottone:** il bordo destro della lamina si piega in su (raggio 4) e diventa una
  spondina verticale. La cima è orizzontale e si raccorda davanti e dietro. Nella spondina, a 56 mm dall'asse, c'è un
  secondo Sanwa OBSF-30 con l'asse lungo X e il pulsante verso la mano. La ghiera è incassata di 2 mm, così il
  pannello a scatto resta da 3. Spostando la mano a destra di circa 13 mm, il lato del mignolo lo preme. Gira e frena
  con la manopola, quindi il cavo deve essere flessibile e avere un po' di gioco.
- **Stampa:** sul fianco destro (spondina sul piatto). È una lamina curva, quindi servono un po' di supporti sotto la S.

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
  - le gambe stanno dietro y 47, quindi dalle finestre laterali del vano si raggiunge ancora l'elastico.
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
| 3 | Viti M8×80 testa esagonale **parzialmente filettata** (DIN 931, classe 8.8): perno freno, 2 perni molle |
| 1 | Vite M8×100 testa esagonale parzialmente filettata (DIN 931, 8.8): albero acceleratore |
| 4 | Dadi M8 autobloccanti |
| 3 | Rondelle M8 |
| 4 | Grani M3×5 (fissano i manicotti) |
| 2 | Potenziometri B10K lineari Ø16, albero 6 mm **lungo 15 mm** (o 20 accorciato a 15), boccola M7 con dado |
| 1 | Vite **M5×50** + dado autobloccante M5 + rondella M5 (`Fre_ViteBlocco`: fissa il tenone del blocco acceleratore nella forcella in cima al braccio, e con lui le gambe della torretta del bottone) |
| 1 | Vite M5×40 + dado autobloccante M5 + rondella M5 (`Base_ViteTensione`: tendimolla) |
| 1 | Vite M5×40 (`Acc_PernoBarra`: cerniera della barra, avvitata nella guancia DX della torretta, senza dado) |
| 2 | Bottoni arcade Sanwa OBSF-30 (o compatibili Ø30 a scatto, pannello 3 mm): uno nella torretta (barra sul dorso), uno nella spondina della manopola |
| 2 | Molle a trazione uguali, con ganci per perno M8 (foro gancio ≥ 9 mm): Ø esterno 13 mm, L0 gancio-gancio 48 mm, **rigidità 5 N/mm**, **carico massimo ≥ 125 N**, **allungamento ammesso ≥ 25 mm** (con il tendimolla al massimo arrivano a +24,5) |
| 2+ | Elastici per capelli piccoli in gomma (Ø circa 10–15 mm) oppure O-ring NBR 10×1,5: uno montato, gli altri di ricambio |
| 14 | Viti da legno 4×16 (12 per la piastra, 2 per la manopola sull'adattatore) |
| 1 | Piastra di base stampata `Base_Piastra`, 134×147×12 mm (sostituisce il multistrato) |

## Parti da stampare
`Base_Culla`, `Base_SupportoPot_Freno`, `Base_AncoraMolle`, `Base_Carrello`, `Base_Pomello`, `Base_PadRiposo` e `Base_PadFinecorsa` (in TPU),
`Acc_Supporto`, `Acc_Torretta`, `Acc_Barra`, `Acc_Tamburo`, `Acc_Giunto`, `Fre_Giunto` (manicotti), `Acc_Manopola` (con il mozzo), `Fre_Braccio`,
4 distanziali `Fre_Distanziale_*`, `Acc_Distanziale_A/B/C`.
Sono tutte mesh chiuse (manifold), esportabili per lo slicer.
Gli STL, un file per pezzo, già orientati per la stampa (in mm, centrati, appoggiati a z = 0), si rigenerano in
`hardware/stl/` con `blender -b hardware/blender/asnuovagen.blend --python hardware/blender/scripts/export_stl.py`.
Brim consigliato su `Acc_Torretta` e `Fre_Braccio` (alti ~100 mm su poco appoggio), `Acc_Tamburo` e i pad TPU (in piedi).
`Acc_Manopola` esce con i microsupporti già nel file (ugello 0.8, layer 0,67, linea 1,0, profilo Orca `pla067ly`):
costole verticali da una linea (1,2 mm) a griglia di 5 mm, solo dal piatto, un layer vuoto sotto il pezzo e 1 mm dalle
pareti, sotto il mozzo svasate a piramide. Si sostiene solo ciò che sporge oltre 50° dalla verticale (le rampe a 45°
no). In Orca: supporti dello slicer spenti, generatore pareti Arachne (o "rileva pareti sottili" con classic), brim.
La versione senza costole è in `hardware/stl/senza_supporti/`. Quali pezzi le ricevono: `SUPPORTI` in `export_stl.py`.

## Da rivedere più avanti
- Design estetico e verifica delle forze (spessori delle parti stampate).
- Le molle nel modello sono solo rappresentative e non si deformano durante la simulazione.
- **Firmware:** oggi espone solo l'asse dell'acceleratore (X). Per il freno serve un secondo asse HID e la
  relativa calibrazione.
