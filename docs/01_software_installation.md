# 1. Software Installation for the IWR6843 / AWR6843 (AOP) Radar

**Goal:** go from a new PC and a boxed radar to "the radar streams data and I can see it in TI's own visualizer".

> **Assumed hardware:** `IWR6843AOPEVM` (antenna-on-package), powered over USB, running the
> **3D People Tracking** demo. The same steps work for ISK / ODS boards - only the `.cfg`
> file and the `.bin` firmware change (table in section 5).

---

## 1. What you need

| Item | Why |
|---|---|
| IWR6843AOPEVM (Rev F or later, ES2.0 silicon) | TI's 3D people-tracking lab only supports this version |
| Micro-USB cable (data cable, not charge-only) | Power **and** both serial ports. The AOP board needs no separate power supply |
| Windows 10/11 PC | All tools below have Windows builds |
| (Optional) MMWAVEICBOOST carrier + 5 V / 3 A barrel supply | Only if you want the XDS110 debug port. Not needed for normal use |

**Keep in mind:** once an AOP board is snapped at its pre-made break line it can no longer be flashed or put on the carrier.

---

## 2. Install order (the short version)

1. USB driver (CP210x) -> 2. Python + libraries -> 3. TI Radar Toolbox -> 4. UniFlash -> 5. Flash firmware -> 6. Test with TI's visualizer -> 7. Test with **our** viewer.

Nothing else is needed to *run* the demo. CCS and the mmWave SDK are only needed if you want to **rebuild the firmware** (section 8).

---

## 3. Step-by-step

### Step 1 - USB-to-serial driver
The AOP board has a Silicon Labs CP210x chip. Install the **CP210x USB to UART Bridge VCP driver**
(Silicon Labs website), then restart the PC.

Plug the board in. In **Device Manager -> Ports (COM & LPT)** you must see **two** ports:

| Port name in Device Manager | Role | Baud |
|---|---|---|
| `Silicon Labs Dual CP2105 ... : Enhanced COM Port` (or `XDS110 Class Application/User UART`) | **CLI port** - you send the config here | 115200 |
| `Silicon Labs Dual CP2105 ... : Standard COM Port` (or `XDS110 Class Auxiliary Data Port`) | **DATA port** - radar sends frames here | 921600 |

Write both COM numbers down. If you see only one port or a yellow warning sign, the driver is the problem.

> With the MMWAVEICBOOST carrier the names are the `XDS110 ...` ones, and TI asks for the latest XDS110 firmware
> (it ships with Code Composer Studio 10.1+) because old versions drop serial packets.

### Step 2 - Python environment
Python 3.9+ is fine (3.11 was used for this repo).

```powershell
git clone <this-repo-url> radar-getting-started
cd radar-getting-started
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
```

`requirements.txt` installs: `numpy`, `pyserial`, `PyQt5`, `pyqtgraph`, `PyOpenGL` (+ `pytest` for tests).

Quick check - this needs **no radar**:

```powershell
python -m pytest -q tests
python -m radar_viz.viewer --demo
```
A window with a green dot walking in circles inside a cloud of points means the Python side is healthy.
(Run these from the repo root with `set PYTHONPATH=src` or `pip install -e .` - see README.)

### Step 3 - TI Radar Toolbox
Download **TI mmWave Radar Toolbox** (this document was written against **4.00.00.05**) from TI's website
or Resource Explorer and unzip/install it somewhere with a short path, e.g. `C:\ti\radar_toolbox_4_00_00_05`.

What is inside (the parts we use):

| Folder | What it holds |
|---|---|
| `source/ti/examples/Out_Of_Box_Demo/` | First demo to run. `prebuilt_binaries/out_of_box_6843_aop.bin` |
| `source/ti/examples/Industrial_and_Personal_Electronics/People_Tracking/3D_People_Tracking/` | Our demo: `prebuilt_binaries/3D_people_track_6843_demo.bin`, `chirp_configs/*.cfg`, `docs/` |
| `tools/visualizers/Applications_Visualizer/` | TI's Python/EXE visualizer (`Industrial_Visualizer.exe`, and the Python source under `common/`) |
| `software_docs/` | `Understanding_UART_Data_Output_Format.html` (frame/TLV spec), `using_uniflash_with_mmwave.html` |
| `hardware_docs/` | `evm_setup_operational_modes.html` (switch settings with pictures) |
| `tools/Adc_Data_Capture_Tool_DCA1000_CLI/` | Raw ADC capture with a DCA1000 board (advanced, not needed here) |

TI's HTML docs have pictures of the SOP switches - **always follow those pictures** for your exact board revision.

### Step 4 - UniFlash (the flashing tool)
Install **UniFlash** (offline installer or the cloud version) from TI. It is what writes the `.bin` firmware
into the radar's flash memory.

### Step 5 - Flash the firmware
Do the **Out-of-Box demo first** (TI's advice: it proves the board, cable and drivers work), then flash the people-tracking firmware.

1. **Put the board in *flashing mode*.** Set the SOP switches as shown in
   `hardware_docs/evm_setup_operational_modes.html` -> *xWRx843AOP EVM's -> AOP Standalone Mode -> Flashing Mode*.
   Plug in USB, then press **NRST** once so the board latches the mode.
2. Close anything that may hold a COM port (serial terminals, visualizers).
3. Open UniFlash -> choose device **IWR6843AOP** (or your exact part) -> *Start*.
4. *Settings & Utilities* tab -> **COM Port** = your **CLI port** number (the Enhanced / User UART one).
5. *Program* tab -> **Meta Image 1 -> Browse** -> pick the `.bin`:

   | Demo | File |
   |---|---|
   | Out-of-box (AOP) | `Out_Of_Box_Demo/prebuilt_binaries/out_of_box_6843_aop.bin` |
   | **3D People Tracking** | `People_Tracking/3D_People_Tracking/prebuilt_binaries/3D_people_track_6843_demo.bin` |

   Leave Meta Image 2-4 empty.
6. Press **NRST**, then click **Load Image**. Wait for `[SUCCESS] Program Load completed successfully`.
7. **Put the board in *functional mode*** (change the switches back as per the TI picture), press **NRST** again.
   The board now boots the new firmware from flash on every power-up.

### Step 6 - Prove it with TI's visualizer
```
<toolbox>\tools\visualizers\Applications_Visualizer\Industrial_Visualizer\Industrial_Visualizer.exe
```
1. COM ports should auto-fill (CLI + DATA). If not, type only the numbers.
2. Demo dropdown: **3D People Tracking**. Click **Connect**.
3. **Select Configuration** -> `.../3D_People_Tracking/chirp_configs/AOP_6m_default.cfg`.
4. **Start and Send Configuration** (takes about 10 s). Walk in front of the radar: points and a tracked box appear.

> **Reset the board (NRST) before sending a new configuration.** The firmware only accepts one `sensorStart`
> per boot.

### Step 7 - Prove it with our code
```powershell
python -m radar_viz.check_link --list          # shows COM ports
python -m radar_viz.check_link --cfg config/AOP_6m_default.cfg --frames 20
python -m radar_viz.viewer --cfg config/AOP_6m_default.cfg
```
Details of what these do are in [02_radar_pc_interface.md](02_radar_pc_interface.md).

---

## 4. Software versions used

| Software | Version | Needed for |
|---|---|---|
| TI Radar Toolbox | 4.00.00.05 | binaries, configs, docs, TI visualizer |
| UniFlash | latest | flashing |
| CP210x VCP driver | latest | COM ports |
| Python | 3.11 | our code |
| numpy / pyserial / PyQt5 / pyqtgraph / PyOpenGL | see `requirements.txt` | our code |
| mmWave SDK 3.5.x + Code Composer Studio | only to rebuild firmware | Section 8 |

## 5. Pick the right pair: board <-> config <-> firmware

| Board | Config file (in `chirp_configs/`) | Firmware |
|---|---|---|
| IWR6843**AOP**EVM | `AOP_6m_default.cfg` (also `AOP_9m_default`, `AOP_9m_sensitive`, `AOP_6m_staticRetention`) | `3D_people_track_6843_demo.bin` |
| IWR6843ISK | `ISK_6m_default.cfg` / `ISK_14m_extended.cfg` | same `.bin` |
| IWR6843ISK-ODS | `ODS_6m_default.cfg` | same `.bin` |

Wrong config for the antenna type = wrong angles, even if everything "works".

## 6. Mounting for people tracking (TI guidance)
- Height **1.5 - 2.5 m**, tilted down **about 10 - 15 deg**.
- Then write the real height and tilt into the cfg line `sensorPosition <height_m> <azimuth_deg> <elevation_deg>`.
  (`AOP_6m_default.cfg` ships with `sensorPosition 1.67 0 15`.) Wrong values shift all tracked positions.

## 7. Troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Only one COM port / yellow triangle | CP210x driver missing | Install driver, restart PC |
| UniFlash: "failed to connect" | Wrong COM (used Data instead of CLI), wrong SOP switches, or port busy | Use the **CLI** port, check switches, close other programs, power-cycle, reopen UniFlash |
| Config accepted but no data | Board still in flashing mode, or wrong `.bin` | Functional-mode switches + NRST; re-flash |
| `sensorStart` -> `Error` | Config sent twice, or cfg not matching firmware | NRST, send once. Check `trackingCfg` vs `frameCfg`/`profileCfg` |
| Visualizer lag / missing frames | Weak PC, laptop on power-saver | High-performance power plan; lower persistence |
| COM port "Access denied" | Another program owns it | Close TI visualizer / terminals before ours |

## 8. Optional: rebuild the firmware
Needs **mmWave SDK 3.5.x** and **Code Composer Studio**. Import `3D_people_track_68xx_dss` and
`3D_people_track_68xx_mss` from the lab's `src/` folder, **Rebuild the DSS project first, then the MSS project**;
the flashable `3D_people_track_68xx_demo.bin` is produced under the MSS `Debug/` folder.
Full steps: `3D_People_Tracking/docs/3d_people_tracking_user_guide.html`.

---
*Sources: TI Radar Toolbox 4.00.00.05 docs (3D People Tracking user guide, Using UniFlash with mmWave, EVM setup & operational modes, mmWave Applications Visualizer user guide).*
