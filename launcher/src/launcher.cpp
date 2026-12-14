/**
 * @file launcher.cpp
 * @brief 定位运行时、认证应用归档、注册合并模块并启动 CPython；解释器初始化前的失败需走原生诊断。
 * @note 中文说明为本项目补充；原版权、许可和上游注释保留。
 */
#include "launcher.h"
#include "egg_bundles.h"
// Including Python.h must not drag the CPython import library into the link.
// The launcher resolves every entry point from the bundled libpython at
// runtime, so it has no use for python3XX.lib and no search path that holds
// one. Windows' pyconfig.h does not know that: unless the shared build is
// switched off it asks the linker for the library with
// #pragma comment(lib, "python313.lib"), and the launcher build then fails
// with LNK1104 against a file that was never meant to be there. On the other
// platforms pyconfig.h does not read this macro at all.
#define Py_NO_ENABLE_SHARED 1
#include <Python.h>
// CPython旧Windows头文件重命名snprintf；现代C++标准库不提供std::_snprintf。
#ifdef snprintf
#undef snprintf
#endif
#include <algorithm>
#include <chrono>
#include <cstdint>
#include <cstdio>
#include <cstdlib>
#include <filesystem>
#include <fstream>
#include <iostream>
#include <memory>
#include <stdexcept>
#include <string>
#include <utility>
#include <vector>
#ifdef _WIN32
#include <io.h>
#include <windows.h>
#else
#include <dlfcn.h>
#include <unistd.h>
#include <fcntl.h>
#include <sys/file.h>
#endif
#if defined(__APPLE__)
#include <CoreFoundation/CoreFoundation.h>
#include <mach-o/dyld.h>
#endif

namespace fs = std::filesystem;

#ifdef BUILDER_HAS_EMBEDDED_SOURCE
// The entry programs, written by tools/builder at packaging time; see
// write_embedded_source(). Declared here, at file scope, because that is where
// the generated translation unit defines them: a declaration inside the
// anonymous namespace below would name a different, internal symbol and the
// link would fail with "has internal linkage but is not defined".
namespace builder_embedded {
extern const char* const kEntry;
extern const char* const kSmoke;
extern const char* const kEggLoader;
extern const unsigned char kEggKeyMasked[];
extern const unsigned char kEggKeyMask[];
extern const unsigned int kEggKeyLength;
extern const char* const kEggBackend;
}  // namespace builder_embedded
#endif

namespace {

// CPython is never linked into the launcher: every entry point is resolved from
// the bundled libpython at runtime, so one launcher binary works with any
// target runtime ABI the build tool ships next to it.
#if PY_VERSION_HEX >= 0x03080000
using PreConfigInit = void (*)(PyPreConfig*);
using PreInitialize = PyStatus (*)(const PyPreConfig*);
using ConfigInit = void (*)(PyConfig*);
using ConfigSetString = PyStatus (*)(PyConfig*, wchar_t**, const wchar_t*);
using WideAppend = PyStatus (*)(PyWideStringList*, const wchar_t*);
using InitializeFromConfig = PyStatus (*)(const PyConfig*);
using ConfigClear = void (*)(PyConfig*);
#endif
using FinalizeEx = int (*)();
using IsInitialized = int (*)();
using RunSimpleString = int (*)(const char*);
using RegisterModules = int (*)(void);

// The first entry point the launcher resolves, and therefore the symbol that
// decides which python DLL in the runtime directory is the runtime. python3.dll
// does not export it: the stable ABI it re-exports leaves the PyConfig API out.
constexpr const char* kRuntimeEntrySymbol = "PyConfig_InitIsolatedConfig";

// Entry file that does not depend on the executable name, so a launcher built
// without an embedded entry still finds its application after being renamed
// (PyStand's _pystand_static.int).
constexpr const char* kStaticEntry = "_builder_static.int";

// The encrypted application archive. It lives in its own directory so the
// bundle root stays readable, and one name keeps the build and the loader in
// sync without another setting.
constexpr const char* kEggDir = "bundle";
constexpr const char* kEggFile = "builder.dat";

// Merged application extensions. They are loaded and registered with CPython's
// inittab before Py_Initialize, because PyImport_ExtendInittab only accepts
// built-in modules while the interpreter is still unborn.
constexpr const char* kBundlesDir = "builder_bundles";
constexpr const char* kBundlesPrefix = "builder_bundles/";
// Keep the existing 16-byte tag prefix for native cache directories.
constexpr std::size_t kBundleCacheKeyLength = 32;

// Fatal errors must be visible: on Windows the launcher is a GUI-subsystem
// binary and a macOS bundle started from Finder has no terminal, so a broken
// package would otherwise look like nothing happened at all. Non-interactive
// runs (smoke tests, CI) opt out instead of blocking on a dialog.
constexpr const char* kNoDialogEnv = "BUILDER_NO_DIALOG";
constexpr unsigned kDialogTimeoutSeconds = 120;
constexpr std::size_t kMaxDialogChars = 4000;

#ifdef _WIN32
/** @brief 把 UTF-8 文本转为平台宽字符；用于 CPython 配置和 Windows 路径。 */
std::wstring W(const std::string& s) {
    if (s.empty()) return {};
    int n = MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, s.data(), (int)s.size(), nullptr, 0);
    if (n <= 0) throw std::runtime_error("UTF-8 conversion failed");
    std::wstring r(n, L'\0');
    if (MultiByteToWideChar(CP_UTF8, MB_ERR_INVALID_CHARS, s.data(), (int)s.size(), r.data(), n) != n) {
        throw std::runtime_error("UTF-8 conversion failed");
    }
    return r;
}
/** @brief 从已加载库句柄查找导出符号；返回借用地址，不转移库所有权。 */
void* symbol(void* h, const char* n) { return reinterpret_cast<void*>(GetProcAddress((HMODULE)h, n)); }
/** @brief 释放非空动态库句柄；与成功加载操作配对。 */
void unload(void* h) { if (h) FreeLibrary((HMODULE)h); }
/** @brief 返回当前进程号，用于区分临时文件与诊断路径。 */
unsigned long process_id() { return (unsigned long)GetCurrentProcessId(); }
#else
/** @brief Linux 和 macOS 的 wchar_t 可直接保存 Unicode 码点；即使在 C locale 下也按 UTF-8 解码。 */
std::wstring W(const std::string& text) {
    static_assert(sizeof(wchar_t) == 4, "POSIX launcher requires 32-bit wchar_t");
    std::wstring result;
    result.reserve(text.size());
    for (std::size_t i = 0; i < text.size();) {
        const auto first = static_cast<unsigned char>(text[i++]);
        if (first < 0x80) {
            result.push_back(first);
            continue;
        }
        if (first < 0xc2 || first > 0xf4) throw std::runtime_error("Invalid UTF-8 leading byte");
        const unsigned trailing = first < 0xe0 ? 1 : first < 0xf0 ? 2 : 3;
        if (text.size() - i < trailing) throw std::runtime_error("Truncated UTF-8 sequence");
        std::uint32_t codepoint = first & (0x3f >> trailing);
        for (unsigned j = 0; j < trailing; ++j) {
            const auto byte = static_cast<unsigned char>(text[i++]);
            if ((byte & 0xc0) != 0x80) throw std::runtime_error("Invalid UTF-8 continuation byte");
            codepoint = (codepoint << 6) | (byte & 0x3f);
        }
        // 拒绝过长编码、UTF-16 代理项及超出 Unicode 范围的值。
        if ((trailing == 2 && codepoint < 0x800) || (trailing == 3 && codepoint < 0x10000)
            || (codepoint >= 0xd800 && codepoint <= 0xdfff) || codepoint > 0x10ffff) {
            throw std::runtime_error("Invalid UTF-8 code point");
        }
        result.push_back(static_cast<wchar_t>(codepoint));
    }
    return result;
}
/** @brief 从已加载库句柄查找导出符号；返回借用地址，不转移库所有权。 */
void* symbol(void* h, const char* n) { return dlsym(h, n); }
/** @brief 释放非空动态库句柄；与成功加载操作配对。 */
void unload(void* h) { if (h) dlclose(h); }
/** @brief 返回当前进程号，用于区分临时文件与诊断路径。 */
unsigned long process_id() { return (unsigned long)getpid(); }
#endif

// Every string that reaches the launcher is UTF-8: main.cpp converts the wide
// Windows command line, and Unix is UTF-8 already. std::filesystem converts a
// narrow string with the ANSI code page on Windows, so a plain
// fs::path(std::string) would mangle a non-ASCII install path. These two helpers
// are the only sanctioned conversions between the two encodings.
#ifdef _WIN32
/** @brief 把 UTF-8 文本转换为本机 filesystem 路径，Windows 保留 Unicode。 */
fs::path path_from_utf8(const std::string& text) { return fs::path(W(text)); }
/** @brief 把本机路径编码为 UTF-8，供 Python 源码和日志使用。 */
std::string path_to_utf8(const fs::path& path) { return path.u8string(); }
#else
/** @brief 把 UTF-8 文本转换为本机 filesystem 路径，Windows 保留 Unicode。 */
fs::path path_from_utf8(const std::string& text) { return fs::path(text); }
/** @brief 把本机路径编码为 UTF-8，供 Python 源码和日志使用。 */
std::string path_to_utf8(const fs::path& path) { return path.string(); }
#endif

// Environment paths use the same Unicode representation as the filesystem.
// The narrow Windows CRT environment uses the local code page, not UTF-8.
/** @brief 读取路径型环境变量；Windows 使用宽字符 API 避免本地代码页损失。 */
fs::path environment_path(const char* name) {
#ifdef _WIN32
    const std::wstring key = W(name);
    std::vector<wchar_t> buffer(MAX_PATH);
    for (;;) {
        SetLastError(ERROR_SUCCESS);
        DWORD length = GetEnvironmentVariableW(key.c_str(), buffer.data(), (DWORD)buffer.size());
        if (length == 0) {
            DWORD error = GetLastError();
            if (error == ERROR_SUCCESS || error == ERROR_ENVVAR_NOT_FOUND) return fs::path();
            throw std::runtime_error("GetEnvironmentVariableW failed: " + std::to_string(error));
        }
        if (length < buffer.size()) return fs::path(std::wstring(buffer.data(), length));
        buffer.resize(length);
    }
#else
    const char* value = std::getenv(name);
    return value ? fs::path(value) : fs::path();
#endif
}

/** @brief 设置进程环境变量；Windows 使用 Unicode API。 */
void set_env(const std::string& name, const std::string& value) {
#ifdef _WIN32
    SetEnvironmentVariableW(W(name).c_str(), W(value).c_str());
#else
    setenv(name.c_str(), value.c_str(), 1);
#endif
}

/** @brief 检查是否已有可见标准流，决定是否需要图形错误提示。 */
bool visible_stream() {
#ifdef _WIN32
    return _isatty(_fileno(stdout)) != 0 || _isatty(_fileno(stderr)) != 0;
#else
    return isatty(STDOUT_FILENO) != 0 || isatty(STDERR_FILENO) != 0;
#endif
}

// A GUI-subsystem launcher has no console of its own. When it is started from
// cmd.exe, PowerShell or a CI shell it joins the parent console so its own
// diagnostics still reach the caller. Streams that already exist win, because
// `> run.log` must keep capturing the launcher and the application.
/** @brief 尝试连接父控制台并保留已继承的有效标准流。 */
void attach_parent_console() {
#ifdef _WIN32
    if (!AttachConsole(ATTACH_PARENT_PROCESS)) return;
    auto missing = [](DWORD id) {
        HANDLE handle = GetStdHandle(id);
        return handle == nullptr || handle == INVALID_HANDLE_VALUE;
    };
    FILE* stream = nullptr;
    if (missing(STD_OUTPUT_HANDLE)) freopen_s(&stream, "CONOUT$", "w", stdout);
    if (missing(STD_ERROR_HANDLE)) freopen_s(&stream, "CONOUT$", "w", stderr);
#endif
}

#if !defined(_WIN32) && !defined(__APPLE__)
/** @brief 为 POSIX shell 参数生成单引号转义文本。 */
std::string shell_quote(const std::string& text) {
    std::string quoted = "'";
    for (char c : text) {
        if (c == '\'') quoted += "'\\''";
        else quoted += c;
    }
    return quoted + "'";
}
#endif

/** @brief 按平台显示错误；无交互模式或可见标准流时避免阻塞对话框。 */
void show_error(const std::string& title, const std::string& message) {
#ifdef _WIN32
    try {
        MessageBoxW(nullptr, W(message).c_str(), W(title).c_str(), MB_OK | MB_ICONERROR | MB_SETFOREGROUND);
    } catch (...) {
        MessageBoxA(nullptr, message.c_str(), title.c_str(), MB_OK | MB_ICONERROR | MB_SETFOREGROUND);
    }
#elif defined(__APPLE__)
    // CFUserNotification is the only native dialog reachable without linking
    // Cocoa. A session without a window server (CI, ssh) simply fails here and
    // leaves the stderr message as the only report.
    CFStringRef heading = CFStringCreateWithBytes(nullptr, (const UInt8*)title.data(), (CFIndex)title.size(), kCFStringEncodingUTF8, false);
    CFStringRef body = CFStringCreateWithBytes(nullptr, (const UInt8*)message.data(), (CFIndex)message.size(), kCFStringEncodingUTF8, false);
    if (heading == nullptr || body == nullptr) {
        if (heading) CFRelease(heading);
        if (body) CFRelease(body);
        return;
    }
    const void* keys[] = { kCFUserNotificationAlertHeaderKey, kCFUserNotificationAlertMessageKey };
    const void* values[] = { heading, body };
    CFDictionaryRef info = CFDictionaryCreate(nullptr, keys, values, 2, &kCFTypeDictionaryKeyCallBacks, &kCFTypeDictionaryValueCallBacks);
    SInt32 error = 0;
    CFUserNotificationRef notification = CFUserNotificationCreate(nullptr, 0, kCFUserNotificationStopAlertLevel, &error, info);
    if (notification) {
        CFOptionFlags response = 0;
        // Bounded on purpose: an unattended failure must never wedge a build.
        CFUserNotificationReceiveResponse(notification, kDialogTimeoutSeconds, &response);
        CFRelease(notification);
    }
    if (info) CFRelease(info);
    CFRelease(heading);
    CFRelease(body);
#else
    std::string text = title + "\n\n" + message;
    if (std::system(("zenity --error --title=" + shell_quote(title) + " --text=" + shell_quote(text) + " 2>/dev/null").c_str()) != 0) {
        std::system(("xmessage -center " + shell_quote(text) + " 2>/dev/null").c_str());
    }
#endif
}

/** @brief 限制错误对话框文本长度；完整错误仍由日志保存。 */
std::string clip_for_dialog(const std::string& text) {
    if (text.size() <= kMaxDialogChars) return text;
    return text.substr(0, kMaxDialogChars) + "\n... (truncated)";
}

/** @brief 同时输出错误日志与必要的图形提示。 */
void report_fatal(const std::string& message) {
    std::cerr << "builder: " << message << "\n";
    if (std::getenv(kNoDialogEnv)) return;
    if (visible_stream()) return;
    show_error("builder", clip_for_dialog(message));
}

/** @brief 从操作系统读取实际加载镜像路径，不信任 argv[0]。 */
fs::path executable_path() {
    // argv[0] may be a bare PATH name or supplied by another launcher. Only
    // the OS knows which image was loaded; every bundle path derives from it.
#ifdef _WIN32
    std::vector<wchar_t> buffer(MAX_PATH);
    for (;;) {
        DWORD length = GetModuleFileNameW(nullptr, buffer.data(), (DWORD)buffer.size());
        if (length == 0) {
            throw std::runtime_error("GetModuleFileNameW failed: " + std::to_string(GetLastError()));
        }
        if (length < buffer.size()) return fs::canonical(fs::path(std::wstring(buffer.data(), length)));
        buffer.resize(buffer.size() * 2);
    }
#elif defined(__APPLE__)
    uint32_t size = 0;
    _NSGetExecutablePath(nullptr, &size);
    std::vector<char> buffer(size);
    if (_NSGetExecutablePath(buffer.data(), &size) != 0) {
        throw std::runtime_error("_NSGetExecutablePath failed");
    }
    return fs::canonical(buffer.data());
#else
    return fs::canonical("/proc/self/exe");
#endif
}

// The file layout a launcher built without an embedded entry resolves, which is
// how a hand-made bundle ships its application. A packaged launcher carries the
// entry itself and never looks here.
/** @brief 列出手工构建无嵌入入口时的邻近脚本候选；正式打包使用嵌入入口。 */
std::vector<fs::path> entry_candidates(const fs::path& dir, const std::string& stem) {
    return {
        dir / (stem + ".int"),
        dir / (stem + ".py"),
        dir / (stem + ".pyw"),
        dir / kStaticEntry,
    };
}

// The programs the launcher runs. A packaged launcher carries both compiled in
// (tools/builder generates them); a launcher built by hand has neither and
// resolves its entry from a file next to the executable instead.
/** @brief 返回编译进 launcher 的入口文本借用指针；无嵌入内容返回空。 */
const char* embedded_entry() {
#ifdef BUILDER_HAS_EMBEDDED_SOURCE
    return builder_embedded::kEntry;
#else
    return nullptr;
#endif
}

/** @brief 返回嵌入冒烟文本借用指针；无嵌入内容返回空。 */
const char* embedded_smoke() {
#ifdef BUILDER_HAS_EMBEDDED_SOURCE
    return builder_embedded::kSmoke;
#else
    return nullptr;
#endif
}

// The egg loader and the key it needs. Both are null/empty in a launcher built
// without an egg, which makes the bootstrap skip installation entirely.
/** @brief 返回内嵌 loader 借用指针；未启用 egg 时为空。 */
const char* embedded_egg_loader() {
#ifdef BUILDER_HAS_EMBEDDED_SOURCE
    return builder_embedded::kEggLoader;
#else
    return nullptr;
#endif
}

// The egg key, assembled at run time.
//
// The key cannot be absent from the binary: the loader needs it to decrypt the
// archive. Storing it as a plain hexadecimal string made it readable with
// `strings launcher`, which is the cheapest possible crack of a shipped bundle.
// The generator instead emits the key XORed with a mask plus the mask itself,
// and this rebuilds it into a caller-owned string for the duration of a call.
//
// A copy of the key exists in memory while the archive is being read; that is
// unavoidable for any local decryptor. The point is to stop the two-second
// static read, not to defeat a debugger.
/** @brief 组合掩码数组得到调用者持有的十六进制密钥；客户端密钥不具备保密保证。 */
std::string embedded_egg_key() {
#ifdef BUILDER_HAS_EMBEDDED_SOURCE
    const unsigned int length = builder_embedded::kEggKeyLength;
    if (length == 0) return std::string();
    std::string key(length * 2, '\0');
    static const char* digits = "0123456789abcdef";
    for (unsigned int i = 0; i < length; ++i) {
        const unsigned char byte = static_cast<unsigned char>(
            builder_embedded::kEggKeyMasked[i] ^ builder_embedded::kEggKeyMask[i]);
        key[i * 2] = digits[byte >> 4];
        key[i * 2 + 1] = digits[byte & 0x0f];
    }
    return key;
#else
    return std::string();
#endif
}

/** @brief 返回内嵌加载后端；未提供嵌入源时采用 auto。 */
const char* embedded_egg_backend() {
#ifdef BUILDER_HAS_EMBEDDED_SOURCE
    return builder_embedded::kEggBackend;
#else
    return "auto";
#endif
}

// A crash report has to survive the interpreter: the bootstrap writes the
// traceback here before the exception unwinds past PyRun_SimpleString, where a
// SystemExit would otherwise terminate the process before the launcher can act.
/** @brief 选择按进程区分的临时 traceback 文件路径。 */
fs::path crash_report_path() {
#ifdef _WIN32
    std::wstring buffer(MAX_PATH + 1, L'\0');
    DWORD length = GetTempPathW((DWORD)buffer.size(), buffer.data());
    fs::path directory = length > 0 ? fs::path(buffer.substr(0, length)) : fs::path(L".");
#else
    const char* tmp = std::getenv("TMPDIR");
    fs::path directory = (tmp && *tmp) ? fs::path(tmp) : fs::path("/tmp");
#endif
    return directory / ("builder-" + std::to_string(process_id()) + ".log");
}

/** @brief 读取文件全部字节为文本；打开失败返回空字符串。 */
std::string read_text_file(const fs::path& path) {
    std::ifstream stream(path, std::ios::binary);
    if (!stream) return std::string();
    return std::string((std::istreambuf_iterator<char>(stream)), std::istreambuf_iterator<char>());
}

// Every value that reaches the bootstrap is a Python string literal. A raw
// literal cannot work here: it would preserve a backslash that has to escape
// itself, so a Windows path arrived at Python with every separator doubled.
// UTF-8 bytes above ASCII pass through unescaped; the program text is UTF-8.
/** @brief 转义 Python 普通字符串字面量；保留 UTF-8 字节并处理控制字符。 */
std::string py_quote(const std::string& s) {
    std::string r = "'";
    for (unsigned char c : s) {
        switch (c) {
            case '\\': r += "\\\\"; break;
            case '\'': r += "\\'"; break;
            case '\n': r += "\\n"; break;
            case '\r': r += "\\r"; break;
            case '\t': r += "\\t"; break;
            default:
                if (c < 0x20 || c == 0x7f) {
                    char escape[8];
                    std::snprintf(escape, sizeof(escape), "\\x%02x", c);
                    r += escape;
                } else {
                    r += static_cast<char>(c);
                }
        }
    }
    return r + "'";
}

// The bootstrap keeps application-specific Python out of the launcher while
// fixing the two things C++ cannot reach: Python's own streams when there is no
// console, and a traceback that would otherwise be written where nobody looks.
const char* kBootstrapBody = R"PYUPPER(
import os
import sys


def _builder_streams():
    if sys.stdout is not None and sys.stderr is not None:
        return
    stream = None
    if os.name == "nt":
        try:
            stream = os.fdopen(
                os.open("CONOUT$", os.O_RDWR | os.O_BINARY),
                "w",
                encoding="utf-8",
                errors="replace",
                buffering=1,
            )
        except OSError:
            stream = None
    if stream is None:
        stream = open(os.devnull, "w", encoding="utf-8", errors="ignore")
    if sys.stdout is None:
        sys.stdout = stream
    if sys.stderr is None:
        sys.stderr = stream


def _builder_report():
    import traceback
    if ENTRY_SOURCE is not None:
        import linecache
        linecache.cache[ENTRY_FILE] = (
            len(ENTRY_SOURCE), None, ENTRY_SOURCE.splitlines(True), ENTRY_FILE)
    try:
        with open(CRASH_REPORT, "w", encoding="utf-8", errors="replace") as handle:
            traceback.print_exc(file=handle)
    except OSError:
        pass


def _builder_run():
    if ENTRY_SOURCE is not None:
        # The entry rides in the launcher, so there is no file to read. The
        # namespace is the one runpy gives a script, and __file__ is a path that
        # exists: the launcher, which is what carries the code.
        namespace = {
            "__name__": "__main__",
            "__file__": ENTRY_FILE,
            "__package__": None,
            "__spec__": None,
            "__builtins__": __builtins__,
        }
        exec(compile(ENTRY_SOURCE, ENTRY_FILE, "exec"), namespace)
    else:
        import runpy
        runpy.run_path(ENTRY_SCRIPT, run_name="__main__")


def _builder_install_egg():
    if EGG_LOADER_SOURCE is None:
        return
    namespace = {"__name__": "builder_eggloader", "__file__": EGG_PATH}
    exec(compile(EGG_LOADER_SOURCE, "<builder_eggloader>", "exec"), namespace)
    namespace["install_from_launcher"](
        EGG_PATH, globals().pop("_builder_opened_egg"), EGG_CACHE_KEY, EGG_BACKEND)


_builder_streams()
# The launcher exports the bundle paths through SetEnvironmentVariableW on
# Windows. Python's os.environ is a snapshot of the CRT environment, which that
# API does not refresh, so publish the same values inside the interpreter too.
os.environ.update(LAUNCHER_ENV)
try:
    _builder_install_egg()
    _builder_run()
except SystemExit:
    raise
except BaseException:
    _builder_report()
    raise
)PYUPPER";

// The program the launcher runs arrives from one of two places: compiled into
// the binary, or as a file next to it. The bootstrap below carries whichever
// applies as a literal, so the Python side stays one program with one branch.
/** @brief 生成传递入口、归档和环境的 Python 引导源码；参数均通过字面量编码。 */
std::string bootstrap(const fs::path& script, const fs::path& entry_file, const char* source,
                      const fs::path& egg_path, const char* egg_loader, const std::string& egg_cache_key,
                      const char* egg_backend, const fs::path& crash_report,
                      const std::string& launcher_env) {
    std::string text = launcher_env;
    text += "ENTRY_FILE = " + py_quote(path_to_utf8(entry_file)) + "\n"
        "ENTRY_SOURCE = None\n"
        "ENTRY_SCRIPT = None\n"
        "CRASH_REPORT = " + py_quote(path_to_utf8(crash_report)) + "\n"
        "EGG_PATH = " + py_quote(path_to_utf8(egg_path)) + "\n"
        "EGG_CACHE_KEY = " + py_quote(egg_cache_key) + "\n"
        "EGG_BACKEND = " + py_quote(egg_backend ? egg_backend : "auto") + "\n"
        "EGG_LOADER_SOURCE = None\n";
    if (egg_loader != nullptr && *egg_loader != '\0') {
        // Same carrier as the entry: a raw literal whose payload the generator
        // validated, so a triple quote cannot end it early.
        text += std::string("EGG_LOADER_SOURCE = r\"\"\"") + egg_loader + "\"\"\"\n";
    }
    if (source != nullptr) {
        // The generator refuses a payload that carries a triple double quote,
        // which is what keeps this raw literal from ending early
        // (see write_embedded_source in tools/builder/package.py).
        text += std::string("ENTRY_SOURCE = r\"\"\"") + source + "\"\"\"\n";
    } else {
        text += "ENTRY_SCRIPT = " + py_quote(path_to_utf8(script)) + "\n";
    }
    return text + kBootstrapBody;
}

/** @brief 检查 CPython 状态并打印错误；非成功状态返回真。 */
#if PY_VERSION_HEX >= 0x03080000
bool failed(PyStatus s) {
    if (s._type != 0) {
        if (s.err_msg) std::cerr << "CPython: " << s.err_msg << "\n";
        return true;
    }
    return false;
}

#endif

struct RuntimeLoad {
    void* handle{};
    fs::path python_root;
    fs::path stdlib;
    fs::path zip;
    fs::path extension_dir;
    // Why every candidate failed. "Could not load" alone sent debugging down a
    // blind alley more than once; the loader already knows the reason.
    std::string error;
};

// Owns the dlopen/LoadLibrary handle for the whole of launcher::run so that every
// exit path — including an exception raised while configuring the interpreter —
// releases the runtime before the process ends.
struct RuntimeGuard {
    void* handle{};
    std::vector<void*> bundles;
    /** @brief 先逆序卸载依赖 libpython 的合并库，再释放 Python runtime。 */
    ~RuntimeGuard() {
        // Bundles depend on libpython, so they leave before it does.
        for (auto it = bundles.rbegin(); it != bundles.rend(); ++it) unload(*it);
        unload(handle);
    }
};

// Bundles shipped in the egg are extracted here, before CPython exists. The
// cache is content-addressed by the decrypted archive, so a rebuilt egg gets a
// fresh directory and a warm start reuses the old one without rewriting it.
/** @brief 选择用户缓存或显式缓存目录；尚未叠加应用标识。 */
fs::path unscoped_bundle_cache_root() {
    const fs::path override = environment_path("BUILDER_EGG_CACHE");
    if (!override.empty()) return override;
#ifdef _WIN32
    const fs::path local = environment_path("LOCALAPPDATA");
    if (!local.empty()) return local / "builder" / "cache" / "eggs";
    const fs::path profile = environment_path("USERPROFILE");
    if (!profile.empty()) {
        return profile / "AppData" / "Local" / "builder" / "cache" / "eggs";
    }
#elif defined(__APPLE__)
    const fs::path home = environment_path("HOME");
    if (!home.empty()) return home / "Library" / "Caches" / "builder" / "eggs";
#else
    const fs::path xdg = environment_path("XDG_CACHE_HOME");
    if (!xdg.empty()) return xdg / "builder" / "eggs";
    const fs::path home = environment_path("HOME");
    if (!home.empty()) return home / ".cache" / "builder" / "eggs";
#endif
    std::error_code ec;
    fs::path fallback = fs::temp_directory_path(ec);
    if (ec) fallback = fs::path(".");
    return fallback / "builder" / "eggs";
}

/** @brief 在缓存根追加编译时应用命名空间，避免不同应用互相淘汰。 */
fs::path bundle_cache_root() {
#ifdef BUILDER_CACHE_NAMESPACE
    return unscoped_bundle_cache_root() / BUILDER_CACHE_NAMESPACE;
#else
    return unscoped_bundle_cache_root();
#endif
}

// Lock files live outside entries and are never unlinked: replacing a lock
// inode would allow a reader and cleaner to lock different objects.
// 使用共享句柄或 flock 保护正在使用的版本；析构释放租约，淘汰方请求独占访问。
struct CacheLease {
#ifdef _WIN32
    HANDLE handle = INVALID_HANDLE_VALUE;
    /** @brief 尝试非阻塞共享或独占缓存租约；句柄由本对象析构释放。 */
    CacheLease(const fs::path& path, bool exclusive) {
        handle = CreateFileW(path.c_str(), GENERIC_READ | GENERIC_WRITE,
            exclusive ? 0 : FILE_SHARE_READ | FILE_SHARE_WRITE,
            nullptr, OPEN_ALWAYS, FILE_ATTRIBUTE_NORMAL, nullptr);
    }
    /** @brief 判断当前对象是否成功持有租约。 */
    bool valid() const { return handle != INVALID_HANDLE_VALUE; }
    /** @brief 释放持有的文件句柄或锁，允许后续缓存清理。 */
    ~CacheLease() { if (valid()) CloseHandle(handle); }
#else
    int handle = -1;
    /** @brief 尝试非阻塞共享或独占缓存租约；句柄由本对象析构释放。 */
    CacheLease(const fs::path& path, bool exclusive) {
        handle = open(path.c_str(), O_CREAT | O_RDWR, 0600);
        if (handle >= 0 && flock(handle, (exclusive ? LOCK_EX : LOCK_SH) | LOCK_NB) != 0) {
            close(handle); handle = -1;
        }
    }
    /** @brief 判断当前对象是否成功持有租约。 */
    bool valid() const { return handle >= 0; }
    /** @brief 释放持有的文件句柄或锁，允许后续缓存清理。 */
    ~CacheLease() { if (valid()) close(handle); }
#endif
};
std::vector<std::unique_ptr<CacheLease>> active_cache_leases;

// Whether a cache root can actually be written to.
//
// The per-user cache directory can be unusable without being absent: a read-only
// home, a roaming profile on a network share, a container with no writable
// $HOME. Returning such a path made the launcher fail before Py_Initialize with
// "Could not create the bundle cache staging directory: Permission denied",
// which turns an unwritable cache into an application that will not start at
// all. The Python loader already falls back to a temporary directory in that
// case; this is the same rule on the C++ side.
/** @brief 创建缓存根并实际写入探针，避免只检查目录存在性。 */
bool cache_root_usable(const fs::path& root) {
    std::error_code ec;
    if (root.empty()) return false;
    fs::create_directories(root, ec);
    if (ec) return false;
    const fs::path probe = root / (".probe-" + std::to_string(process_id()));
    {
        std::ofstream stream(probe, std::ios::binary | std::ios::trunc);
        if (!stream) return false;
        stream << "probe";
        if (!stream) {
            fs::remove(probe, ec);
            return false;
        }
    }
    fs::remove(probe, ec);
    return true;
}

// The cache root that will actually be used: the preferred one when writable,
// otherwise a per-process directory under the system temp dir.
/** @brief 优先使用可写用户缓存；不可写时尝试进程独占临时目录。 */
fs::path usable_cache_root() {
    const fs::path preferred = bundle_cache_root();
    if (cache_root_usable(preferred)) return preferred;
    std::error_code ec;
    fs::path temp = fs::temp_directory_path(ec);
    if (ec) temp = fs::path(".");
    const fs::path fallback = temp / ("builder-" + std::to_string(process_id()));
    if (cache_root_usable(fallback)) return fallback;
    return preferred;
}

// Drops merged-bundle caches from earlier builds.
//
// The directory name is the authentication tag, so a rebuilt application never
// reuses one and a new directory appears per release. Without pruning they
// accumulate forever, each holding the extracted extension bundles (~1 MB).
// Best effort: another running instance may still be using an older entry, and
// a leftover directory only costs disk space.
// 除当前版本外保留最近版本；遇到活跃租约时允许暂时超过容量，优先保护运行实例。
/** @brief 保留当前与最近版本；只有取得独占租约才能删除旧缓存。 */
void prune_bundle_cache(const fs::path& base, const std::string& keep, std::size_t limit = 0) {
    if (limit == 0) return;  // 默认不设置缓存数量限制。
    std::error_code ec;
    std::vector<std::pair<fs::file_time_type, fs::path>> entries;
    for (const auto& entry : fs::directory_iterator(base, ec)) {
        if (ec) return;
        const std::string name = path_to_utf8(entry.path().filename());
        if (name.rfind("merged-", 0) != 0 || name == keep) continue;
        std::error_code stamp_ec;
        const auto stamp = fs::last_write_time(entry.path(), stamp_ec);
        entries.emplace_back(stamp_ec ? fs::file_time_type() : stamp, entry.path());
    }
    // Keep the newest entry besides the one just published, so rolling back to
    // the previous build still starts warm.
    const std::size_t kKeep = limit - 1;
    if (entries.size() <= kKeep) return;
    std::sort(entries.begin(), entries.end(),
              [](const auto& left, const auto& right) { return left.first > right.first; });
    for (std::size_t i = kKeep; i < entries.size(); ++i) {
        CacheLease lease(base / (".lease-" + path_to_utf8(entries[i].second.filename())), true);
        if (lease.valid()) fs::remove_all(entries[i].second, ec);
    }
}

/** @brief 持有使用期租约并原子发布完整合并库缓存；空字符串表示成功，root 接收目录。 */
std::string publish_bundle_cache(const std::vector<pyupper::EggBundleFile>& files,
                                 const std::string& cache_key, fs::path& root) {
    std::error_code ec;
    const fs::path base = usable_cache_root();
    fs::create_directories(base, ec);
    if (ec) {
        return "Could not create the bundle cache at " + path_to_utf8(base) + ": " + ec.message();
    }

    auto lease = std::make_unique<CacheLease>(base / (".lease-merged-" + cache_key), false);
    if (!lease->valid()) return "Bundle cache is being cleaned; retry startup";
    active_cache_leases.push_back(std::move(lease));
    const fs::path final = base / ("merged-" + cache_key);
    const fs::path marker = final / ".complete";
    if (fs::is_regular_file(marker, ec)) {
        root = final;
        prune_bundle_cache(base, "merged-" + cache_key);
        return std::string();
    }

    const fs::path staging = base / (".merged-" + cache_key + "-" + std::to_string(process_id()));
    fs::remove_all(staging, ec);
    fs::create_directories(staging, ec);
    if (ec) {
        return "Could not create the bundle cache staging directory: " + ec.message();
    }

    for (const auto& file : files) {
        const fs::path target = staging / path_from_utf8(file.name);
        if (!target.parent_path().empty()) fs::create_directories(target.parent_path(), ec);
        if (ec) {
            const std::string message = "Could not create " + path_to_utf8(target.parent_path()) + ": " + ec.message();
            fs::remove_all(staging, ec);
            return message;
        }
        std::ofstream stream(target, std::ios::binary | std::ios::trunc);
        if (!stream) {
            const std::string message = "Could not write " + path_to_utf8(target);
            fs::remove_all(staging, ec);
            return message;
        }
        stream.write(reinterpret_cast<const char*>(file.data.data()),
                     static_cast<std::streamsize>(file.data.size()));
        if (!stream) {
            const std::string message = "Could not write " + path_to_utf8(target);
            fs::remove_all(staging, ec);
            return message;
        }
    }
    {
        std::ofstream stream(staging / ".complete", std::ios::binary | std::ios::trunc);
        if (!stream) {
            fs::remove_all(staging, ec);
            return "Could not write the bundle cache marker";
        }
        stream << cache_key << "\n";
        if (!stream) {
            fs::remove_all(staging, ec);
            return "Could not write the bundle cache marker";
        }
    }
#ifndef _WIN32
    fs::permissions(staging, fs::perms::owner_all, fs::perm_options::replace, ec);
#endif

    ec.clear();
    fs::rename(staging, final, ec);
    if (ec) {
        std::error_code ignored;
        if (fs::is_regular_file(marker, ignored)) {
            fs::remove_all(staging, ignored);
            root = final;
            prune_bundle_cache(base, "merged-" + cache_key);
            return std::string();
        }
        fs::remove_all(final, ignored);
        ec.clear();
        fs::rename(staging, final, ec);
        if (ec) {
            const std::string message = "Could not publish the bundle cache at " + path_to_utf8(final)
                + ": " + ec.message();
            fs::remove_all(staging, ignored);
            return message;
        }
    }
    root = final;
    prune_bundle_cache(base, "merged-" + cache_key);
    return std::string();
}

// Load every merged bundle and hand its module table to CPython. This has to
// run before Py_InitializeFromConfig: after initialization the inittab is
// frozen and the modules would stay invisible to the import system.
/** @brief 在解释器初始化前加载全部合并库并注册模块；句柄交给 RuntimeGuard。 */
std::string load_module_bundles(const fs::path& site, const pyupper::EggContents& egg, RuntimeGuard& guard) {
    fs::path directory = site / kBundlesDir;
    std::error_code ec;
    if (egg.ok) {
        std::vector<pyupper::EggBundleFile> packed;
        std::string error;
        if (!pyupper::read_bundles_from_payload(egg.payload, kBundlesPrefix, packed, error)) {
            return "Could not read merged bundles from the egg: " + error;
        }
        if (!packed.empty()) {
            fs::path root;
            const std::string cache_error =
                publish_bundle_cache(packed, egg.cache_key.substr(0, kBundleCacheKeyLength), root);
            if (!cache_error.empty()) return cache_error;
            directory = root / kBundlesDir;
        }
    }
    if (!fs::is_directory(directory, ec)) return std::string();
    std::vector<fs::path> files;
    for (const auto& entry : fs::directory_iterator(directory)) {
        if (!entry.is_regular_file()) continue;
        const std::string extension = path_to_utf8(entry.path().extension());
        if (extension == ".so" || extension == ".dylib" || extension == ".pyd" || extension == ".dll") {
            files.push_back(entry.path());
        }
    }
    std::sort(files.begin(), files.end());
    for (const auto& path : files) {
#ifdef _WIN32
        void* handle = LoadLibraryExW(W(path_to_utf8(path)).c_str(), nullptr, LOAD_WITH_ALTERED_SEARCH_PATH);
        if (!handle) {
            return "Could not load module bundle " + path_to_utf8(path)
                + " (error " + std::to_string(GetLastError()) + ")";
        }
#else
        // The default visibility is local; only libpython is global.
        void* handle = dlopen(path.c_str(), RTLD_NOW);
        if (!handle) {
            const char* reason = dlerror();
            return "Could not load module bundle " + path_to_utf8(path)
                + ": " + (reason ? reason : "dlopen failed");
        }
#endif
        guard.bundles.push_back(handle);
        auto register_modules = (RegisterModules)symbol(handle, "builder_register_modules");
        if (!register_modules) {
            return "Module bundle " + path_to_utf8(path) + " does not export builder_register_modules";
        }
        if (register_modules() != 0) {
            return "Registering modules from " + path_to_utf8(path) + " failed";
        }
    }
    return std::string();
}

// Transfer ownership to the interpreter. The moved native buffer is freed
// on return and the bootstrap consumes the Python global before the entry.
/** @brief 将已认证 ZIP 转成 Python bytes 存入 __main__；递减本地新引用，模块持有后续所有权。 */
bool publish_egg_payload(void* handle, std::vector<std::uint8_t> payload) {
    auto add_module = reinterpret_cast<decltype(&PyImport_AddModule)>(
        symbol(handle, "PyImport_AddModule"));
    auto make_bytes = reinterpret_cast<decltype(&PyBytes_FromStringAndSize)>(
        symbol(handle, "PyBytes_FromStringAndSize"));
    auto set_attr = reinterpret_cast<decltype(&PyObject_SetAttrString)>(
        symbol(handle, "PyObject_SetAttrString"));
    auto decref = reinterpret_cast<decltype(&Py_DecRef)>(symbol(handle, "Py_DecRef"));
    if (!add_module || !make_bytes || !set_attr || !decref) return false;
    PyObject* main = add_module("__main__");  // Borrowed reference.
    if (!main) return false;
    PyObject* data = make_bytes(reinterpret_cast<const char*>(payload.data()),
                                static_cast<Py_ssize_t>(payload.size()));
    if (!data) return false;
    const int result = set_attr(main, "_builder_opened_egg", data);
    decref(data);
    return result == 0;
}

/** @brief 加载包内目标 libpython 并定位标准库；失败详情随结果返回。 */
RuntimeLoad load_python(const fs::path& home) {
    RuntimeLoad r;
    r.python_root = home;
#ifdef _WIN32
    // The runtime directory holds two kinds of python DLL, and both have to be
    // loaded:
    //   python3XX.dll  the runtime; it exports the entry points the launcher
    //                  resolves.
    //   python3.dll    the stable-ABI forwarder; it re-exports the limited API
    //                  only and pulls python3XX.dll in as a dependency. The
    //                  payload's abi3 extensions (PySide6's QtCore.pyd and
    //                  friends) import it by name, and an import binds to the
    //                  module of that name only while it stays loaded.
    // Resolving from whichever DLL loads first makes a Windows package exit 5:
    // python3.dll loads fine and then answers every GetProcAddress with null.
    std::vector<fs::path> dlls;
    for (const auto& e : fs::directory_iterator(home)) {
        if (e.is_regular_file() && e.path().extension() == ".dll" && path_to_utf8(e.path().filename()).rfind("python", 0) == 0) {
            dlls.push_back(e.path());
        }
    }
    std::sort(dlls.begin(), dlls.end());
    bool loaded_any = false;
    for (const auto& p : dlls) {
        // The loader resolves an implicitly linked dependency (python3.dll
        // pulling python3XX.dll and the CRT) through the standard search order,
        // which does not include the loaded DLL's own directory. Point the
        // search at the runtime directory for this load only.
        void* handle = LoadLibraryExW(W(path_to_utf8(p)).c_str(), nullptr, LOAD_WITH_ALTERED_SEARCH_PATH);
        if (!handle) {
            r.error = path_to_utf8(p) + ": LoadLibraryEx failed with error " + std::to_string(GetLastError());
            continue;
        }
        loaded_any = true;
        if (!r.handle && symbol(handle, kRuntimeEntrySymbol)) r.handle = handle;
    }
    if (!r.handle) {
        std::string reason = loaded_any
            ? "no python DLL in " + path_to_utf8(home) + " exports " + kRuntimeEntrySymbol
            : "no python DLL in " + path_to_utf8(home);
        r.error = r.error.empty() ? reason : reason + "\n" + r.error;
    }
    r.stdlib = home / "Lib";
    // PyConfig.home and module_search_paths explicitly select our layout.
    // Leave python.org's ._pth intact for direct python.exe use; launching an
    // installed application must never rename files in its runtime directory.
    // Windows CPython keeps its dynamic stdlib extensions (zlib, _ssl, _socket,
    // ...) in DLLs; without it on the module search path the packaged app
    // cannot import them.
    r.extension_dir = home / "DLLs";
    // python.org's embeddable ZIP places _socket.pyd, _ssl.pyd and other
    // standard extensions directly beside python3XX.dll, unlike PBS's DLLs/.
    if (!fs::exists(r.extension_dir)) r.extension_dir = home;
    for (const auto& e : fs::directory_iterator(home)) {
        if (e.is_regular_file() && e.path().extension() == ".zip" && path_to_utf8(e.path().filename()).rfind("python", 0) == 0) {
            r.zip = e.path();
            break;
        }
    }
#else
    auto libdir = home / "lib";
    if (!fs::exists(libdir)) return r;
    std::vector<fs::path> libs;
    for (const auto& e : fs::directory_iterator(libdir)) {
        auto n = path_to_utf8(e.path().filename());
#if defined(__APPLE__)
        if (e.is_regular_file() && n.rfind("libpython3.", 0) == 0 && e.path().extension() == ".dylib") libs.push_back(e.path());
#else
        if (e.is_regular_file() && n.rfind("libpython3.", 0) == 0 && n.find(".so") != std::string::npos) libs.push_back(e.path());
#endif
    }
    std::sort(libs.begin(), libs.end());
    for (const auto& p : libs) {
        // Unix CPython extensions normally do not link against libpython.
        // When the launcher embeds CPython via dlopen(), libpython symbols
        // must remain globally visible to subsequently imported extensions.
        r.handle = dlopen(p.c_str(), RTLD_NOW | RTLD_GLOBAL);
        if (r.handle) break;
        const char* reason = dlerror();
        r.error = path_to_utf8(p) + ": " + (reason ? reason : "dlopen failed");
    }
    if (!r.handle && r.error.empty()) r.error = "no libpython3.* library in " + path_to_utf8(libdir);
    for (const auto& e : fs::directory_iterator(libdir)) {
        if (e.is_directory() && path_to_utf8(e.path().filename()).rfind("python3.", 0) == 0) {
            r.stdlib = e.path();
            break;
        }
    }
    // A runtime built from a normal CPython/venv keeps dynamic stdlib
    // extensions in lib-dynload, which is a separate sys.path entry.
    if (!r.stdlib.empty()) r.extension_dir = r.stdlib / "lib-dynload";
#endif
    return r;
}

}  // namespace

// 初始化顺序约束：解包并注册内建模块必须先于 CPython 初始化，不能挪入 Python 入口。
/** @brief 初始化隔离的内嵌 Python、安装归档并执行应用；返回应用或启动失败码，退出时释放库。 */
int launcher::run(const std::vector<std::string>& argv) {
#if PY_VERSION_HEX < 0x03080000
    // PEP587未在旧SDK提供：工具宿主可以更旧，但目标初始化不能伪造隔离语义。
    report_fatal("Target SDK lacks PEP 587 isolated initialization APIs");
    return 5;
#else
    auto previous_phase = std::chrono::steady_clock::now();
    const bool timing = std::getenv("BUILDER_STARTUP_TIMING") != nullptr;
    auto phase = [&](const char* name) {
        const auto now = std::chrono::steady_clock::now();
        if (timing) std::cerr << "BUILDER_TIMING " << name << " "
            << std::chrono::duration<double, std::milli>(now - previous_phase).count() << " ms\n";
        previous_phase = now;
    };
    RuntimeGuard runtime;
    FinalizeEx finalize = nullptr;
    IsInitialized initialized = nullptr;
    try {
        if (argv.empty()) {
            report_fatal("Launcher started without an executable path");
            return 1;
        }
        attach_parent_console();
        const fs::path executable = executable_path();
        const std::string exe = path_to_utf8(executable);
        const fs::path root = executable.parent_path();
        const std::string stem = path_to_utf8(executable.stem());

#ifdef _WIN32
        const fs::path home = root / "runtime";
        const fs::path site = root / "site-packages";
        const fs::path entry_dir = root;
#elif defined(__APPLE__)
        const fs::path contents = root.parent_path();
        const fs::path home = contents / "Resources" / "runtime";
        const fs::path site = contents / "Resources" / "site-packages";
        const fs::path entry_dir = contents / "Resources";
#else
        const fs::path home = root / "runtime";
        const fs::path site = root / "site-packages";
        const fs::path entry_dir = root;
#endif

        // The loader embedded in the launcher looks for the archive in the
        // bundle root (Contents/Resources on macOS), which is where packaging
        // copies it. A build that ships loose files has no embedded egg loader.
        const fs::path egg = entry_dir / kEggDir / kEggFile;
        const char* egg_loader = embedded_egg_loader();

        const char* smoke = std::getenv("BUILDER_SMOKE");
        const bool smoke_mode = smoke && std::string(smoke) == "1";

        // The program compiled into the launcher wins over a file next to it: a
        // packaged bundle ships no sidecar, and a leftover one from the older
        // layout must not be able to shadow the entry this binary was built
        // with. The file chain is what a hand-made launcher resolves, because
        // that build has nothing embedded to prefer.
        const char* embedded = smoke_mode ? embedded_smoke() : embedded_entry();
        fs::path script;
        if (embedded == nullptr) {
            if (smoke_mode) {
                fs::path candidate = entry_dir / (stem + ".smoke.int");
                if (fs::exists(candidate)) script = candidate;
            } else {
                for (const fs::path& candidate : entry_candidates(entry_dir, stem)) {
                    if (fs::exists(candidate)) {
                        script = candidate;
                        break;
                    }
                }
            }
            if (script.empty()) {
                std::string expected = smoke_mode
                    ? "Expected " + stem + ".smoke.int or a smoke program compiled into the launcher"
                    : "Expected " + stem + ".int, " + stem + ".py, " + stem + ".pyw, " + kStaticEntry
                        + " or an entry compiled into the launcher";
                report_fatal("Entry script missing in " + path_to_utf8(entry_dir) + "\n" + expected);
                return 3;
            }
        }

        // The bundle layout is exported so the application never has to guess its
        // own location by counting parent directories (PyStand exports
        // BUILDER_HOME for the same reason).
        std::vector<std::pair<std::string, std::string>> exported_env;
        auto export_env = [&](const std::string& name, const std::string& value) {
            set_env(name, value);
            exported_env.emplace_back(name, value);
        };
        export_env("BUILDER_HOME", path_to_utf8(entry_dir));
        export_env("BUILDER_RUNTIME", path_to_utf8(home));
        export_env("BUILDER_SITE_PACKAGES", path_to_utf8(site));
        // Exported only when the entry really is a file. A packaged launcher
        // carries its entry, and naming a path that does not exist would be
        // worse than saying nothing.
        if (!script.empty()) export_env("BUILDER_SCRIPT", path_to_utf8(script));
        if (egg_loader) export_env("BUILDER_EGG", path_to_utf8(egg));
        export_env("BUILDER_EXECUTABLE", exe);
#ifdef BUILDER_APP_NAME
        export_env("BUILDER_APP_NAME", BUILDER_APP_NAME);
#else
        // A launcher built by hand has no compiled-in name; the executable stem
        // is the best answer available.
        export_env("BUILDER_APP_NAME", stem);
#endif
        std::string launcher_env = "LAUNCHER_ENV = {\n";
        for (const auto& entry : exported_env) {
            launcher_env += "    " + py_quote(entry.first) + ": " + py_quote(entry.second) + ",\n";
        }
        launcher_env += "}\n";

#ifdef BUILDER_CACHE_NAMESPACE
        launcher_env += "__import__('os').environ['BUILDER_CACHE_NAMESPACE'] = '" BUILDER_CACHE_NAMESPACE "'\n";
#endif
        RuntimeLoad loaded = load_python(home);
        runtime.handle = loaded.handle;
        if (!loaded.handle) {
            std::string detail = loaded.error.empty() ? "" : "\n" + loaded.error;
            report_fatal("Could not load the bundled CPython runtime from\n" + path_to_utf8(home) + detail);
            return 4;
        }

        phase("runtime-load");
        pyupper::EggContents egg_contents;
        if (egg_loader) {
            egg_contents = pyupper::read_egg(egg, embedded_egg_key());
            if (!egg_contents.ok) {
                report_fatal("Could not open " + path_to_utf8(egg) + ": " + egg_contents.error);
                return 10;
            }
        }
        phase("egg-authenticate-decrypt");
        const std::string bundle_error = load_module_bundles(site, egg_contents, runtime);
        if (!bundle_error.empty()) {
            report_fatal(bundle_error);
            return 10;
        }

        phase("bundle-cache-register");
        auto init_preconfig = (PreConfigInit)symbol(loaded.handle, "PyPreConfig_InitIsolatedConfig");
        auto preinit = (PreInitialize)symbol(loaded.handle, "Py_PreInitialize");
        auto init_config = (ConfigInit)symbol(loaded.handle, kRuntimeEntrySymbol);
        auto set_string = (ConfigSetString)symbol(loaded.handle, "PyConfig_SetString");
        auto append = (WideAppend)symbol(loaded.handle, "PyWideStringList_Append");
        auto init = (InitializeFromConfig)symbol(loaded.handle, "Py_InitializeFromConfig");
        auto clear = (ConfigClear)symbol(loaded.handle, "PyConfig_Clear");
        finalize = (FinalizeEx)symbol(loaded.handle, "Py_FinalizeEx");
        initialized = (IsInitialized)symbol(loaded.handle, "Py_IsInitialized");
        if (!init_preconfig || !preinit || !init_config || !set_string || !append || !init || !clear || !finalize || !initialized) {
            report_fatal("The bundled CPython runtime is missing required initialization symbols\n" + path_to_utf8(home));
            return 5;
        }

        // Isolated initialization leaves the C locale untouched. Its default
        // filesystem codec is ASCII on Linux, even though our paths are UTF-8.
        // Select UTF-8 before PyConfig_SetString can implicitly preinitialize
        // Python, or a Unicode install path cannot import even encodings.
        PyPreConfig preconfig;
        init_preconfig(&preconfig);
        preconfig.utf8_mode = 1;
        if (failed(preinit(&preconfig))) {
            report_fatal("Could not preinitialize the embedded CPython runtime\n" + path_to_utf8(home));
            return 6;
        }

        const fs::path crash_report = crash_report_path();
        std::error_code ec;
        fs::remove(crash_report, ec);

        PyConfig config;
        init_config(&config);
        bool configured = true;
        auto assign = [&](wchar_t** slot, const std::string& value) {
            if (configured) configured = !failed(set_string(&config, slot, W(value).c_str()));
        };

        // The launcher uses an isolated config, so PYTHONDONTWRITEBYTECODE is ignored.
        // A packaged app must not write .pyc caches into its own bundle: that mutates a
        // signed/notarized .app after the fact and breaks its code signature seal.
        config.write_bytecode = 0;
        assign(&config.home, path_to_utf8(home));
        assign(&config.program_name, exe);
        assign(&config.executable, exe);
        if (!configured) {
            clear(&config);
            report_fatal("Could not configure the embedded CPython runtime\n" + path_to_utf8(home));
            return 6;
        }

        config.module_search_paths_set = 1;
        auto add_path = [&](const fs::path& path) {
            if (!configured || path.empty()) return;
            configured = !failed(append(&config.module_search_paths, W(path_to_utf8(path)).c_str()));
        };
        add_path(loaded.zip);
        add_path(loaded.stdlib);
        if (!loaded.extension_dir.empty() && fs::exists(loaded.extension_dir)) add_path(loaded.extension_dir);
        add_path(site);

        config.parse_argv = 0;
        config.argv.length = 0;
        if (configured) configured = !failed(append(&config.argv, W(exe).c_str()));
        for (std::size_t i = 1; configured && i < argv.size(); ++i) {
            configured = !failed(append(&config.argv, W(argv[i]).c_str()));
        }
        if (!configured) {
            clear(&config);
            report_fatal("Could not configure the embedded CPython runtime search path\n" + path_to_utf8(home));
            return 6;
        }

        PyStatus status = init(&config);
        clear(&config);
        if (failed(status) || !initialized()) {
            report_fatal("Could not start the embedded CPython runtime\n" + path_to_utf8(home));
            return 7;
        }

        phase("python-initialize");
        auto run_simple = (RunSimpleString)symbol(loaded.handle, "PyRun_SimpleString");
        if (!run_simple) {
            finalize();
            finalize = nullptr;
            report_fatal("The bundled CPython runtime is missing PyRun_SimpleString");
            return 8;
        }
        if (egg_loader && !publish_egg_payload(loaded.handle, std::move(egg_contents.payload))) {
            finalize();
            finalize = nullptr;
            report_fatal("Could not pass the authenticated egg to the embedded runtime");
            return 8;
        }

        // A compiled-in entry reports the launcher as its own location, a file
        // entry reports the file.
        const fs::path entry_file = script.empty() ? path_from_utf8(exe) : script;
        const std::string source = bootstrap(
            script, entry_file, embedded, egg, egg_loader, egg_contents.cache_key,
            embedded_egg_backend(), crash_report, launcher_env);
        phase("bootstrap-prepare");
        int rc = run_simple(source.c_str());
        phase("application-run");
        int frc = finalize();
        finalize = nullptr;

        // The bootstrap re-raises an unhandled exception, which makes CPython
        // print the traceback to a stream that may not exist. The report file is
        // the reliable channel, and its presence is what distinguishes a crash
        // from an application that exited non-zero on purpose.
        if (fs::exists(crash_report)) {
            std::string report = read_text_file(crash_report);
            fs::remove(crash_report, ec);
            report_fatal(report.empty() ? "The application terminated with an unhandled exception" : report);
            return 1;
        }
        return rc ? (rc < 0 ? 1 : rc) : frc;
    } catch (const std::exception& e) {
        if (initialized && initialized() && finalize) finalize();
        report_fatal(std::string("Launcher error: ") + e.what());
        return 9;
    }
#endif
}
