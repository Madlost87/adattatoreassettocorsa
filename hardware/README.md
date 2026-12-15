# Hardware

![La leva v2, vista posteriore](immagini/leva_v2_retro.jpg)

## Versione attuale: v2

| File | Contenuto |
|---|---|
| [blender/asnuovagen_v2.blend](blender/asnuovagen_v2.blend) | meccanica completa: freno 0–30°, gas 0–40° |
| [stl/v2/](stl/v2/) | i 12 pezzi da stampare, divisi per dimensione della stampante |
| [lista-componenti.md](lista-componenti.md) | cosa comprare e cosa stampare |
| [blender/cablaggio.blend](blender/cablaggio.blend) | schema dei collegamenti in 3D, con quattro viste e la tabella dei fili |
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
blender -b $V2 --python $S/render_promo.py            # render di presentazione
```

`export_piatto_v2.py` crea anche `stl/v2/piatto_v2.stl`, con tutti i pezzi su un piatto solo. Supera i 100 MB ammessi da
GitHub, quindi è escluso dalla repo.

## Versione precedente: v1

[blender/asnuovagen.blend](blender/asnuovagen.blend), descritta in [blender/meccanica.md](blender/meccanica.md), con gli STL in
[stl/](stl/) e la [lista componenti v1](lista-componenti-v1.md). L'[animazione di montaggio](animazione/montaggio_anteprima.mp4)
riguarda la v1. La [lista d'acquisto](lista-acquisto.md) è dell'idea iniziale, una pedaliera.
