# corpus/

Vendor-published OTA firmware images for **other** printer models, mirrored here
for **static study only** (protocol / file-format comparison against FICHERO_6181).

> ⚠️ **DO NOT FLASH** any file in this directory onto FICHERO_6181 hardware.
> These images are for the NIIMBOT B31 and AiYin D11 Pro. Flashing them onto a
> FICHERO_6181 will brick the device.

## corpus/niim/ — NIIMBOT B31 (v2.26)

| file | size (bytes) | sha256 |
| --- | --- | --- |
| `B31_2.26.bin` | 125,364 | `b4211c67fa02f2c071a6a1b33e265d64fc99fad21af4d33b64fb6d27eb1dacaf` |
| `niimbot_fw.hexpat` | 918 | `09c44f29b8eca202ce6125464bc378156152d1af51e658a953c7ce75677b916d` |

- `B31_2.26.bin` — NIIMBOT B31 firmware v2.26, vendor OTA image.
  Source: <https://fw.niim.blue/stable/B31/>
- `niimbot_fw.hexpat` — ImHex pattern for the NIIMBOT firmware container format.

## corpus/d11pro/ — AiYin D11 Pro (v2.3.4)

| file | size (bytes) | sha256 |
| --- | --- | --- |
| `NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin` | 107,032 | `ddbeaec796e9813f3c322ed5f0fe492be37f358300a09b1798d3fcaccab9cbb1` |

- `NN0000007_D11Pro_V2.3.4_Aiyin_20240617.bin` — AiYin D11 Pro firmware v2.3.4,
  vendor attachment.
  Source: <https://help.aiyin.com/helpdesk/attachments/73121179351>
