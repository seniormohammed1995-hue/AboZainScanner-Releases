"""Tries to lose the data of the cheque register on this machine. Made-up data only. Run from the source folder:
python trial.py <python without the kill test's window> ... prints one line per trial and fails if one fails."""
import os
import random
import shutil
import subprocess
import sys
import tempfile
import time
import traceback
from datetime import date

sys.path.insert(0, os.getcwd())
from openscan.core import cheque_book as B, cheque_store as S  # noqa: E402

TODAY = date(2026, 12, 27)
WRITER = """
import sys
from datetime import date
sys.path.insert(0, ".")
from openscan.core import cheque_book as B
b = B.ChequeBook(sys.argv[1], date(2026, 12, 27))
bank = b.banks()[0]["id"] if b.banks() else b.add_bank("x")
n = len(b.cheques())
while True:
    n += 1
    i = b.add("out", bank, str(n), "party", n * 100, date(2027, 1, 5))
    print(n, flush=True)
    b.move(i, "hand")
"""
bad = 0


def trial(fn):
    global bad
    start = time.time()
    try:
        said = fn()
        print("OK  ", fn.__name__, "-", said, f"({time.time() - start:.1f}s)", flush=True)
    except Exception:
        bad += 1
        print("FAIL", fn.__name__, traceback.format_exc()[-1500:], flush=True)


def new(folder=None):
    b = B.ChequeBook(folder or tempfile.mkdtemp(), TODAY)
    if not b.banks():
        b.add_bank("x")
    return b


def put(b, n):
    return b.add("out", b.banks()[0]["id"], str(n), "party", 100, date(2027, 1, 5))


def killed_60_times():
    folder, last, rnd = tempfile.mkdtemp(), 0, random.Random(7)
    for _ in range(60):
        p = subprocess.Popen([sys.executable, "-c", WRITER, folder], stdout=subprocess.PIPE)
        lines = [p.stdout.readline()]
        time.sleep(rnd.random() * 0.15)
        p.kill()
        lines += p.stdout.read().splitlines(True)
        p.wait()
        told = max(int(x) for x in lines if x.endswith(b"\n"))
        b = B.ChequeBook(folder, TODAY)
        n = len(b.cheques())
        assert told <= n <= told + 1 and n >= last, (told, n, last)
        assert [int(c.number) for c in b.cheques()] == list(range(1, n + 1))
        b.close()
        last = n
    return f"{last} cheques, none lost"


def two_copies():
    b = new()
    code = ("import sys; sys.path.insert(0,'.'); from openscan.core import cheque_book as B\n"
            "try: B.ChequeBook(sys.argv[1]); print('opened')\nexcept Exception as e: print(type(e).__name__)")
    said = subprocess.run([sys.executable, "-c", code, b.folder], stdout=subprocess.PIPE).stdout.decode().strip()
    put(b, 1)
    b.close()
    assert said and said != "opened", said
    return said


def deleted_while_open():
    b = new()
    put(b, 1)
    try:
        os.remove(os.path.join(b.folder, S.FILE_NAME))
    except PermissionError:
        put(b, 2)
        b.close()
        return "Windows refuses to delete it"
    b.close()
    return "deleted (not Windows)"


def full_disk():
    disk = os.environ.get("SMALL_DISK")
    if not disk:
        return "SKIPPED, no small disk"
    b = new(os.path.join(disk, "reg"))
    ids = [put(b, n) for n in range(1, 6)]
    filler = os.path.join(disk, "filler")
    size = 1 << 20
    with open(filler, "wb", buffering=0) as fh:
        while size:
            try:
                if fh.write(b"0" * size) < size:
                    size //= 2
            except OSError:
                size //= 2
    said, n = None, 5
    try:
        for n in range(6, 3000):
            put(b, n)
    except B.SaveError as e:
        said = str(e)
    assert said, f"never filled, {n}"
    before = len(b.cheques())
    assert before == n - 1, (before, n)
    warn = b.daily_backup()
    b.close()
    os.remove(filler)
    b = new(b.folder)
    assert len(b.cheques()) == before
    b.move(ids[0], "hand")
    b.close()
    return f"stopped at cheque {n}, told the user, all {before} there; backup said: {bool(warn)}"


def damaged_everywhere():
    b, rnd, caught, same = new(), random.Random(3), 0, 0
    for n in range(1, 120):
        put(b, n)
    copy = b.backup_now(os.path.join(b.folder, "usb"))
    b.close()
    live = os.path.join(b.folder, S.FILE_NAME)
    whole = open(live, "rb").read()
    for i in range(150):
        data = bytearray(whole)
        if i % 3 == 0:
            data = data[:rnd.randrange(1, len(data))]
        else:
            at = rnd.randrange(len(data))
            data[at:at + 200] = os.urandom(200)
        open(live, "wb").write(data[:len(whole)])
        try:
            x = B.ChequeBook(b.folder, TODAY)
            got = [(c.number, c.amount, c.party) for c in x.cheques()]
            x.close()
            assert got == [(str(n), 100, "party") for n in range(1, 120)], f"wrong data shown as good, round {i}"
            same += 1
        except S.DamagedFile:
            caught += 1
        for name in os.listdir(b.folder):
            if name.startswith(S.FILE_NAME + "-"):
                os.remove(os.path.join(b.folder, name))
    open(live, "wb").write(b"rubbish")
    S.restore(copy, b.folder)
    x = B.ChequeBook(b.folder, TODAY)
    assert len(x.cheques()) == 119
    x.close()
    return f"{caught} caught, {same} hit unused space and changed nothing, restored from the copy"


def network_backup():
    share = os.environ.get("SHARE")
    if not share:
        return "SKIPPED, no share"
    b = new()
    put(b, 1)
    path = b.backup_now(share)
    assert S.verify(path)["cheques"] == 1
    b.close()
    x = new()
    x.restore(path)
    assert len(x.cheques()) == 1
    x.close()
    return "written to a network path, checked and restored"


def long_arabic_folder():
    b = new(os.path.join(tempfile.mkdtemp(), "شيكات # المكتب % 50 ؟".replace("؟", ""), "سجل"))
    put(b, 1)
    p = b.backup_now(os.path.join(os.path.dirname(b.folder), "نسخة احتياطية"))
    assert S.verify(p)["cheques"] == 1
    b.close()
    return "fine"


def speed():
    b = new()
    start = time.time()
    for n in range(300):
        put(b, n)
    save = (time.time() - start) / 300
    b._read = None
    start = time.time()
    b.cheques()
    read = time.time() - start
    b.close()
    assert save < 0.5, save
    return f"a save {save * 1000:.0f} ms, reading 300 cheques {read * 1000:.0f} ms"


for t in (killed_60_times, two_copies, deleted_while_open, full_disk, damaged_everywhere, network_backup,
          long_arabic_folder, speed):
    trial(t)
print("python", sys.version.split()[0], sys.maxsize > 2**32 and "64-bit" or "32-bit", "FAILED %d" % bad if bad else "ALL OK")
sys.exit(bool(bad))
