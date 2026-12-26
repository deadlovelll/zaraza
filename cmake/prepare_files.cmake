file(STRINGS pyproject.toml version_line REGEX "^version = ")
string(REGEX REPLACE [[^version = "([^"]+)"$]] "\\1" VERSION "${version_line}")
file(STRINGS pyproject.toml extra REGEX "^files = ")
if(NOT extra STREQUAL "files = [\"zaraza-files==${VERSION}\"]")
    message(FATAL_ERROR "The files extra must require zaraza-files==${VERSION}")
endif()

# Stage a self-contained second project so its sdist can be built outside the checkout.
set(dest "${CMAKE_CURRENT_BINARY_DIR}/build/files")
file(COPY CMakeLists.txt LICENSE README.md include src tests third_party tools cmake
     DESTINATION "${dest}" PATTERN "__pycache__" EXCLUDE)
configure_file(cmake/files.toml.in "${dest}/pyproject.toml" @ONLY)
