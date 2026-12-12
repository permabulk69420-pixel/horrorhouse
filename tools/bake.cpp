// CPU static lighting. World-space samples cover both lightmap texels and prop
// vertices.
#include <algorithm>
#include <cmath>
#include <embree4/rtcore.h>
#include <vector>
struct V {
  float x, y, z;
  V operator+(V a) const { return {x + a.x, y + a.y, z + a.z}; }
  V operator-(V a) const { return {x - a.x, y - a.y, z - a.z}; }
  V operator*(float a) const { return {x * a, y * a, z * a}; }
  float dot(V a) const { return x * a.x + y * a.y + z * a.z; }
  V unit() const { return *this * (1 / sqrtf(std::max(dot(*this), 1e-12f))); }
};
struct Lamp {
  V pos, color;
  float radius, range, downlight;
};
struct Vertex {
  V pos, n;
};
static RTCScene scene;
static bool blocked(V p, V d, float dist) {
  RTCRay ray{p.x, p.y, p.z, .0015f, d.x, d.y, d.z, 0, dist, 0xffffffff, 0, 0};
  rtcOccluded1(scene, &ray);
  return ray.tfar < 0;
}
extern "C" void illuminate(int count, V *pts, int nl, Lamp *lights, int ns,
                           Vertex *samples, V *output, int quality) {
  auto device = rtcNewDevice(nullptr);
  scene = rtcNewScene(device);
  auto g = rtcNewGeometry(device, RTC_GEOMETRY_TYPE_TRIANGLE);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3,
                             pts, 0, sizeof(V), count * 3);
  unsigned *idx = (unsigned *)rtcSetNewGeometryBuffer(
      g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, count);
  for (int i = 0; i < count * 3; i++)
    idx[i] = i;
  rtcCommitGeometry(g);
  rtcAttachGeometry(scene, g);
  rtcReleaseGeometry(g);
  rtcCommitScene(scene);
  std::vector<V> sphere;
  for (int i = 0; i < 512; i++) {
    float y = (i + .5f) / 256 - 1, r = sqrtf(1 - y * y), a = i * 2.39996323f;
    sphere.push_back({r * cosf(a), y, r * sinf(a)});
  }
  const V moon = V{.133f, .639f, -.936f}.unit();
#pragma omp parallel for schedule(dynamic, 512)
  for (int i = 0; i < ns; i++) {
    V n = samples[i].n, p = samples[i].pos + n * .009f;
    unsigned seed = i * 747796405u + 2891336453u;
    auto random = [&]() {
      seed = seed * 1664525u + 1013904223u;
      return sphere[seed >> 23];
    };
    float ao = 0, sky = 0;
    int steps = quality * 4;
    for (int k = 0; k < steps; k++) {
      V d = (n + random()).unit();
      if (!blocked(p, d, .18f + .68f * (k % 3))) {
        ao++;
        if (d.y > 0 && !blocked(p, d, 16))
          sky++;
      }
    }
    ao /= steps;
    sky /= steps;
    V light = V{.00032f, .00061f, .00112f} * (.08f + .92f * ao) +
              V{.003f, .007f, .016f} * sky;
    float sun = moon.dot(n);
    if (sun > 0) {
      int vis = 0;
      for (int k = 0; k < quality; k++)
        if (!blocked(p, moon + random() * .012f, 55))
          vis++;
      light = light + V{.052f,.112f,.216f} * (sun * vis / quality);
    }
    for (int j = 0; j < nl; j++) {
      Lamp l = lights[j];
      V diff = l.pos - p;
      float d2 = diff.dot(diff);
      if (d2 >= l.range * l.range)
        continue;
      float d = sqrtf(d2 + .00001f), fall = 1 - d / l.range;
      float cos = diff.dot(n) / d;
      if (cos < -.35f)
        continue;
      float vis = 0;
      if (cos > 0) {
        for (int k = 0; k < quality; k++) {
          V dir = diff + random() * l.radius;
          if (!blocked(p, dir, 1 - std::min(.75f, l.radius / d)))
            vis++;
        }
      }
      // Shade the ceilings over pendants and tighten the pool below each shade.
      float focus = std::clamp(.12f + diff.y / d, 0.f, 1.f);
      float cone = 1 - l.downlight * (1 - focus * focus);
      // Keep a little bounce at the edge of the direct pool, fading faster in deep shadow.
      // Limit bounce to visible sources. No light through the partition behind a lamp.
      float fill = (.012f + .009f * cos) * ao * fall * (vis / quality);
      light = light + l.color * (fall * fall * cone *
                                 (std::max(0.f, cos) * vis / quality + fill) /
                                 (.48f + d2));
    }
    output[i] = {sqrtf(light.x), sqrtf(light.y), sqrtf(light.z)};
  }
  rtcReleaseScene(scene);
  rtcReleaseDevice(device);
}
