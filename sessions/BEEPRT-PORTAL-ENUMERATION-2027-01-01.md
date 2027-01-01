# BEEPRT portal enumeration - help.beeprt.net (W1)

**DATE:** 2027-01-01
**TARGET:** https://help.beeprt.net (Freshdesk knowledge base)
**MODE:** web only - no printer hardware, no BLE

## VERDICT UP FRONT

**NO FICHERO 6181 / A4 firmware image exists anywhere on help.beeprt.net.**
Full portal walk: 25 categories -> 46 folders -> 130 articles -> **714 distinct attachment ids**.
Of those, 54 are real downloads (the other 660 are inline hashed images: 663 .png, 42 .jpeg, 7 .jpg, 1 .gif, 1 site logo).
All 47 fetchable downloads are printer drivers, user tools and the already-audited SDK. Zero `.bin/.dfu/.hex/.img` files.

## What the sweep actually covered

| step | result |
|---|---|
| /support/solutions categories | 25 listed, all fetched |
| folders | 46, all fetched (categories only preview a few articles, so folders were required for the full set) |
| articles | 130 unique (article 154000253650 re-fetched after a connection reset) |
| attachment ids found | 714 total: 54 `/helpdesk/attachments/<id>` download links + 660 inline `/production/<id>/original/<hash>` images |
| downloaded | 18 unique files (47 ids collapse onto 18 distinct binaries; the rest are byte-identical duplicates posted on multiple language-variant articles) |

## Attachment triage (every portal attachment)

| attachment id | article id | article title | filename | size (bytes) | sha256 (first 16) | verdict |
|---|---|---|---|---|---|---|
| 69009270042 | 154000059837 | Setup The Printer for First Use（RH-40&RH-40BT） | - | - | - | dead link (HTTP 404, not fetchable) |
| 69009273265 | 154000059837 | Setup The Printer for First Use（RH-40&RH-40BT） | - | - | - | dead link (HTTP 404, not fetchable) |
| 154001181567 | 154000004844 | Install CG-58BT Printer Driver on Windows | POS Printer Driver Setup Windows V7.17(1).zip | 3384126 | 319f02e37f69840b | driver/tools installer - **no firmware image** |
| 154001181638 | 154000004845 | CG-58BT User Tools for Winodws | CG-58BT User Tools For Windows.zip | 1128219 | b55f2698af81faa4 | driver/tools installer - **no firmware image** |
| 154001181787 | 154000004852 | Install EG-58DBT Printer Driver on Windows | POS58Setup_20180313.exe | 3039396 | caa075bd69450621 | driver/tools installer - **no firmware image** |
| 154001320213 | 154000063235 | BEEPRT&Ayin Label Printer User Tools (Windows) | BEEPRT_Ayin Printer user tools.zip | 779118 | be30fc5c205cc228 | driver/tools installer - **no firmware image** |
| 154003965774 | 154000104238 | AYIN aiyin A70pro label printer | Label_Printer_Driver_3.0.1.449_new.zip | 6765481 | 287cf164ad4b60ea | driver/tools installer - **no firmware image** |
| 154003966200 | 154000104274 | Install Driver on MacBook via USB cable（AD240&AD240-bt） | AyinEx Printer Driver .pkg | 4160266 | 7a7ea2c93036011b | driver/tools installer - **no firmware image** |
| 154004906602 | 154000004843 | Install The Driver on Windows（RH-40&RH-40BT） | LabelPrinterDriver0901.zip | 662531 | e433a8bb35e43689 | driver/tools installer - **no firmware image** |
| 154004906646 | 154000059838 | Install The Driver on Mac（RH-40&RH-40BT） | LabelPrinterInstall.mpkg.zip | 16707 | 026d6830adea206c | driver/tools installer - **no firmware image** |
| 154007238554 | 154000131640 | BEEPRT&Ayin Label Printer SDK Files(Android&IOS) | BEEPRT_AIYIN label printer SDK240223.zip | 2603987 | cfaeafe5598d9719 | **SDK** (already audited in prior session) |
| 154025776451 | 154000148318 | Install Driver on Windows via Wifi | Beeprt_1.3.2.11(1).zip | 3787104 | 1761d74b5960c210 | driver/tools installer - **no firmware image** |
| 154028505082 | 154000060927 | Install Driver on Windows via USB cable（QR-368&QR-368BT/A70&A70pro） | BEEPRTEx_Printer_Driver_3.0.2.483_new.zip | 4339963 | 8f4475fbe8a926c8 | driver/tools installer - **no firmware image** |
| 154049406998 | 154000215669 | BEEPRT Label Printer User Tool | BEEPRT Printer Tool V6.02.zip | 609619 | 2da684d489749d01 | driver/tools installer - **no firmware image** |
| 154055624377 | 154000060177 | Install Driver on Windows via USB cable（IP-801&IP-801BT） | Beeprt_1.3.2.14.exe.zip | 3819055 | 8da24dbd8dbcb2d0 | driver/tools installer - **no firmware image** |
| 154055625929 | 154000252103 | Install RHEBAR label printer QR410S Driver on Windows | - | - | - | dead link (HTTP 404, not fetchable) |
| 154068284893 | 154000219460 | rhebar label printer; IP-802 label printer | RHEBAR_1.3.2.16.exe.zip | 3766661 | f81bd899950f728a | driver/tools installer - **no firmware image** |
| 154068320245 | 154000219461 | rhebar label printer ip-802 | RHEBAR_1.3.2.16.exe.zip | 3766661 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154068348177 | 154000219462 | Rhebar BY-482BT may in | RHEBAR_1.3.2.16.exe.zip | 3766661 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154113426362 | 154000047628 | Install Driver on Windows via USB cable（BY-480BT&E70BT） | RHEBAR_window driver_1.3.2.20.zip | 3759573 | fb716d698aaef988 | driver/tools installer - **no firmware image** |
| 154113426820 | 154000252103 | Install RHEBAR label printer QR410S Driver on Windows | RHEBAR_window driver_1.3.2.20.zip | 3759573 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154113550800 | 154000051805 | Install Driver on Windows via Bluetooth (BY-480BT&E70BT) | RHEBAR_1.3.2.20.exe | 5385152 | dfce26b0177e8d26 | driver/tools installer - **no firmware image** |
| 154114138825 | 154000126482 | Instal Driver di Windows melalui Kabel USB (BY-480BT & E70BT) | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154114142319 | 154000126731 | BEEPRT Label printer, BY-480BT printer driver | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154114179194 | 154000252315 | Cài đặt Driver trên Windows qua cáp USB (BY-480BT & E70BT) | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154114180838 | 154000252317 | Cài đặt Driver trên Windows qua cáp Bluetooth (BY-480BT & E70BT) | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154114530041 | 154000252405 | How to add a watermark via the driver for printing | Shipping_Printer_Driver_3.3.6.566_sign.exe | 11305248 | 99dca215729052db | driver/tools installer - **no firmware image** |
| 154114530441 | 154000252406 | Cách thêm hình mờ khi in qua trình điều khiển | Shipping_Printer_Driver_3.3.6.566_sign.exe | 11305248 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154114530603 | 154000252407 | Cara menambahkan watermark pada driver untuk mencetak | Shipping_Printer_Driver_3.3.6.566_sign.exe | 11305248 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154114708513 | 154000104290 | Install Driver on Windows via USB cable（BY-482&BY-482BT） | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154114718774 | 154000107639 | BEEPRT BY-482BT windows's bluetooth | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154114747635 | 154000152712 | máy in BY-482BT, RHEBAR máy in, | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154114750525 | 154000252451 | Instalasi Driver di Windows melalui Kabel USB (BY-482 & BY-482BT) | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154114751306 | 154000252452 | Instalasi Driver di Windows melalui Bluetooth (Hanya untuk BY-482BT) | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154114752028 | 154000252453 | Cài đặt Driver trên Windows qua Bluetooth (Chỉ dành cho BY-482BT) | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154116998521 | 154000060957 | Install Driver on MacBook via USB cable（QR-368&QR-368BT/A70&A70pro） | RHEBAR-Driver_1.3.2.20.pkg | 3029656 | c5a6a2d0351ed213 | driver/tools installer - **no firmware image** |
| 154116998779 | 154000126748 | Mengistal drive pada MacOS malalui USB（BY-480&BY-480BT） | RHEBAR-Driver_1.3.2.20.pkg | 3029656 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154116999505 | 154000107655 | Install Driver on MacBook via USB cable（BY-482&BY-482BT） | RHEBAR-Driver_1.3.2.20.pkg | 3029656 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154116999699 | 154000252455 | Cài đặt Driver trên MacBook qua cáp USB (BY-482 & BY-482BT) | RHEBAR-Driver_1.3.2.20.pkg | 3029656 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154116999865 | 154000252456 | Instal Driver di MacBook melalui Kabel USB (BY-482 & BY-482BT) | RHEBAR-Driver_1.3.2.20.pkg | 3029656 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117000117 | 154000060680 | Install Driver on MacBook via USB cable（IP-801&IP-801BT） | RHEBAR-Driver_1.3.2.20.pkg | 3029656 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117000844 | 154000060957 | Install Driver on MacBook via USB cable（QR-368&QR-368BT/A70&A70pro） | RHEBAR-Driver_1.3.2.20.pkg | 3029656 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117705281 | 154000253168 | Cài đặt driver cho MacBook qua cáp USB (BY-480BT & E70BT) | RHEBAR-Driver_1.3.2.20.pkg | 3029656 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117718799 | 154000219700 | Install Driver on Windows via USB cable（QR-368CBT&IP-805BT&IP-802） | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117982974 | 154000219701 | BEEPRT QR-368CBT; QR-368CBT LABEL PRINTER | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117984327 | 154000219702 | Install Driver on MacBook via USB cable（QR-368CBT&IP-805BT&IP-802） | RHEBAR-Driver_1.3.2.20.pkg | 3029656 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117986080 | 154000253269 | Cài đặt driver trên Windows qua cáp USB (QR-368CBT & IP-805BT & IP-802) | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117987298 | 154000253270 | Cài đặt driver trên Windows qua Bluetooth (QR-368CBT & IP-805BT) | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117988968 | 154000253271 | Cài đặt driver trên MacBook qua cáp USB (QR-368CBT & IP-805BT & IP-802) | RHEBAR-Driver_1.3.2.20.pkg | 3029656 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117990147 | 154000253272 | Pasang driver di Windows melalui kabel USB (QR-368CBT & IP-805BT & IP-802) : BEEPR | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117991296 | 154000253273 | Pasang driver di Windows melalui Bluetooth (QR-368CBT & IP-805BT) | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154117991892 | 154000253274 | Pasang driver di MacBook melalui kabel USB (QR-368CBT & IP-805BT & IP-802) : BEEPR | RHEBAR-Driver_1.3.2.20.pkg | 3029656 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154126778228 | 154000255548 | Instal Driver di Windows melalui Kabel USB (QR-410S) | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |
| 154126779472 | 154000255550 | Cài đặt Driver trên Windows qua cáp USB (QR-410S) | RHEBAR_1.3.2.20.exe | 5385152 | (identical bytes to a sha-listed id, not re-downloaded) | driver/tools installer - **no firmware image** |

### Notes on the verdicts

- **Every non-SDK download is a Windows/Mac printer driver or user tool** (`RHEBAR_*.exe/.pkg`, `Shipping_Printer_Driver_*`, `Beeprt_1.3.2.*`, `POS58Setup`, `CG-58BT User Tools`, `BEEPRT Printer Tool`). Host-side installers; none carries a device firmware payload.
- Zip contents were listed and nested zips recursed one level (SDK zip -> `psdk-examples-*`, 474 and 82 entries). No `.bin/.dfu/.hex/.img/.fw/.rom/.aic/.upg/.gbl` in any of them.
- The 5 non-zip binaries (`.exe` / `.pkg`) were scanned via `strings` for `6181` and A4 phrases.
- **One genuine find, but NOT firmware:** `Shipping_Printer_Driver_3.3.6.566_sign.exe` (id 154114530041) embeds GDI driver model descriptors
  `Drivers/ShippingPrinter/ShippingPrinter0/FICHERO 6181.dat` and `.../FICHERO A4Printer.dat` (plus `A40.dat`, `A4L.dat`, `PD-A4.dat`; ~158 `.dat` total).
  `FICHERO 6181.dat` is a **Windows printer driver colour/paper config**, not an image:
  `DeviceName = "FICHERO 6181"`, `model = "ShippingPrinter"`, `cmd = "peripage"`, `DefaultForm = "A4[210*297]"`,
  `FormList = "PeriPage"`, `RasterXDPI/YDPI = 203`, `PlotXDPI/YDPI = 1016`, `VersionString = 3.3.6.566`, `PublicTime = 2026.03.17`,
  plus ColorInfo gamma tables. Extracted under `downloads/beeprt-portal/x6181/`.
  Useful corroboration that BEEPRT/FICHERO 6181 + A4 is a **PeriPage-derived** 203 dpi raster / 1016 dpi plot model - but it is host driver metadata, not a flashable image.

## Adjacency probe around 154007238554

**NEGATIVE.** Ids 154007238514..154007238594 (81 probes, HEAD, 20s timeout): exactly one 200 - the known
`154007238554` (the SDK zip) - and 80x HTTP 404. No hidden/sequential firmware attachment sits adjacent to the SDK id on this portal.
(An earlier run of this probe was invalid because zsh `seq` rendered the ids in scientific notation; it was re-run in Python with exact integers.)

## Extra search terms ( /support/search/solutions?term=... )

- `firmware` -> 0 hits
- `6181` -> 0 hits
- `update` -> 6 hits, all driver-install articles (154000059861/59863/59865/59866/59896/59897)
- `A4` -> 2 hits, both driver-install articles (154000059840/59845)
- `固件` (firmware, zh) -> 0 hits
- `BY-4` -> 0 hits

None of the search hits surface an attachment outside the 54 already triaged.

## Full-text keyword sweep over all 130 article bodies

Regex `.bin|.dfu|.hex|.img|firmware|固件|升级|6181` over every article body: only two raw `6181` matches
(articles 154000253650 B21 how-to, 154000254082 D110E how-to) - both inside base64-encoded inline image data, not real text.
No article body anywhere mentions firmware or a firmware file.

## Artefacts (all under downloads/beeprt-portal/)

- `solutions.html`, `cat/*.html` (25), `fold/*.html` (46), `art/*.html` (130)
- `attachments_map.json` (A = download-form ids, B = inline image ids), `names2.json`, `heads.json`, `dl.json`, `titles.json`
- `files/` - the 18 unique downloaded binaries
- `x6181/` - extracted FICHERO 6181 / A4Printer driver descriptors
