/* SPDX-License-Identifier: GPL-2.0-or-later */

#pragma once

/** \file
 * \ingroup bli
 *
 * Compact displacement fields for points in a common Cartesian frame.
 * Coefficients for a Wendland field are solved by the caller. With a rigid core,
 * each coefficient is a translation and the core balls must be disjoint.
 */

#include "BLI_math_vector.hh"
#include "BLI_span.hh"

namespace blender::math {

struct RadialField {
  Span<double3> centers;
  Span<double3> coefficients;
  double radius;
  double core_radius = 0;

  /** Evaluate the deformed position and optionally the rows of its spatial Jacobian. */
  double3 evaluate(const double3 &point, double3 *jacobian = nullptr) const
  {
    BLI_assert(centers.size() == coefficients.size());
    BLI_assert(radius > core_radius && core_radius >= 0);
    double3 displacement(0.0);
    double3 gradient[3] = {};
    double normalization = 1.0;
    double3 normalization_gradient(0.0);
    for (const int64_t i : centers.index_range()) {
      const double3 delta = point - centers[i];
      const double d2 = math::length_squared(delta);
      if (d2 >= radius * radius) {
        continue;
      }
      const double d = std::sqrt(d2);
      double weight, slope;
      if (core_radius == 0.0) {
        const double u = d / radius;
        const double v = 1.0 - u;
        weight = v * v * v * v * (1.0 + 4.0 * u);
        slope = -20.0 * v * v * v / (radius * radius);
      }
      else {
        /* Normalized odds give a quintic ramp for an isolated handle. Overlapping
         * falloffs share influence without contaminating another handle's core. */
        const double t = (d - core_radius) / (radius - core_radius);
        if (t <= 1.0e-12) {
          if (jacobian) {
            jacobian[0] = double3(1, 0, 0);
            jacobian[1] = double3(0, 1, 0);
            jacobian[2] = double3(0, 0, 1);
          }
          return point + coefficients[i];
        }
        const double v = 1.0 - t;
        const double fade = t * t * t * (10.0 + t * (6.0 * t - 15.0));
        weight = v * v * v * (10.0 + v * (6.0 * v - 15.0)) / fade;
        slope = -30.0 * t * t * v * v / (d * (radius - core_radius) * fade * fade);
        normalization += weight;
        if (jacobian) {
          normalization_gradient += slope * delta;
        }
      }
      displacement += weight * coefficients[i];
      if (jacobian) {
        for (int axis = 0; axis < 3; axis++) {
          gradient[axis] += (slope * coefficients[i][axis]) * delta;
        }
      }
    }
    displacement /= normalization;
    if (jacobian) {
      for (int axis = 0; axis < 3; axis++) {
        jacobian[axis] = (gradient[axis] - displacement[axis] * normalization_gradient) /
                         normalization;
        jacobian[axis][axis] += 1.0;
      }
    }
    return point + displacement;
  }
};

}  // namespace blender::math
