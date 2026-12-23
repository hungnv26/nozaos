# nozaos-webapp: shows one web site in a window of its own, as if it were an
# installed app. README.md says what it does and how it is built.
cmake_minimum_required(VERSION 3.22)
project(nozaos-webapp VERSION 1.0 LANGUAGES CXX)

find_package(ECM 6.0 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

find_package(Qt6 REQUIRED COMPONENTS Core Gui Widgets Network DBus WebEngineWidgets)
find_package(KF6 REQUIRED COMPONENTS I18n)
# The list of public suffixes ("com.vn", "co.uk"), to tell which addresses
# belong to the same site.
find_package(PkgConfig REQUIRED)
pkg_check_modules(PSL REQUIRED IMPORTED_TARGET libpsl)

set(CMAKE_AUTOMOC ON)

add_executable(nozaos-webapp
    main.cpp
    notifier.cpp
    site.cpp
    window.cpp
)
target_compile_definitions(nozaos-webapp PRIVATE
    NOZAOS_WEBAPP_VERSION="${PROJECT_VERSION}"
)
target_link_libraries(nozaos-webapp PRIVATE
    Qt6::Core
    Qt6::Gui
    Qt6::Widgets
    Qt6::Network
    Qt6::DBus
    Qt6::WebEngineWidgets
    KF6::I18n
    PkgConfig::PSL
)

install(TARGETS nozaos-webapp ${KDE_INSTALL_TARGETS_DEFAULT_ARGS})
