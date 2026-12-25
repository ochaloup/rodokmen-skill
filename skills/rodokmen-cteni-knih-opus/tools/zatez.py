#!/usr/bin/env python3
"""Vejde se na počítač další kniha? Změří po dobu 20 s procesor a volnou paměť (Linux). Konec 0 = ano, 1 = ne, 2 = nezměřeno."""
import os, sys, time

MAX_CPU, MIN_PAMET = 50, 25


def cpu():
    a = list(map(int, open("/proc/stat").readline().split()[1:9]))
    return sum(a), a[3] + a[4]


if not os.path.exists("/proc/stat"):
    print("Tady to neumím změřit, podívej se do správce úloh nebo Monitoru aktivity.")
    sys.exit(2)
c0, n0 = cpu()
time.sleep(20)
c1, n1 = cpu()
vytizeni = 100 * (1 - (n1 - n0) / (c1 - c0))
m = {r.split(":")[0]: int(r.split()[1]) for r in open("/proc/meminfo")}
volno = 100 * m["MemAvailable"] / m["MemTotal"]
print(f"procesor {vytizeni:.0f} % ({os.cpu_count()} jader), volná paměť {m['MemAvailable'] / 1048576:.0f} z {m['MemTotal'] / 1048576:.0f} GB ({volno:.0f} %)")
ok = vytizeni <= MAX_CPU and volno >= MIN_PAMET
print("další kniha se vejde" if ok else f"počkat: mez je procesor do {MAX_CPU} % a volná paměť od {MIN_PAMET} %")
sys.exit(0 if ok else 1)
