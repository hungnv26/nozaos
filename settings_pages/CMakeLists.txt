# The pages NozaOS adds to the Settings app. Each folder is one page: a few
# lines of C++ that register it with Settings, and the page itself in
# ui/main.qml. Built by the Containerfile's "pages" stage; README.md says how
# to build them by hand.
cmake_minimum_required(VERSION 3.22)
project(nozaos-settings-pages VERSION 1.0 LANGUAGES CXX)

find_package(ECM 6.0 REQUIRED NO_MODULE)
set(CMAKE_MODULE_PATH ${ECM_MODULE_PATH})

include(KDEInstallDirs)
include(KDECMakeSettings)
include(KDECompilerSettings NO_POLICY_SCOPE)

find_package(Qt6 REQUIRED COMPONENTS Core Qml Quick)
find_package(KF6 REQUIRED COMPONENTS CoreAddons KCMUtils)

add_subdirectory(accounts)
add_subdirectory(ai)
add_subdirectory(gaming)
add_subdirectory(language)
add_subdirectory(look)
add_subdirectory(security)
add_subdirectory(taskbar)
add_subdirectory(update)
add_subdirectory(windowsapps)
