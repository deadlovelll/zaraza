file(GLOB_RECURSE TEST_SOURCES CONFIGURE_DEPENDS
    "${CMAKE_CURRENT_SOURCE_DIR}/*.cpp"
)

if(TEST_SOURCES)
    add_executable(word_finder_tests ${TEST_SOURCES})

    target_link_libraries(word_finder_tests
        PRIVATE
            faster_profanity_lib
            gtest_main
    )

    if(ZARAZA_FILES)
        target_link_libraries(word_finder_tests PRIVATE miniz)
    endif()

    if(WIN32 AND ZARAZA_FILES)
        add_custom_command(TARGET word_finder_tests POST_BUILD
            COMMAND ${CMAKE_COMMAND} -E copy_if_different $<TARGET_FILE:embedpdf> $<TARGET_FILE_DIR:word_finder_tests>
        )
    endif()

    include(GoogleTest)
    gtest_discover_tests(word_finder_tests NO_PRETTY_VALUES WORKING_DIRECTORY ${CMAKE_BINARY_DIR})
else()
    message(FATAL_ERROR "No test sources found in ${CMAKE_CURRENT_SOURCE_DIR}")
endif()