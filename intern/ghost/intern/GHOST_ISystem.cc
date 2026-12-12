// Modified for BlenderCLI, 2026-12-12 to 2026-12-13. See DISTRIBUTION.md.
/* SPDX-FileCopyrightText: 2001-2002 NaN Holding BV. All rights reserved.
 *
 * SPDX-License-Identifier: GPL-2.0-or-later */

/** \file
 * \ingroup GHOST
 */

/**
 * Copyright (C) 2001 NaN Technologies B.V.
 */

#include "GHOST_ISystem.hh"
#include "GHOST_SystemHeadless.hh"

#include "CLG_log.h"

static CLG_LogRef LOG = {"ghost.system"};

GHOST_ISystem *GHOST_ISystem::system_ = nullptr;
const char *GHOST_ISystem::system_backend_id_ = nullptr;

GHOST_TBacktraceFn GHOST_ISystem::backtrace_fn_ = nullptr;

bool GHOST_ISystem::use_window_frame_ = true;

GHOST_TSuccess GHOST_ISystem::createSystem(bool /*verbose*/, bool /*background*/)
{
  return createSystemBackground();
}

GHOST_TSuccess GHOST_ISystem::createSystemBackground()
{
  GHOST_TSuccess success;
  if (!system_) {
    system_backend_id_ = "HEADLESS";
    CLOG_INFO(&LOG, "Create headless system");
    system_ = new GHOST_SystemHeadless();
    success = system_ != nullptr ? GHOST_kSuccess : GHOST_kFailure;
  }
  else {
    success = GHOST_kFailure;
  }
  if (success) {
    success = system_->init();
  }
  return success;
}

GHOST_TSuccess GHOST_ISystem::disposeSystem()
{
  CLOG_DEBUG(&LOG, "Dispose system");
  GHOST_TSuccess success = GHOST_kSuccess;
  if (system_) {
    delete system_;
    system_ = nullptr;
  }
  else {
    success = GHOST_kFailure;
  }
  return success;
}

GHOST_ISystem *GHOST_ISystem::getSystem()
{
  return system_;
}

const char *GHOST_ISystem::getSystemBackend()
{
  return system_backend_id_;
}

GHOST_TBacktraceFn GHOST_ISystem::getBacktraceFn()
{
  return GHOST_ISystem::backtrace_fn_;
}

void GHOST_ISystem::setBacktraceFn(GHOST_TBacktraceFn backtrace_fn)
{
  GHOST_ISystem::backtrace_fn_ = backtrace_fn;
}

bool GHOST_ISystem::getUseWindowFrame()
{
  return GHOST_ISystem::use_window_frame_;
}

void GHOST_ISystem::setUseWindowFrame(bool use_window_frame)
{
  GHOST_ISystem::use_window_frame_ = use_window_frame;
}
