# vanilla_gba

Copy your Final Fantasy IV Advance (USA) ROM here as `ff4a.gba`
(CRC32 `0xFEEEBDE4`, game code `BZ4E`). Its text, fonts and data are read at
build time and written under `build/`; nothing from it is ever committed.

For GBA reference runs in the test harness, also copy the GBA BIOS here as
`gba_bios.bin` (16384 bytes, MD5 `a860e8c0b6d573d191e4ec7db1b1e4f6`).
