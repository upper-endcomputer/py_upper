#!/usr/bin/env python
# -*- encoding: utf-8 -*-
'''
@文件    :net.py
@时间    :2026/09/30 20:37:41
@作者    :FCC
@版本    :1.0
@邮箱    :fanchcho@gmail.com
@说明    :下载公开构建输入并处理可重试错误。日志与公开请求不应携带账户凭据。
'''

from __future__ import annotations

from .diagnostics import redact

from .fs import unlink_missing

import json
import itertools
import math
import os
import time
import urllib.error
import urllib.request
from pathlib import Path
from typing import Any, BinaryIO

RETRYABLE_HTTP_STATUS = {408, 425, 429, 500, 502, 503, 504}
DEFAULT_TIMEOUT = None
DEFAULT_RETRIES = None


def _env_int(name: str, default: int | None, minimum: int = 0, maximum: int | None = None) -> int | None:
    """读取整数环境选项；非法值明确失败，不改变操作者声明的范围。"""
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        value = int(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be an integer") from exc
    if value < minimum or (maximum is not None and value > maximum):
        raise RuntimeError(f"{name} is outside the supported range")
    return value


def _env_float(name: str, default: float | None, minimum: float = 0.0, maximum: float | None = None) -> float | None:
    """读取有限数值环境选项；非法、无穷和越界输入明确失败。"""
    raw = os.environ.get(name)
    if raw is None:
        return default
    try:
        value = float(raw)
    except ValueError as exc:
        raise RuntimeError(f"{name} must be a number") from exc
    if not math.isfinite(value) or value < minimum or (maximum is not None and value > maximum):
        raise RuntimeError(f"{name} is outside the supported range")
    return value


def _retry_delay(error: urllib.error.HTTPError, attempt: int) -> float:
    """优先采用合法 Retry-After 秒数，否则指数退避；不截断服务端合法等待时间。"""
    retry_after = error.headers.get("Retry-After") if error.headers else None
    if retry_after:
        try:
            delay = float(retry_after)
            if math.isfinite(delay) and delay >= 0:
                return delay
        except (TypeError, ValueError):
            pass
    return 2.0**attempt


def open_url(request: urllib.request.Request) -> BinaryIO:
    """按操作者配置打开请求，默认不设超时和重试次数上限；调用者负责关闭返回响应。"""
    retries = _env_int("BUILDER_HTTP_RETRIES", DEFAULT_RETRIES)
    timeout = _env_float("BUILDER_HTTP_TIMEOUT", DEFAULT_TIMEOUT)
    last_error: Exception | None = None

    for attempt in itertools.count():
        try:
            return urllib.request.urlopen(request, timeout=timeout or None)
        except urllib.error.HTTPError as exc:
            last_error = exc
            if exc.code not in RETRYABLE_HTTP_STATUS or (retries is not None and attempt >= retries):
                raise
            delay = _retry_delay(exc, attempt)
            print(
                redact(f"Network request failed (HTTP {exc.code}) for {request.full_url}; "
                f"retrying in {delay:g}s ({attempt + 1}/{retries})")
            )
            time.sleep(delay)
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = exc
            if (retries is not None and attempt >= retries):
                raise
            delay = 2.0**attempt
            print(
                redact(f"Network request failed for {request.full_url}: {exc}; "
                f"retrying in {delay:g}s ({attempt + 1}/{retries})")
            )
            time.sleep(delay)

    assert last_error is not None
    raise last_error


def http_json(url: str, headers: dict[str, str] | None = None) -> Any:
    """发送公开 JSON 请求并解析响应；自定义 headers 覆盖默认值。"""
    request_headers = {
        "User-Agent": "builder",
        "Accept": "application/json",
    }
    if headers:
        request_headers.update(headers)
    request = urllib.request.Request(url, headers=request_headers)
    with open_url(request) as response:
        return json.load(response)


def http_text(url: str) -> str:
    """下载文本并按 UTF-8 解码；自动关闭响应。"""
    request = urllib.request.Request(url, headers={"User-Agent": "builder", "Accept": "text/plain"})
    with open_url(request) as response:
        return response.read().decode("utf-8")


def download(url: str, destination: Path, headers: dict[str, str] | None = None) -> None:
    """流式下载到同目录临时文件并原子替换；已有文件直接复用，摘要由调用方校验。"""
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists():
        return
    request_headers = {"User-Agent": "builder"}
    if headers:
        request_headers.update(headers)
    request = urllib.request.Request(url, headers=request_headers)
    partial = destination.with_name(destination.name + ".part")
    if partial.exists():
        partial.unlink()
    try:
        with open_url(request) as response, partial.open("wb") as stream:
            while True:
                chunk = response.read(1024 * 1024)
                if not chunk:
                    break
                stream.write(chunk)
        partial.replace(destination)
    except Exception:
        unlink_missing(partial)
        raise
