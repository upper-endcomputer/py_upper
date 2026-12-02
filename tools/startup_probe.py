#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :startup_probe.py
@时间    :2026/11/29 16:14:55
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :无 root 启动基线：区分原生产物总时长与当前源码分阶段 readiness，不冒充物理首帧。
'''

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
import statistics
import subprocess
import sys
import time


def child(source, bundle, started):
    """在产物解释器中测当前源码对象图，记录阶段增量及相对父进程起点。"""
    stamps = {'interpreter_ready': time.perf_counter()}
    sys.path.insert(0, str(bundle / 'site-packages'))
    sys.path.insert(0, str(source))
    from utils.qt_compat import QtCore
    assert QtCore.QObject
    stamps['site_packages_imported'] = time.perf_counter()
    from utils.qt_compat import QtWidgets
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


def bundle_layout(bundle, executable=None):
    """从产物元数据解析平台和 Python 路径，不依赖产品名或固定版本。"""
    bundle = bundle.resolve()
    home = bundle / 'Contents/Resources' if bundle.suffix == '.app' else bundle
    info = json.loads((home / 'build-info.json').read_text(encoding='utf-8'))
    target = info['target']
    version = '.'.join(info['target_python'].split('.')[:2])
    if target.startswith('macos-'):
        launcher = bundle / 'Contents/MacOS' / bundle.stem
    else:
        launcher = bundle / (bundle.name + ('.exe' if target.startswith('windows-') else ''))
    launcher = executable.resolve() if executable else launcher
    python = home / 'runtime' / ('python.exe' if target.startswith('windows-') else 'bin/python' + version)
    for path in (launcher, python):
        if not path.is_file():
            raise FileNotFoundError(path)
    return home, launcher, python, info


def main():
    """多进程重复测量，保存命令、环境、退出码、散布与文件来源摘要。"""
    parser = argparse.ArgumentParser(description="无 root 启动基线：区分原生产物总时长与当前源码分阶段 readiness，不冒充物理首帧。")
    parser.add_argument('--child', type=float)
    parser.add_argument('--bundle', type=Path)
    parser.add_argument('--app', type=Path)
    parser.add_argument('--executable', type=Path)
    parser.add_argument('--output', type=Path)
    parser.add_argument('--library-dir', type=Path)
    parser.add_argument('--runs', type=int, default=6)
    args = parser.parse_args()
    root = Path(__file__).resolve().parents[1]
    if args.child is not None:
        child(args.app / 'src', args.bundle, args.child)
        return
    sys.path.insert(0, str(root / 'tools'))
    from builder.config import BuildContext, use_context, DIST, app_name, host_target
    context = BuildContext.create(args.app)
    app = context.app
    with use_context(context):
        bundle = args.bundle or DIST / (app_name() + ('.app' if host_target().os == 'macos' else ''))
    home, launcher, python, build_info = bundle_layout(bundle, args.executable)
    if build_info['target'] != host_target().key:
        parser.error('startup measurement requires a native host target')
    if args.output is None or args.runs < 2:
        parser.error('require --output and --runs >= 2')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    overrides = {'QT_QPA_PLATFORM': 'offscreen',
                 'BUILDER_HEADLESS': '1', 'BUILDER_NO_DIALOG': '1', 'PYTHONDONTWRITEBYTECODE': '1',
                 'BUILDER_EGG_CACHE': str(out / 'eggs'), 'XDG_CACHE_HOME': str(out / 'cache'),
                 'TMPDIR': str(out / 'tmp')}
    (out / 'tmp').mkdir(exist_ok=True)
    if args.library_dir:
        variable = {'windows': 'PATH', 'macos': 'DYLD_LIBRARY_PATH', 'linux': 'LD_LIBRARY_PATH'}[host_target().os]
        overrides[variable] = str(args.library_dir.resolve()) + (os.pathsep + os.environ[variable] if os.environ.get(variable) else '')
    env = dict(os.environ, **overrides)
    # 源码测量不能继承 launcher 导出的路径，否则会读取其他应用的资源。
    for variable in ('BUILDER_HOME', 'BUILDER_APP_NAME'):
        env.pop(variable, None)
    records = []
    for mode in ('packaged_total', 'source_phases'):
        for index in range(args.runs):
            start = time.perf_counter()
            cmd = [str(launcher)] if mode == 'packaged_total' else [str(python), '-I', str(Path(__file__).resolve()), '--child', str(start), '--app', str(app), '--bundle', str(home)]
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
    paths = [launcher, python, home / 'bundle/builder.dat', home / 'build-info.json']
    if args.library_dir:
        paths.extend(p for p in args.library_dir.resolve().iterdir() if p.is_file())
    from builder.fs import sha256
    hashes = {str(p): sha256(p) for p in paths if p.is_file()}
    data = {'records': records, 'statistics_seconds': stats, 'environment': overrides, 'sha256': hashes,
            'source_head': subprocess.check_output(['git', 'rev-parse', 'HEAD'], cwd=root, text=True).strip(),
            'build_info': build_info,
            'limits': 'Source phases use current app with packaged Python/Qt, not C++/egg phases. First run is not OS cold cache. Readiness is not physical first frame. build_info dirty means HEAD identity is unproven.'}
    (out / 'startup.json').write_text(json.dumps(data, indent=2))
    print(json.dumps(stats, indent=2))


if __name__ == '__main__':
    main()
