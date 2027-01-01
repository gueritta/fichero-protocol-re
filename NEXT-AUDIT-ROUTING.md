# NEXT-AUDIT-ROUTING — the next smali/firmware audit goes through Rea, not pasted text

_2027-01-01. Status of the tooling itself, not a findings document._

## What changed

The `Rea` package is **active in this session and callable** (`use_package Rea`, and
`operit_editor` reported `Package enabled: Rea`; `mcp list` → `Rea`, 207 cached tools, runtime
running; `mcp tools Rea` lists them).

It is **not** the "REA MCP is not registered on this Mac identity" state that
`../HANDOFF-NEXT-SESSION.md` §3 and `sessions/FIRMWARE-API-FAILURE-ANALYSIS-2027-01-01.md`
still record. That line is stale for this node; this file supersedes it.

## The rule

**The next smali / firmware audit is routed through Rea's tools.**

Not through a pasted transcript, not through a Markdown digest of a document, not through
prose copied into the chat. Concretely: open the artifact file with Rea, let it return the
evidence (decompiled method, procedure dossier, string, byte match, xref, packet field), cite
the addresses / digests it returns, and carry the residual unknowns it reports.

A "pasted text" is not an artifact: no address, no offset, no digest, no page number. It can be
audited *as a claim list* (that is what `AUDIT-D11PRO-PASTE-2026-12-29.md` did) — but it
cannot be the evidence for a firmware or smali fact.

## Which Rea tool for what

| the thing you want | Rea tool | notes |
|---|---|---|
| an APK's package / permissions / classes | `inspect_android_package`, `search_android_classes` | read-only, never executes the APK |
| one smali/Java class, one method | `inspect_android_class`, `inspect_android_method` | `overload_index` when a name collides |
| who calls a class/method | `trace_android_references` | incoming static *using* nodes |
| a firmware image (D11 Pro, YC3122 quad, NIIMBOT) | `inspect_artifact` / `extract_artifact` for archives, then the native side | base/load address from `binary_overview` |
| a string or a literal pool | `list_strings`, `search_strings`, `trace_feature` | `trace_feature` traces the query everywhere |
| a byte pattern | `search_bytes` | `??` wildcards, mask supported |
| a function's body | `analyze_function`, `procedure_pseudo_code`, `procedure_assembly`, `read_function_instructions` | the dossier carries references + strings |
| who references an address | `xrefs`, `find_xrefs_to_name`, `resolve_native_call_targets` | address-anchored |
| a capture | `inspect_packet_capture`, `inspect_packet_fields` | the PCAP is `sessions/RUNTIME-CAPTURE-CELLULAR-2027-01-01.pcap` |
| a live process (Frida) | `list_frida_devices`, `start_frida_session`, `instrument_with_frida` | not needed for this read-only pass |

The tool catalogue in this session: `mcp tools Rea` (207 entries).

## Artifacts the next audit should open (real files on disk)

| artifact | path | sha256 |
|---|---|---|
| D11 Pro firmware (the image the `FF 10` questions are about) | `fichero-protocol-re/corpus/d11pro/NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin` (= `downloads/d11x/…bin`) | `ddbeaec796e9813f3c322ed5f0fe492be37f358300a09b1798d3fcaccab9cbb1` |
| D11 Pro vendor zip | `downloads/NN0000007_D11Pro_V2.3.4_Aiyin_20240617.zip` | `2bf15ad088670c4d7d3974f846929ee10a5551bc93bc2f20004e84ba2bde38e5` |
| NIIMBOT B31 firmware (container study) | `fichero-protocol-re/corpus/niim/B31_2.26.bin` | `b4211c67fa02f2c071a6a1b33e265d64fc99fad21af4d33b64fb6d27eb1dacaf` |
| the real PDFs | `downloads/pdf/` (`INDEX.md` there) | see `downloads/pdf/INDEX.md` |
| the cellular runtime capture | `fichero-protocol-re/sessions/RUNTIME-CAPTURE-CELLULAR-2027-01-01.pcap` | in-repo |
| the `com.lj.fichero` APK (smali source of `UpdatePrinterESC`) | not on this node (the apktool output was in the Mac `/tmp`, now gone) — re-pull the APK before a smali audit | — |

## What this does *not* claim

- Rea was **not** run for a findings pass here. The 207 tools are listed and the package is
  callable, but the first Rea tool call needs a permission approval, and this session only
  records the routing.
- The earlier findings (`sessions/AUDIT-BOOTLOADER-2026-12-29.md`,
  `sessions/AUDIT-D11PRO-PASTE-2026-12-29.md`, `sessions/FF10-SEMANTICS-*.md`) stay valid as
  what they are — text audits and static notes. Rea is how the **next** one is done.
