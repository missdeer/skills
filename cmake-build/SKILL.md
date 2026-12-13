---
name: cmake-build
description: Windows-only CMake wrappers for the C++ project — build, clean, and reconfigure the selected build tree via login-shell wrappers (`cmake-build`, `cmake-clean`, `cmake-reconfigure`). Use whenever the user asks to compile / build / rebuild the project, wipe the build directory, or reconfigure after editing `CMakeLists.txt`. Do NOT invoke `cmake` / `cmake --build` / `ninja` directly — always go through these wrappers.
---

# cmake-build

Windows 专用命令，都通过 `bash -lc` 触发 login shell 里的 wrapper。**不要**直接调 `cmake` / `cmake --build` / `ninja`。

## 构建目录与工具链

使用项目已有的构建目录，不要新建 `build/`。下文以 `cmake-msvc-build` 为例，使用其他工具链时将命令中的目录名换成对应的构建目录。

`cmake-build.ps1` 从传入路径开始逐级向上查找，停在第一个匹配 `cmake-.*-build`、`cmake-msvc-sln` 或 `cmake-build` 的目录，再按下表顺序选择首个匹配项。匹配不区分大小写，允许部分匹配。找不到目录或工具链时，脚本以退出码 1 结束。

| 构建目录名 | 工具链环境 | 调用脚本 |
| --- | --- | --- |
| `cmake-msvc-build`、`cmake-build` | MSVC | `cmake-build-msvc.ps1` |
| `cmake-msvc-sln` | MSVC（Visual Studio 解决方案） | `cmake-build-msvcproject.ps1` |
| `cmake-clang64-build` | MSYS2 CLANG64 + Clang | `cmake-build-clang64.ps1` |
| `cmake-mingw64-build` | MSYS2 MINGW64 + GCC | `cmake-build-mingw64.ps1` |
| `cmake-mingw64-clang-build` | MSYS2 MINGW64 + Clang | `cmake-build-mingw64.ps1` |
| `cmake-ucrt64-build` | MSYS2 UCRT64 + GCC | `cmake-build-ucrt64.ps1` |
| `cmake-ucrt64-clang-build` | MSYS2 UCRT64 + Clang | `cmake-build-ucrt64.ps1` |
| `cmake-oneapi-build` | Intel oneAPI | `cmake-build-intel-oneapi.ps1` |
| `cmake-clang-cl-build` | clang-cl（Visual Studio 环境） | `cmake-build-clang-cl.ps1` |

在 MINGW64 和 UCRT64 环境中，GCC 与 Clang 共用各自环境的构建脚本。`cmake-reconfigure` 根据目录名选择编译器，带 `-clang-build` 后缀的目录使用 `clang` 和 `clang++`，其余两种目录使用 `gcc` 和 `g++`。

## 编译

```bash
bash -lc "cmake-build cmake-msvc-build"
```

## 清理构建目录

```bash
bash -lc "cmake-clean cmake-msvc-build"
```

## 重新配置 CMake 项目

`CMakeLists.txt` 有修改时**必须**先跑：

```bash
bash -lc "cmake-reconfigure cmake-msvc-build"
```

典型顺序：改了 `CMakeLists.txt` → `cmake-reconfigure` → `cmake-build`；想彻底重来 → `cmake-clean` → `cmake-reconfigure` → `cmake-build`。
