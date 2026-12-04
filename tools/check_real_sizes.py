"""Check realsizes=yes geometry and behaviour in the ZX Spectrum 48K simulator.

Run after make.bat realsizes=yes verify=no, with either ship variant.
Uses the supplied 48K ROM, assembled code and immutable reference blueprints.
"""
import json

from tape import ROOT, RELEASE_TAP, parse, reference, sha
from build import symbol_map
from analyze_ship_blueprints import parse_table, GAME_BASE
import check_routines as cr


def main():
    out = ROOT/'build/real-sizes-check'
    out.mkdir(parents=True, exist_ok=True)
    report_path = out/'verification.json'
    report_path.unlink(missing_ok=True)
    symbols = symbol_map(ROOT/'build/game.map')
    assert symbols['REAL_SIZES'] == 1, 'Build realsizes=yes first'
    image = (ROOT/'build/game.bin').read_bytes()
    assert parse(RELEASE_TAP.read_bytes())[5].payload == image
    original = reference()[1][5].payload
    records = parse_table(original, GAME_BASE)
    ctx = cr.ImageContext(symbols, image)
    base = symbols['GameImage']
    report = dict(machine='ZX Spectrum 48K', game_sha256=sha(image),
                  ship='adder' if symbols['SHIP_ADDER'] else 'krait')

    # Independent byte expectations: scale only sizes and detail thresholds,
    # keeping signs, topology, flags, speed, energy and all table lengths.
    geometry_bytes = 0
    for model, percent in ((records[1], 30), (records[4], 50)):
        start = model['address']
        expected = bytearray(original[start-base:model['geometry_end']-base])
        def rounded(value):
            return (value*percent + 50)//100
        for field in (1, 11):
            expected[field] = rounded(expected[field])
        for section, unit in (('vertices', 6), ('edges', 4), ('faces', 4)):
            offset = model[section+'_address']-start
            for record_index in range(model[section]):
                row = offset+record_index*unit
                if section != 'edges':
                    for axis in range(3):
                        expected[row+axis] = rounded(expected[row+axis])
                threshold = row+(0 if section == 'edges' else 3)
                value = expected[threshold]
                if value & 31 != 31:
                    expected[threshold] = (value & 0xE0) | rounded(value & 31)
        current = symbols['Ship'+model['label']+'Blueprint']-base
        assert image[current:current+len(expected)] == expected, model['label']
        geometry_bytes += len(expected)
    report['geometry_bytes_checked'] = geometry_bytes

    # Every original real object type, both signs and every contact-box face.
    # Exhaustively sweep the affected types; sample all other blueprint limits.
    m = ctx.machine()
    instance = symbols['InitialRuntimeState']+symbols['InstanceSize']
    contacts = 0
    scoopable = {2, 3, 4, 5, 18}
    for record in records:
        model_id = record['id']
        label = 'Adder' if model_id == 17 and symbols['SHIP_ADDER'] else record['label']
        blueprint = symbols['Ship'+label+'Blueprint']
        flags = 1 if model_id == 1 else 0x0A if model_id in scoopable else 4 if model_id == 0 else 0
        if model_id in scoopable:
            assert (record['cargo_flags'] == 0) == (model_id == 4)
        for target in ((0, 3) if model_id == 1 else (0x7E,)):
            radius = (296 if target == 0 else 40) if model_id == 1 else \
                     90 if model_id == 4 else 180 if model_id in scoopable else image[blueprint-base+1]
            values = range(342) if model_id in (1, 4) else (0, radius-1, radius, radius+1, 255, 256, 65535)
            for axis in range(3):
                for sign in (-1, 1):
                    for value in values:
                        m.reset()
                        m.clear(instance, symbols['InstanceSize'])
                        position = [0, -1, 0]
                        position[axis] = sign*value
                        for k, coordinate in enumerate(position):
                            cr.put24(m.memory, instance+3*k, coordinate)
                        m.poke(instance+cr.INSTANCE_FLAGS26, flags)
                        m.poke(instance+cr.INSTANCE_FLAGS25, target)
                        m.poke('FuelScoopsFitted', 1)
                        m.poke('CargoFreeSpace', 5)
                        outcome = []
                        stubs = {'CollideWithObject': lambda mm: outcome.append('collision'),
                                 'TestStationDocking': lambda mm: outcome.append('contact'),
                                 'ReleaseTargetLocks': None,
                                 'ScoopCargoItem': lambda mm: outcome.append('scoop')}
                        m.call('HandleObjectContact', ix=instance, iy=blueprint, bc=0x5A3C, stubs=stubs)
                        assert bool(outcome) == (value < radius), (label, target, position, radius, outcome)
                        assert m.ix() == instance and m.iy() == blueprint
                        # The compact axis loop must not corrupt its caller's BC.
                        assert m.pair('bc') == 0x5A3C, (label, position)
                        contacts += 1
    report['contact_cases'] = contacts
    report['scooping_cases'] = cr.check_p9_scooping(ctx)
    contact = cr.P9Contact(ctx)
    for distance in (89, 90, 91):
        result = contact.run(4, [0, -distance, 9], roles=0x0A,
                             random_value=5, FuelScoopsFitted=1)
        assert result['cargo'] == ({5: 1} if distance < 90 else {})
        assert (result['energy'] == 0) == (distance < 90)

    # High z and the original early return while dying, even at otherwise near positions.
    for dead, z in ((1, 0), (0, 65536), (0, -65536)):
        m.reset()
        m.clear(instance, symbols['InstanceSize'])
        m.poke('PlayerDeadFlag', dead)
        m.poke(instance+cr.INSTANCE_FLAGS26, 0x0A)
        cr.put24(m.memory, instance+3, -1)
        cr.put24(m.memory, instance+6, z)
        reached = []
        m.call('HandleObjectContact', ix=instance, iy=symbols['ShipCargoCanisterBlueprint'],
               stubs={'CollideWithObject': lambda mm: reached.append(True),
                      'ScoopCargoItem': lambda mm: reached.append(True)})
        assert not reached, (dead, z)

    # Execute the real dot/wireframe branch on both sides of each new threshold.
    transitions = 0
    for label, distance in (('Missile', 4), ('CargoCanister', 6)):
        blueprint = symbols['Ship'+label+'Blueprint']
        for depth in (0, distance*256-1, distance*256, distance*256+1, 65535):
            m.reset()
            m.poke_word('ObjectViewDepth', depth)
            m.poke('ProjectedX', 0x7F)  # dot path exits without touching the screen
            reached = []
            m.call('L_E10E', ix=instance, iy=blueprint,
                   stubs={'DrawObjectWireframe': lambda mm: reached.append('model'),
                          'DrawAiBeamFromCentre': lambda mm: reached.append('dot')})
            assert reached == ['model' if depth < distance*256 else 'dot'], (label, depth, reached)
            transitions += 1
    report['drawing_transition_cases'] = transitions

    # The existing guidance tests exercise missiles aimed at ships, station
    # immunity, mission destruction, ECM and player homing using the real code.
    report['missile_guidance_cases'] = cr.check_p11_missile_guidance(ctx)
    for value in (0, 31, 32, 33, 127, 128):
        for sign in (0, 0x8000):
            m.reset()
            m.call('L_F9AA', hl=value | sign)
            assert bool(m.reg('f') & 0x40) == (value < 32)
    report['passed'] = True
    report_path.write_text(json.dumps(report, indent=2)+'\n')
    print(json.dumps(report, indent=2))


if __name__ == '__main__':
    main()
