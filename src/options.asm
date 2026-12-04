; Build-time modification switches. The default reconstructs the original tape.
; Fixed machine memory-map boundary, not an address of a relocatable routine.
defc GameLoadAddress = $6048
IFNDEF REAL_SIZES
    defc REAL_SIZES = 0
ENDIF
assert REAL_SIZES = 0 || REAL_SIZES = 1
defc RealSizesContactStart = $EA56
defc RealSizesContactLimit = $EA94
INCLUDE "real-sizes.asm"

IFNDEF SHIP_ADDER
    defc SHIP_ADDER = 0
ENDIF
assert SHIP_ADDER = 0 || SHIP_ADDER = 1

IFNDEF LASER_SINGLE
    defc LASER_SINGLE = 0
ENDIF
assert LASER_SINGLE = 0 || LASER_SINGLE = 1

IFNDEF FONT_48
    defc FONT_48 = 0
ENDIF
assert FONT_48 = 0 || FONT_48 = 1

IFNDEF FONT_128FIX
    defc FONT_128FIX = 0
ENDIF
assert FONT_128FIX = 0 || FONT_128FIX = 1
IFNDEF FONT_128FIX_ECM_S
    defc FONT_128FIX_ECM_S = 0
ENDIF
assert FONT_128FIX_ECM_S = 0 || FONT_128FIX_ECM_S = 1
assert FONT_48 + FONT_128FIX + FONT_128FIX_ECM_S <= 1

IFNDEF SCANNER_PIXEL_FIX
    defc SCANNER_PIXEL_FIX = 0
ENDIF
assert SCANNER_PIXEL_FIX = 0 || SCANNER_PIXEL_FIX = 1

IFNDEF STATION_RANDOM_LAUNCH_FIX
    defc STATION_RANDOM_LAUNCH_FIX = 0
ENDIF
assert STATION_RANDOM_LAUNCH_FIX = 0 || STATION_RANDOM_LAUNCH_FIX = 1

IFNDEF STATION_SLOT_FIX
    defc STATION_SLOT_FIX = 0
ENDIF
assert STATION_SLOT_FIX = 0 || STATION_SLOT_FIX = 1

; Original fixed boundaries of the four areas that stationslotfix=yes replaces:
; the flag store at the station switch-on and three free areas of the image.
defc StationSwitchOnStoreStart = $77CB
defc StationSwitchOnStoreLimit = $77CE
defc StationSlotAlignStart = $E88B
defc StationSlotAlignLimit = $E8CF
defc StationSlotRoofStart = $AC56
defc StationSlotRoofLimit = $AC77
defc StationSlotFinishStart = $FCED
defc StationSlotFinishLimit = $FD00
IF STATION_SLOT_FIX
    INCLUDE "station-slot-fix.asm"
ENDIF

IFNDEF FUEL_FIX
    defc FUEL_FIX = 0
ENDIF
assert FUEL_FIX = 0 || FUEL_FIX = 1

; Original fixed boundaries of the five areas that fuelfix=yes replaces: two calls
; and three free areas of the image.
defc FuelLaunchHookStart = $7B85                ; CALL PrepareShipForLaunch in LaunchFromStation
defc FuelLaunchHookLimit = $7B88
defc FuelPriceHookStart = $B53F                 ; CALL BeginTradeScreen in EquipShipScreen
defc FuelPriceHookLimit = $B542
defc FuelPricePartStart = $B31B
defc FuelPricePartLimit = $B32B
defc FuelEconomyPartStart = $A89B
defc FuelEconomyPartLimit = $A8AA
defc FuelStorePartStart = $9A3A
defc FuelStorePartLimit = $9A46
IF FUEL_FIX
    INCLUDE "fuel-fix.asm"
ENDIF

IFNDEF HYPERSPACE_DOCKING_FIX
    defc HYPERSPACE_DOCKING_FIX = 0
ENDIF
assert HYPERSPACE_DOCKING_FIX = 0 || HYPERSPACE_DOCKING_FIX = 1

; Original fixed boundaries of the instruction that hyperspacedockingfix=yes replaces:
; CheckDocking's LD A,(HyperspaceKeyLatch) becomes LD A,(JumpTunnelMode).
defc HyperspaceDockingCheckStart = $70BE
defc HyperspaceDockingCheckLimit = $70C1

IFNDEF AI_COURAGE_FIX
    defc AI_COURAGE_FIX = 0
ENDIF
assert AI_COURAGE_FIX = 0 || AI_COURAGE_FIX = 1

; Original fixed boundaries of the courage update in ApplyPlayerLaserHit that
; aicouragefix=yes replaces in place (src/ai-courage-fix.asm).
defc AiCourageHitStart = $EC6A
defc AiCourageHitLimit = $EC7D

IFNDEF SCANNER_BLIP_FIX
    defc SCANNER_BLIP_FIX = 0
ENDIF
assert SCANNER_BLIP_FIX = 0 || SCANNER_BLIP_FIX = 1

; Original fixed boundaries of the three parts of DrawScannerContacts that
; scannerblipfix=yes replaces in place (src/scanner-blip-fix.asm).
defc ScannerBlipStepStart = $8CE0
defc ScannerBlipStepLimit = $8CF3
defc ScannerBlipCentreStart = $8D0B
defc ScannerBlipCentreLimit = $8D0D
defc ScannerBlipGuardStart = $8DCC
defc ScannerBlipGuardLimit = $8DDE
IF SCANNER_BLIP_FIX
    INCLUDE "scanner-blip-fix.asm"
ENDIF

IFNDEF COMPASS_FLICKER_FIX
    defc COMPASS_FLICKER_FIX = 0
ENDIF
assert COMPASS_FLICKER_FIX = 0 || COMPASS_FLICKER_FIX = 1
defc CompassScannerCopyStart = $8E6B
defc CompassScannerCopyLimit = $8E85

IFNDEF STARDUST_FIX
    defc STARDUST_FIX = 0
ENDIF
assert STARDUST_FIX = 0 || STARDUST_FIX = 1

; Original fixed boundaries of GetDustPixelAddress, which stardustfix=yes replaces
; in place (src/stardust-fix.asm).
defc StardustPixelStart = $A2EF
defc StardustPixelLimit = $A334
IF STARDUST_FIX
    INCLUDE "stardust-fix.asm"
ENDIF

IFNDEF MISSILE_TARGET_FIX
    defc MISSILE_TARGET_FIX = 0
ENDIF
assert MISSILE_TARGET_FIX = 0 || MISSILE_TARGET_FIX = 1

; Original fixed boundaries of the missile test in ReleaseTargetLocks that
; missiletargetfix=yes replaces: BIT 0,(IX+$26), which tests the removed object,
; becomes BIT 0,(IY+$26), which tests the slot being scanned.
defc MissileTargetCheckStart = $EB82
defc MissileTargetCheckLimit = $EB86

IFNDEF TEXT_FULL_STOP_FIX
    defc TEXT_FULL_STOP_FIX = 0
ENDIF
assert TEXT_FULL_STOP_FIX = 0 || TEXT_FULL_STOP_FIX = 1

; Original fixed boundaries of the two parts that textfullstopfix=yes replaces
; (src/text-full-stop-fix.asm): the start of BufferJustifiedCharacter, and the zero
; padding before the page-aligned square tables.
defc TextFullStopBufferStart = $BCFC
defc TextFullStopBufferLimit = $BD1B
defc TextFullStopHookStart = $BDF5
defc TextFullStopHookLimit = $BE00
IF TEXT_FULL_STOP_FIX
    INCLUDE "text-full-stop-fix.asm"
ENDIF

IFNDEF IFF_UNIT
    defc IFF_UNIT = 0
ENDIF
assert IFF_UNIT = 0 || IFF_UNIT = 1

; Original fixed boundaries of the eight parts that iffunit=yes replaces
; (src/iff-unit.asm): the energy bomb code, its W key and its name become an
; I.F.F. unit that makes threats blink on the scanner.
defc IffScannerHookStart = $8C3D                ; LD A,(IX+$22) of each DrawScannerContacts slot
defc IffScannerHookLimit = $8C40
defc IffBombVectorStart = $91C9                 ; JP UseEnergyBomb in the unreferenced vector block
defc IffBombVectorLimit = $91CC
defc IffScannerCodeStart = $9260                ; UseEnergyBomb
defc IffScannerCodeLimit = $9280
defc IffUnitTextStart = $9D84                   ; token 113 ENERGY BOMB .. end of the dictionary
defc IffUnitTextLimit = $9E74
defc IffBlinkHookStart = $A568                  ; CALL UseEnergyBomb in UpdateCockpitSystems
defc IffBlinkHookLimit = $A56B
defc IffShipCodeStart = $DAC1                   ; energy bomb test in the UpdateObjects slot loop
defc IffShipCodeLimit = $DAD8
defc IffObjectsTailStart = $DBC8                ; end of UpdateObjects: clears EnergyBombPending
defc IffObjectsTailLimit = $DBD5
defc IffBombKeyStart = $FF72                    ; KeyActionTable entry of W
defc IffBombKeyLimit = $FF74
IF IFF_UNIT
    INCLUDE "iff-unit.asm"
ENDIF

IFNDEF RANDOMIZED_SPAWN
    defc RANDOMIZED_SPAWN = 0
ENDIF
assert RANDOMIZED_SPAWN = 0 || RANDOMIZED_SPAWN = 1

; Original fixed boundaries of the five parts that randomizedspawn=yes replaces
; (src/randomized-spawn.asm): a single ship of a random encounter takes the calm or
; the hostile placement at random instead of by its hostility.
defc RandomizedSpawnIdPushStart = $F2FE         ; LD B,A in InitialiseShipFromBlueprint (B is not read)
defc RandomizedSpawnIdPushLimit = $F2FF
defc RandomizedSpawnPlacementStart = $F338      ; last fields and hostility test of the loader
defc RandomizedSpawnPlacementLimit = $F356
defc RandomizedSpawnAspEntryStart = $F653       ; JR InitialiseEncounterShip of the special Asp
defc RandomizedSpawnAspEntryLimit = $F655
defc RandomizedSpawnRequestStart = $F6C8        ; InitialiseEncounterShip
defc RandomizedSpawnRequestLimit = $F6DB
defc RandomizedSpawnHermitStart = $F6FB         ; trader and Rock hermit/Viper choice
defc RandomizedSpawnHermitLimit = $F70E
IF RANDOMIZED_SPAWN
    INCLUDE "randomized-spawn.asm"
ENDIF

; Original fixed boundaries of the shared parent-ship launch selector.
defc ParentLaunchSelectionStart = $F44A
defc ParentLaunchSelectionLimit = $F470
defc StationLaunchPlacementHookStart = $F47C
defc StationLaunchPlacementHookLimit = $F47F
defc StationLaunchPlacementStart = $F48A
defc StationLaunchPlacementLimit = $F4E6
IF STATION_RANDOM_LAUNCH_FIX
    INCLUDE "station-launch-placement.asm"
ENDIF

; Original, fixed boundaries of the instrument drawing code being replaced.
defc CockpitIndicatorsStart = $A660
defc CockpitIndicatorsLimit = $A706
defc ScannerEcmOverlap = $50C9
; Fixed screen-cell locations and packed text coordinates, not code pointers.
defc EncounterCircleTop = $5029
defc EncounterCircleBottom = EncounterCircleTop+32
defc EcmIndicatorTop = ScannerEcmOverlap-1
defc StationIndicatorTop = $50D6
defc MissileDisplayCoordinates = (23 << 8) | 2
defc SingleLaserStartCoordinates = $003F

; Startup-only storage, before the $C000 graphics buffer is first reused.
defc VariantStartupStorage = $C600
defc VariantStartupLimit = $C640

IFNDEF DOCKING_ROTATION
    defc DOCKING_ROTATION = 0
ENDIF
assert DOCKING_ROTATION = 0 || DOCKING_ROTATION = 1
; Original docking success block and shared reclaimed-code boundaries.
defc DockingRotationHookStart = $EB0A
defc DockingRotationHookLimit = $EB10
defc DockingRotationLoadStart = $D3DD
defc DockingRotationLoadLimit = $D3E2
defc DockingRotationCompareStart = $D3F7
defc DockingRotationCompareLimit = $D3FF
IF DOCKING_ROTATION
    INCLUDE "docking-rotation.asm"
ENDIF

IFNDEF ROTATION_DRIFT_FIX
    defc ROTATION_DRIFT_FIX = 0
ENDIF
assert ROTATION_DRIFT_FIX = 0 || ROTATION_DRIFT_FIX = 1
; Fixed original patch boundaries, not relocatable routine addresses.
defc CompetitionSecurityStart = $D386
defc CompetitionSecurityLimit = $D3E2
defc CompetitionParityStart = $D3F0
defc CompetitionParityLimit = $D3FF
defc RotationDriftRotationStart = $DED1
defc RotationDriftRotationLimit = $DF0B
; With rotation repair, reuse its six-byte tail. Otherwise use six bytes
; immediately after the competition-removal jump; original motion stays intact.
IF ROTATION_DRIFT_FIX
    defc DockingRotationAcceptStart = $DF05
    defc DockingRotationAcceptLimit = RotationDriftRotationLimit
ELSE
    defc DockingRotationAcceptStart = $D388
    defc DockingRotationAcceptLimit = $D38E
ENDIF
defc RotationDriftProductStart = $DF80
defc RotationDriftProductLimit = $DF84
IF ROTATION_DRIFT_FIX
    INCLUDE "rotation-drift-fix.asm"
ENDIF

defc RotationDriftHighMultiplyStart = $DF64
defc RotationDriftHighMultiplyLimit = $DF67
defc RotationDriftMidMultiplyStart = $DF6B
defc RotationDriftMidMultiplyLimit = $DF6E
defc RotationDriftLowMultiplyStart = $DF78
defc RotationDriftLowMultiplyLimit = $DF7B

; Rotation and docking helpers reuse the competition code. Python builds resolve this
; dependency first; direct assembly defaults to it and rejects a conflict.
IFNDEF COMPETITION_REMOVE
    defc COMPETITION_REMOVE = ROTATION_DRIFT_FIX || DOCKING_ROTATION
ENDIF
assert COMPETITION_REMOVE = 0 || COMPETITION_REMOVE = 1
assert !ROTATION_DRIFT_FIX || COMPETITION_REMOVE
assert !DOCKING_ROTATION || COMPETITION_REMOVE
IF COMPETITION_REMOVE
    INCLUDE "competition-remove.asm"
ENDIF

IFNDEF TRAFFIC_CONTROL
    defc TRAFFIC_CONTROL = 0
ENDIF
assert TRAFFIC_CONTROL = 0 || TRAFFIC_CONTROL = 1
; Four disjoint original regions: trader hook, shared proximity code and two
; unreferenced fragments. The compact proximity test retains all caller results.
defc TrafficControlHookStart = $F871
defc TrafficControlHookLimit = $F876
defc TrafficControlProximityStart = $F882
defc TrafficControlProximityLimit = $F8A2
defc TrafficControlXYStart = $7818
defc TrafficControlXYLimit = $781F
defc TrafficControlZStart = $91CC
defc TrafficControlZLimit = $91D2
IF TRAFFIC_CONTROL
    INCLUDE "traffic-control.asm"
ENDIF
