/* Calcolo degli assi: nessuna dipendenza dall'ESP32, cosi' si prova anche sul PC (firmware/test/test_assi.c). */
#pragma once
#include <stdint.h>

#define GAS_MIN_SPAN 300
/* Il freno ruota solo di 30 gradi: circa 400 conteggi ADC su 4095. */
#define BRAKE_MIN_SPAN 200
/* Zona morta del freno, in percento della corsa a ciascun estremo: a riposo resta 0 e a fondo arriva a 100%. */
#define BRAKE_DEADZONE_PERCENT 2

/* Filtro esponenziale in virgola fissa (Q8): a regime arriva al valore vero, senza restare indietro. */
static inline int filter_q8(int filtered, int raw, int weight) {
  return (filtered * (weight - 1) + raw * 256) / weight;
}

/* Da conteggi ADC a 0..65535. Accetta entrambi i versi; 0 se la calibrazione e' troppo stretta. */
static inline uint16_t axis_value(int raw, int minimum, int maximum, int min_span, int deadzone_percent) {
  int span = maximum - minimum;
  int offset = raw - minimum;
  if (span < 0) {
    span = -span;
    offset = -offset;
  }
  if (span < min_span) return 0;
  int dead = span * deadzone_percent / 100;
  offset -= dead;
  span -= 2 * dead;
  if (offset <= 0) return 0;
  if (offset >= span) return UINT16_MAX;
  return (uint32_t)offset * UINT16_MAX / span;
}
