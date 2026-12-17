# Hardware

![La leva v3](immagini/leva_v3_insieme.jpg)

## Versione attuale: v3

Tre corpi stampati (base, leva, manopola) al posto dei sette pezzi grandi della v2, con la manopola ad attacco rapido.
Assi, corse, cuscinetti, ammortizzatori, potenziometri, pulsanti e fori sul banco sono quelli della v2.

| File | Contenuto |
|---|---|
| [blender/asnuovagen_v3.blend](blender/asnuovagen_v3.blend) | modello completo della v3 |
| [v3-tolleranze-e-montaggio.md](v3-tolleranze-e-montaggio.md) | tolleranze pezzo per pezzo, montaggio, viti, stampa |
| [stl/v3/](stl/v3/) | gli STL divisi per dimensione della stampante e il progetto OrcaSlicer [piatto_v3_corretto.3mf](stl/v3/piatto_v3_corretto.3mf) |
| [presentazione/](presentazione/) | [foglio A3 con le viste](presentazione/leva_v3_viste.pdf) e [video di 11 secondi](presentazione/leva_v3_video.mp4) |
| [immagini/](immagini/) | render: [esploso](immagini/leva_v3_esploso.jpg), [dettagli](immagini/leva_v3_dettagli.jpg), [attacco rapido](immagini/leva_v3_attacco_rapido.jpg), sezioni di [freno](immagini/leva_v3_sezione_freno.jpg) e [gas](immagini/leva_v3_sezione_gas.jpg), [movimento](immagini/leva_v3_movimento.gif) |

```bash
S=hardware/blender/scripts; V3=hardware/blender/asnuovagen_v3.blend
blender -b hardware/blender/asnuovagen_v2.blend --python $S/build_v3.py -- salva   # ricostruisce la v3 (la v2 non cambia)
blender -b $V3 --python $S/check_v3.py                    # tolleranze, collisioni e corse
blender -b $V3 --python $S/export_piatto_v3.py            # STL
blender -b $V3 --python $S/render_tavola_v3.py -- CARTELLA viste   # viste, poi iso e video
python3 $S/tavola_v3_pdf.py CARTELLA hardware/presentazione/leva_v3_viste.pdf
python3 $S/video_v3.py CARTELLA hardware/presentazione/leva_v3_video.mp4
```

## Versione v2

![La leva v2, vista posteriore](immagini/leva_v2_retro.jpg)

| File | Contenuto |
|---|---|
| [blender/asnuovagen_v2.blend](blender/asnuovagen_v2.blend) | meccanica completa: freno 0–30°, gas 0–40° |
| [stl/v2/](stl/v2/) | i 12 pezzi da stampare, divisi per dimensione della stampante |
| [lista-componenti.md](lista-componenti.md) | cosa comprare e cosa stampare |
| [blender/cablaggio.blend](blender/cablaggio.blend) | schema dei collegamenti in 3D, con quattro viste e la tabella dei fili (vale per v2 e v3) |
| [cablaggio/](cablaggio/) | lo stesso schema in PNG: [dall'alto](cablaggio/schema_dall_alto.png), [insieme](cablaggio/schema_insieme.png), [scheda](cablaggio/schema_scheda.png) |
| [immagini/](immagini/) | render della leva e animazione di gas e freno |
| [cad/](cad/FONTI.md) | modello della ESP32 DevKit V1 e la sua provenienza |

**Meccanica in breve:** il braccio del freno ruota in basso su due cuscinetti 608; in cima porta l'albero della manopola
del gas, su altri due 608. Ogni asse ha il suo potenziometro, calettato 1:1 con un giunto stampato, e un ammortizzatore RC che
lo riporta a riposo. Il telaio è un pezzo unico da avvitare su un banco di legno.

## Rigenerare i file

Dalla cartella principale, con Blender 5.2 e il file chiuso nell'interfaccia:

```bash
S=hardware/blender/scripts; V2=hardware/blender/asnuovagen_v2.blend
blender -b $V2 --python $S/build_v2.py -- salva      # ricostruisce la meccanica
blender -b $V2 --python $S/check_v2.py               # collisioni e battute su tutta la corsa
blender -b $V2 --python $S/export_piatto_v2.py       # STL
blender -b --factory-startup --python $S/build_cablaggio.py   # schema di cablaggio
blender -b hardware/blender/cablaggio.blend --python $S/render_cablaggio.py   # immagini dello schema
blender -b $V2 --python $S/render_promo.py            # render di presentazione
```

`export_piatto_v2.py` crea anche `stl/v2/piatto_v2.stl`, con tutti i pezzi su un piatto solo. Supera i 100 MB ammessi da
GitHub, quindi è escluso dalla repo.

## Versione precedente: v1

[blender/asnuovagen.blend](blender/asnuovagen.blend), descritta in [blender/meccanica.md](blender/meccanica.md), con gli STL in
[stl/](stl/) e la [lista componenti v1](lista-componenti-v1.md). L'[animazione di montaggio](animazione/montaggio_anteprima.mp4)
riguarda la v1. La [lista d'acquisto](lista-acquisto.md) è dell'idea iniziale, una pedaliera.
