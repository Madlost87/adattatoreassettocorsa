# Lista della spesa – Pedaliera ESP32 + cambio sequenziale

> Lista dell'**idea iniziale** (pedaliera modulare), superata. Quella attuale è [lista-componenti.md](lista-componenti.md).

Prezzi indicativi (EUR, 2026) da store tipo AliExpress/Amazon/negozi di elettronica. "Q.tà" include ricambi consigliati.

## 1. Elettronica centralina

| # | Componente | Q.tà | Note / specifiche | Prezzo ind. |
|---|---|---|---|---|
| 1 | ESP32-S3-DevKitC-1 (N8R8 o N16R8) | 1 | Deve avere USB nativo (porta "USB"/OTG). Va bene anche un clone con 2 porte USB-C | 8–15 € |
| 2 | Cavo USB-C **dati** 2 m | 1 | Non "solo ricarica" | 5 € |
| 3 | Connettore GX12 4 poli (coppia maschio da pannello + femmina volante) | 3 | 2 pedali + 1 frizione futura (kit da 5 conviene) | 6–10 € |
| 4 | Resistenze 1 kΩ 1/4 W | 3 | Filtro RC sugli ingressi segnale | kit 3 € |
| 5 | Condensatori ceramici 100 nF | 3 | Filtro RC sugli ingressi segnale | kit 3 € |
| 6 | Basetta millefori 7×9 cm | 1 | Per montare devkit + filtri | 2 € |
| 7 | Strip header femmina 2,54 mm | 2 | Per rendere la devkit estraibile | 1 € |
| 8 | Scatola ABS ~100×70×30 mm | 1 | Oppure stampata in 3D | 4 € |
| 9 | Filo da cablaggio AWG24 + guaina termorestringente | – | Assortimento colori | 6 € |

## 2. Moduli pedale (per 2 pedali)

| # | Componente | Q.tà | Note / specifiche | Prezzo ind. |
|---|---|---|---|---|
| 10 | Potenziometro rotativo lineare **B10K**, albero 6 mm | 4 | 2 + 2 di ricambio. Meglio di qualità (Alps RK09/RK16, Bourns PDB18x) | 1–4 € cad. |
| 11 | Cavo schermato 4 poli (4×0,22 mm²) | 4 m | ~1,5–2 m per pedale | 5 € |
| 12 | Cuscinetti 608ZZ | 4 | 2 per perno pedale | 4 € |
| 13 | Barra filettata o perno M8 + dadi autobloccanti | 1 kit | Perno del pedale | 4 € |
| 14 | Molla a compressione Ø ~20 mm, L ~60 mm | 2–3 | Ritorno pedale; freno più dura | 5 € |
| 15 | Tampone in gomma / poliuretano (bumper) | 1 | Opzionale: sensazione progressiva del freno | 3 € |
| 16 | Ingranaggi o settore dentato (rapporto 1:3–1:6) | 2 set | Stampati in 3D (PETG) oppure ingranaggi modulo 1 | 0–8 € |
| 17 | Base: multistrato 18 mm (~50×30 cm) o profilato alluminio | 1 | + gommini antiscivolo | 10 € |
| 18 | Viteria assortita M3/M4/M5 + inserti filettati | 1 kit | | 8 € |

## 3. Cambio marce (su / giù)

| # | Componente | Q.tà | Note / specifiche | Prezzo ind. |
|---|---|---|---|---|
| 19 | Microswitch a leva (tipo Omron V-156 / D2F) **oppure** pulsante arcade 24/30 mm | 2 (+2) | Microswitch per paddle o leva sequenziale, arcade per pulsantiera | 1–3 € cad. |
| 20 | Connettore GX12 3 poli (coppia) | 1 | Collega i pulsanti alla centralina (UP, DOWN, GND) | 2 € |
| 21 | Cavo 3 poli | 2 m | | 2 € |

## 4. Attrezzi (se non li hai già)

- Saldatore + stagno, pinza spelafili, multimetro
- Trapano e punte (fori pannello GX12: Ø 12 mm)
- Stampante 3D (opzionale, per ingranaggi, leve e scatola)

## Totale stimato

- Elettronica centralina: ~35–50 €
- Meccanica 2 pedali: ~40–55 €
- Cambio: ~5–10 €
- **Totale: ~80–115 €** (meno se hai già viteria, legno, filo, stampante 3D)
