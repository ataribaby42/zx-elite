"""Assemble a reference or modified image; always validate the TAP container."""
import argparse
import json
import os
from pathlib import Path
import re
import shutil
import subprocess
import sys
from tape import ROOT, RELEASE_TAP, DEFAULT_TAPFILE, release_tap, frame, header, parse, reference, validate_pairs, describe, sha

BUILD = ROOT / 'build'
OUTPUT = RELEASE_TAP

def symbol_map(path):
    return {m[1]:int(m[2],16) for m in re.finditer(r'^(\w+)\s*=\s*\$([0-9A-Fa-f]+)',path.read_text(),re.M)}

def check_source_includes(source, active=None):
    """Apply the no-binary-inclusion rule to the complete ASM include tree."""
    source=source.resolve()
    active=set() if active is None else active
    if not source.is_relative_to(ROOT/'src') or source in active:
        raise ValueError('Unsafe or cyclic source include: '+str(source))
    active.add(source)
    text=source.read_text()
    if re.search(r'^\s*(?:INCBIN|BINARY)\b',text,re.I|re.M):
        raise ValueError(f'{source.name}: external binary inclusion is not permitted in the reconstruction')
    for included in re.findall(r'^\s*INCLUDE\s+"([^"]+)"',text,re.I|re.M):
        check_source_includes(source.parent/included,active)
    active.remove(source)

def verify(output=OUTPUT, exact=True):
    # Keep build settings only for the same named, byte-identical artifact.
    # A report for a different/overwritten TAP must not lend it stale settings.
    report_path = BUILD/'verification.json'
    try:
        previous = json.loads(report_path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        previous = {}
    # A failed verification must not leave a previous PASS report behind.
    report_path.unlink(missing_ok=True)
    rebuilt = output.read_bytes()
    blocks = parse(rebuilt)
    validate_pairs(blocks)
    if len(blocks) != 6:
        raise ValueError('TAP block count changed')
    # Verification=no disables identity only. Metadata and fixed memory-map
    # limits are constraints even for deliberately modified game payloads.
    for index, (name,kind,size,p1,p2) in enumerate([
        ('ELITE',0,130,10,130), ('a',3,6912,0x8000,0x8000),
        ('elite',3,40801,0x6048,0x8000),
    ]):
        if blocks[2*index].payload != header(kind,name,size,p1,p2):
            raise ValueError(f'TAP header metadata changed for {name}')
        if len(blocks[2*index+1].payload) != size:
            raise ValueError(f'TAP payload size changed for {name}')
    original = reference()[0] if exact else None
    if exact and rebuilt != original:
        first = next((i for i,(a,b) in enumerate(zip(original,rebuilt)) if a!=b), min(len(original),len(rebuilt)))
        raise ValueError(f'Binary identity FAILED: first difference at TAP offset {first}; lengths {len(original)} / {len(rebuilt)}')
    digest = sha(rebuilt)
    report = previous.copy() if (isinstance(previous, dict) and
                                previous.get('tapfile') == output.name and
                                previous.get('sha256') == digest) else {}
    report.update(structural_validation=True,identity_check='passed' if exact else 'disabled',
                  binary_identical=True if exact else None,size=len(rebuilt),sha256=digest,
                  blocks=describe(blocks),tapfile=output.name)
    BUILD.mkdir(parents=True,exist_ok=True)
    report_path.write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    print(f'PASS: all {len(blocks)} TAP blocks, metadata, lengths and checksums; {len(rebuilt):,} bytes.')
    print('Binary identity: '+('PASS (exact original bytes).' if exact else 'DISABLED (modified builds allowed).'))
    print('SHA256: '+sha(rebuilt))
    return report

def assemble(ship='krait', exact=True, laser='original', font='128', scannerpixelfix='no', stationrandomlaunchfix='no', tapfile=DEFAULT_TAPFILE, stationslotfix='no', fuelfix='no', hyperspacedockingfix='no', aicouragefix='no', scannerblipfix='no', stardustfix='no', missiletargetfix='no', textfullstopfix='no', iffunit='no', randomizedspawn='no', rotationdriftfix='no', competitionremove='no', dockingrotation='no', trafficcontrol='no', compassflickerfix='no', realsizes='no'):
    requested_competitionremove = competitionremove
    requested_rotationdriftfix = rotationdriftfix
    if rotationdriftfix == 'yes' or dockingrotation == 'yes':
        if competitionremove != 'yes':
            parents = ' and '.join(name+'=yes' for name, value in
                                   (('rotationdriftfix', rotationdriftfix), ('dockingrotation', dockingrotation))
                                   if value == 'yes')
            print(f'Enabled competitionremove=yes (required by {parents}).')
        competitionremove = 'yes'
    output = release_tap(tapfile)
    BUILD.mkdir(parents=True,exist_ok=True)
    output.parent.mkdir(parents=True,exist_ok=True)
    # Delete only named generated success artifacts, never source/reference data.
    output.unlink(missing_ok=True)
    (BUILD/'verification.json').unlink(missing_ok=True)
    assembler = os.environ.get('Z80ASM') or shutil.which('z80asm.exe') or shutil.which('z88dk-z80asm') or shutil.which('z80asm')
    if not assembler:
        raise ValueError('z88dk z80asm.exe not found; add z88dk/bin to PATH or set Z80ASM to the executable path')
    version = subprocess.run([assembler],text=True,capture_output=True,check=True).stdout.strip()
    (BUILD/'assembler-version.txt').write_text(version+'\n',encoding='utf-8')
    print(version)
    for name in ['basic','screen','game']:
        source=ROOT/'src'/f'{name}.asm'
        check_source_includes(source)
        binary=BUILD/f'{name}.bin';binary.unlink(missing_ok=True)
        command=[assembler,'-b','-m',f'-DSHIP_ADDER={int(ship=="adder")}',
                 f'-DLASER_SINGLE={int(laser=="single")}',f'-DFONT_48={int(font=="48")}', f'-DFONT_128FIX={int(font=="128fix")}', f'-DFONT_128FIX_ECM_S={int(font=="128fix_ecm_s")}',
                 f'-DSCANNER_PIXEL_FIX={int(scannerpixelfix=="yes")}',
                 f'-DSTATION_RANDOM_LAUNCH_FIX={int(stationrandomlaunchfix=="yes")}',
                 f'-DSTATION_SLOT_FIX={int(stationslotfix=="yes")}',
                 f'-DFUEL_FIX={int(fuelfix=="yes")}',
                 f'-DHYPERSPACE_DOCKING_FIX={int(hyperspacedockingfix=="yes")}',
                 f'-DAI_COURAGE_FIX={int(aicouragefix=="yes")}',
                 f'-DSCANNER_BLIP_FIX={int(scannerblipfix=="yes")}',
                 f'-DCOMPASS_FLICKER_FIX={int(compassflickerfix=="yes")}',
                 f'-DSTARDUST_FIX={int(stardustfix=="yes")}',
                 f'-DMISSILE_TARGET_FIX={int(missiletargetfix=="yes")}',
                 f'-DTEXT_FULL_STOP_FIX={int(textfullstopfix=="yes")}',
                 f'-DIFF_UNIT={int(iffunit=="yes")}',
                 f'-DCOMPETITION_REMOVE={int(competitionremove=="yes")}',
                 f'-DROTATION_DRIFT_FIX={int(rotationdriftfix=="yes")}',
                 f'-DDOCKING_ROTATION={int(dockingrotation=="yes")}',
                 f'-DTRAFFIC_CONTROL={int(trafficcontrol=="yes")}',
                 f'-DREAL_SIZES={int(realsizes=="yes")}',
                 f'-DRANDOMIZED_SPAWN={int(randomizedspawn=="yes")}',
                 '-I=src','-I=src/data','-O=build',f'-o={name}.bin',f'src/{name}.asm']
        run=subprocess.run(command,cwd=ROOT,text=True,capture_output=True)
        (BUILD/f'{name}-assemble.log').write_text(run.stdout+run.stderr,encoding='utf-8')
        if run.returncode:
            raise ValueError(f'Assembly failed ({name}):\n{run.stdout}{run.stderr}')
        if not binary.is_file():
            raise ValueError(f'Assembler did not create {binary}')
        print(f'Assembled {source.relative_to(ROOT)}: {binary.stat().st_size:,} bytes')
    symbols=symbol_map(BUILD/'game.map')
    if (symbols['GameImage'],symbols['Entry'],symbols['GameImageEnd']) != (0x6048,0x7000,0xFFA9):
        raise ValueError('Linked game origin, entry or end address changed')
    if symbols['FontRuntimeEnd'] != symbols['GameImage']:
        raise ValueError('Relocated font must end immediately before the game image')
    game=(BUILD/'game.bin').read_bytes()
    station_pointer=symbols['StationBlueprintPointer']-symbols['GameImage']
    if game[station_pointer:station_pointer+2] != symbols['ShipCoriolisStationBlueprint'].to_bytes(2,'little'):
        raise ValueError('Initial station blueprint pointer does not match the assembled Coriolis')
    if len(game) != symbols['GameImageEnd']-symbols['GameImage']:
        raise ValueError('Linked game length does not match the symbol map')
    basic=(BUILD/'basic.bin').read_bytes(); screen=(BUILD/'screen.bin').read_bytes()
    if (len(basic),len(screen),len(game)) != (130,6912,40801):
        raise ValueError('One of the source payload sizes changed')
    # Original container metadata. Payload lengths are always derived from the
    # assembled images. +zx/appmake would create a different BASIC loader.
    pieces=[]
    for name,kind,payload,p1,p2 in [
        ('ELITE',0,basic,10,len(basic)),
        ('a',3,screen,0x8000,0x8000),
        ('elite',3,game,symbols['GameImage'],0x8000),
    ]:
        pieces.extend([frame(0,header(kind,name,len(payload),p1,p2)),frame(255,payload)])
    candidate=BUILD/'elite-128k.candidate.tap'
    candidate.write_bytes(b''.join(pieces))
    try:
        report=verify(candidate, exact)
        report['ship']=ship
        report['laser']=laser
        report['font']=font
        report['scannerpixelfix']=scannerpixelfix
        report['stationrandomlaunchfix']=stationrandomlaunchfix
        report['stationslotfix']=stationslotfix
        report['fuelfix']=fuelfix
        report['hyperspacedockingfix']=hyperspacedockingfix
        report['aicouragefix']=aicouragefix
        report['scannerblipfix']=scannerblipfix
        report['compassflickerfix']=compassflickerfix
        report['stardustfix']=stardustfix
        report['missiletargetfix']=missiletargetfix
        report['textfullstopfix']=textfullstopfix
        report['iffunit']=iffunit
        report['randomizedspawn']=randomizedspawn
        report['rotationdriftfix']=rotationdriftfix
        report['rotationdriftfix_requested']=requested_rotationdriftfix
        report['dockingrotation']=dockingrotation
        report['trafficcontrol']=trafficcontrol
        report['realsizes']=realsizes
        report['competitionremove']=competitionremove
        report['competitionremove_requested']=requested_competitionremove
        report['tapfile']=tapfile
        candidate.replace(output)
        (BUILD/'verification.json').write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
    finally:
        candidate.unlink(missing_ok=True)
    print('Ready: '+str(output))

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--tapfile', default=DEFAULT_TAPFILE, help='output filename in release/ (default: %(default)s)')
    p.add_argument('--verify-only',action='store_true')
    p.add_argument('--ship',choices=['krait','adder'],default='krait',help='blueprint in slot 17 (default: krait)')
    p.add_argument('--laser',choices=['original','single'],default='original',help='original beams or one centred beam with endpoint wiggle (default: original)')
    p.add_argument('--font',choices=['128','48','128fix','128fix_ecm_s'],default='128',help='original font, prettier font from the 48K version (48), or fix the corrupted Status Indicator in the Elite 128K instrument panel (128fix); 128fix_ecm_s also uses the smaller ECM and S indicators from the 48K version (default: 128)')
    p.add_argument('--scannerpixelfix',choices=['no','yes'],default='no',help='preserve the scanner pixel overlapped by the ECM indicator (default: no)')
    p.add_argument('--stationrandomlaunchfix',choices=['no','yes'],default='no',help='allow Cobra/Python station traders and spawn station-launched ships ahead of the docking port; other launches unchanged (default: no)')
    p.add_argument('--stationslotfix',choices=['no','yes'],default='no',help='point the station docking slot at the planet when the station is switched on (default: no)')
    p.add_argument('--fuelfix',choices=['no','yes'],default='no',help='recompute the fuel price and the FU gauge from the current fuel, also after a tape load (default: no)')
    p.add_argument('--hyperspacedockingfix',choices=['no','yes'],default='no',help='a refused H or G press no longer prevents docking; only an accepted jump does (default: no)')
    p.add_argument('--aicouragefix',choices=['no','yes'],default='no',help='a fleeing AI ship keeps its lowest courage instead of wrapping back to high courage when hit (default: no)')
    p.add_argument('--scannerblipfix',choices=['no','yes'],default='no',help='draw scanner contacts at dx = 4 on their row and stop upward sticks at the scanner in every column (default: no)')
    p.add_argument('--compassflickerfix',choices=['no','yes'],default='no',help='preserve the live compass dot when restoring the scanner background (default: no)')
    p.add_argument('--stardustfix',choices=['no','yes'],default='no',help='never draw stardust on the view frame or outside it, including a particle at Y = -0 on the bottom frame line (default: no)')
    p.add_argument('--missiletargetfix',choices=['no','yes'],default='no',help='a missile whose target is removed explodes, and removing a missile no longer explodes unrelated objects (default: no)')
    p.add_argument('--textfullstopfix',choices=['no','yes'],default='no',help='a full stop arriving as the 31st character of a justified line wraps with its word instead of being lost (default: no)')
    p.add_argument('--iffunit',choices=['no','yes'],default='no',help='replace the energy bomb (item 9, W key) with an I.F.F. unit that makes threats blink on the scanner (default: no)')
    p.add_argument('--randomizedspawn',choices=['no','yes'],default='no',help='a single ship of a random encounter appears ahead or in a corner at random, not by its hostility (default: no)')
    p.add_argument('--competitionremove',choices=['no','yes'],default='no',help='remove the post-save competition security number; forced to yes by rotationdriftfix=yes or dockingrotation=yes (default: no)')
    p.add_argument('--rotationdriftfix',choices=['no','yes'],default='no',help='prevent position drift under reversed roll/pitch; automatically enable competitionremove=yes (default: no)')
    p.add_argument('--dockingrotation',choices=['no','yes'],default='no',help='require roll alignment with the docking slot; automatically enable competitionremove, leaving rotationdriftfix independent (default: no)')
    p.add_argument('--trafficcontrol',choices=['no','yes'],default='no',help='suppress station traders inside a 1024-unit Chebyshev box while S is lit; police unchanged (default: no)')
    p.add_argument('--realsizes',choices=['no','yes'],default='no',help='scale missiles to 30%% and canisters to 50%%, including drawing distances; preserve missile fuzes and halve canister scoop range (default: no)')
    p.add_argument('--verify',choices=['yes','no'],default='yes',help='exact original-byte comparison (default: yes); structural checks always run')
    # Also accept make.bat ship=adder laser=single verify=no.
    arguments=[]
    for value in sys.argv[1:]:
        if value.startswith(('ship=','laser=','font=','scannerpixelfix=','stationrandomlaunchfix=','stationslotfix=','fuelfix=','hyperspacedockingfix=','aicouragefix=','scannerblipfix=','compassflickerfix=','stardustfix=','missiletargetfix=','textfullstopfix=','iffunit=','randomizedspawn=','rotationdriftfix=','competitionremove=','dockingrotation=','trafficcontrol=','realsizes=','verify=','tapfile=')):
            key,setting=value.split('=',1)
            arguments += ['--'+key,setting]
        else:
            arguments.append(value)
    args=p.parse_args(arguments)
    try:
        if args.verify_only: verify(output=release_tap(args.tapfile),exact=args.verify=='yes')
        else: assemble(args.ship,args.verify=='yes',args.laser,args.font,args.scannerpixelfix,args.stationrandomlaunchfix,args.tapfile,args.stationslotfix,args.fuelfix,args.hyperspacedockingfix,args.aicouragefix,args.scannerblipfix,args.stardustfix,args.missiletargetfix,args.textfullstopfix,args.iffunit,args.randomizedspawn,args.rotationdriftfix,args.competitionremove,args.dockingrotation,args.trafficcontrol,args.compassflickerfix,args.realsizes)
    except (OSError,ValueError,KeyError,subprocess.SubprocessError) as ex:
        (BUILD/'verification.json').unlink(missing_ok=True)
        print('ERROR: '+str(ex),file=sys.stderr);return 1
    return 0

if __name__=='__main__': raise SystemExit(main())
