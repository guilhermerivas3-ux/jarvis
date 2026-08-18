"""
monitor.py - Monitor de CPU/RAM/disco com alerta local (zero tokens)

Cada execucao checa os limites e, se excedidos, registra em alerts.log
e tenta mostrar um alerta nativo do Windows (msg). Agendado a cada 5 min.
Uso: python monitor.py
"""
import os
import time
import subprocess
import datetime

try:
    import psutil
except ImportError:
    raise SystemExit("pip install psutil")

LIMITS = {"cpu": 90.0, "ram": 85.0, "disk": 90.0}
ALERT_LOG = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "alerts.log")


def _log(msg: str):
    line = f"[{datetime.datetime.now().strftime('%d/%m %H:%M:%S')}] {msg}"
    with open(ALERT_LOG, "a", encoding="utf-8") as f:
        f.write(line + "\n")
    print(line)


def _notify(title: str, msg: str):
    try:
        subprocess.Popen(
            ["msg", os.environ.get("USERNAME", "pc"), f"{title}\n{msg}"],
            creationflags=subprocess.CREATE_NO_WINDOW,
        )
    except Exception:
        pass


def run() -> list:
    alerts = []

    cpu = psutil.cpu_percent(interval=1)
    if cpu >= LIMITS["cpu"]:
        alerts.append(("CPU", cpu, LIMITS["cpu"]))

    ram = psutil.virtual_memory().percent
    if ram >= LIMITS["ram"]:
        alerts.append(("RAM", ram, LIMITS["ram"]))

    disk = psutil.disk_usage("C:").percent
    if disk >= LIMITS["disk"]:
        alerts.append(("DISCO", disk, LIMITS["disk"]))

    if alerts:
        for name, val, lim in alerts:
            msg = f"{name} em {val:.0f}% (limite {lim:.0f}%)"
            _log("ALERTA: " + msg)
            _notify("JARVIS - Alerta do sistema", msg)
    else:
        print(f"OK cpu={cpu:.0f}% ram={ram:.0f}% disco={disk:.0f}%")
    return alerts


if __name__ == "__main__":
    run()
