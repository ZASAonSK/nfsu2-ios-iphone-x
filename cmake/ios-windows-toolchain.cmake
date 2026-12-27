# CMake toolchain for cross-compiling the iOS app on Windows with LLVM/lld
# and an xcross Darwin SDK. Override the defaults with environment variables:
#   LLVM_BIN           directory with clang.exe, llvm-ar.exe, llvm-ranlib.exe
#   XCROSS_DARWIN_SDK  path to the iPhoneOS.sdk inside the xcross bundle
set(CMAKE_SYSTEM_NAME iOS)
set(CMAKE_SYSTEM_PROCESSOR aarch64)

set(_nfsu2_llvm_bin "C:/Program Files/LLVM/bin")
if(DEFINED ENV{LLVM_BIN})
    file(TO_CMAKE_PATH "$ENV{LLVM_BIN}" _nfsu2_llvm_bin)
endif()

set(_nfsu2_ios_sdk
    "$ENV{APPDATA}/xcross/swift-sdks/xcross-darwin.artifactbundle/Developer/Platforms/iPhoneOS.platform/Developer/SDKs/iPhoneOS27.3.sdk")
if(DEFINED ENV{XCROSS_DARWIN_SDK})
    file(TO_CMAKE_PATH "$ENV{XCROSS_DARWIN_SDK}" _nfsu2_ios_sdk)
endif()
if(NOT EXISTS "${_nfsu2_ios_sdk}")
    message(FATAL_ERROR "iOS SDK not found: ${_nfsu2_ios_sdk}. "
                        "Set XCROSS_DARWIN_SDK to your iPhoneOS.sdk directory.")
endif()

set(CMAKE_C_COMPILER "${_nfsu2_llvm_bin}/clang.exe")
set(CMAKE_CXX_COMPILER "${_nfsu2_llvm_bin}/clang++.exe")
set(CMAKE_OBJC_COMPILER "${_nfsu2_llvm_bin}/clang.exe")

set(CMAKE_C_COMPILER_TARGET arm64-apple-ios16.0)
set(CMAKE_CXX_COMPILER_TARGET arm64-apple-ios16.0)
set(CMAKE_OBJC_COMPILER_TARGET arm64-apple-ios16.0)

set(CMAKE_OSX_SYSROOT "${_nfsu2_ios_sdk}")
set(CMAKE_OSX_ARCHITECTURES arm64)
set(CMAKE_OSX_DEPLOYMENT_TARGET 16.0)

set(CMAKE_AR "${_nfsu2_llvm_bin}/llvm-ar.exe")
set(CMAKE_RANLIB "${_nfsu2_llvm_bin}/llvm-ranlib.exe")

set(CMAKE_EXE_LINKER_FLAGS_INIT "-fuse-ld=lld")
set(CMAKE_SHARED_LINKER_FLAGS_INIT "-fuse-ld=lld")
set(CMAKE_MODULE_LINKER_FLAGS_INIT "-fuse-ld=lld")

set(CMAKE_TRY_COMPILE_TARGET_TYPE STATIC_LIBRARY)

set(CMAKE_FIND_ROOT_PATH_MODE_PROGRAM NEVER)
set(CMAKE_FIND_ROOT_PATH_MODE_LIBRARY ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_INCLUDE ONLY)
set(CMAKE_FIND_ROOT_PATH_MODE_PACKAGE ONLY)

# CMake workaround for Windows iOS cross-compilation.
# Static libraries do not require install_name_tool.
set(CMAKE_INSTALL_NAME_TOOL
    "${_nfsu2_llvm_bin}/llvm-objcopy.exe"
    CACHE FILEPATH "Placeholder; not used for static builds")
