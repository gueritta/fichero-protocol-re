# SESSION 2027-01-01 — Rea raw-firmware tooling limitation

> Supersedes the optimistic routing in `NEXT-AUDIT-ROUTING.md` for the firmware-image audit.
> Node: android `core-1798472378812-e789e609f3c342d8b3a770726561642a`.

## Finding (empirically verified 2027-01-01)

Rea's binary-analysis providers cannot analyze this project's firmware artifacts on the android node.

| Rea tool | target | result |
|---|---|---|
| `open_binary` | `corpus/d11pro/NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin` (raw ARM, 107 032 B) | **rejected** — "unsupported binary format" (`file_format_rejected`); open_binary expects ELF/PE/Mach-O |
| `execute_rizin_command` (`iI`) | same | **failed** — "Unable to run configured command (unknown error)" |
| `inspect_packet_capture` | `sessions/RUNTIME-CAPTURE-CELLULAR-2027-01-01.pcap` | **failed** — "Supply absolute REA_TSHARK_COMMAND" (TShark unconfigured) |

Terminal check on this node: **no** `tshark`, `rizin`/`rz-bin`, `ghidra`/`analyzeHeadless`, `objdump`, `capstone`, and no `~/fichero-venv`. The reverse-engineering toolchain (capstone 5.0.7 + bleak venv) lives on the **macos** node, not here.

## Consequence

`NEXT-AUDIT-ROUTING.md` ("the next smali/firmware audit goes through Rea") is **not executable as set up on this node**: `open_binary` does not import raw ARM firmware dumps, and Rizin/TShark are not installed/configured. The prior **Capstone**-based analysis (`sessions/FF10-SEMANTICS-2026-12-29.md`, `sessions/FF10-SEMANTICS-D11PRO-FOLLOWUP.md`) remains the authoritative evidence for the `FF 10` negative. Re-verifying it with Rea is only meaningful on the **macos** node, and even there `open_binary` will not take the raw `.bin` — a Ghidra "raw binary" import (base `0x01020000`, ARM Cortex-M) is the route, which Rea's `open_binary` does not currently expose.

## What Rea IS usable for here

APK smali/Java (`inspect_android_package`, `search_android_classes`, `inspect_android_method`) and PCAP inspection **once `REA_TSHARK_COMMAND` is set**. No APK is present on this node (the `com.lj.fichero` apktool output was in Mac `/tmp`, now gone).
