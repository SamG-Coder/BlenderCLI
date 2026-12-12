// Modified for BlenderCLR, 2026-12-12 to 2026-12-13. See DISTRIBUTION.md.
/* SPDX-FileCopyrightText: 2007 Blender Authors
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup wm
 *
 * Project image access for project operators.
 */
#include <cstring>

#include "DNA_screen_types.h"
#include "DNA_userdef_types.h"
#include "DNA_windowmanager_types.h"

#include "BLI_listbase.hh"
#include "BLI_math_base_c.hh"
#include "BLI_path_utils.hh"
#include "BLI_utildefines.hh"

#include "BKE_appdir.hh"
#include "BKE_blender_project.hh"
#include "BKE_blender_version.h"
#include "BKE_context.hh"
#include "BKE_preferences.h"

#include "BLT_translation.hh"

#include "IMB_imbuf.hh"
#include "IMB_imbuf_types.hh"

#include "ED_datafiles.h"
#include "ED_screen.hh"

#include "RNA_access.hh"

#include "UI_interface.hh"
#include "UI_interface_icons.hh"
#include "UI_interface_layout.hh"
#include "UI_resources.hh"

#include "WM_api.hh"
#include "WM_types.hh"

#include "wm.hh"

namespace blender {

std::string WM_project_splash_image_filepath(const Main *bmain)
{
  return BKE_blender_project_read_callback(
      bmain, [](const bke::BlenderProject *project) -> std::string {
        if (project == nullptr || project->get_splash_image_path().is_empty()) {
          return "";
        }
        return BKE_blender_project_path_resolve(project->get_splash_image_path(), *project);
      });
}

ImBuf *WM_project_splash_image_load(const StringRefNull filepath,
                                    const int width,
                                    const bool add_logo)
{
  if (filepath.is_empty() || width <= 0) {
    return nullptr;
  }

  ImBuf *ibuf = IMB_load_image_from_filepath(filepath.c_str(), ImBufFlags::ByteData);
  if (ibuf == nullptr) {
    return nullptr;
  }

  /* Convert float to byte image buffer. */
  if (ibuf->byte_data() == nullptr) {
    IMB_byte_from_float(ibuf);
    IMB_free_float_pixels(ibuf);
  }
  if (ibuf->byte_data() == nullptr || ibuf->x <= 0 || ibuf->y <= 0) {
    IMB_freeImBuf(ibuf);
    return nullptr;
  }

  /* Add an alpha channel if missing. */
  ibuf->color_mode = ImColorMode::RGBA;
  ibuf->channels = 4;

  /* Crop to 2:1 around the center. */
  const int2 size(ibuf->x, ibuf->y);
  const int2 crop_size(std::min(size.x, size.y * 2), std::max(std::min(size.y, size.x / 2), 1));
  if (crop_size != size) {
    IMB_crop(ibuf, (size - crop_size) / 2, crop_size);
  }

  /* Scale to fit specified width. */
  const int height = std::max(width / 2, 1);
  if (width != ibuf->x || height != ibuf->y) {
    IMB_scale(ibuf, width, height, IMBScaleFilter::Box, false);
  }

  UNUSED_VARS(add_logo);

  return ibuf;
}

}  // namespace blender
