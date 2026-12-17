#!/usr/bin/env python3
"""ESP32 DevKit V1: stato, test, backup, caricamento e ripristino. Funziona su Windows e su Linux.

  scheda_v1.py porte                elenca le porte seriali e indica quella della DevKit
  scheda_v1.py stato                legge versione e valori (non scrive nulla)
  scheda_v1.py test [--secondi N]   mostra dal vivo potenziometri e pulsanti (non scrive nulla)
  scheda_v1.py backup               copia tutta la flash (4 MB) in firmware/backup/ (solo lettura della scheda)
  scheda_v1.py carica [--bin F]     scrive SOLO l'applicazione (0x20000): calibrazione e Wi-Fi restano
  scheda_v1.py ripristina [BACKUP]  rimette tutta la flash com'era nel backup e la verifica

La porta si trova da sola (COM3, /dev/ttyUSB0...); se ce n'e' piu' d'una si sceglie con --port.
carica e ripristina chiedono conferma (--si la salta) e usano solo un backup integro di QUESTA scheda:
se carica non lo trova, lo fa prima di scrivere. Serve: pip install -r firmware/scripts/requirements.txt
"""
import argparse, datetime, glob, hashlib, os, re, subprocess, sys, time

try:
    import serial
    from serial.tools import list_ports
except ImportError:
    sys.exit("Manca pyserial: pip install -r firmware/scripts/requirements.txt")

QUI = os.path.dirname(os.path.abspath(__file__))
FIRMWARE = os.path.normpath(os.path.join(QUI, ".."))
BACKUP_DIR = os.path.join(FIRMWARE, "backup")
APP_PIO = os.path.join(FIRMWARE, ".pio", "build", "esp32-wroom-32", "firmware.bin")
APP_DIST = os.path.join(FIRMWARE, "dist", "devkit-v1", "firmware.bin")
APP_OFFSET, APP_MAX, FLASH = 0x20000, 0x1F0000, 4 * 1024 * 1024
USB_SERIALI = {(0x10C4, 0xEA60): "CP210x", (0x1A86, 0x7523): "CH340", (0x1A86, 0x55D4): "CH9102"}


def porte():
    return sorted((p for p in list_ports.comports() if p.vid is not None or p.description not in ("", "n/a")),
                  key=lambda p: p.device)


def trova_porta(scelta):
    if scelta:
        return scelta
    adatte = [p for p in porte() if (p.vid, p.pid) in USB_SERIALI]
    if len(adatte) == 1:
        return adatte[0].device
    elenco = "\n".join(f"  {p.device}  {p.description}" for p in porte()) or "  (nessuna)"
    sys.exit(("Non trovo la DevKit: e' collegata con un cavo USB dati? Serve il driver CP210x?" if not adatte else
              "Piu' di una scheda collegata: scegline una con --port.") + "\nPorte viste:\n" + elenco)


class Seriale:
    def __init__(self, porta):
        self.s = serial.Serial()
        self.s.port, self.s.baudrate, self.s.timeout = porta, 115200, 0.05
        self.s.dtr = self.s.rts = False        # rilasciati: la scheda resta in esecuzione (niente reset ne' bootloader)
        try:
            self.s.open()
        except serial.SerialException as e:
            sys.exit(f"Non riesco ad aprire {porta}: {e}\nSe GasSetup (o un altro programma) e' aperto, va chiuso.")
        time.sleep(1.5)
        self.s.reset_input_buffer()

    def chiedi(self, comando, attesa=1.0):
        self.s.reset_input_buffer()
        self.s.write(comando.encode() + b"\r\n")
        fine, dati = time.monotonic() + attesa, b""
        while time.monotonic() < fine and not dati.endswith(b"\n"):
            dati += self.s.read(512)
        return dati.decode("ascii", "replace").strip()

    def chiudi(self):
        self.s.close()


def esptool(porta, *args, cattura=False):
    r = subprocess.run([sys.executable, "-m", "esptool", "--port", porta, "--baud", "460800", *args],
                       capture_output=cattura, text=True)
    if r.returncode:
        sys.exit(f"esptool si e' fermato ({' '.join(args[:1])}): " + ((r.stdout or "") + (r.stderr or ""))[-800:])
    return r.stdout if cattura else ""


def mac_di(testo):
    m = re.search(r"MAC:\s*([0-9a-fA-F:]{17})", testo)
    return m.group(1).lower() if m else None


def sha256(percorso):
    with open(percorso, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def backup_valido(cartella, mac=None):
    """Percorso dell'immagine se il backup e' integro (e, se dato, della scheda con quel MAC); altrimenti None."""
    try:
        immagine = os.path.join(cartella, "flash-completa.bin")
        with open(os.path.join(cartella, "sha256.txt")) as f:
            atteso = f.read().split()[0]
        with open(os.path.join(cartella, "chip.txt")) as f:
            suo = mac_di(f.read())
    except (OSError, IndexError):
        return None
    if os.path.getsize(immagine) != FLASH or sha256(immagine) != atteso or (mac and suo != mac):
        return None
    return immagine


def backup_di_questa(mac):
    for cartella in sorted(glob.glob(os.path.join(BACKUP_DIR, "*")), reverse=True):
        immagine = backup_valido(cartella, mac)
        if immagine:
            return cartella, immagine
    return None, None


def conferma(testo, si):
    print(testo)
    if not si and input("Scrivi SI per continuare: ").strip() != "SI":
        sys.exit("Annullato, non ho scritto nulla.")


def stato(porta):
    s = Seriale(porta)
    for comando in ("ID?", "GET", "BRAKE?"):
        print(f"{comando:7} {s.chiedi(comando)}")
    s.chiudi()


def test(porta, secondi):
    s = Seriale(porta)
    print(s.chiedi("ID?"))
    if not s.chiedi("STATE").startswith("STATE "):
        sys.exit("Questo firmware non ha il freno (serve la 1.1.0). Usa 'stato'.")
    print("Muovi gas e freno da un estremo all'altro e premi i pulsanti." +
          (f" Registro per {secondi} secondi." if secondi else " Ctrl+C per finire."))
    g, f, visti, fine = [], [], 0, time.monotonic() + (secondi or 1e9)
    try:
        while time.monotonic() < fine:
            v = s.chiedi("STATE").split()
            if len(v) == 11 and v[0] == "STATE":
                adc, gas, gcal, badc, freno, bcal, _, su, giu, btn = map(int, v[1:])
                g.append(adc); f.append(badc); visti |= btn
                riga = (f"gas {adc:4} {gas * 100 // 65535:3}%{'' if gcal else ' (da calibrare)'} | freno {badc:4} "
                        f"{freno * 100 // 65535:3}%{'' if bcal else ' (da calibrare)'} | su {btn & 1} ({su}) giu {btn >> 1} ({giu})")
                print(("\r" + riga + "   ") if not secondi else riga, end="" if not secondi else "\n", flush=True)
            time.sleep(0.05 if not secondi else 0.25)
    except KeyboardInterrupt:
        print()
    s.chiudi()
    if g:
        print(f"\ngas:   ADC da {min(g)} a {max(g)}  (servono almeno 300 conteggi)")
        print(f"freno: ADC da {min(f)} a {max(f)}  (servono almeno 200 conteggi)")
        print(f"pulsanti visti: su={'si' if visti & 1 else 'NO'} giu={'si' if visti & 2 else 'NO'}")


def backup(porta):
    info = esptool(porta, "flash-id", cattura=True)
    mac = mac_di(info)
    if not mac or "Detected flash size: 4MB" not in info:
        sys.exit("La scheda non risponde come una DevKit V1 da 4 MB: mi fermo.\n" + info[-600:])
    cartella = os.path.join(BACKUP_DIR, f"devkit-v1-{datetime.date.today()}-{mac.replace(':', '')[-6:]}")
    os.makedirs(cartella, exist_ok=True)
    immagine = os.path.join(cartella, "flash-completa.bin")
    print(f"Leggo tutta la flash (circa un minuto) in {cartella}")
    esptool(porta, "read-flash", "0x0", hex(FLASH), immagine)
    with open(os.path.join(cartella, "chip.txt"), "w") as f:
        f.write(info)
    with open(os.path.join(cartella, "sha256.txt"), "w") as f:
        f.write(f"{sha256(immagine)}  flash-completa.bin\n")
    if not backup_valido(cartella, mac):
        sys.exit("Backup non valido: mi fermo.")
    print("Backup fatto. Contiene anche il Wi-Fi salvato sulla scheda: non va su GitHub (firmware/backup/ e' ignorata).")
    return cartella, immagine


def scegli_app(scelta):
    app = scelta or (APP_PIO if os.path.exists(APP_PIO) else APP_DIST)
    with open(app, "rb") as f:
        dati = f.read()
    if dati[0] != 0xE9 or dati[12] != 0 or len(dati) > APP_MAX:       # byte 12 = chip: 0 e' l'ESP32 classico
        sys.exit(f"{app} non e' un firmware per la DevKit V1.")
    m = re.search(rb"SETUP-GAS,([0-9.]+),UART", dati)
    return app, len(dati), (m.group(1).decode() if m else "sconosciuta")


def carica(porta, scelta, si):
    app, n, versione = scegli_app(scelta)
    mac = mac_di(esptool(porta, "read-mac", cattura=True))
    if not mac:
        sys.exit("La scheda non risponde: mi fermo.")
    cartella, _ = backup_di_questa(mac)
    if cartella:
        print(f"Backup di questa scheda: {cartella}")
    else:
        print("Nessun backup di questa scheda: lo faccio adesso, prima di scrivere.")
        backup(porta)
    conferma(f"Carico il firmware {versione} ({n} byte, {os.path.relpath(app)}) a {APP_OFFSET:#x}. "
             "Calibrazione e Wi-Fi restano.", si)
    esptool(porta, "write-flash", hex(APP_OFFSET), app)
    time.sleep(2)
    stato(porta)


def ripristina(porta, cartella, si):
    mac = mac_di(esptool(porta, "read-mac", cattura=True))
    if cartella:
        immagine = backup_valido(cartella, mac)
    else:
        cartella, immagine = backup_di_questa(mac)
    if not immagine:
        sys.exit("Non c'e' un backup integro di questa scheda: mi fermo.")
    conferma(f"Riscrivo TUTTA la scheda con {cartella}.", si)
    esptool(porta, "write-flash", "--flash-mode", "keep", "--flash-freq", "keep", "--flash-size", "keep", "0x0", immagine)
    esptool(porta, "verify-flash", "0x0", immagine)
    time.sleep(2)
    stato(porta)


p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
p.add_argument("azione", choices=("porte", "stato", "test", "backup", "carica", "ripristina"))
p.add_argument("backup", nargs="?", help="cartella del backup per ripristina (di solito si trova da sola)")
p.add_argument("--port", help="COM3, /dev/ttyUSB0...; di solito si trova da sola")
p.add_argument("--secondi", type=int, help="test: registra per N secondi invece di aspettare Ctrl+C")
p.add_argument("--bin", help="carica: firmware da scrivere (predefinito: build di PlatformIO se c'e', se no firmware/dist)")
p.add_argument("--si", action="store_true", help="non chiedere conferma (solo dopo averla chiesta all'utente)")
a = p.parse_args()
if a.azione == "porte":
    for q in porte():
        print(f"{q.device:14} {q.description}" + ("   <- DevKit" if (q.vid, q.pid) in USB_SERIALI else ""))
    sys.exit(0)
porta = trova_porta(a.port)
{"stato": lambda: stato(porta), "test": lambda: test(porta, a.secondi), "backup": lambda: backup(porta),
 "carica": lambda: carica(porta, a.bin, a.si), "ripristina": lambda: ripristina(porta, a.backup, a.si)}[a.azione]()
