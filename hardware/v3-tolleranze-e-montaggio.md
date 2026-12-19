# Leva v3: tolleranze, montaggio e verifiche

![La leva v3 dal lato mano e dal lato opposto](immagini/leva_v3_insieme.jpg)

Modello: [blender/asnuovagen_v3.blend](blender/asnuovagen_v3.blend).

Tre corpi stampati, **Base**, **Leva** e **Manopola**, sostituiscono i sette pezzi grandi della v2. Assi, corse, cuscinetti,
ammortizzatori, potenziometri, pulsanti e fori sul banco sono quelli della v2.

Restano alcuni pezzi piccoli: l'**Innesto**, cioè la metà fissa dell'attacco rapido (ruota con l'albero del gas, quindi non può
essere un tutt'uno con la leva), i due giunti dei potenziometri, i due distanziali e il pad in TPU.

Le misure sono lette sul modello 3D con `check_v3.py`, che chiude con **0 problemi**. Sono verifiche sul disegno: nessun pezzo
è ancora stato stampato.

Direzioni: *lato mano* è dove siede chi guida; destra e sinistra sono le sue.

## 1. Regole delle tolleranze

| Tipo di accoppiamento | Regola | Da dove viene |
|---|---|---|
| Fori per viti e alberi | +0,75 sul diametro | regola della v2, ugello 0,8 |
| Sedi dei 608 | 23,15 per un cuscinetto da 22 | con 22,15 non entravano (prova del 28/11) |
| Dadi incastrati | +0,4 sulla chiave | entrano a mano e non girano |
| Fessure degli occhielli | 5,4 per un occhiello da 5 | come la v2 |
| Coda di rondine | circa 0,4 per lato, misurato ad angolo retto con le facce | come la manopola sul mozzo della v2 |
| Pulsanti | +0,2 sul diametro | come la v2 |

## 2. Tolleranze pezzo per pezzo

Diametri e larghezze in mm.

### Base

| Dove | Sede | Pezzo | Gioco |
|---|---|---|---|
| 2 sedi dei 608 | 23,15 | 22 | 1,15 |
| Leva fra i due 608, in larghezza | 46,0 | 45,7 | 0,30 in tutto |
| Boccola del potenziometro | 7,75 | 7 | 0,75 |
| Corpo del potenziometro nel cappuccio | 18,8 | 17 | 1,8 |
| Fessura dell'occhiello | 5,4 | 5 | 0,4 |
| Vite M3 dell'ammortizzatore | 3,75 | 3 | 0,75 |
| Dado M3 | 5,9 | 5,5 | 0,4, incastrato |
| 4 viti M6 nella base | 6,75 | 6 | 0,75 |
| 4 dadi M6 nei mozzi della base | 10,4 | 10 | 0,4, incastrati |

### Leva

| Dove | Sede | Pezzo | Gioco |
|---|---|---|---|
| 2 sedi dei 608 | 23,15 | 22 | 1,15 |
| Perno M8×80 | 8,75 | 8 | 0,75 |
| Boccola del potenziometro | 7,75 | 7 | 0,75 |
| Corpo del potenziometro nel cappuccio | 18,8 | 17 | 1,8 |
| 2 fessure degli occhielli | 5,4 | 5 | 0,4 |
| 2 viti M3, lato testa / lato filetto | 3,75 / 2,5 | 3 | passa / si avvita nella plastica |

### Innesto

| Dove | Sede | Pezzo | Gioco |
|---|---|---|---|
| M8×100 | 8,75 | 8 | 0,75 |
| Testa della M8×100 | 13,75 | 13 | 0,75, incastrata |
| Fessura dell'occhiello | 5,4 | 5 | 0,4 |
| Vite M3, lato testa / lato filetto | 3,75 / 2,5 | 3 | passa / si avvita nella plastica |

### Manopola

| Dove | Sede | Pezzo | Gioco |
|---|---|---|---|
| Coda di rondine: fianchi / dietro / in cima | | | 0,36 per lato (0,46 in orizzontale) / 0,37 / 0,26 |
| Dente della linguetta | | | prende 1,7 mm nella gola |
| Dado M3 del grano | 5,9 | 5,5 | 0,4, incastrato |
| 2 pulsanti Sanwa da 30 | 30,2 | 30 | 0,2 |

Il gioco serve perché la manopola scenda anche con le imprecisioni della stampa. Poi lo toglie il grano, che spinge la coda di
rondine contro i suoi due fianchi inclinati, come un cuneo.

### Giunti dei potenziometri

| Dove | Sede | Pezzo | Gioco |
|---|---|---|---|
| M8 | 8,75 | 8 | 0,75 |
| Dado M8 autobloccante | 13,4 | 13 | 0,4, incastrato |
| Alberino del potenziometro | 6,75 | 6 | 0,75, lo stringono 2 grani M3 |

### Parti che si muovono

Sull'intera corsa di freno e gas, in 35 posizioni, non si tocca nulla. I passaggi più stretti sono 1,0 mm fra innesto e leva,
1,0 mm fra l'ammortizzatore del gas e la leva, 1,1 mm fra leva e base.

## 3. Potenziometri: dadino e accoppiamento con la M8

![Sezione lungo l'asse del gas](immagini/leva_v3_sezione_gas.jpg)

![Sezione lungo l'asse del freno](immagini/leva_v3_sezione_freno.jpg)

| | Freno | Gas |
|---|---|---|
| Spessore della parete | 3,2 | 3,2 |
| Filetto che sporge, per rondella (0,5) e dadino (2) | 3,0 | 3,0 |
| Spazio fra parete e giunto, per dadino e chiave | 6,8 | 6,3 |
| Alberino dentro il giunto | 7,0 | 7,5 |
| Spazio fra la punta della M8 e l'alberino | 3,6 | 2,2 |
| Sede del dentino antirotazione, che sporge 1,9 | 2,2 | 2,2 |

- **Dadino:** si stringe dalla finestra con una chiave aperta da 10, con ganasce spesse fino a 5 mm, a scatti di 30°. Il
  dentino tiene fermo il corpo.
- **Accoppiamento:** la M8 entra nel giunto da una parte e si blocca nel suo dado incastrato. L'alberino entra dall'altra e lo
  stringono i grani. Le due punte non si toccano nemmeno con una M8×100 al massimo della norma (101,75 mm).
- Le quote sono quelle del [disegno del WH148](https://www.handsontec.com/dataspecs/passive/WH148%20Pot-meter.pdf): boccola
  lunga 6,2 mm, dentino a 7,8 mm dal centro. Prima di stampare conviene misurare i tuoi.

## 4. Chi tiene ferma ogni vite

| Vite | Testa | Dado o filetto |
|---|---|---|
| M8×80, perno del freno | chiave o bussola da 13, da destra | dado incastrato nel giunto; il giunto si tiene con una brugola da 4 infilata nei suoi fori |
| M8×100, albero del gas | incastrata nell'innesto | dado incastrato nel giunto, che si gira con la brugola da 4 |
| M3×16, ammortizzatore del freno sulla leva | brugola, da destra | nella plastica |
| M3×16, ammortizzatore del freno sulla base | brugola, da sinistra | dado incastrato, entra da destra |
| M3×16, ammortizzatore del gas sull'innesto | brugola, dal lato opposto alla mano | nella plastica |
| M3×20, ammortizzatore del gas sulla leva | brugola, dal lato mano | nella plastica |
| 2 potenziometri | il dentino ferma il corpo | dadino con chiave da 10, dalla finestra |
| 4 viti M6 | chiave da 10, da sotto il tavolino, con rondella larga | dadi M6 incastrati nei mozzi della base, messi dall'alto |
| Grano della manopola | brugola da 1,5, dal lato mano | dado incastrato nella manopola |

## 5. Montaggio

![Tutti i pezzi separati](immagini/leva_v3_esploso.jpg)

**Base**

1. Pad in TPU nella sua tasca. I quattro dadi M6 nei mozzi, dall'alto: meglio ora, a leva montata ci si arriva peggio.
2. I due 608: scendono nella fessura e si spingono in fuori, uno per lato.
3. Giunto del freno, con il dado M8 già dentro, dalla finestra di sinistra.

**Leva, sul banco**

4. Un 608 dal naso. Dalla finestra in alto, nell'ordine: distanziale, secondo 608, giunto del gas con il suo dado.
5. M8×100 nell'innesto, poi l'innesto nel naso della leva, a metà corsa del gas. Si avvita girando l'innesto. Quando il suo
   dente arriva alla leva mancano circa 3 giri: si finisce girando il giunto con la brugola da 4, 60° per volta.
6. Rondella e dadino del potenziometro dalla finestra, poi il potenziometro da dietro, con i terminali in giù. Alberino a metà
   corsa, si stringono i 2 grani e solo dopo il dadino: così il potenziometro si centra da solo.
7. Ammortizzatore del gas: prima l'occhiello in alto, sull'innesto. Poi quello in basso entra nella leva da destra,
   comprimendo di circa 1,5 mm.

**Insieme**

8. La leva scende nella base inclinata in avanti di circa 15°.
9. M8×80 con il suo distanziale, da destra.
10. Potenziometro del freno come quello del gas, con i terminali dal lato opposto alla mano.
11. Ammortizzatore del freno: prima l'occhiello sulla leva, poi quello sulla base, che entra dall'alto.
12. Quattro viti M6 da sotto il tavolino, con rondella larga, nei dadi dei mozzi (fori a 90 × 70 mm).
13. Pulsanti negli anelli, a scatto, dal lato mano.
14. Nella manopola il dado M3 entra dal lato della coda di rondine, il grano dal lato mano: va avvitato lasciandolo tutto
    indietro. La manopola scende sull'innesto fino al clic, poi si stringe il grano piano: basta che sparisca il gioco.

![L'attacco rapido: innesto, sede nella manopola, linguetta e grano](immagini/leva_v3_attacco_rapido.jpg)

**Per togliere la manopola:** un giro indietro al grano, si tira la linguetta verso la mano e si alza.

## 6. Funzioni della v2

| Funzione | Nella v3 |
|---|---|
| Freno 0–30°, gas 0–40° | uguali, con le stesse battute (pad in TPU e dente) |
| Corsa e posizione degli ammortizzatori | uguali |
| Superficie dove appoggia la mano | scarto medio 0,16 mm |
| Apertura dell'anello del pollice | uguale entro 0,1 mm dove il pollice spinge |
| Posizione dei due pulsanti | sul dorso uguale; quello del mignolo **girato di 37°** attorno all'asse verticale (18/12, dopo la prova della mano): il bordo verso le dita resta dov'era, quello verso il polso si allontana dalla mano di circa 20 mm |
| Spazio per le dita davanti alla presa | a destra dell'attacco uguale entro 1 mm, a sinistra sempre più di 20 mm. Al centro, per circa 20 mm, c'è la coda di rondine, dove nella v2 c'erano mozzo e viti |
| Fissaggio | **cambiato** (18/12): non più 4 viti da legno a 106 × 88 mm sul banco, ma 4 viti M6 da sotto il tavolino di ferro, fori a 90 × 70 mm |
| Regolazione in altezza del pulsante sul dorso (±6 mm) | **non c'è più**: l'anello è fuso con la manopola, a metà della vecchia regolazione. Un'altra altezza va decisa prima di stampare |

### Corretto rispetto alla v2

- Tre forcelle su quattro avevano la bocca più stretta dell'occhiello, di 0,7, 0,9 e 1,8 mm: l'ammortizzatore non entra
  senza forzare la plastica.
- La parete dei potenziometri era di 4 mm: restavano 2,2 mm di filetto per rondella e dadino, che ne chiedono 2,5.
- Per la chiave del dadino c'erano 3,5–4 mm: ora sono più di 6. Il dentino antirotazione non aveva una sede.
- Fra la punta della M8×100 e l'alberino c'erano 0,7 mm, meno della tolleranza di lunghezza della vite.
- I giunti non avevano un punto dove tenerli fermi mentre si serra.

## 7. Viti e dadi

| Servono | Non servono più |
|---|---|
| 1 × M8×80 e 1 × M8×100, con dado autobloccante | 2 × M5×40 e 1 × M5×50 con dadi |
| 3 × M3×16 e 1 × M3×20, testa cilindrica | 2 × M3×25 |
| 2 × dado M3 (base, manopola) | 2 × M3×16 svasate con rondelle e dadi |
| 5 × grano M3×5 (2 per giunto, 1 nella manopola) | 1 × vite da legno 4×16 |
| 4 × vite M6 lunga quanto il tavolino + 16 mm circa, con rondella larga e dado M6 | 4 × vite da legno Ø4 svasata |

## 8. Solidità

Punto più debole di ogni parte, v2 → v3. La resistenza è il modulo di resistenza a flessione nella direzione meno favorevole.

| Parte | Area (mm²) | Resistenza (mm³) |
|---|---|---|
| Gambe della leva | 432 → 790 | 1498 → 2652 |
| Leva attorno ai cuscinetti del gas | 450 → 564 | 2241 → 3541 |
| Collo dell'innesto | 129 → 187 | 253 → 279 |
| Braccio dell'ammortizzatore del gas | 126 → 197 | 172 → 358 |
| Spalla destra della base | 120 → 134 | 185 → 200 |
| Spalla sinistra della base | 118 → 203 | 182 → 291 |
| Attacco dell'ammortizzatore sulla base | 128 → 231 | 355 → 620 |
| Presa della manopola | 318 → 365 | 1388 → 1722 |

In quattro punti singoli la v3 è più sottile della v2 nello stesso punto, al massimo del 15%. Restano tutti più robusti del punto
più debole della v2.

## 9. Stampa

Gli STL sono in [stl/v3/](stl/v3/), in millimetri e già girati nel verso di stampa. Non contengono supporti: li aggiunge lo
slicer.

| File | Come poggia | Altezza | Supporti | Brim | PLA | Tempo |
|---|---|---|---|---|---|---|
| [Base](stl/v3/stampante_grande/Base.stl) | in piano | 61 mm | 2 g | no | 234 g | 3 h |
| [Leva](stl/v3/stampante_grande/Leva.stl) | sul fianco sinistro, retta dai supporti | 59 mm | 14 g | sì | 161 g | 2 h 25 |
| [Manopola](stl/v3/stampante_grande/Manopola.stl) | su tre punti: bordo basso della presa e due punti dell'anello del mignolo | 127 mm | da rifare | sì, **15 mm** | da rifare | da rifare |
| [Innesto](stl/v3/stampante_piccola/Innesto.stl) | in piedi sulla coda di rondine | 56 mm | 2 g | sì | 29 g | 30 min |
| [Acc_Giunto](stl/v3/stampante_piccola/Acc_Giunto.stl), [Fre_Giunto](stl/v3/stampante_piccola/Fre_Giunto.stl) | in piedi sul lato del cuscinetto | 29 mm | 1 g l'uno | sì | 6 g l'uno | 10 min l'uno |
| [Acc_Distanziale](stl/v3/stampante_piccola/Acc_Distanziale.stl), [Fre_Distanziale](stl/v3/stampante_piccola/Fre_Distanziale.stl) | in piedi | 28 e 2 mm | no | sì | 3 g in tutto | 10 min |
| [Base_Pad_TPU](stl/v3/stampante_piccola/Base_Pad_TPU.stl) | di taglio | 26 mm | no | sì | in **TPU** | 10 min |

La colonna PLA è il pezzo finito: supporti e brim sono in più. Tutto il piatto in PLA consuma circa 560 g in 7 ore e 35.

- [piatto_v3_corretto.3mf](stl/v3/piatto_v3_corretto.3mf): progetto OrcaSlicer con gli 8 pezzi in PLA già disposti sul piatto e le
  impostazioni qui sotto. È la via più semplice.
- `stl/v3/piatto_v3.stl`: tutti i 9 pezzi su un piatto da 320 × 320, per altri slicer. "Dividi in oggetti" li separa. Il pad va
  tolto da lì, perché è in TPU. Pesa 86 MB, quindi non è su GitHub: si crea con `export_piatto_v3.py` (sezione 10).

Distanziali e pad sono identici a quelli della v2: se ci sono già, non vanno ristampati. I due giunti invece sono cambiati.

Pesi e tempi sono di OrcaSlicer con il profilo `pla067ly` (ugello 0,8, strato 0,67) e queste modifiche:

- **Supporti attivati**, ad albero, angolo soglia 30°. Nel profilo sono spenti, ma la leva non si può stampare senza: tocca il
  piatto solo con un anello da 12 mm. Non alzare la soglia per la manopola: già a 35° lo slicer riempie di supporto la sede della
  coda di rondine e le fessure della linguetta, dove è difficile da togliere.
- **Brim esterno da 8 mm, impostato a mano**, e da **15 mm sulla manopola**. Con "automatico" lo slicer non lo mette su leva e
  innesto. La manopola è alta e tocca il piatto in soli 1 cm²: è il brim a tenerla in piedi. La base non ne ha bisogno.
- **4 pareti e 30% di riempimento**, al posto di 2 e 15%: leva, innesto e giunti lavorano a flessione.

Durante i primi strati conviene guardare leva e manopola: se il brim o i supporti si staccano, meglio fermare la stampa.

La coda di rondine è l'unico accoppiamento non ancora provato in stampa. Conviene stampare per primi Innesto e Manopola (2 ore) e
provarli insieme prima degli altri pezzi.

## 10. Rifare il modello e i controlli

```bash
S=hardware/blender/scripts
blender -b hardware/blender/asnuovagen_v2.blend --python $S/build_v3.py -- salva   # non modifica la v2
blender -b hardware/blender/asnuovagen_v3.blend --python $S/check_v3.py
blender -b hardware/blender/asnuovagen_v3.blend --python $S/export_piatto_v3.py   # STL
```
