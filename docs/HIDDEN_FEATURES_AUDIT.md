# US Sony ZV-1 (fw 2.01) — Hidden Features Audit

Offline 4-layer reverse-engineering audit comparing all menu roots across six BIONZ X firmwares against the stock US Sony ZV-1 (`2.01`) menu tree and current unlock stack (`manifests/unlock_forward.json`).

## 1. Scope & method

Firmwares compared:

| Body | Firmware | Model ID | `viewUnified2.so` `R_ARM_ABS32` menu roots |
|---|---|---|---:|
| **ZV-1** | `2.01` | local backup | 390 (173 active across stock + unlocked) |
| **ZV-E10** | `2.00` | `0x01030010` | 410 |
| **a7C** | `2.00` | `0x91030019` | 391 |
| **a7R IVA** | `1.10` | `0x91030003` | 384 |
| **a6600** | `1.10` | `0x81030014` | 360 |
| **a7 III** | `4.01` | `0x71030014` | 326 |

Method:
1. Enumerated all 55 ZV-1 menu page constructors in `viewUnified2.so` (`0x2f2800..0x2f3400`) and checked `CautionConfig.so` sub-nodes for grouped sub-menus (`BracketSetting`, `FaceAFSettings`, `ZebraSettings`, `PeakingSettings`, `HDMISettings`, `SetupStillFileName`).
2. Diffed all `cmnViewSettingNodeRoot*` `R_ARM_ABS32` entries across the 5 peer models against ZV-1:
   - **221** menu roots exist in peers **and** are already compiled into ZV-1's `viewUnified2.so` + `CautionConfig.so`.
   - **25** menu roots exist **only** in peer `viewUnified2.so` (absent from ZV-1).
3. Compared `/usr/lib/*.so` inventories (ZV-1 already ships `libInfraCameraAllSetting.so` `68,604 B` and `libInfraCameraProfile.so` `51,872 B`; the only missing libraries vs a7C/ZV-E10 are FTP/IPSec/NFC/lens-comm, `libpcre.so.1.2.12`, and `libupdatermedia.so`).
4. Probed each remaining ZV-1-applicable candidate across `viewUnified2.so` (`CmnViewProcessDataElement*`), `CautionConfig.so` (tables & `_getSubNode()` `Bkup_Read` gates), `libObj.so`, and `av-cam.bin`.

## 2. Eliminated items

### Already enabled on ZV-1 (stock, unlocked, or inside sub-menus / aliases)

| Peer menu root(s) | Where it already lives on ZV-1 2.01 |
|---|---|
| `ISO_Auto_Min_Shutter_Speed` | Unlocked as `ISO_Auto_Min_Shutter_Speed_Menu` (Cam 1, P16) |
| `DRO` | Inside `DRO_Auto_HDR` (Cam 1, P18: `Off` / `D-Range Optimizer` / `Auto HDR`) |
| `DisplayMyMenu` | Stock on P02 & P48 |
| `StillLongExposureNR` | Alias of `StillLongExposureNRforDM` (Cam 1, P11) |
| `FaceAF`, `RightLeftEyeSelect`, `FaceEyeDetectTarget`, `FaceFrameDisplayInFaceAF` | Inside `FaceAFSettings` (Cam 1, P14) |
| `CustomPeakingColor`, `CustomPeakingLevel`, `CustomPeakingDisplay` | Inside `PeakingSettings` (Cam 1, P20) |
| `Zebra`, `ZebraDisplay`, `ZebraLevel` | Inside `ZebraSettings` (Cam 2, P28) |
| `BracketOptionFn` | Inside `BracketSetting` (Cam 1, P12) |
| `IntervalShooting` | Inside `IntervalRECSettings` (Cam 1, P12) |
| `FileNameSetting`, `MemoryCardFileNumber`, `MemoryCardFolderName` | Inside `SetupStillFileName` / `SetXAVCSFileName` (Setup, P41) |
| `MovieAngleSetting`, `NoOsdOutputThroughHdmi`, `SetupHDMI4kOutput`, `SetupHDMIResolution`, `SetupCtrlForHDMI` | Inside `HDMISettings` / `SetupHDMI4kOutputSelect` (Setup, P39) |
| `SetupPowerSave` | Stock as `AutoPowerSave` (P37) / `SetupStartPowerSave` (P38) |
| `GroupingDisplayMG` | Alias of `GroupingDisplay` (Playback, P35) |
| `StillClearImageZoom`, `StillDigitalZoom` | Inside `ZoomSetting` (Cam 2, P27) |
| `SilentShutter` | Inside `CustomStillShutterType` (Cam 2, P26) |
| `AFDriveSpeed`, `AfTrackingSpeed` | Stock as `AFDriveSpeedMovie` / `AfTrackingDuration` (Cam 2, P23) |
| `FtpTransfer`, `FtpTransferFunc` | Already unlocked via FTP stack |
| `AntiFlickerShoot` | Added to Cam 2, P26 (`5/9`) in `manifests/unlock_forward.tsv` (pending hardware test) |
| `StillPrioritySetupAFS`, `StillPrioritySetupAFC` | Added to Cam 1, P15 (`6/12`) in `manifests/unlock_forward.tsv` |
| `AwbLockShutter`, `CustomExposureStep` | Added to Cam 1, P19 (`10/12`) in `manifests/unlock_forward.tsv` |
| `SavingAndReadingCameraSetting` | Added to Setup, P42 (`6/6`) in `manifests/unlock_forward.tsv` |
| `RawFileType` | Added to Cam 1, P11 (`2/12`) in `manifests/unlock_forward.tsv` (40–42 MB `.ARW` confirmed; 2-way `Cont. Hi` greyout added) |
| `WriteSerialNumber` | Added to Setup, P42 (`6/6`) in `manifests/unlock_forward.tsv` |
| `ContShootRemain` | Added to Cam 2, P26 (`5/9`) + `0x5d8394` gate in `manifests/unlock_forward.tsv` (confirmed working with Compressed RAW) |
| `AFFrameMoveAmt` | Added to Cam 1, P19 (`10/12`) in `manifests/unlock_forward.tsv` |
| `ShootTimingDisp` | Tested and removed (`MDT_7201_01_BLACKOUT_LESS_CONT_SHOOTING = 0`; ZV-1 is not blackout-free) |

### Hardware-inapplicable items (excluded)

- **EVF / viewfinder:** `SetupEvfAdjustment`, `SetupViewFinderBright`, `CustomFinderFrameRate`, `CustomFinderLCD`, `FuncFinderClose`, `ShootingInfoDispFinder`, `TouchpadEnabledArea`, `TouchPadSettings`, `AutoMonitorOff`.
- **Interchangeable lens / IBIS / dual-slot:** `APSCSizeCrop*`, `APSCSuper35mm`, `SetupAPSCSizeRecording`, `SetupAPSCSuper35`, `CustomLensComp`, `CustomLensRingSetup`, `CustomFocusRingRotate`, `CustomReleaseWOLens`, `LensApertureDrive`, `SetupAFMicroAdjustment`, `DualAfMicroAdj`, `SteadyShotCustomFocalLength`, `SteadyShotCustomInformation`, `DoubleSlotSettings`, `ExpandedMRMedia`, `MemoryCardRecordingMedia`, `MemoryCardRecordingMode`, `PlayingMedia`, `ImageSensorBarrier`.
- **Connectivity / body-specific:** `WiredLANSetting*`, `PCRemoteWiredLANFunc`, `IPSec*`, `OneTouchNFC`, `SetupGPSSettings`, `GpsTest`, `PlaybackVoiceMemo`, `VoiceMemoVolume`, `CustomFrontCurtainShutter`, `DropSensor`, `LPFilter`, `ExtFlashSettings*`, `WirelessFlash`, `TouchOperationRange`, `CustomButtonH`, `DialLockTA`.
- **Legacy / internal / duplicate UI nodes:** `24pMode`, `AFSystem`, `AccessPoint`, `Aperture`, `ApplicationList`, `AudioMode`, `Calibration`, `CameraDataDisplay`, `Cinematone`, `ControlWithSmartPhone`, `Copy`, `DataCode`, `DeviceLock`, `DualVideoRecording`, `ExposureMode`, `FaceDetect_SmileShutter`, `Flip`, `FnFunction`, `FocalPlanePhaseSystem`, `FocusSet`, `FrameRateZako`, `FunctionRing`, `Gain`, `IAutoMode`, `ISOSetting`, `Introduction`, `LockOnAF*`, `MFAssist`, `MemoryRecallFn`, `MicrefLevel`, `MoveAFPointLR/UD`, `MovieHfrExpoMode`, `MovieSlowAndQuickExpoMode`, `NearModeInPF`, `NoiseReduction`, `ObjectTracking`, `Output4kMode`, `PCRemoteSetting`, `PhaseDetectionAF*`, `PictureEffect_Wheel`, `PowerRatio`, `PriorityOnRegisteredFaceMG`, `RemotePowerSetting`, `ResetRegisteredAfFrame`, `RichHelpGuide`, `SQFrameRateZako`, `SQHFRExpoMode`, `SQSettings`, `SelectableAfArea`, `SelfTimerOption*`, `SettingSendToSmartPhone`, `SettingSetupNtscPalSEL`, `SetupCleaningMode`, `SetupModeDialGuide`, `SetupUploadSettings`, `SetupVersionForFixedLens`, `ShootPBSelect`, `ShootSetRegistration`, `ShootTimingDisplay`, `ShootingInfoDispMonitor`, `ShutterSpeed`, `SpotContSelfTimer`, `StandardMyDial`, `SteadyShot`, `SteadyShotSettings`, `SteadyShotWithShutter`, `StillFlashControl`, `StillPrioritySetup`, `StlImageQuality`, `SuperSlowFrameRateZako`, `SuperiorAutoSettings`, `TrinityShot`, `TvAvDialRotate`, `VideoLightSet`, `WhiteBalanceColorTemp`, `WhiteBalanceKN`, `WideFocusAreaDisplay`, `WlanTest`, `WpsPush`, `Zoom*`.

### Peer-only items absent from ZV-1's `viewUnified2.so` (25 roots, not unlockable via menu patch)

- ZV-E10 only: `MovieEmphasisdurREC` (red REC frame border; compiled into ZV-E10's core `CautionConfig.so` [17.7 MB], `viewUnified2.so` [14.3 MB], and `viewUnified7.so` [580 KB], not a standalone `.so`, and absent from the RX100 line), `WTZoomSpeed*`, `FixedZoomSpeed*`, `ZoomSettingCustomKey`, `ZoomSettingRemote`, `MovieShootMode`, `MovieSteadyShotSettings*`, `MovieSteadyShotCustom*`, `PowerSettingOption`, `SQShootMode`, `SmartphoneConnectionFunction`, `SoftSkinEffect`, `StillShootMode`.
- a7C / ZV-E10: `MoveAFPointLRSTD`, `MoveAFPointLRLARGE`, `MoveAFPointUDSTD`, `MoveAFPointUDLARGE`.
- a7R IVA / a7 III: `ExtFlashSetting`, `ImageSensorBarrier`.

## 3. Feasibility matrix for ZV-1-applicable candidates

### Tier 1: High feasibility (full stack in ZV-1, no extra donor `.so`)

| Feature (`cmnViewSettingNodeRoot*`) | Options (`CautionConfig.so`) | `CC` `_getSubNode` gate | `viewUnified2.so` element | `libObj.so` | `av-cam.bin` | Status / notes |
|---|---|---|---|---|---|---|
| **`CustomExposureStep`** (*Exposure Step*) | `ZeroPointFive`, `ZeroPointThree` | None | `CmnViewProcessDataElementCustomExposureStep` | `EXPOSURE_STEP`, `ExposureStep` | `EXPOSURE_STEP`, `ExposureBiasStep` | **Added** on Cam 1, P19 (`10/12`). Present in all 4 layers. |
| **`AfWShutter`** (*AF w/ shutter*) | `On`, `Off` | None | `CmnViewProcessDataElementCustomAfWShutter` | `S1AF` | `S1AF` | Not yet added. Enables back-button AF separation. |
| **`SavingAndReadingCameraSetting`** (*Save/Load Settings*) | `SavingAndReadingCameraSetting` | None | `CmnViewProcessDataElementCustomSavingAndReadingCameraSetting` | `CameraAllSetting` | (Linux/SD layer) | **Added** on Setup, P42 (`6/6`). `libInfraCameraAllSetting.so` (68,604 B) is onboard. |
| **`AwbLockShutter`** (*Shutter AWB Lock*) | `WithS1`, `WithS2`, `Invalid` | None | — | `ShutterAwbLock` | — | **Added** on Cam 1, P19 (`10/12`). |
| **`OrientationLinkedAfPoint`** (*Swt. V/H AF Area*) | `SameForBothVerHor`, `SeparateAfPointsPosonly`, `SeparateAfPointsAreaPos` | None | `CmnViewProcessDataElementCustomOrientationLinkedAfPoint` | `OrientationLinked` | (AF point state in `libObj`/UI) | Not yet added. 3-option node. |
| **`CustomBracketOrder`** (*Bracket Order*) | `ZeroMinusPlus`, `MinusZeroPlus` | None | `CmnViewProcessDataElementCustomBracketOrder` | `BRACKET_ORDER`, `BracketOrder` | — | Not yet added. Check if already reachable inside `BracketSetting` UI first. |
| **`StillPrioritySetupAFS`** (*Priority Set in AF-S*) | `Default`/`Type02`: `AF`, `Release`, `BalancedEmphasis`; `Type01`: `AF`, `Release` | Yes (`0xc7a318`, `Bkup_Read`) | `CmnViewProcessDataElementCustomStillPrioritySetupAFS` | `ReleasePriority` | — | **Added** on Cam 1, P15 (`6/12`). Disassembly confirmed `0x01070316=0x54` already selects `Default`. |
| **`TouchShutter`** (*Touch Shutter*) | `On`, `Off` | None | `CmnViewProcessDataElementCustomTouchShutter` | `TOUCH_SHUTTER`, `TouchShutter` | `TouchShutter` | Not yet added. Check whether `TouchOperation` already covers it. |

### Tier 2: Medium feasibility or needs verification

| Feature | Options | `CC` gate | Evidence & caveat |
|---|---|---|---|
| **`RawFileType`** (*RAW File Type*) | `Compressed`, `Uncompressed` | None | **Added** on Cam 1, P11 (`2/12`). `pvt_ActionSetStillRawCompressMode`, `pvt_SetStillFormatCmdForRawCompress`, and `stl_raw_format` match a7C. Uncompressed `.ARW` files run 40–42 MB; `0x00050304=32 9a 00 00` fixes the remaining-shots counter. `Lo` works without hanging, `Mid` can freeze if held until the RTOS ring buffer fills, and `Hi` is greyed out two ways in `viewUnified2.so`. |
| **`StillPrioritySetupAFC`** (*Priority Set in AF-C*) | `AF`, `Release`, `BalancedEmphasis` | None | **Added** on Cam 1, P15 (`6/12`). `v2` element exists; no separate `libObj`/`av-cam` symbol hit for `AFC`. |
| **`RegisteredAfFrame`** (*AF Area Regist.*) | `On`, `Off` | None | `av-cam.bin` hit (`RegisteredAf`), no `v2` element or `libObj` hit. |
| **`MovieAFTransitionSpeed`** (*AF Transition Speed*) | `7 (Fast)` .. `1 (Slow)` | None | `libObj` has `TRANSITION_SPEED`, but `av-cam.bin` only shows `CheckSetAfDriveSpeed` / `CheckSetMovieAfDriveSpeed` (same as a7C). May duplicate or conflict with ZV-1's 3-step `AFDriveSpeedMovie`. |
| **`MovieAFSubjShiftSens`** (*AF Subj. Shift Sens.*) | `5 (Responsive)` .. `1 (Locked on)` | None | No `v2` element, `libObj`, or `av-cam.bin` hit; likely paired with `AFTrackingDuration` on ZV-1. |
| **`WriteSerialNumber`** (*Write Serial Number*) | `On`, `Off` | None | **Added** on Setup, P42 (`6/6`). `v2` element, 15 `libObj.so` symbols (`OSREC_SetSerialNumber`), and `av-cam.bin` `SerialNum` all match a7C. |
| **`IPTCInformation`** (*IPTC Metadata*) | `Page1` | None | `libObj` has `IPTC` hits; check whether `libInfraCameraProfile.so` handles SD import on its own. |
| **`WheelLock`** (*Dial/Wheel Lock*) | `Lock`, `UnLock` | None | `v2` element `CustomDialWheelLock` exists; previously skipped on Cam 2 P9/9. |
| **`DialLock`** (*Dial Lock*) | `Type01`: `Lock`/`UnLock`; `Type02`: `All`/`Off` | Yes (`0xc78d80`, `Bkup_Read`) | Single rear wheel on ZV-1 makes this less useful than `WheelLock`. |
| **`SelfTimerOnBracket`** | `Off`, `2Sec`, `5Sec`, `10Sec` | None | `v2` element exists; no `libObj`/`av-cam` hit. |
| **`AFFrameMoveAmt`** | `_Standard`, `_Large` | None | **Added** on Cam 1, P19 (`10/12`). `v2` element matches a7C. |
| **`MovieAudioOutputTiming`** | `Live`, `LipSync` | None | `v2` element exists; no `libObj`/`av-cam` hit. |
| **`ShootTimingDisp`** | `OnType1..6`, `Off` | Yes (`0xac6708`, `Bkup_Read`) | **Excluded.** Tested on hardware and removed: ZV-1 is not blackout-free (`MDT_7201_01_BLACKOUT_LESS_CONT_SHOOTING = 0`), so it still shows blackout frames. |
| **`ContShootRemain`** | `AlwaysDisplay`, `ShootOnlyDisplay`, `NotDisplayed` | None | **Added** on Cam 2, P26 (`5/9`) with `0x5d8394` (`MDT_0091_07_CONTINUOUS_SHOOTING_REMAINING_DISPLAY`) forced to `1`. Confirmed working in `Cont. Shooting: Hi` with `RAW File Type = Compressed`. |
| **`AutoBackLight`**, **`SetupMenuStart`**, **`ExposureCompSaveReset`**, **`AutoImageExtract`**, **`ShootStartDisp`** | Simple `On`/`Off` or 2–3 options | None | `CautionConfig` node tables exist, but no `CmnViewProcessDataElement*`, `libObj`, or `av-cam` hits turned up in the scan. |

### Tier 3: Low feasibility or low value

| Feature | Reason |
|---|---|
| **`FocusAreaLimitation`** | Empty `CautionConfig.so` table (`tables=[]`) despite `v2` element; likely missing node wiring. |
| **`MyDial`** | 15 sub-pages (`MyDial1..15`) built for multi-dial bodies (a7C/a7R IVA); ZV-1 has one rear control wheel. |
| **`JumpImageSetting`** | No `v2` element or `libObj` hit; single wheel. |
| **`StillAFIlluminator`** | Hardware-dependent (ZV-1 AF assist lamp differs from ILC body lamp control). |
| **`SSIDPWReset`**, **`DisplayMACAddress`**, **`UpdateRootCertificate`** | Empty `CautionConfig.so` tables; network admin utilities. |
| **`RemoteCtrl`** | Legacy IR remote (ZV-1 has no IR receiver and uses `BluetoothRemoteCtrl` on P32). |

## 4. Available ZV-1 menu slots (`< 6` items)

Existing ZV-1 menu pages in `viewUnified2.so` (`0x2f2800..0x2f3400`) with room for additional items using the same `V2_EXTRA_PAGES` relocation-array mechanism in [scripts/build_manifests.py](../scripts/build_manifests.py):

| Page index | Ctor offset | Lit offset | Current count | Free slots | Current items |
|---|---|---|---:|---:|---|
| **P11** (Cam 1, `2/12` Quality/NR) | `0x2f2978` | `0x2f2fa0` | `3→4` | 2 | Stock 3 + `RawFileType` |
| **P13** (Cam 1, `4/12` Memory) | `0x2f29c0` | `0x2f2fb8` | 1 | 5 | `StillMemory` |
| **P15** (Cam 1, `6/12` AF) | `0x2f2a08` | `0x2f2fd0` | `4→6` (full) | 0 | Stock 4 + `StillPrioritySetupAFS`, `StillPrioritySetupAFC` |
| **P16** (Cam 1, `7/12` Exposure) | `0x2f2a2c` | `0x2f2fdc` | `5→6` (full) | 0 | Stock 5 + `ISO_Auto_Min_Shutter_Speed_Menu` |
| **P17** (Cam 1, `8/12` Flash/Exp) | `0x2f2a50` | `0x2f2fe8` | `3→6` (full) | 0 | Stock 3 + `SpotMeteringLink`, `AelWShutter`, `ExposureStandard` |
| **P19** (Cam 1, `10/12` Soft Skin) | `0x2f2a98` | `0x2f3000` | `1→4` | 2 | `SoftSkin` + `AwbLockShutter`, `CustomExposureStep`, `AFFrameMoveAmt` |
| **P20** (Cam 1, `11/12` MF Assist) | `0x2f2abc` | `0x2f300c` | 5 | 1 | `FocusMagnifier`, `FocusMagnificationTime`, `InitRatioFocusMagnif`, `MFAssistStillAndMovie`, `PeakingSettings` |
| **P25** (Cam 2, `4/9` Marker/Rec) | `0x2f2b70` | `0x2f3048` | 5 | 1 | `MarkerDisplay`, `MarkerSettings`, `RecLamp`, `MovieRecByShutterButton`, `LiveStreaming` |
| **P26** (Cam 2, `5/9` Shutter) | `0x2f2b94` | `0x2f3054` | `3→5` | 1 | Stock 3 + `AntiFlickerShoot`, `ContShootRemain` |
| **P27** (Cam 2, `6/9` Zoom) | `0x2f2bb8` | `0x2f3060` | 2 | 4 | `ZoomSetting`, `ZoomSpeedNF` |
| **P30** (Cam 2, `9/9` Setup/Audio) | `0x2f2c24` | `0x2f3084` | `2→3` | 3 | Stock 2 + `LCDQuality` |
| **P36** (Playback, Display) | `0x2f312c` | `0x2f3ccc` | 1 | 5 | `PlaybackDisplay` |
| **P42** (Setup, `6/6` Reset) | `0x2f3204` | `0x2f3d14` | `1→4` | 2 | `Initialize` + `CopyrightInformation`, `SavingAndReadingCameraSetting`, `WriteSerialNumber` |
