kcmutils_add_qml_kcm(kcm_nozaos_accounts SOURCES page.cpp)
target_link_libraries(kcm_nozaos_accounts PRIVATE Qt6::Core KF6::CoreAddons KF6::KCMUtilsQuick)
