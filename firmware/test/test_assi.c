/* Prova sul PC: gcc -Wall -Wextra -Werror -Ifirmware/include firmware/test/test_assi.c -o /tmp/test_assi && /tmp/test_assi */
#include <assert.h>
#include <stdio.h>
#include "assi.h"

static int settle(int from, int raw, int weight) {
  int f = from * 256;
  for (int i = 0; i < 2000; i++) f = filter_q8(f, raw, weight);
  return (f + 128) / 256;
}

int main(void) {
  /* gas: la calibrazione oggi salvata sulla scheda (0..771) */
  assert(axis_value(0, 0, 771, GAS_MIN_SPAN, 0) == 0);
  assert(axis_value(771, 0, 771, GAS_MIN_SPAN, 0) == 65535);
  assert(axis_value(4095, 0, 771, GAS_MIN_SPAN, 0) == 65535);
  /* stessa formula del firmware precedente su tutta la corsa del gas */
  for (int r = 0; r <= 771; r++) assert(axis_value(r, 0, 771, GAS_MIN_SPAN, 0) == (uint32_t)r * 65535 / 771);
  /* potenziometro al contrario */
  assert(axis_value(2000, 2000, 1600, BRAKE_MIN_SPAN, 2) == 0);
  assert(axis_value(1600, 2000, 1600, BRAKE_MIN_SPAN, 2) == 65535);
  assert(axis_value(1800, 2000, 1600, BRAKE_MIN_SPAN, 2) == 32767);
  /* zona morta: 2% di 400 = 8 conteggi */
  assert(axis_value(1608, 1600, 2000, BRAKE_MIN_SPAN, 2) == 0);
  assert(axis_value(1609, 1600, 2000, BRAKE_MIN_SPAN, 2) > 0);
  assert(axis_value(1992, 1600, 2000, BRAKE_MIN_SPAN, 2) == 65535);
  /* corsa troppo stretta o nulla */
  assert(axis_value(100, 0, 199, BRAKE_MIN_SPAN, 2) == 0);
  assert(axis_value(5, 5, 5, BRAKE_MIN_SPAN, 2) == 0);
  /* l'asse non torna mai indietro mentre si preme */
  for (int r = 1; r <= 4095; r++)
    assert(axis_value(r, 1500, 1930, BRAKE_MIN_SPAN, 2) >= axis_value(r - 1, 1500, 1930, BRAKE_MIN_SPAN, 2));
  /* il filtro raggiunge il valore vero in salita e in discesa */
  for (int r = 0; r <= 4095; r += 5) {
    assert(settle(0, r, 8) == r && settle(4095, r, 8) == r);
    assert(settle(0, r, 16) == r && settle(4095, r, 16) == r);
  }
  puts("test_assi: OK");
  return 0;
}
