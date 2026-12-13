# Modified for BlenderCLI, 2026-12-13. See DISTRIBUTION.md.
# SPDX-FileCopyrightText: 2023 Blender Authors
#
# SPDX-License-Identifier: GPL-2.0-or-later


# -----------------------------------------------------------------------------
# Build `datatoc` executable.
set(SRC
  datatoc.cc
)

# `SRC_DNA_INC` is defined in the parent directory.
add_executable(datatoc ${SRC})
optimize_debug_target(datatoc)

add_executable(shader_pack shader_pack.cc)
target_link_libraries(shader_pack PRIVATE bf::dependencies::zstd bf::dependencies::pthreads)
optimize_debug_target(shader_pack)
