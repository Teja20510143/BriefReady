"""Build the judge kit from versioned files, without including secrets or test data."""
import json
from pathlib import Path
from zipfile import ZIP_DEFLATED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[1]
EXT = ROOT / 'extension'
OUT = ROOT / 'downloads' / 'BriefReady-Judges.zip'
# Allow only shipped assets. Do not recursively include local files from the project.
FILES = ['manifest.json', 'README.md', 'popup.html', 'popup.css', 'popup.js',
         'config.js', 'capture.js', 'pdf-fallback.js', 'worker.js',
         'workspace.css', 'workspace.js', 'recovery.js', 'briefready.png']


def build():
    manifest = json.loads((EXT / 'manifest.json').read_text(encoding='utf8'))
    files = FILES + list(manifest['icons'].values())
    if any(Path(f).is_absolute() or '..' in Path(f).parts for f in files):
        raise ValueError('Invalid asset path')
    if manifest['manifest_version'] != 3 or manifest['action']['default_popup'] not in files:
        raise ValueError('Check the Manifest V3 popup')
    guide = (ROOT / 'START-HERE.html').read_text(encoding='utf8')
    # Keep one extension folder next to the guide. Embed the same offline review
    # engine that the site uses, without copying the backend or the site itself.
    script = (ROOT / 'frontend/static/review.js').read_text(encoding='utf8')
    tag = '<script src="frontend/static/review.js"></script>'
    if guide.count(tag) != 1 or '</script' in script.lower():
        raise ValueError('Check the local review script in the installation guide')
    guide = guide.replace(tag, '<script>\n' + script + '\n</script>')
    package = {'START-HERE.html': guide.encode('utf8')}
    for name in files:
        source = EXT / name
        if source.resolve() != source or not source.is_file():
            raise ValueError('Missing or linked extension asset ' + name)
        package['extension/' + name] = source.read_bytes()
    OUT.parent.mkdir(exist_ok=True)
    with ZipFile(OUT, 'w') as archive:
        for name, payload in sorted(package.items()):
            info = ZipInfo('BriefReady-Judges/' + name)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            archive.writestr(info, payload, compress_type=ZIP_DEFLATED, compresslevel=9)
    with ZipFile(OUT) as archive:
        if archive.testzip():
            raise ValueError('Archive verification failed')
    print(f"BriefReady {manifest['version']} • {OUT.name} • {len(package)} files")


if __name__ == '__main__':
    build()
