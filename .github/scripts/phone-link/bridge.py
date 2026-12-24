"""Lets the emulator's test talk to the desktop's test computer: TCP 47900 <-> its stdin/stdout."""
import socket
import subprocess
import sys
import threading

p = subprocess.Popen([sys.executable, "-u", *sys.argv[1:]], stdin=subprocess.PIPE, stdout=subprocess.PIPE)
s = socket.create_server(("127.0.0.1", 47900))
assert p.stdout.readline().strip() == b"ready"
c, _ = s.accept()


def out():
    for line in p.stdout:
        c.sendall(line)


threading.Thread(target=out, daemon=True).start()
for line in c.makefile("rb"):
    p.stdin.write(line)
    p.stdin.flush()
p.stdin.close()
p.wait(10)
