---
name: py-upper
description: Work on the py_upper cross-platform Python runtime/packaging repository. Use when building, verifying, testing, releasing, debugging packaging/runtime/Qt/native-dependency/Cython/launcher issues, or changing tools/build.py and tools/builder/. Routes to the canonical guide and enforces repo invariants.
---

# py_upper

## When to use

Use this skill for any task inside the `py_upper` repository that touches:

- `tools/build.py` or `tools/builder/`
- runtime / SDK / wheel resolution
- Cython compilation, egg packaging, launcher behavior
- Qt trimming, native dependency closure, static verification
- cross-platform builds, release/signing/notarization
- packaging failures, import smoke failures, launcher smoke failures

Do not use it for unrelated Python application code outside this repo.

## First step

Read `AGENTS.md` at the repo root, then the relevant section of
`docs/DEVELOPMENT_GUIDE.md`. `README.md` is the user-facing overview;
`docs/DEVELOPMENT_GUIDE.md` is the operational source of truth.

## Workflow

1. Inspect the current state:
   ```bash
   python tools/build.py --doctor
   git status --short
   ```
2. Reproduce the failure before changing code:
   ```bash
   python tools/build.py --verify
   python -m pytest tests -q
   ```
   For build exceptions, rerun with `BUILDER_TRACEBACK=1`.
3. Make the smallest change that fixes the root cause. Do not add silent
   fallbacks, duplicate validation, or a second source of truth for app name,
   version, target contract, or dependency resolution.
4. Validate in this order:
   ```bash
   python -m pytest tests -q
   python tools/build.py --verify
   python tools/build.py
   ```
   Use `--run` only for the host target.
5. 只更新当前框架契约与可复用操作文档；历史变更和验证证据由 Git 提交与 CI 承载，
   不新增 CHANGELOG、HISTORY、一次性审计报告或本机测量记录。
6. 分支、提交、推送和发布遵循 [Git 使用规范 V1.0](../../../docs/GIT_GUIDELINES.md)。
   使用仓库根目录的 `.gitmessage` 组织中文说明，非交互提交也按同一格式编写。

## Repo invariants

- `app/src/` is the application source; no extra package nesting.
- Application modules are Cythonized; `__init__.py` stays a package marker;
  third-party dependencies are not Cythonized.
- Qt imports go through `app/src/utils/qt_compat.py`; do not call `.exec()` or
  `.exec_()` directly from `app/src`.
- App name: `[tool.builder.app].name` in `app/pyproject.toml`; it is compiled
  into the launcher, so rebuild after changing it. Keep
  `app/pyproject.toml.example` in sync so new clones get the same name.
- Version: `[project].version`; tests read it from config. Keep the template in
  sync as well.
- `dist/` receives verified candidates; same-filesystem publication uses rename,
  while cross-filesystem copying is not crash-atomic. `--clean` removes only
  the build root and preserves dist.
- `.dylib/.so/.dll/.pyd` under `app/src/` are real inputs for the native
  dependency closure.
- `.vscode/settings.json` watcher/search excludes are required for stable
  builds and are covered by tests.
- Windows, macOS, and Linux use different target contracts; do not assume the
  host is the target.

## Common commands

```bash
cp app/pyproject.toml.example app/pyproject.toml   # first clone only
python tools/build.py --doctor
python tools/build.py --verify
python tools/build.py
python tools/build.py --run
python tools/build.py --clean
python tools/build.py --locked
python -m pytest tests -q
BUILDER_E2E=1 python -m pytest tests -q
BUILDER_TRACEBACK=1 python tools/build.py
```

## Troubleshooting

Use `docs/DEVELOPMENT_GUIDE.md` 的排错章节 first. Do not guess at a fix when the guide
already lists the symptom, root cause, and required version. For native
dependency and Qt trimming issues, inspect the manifest/closure output before
changing config.

## Reporting

Report what changed, which files, which validation ran, and what remains
unverified. Separate source edits, generated output, build success, and runtime
behavior; do not claim a packaged app works from a successful build alone.
