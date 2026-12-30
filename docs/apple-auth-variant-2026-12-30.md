# Apple authentication variant and coding findings

**Date:** 2026-12-30  
**Source:** [XanderSDK33 issue #2](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/issues/2),
specifically the second developer's
[reply of 2026-12-28](https://github.com/XanderSDK33/bmw-entrynav1--entrynav-reverse-engineering/issues/2#issuecomment-8155804896).
PR #3 contains the associated 130.x cross-check.  
**Evidence class:** static analysis of 130.026.001 reference images and one live
130.008 coding read reported by the contributor; not a measurement on our car
and not a hardware demonstration.

## Question raised

A contributor asked whether BMW's `HasAppleAuth` variant condition and the HMI
item `va_API_APPLE_AUTH_CHIP_ON_OFF` could be read or coded on a 130.026.001
unit, potentially enabling use of an Apple authentication chip without a shell
or hardware modification. That is a reasonable read-only question, but it does
not by itself show that the relevant chip is fitted or that wired CarPlay can
be projected.

## Findings reported

| Item | Reported location/type | Reported state and meaning |
|---|---|---|
| `HasAppleAuth` | AFS `system/etc/variants.xml`; a **variant property**, not a CAFD FDL field | 130 entries; `Default=False`; the actual EntryNAV/EntryMED variants have `HasAppleAuth=True`. It follows the selected software variant. |
| `API_APPLE_AUTH_CHIP_ON_OFF` | Coding item under `TELEFON_TELEMATIK_ONLINE`; also an HMI label `va_API_APPLE_AUTH_CHIP_ON_OFF` | Readable/codable. A live 130.008 coding read reports `aktiv`. This does not prove that an authentication chip is populated or that CarPlay is available. |
| Physical Apple authentication chip | Hardware question | Population, I²C address and chip generation still require a measurement. The EN2 RFQ base table's Apple auth chip entry and the `libBMWiAP`, `libApple_plugin`, `hidraw` and `/dev/i2c-0` references in UPD07041/44 are design/software evidence, not a fitted-chip measurement. |
| Tesla VCM pinout lead | Hardware identification | The same reply cautions that the T20-versus-T30 question must be settled before using Tesla T30 pinout material. Xander's latest 110.x README now treats T20 as most likely but unresolved. |

The source distinguishes "the software can expose or enable the authentication
path" from "the physical authentication chip exists and a full CarPlay stack is
present." Neither the variant property nor the coding item establishes the
latter.

## Why it matters and what it does not establish

- It is relevant to **Apple iAP2/CarKit authentication** research, and it may be
  checkable without any privileged write: a read-only E-Sys coding read can show
  the selected variant, `API_APPLE_AUTH_CHIP_ON_OFF` and HUTR/TRACE.
- `HasAppleAuth` being true for the actual EntryNAV variants is expected
  software configuration, not an indication of an installed authentication
  chip or an exploit.
- It supplies **no root shell, no code execution, no F028 bypass and no CarPlay
  projection**. The existing CarPlay lab assessment still stands.
- Enabling a coding item is a vehicle write. It should be tested only after a
  coding backup and with a restore path; it does not justify editing NCD/CPS on
  the daily car to answer this question.

## Safe next check

A read-only E-Sys FDL read on a bench or otherwise backed-up unit can record:

1. the selected AFS variant and `HasAppleAuth`;
2. `API_APPLE_AUTH_CHIP_ON_OFF` and its current value;
3. HUTR/TRACE and the associated CAFD state.

A physical chip check would require board-level inspection on a spare unit and
is outside the current EVFS project. Do not infer a chip from the coding read.
