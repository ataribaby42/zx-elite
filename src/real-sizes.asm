; Optional model scale. Round unsigned magnitudes to the nearest integer.
; Normals are also face-test origins, so they scale with the vertices.
IF REAL_SIZES
    defc RealSizesMissileNumerator = 3
    defc RealSizesMissileDenominator = 10
    defc RealSizesCargoCanisterNumerator = 1
    defc RealSizesCargoCanisterDenominator = 2
ELSE
    defc RealSizesMissileNumerator = 1
    defc RealSizesMissileDenominator = 1
    defc RealSizesCargoCanisterNumerator = 1
    defc RealSizesCargoCanisterDenominator = 1
ENDIF

defc RealSizesMissileContactRadius = 40
defc RealSizesOriginalScoopRadius = 180
defc RealSizesCanisterScoopRadius = RealSizesOriginalScoopRadius/2

; Reuse the original contact selection and coordinate-check space. No new RAM.
; All actual scoopable blueprints except the canister have nonzero cargo flags.
; Missile contact uses its original radius independently of the smaller model.
MACRO RealSizesContactCode
    LD D,0
    LD E,(IY+1)
    LD A,(IX+InstanceRoleFlags)
    RRCA
    JR C,RealSizesMissileContact
    RRCA
    JR NC,RealSizesCheckAxes
    LD E,RealSizesOriginalScoopRadius
    LD A,(IY+0)
    OR A
    JR NZ,RealSizesCheckAxes
    LD E,RealSizesCanisterScoopRadius
    JR RealSizesCheckAxes
RealSizesMissileContact:
    LD E,RealSizesMissileContactRadius
    LD A,(IX+InstanceAiState)
    CP 1
    RL D                           ; target 0: add 256, as in the original
RealSizesCheckAxes:
    PUSH BC
    PUSH IX
    POP HL
    LD B,3
RealSizesContactAxis:
    LD A,(HL)
    INC HL
    SUB E
    LD A,(HL)
    SBC A,D
    JR NC,RealSizesContactAxesEnd
    INC HL
    INC HL                         ; skip the sign/high byte
    DJNZ RealSizesContactAxis
RealSizesContactAxesEnd:
    POP BC
    RET NC                         ; any magnitude >= radius: no contact
    LD A,(IX+8)
    AND $7F
    RET NZ                         ; preserve the original high-z rejection
    defs RealSizesContactLimit-GameLoadAddress-($-GameImage),0
ENDM
