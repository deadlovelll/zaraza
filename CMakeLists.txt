cmake_minimum_required(VERSION 3.20)

project(faster_profanity LANGUAGES C CXX)

option(FASTER_PROFANITY_BUILD_TESTS "Build the unit tests with the vendored googletest" OFF)

option(ZARAZA_FILES "Build the optional zaraza-files extension for text, Office and PDF files" OFF)

set(CMAKE_CXX_STANDARD 20)
set(CMAKE_CXX_STANDARD_REQUIRED ON)
set(CMAKE_CXX_EXTENSIONS OFF)
set(CMAKE_POSITION_INDEPENDENT_CODE ON)

set(CMAKE_EXPORT_COMPILE_COMMANDS ON)

if(MSVC)
    add_compile_options(/utf-8)
endif()

# LTO: lets the compiler inline functions across .cpp files, including utf8proc
include(CheckIPOSupported)
check_ipo_supported(RESULT ipo_supported)
if(ipo_supported)
    set(CMAKE_INTERPROCEDURAL_OPTIMIZATION ON)
endif()

set(WORD_LISTS
    ${CMAKE_SOURCE_DIR}/src/data/en/profanity_words/profanity_wordslist.txt
    ${CMAKE_SOURCE_DIR}/src/data/en/profanity_words/ambiguous_wordslist.txt
    ${CMAKE_SOURCE_DIR}/src/data/en/profanity_words/context_wordslist.txt
    ${CMAKE_SOURCE_DIR}/src/data/en/profanity_words/edge_wordslist.txt
    ${CMAKE_SOURCE_DIR}/src/data/en/profanity_words/variant_wordslist.txt
    ${CMAKE_SOURCE_DIR}/src/data/en/profanity_words/glue_wordslist.txt
    ${CMAKE_SOURCE_DIR}/src/data/en/profanity_words/substitutions.txt
)
file(COPY ${WORD_LISTS} DESTINATION ${CMAKE_BINARY_DIR}/faster_profanity_data/en)

add_library(utf8proc STATIC
    third_party/utf8proc/utf8proc.c
)

target_include_directories(utf8proc
    PUBLIC
        ${PROJECT_SOURCE_DIR}/third_party/utf8proc
)

target_compile_definitions(utf8proc
    PUBLIC
        UTF8PROC_STATIC
)

find_package(Threads REQUIRED)

add_library(taskflow INTERFACE)

target_include_directories(taskflow
    INTERFACE
        ${PROJECT_SOURCE_DIR}/third_party/taskflow
)

target_link_libraries(taskflow
    INTERFACE
        Threads::Threads
)

set(table_header "${CMAKE_CURRENT_BINARY_DIR}/normalization_table.hpp")
if(DEFINED NORMALIZATION_TABLE)
    configure_file("${NORMALIZATION_TABLE}" "${table_header}" COPYONLY)
else()
    add_executable(make_normalization_table
        tools/normalization_table.cpp
        src/char_classifier/char_classifier.cpp
        src/diacritics_stripper/diacritics_stripper.cpp
        src/confusables_mapper/confusables_mapper.cpp
    )
    target_include_directories(make_normalization_table PRIVATE include)
    target_link_libraries(make_normalization_table PRIVATE utf8proc)
    add_custom_command(OUTPUT "${table_header}"
        COMMAND make_normalization_table "${table_header}"
        DEPENDS make_normalization_table VERBATIM)
endif()

add_library(faster_profanity_lib
    "${table_header}"
    src/profane_detector/profane_detector.cpp
    src/profane_finder/profane_finder.cpp
    src/swear_word_hider/swear_word_hider.cpp
    src/deobfuscator/deobfuscator.cpp
    src/censor_words_loader/censor_words_loader.cpp
    src/trie_loader/trie_loader.cpp
    src/word_filter/word_filter.cpp
    src/tokenizer/tokenizer.cpp
    src/unicode_normalizer/unicode_normalizer.cpp
    src/diacritics_stripper/diacritics_stripper.cpp
    src/char_classifier/char_classifier.cpp
    src/confusables_mapper/confusables_mapper.cpp
)

target_include_directories(faster_profanity_lib
    PUBLIC
        ${PROJECT_SOURCE_DIR}/include
    PRIVATE
        "${CMAKE_CURRENT_BINARY_DIR}"
)

if(WIN32)
    target_compile_definitions(faster_profanity_lib PUBLIC NOMINMAX)
endif()

target_link_libraries(faster_profanity_lib PUBLIC taskflow PRIVATE utf8proc)

set(PYBIND11_FINDPYTHON NEW CACHE STRING "")
add_subdirectory(third_party/pybind11)

pybind11_add_module(zaraza src/py_main.cpp)
target_link_libraries(zaraza PRIVATE faster_profanity_lib)

# Only the base wheel owns the Python entry point and dictionaries.
if(ZARAZA_FILES)
    set(module_name _zaraza_files)
    include(cmake/files.cmake)
else()
    set(module_name _zaraza)
    install(FILES src/zaraza.py DESTINATION .)
    install(FILES ${WORD_LISTS} DESTINATION faster_profanity_data/en)
endif()
set_target_properties(zaraza PROPERTIES OUTPUT_NAME ${module_name})
target_compile_definitions(zaraza PRIVATE ZARAZA_MODULE=${module_name})
install(TARGETS zaraza LIBRARY DESTINATION .)

# A local build uses the selected extension even if a previous build left the other one here.
file(GENERATE OUTPUT "${CMAKE_BINARY_DIR}/zaraza.py" CONTENT "from ${module_name} import ProfaneDetector\n")

if(FASTER_PROFANITY_BUILD_TESTS)
    set(BUILD_GMOCK OFF)
    set(INSTALL_GTEST OFF)
    set(gtest_force_shared_crt ON)
    add_subdirectory(third_party/googletest)
    enable_testing()
    add_subdirectory(tests)
endif()