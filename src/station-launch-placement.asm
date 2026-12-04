; stationrandomlaunchfix=yes: place station children ahead of the docking port.
; Reuse the original 92-byte child-orientation area by looping its three axes.
; The public AdjustChildLaunchOrientation entry remains at the original address.
; No persistent storage, model changes, frame updates or extra RNG calls.
defc StationLaunchOffset = 288
defc StationLaunchSteps = 3
defc StationLaunchStepSpeed = StationLaunchOffset/(2*StationLaunchSteps)
assert StationLaunchStepSpeed <= 63
assert StationLaunchStepSpeed*2*StationLaunchSteps = StationLaunchOffset

MACRO StationLaunchPlacementCode
    LD A,(ChildLaunchOrientationToggle)
    XOR 1
    LD (ChildLaunchOrientationToggle),A
    PUSH BC
    PUSH DE
    PUSH IX
    LD C,A
    LD B,3
StationChildTurnAxis:
    LD A,(IX+InstanceAxisY+1)
    BIT 0,C
    JR NZ,StationChildSwapAxes
    XOR $80                       ; toggle 0: new nose = -old up
StationChildSwapAxes:
    LD D,(IX+InstanceAxisZ+1)
    LD (IX+InstanceAxisZ+1),A
    LD (IX+InstanceAxisY+1),D
    BIT 0,C
    JR Z,StationChildNextAxis
    LD A,(IX+InstanceAxisX+1)
    XOR $80                       ; toggle 1: also reverse the side axis
    LD (IX+InstanceAxisX+1),A
StationChildNextAxis:
    INC IX
    INC IX
    DJNZ StationChildTurnAxis
    POP IX
    POP DE
    POP BC
    RET

; Enter with flags from BIT 2,(IY+InstanceRoleFlags), IX=child, IY=parent.
; Non-station launches retain their original two alternating orientations.
StationLaunchPlaceChild:
    JR Z,AdjustChildLaunchOrientation
    PUSH AF
    PUSH BC
    PUSH DE
    PUSH HL
    LD A,(IX+InstanceSpeed)
    PUSH AF
    LD (IX+InstanceSpeed),StationLaunchStepSpeed
    CALL MoveObjectAlongNose
    CALL MoveObjectAlongNose
    CALL MoveObjectAlongNose
    assert StationLaunchSteps = 3
    POP AF
    LD (IX+InstanceSpeed),A
    POP HL
    POP DE
    POP BC
    POP AF
    RET
StationLaunchPlacementEnd:
    assert StationLaunchPlacementEnd-AdjustChildLaunchOrientation <= StationLaunchPlacementLimit-StationLaunchPlacementStart
    defs StationLaunchPlacementLimit-GameLoadAddress-($-GameImage),0
ENDM
