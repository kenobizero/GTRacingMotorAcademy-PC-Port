"""Build the add-ons for the Android port, from game editions you own, straight into the phone's folder.

Runs on the phone (Termux: pkg install python git; termux-setup-storage) or on a PC.  Only Python 3 is needed.

    python -I android/addons.py [--from <folder with the sources>] [--game <GTRacingFreemiumHD.app>]
                                [--out <add-on folder>]

On the phone the defaults are the port's folder, /storage/emulated/0/GTRacing: the game is read from
GTRacing/GTRacingFreemiumHD.app, the sources are looked for in GTRacing/ and the add-ons are written to
GTRacing/add-on/.  On a PC the defaults are the repository's folder and build/android/add-on (copy that folder to
the phone, as GTRacing/add-on).

The sources (each optional: what is there is built), as the files of the editions you own:

    main.100.com.gameloft.android.ANMP.GloftGTHY.obb   GT Racing: Hyundai Edition (Android)   -> hyundai
    com.gameloft.android.ANMP.GloftGTFM/               GT Racing Free+ 1.4.3 (Android) data   -> dodge, ferrari
    GTRacingiPad.app/                                  the paid iPad edition      -> premium-licences, premium-audio

The builders are the PC's (tools/*_addon.py).  Each add-on is built in a temporary folder and moved into place
only when it is whole, so a source that is incomplete leaves no half add-on for the game to read.  Gameloft's
files: never put them in the repository or in an APK you share."""
import os
import shutil
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, os.path.join(ROOT, 'tools'))
import android_free_addon as AF  # noqa: E402
import hyundai_addon as HY       # noqa: E402
import premium_addon as PR       # noqa: E402

PHONE = '/storage/emulated/0/GTRacing'
GAME = 'GTRacingFreemiumHD.app'
OBB = os.path.basename(HY.OBB)
FREE_DATA = os.path.basename(AF.SRC)


def arg(name, default):
    if name not in sys.argv:
        return default
    i = sys.argv.index(name) + 1
    if i >= len(sys.argv):
        sys.exit('%s needs a path' % name)
    return os.path.abspath(sys.argv[i])


def first(base, *candidates, test):
    for c in candidates:
        p = os.path.join(base, c)
        if test(p):
            return p
    return None


def build(label, out, make):
    """make(staging folder) writes add-on folders into it; they are moved to out only if it succeeds"""
    os.makedirs(out, exist_ok=True)
    stage = tempfile.mkdtemp(prefix='.addon-build-', dir=os.path.dirname(out))
    try:
        if make(stage):
            raise ValueError('the builder reported an error')
        for name in sorted(os.listdir(stage)):
            dst = os.path.join(out, name)
            if os.path.isdir(dst):
                shutil.rmtree(dst)
            shutil.move(os.path.join(stage, name), dst)
            print('ready: %s' % dst)
        return True
    except Exception as e:                       # a source that is incomplete or another version
        print('%s: NOT built: %s: %s' % (label, type(e).__name__, e))
        return False
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def main():
    if '-h' in sys.argv or '--help' in sys.argv:
        print(__doc__)
        return 0
    phone = os.path.isdir(PHONE)
    base = arg('--from', PHONE if phone else ROOT)
    game = arg('--game', os.path.join(PHONE if phone else ROOT, GAME))
    out = os.path.normpath(arg('--out', os.path.join(PHONE, 'add-on') if phone
                               else os.path.join(ROOT, 'build', 'android', 'add-on')))

    obb = first(base, OBB, os.path.join('com.gameloft.android.ANMP.GloftGTHY', OBB), test=os.path.isfile)
    free = first(base, FREE_DATA, os.path.join('GTRacingFreeAndroid1.4.3', FREE_DATA), test=os.path.isdir)
    prem = first(base, 'GTRacingiPad.app', test=os.path.isdir)
    if not (obb or free or prem):
        print('no add-on source in %s; looked for:\n  %s\n  %s%s\n  GTRacingiPad.app%s'
              % (base, OBB, FREE_DATA, os.sep, os.sep))
        return 1
    if (free or prem) and not os.path.isdir(game):
        print('the game is not at %s (give --game)' % game)
        return 1

    results = []
    if obb:
        results.append(build('hyundai', out, lambda s: _run(HY.main, obb, os.path.join(s, 'hyundai'))))
    if free:
        AF.IPAD = game
        results.append(build('dodge, ferrari', out, lambda s: _run(AF.main, free, s)))
    if prem:
        results.append(build('premium-licences', out, lambda s: PR.licences(prem, game, s)))
        results.append(build('premium-audio', out, lambda s: PR.audio(prem, game, s)))
    ok = sum(results)
    print('%d of %d builds done; add-ons are in %s' % (ok, len(results), out))
    if not phone:
        print('copy that folder to the phone, as GTRacing/add-on')
    print('the game reads them at its next start (gtracing.log: [addon] lines)')
    return 0 if ok == len(results) else 1


def _run(tool_main, src, out):
    """a tool's own main(), with the source and the output as its arguments"""
    saved = sys.argv
    sys.argv = [saved[0], src, out]
    try:
        return tool_main()
    finally:
        sys.argv = saved


if __name__ == '__main__':
    sys.exit(main())
