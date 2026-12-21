// CPU static lighting. World-space samples cover both lightmap texels and prop
// vertices. Each sample gets two results: the moonlit night with its lamps, and an
// overcast day lit only by the sky. The game blends between them.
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
static RTCScene scene = nullptr;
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

// Day light reflected from other surfaces. A coarse field of overcast irradiance
// (six axis directions at each grid point) is looked up where a ray lands, so light
// coming in at a window spreads around the room. Points inside walls are skipped.
struct Field {
  const float *e;        // [ny][nz][nx][6][3], linear
  const unsigned char *ok;
  float x, y, z, step;
  int nx, ny, nz;
};
constexpr float albedo = .34f;
static V cube(const float *e, V m) {
  // Ambient cube: +x +y +z -x -y -z.
  V a = m.x > 0 ? V{e[0], e[1], e[2]} : V{e[9], e[10], e[11]};
  V b = m.y > 0 ? V{e[3], e[4], e[5]} : V{e[12], e[13], e[14]};
  V c = m.z > 0 ? V{e[6], e[7], e[8]} : V{e[15], e[16], e[17]};
  return a * (m.x * m.x) + b * (m.y * m.y) + c * (m.z * m.z);
}
static V outdoors(V m) { return V{.62f, .64f, .66f} * (.45f + .45f * std::max(0.f, m.y)); }
static V gather(const Field *f, V hit, V m) {
  V q = hit + m * .25f;
  float gx = (q.x - f->x) / f->step, gy = (q.y - f->y) / f->step,
        gz = (q.z - f->z) / f->step;
  int ix = int(floorf(gx)), iy = int(floorf(gy)), iz = int(floorf(gz));
  if (ix < 0 || iy < 0 || iz < 0 || ix + 1 >= f->nx || iy + 1 >= f->ny ||
      iz + 1 >= f->nz)
    return outdoors(m);
  float fx = gx - ix, fy = gy - iy, fz = gz - iz, total = 0;
  V sum{};
  for (int c = 0; c < 8; c++) {
    int x = ix + (c & 1), y = iy + (c >> 1 & 1), z = iz + (c >> 2 & 1);
    long k = (long(y) * f->nz + z) * f->nx + x;
    if (!f->ok[k])
      continue;
    // Only points on the open side of the surface. A thin wall must not pass
    // the next room's light through.
    V at{f->x + x * f->step, f->y + y * f->step, f->z + z * f->step};
    if ((at - hit).dot(m) <= .02f)
      continue;
    float w = (c & 1 ? fx : 1 - fx) * (c & 2 ? fy : 1 - fy) * (c & 4 ? fz : 1 - fz);
    sum = sum + cube(f->e + k * 18, m) * w;
    total += w;
  }
  return total > .02f ? sum * (1 / total) : outdoors(m);
}

extern "C" void prepare(int count, V *pts) {
  static RTCDevice device = rtcNewDevice(nullptr);
  if (scene)
    rtcReleaseScene(scene);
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
}

// The first `nday` lamps also burn by day. The rest are night-sky stand-ins at windows.
// `field` may be null: then the day has no reflected light. `inside` (optional) gets the
// share of rays that met the back of a surface, which marks points within solid walls.
// `adapt` lifts dim daylight the way eyes adjust indoors. The field itself is not adapted.
extern "C" void illuminate(int nl, Lamp *lights, int nday, int ns, Vertex *samples,
                           V *output, V *day, float *inside, int quality,
                           const Field *field, int adapt) {
  const auto grid = reflections(nl, lights);
  const auto lit = reflections(nday, lights);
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
    float ao = 0, sky = 0, overcast = 0, backs = 0;
    V bounce{};
    int steps = quality * 4;
    for (int k = 0; k < steps; k++) {
      V d = (n + random()).unit();
      RTCRayHit h{};
      h.ray = {p.x, p.y, p.z, .0015f, d.x, d.y, d.z, 0, 16, 0xffffffff, 0, 0};
      h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
      rtcIntersect1(scene, &h);
      bool hit = h.hit.geomID != RTC_INVALID_GEOMETRY_ID;
      if (!hit || h.ray.tfar > .18f + .68f * (k % 3))
        ao++;
      if (!hit) {
        if (d.y > 0) {
          sky++;
          // An overcast sky is about three times brighter overhead than at the horizon.
          overcast += (1 + 2 * d.y) / 3;
        } else {
          bounce = bounce + outdoors({0, 1, 0});
        }
        continue;
      }
      V m = V{h.hit.Ng_x, h.hit.Ng_y, h.hit.Ng_z}.unit();
      if (m.dot(d) > 0) {
        backs++;
        m = m * -1;
      }
      if (field)
        bounce = bounce + gather(field, p + d * h.ray.tfar, m);
    }
    ao /= steps;
    sky /= steps;
    overcast /= steps;
    if (inside)
      inside[i] = backs / steps;
    // Overcast day: cloud light from wherever the sky shows, light reflected off the
    // ground and the rooms, and a trace of fill so no corner is pitch black.
    V daylight = V{.86f, .9f, .97f} * (1.1f * overcast) +
                 bounce * (albedo / steps) +
                 V{.8f, .8f, .78f} * (.006f * ao * ao);
    if (adapt) {
      // About twice as bright in a dim room, barely changed outdoors.
      float level = (daylight.x + daylight.y + daylight.z) / 3;
      daylight = daylight * (1 + .05f / (level + .02f));
    }
    daylight = daylight + indirect(p, n, lit);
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
      V lamp = l.color * (fall * fall * cone * cos * (vis / quality) / (.48f + d2));
      light = light + lamp;
      if (j < nday)
        daylight = daylight + lamp;
    }
    output[i] = {sqrtf(light.x), sqrtf(light.y), sqrtf(light.z)};
    day[i] = {sqrtf(daylight.x), sqrtf(daylight.y), sqrtf(daylight.z)};
  }
}

// Height of the first rain shelter straight above each point of a grid, for the rain to
// stop at roofs, porches and canopies. Builds its own scene of the given triangles.
extern "C" void shelter(int count, V *pts, int nx, int nz, float x0, float z0,
                        float step, float *height) {
  auto device = rtcNewDevice(nullptr);
  auto own = rtcNewScene(device);
  auto g = rtcNewGeometry(device, RTC_GEOMETRY_TYPE_TRIANGLE);
  rtcSetSharedGeometryBuffer(g, RTC_BUFFER_TYPE_VERTEX, 0, RTC_FORMAT_FLOAT3,
                             pts, 0, sizeof(V), count * 3);
  unsigned *idx = (unsigned *)rtcSetNewGeometryBuffer(
      g, RTC_BUFFER_TYPE_INDEX, 0, RTC_FORMAT_UINT3, 12, count);
  for (int i = 0; i < count * 3; i++)
    idx[i] = i;
  rtcCommitGeometry(g);
  rtcAttachGeometry(own, g);
  rtcReleaseGeometry(g);
  rtcCommitScene(own);
#pragma omp parallel for schedule(dynamic, 64)
  for (int z = 0; z < nz; z++)
    for (int x = 0; x < nx; x++) {
      // Lowest of four rays across the cell: shelter only where cover spans the cell,
      // so rain still falls between the bars of a railing.
      float top = -1000;
      for (int s = 0; s < 4; s++) {
        float px = x0 + (x + .25f + .5f * (s & 1)) * step;
        float pz = z0 + (z + .25f + .5f * (s >> 1)) * step;
        RTCRayHit h{};
        h.ray = {px, 80, pz, 0, 0, -1, 0, 0, 200, 0xffffffff, 0, 0};
        h.hit.geomID = RTC_INVALID_GEOMETRY_ID;
        rtcIntersect1(own, &h);
        float y = h.hit.geomID == RTC_INVALID_GEOMETRY_ID ? -1000 : 80 - h.ray.tfar;
        top = s ? std::min(top, y) : y;
      }
      height[z * nx + x] = top;
    }
  rtcReleaseScene(own);
  rtcReleaseDevice(device);
}
