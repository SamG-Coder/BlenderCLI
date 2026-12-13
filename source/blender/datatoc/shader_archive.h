/* SPDX-License-Identifier: GPL-2.0-or-later */
#pragma once

#include <stddef.h>

/* The build tool and the runtime share this C layout. Paths are build inputs only.
 * Offsets address NUL-terminated source strings in a single Zstandard frame. */
typedef struct ShaderSourceArchive {
  const unsigned char *data;
  size_t size;
  size_t unpacked_size;
} ShaderSourceArchive;

typedef struct ShaderSourceEntry {
  const ShaderSourceArchive *archive;
  size_t offset;
} ShaderSourceEntry;
