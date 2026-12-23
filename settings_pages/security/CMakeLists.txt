kcmutils_add_qml_kcm(kcm_nozaos_security SOURCES page.cpp)
target_link_libraries(kcm_nozaos_security PRIVATE Qt6::Core KF6::CoreAddons KF6::KCMUtilsQuick)
