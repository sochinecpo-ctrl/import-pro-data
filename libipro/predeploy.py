"""Exercise both Pages consumers before upload, with only the deploy checkout."""
from pathlib import Path
import os
import shutil
import subprocess
import sys
from tempfile import TemporaryDirectory

from .core import Refuse, require

FAIL = 'Не пройдена проверка публикации в окружении GitHub Pages'

# The worker can see the published files and libipro. No site packages, source
# responses, repository data directory, browser, tokens, or user configuration.
WORKER = """
import os, sys
sys.path.insert(0, os.getcwd())
from libipro.predeploy import replay
replay(sys.argv[1], sys.argv[2])
"""


def replay(folder, pin):
    from . import hosted, edition_guard
    site = Path(folder)
    require(not Path('data').exists() and not Path('state').exists(), FAIL)
    def get(name):
        require(name == hosted.CHECK or hosted.PUBLIC.fullmatch(name), FAIL)
        return (site / name).read_bytes()

    def local(name, limit, tag):
        data = get(name)
        require(0 < len(data) <= limit, FAIL)
        return data

    files = hosted.web_read(pin, local, '101-0')
    event = hosted.decode(get(hosted.source_status.FILE))['publication']
    result = edition_guard.inspect(get, pin, event['run'], event['attempt'],
                                   event['event'], event['operation'])
    # Check consistency only. The age alert must still run on the public URL
    # even when the latest truthful report describes an unsuccessful update.
    require(result['edition']['date'] == files['active']['date'], FAIL)
    print(files['site'])


def check(root, pin, timeout=120):
    src = root / 'libipro'
    site = (root / 'site').resolve()
    require(src.is_dir() and not src.is_symlink() and
            not any(p.is_symlink() for p in src.rglob('*')), FAIL)
    try:
        with TemporaryDirectory() as tmp:
            shutil.copytree(src, Path(tmp) / 'libipro',
                            ignore=shutil.ignore_patterns('__pycache__', '*.pyc'))
            env = {k: os.environ[k] for k in ('PATH', 'SystemRoot') if k in os.environ}
            child = subprocess.run(
                [sys.executable, '-I', '-S', '-B', '-c', WORKER, str(site), pin],
                cwd=tmp, env=env, stdin=subprocess.DEVNULL, capture_output=True,
                timeout=timeout)
    except (OSError, subprocess.TimeoutExpired):
        raise Refuse(FAIL) from None
    require(child.returncode == 0 and child.stdout.strip() == pin.encode('ascii'), FAIL)
