#!/usr/bin/env python3
"""Add temporary Mach VM failure diagnostics to the CI checkout only."""
from pathlib import Path


ios_vm = Path("xboxrecomp/src/platform/ios_vm.c").read_text()
win32 = Path("xboxrecomp/src/platform/win32_compat.c").read_text()
if "[ios] vm_map failed:" in ios_vm and "[ios] mach_vm_map failed:" in win32:
    print("Mach VM failure diagnostics are already present; skipping.")
    raise SystemExit(0)


def replace_once(path: str, old: str, new: str) -> None:
    file = Path(path)
    source = file.read_text()
    count = source.count(old)
    if count != 1:
        raise SystemExit(f"Expected exactly one target block in {path}; found {count}")
    file.write_text(source.replace(old, new, 1))


replace_once(
    "xboxrecomp/src/platform/ios_vm.c",
    """    if (kr != KERN_SUCCESS)
        return MAP_FAILED;""",
    """    if (kr != KERN_SUCCESS) {
        fprintf(stderr,
                "[ios-vm] vm_map failed: port=%d base=%p len=%zu off=0x%llx kr=%d\\n",
                port, base, len, (unsigned long long)off, (int)kr);
        return MAP_FAILED;
    }""",
)

replace_once(
    "xboxrecomp/src/platform/win32_compat.c",
    """    if (kr != KERN_SUCCESS) {
        return MAP_FAILED;
    }
    return (void *)(uintptr_t)addr;""",
    """    if (kr != KERN_SUCCESS) {
        fprintf(stderr,
                "[apple-vm] mach_vm_map failed: address=%p len=%llu kr=%d\\n",
                address, (unsigned long long)len, (int)kr);
        return MAP_FAILED;
    }
    return (void *)(uintptr_t)addr;""",
)

print("Temporary Mach VM diagnostics applied to this build checkout.")
