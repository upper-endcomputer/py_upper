"""无 root 启动基线：区分原生产物总时长与当前源码分阶段 readiness，不冒充物理首帧。"""
from __future__ import annotations

import argparse
import hashlib
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time


def child(root, started):
    """在产物解释器中测当前源码对象图，记录阶段增量及相对父进程起点。"""
    stamps = {'interpreter_ready': time.perf_counter()}
    sys.path.insert(0, str(root / 'dist/Upper/site-packages'))
    sys.path.insert(0, str(root / 'app/src'))
    import PySide6
    import shiboken6
    assert PySide6.__version__ and shiboken6.__version__
    stamps['site_packages_imported'] = time.perf_counter()
    from PySide6 import QtWidgets
    assert QtWidgets.QApplication
    stamps['qt_imported'] = time.perf_counter()
    from application import PyUpperApplication
    app = PyUpperApplication([])
    try:
        app.prepare()
        app.qt_app.processEvents()
        assert app.mvvm_app.get_view('main')._window.isVisible()
        stamps['readiness'] = time.perf_counter()
    finally:
        app.quit()
    stamps['cleanup'] = time.perf_counter()
    previous = started
    phases = {}
    for name, stamp in stamps.items():
        phases[name] = stamp - previous
        previous = stamp
    print(json.dumps({'phase_seconds': phases, 'last_stamp': previous, 'platform': app.qt_app.platformName()}))


def main():
    """多进程重复测量，保存命令、环境、退出码、散布与文件来源摘要。"""
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--child', type=float)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--library-dir', type=Path)
    parser.add_argument('--runs', type=int, default=6)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[2]
    if args.child is not None:
        child(root, args.child)
        return
    if args.output is None or args.library_dir is None or args.runs < 2:
        parser.error('require --output, --library-dir and --runs >= 2')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    overrides = {'LD_LIBRARY_PATH': str(args.library_dir.resolve()), 'QT_QPA_PLATFORM': 'offscreen',
                 'BUILDER_HEADLESS': '1', 'BUILDER_NO_DIALOG': '1', 'PYTHONDONTWRITEBYTECODE': '1',
                 'BUILDER_EGG_CACHE': str(out / 'eggs'), 'XDG_CACHE_HOME': str(out / 'cache'),
                 'TMPDIR': str(out / 'tmp')}
    (out / 'tmp').mkdir(exist_ok=True)
    env = dict(os.environ, **overrides)
    records = []
    for mode in ('packaged_total', 'source_phases'):
        for index in range(args.runs):
            start = time.perf_counter()
            cmd = [str(root / 'dist/Upper/Upper')] if mode == 'packaged_total' else [str(root / 'dist/Upper/runtime/bin/python3.13'), '-I', str(Path(__file__).resolve()), '--child', str(start)]
            result = subprocess.run(cmd, env=env, cwd=root, capture_output=True, text=True, timeout=30)
            end = time.perf_counter()
            row = dict(mode=mode, index=index, command=cmd, rc=result.returncode, seconds=end-start,
                       stdout=result.stdout, stderr=result.stderr)
            if result.returncode == 0 and mode == 'source_phases':
                row.update(json.loads(result.stdout.splitlines()[-1]))
                row['phase_seconds']['process_exit'] = end - row.pop('last_stamp')
            records.append(row)
            if result.returncode or (mode == 'packaged_total' and 'GUI OK offscreen' not in result.stdout):
                (out / 'failure.json').write_text(json.dumps(records, indent=2))
                raise SystemExit('readiness failed; see failure.json')
    stats = {}
    for mode in ('packaged_total', 'source_phases'):
        rows = [v for v in records if v['mode'] == mode]
        values = {'total': [v['seconds'] for v in rows]}
        if mode == 'source_phases':
            values.update({k: [v['phase_seconds'][k] for v in rows] for k in rows[0]['phase_seconds']})
        stats[mode] = {k: {'first': v[0], 'repeat_median': statistics.median(v[1:]),
                          'repeat_min': min(v[1:]), 'repeat_max': max(v[1:]), 'repeat_pstdev': statistics.pstdev(v[1:])} for k, v in values.items()}
    paths = [root / p for p in ['dist/Upper/Upper', 'dist/Upper/bundle/builder.dat', 'dist/Upper/runtime/bin/python3.13', 'dist/Upper/runtime/lib/libpython3.13.so.1.0', 'dist/Upper/site-packages/PySide6/QtWidgets.abi3.so', 'dist/Upper/site-packages/PySide6/Qt/lib/libQt6Gui.so.6', 'dist/Upper/build-info.json']]
    paths.extend(args.library_dir.resolve().glob('*.so*'))
    hashes = {str(p): hashlib.sha256(p.read_bytes()).hexdigest() for p in paths if p.is_file()}
    data = {'records': records, 'statistics_seconds': stats, 'environment': overrides, 'sha256': hashes,
            'source_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
            'build_info': json.loads((root / 'dist/Upper/build-info.json').read_text()),
            'limits': 'Source phases use current app with packaged Python/Qt, not C++/egg phases. First run is not OS cold cache. Readiness is not physical first frame. build_info dirty means HEAD identity is unproven.'}
    (out / 'startup.json').write_text(json.dumps(data, indent=2))
    print(json.dumps(stats, indent=2))


if __name__ == '__main__':
    main()
