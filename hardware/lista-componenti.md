# Lista componenti (meccanica v2 + elettronica)

## Elettronica
- 1 × ESP32 DevKit V1, 30 pin, micro-USB, con cavo USB **dati**
- 2 × Potenziometro **B10K** lineare Ø16, albero 6 mm lungo 15 mm, boccola M7
- 2 × Pulsante arcade Sanwa OBSF-30
- 2 × Condensatore ceramico 100 nF (fra D34 e GND, fra D35 e GND, vicino alla scheda)
- 3 × WAGO 221-413, 3 fori: uno per il 3V3 dei potenziometri, uno per il GND dei potenziometri
  (al GND accanto al 3V3), uno per il GND dei pulsanti (al GND accanto a VIN)
- Cavo schermato 4 × 0,22 mm², circa 2 m (schermo a GND solo dal lato dell'ESP32)

## Meccanica
- 4 × Cuscinetto 608ZZ (8 × 22 × 7)
- 2 × Ammortizzatore RC 1/10 (HSP 106004 o compatibile): 90 mm fra i fori, corsa ≥ 22, occhielli da 5 mm con foro Ø3
- 1 × Vite M8×80 testa esagonale + dado autobloccante (perno del freno, dado nel giunto)
- 1 × Vite M8×100 testa esagonale + dado autobloccante (albero del gas, dado nel giunto)
- 2 × Vite M5×40 + dado (supporto del gas sul braccio)
- 1 × Vite M5×50 + dado (attacco degli ammortizzatori sul braccio)
- 2 × Vite M3×25, una con dado (occhielli su mozzo e telaio)
- 1 × Vite M3×20 e 1 × Vite M3×16 (occhielli sull'attacco, filettate nel pezzo)
- 2 × Vite M3×16 a testa svasata + rondella + dado autobloccante (squadretta del pulsante sulla manopola)
- 4 × Grano M3×5 (giunti dei potenziometri)
- 1 × Vite da legno 4×16 (manopola sul mozzo)
- 4 × Vite da legno Ø4 a testa svasata (telaio sul banco; fori a interasse 106 × 88 mm)

## Da stampare
Un pezzo per tipo, STL già orientati in [stl/v2/](stl/v2/).

| Stampante da 320 mm | Stampante da 220 mm |
|---|---|
| Base_Telaio | Acc_Mozzo |
| Fre_Braccio | Fre_AttaccoAmm |
| Acc_Supporto | Acc_SquadraBottone |
| Acc_Manopola | Acc_Giunto, Fre_Giunto |
| | Acc_Distanziale, Fre_Distanziale |
| | Base_Pad (**TPU**) |
