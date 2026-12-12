/* SPDX-License-Identifier: GPL-2.0-or-later */
#pragma once

#include "BLI_function_ref.hh"

struct BlendHandle;

namespace blender {

/** Visit local linkable data-blocks in file order. Names are borrowed during the callback. */
void BLO_blendhandle_foreach_name(BlendHandle *handle,
                                 FunctionRef<void(short code, const char *name)> visit);

}  // namespace blender
