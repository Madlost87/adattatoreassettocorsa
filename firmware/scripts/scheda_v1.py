#!/usr/bin/env python3
"""ESP32 DevKit V1: stato, test, caricamento e ripristino.

  scheda_v1.py stato                legge versione e valori (non scrive nulla)
  scheda_v1.py test                 mostra dal vivo potenziometri e pulsanti (non scrive nulla)
  scheda_v1.py carica               scrive SOLO l'applicazione (0x20000): calibrazione e Wi-Fi restano
  scheda_v1.py ripristina [BACKUP]  rimette tutta la flash com'era nel backup e la verifica

carica e ripristina chiedono conferma e controllano prima che il backup sia integro e sia di questa scheda.
"""
import argparse, fcntl, hashlib, os, re, select, struct, subprocess, sys, termios, time

QUI = os.path.dirname(os.path.abspath(__file__))
BACKUP = os.path.join(QUI, "..", "backup", "devkit-v1-2026-12-15")
APP = os.path.join(QUI, "..", ".pio", "build", "esp32-wroom-32", "firmware.bin")
APP_OFFSET, APP_MAX = 0x20000, 0x1F0000


class Seriale:
    def __init__(self, porta):
        self.fd = os.open(porta, os.O_RDWR | os.O_NOCTTY | os.O_NONBLOCK)
        c = termios.tcgetattr(self.fd)
        c[0] = c[1] = c[3] = 0
        c[2] = termios.CS8 | termios.CREAD | termios.CLOCAL
        c[4] = c[5] = termios.B115200
        termios.tcsetattr(self.fd, termios.TCSANOW, c)
        # DTR e RTS rilasciati: la scheda resta in esecuzione (non va in reset ne' in bootloader)
        fcntl.ioctl(self.fd, termios.TIOCMBIC, struct.pack("I", termios.TIOCM_DTR | termios.TIOCM_RTS))
        time.sleep(1.5)
        termios.tcflush(self.fd, termios.TCIOFLUSH)

    def chiedi(self, comando, attesa=1.0):
        termios.tcflush(self.fd, termios.TCIFLUSH)
        os.write(self.fd, comando.encode() + b"\r\n")
        fine, dati = time.monotonic() + attesa, b""
        while time.monotonic() < fine and not dati.endswith(b"\n"):
            if select.select([self.fd], [], [], 0.05)[0]:
                dati += os.read(self.fd, 512)
        return dati.decode("ascii", "replace").strip()


def esptool(porta, *args):
    subprocess.run(["esptool", "--port", porta, "--baud", "460800", *args], check=True)


def controlla_backup(porta, cartella):
    immagine = os.path.join(cartella, "flash-completa.bin")
    with open(immagine, "rb") as f:
        dati = f.read()
    with open(os.path.join(cartella, "sha256.txt")) as f:
        atteso = f.read().split()[0]
    if len(dati) != 4 * 1024 * 1024 or hashlib.sha256(dati).hexdigest() != atteso:
        sys.exit("Backup danneggiato: mi fermo.")
    with open(os.path.join(cartella, "chip.txt")) as f:
        mac = re.search(r"MAC:\s*([0-9a-f:]{17})", f.read()).group(1)
    uscita = subprocess.run(["esptool", "--port", porta, "read-mac"], capture_output=True, text=True).stdout
    if mac not in uscita:
        sys.exit("La scheda collegata non e' quella del backup (o non risponde): mi fermo.")
    return immagine


def conferma(testo):
    if input(testo + " Scrivi SI per continuare: ").strip() != "SI":
        sys.exit("Annullato, non ho scritto nulla.")


def stato(porta):
    s = Seriale(porta)
    for comando in ("ID?", "GET", "BRAKE?"):
        print(f"{comando:7} {s.chiedi(comando)}")


def test(porta):
    s = Seriale(porta)
    print(s.chiedi("ID?"))
    if not s.chiedi("STATE").startswith("STATE "):
        sys.exit("Questo firmware non ha il freno (serve la 1.1.0). Usa 'stato'.")
    print("Muovi gas e freno da un estremo all'altro e premi i pulsanti. Ctrl+C per finire.")
    g, f, visti = [], [], 0
    try:
        while True:
            v = s.chiedi("STATE").split()
            if len(v) == 11 and v[0] == "STATE":
                adc, gas, gcal, badc, freno, bcal, _, su, giu, btn = map(int, v[1:])
                g.append(adc); f.append(badc); visti |= btn
                print(f"\rgas {adc:4} {gas * 100 // 65535:3}%{'' if gcal else ' (da calibrare)'} | freno {badc:4} "
                      f"{freno * 100 // 65535:3}%{'' if bcal else ' (da calibrare)'} | su {btn & 1} ({su}) giu {btn >> 1} ({giu})   ",
                      end="", flush=True)
            time.sleep(0.05)
    except KeyboardInterrupt:
        print()
    if g:
        print(f"gas:   ADC da {min(g)} a {max(g)}  (servono almeno 300 conteggi)")
        print(f"freno: ADC da {min(f)} a {max(f)}  (servono almeno 200 conteggi)")
        print(f"pulsanti visti: su={'si' if visti & 1 else 'NO'} giu={'si' if visti & 2 else 'NO'}")


def carica(porta, cartella):
    with open(APP, "rb") as f:
        app = f.read()
    if app[0] != 0xE9 or app[12] != 0 or len(app) > APP_MAX:       # byte 12 = chip: 0 e' l'ESP32 classico
        sys.exit("firmware.bin non valido per la DevKit V1: eseguire pio run -e esp32-wroom-32")
    controlla_backup(porta, cartella)
    conferma(f"Carico {len(app)} byte a {APP_OFFSET:#x}.")
    esptool(porta, "write-flash", hex(APP_OFFSET), APP)
    time.sleep(2)
    stato(porta)


def ripristina(porta, cartella):
    immagine = controlla_backup(porta, cartella)
    conferma("Riscrivo TUTTA la scheda con il backup.")
    esptool(porta, "write-flash", "--flash-mode", "keep", "--flash-freq", "keep", "--flash-size", "keep", "0x0", immagine)
    esptool(porta, "verify-flash", "0x0", immagine)
    time.sleep(2)
    stato(porta)


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("azione", choices=("stato", "test", "carica", "ripristina"))
p.add_argument("backup", nargs="?", default=BACKUP)
p.add_argument("--port", default="/dev/ttyUSB0")
a = p.parse_args()
{"stato": lambda: stato(a.port), "test": lambda: test(a.port),
 "carica": lambda: carica(a.port, a.backup), "ripristina": lambda: ripristina(a.port, a.backup)}[a.azione]()
