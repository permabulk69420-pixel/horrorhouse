// CPU static lighting. World-space samples cover both lightmap texels and prop
// vertices.
#include <algorithm>
#include <array>
#include <cmath>
#include <embree4/rtcore.h>
#include <map>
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
  float radius, range, focus;
  V axis;

  float beam(V direction) const {
    float c = std::clamp(.12f + axis.dot(direction), 0.f, 1.f);
    return 1 - focus * (1 - c * c);
  }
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
// Approximate one diffuse reflection with virtual emitters at the first
// surfaces hit by a uniform distribution of rays from each light. The same
// emitters shade the furniture and the walls, with no runtime lighting pass.
struct Bounce {
  V pos, n, flux;
  float area;
};
using Cell = std::array<int, 3>;
constexpr float reach = 5.5f;
static Cell cell(V p) {
  return {int(floorf(p.x / reach)), int(floorf(p.y / reach)),
          int(floorf(p.z / reach))};
}
static std::map<Cell, std::vector<Bounce>> reflections(int nl,
                                                       const Lamp *lights) {
  std::map<Cell, std::vector<Bounce>> grid;
  constexpr int rays = 24;
  constexpr float reflectance = .24f;
  for (int i = 0; i < nl; ++i) {
    const Lamp &l = lights[i];
    for (int j = 0; j < rays; ++j) {
      float y = (j + .5f) * (2.f / rays) - 1;
      float r = sqrtf(1 - y * y), a = (j + .31f * i) * 2.39996323f;
      V d{r * cosf(a), y, r * sinf(a)};
      float cone = l.beam(d);
      if (cone < .025f)
        continue;
      RTCRayHit h{};
      h.ray = {l.pos.x, l.pos.y, l.pos.z, .0015f,     d.x, d.y,
               d.z,     0,       l.range, 0xffffffff, 0,   0};
      h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
      rtcIntersect1(scene, &h);
      if (h.hit.geomID == RTC_INVALID_GEOMETRY_ID)
        continue;
      float t = h.ray.tfar;
      V n = V{h.hit.Ng_x, h.hit.Ng_y, h.hit.Ng_z}.unit();
      if (n.dot(d) > 0)
        n = n * -1;
      V p = l.pos + d * t + n * .013f;
      float fall = 1 - t / l.range;
      // Each ray covers 4*pi/rays steradians. The patch grows with distance.
      float amount = (4 * reflectance / rays) * cone * fall * fall * t * t /
                     (.48f + t * t);
      V flux = l.color * amount;
      if (std::max({flux.x, flux.y, flux.z}) < .002f)
        continue;
      Cell c = cell(p);
      for (int x = c[0] - 1; x <= c[0] + 1; ++x)
        for (int y = c[1] - 1; y <= c[1] + 1; ++y)
          for (int z = c[2] - 1; z <= c[2] + 1; ++z)
            grid[{x, y, z}].push_back({p, n, flux, .62f + 4.f * t * t / rays});
    }
  }
  return grid;
}
static V indirect(V p, V n, const std::map<Cell, std::vector<Bounce>> &grid) {
  V sum{};
  auto it = grid.find(cell(p));
  if (it == grid.end())
    return sum;
  for (const auto &b : it->second) {
    V v = b.pos - p;
    float d2 = v.dot(v);
    if (d2 >= reach * reach || d2 < .0001f)
      continue;
    float from = -v.dot(b.n), to = v.dot(n);
    if (from <= 0 || to <= 0)
      continue;
    float fade = 1 - d2 / (reach * reach);
    float weight = fade * fade * from * to / (d2 * (d2 + b.area));
    if (weight > .0005f && !blocked(p, v, .999f))
      sum = sum + b.flux * weight;
  }
  return sum;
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
  const auto grid = reflections(nl, lights);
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
    V light = V{.0046f, .0082f, .0155f} * (.04f + .96f * ao * ao) +
              V{.006f, .012f, .024f} * sky + indirect(p, n, grid);
    float sun = moon.dot(n);
    if (sun > 0) {
      int vis = 0;
      for (int k = 0; k < quality; k++)
        if (!blocked(p, moon + random() * .012f, 55))
          vis++;
      light = light + V{.052f, .112f, .216f} * (sun * vis / quality);
    }
    for (int j = 0; j < nl; j++) {
      Lamp l = lights[j];
      V diff = l.pos - p;
      float d2 = diff.dot(diff);
      if (d2 >= l.range * l.range)
        continue;
      float d = sqrtf(d2 + .00001f), fall = 1 - d / l.range;
      float cos = diff.dot(n) / d;
      if (cos <= 0)
        continue;
      float cone = l.beam(diff * (-1 / d));
      if (cone == 0)
        continue;
      float vis = 0;
      for (int k = 0; k < quality; k++) {
        V dir = diff + random() * l.radius;
        if (!blocked(p, dir, 1 - std::min(.75f, l.radius / d)))
          vis++;
      }
      light = light + l.color * (fall * fall * cone * cos * (vis / quality) /
                                 (.48f + d2));
    }
    output[i] = {sqrtf(light.x), sqrtf(light.y), sqrtf(light.z)};
  }
  rtcReleaseScene(scene);
  rtcReleaseDevice(device);
}
