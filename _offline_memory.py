"""Preflight additional working memory used by an offline custom node."""

import torch


def tensor_bytes(tensor):
    return tensor.numel() * tensor.element_size()


def checked_mul(*dims):
    """Multiply positive integer dimensions without silent overflow or negatives."""
    total = 1
    for d in dims:
        d = int(d)
        if d < 0:
            raise ValueError(f"Negative dimension or count: {d}")
        total *= d
    return total


class MemoryBudgetExceeded(RuntimeError):
    """The additional working set does not fit the device budget."""


def _check_cpu_fallback(required_bytes, operation):
    avail = estimate_cgroup_cpu_available_bytes()
    if avail is None:
        return
    if required_bytes > avail:
        raise MemoryBudgetExceeded(
            f"{operation} needs {required_bytes / 2**20:.1f} MiB of additional CPU RAM, "
            f"but the available container budget is {avail / 2**20:.1f} MiB. "
            "Reduce the dimensions, batch size, or frame_load_cap and try again."
        )


def check_allocation(required_bytes, device, operation):
    required_bytes = int(required_bytes)
    if required_bytes <= 0:
        return
    target = torch.get_default_device() if device is None else torch.device(device)
    if target.type == "cpu":
        from comfy import memory_management

        check_cpu = getattr(memory_management, "check_cpu_allocation", None)
        if check_cpu is not None:
            check_cpu(required_bytes, target, operation)
        else:
            _check_cpu_fallback(required_bytes, operation)
        return
    if target.type == "meta":
        return
    if target.type == "mps":
        from comfy import memory_management

        check_cpu = getattr(memory_management, "check_cpu_allocation", None)
        if check_cpu is not None:
            check_cpu(required_bytes, torch.device("cpu"), operation)
        else:
            _check_cpu_fallback(required_bytes, operation)
        if not hasattr(torch.mps, "recommended_max_memory"):
            return
        available = torch.mps.recommended_max_memory() - torch.mps.driver_allocated_memory()
    else:
        from comfy import model_management

        available = model_management.get_free_memory(target)
    available = max(0, int(available))
    # Leave 10% capacity for allocator rounding and neighboring operations. This
    # observation does not reserve memory or replace the model's own budget.
    budget = available - available // 10
    if required_bytes > budget:
        raise MemoryBudgetExceeded(
            f"{operation} needs {required_bytes / 2**20:.1f} MiB of additional memory on "
            f"{target}, but the available budget is {budget / 2**20:.1f} MiB. "
            "Reduce the dimensions, batch size, or frame_load_cap and try again."
        )


def estimate_cgroup_cpu_available_bytes():
    """Return a conservative CPU RAM headroom estimate (respecting cgroup limits).

    Prefers ComfyUI's cgroup-aware `comfy.system_memory.virtual_memory_available()`
    and never includes swap so containers do not thrash or hit cgroup OOM kills.
    """
    try:
        from comfy import system_memory

        avail = int(system_memory.virtual_memory_available())
        # Leave 10% headroom for allocator rounding (consistent with check_allocation)
        return max(0, avail - avail // 10)
    except Exception:
        pass

    candidates = []
    # cgroup v2
    try:
        with open("/sys/fs/cgroup/memory.max", "r", encoding="utf-8") as f:
            raw_max = f.read().strip()
        if raw_max != "max":
            cg_max = int(raw_max)
            with open("/sys/fs/cgroup/memory.current", "r", encoding="utf-8") as f:
                cg_cur = int(f.read().strip())
            reclaimable = 0
            try:
                with open("/sys/fs/cgroup/memory.stat", "r", encoding="utf-8") as f:
                    for line in f:
                        if line.startswith(("inactive_file ", "file ")):
                            parts = line.split()
                            if parts[0] == "inactive_file":
                                reclaimable = int(parts[1])
                                break
            except OSError:
                pass
            cg_avail = max(0, cg_max - max(0, cg_cur - reclaimable))
            candidates.append(cg_avail)
    except (OSError, ValueError):
        pass

    # cgroup v1
    if not candidates:
        try:
            with open("/sys/fs/cgroup/memory/memory.limit_in_bytes", "r", encoding="utf-8") as f:
                cg_max = int(f.read().strip())
            if cg_max < (1 << 60):
                with open("/sys/fs/cgroup/memory/memory.usage_in_bytes", "r", encoding="utf-8") as f:
                    cg_cur = int(f.read().strip())
                candidates.append(max(0, cg_max - cg_cur))
        except (OSError, ValueError):
            pass

    # Host /proc/meminfo or psutil (without swap)
    try:
        with open("/proc/meminfo", "r", encoding="utf-8") as f:
            for line in f:
                if line.startswith("MemAvailable:"):
                    candidates.append(int(line.split()[1]) * 1024)
                    break
    except (OSError, ValueError):
        pass

    if not candidates:
        try:
            import psutil
            candidates.append(int(psutil.virtual_memory().available))
        except Exception:
            pass

    if not candidates:
        return None
    avail = min(candidates)
    # Reserve 10% + 128 MiB safety floor
    return max(0, avail - avail // 10 - (128 * 1024 * 1024))
