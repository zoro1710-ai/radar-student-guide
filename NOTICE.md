# Third-party material

The project's own code and text are under the MIT licence (see `LICENSE`). The items below are **not**.

This repository contains some material that belongs to Texas Instruments (TI).
It is included only so students can follow the guide; all rights stay with TI.

| What | Where in this repo | Source |
|---|---|---|
| Board pictures (S1/S2/S3 switches, USB, NRST), Device Manager and UniFlash screenshots | `docs/images/ti_*.png`, and inside the guide | TI mmWave Radar Toolbox 4.00.00.05: *EVM Setup and Operational Modes*, *Using UniFlash with mmWave* |
| Radar configuration file | `config/AOP_6m_default.cfg` | TI mmWave Radar Toolbox 4.00.00.05, `3D_People_Tracking/chirp_configs/AOP_6m_default.cfg` |
| Frame / TLV layouts described in the guide and in `src/radar_viz/tlv.py` | guide Part 2, `tlv.py` | TI *Understanding UART Data Output Format* and TI's visualizer source |

TI firmware (`.bin`), the Radar Toolbox, UniFlash and the mmWave SDK are **not** included.
Download them from ti.com as the guide explains, under TI's own licence terms.

The download screenshots (`docs/images/uniflash_*`, `sdk_*`, `cp210x_*`) are taken from our own
walkthrough videos of the public TI and Silicon Labs websites.
