"""
Leitura de sensores do PC.

- CPU uso / RAM .............. psutil
- CPU temperatura / potencia . LibreHardwareMonitor (via pythonnet, precisa admin)
- GPU (uso/mem/temp/W) ....... NVML (nvidia-ml-py); fallback p/ nvidia-smi
"""
import os
import time
import ctypes
import subprocess

HERE = os.path.dirname(os.path.abspath(__file__))
LIB = os.path.join(HERE, "lib")
LOGFILE = os.path.join(HERE, "pc_monitor.log")

# Estimativa do consumo do "resto" do sistema (placa-mae, RAM, SSD/HD,
# ventoinhas, USB...). RAPL/NVML so medem CPU e GPU; ajuste se quiser.
BASE_SYSTEM_W = 22.0


def _log(msg):
    try:
        ts = time.strftime("%Y-%m-%d %H:%M:%S")
        with open(LOGFILE, "a", encoding="utf-8") as f:
            f.write("[%s] %s\n" % (ts, msg))
    except Exception:
        pass


def is_admin():
    try:
        return ctypes.windll.shell32.IsUserAnAdmin() != 0
    except Exception:
        return False


# ----------------------------------------------------------------------------
# CPU uso + RAM (psutil)
# ----------------------------------------------------------------------------
import psutil
psutil.cpu_percent(interval=None)  # "primer": primeira chamada retorna 0.0


def read_cpu_usage():
    return psutil.cpu_percent(interval=None)


def read_ram():
    m = psutil.virtual_memory()
    return m.percent, m.used / (1024 ** 3), m.total / (1024 ** 3)


# ----------------------------------------------------------------------------
# CPU temperatura + potencia (LibreHardwareMonitor)
# ----------------------------------------------------------------------------
_lhm = None
_cpu_hw = None
_cpu_name = "CPU"


def init_lhm():
    """Abre o LibreHardwareMonitor. Retorna True se conseguiu ler a CPU."""
    global _lhm, _cpu_hw, _cpu_name
    if _cpu_hw is not None:
        return True
    try:
        import clr  # pythonnet
        clr.AddReference(os.path.join(LIB, "LibreHardwareMonitorLib.dll"))
        from LibreHardwareMonitor.Hardware import Computer

        c = Computer()
        c.IsCpuEnabled = True
        c.Open()
        _lhm = c
        for hw in c.Hardware:
            if str(hw.HardwareType) == "Cpu":
                _cpu_hw = hw
                _cpu_name = str(hw.Name)
                break
        if _cpu_hw is None:
            _log("LHM aberto mas nenhuma CPU encontrada.")
            return False
        return True
    except Exception as e:
        _log("init_lhm falhou: %r" % (e,))
        return False


def cpu_name():
    return _cpu_name


def read_cpu_temp_power():
    """Retorna (temp_C, potencia_W); cada um pode ser None."""
    if _cpu_hw is None:
        return None, None
    try:
        _cpu_hw.Update()
    except Exception as e:
        _log("cpu.Update falhou: %r" % (e,))
        return None, None

    temp_pkg = None
    temps = []
    power = None
    power_cores = None
    for s in _cpu_hw.Sensors:
        val = s.Value
        if val is None:
            continue
        val = float(val)
        st = str(s.SensorType)
        name = str(s.Name)
        if st == "Temperature":
            temps.append(val)
            if "Package" in name or "Tdie" in name or "Tctl" in name:
                temp_pkg = val
        elif st == "Power":
            if "Package" in name:
                power = val
            elif "Cores" in name:
                power_cores = val

    temp = temp_pkg if temp_pkg is not None else (max(temps) if temps else None)
    if power is None:
        power = power_cores
    return temp, power


# ----------------------------------------------------------------------------
# GPU (NVML, com fallback p/ nvidia-smi)
# ----------------------------------------------------------------------------
_nvml = None
_gpu_handle = None
_gpu_name = "GPU"
_NOWINDOW = 0x08000000  # CREATE_NO_WINDOW (evita piscar janela do nvidia-smi)


def init_gpu():
    global _nvml, _gpu_handle, _gpu_name
    if _gpu_handle is not None:
        return True
    try:
        import pynvml
        pynvml.nvmlInit()
        _nvml = pynvml
        _gpu_handle = pynvml.nvmlDeviceGetHandleByIndex(0)
        name = pynvml.nvmlDeviceGetName(_gpu_handle)
        _gpu_name = name.decode() if isinstance(name, bytes) else str(name)
        return True
    except Exception as e:
        _log("init_gpu (NVML) falhou, usarei nvidia-smi: %r" % (e,))
        _nvml = None
        _gpu_handle = None
        return False


def gpu_name():
    return _gpu_name


def _read_gpu_nvml():
    n, h = _nvml, _gpu_handle
    util = n.nvmlDeviceGetUtilizationRates(h).gpu
    mem = n.nvmlDeviceGetMemoryInfo(h)
    temp = n.nvmlDeviceGetTemperature(h, n.NVML_TEMPERATURE_GPU)
    try:
        power = n.nvmlDeviceGetPowerUsage(h) / 1000.0
    except Exception:
        power = None
    return {
        "util": float(util),
        "mem_used_gb": mem.used / (1024 ** 3),
        "mem_total_gb": mem.total / (1024 ** 3),
        "temp": float(temp),
        "power_w": power,
    }


def _read_gpu_smi():
    try:
        out = subprocess.check_output(
            ["nvidia-smi",
             "--query-gpu=utilization.gpu,memory.used,memory.total,temperature.gpu,power.draw",
             "--format=csv,noheader,nounits"],
            creationflags=_NOWINDOW, text=True, timeout=4,
        )
        u, mu, mt, t, p = [x.strip() for x in out.strip().splitlines()[0].split(",")]
        def f(x):
            try:
                return float(x)
            except ValueError:
                return None
        return {
            "util": f(u),
            "mem_used_gb": (f(mu) or 0) / 1024.0,
            "mem_total_gb": (f(mt) or 0) / 1024.0,
            "temp": f(t),
            "power_w": f(p),
        }
    except Exception as e:
        _log("nvidia-smi falhou: %r" % (e,))
        return None


def read_gpu():
    """Retorna dict(util, mem_used_gb, mem_total_gb, temp, power_w) ou None."""
    if _gpu_handle is not None:
        try:
            return _read_gpu_nvml()
        except Exception as e:
            _log("read_gpu (NVML) falhou: %r" % (e,))
    return _read_gpu_smi()


# ----------------------------------------------------------------------------
# Snapshot completo
# ----------------------------------------------------------------------------
def estimate_total(cpu_w, gpu_w):
    """Soma componentes medidos + base estimada. None se nada foi medido."""
    if cpu_w is None and gpu_w is None:
        return None
    return BASE_SYSTEM_W + (cpu_w or 0.0) + (gpu_w or 0.0)


def read_all():
    cpu_temp, cpu_w = read_cpu_temp_power()
    gpu = read_gpu() or {}
    ram_pct, ram_used, ram_total = read_ram()
    gpu_w = gpu.get("power_w")
    return {
        "cpu_usage": read_cpu_usage(),
        "cpu_temp": cpu_temp,
        "cpu_power": cpu_w,
        "gpu_usage": gpu.get("util"),
        "gpu_temp": gpu.get("temp"),
        "gpu_power": gpu_w,
        "gpu_mem_used": gpu.get("mem_used_gb"),
        "gpu_mem_total": gpu.get("mem_total_gb"),
        "ram_pct": ram_pct,
        "ram_used": ram_used,
        "ram_total": ram_total,
        "total_power": estimate_total(cpu_w, gpu_w),
        "is_admin": is_admin(),
    }


if __name__ == "__main__":
    # Teste rapido pela linha de comando.
    print("Admin:", is_admin())
    print("LHM CPU:", init_lhm(), "-", cpu_name())
    print("GPU   :", init_gpu(), "-", gpu_name())
    time.sleep(1)
    import json
    print(json.dumps(read_all(), indent=2, ensure_ascii=False))
