# nozaos-settings: the Settings app of NozaOS. It shows KDE's settings pages
# (and NozaOS's own) inside a window laid out as a sidebar of groups and a
# list of cards. README.md says what it does and how it is built.
cmake_minimum_required(VERSION 3.22)
project(nozaos-settings VERSION 1.0 LANGUAGES CXX)

find_package(ECM 6.0 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

find_package(Qt6 REQUIRED COMPONENTS Core Gui Widgets)
# KCMUtils loads the settings pages; DBusAddons keeps Settings to one window
# for each account; WindowSystem brings that window forward.
find_package(KF6 REQUIRED COMPONENTS Config CoreAddons DBusAddons I18n KCMUtils WindowSystem)

set(CMAKE_AUTOMOC ON)

add_executable(nozaos-settings
    cards.cpp
    catalogue.cpp
    main.cpp
    pageview.cpp
    texts.cpp
    window.cpp
)
target_compile_definitions(nozaos-settings PRIVATE
    NOZAOS_SETTINGS_VERSION="${PROJECT_VERSION}"
)
target_link_libraries(nozaos-settings PRIVATE
    Qt6::Core
    Qt6::Gui
    Qt6::Widgets
    KF6::ConfigCore
    KF6::CoreAddons
    KF6::DBusAddons
    KF6::I18n
    KF6::KCMUtils
    KF6::WindowSystem
)

install(TARGETS nozaos-settings ${KDE_INSTALL_TARGETS_DEFAULT_ARGS})
# The groups and cards it shows are not installed from here: they are in
# system_files/usr/share/nozaos/settings/groups.json, which the image build
# copies into place with the rest of system_files/.
