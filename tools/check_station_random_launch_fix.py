"""Execute station, police and hermit launch regressions in ZX Spectrum 48K RAM.

Uses the current assembled image, and a baseline restoring the original selector,
placement hook and child-turn routine. Exhaustive seed sweeps include the preceding launch gate;
testing the isolated final RNG call would miss the original correlation bug.
"""
from collections import Counter
import argparse
import json
import math
import random
import sys
from tape import ROOT, ANALYSIS_DEPS, reference, sha
from build import symbol_map
import check_routines as cr

sys.path.insert(0, str(ANALYSIS_DEPS))
from skoolkit.simulator import Simulator
from skoolkit.simutils import PC, SP, A, F, C, IXh, IXl, IYh, IYl


def placement_checks(symbols, image, baseline):
    fixed = cr.ImageContext(symbols, image)
    original = cr.ImageContext(symbols, baseline)
    parent = symbols['InitialRuntimeState']
    child = parent+symbols['InstanceSize']
    rng = random.Random(480)
    vectors = [(32767, 0, 0), (-32767, 0, 0), (0, 32767, 0),
               (0, -32767, 0), (0, 0, 32767), (0, 0, -32767)]
    for _ in range(120):
        v = [rng.uniform(-1, 1) for _ in range(3)]
        length = math.sqrt(sum(x*x for x in v))
        vectors.append(tuple(round(x/length*32767) for x in v))
    positions = [(0, 0, 0), (1, -1, 1), (-100, 100, -100),
                 (20000, -20000, 20000)]
    cases = 0
    m = fixed.machine()
    for vector in vectors:
        for position in positions:
            m.reset()
            m.clear(child, symbols['InstanceSize'])
            for axis, (coordinate, component) in enumerate(zip(position, vector)):
                cr.put24(m.memory, child+3*axis, coordinate)
                m.poke_word(child+symbols['InstanceAxisZ']+2*axis,
                            abs(component) | (0x8000 if component < 0 else 0))
            speed = rng.randrange(256)
            m.poke(child+symbols['InstanceSpeed'], speed)
            before = list(m.memory)
            m.call('StationLaunchPlaceChild', ix=child, iy=parent, a=123, f=0x93,
                   bc=0x1357, de=0x2468, hl=0x369A)
            delta = [3*((abs(c)//2+abs(c)//4+255)//256)*(1 if c >= 0 else -1)
                     for c in vector]  # 48/64 of each 15-bit axis word, rounded by the existing mover
            got = [cr.get24(m.memory, child+3*k) for k in range(3)]
            assert got == [p+d for p, d in zip(position, delta)], (position, vector, got, delta)
            # The centre is beyond the port plane; even a Python's 112-unit tail clears it.
            distance_along_nose = sum(d*c/32768 for d, c in zip(delta, vector))
            assert 160+112 < distance_along_nose < 294, (vector, delta, distance_along_nose)
            changed = {i for i in range(len(before)) if before[i] != m.memory[i]}
            allowed = set(range(child, child+9)) | set(range(fixed.test_stack-64, fixed.test_stack))
            assert changed <= allowed, sorted(changed-allowed)
            assert m.byte(child+symbols['InstanceSpeed']) == speed
            assert (m.reg('a'), m.reg('f'), m.pair('bc'), m.pair('de'), m.pair('hl'), m.ix(), m.iy()) == \
                   (123, 0x93, 0x1357, 0x2468, 0x369A, child, parent)
            cases += 1

    # Every byte value, both toggle branches, also fractional axes. Compare the
    # actual old/new orientation routines and protect the non-station callers.
    turn_cases = 0
    for toggle in (0, 1):
        for value in range(256):
            instance = [rng.randrange(256) for _ in range(symbols['InstanceSize'])]
            instance[symbols['InstanceAxisZ']+1] = value
            results = []
            for context in (original, fixed):
                mm = context.machine()
                mm.poke(child, *instance)
                mm.poke('ChildLaunchOrientationToggle', toggle)
                mm.call('AdjustChildLaunchOrientation', ix=child, iy=parent,
                        bc=0x1357, de=0x2468, hl=0x369A)
                results.append((bytes(mm.memory[child:child+symbols['InstanceSize']]),
                                mm.byte('ChildLaunchOrientationToggle'), mm.ix(), mm.iy(),
                                mm.reg('c'), mm.pair('de'), mm.pair('hl')))
            assert results[0] == results[1], (toggle, value)
            turn_cases += 1
    # Full dispatch paths requested by the owner: hermit fighters, Thargons,
    # AI/player missiles, capsules, canisters and debris, including full slots.
    # Restore/ignore only this option's executable bytes and stack residue.
    parts = [(symbols[p+'Start'], symbols[p+'Limit']) for p in
             ('ParentLaunchSelection', 'StationLaunchPlacementHook', 'StationLaunchPlacement')]
    events = [(0x54, 7, 0), (0x34, 15, 0), (0x02, 12, 0), (0x02, 0, 4),
              (0x12, 12, 0), (0x82, 12, 0), (0x05, 12, 0), (0x06, 12, 0),
              (0x07, 12, 0), (0x08, 6, 0), (0x15, 12, 0), (0x16, 12, 0),
              (0x17, 12, 0)]
    event_cases = 0
    for event, blueprint_id, role in events:
        for occupied in (0, 5, 6, 7):
            for seed in (0, 1, 0x1234, 0xFFFF):
                for toggle in (0, 1):
                    outcomes = []
                    for context in (original, fixed):
                        mm = context.machine()
                        p = parent if role == 4 else child
                        size = symbols['InstanceSize']
                        for slot in range(1, 8):
                            mm.clear(parent+slot*size, size)
                            mm.poke(parent+slot*size+symbols['InstanceEnergy'], 100 if slot <= occupied else 0)
                        mm.poke_word('RandomSeed', seed)
                        mm.call('InitialiseShipFromBlueprint', ix=p, a=blueprint_id)
                        mm.poke(p+symbols['InstanceRoleFlags'], role)
                        for axis, coordinate in enumerate((1200, -500, 2100)):
                            cr.put24(mm.memory, p+3*axis, coordinate)
                        mm.poke('ChildLaunchOrientationToggle', toggle)
                        mm.poke('PlayerSpeed', 23)
                        mm.call('DispatchShipEvent', ix=p, iy=mm.word(p+cr.INSTANCE_BLUEPRINT), a=event)
                        ram = bytearray(mm.memory)
                        for first, last in parts:
                            ram[first:last] = bytes(last-first)
                        ram[context.test_stack-128:context.test_stack] = bytes(128)
                        regs = (mm.reg('a'), mm.reg('f'), mm.reg('c'), mm.pair('de'),
                                mm.pair('hl'), mm.ix(), mm.iy())
                        outcomes.append((ram, regs))
                    assert outcomes[0] == outcomes[1], ('Unrelated spawn changed', event, occupied, seed, toggle)
                    event_cases += 1
    # Actual main-stack budget: the station gate is tail-entered from tactics,
    # with only UpdateObjects and UpdateShipTactics return addresses above it.
    # Allow the CPU's additional interrupt return address before the IM2 handler
    # switches to its separate stack. See docs/BUILD-VARIANTS.md runtime map.
    main_stack_top = 0xFFEA
    stack_low = main_stack_top
    launched = False
    mm = fixed.machine()
    for seed in range(65536):
        mm.reset()
        mm.poke(parent+symbols['InstanceRoleFlags'], 4)
        mm.poke(parent+symbols['InstanceBehaviour'], 4)
        mm.poke(parent+symbols['InstanceEnergy'], 240)
        mm.poke('EncounterShipCount', 0)
        mm.poke('InvasionMissionState', 0)
        mm.poke_word('RandomSeed', seed)
        cr.put24(mm.memory, parent+6, 5000)
        def entered(machine):
            nonlocal launched
            launched = True
        def deepest(machine):
            nonlocal stack_low
            if launched:
                stack_low = min(stack_low, machine.r[SP])
        mm.call('TryLaunchStationTraffic', ix=parent, iy=symbols['ShipCoriolisStationBlueprint'],
                stack=main_stack_top-4,
                hooks={'StationLaunchPlaceChild': entered, 'ScaleComponentBySpeed': deepest})
        if launched:
            break
    assert launched and stack_low < main_stack_top-4
    assert stack_low-2 >= symbols['InterruptStackTop'], hex(stack_low)
    return dict(station_position_cases=cases, nonstation_orientation_cases=turn_cases,
                unchanged_other_spawn_cases=event_cases, station_launch_lowest_sp=hex(stack_low))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--placement-only', action='store_true')
    args = parser.parse_args()
    symbols = symbol_map(ROOT/'build/game.map')
    image = (ROOT/'build/game.bin').read_bytes()
    base = symbols['GameImage']
    start, end = symbols['L_F44A'], symbols['L_F470']
    assert symbols['STATION_RANDOM_LAUNCH_FIX'] == 1, 'Build stationrandomlaunchfix=yes first'
    assert (start, end, end-start) == (0xF44A, 0xF470, 38)
    directory = ROOT/'build/station-random-launch-check'
    directory.mkdir(parents=True, exist_ok=True)
    variant = 'adder' if symbols['SHIP_ADDER'] else 'krait'
    output = directory/f'{variant}{"-placement" if args.placement_only else ""}.json'
    output.unlink(missing_ok=True)
    original = reference()[1][5].payload
    baseline = bytearray(image)
    parts = [(start, end)] + [(symbols[p+'Start'], symbols[p+'Limit'])
                             for p in ('StationLaunchPlacementHook', 'StationLaunchPlacement')]
    for first, last in parts:
        baseline[first-base:last-base] = original[first-base:last-base]
    placement = placement_checks(symbols, image, baseline)
    print('PASS: station placement and non-station orientation: '+str(placement), flush=True)
    if args.placement_only:
        output.write_text(json.dumps(dict(passed=True, machine='ZX Spectrum 48K',
            game_sha256=sha(image), checks=placement), indent=2)+'\n', encoding='utf-8')
        return
    rom = (ROOT/'assets/zxspectrum48k.rom').read_bytes()
    assert len(rom) == 0x4000
    seed_address = symbols['L_ED35']
    parent = symbols['InitialRuntimeState']
    stack = 0x5CF0  # Test-only stack below the runtime font.

    def memory(payload):
        ram = [0]*65536
        ram[:len(rom)] = rom
        ram[base:base+len(payload)] = payload
        return ram

    def header(ram, ship_id):
        table = symbols['ShipBlueprintsAndDispatchTables']
        offset = table+ship_id*(2 if symbols['SHIP_ADDER'] else 4)
        if not symbols['SHIP_ADDER']:
            offset += 1
        return ram[offset]+256*ram[offset+1]

    def sweep(payload, entry, hostile=False, special=False, count=0, subtype=0, ship_id=0):
        ram = memory(payload)
        ram[parent+0x26] = 4
        ram[parent+0x21] = 4 if hostile else 0
        ram[parent+0x20] = 6
        ram[symbols['L_DA1B']] = count
        ram[symbols['L_A871']] = 4 if special else 0
        ram[symbols['L_DA16']] = 0
        blueprint = header(ram, ship_id)
        sim = Simulator(ram)
        r = sim.registers
        results = []
        for seed in range(65536):
            ram[seed_address:seed_address+2] = [seed&255, seed>>8]
            ram[stack:stack+2] = [0, 0]
            r[PC], r[SP], r[F], r[C] = symbols[entry], stack, 0, subtype
            r[IXh], r[IXl] = parent>>8, parent&255
            r[IYh], r[IYl] = blueprint>>8, blueprint&255
            calls = 0
            for _ in range(200):
                pc = r[PC]
                if pc == end or pc in (0, symbols['L_F7DF']):
                    results.append((r[A] if pc == end else None,
                                    ram[seed_address]+256*ram[seed_address+1], calls))
                    break
                calls += pc == symbols['L_ED24']
                sim.opcodes[ram[pc]]()
            else:
                raise AssertionError(('Selection did not terminate', entry, seed))
        return results

    def counts(results):
        return dict(Counter('no launch' if row[0] is None else str(row[0]) for row in results))

    checks = {}
    for count in (0, 3, 4):
        before = sweep(baseline, 'L_F846', count=count)
        after = sweep(image, 'L_F846', count=count)
        assert all(b[1:] == a[1:] and (b[0] is None) == (a[0] is None)
                   for b, a in zip(before, after)), 'Station gate or RNG advancement changed'
        expected = {'no launch': 65536} if count == 4 else {'9': 256, '10': 256, 'no launch': 65024}
        assert counts(after) == expected
        assert counts(before) == ({'no launch': 65536} if count == 4 else {'10': 512, 'no launch': 65024})
        checks[f'calm_station_count_{count}'] = dict(before=counts(before), after=counts(after))
    print('PASS: all 65,536 seeds at each calm-station gate; Cobra/Python 256/256; RNG progression unchanged.', flush=True)

    # Includes the hostile gate and special-mode alternate Thargoid branch.
    for special in (False, True):
        for count in (0, 3, 4):
            before = sweep(baseline, 'L_F846', hostile=True, special=special, count=count)
            after = sweep(image, 'L_F846', hostile=True, special=special, count=count)
            assert after == before, ('Police station changed', special, count)
            assert all(row[0] in (None, 15 if special else 8) for row in after)
            if count < 4:
                assert any(row[0] is not None for row in after)
            checks[f'hostile_station_special_{special}_count_{count}'] = counts(after)
    print('PASS: police Viper and special-mode launches match original for every seed and both sides of the AI-count limit.', flush=True)

    for ship_id, name, types in ((7, 'rock_hermit', {16, 17}), (15, 'thargoid', {18})):
        before = sweep(baseline, 'L_F780', ship_id=ship_id)
        after = sweep(image, 'L_F780', ship_id=ship_id)
        assert after == before, name+' launch choice or RNG sequence changed'
        assert {row[0] for row in after} == types | {None}
        checks[name] = counts(after)
    print('PASS: rock hermit Sidewinder/Krait-or-Adder and Thargoid/Thargon gates match original for every seed.', flush=True)

    # Continue through actual allocation, blueprint loading, inherited attitude
    # and parent rotation, including no-free-slot returns. No instructions mocked.
    allocation_cases = 0
    trader_types = set()
    for subtype, ship_id in ((1, 0), (2, 0), (3, 15), (4, 0), (5, 7)):
        for occupied in (0, 5, 6):
            for hostile in (False, True):
                for seed in (0, 1, 255, 256, 257, 0x1234, 0x8000, 0xFFFF):
                    outcomes = []
                    for payload in (baseline, image):
                        ram = memory(payload)
                        p = parent if ship_id == 0 else parent+0x27
                        for slot in range(1, 7):
                            ram[parent+slot*0x27+0x22] = 100 if slot <= occupied else 0
                        ram[p:p+0x1B] = [(i*7+3)&255 for i in range(0x1B)]
                        for axis, coordinate in enumerate((1200, -500, 2100)):
                            cr.put24(ram, p+3*axis, coordinate)
                        ram[p+0x22] = 200
                        ram[p+0x21] = 4 if hostile else 0
                        ram[p+0x26] = 4 if ship_id == 0 else 0
                        ram[p+0x23:p+0x25] = header(ram, ship_id).to_bytes(2, 'little')
                        ram[seed_address:seed_address+2] = seed.to_bytes(2, 'little')
                        ram[stack:stack+2] = [0, 0]
                        sim = Simulator(ram, {'PC': symbols['L_F876'], 'SP': stack,
                                               'IX': p, 'IY': header(ram, ship_id),
                                               'A': subtype*16+4, 'F': 0})
                        r = sim.registers
                        selected = None
                        for _ in range(10000):
                            pc = r[PC]
                            if pc == end:
                                selected = r[A]
                            if pc == 0:
                                break
                            sim.opcodes[ram[pc]]()
                        else:
                            raise AssertionError('Full allocation did not return')
                        assert r[SP] == stack+2
                        assert r[IXh]*256+r[IXl] == p, 'Parent IX not restored'
                        assert bool(r[F]&0x40) == (occupied != 6), 'Wrong allocation success flag'
                        if occupied != 6:
                            expected_header = header(ram, selected)
                            children = [parent+n*0x27 for n in range(1, 7)
                                        if parent+n*0x27 != p and ram[parent+n*0x27+0x22] != 0
                                        and ram[parent+n*0x27+0x23:parent+n*0x27+0x25] == list(expected_header.to_bytes(2, 'little'))]
                            assert len(children) == 1, ('Missing or duplicate child', subtype, selected)
                            child = children[0]
                            if hostile:
                                assert ram[child+0x21]&4, 'Parent hostility lost'
                            if subtype == 2:
                                trader_types.add(selected)
                            if ship_id == 0:
                                assert ram[child+9:child+0x1B] == ram[p+9:p+0x1B]
                                assert ram[child+0x1B] == ram[expected_header+6]//2, 'Launch speed changed'
                                for axis in range(3):
                                    component = ram[p+9+2*axis] | (ram[p+10+2*axis] & 127) << 8
                                    delta = 3*((component//2+component//4+255)//256)
                                    if ram[p+10+2*axis] & 128:
                                        delta = -delta
                                    expected = cr.get24(ram, p+3*axis)+(delta if payload is image else 0)
                                    assert cr.get24(ram, child+3*axis) == expected, (subtype, axis, expected)
                                # Compare every other resulting state byte with the original.
                                ram[child:child+9] = ram[p:p+9]
                        # Ignore executable differences and popped stack residue.
                        for first, last in parts:
                            ram[first:last] = [0]*(last-first)
                        ram[0x5C00:0x5D00] = [0]*0x100
                        # B was scratch in the old turn routine; the compact loop preserves it.
                        outcomes.append((bytes(ram), tuple(r[i] for i in range(12) if i != 2), r[SP]))
                    if subtype != 2:
                        assert outcomes[0] == outcomes[1], ('Allocation state changed', subtype, occupied, hostile, seed)
                    allocation_cases += 1
    assert trader_types == {9, 10}
    checks['full_allocation_cases'] = allocation_cases
    checks.update(placement)
    print(f'PASS: {allocation_cases} paired full-allocation cases, including Vipers, hermit fighters, Thargons and full slots.', flush=True)
    output.write_text(json.dumps(dict(passed=True, machine='ZX Spectrum 48K',
        game_sha256=sha(image), replacement_bytes=sum(b-a for a, b in parts), added_bytes=0,
        seeds_per_sweep=65536, checks=checks), indent=2)+'\n', encoding='utf-8')


if __name__ == '__main__':
    main()
