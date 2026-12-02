#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :ci_release.py
@时间    :2026/11/29 08:01:29
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :核验真实 Linux 发行包；摘要和解包启动证据同时输出到 CI 日志与 annotation。
'''

from __future__ import annotations

from builder.diagnostics import redact

import hashlib
import json
import os
from pathlib import Path
import subprocess
import sys
import tarfile
import tempfile

from builder.config import build_dir, app_name


def main():
    """对 TGZ、DEB 分别解包运行，成功后发布文件摘要和原始 GUI 冒烟输出。"""
    target = sys.argv[1]
    root = Path(__file__).resolve().parents[1]
    release = root / "dist" / "releases" / target
    temporary = build_dir() / "release-smoke"
    temporary.mkdir(parents=True, exist_ok=True)
    for kind, pattern in (("tgz", "*.tar.gz"), ("deb", "*.deb")):
        files = list(release.glob(pattern))
        assert len(files) == 1, (kind, files)
        artifact = files[0]
        with tempfile.TemporaryDirectory(prefix="release-smoke-", dir=temporary) as folder:
            destination = Path(folder)
            if kind == "tgz":
                with tarfile.open(artifact) as archive:
                    archive.extractall(destination, filter="data")
            else:
                subprocess.run(["dpkg-deb", "-x", str(artifact), str(destination)], check=True)
            launchers = list(destination.glob("**/opt/*/" + app_name()))
            assert len(launchers) == 1, launchers
            env = dict(os.environ, BUILDER_HEADLESS="1", BUILDER_NO_DIALOG="1", QT_QPA_PLATFORM="offscreen")
            env.pop("PYTHONPATH", None)
            result = subprocess.run([str(launchers[0])], cwd=destination, env=env,
                                    stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
            print(redact(result.stdout), flush=True)
            assert result.returncode == 0, result.stdout
            assert "GUI OK offscreen" in result.stdout, result.stdout
        with artifact.open("rb") as stream:
            digest = hashlib.file_digest(stream, "sha256").hexdigest()
        evidence = dict(target=target, format=kind, file=artifact.name,
                        bytes=artifact.stat().st_size, sha256=digest,
                        smoke=result.stdout.strip(), exit_code=result.returncode)
        payload = json.dumps(evidence, ensure_ascii=False)
        print(payload, flush=True)
        escaped = payload.replace("%", "%25").replace("\r", "%0D").replace("\n", "%0A")
        print("::notice title=release-evidence::" + escaped, flush=True)
        if os.environ.get("GITHUB_OUTPUT"):
            with open(os.environ["GITHUB_OUTPUT"], "a", encoding="utf-8") as output:
                output.write(f"{kind}={artifact}\n")
    return 0


if __name__ == "__main__":
    from builder.config import BuildContext, use_context
    with use_context(BuildContext.create()):
        raise SystemExit(main())
