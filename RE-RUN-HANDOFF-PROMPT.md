# Prompt — RE run 2 on the FICHERO_6181 (paste into a fresh session)

Read fully before touching hardware. This is a self-contained handoff: the plan lives in
`PLAN-RE-RUN.md`, the runner is `probes/probe_re_run.py`, both in the `fichero-protocol-re` repo.

---

## 1. What this is

A second reverse-engineering pass over the FICHERO_6181 (AiYin A4, **1648-dot / 206 B-per-row
head**, firmware `V3.0.0_YC`) to close the remaining unprobed surface: undocumented **paper
types**, **label/sticker gap + padding** commands, and the handful of PSDK getters/setters we
never sent. It is **risk-ordered**: safe getters first, the known-faulting commands last.

The repo is `gueritta/fichero-protocol-re`, cloned at `./fichero-protocol-re/`. Everything is
already committed except `PLAN-RE-RUN.md` and `probes/probe_re_run.py` (new this session —
commit them if the user asks).

## 2. Where and how you run

- **Mac only.** The BLE printer is reachable only from `macos-client(cli)-MacBook-Air-de-Camille.local`.
  The terminal is macOS native zsh; `~/fichero-venv/bin/python` has `bleak` (3.1.0 — no
  `__version__`, use `importlib.metadata.version`). Printer UUID
  `AA4BF518-17EA-96E0-116C-9287F8B73C91` (advert `FICHERO_6181_BLE`).
- Work from the repo dir: `cd fichero-protocol-re`.

## 3. The ground rules (non-negotiable)

1. **300 ms delay after every command; 1 s after anything that moves the motor.** The 6181
   shows a ~2-3 s settling transient after heavy work — never diagnose a NO-REPLY without a
   re-check.
2. **Health check after every command** = send `10 FF 20 F0` and expect `FICHERO_6181`. The
   runner does this automatically and stops the run if health is lost.
3. **NEVER send a raster wider than 1648 dots.** A 1678-dot raster refuses credit and **locks
   the printer up** (button/lid/USB dead, ~40 min self-recover). This is the one known
   bricking input — not a probe.
4. **`10 FF 03` (ELearnLabelGap) faults the A4** — no reply ~10 s, async ASCII `ER3`, then
   self-recovers. It is deliberately **last** and opt-in.
5. **Paper is expensive.** Zero-paper tiers first (0-4). Print-path probes (tier 5) use
   `--rows 16` ≈ 2 mm. Never exceed 1648 dots width.

## 4. The commands to run

```bash
cd fichero-protocol-re
# tier 0 — baseline liveness (always first)
~/fichero-venv/bin/python probes/probe_re_run.py --tier 0

# tier 1 — PSDK getters (zero paper)
~/fichero-venv/bin/python probes/probe_re_run.py --tier 1

# tier 2 — paper-type extrapolation (zero paper)
~/fichero-venv/bin/python probes/probe_re_run.py --tier 2

# tier 3 — gap / sticker padding (zero paper)
~/fichero-venv/bin/python probes/probe_re_run.py --tier 3

# tier 4 — mode / width / misc (zero paper)
~/fichero-venv/bin/python probes/probe_re_run.py --tier 4

# tier 5 — print-path probes (~2 mm paper each; needs the flag)
~/fichero-venv/bin/python probes/probe_re_run.py --tier 5 --include-print

# tier 6 — PROBLEMATIC (last; setTime / FC FF setters / learn-gap)
~/fichero-venv/bin/python probes/probe_re_run.py --tier 6 --include-problematic
# and only if the label-gap question is still worth a deliberate fault:
~/fichero-venv/bin/python probes/probe_re_run.py --tier 6 --include-problematic --include-learn-gap

# full ordered run, everything, no prompts between tiers
~/fichero-venv/bin/python probes/probe_re_run.py --all --include-print --include-problematic --yes
```

Do **not** run the full `--all` in one shot until you have watched tiers 0-4 individually and
the printer is stable. Order matters: the problematic tier is last for a reason.

## 5. What each tier answers

| Tier | Content | Paper | Closes |
|---|---|---|---|
| 0 | model/version/battery | 0 | baseline |
| 1 | 10 PSDK getters (device info, WiFi, NFC, temp, key, cmd, BT type, paper-type read-back) | 0 | which "new" PSDK commands exist on `V3.0.0_YC` |
| 2 | `10 FF 10 03 nn` (0, 1-4, 5-15, FF) + `1F 80 p1 p2` + `10 FF 84 nn` | 0 | undocumented paper/media kinds; whether gap-stock is accepted on the A4 |
| 3 | `10 FF 05/06` gap sensor/DAC, `1F 11 nn` auto-adjust, `1D 0C`, `1B 64`, `1B 61` | 0 | sticker/label gap + padding + alignment |
| 4 | mode/width re-confirm + `10 FF BD` gray + `10 FF 12` shuttime + `10 FF B0` + `1F 60` | 0 | close silent commands, gray mode, shutdown setter |
| 5 | `1B 40` init, raw raster, `1F 00` zlib-minus-2 framing, cut/feed-cut | ~2 mm each | does the `1F 00` framing print? is init/cut a no-op? |
| 6 | `10 FF 14 02` setTime (encoding unverified), `FC FF` cover-open/platform setters, `10 FF 03` learn-gap | 0 | record-only for setTime; deliberate fault test last |

## 6. Recording the run

Write results into `sessions/RE-RUN-2026-12-29.md` (create it). Per command record: bytes,
reply hex, health-check result, and any paper advance. The runner prints a summary table —
copy that. Then update only what the run actually settles:

- `PRINTER-COMMAND-DICTIONARY.md` — add/re-tag rows (✅ live / ❌ silent / 🧪 inconclusive).
- `OPEN-QUESTIONS.md` — close or re-open the corresponding P0/P1/P2 items.
- `PLAN-RE-RUN.md` — mark tiers done.

## 7. If the device goes silent

1. Wait 3-5 s, re-run `probes/probe_alive.py`.
2. Answers again → it was the settling transient; continue where you left off.
3. Still silent but connects → the blocked/over-width state; leave it (battery/watchdog reset,
   ~40 min). Do **not** keep probing.
4. Won't connect at all → the printer is off / out of range; stop and report.

## 8. Git / hygiene

- `gh` is authed as `gueritta` via Keychain (https). **Push only when the user asks.**
- Licence rule: cite facts + `file:line`, never copy community *code* from
  `rs-luck-jingle` / `luckjingle-d1-printer` / `nothing_archive`.
- Never put tokens/secrets into any file. `ble-web` uses `protocol.js` as the 1:1 command table.
