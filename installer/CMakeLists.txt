cmake_minimum_required(VERSION 3.21)

project(SlxSetup VERSION 1.0 LANGUAGES CXX RC)

set(CMAKE_CXX_STANDARD 17)
set(CMAKE_CXX_STANDARD_REQUIRED ON)

find_package(Qt6 REQUIRED COMPONENTS Core Gui Qml Quick QuickEffects)

qt_standard_project_setup()

qt_add_executable(SlxSetup WIN32
    main.cpp
    installer.cpp
    installer.h
    app.rc
)

qt_add_qml_module(SlxSetup
    URI SlxSetup
    VERSION 1.0
    # Must match the default QML import path, otherwise loadFromModule() only
    # resolves the module from a SlxSetup/ directory on disk and the installer
    # stops working as a single self-contained executable.
    RESOURCE_PREFIX "/qt/qml"
    QML_FILES Main.qml
    # The header logo is a PNG on purpose: Qt's ICO reader hands back the 16x16
    # entry when no size is requested, and QML then blew that up to 63 device
    # pixels, which is why the logo looked blurry.
    RESOURCES app.ico logo.png
)

target_link_libraries(SlxSetup PRIVATE
    Qt6::Core
    Qt6::Gui
    Qt6::Qml
    Qt6::Quick
    Qt6::QuickEffects
    ole32
    uuid
    shell32
    advapi32
)

set_target_properties(SlxSetup PROPERTIES
    WIN32_EXECUTABLE TRUE
    OUTPUT_NAME "SlxSetup"
)
