from __future__ import annotations
import glob
import json
import shutil
from pathlib import Path
from typing import Any
from backend.utils import run_command

def read_sysfs_int(path: Path) -> int | None:
    try:
        if path.exists():
            return int(path.read_text(encoding="utf-8").strip())
    except (OSError, ValueError):
        pass
    return None

def collect_amd_gpu_metrics() -> tuple[list[dict[str, Any]], list[dict[str, Any]], list[str]]:
    gpus: list[dict[str, Any]] = []
    temperatures: list[dict[str, Any]] = []
    notes: list[str] = []

    # 1. Try rocm-smi if available
    rocm_smi_path = shutil.which("rocm-smi")
    if rocm_smi_path:
        output = run_command([rocm_smi_path, "--showuse", "--showtemp", "--showmemuse", "--json"])
        if output:
            try:
                data = json.loads(output)
                idx = 0
                for card_key, info in data.items():
                    if not card_key.startswith("card"):
                        continue
                    
                    util = 0
                    for k, v in info.items():
                        if "use" in k.lower() or "util" in k.lower():
                            try:
                                util = int(float(v))
                            except (ValueError, TypeError):
                                pass
                    
                    temp = 0
                    for k, v in info.items():
                        if "temp" in k.lower():
                            try:
                                temp = int(float(v))
                            except (ValueError, TypeError):
                                pass
                                
                    mem_used = 0
                    mem_total = 0
                    for k, v in info.items():
                        if "vram total used" in k.lower() or "vram memory used" in k.lower():
                            try:
                                mem_used = int(int(v) / (1024 * 1024))
                            except (ValueError, TypeError):
                                pass
                        if "vram total memory" in k.lower() or "vram memory total" in k.lower():
                            try:
                                mem_total = int(int(v) / (1024 * 1024))
                            except (ValueError, TypeError):
                                pass
                    
                    gpu_name = info.get("Card Series") or info.get("Model Number") or f"AMD Radeon GPU {card_key}"
                    parsed = {
                        "index": idx,
                        "uuid": f"AMD-{card_key}",
                        "name": gpu_name,
                        "temperature": temp,
                        "utilization": util,
                        "memoryUsedMiB": mem_used,
                        "memoryTotalMiB": mem_total if mem_total > 0 else 8192,
                        "vendor": "AMD"
                    }
                    gpus.append(parsed)
                    temperatures.append({
                        "chip": parsed["name"],
                        "label": "GPU Core",
                        "category": "GPU",
                        "value": float(parsed["temperature"])
                    })
                    idx += 1
                if gpus:
                    return gpus, temperatures, []
            except Exception as e:
                notes.append(f"Failed to parse rocm-smi JSON: {e}")

    # 2. Sysfs Fallback
    cards = glob.glob("/sys/class/drm/card[0-9]")
    idx = 0
    for card_path_str in sorted(cards):
        card_path = Path(card_path_str)
        device_path = card_path / "device"
        
        busy_path = device_path / "gpu_busy_percent"
        if not busy_path.exists():
            continue
            
        util = read_sysfs_int(busy_path) or 0
        
        temp = 0
        hwmon_dirs = glob.glob(str(device_path / "hwmon/hwmon*"))
        if not hwmon_dirs:
            hwmon_dirs = glob.glob(str(device_path / "hwmon*"))
        
        if hwmon_dirs:
            hwmon_path = Path(hwmon_dirs[0])
            temp_raw = read_sysfs_int(hwmon_path / "temp1_input")
            if temp_raw is not None:
                temp = int(temp_raw / 1000)
                
        vram_used_bytes = read_sysfs_int(device_path / "mem_info_vram_used")
        vram_total_bytes = read_sysfs_int(device_path / "mem_info_vram_total")
        
        mem_used = int(vram_used_bytes / (1024 * 1024)) if vram_used_bytes is not None else 0
        mem_total = int(vram_total_bytes / (1024 * 1024)) if vram_total_bytes is not None else 0
        
        gpu_name = "AMD Radeon GPU"
        try:
            vendor_path = device_path / "vendor"
            device_id_path = device_path / "device"
            if vendor_path.exists() and device_id_path.exists():
                vendor = vendor_path.read_text(encoding="utf-8").strip()
                dev_id = device_id_path.read_text(encoding="utf-8").strip()
                gpu_name = f"AMD GPU ({vendor}:{dev_id})"
        except OSError:
            pass
            
        parsed = {
            "index": idx,
            "uuid": f"AMD-sysfs-{idx}",
            "name": gpu_name,
            "temperature": temp,
            "utilization": util,
            "memoryUsedMiB": mem_used,
            "memoryTotalMiB": mem_total if mem_total > 0 else 8192,
            "vendor": "AMD"
        }
        gpus.append(parsed)
        temperatures.append({
            "chip": parsed["name"],
            "label": "GPU Core",
            "category": "GPU",
            "value": float(parsed["temperature"])
        })
        idx += 1

    if not gpus:
        notes.append("No AMD GPU detected via sysfs or rocm-smi.")
    return gpus, temperatures, notes
