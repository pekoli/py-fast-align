cmake_minimum_required(VERSION 3.15 FATAL_ERROR)
project(fast_align VERSION 1.0.0 LANGUAGES CXX)

set(CMAKE_MODULE_PATH ${PROJECT_SOURCE_DIR}/cmake)
set(CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} -Wall -std=c++11 -O3 -g")
include_directories(${CMAKE_CURRENT_SOURCE_DIR})

find_package(SparseHash)
if(SPARSEHASH_FOUND)
  add_definitions(-DHAVE_SPARSEHASH)
endif(SPARSEHASH_FOUND)

find_package(OpenMP QUIET)
if (OPENMP_FOUND)
  set (CMAKE_CXX_FLAGS "${CMAKE_CXX_FLAGS} ${OpenMP_CXX_FLAGS}")
endif(OPENMP_FOUND)

add_executable(fast_align src/fast_align.cc src/ttables.cc)
add_executable(atools src/alignment_io.cc src/atools.cc)

if(NOT DEFINED SKBUILD)
  configure_file(python/fast_align/force_align.py force_align.py COPYONLY)
endif()

if(DEFINED SKBUILD)
  install(TARGETS fast_align atools RUNTIME DESTINATION "${SKBUILD_SCRIPTS_DIR}")
else()
  include(GNUInstallDirs)
  install(TARGETS fast_align atools RUNTIME DESTINATION ${CMAKE_INSTALL_BINDIR})
endif()
