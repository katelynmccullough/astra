"""Visual priority context, not observed damage or a new optimization demand."""
from math import radians, degrees, sin, cos, asin, atan2, pi
from facilities import ring_contains

RADIUS_KM = 2.0
CONTEXT = {'method': 'fixed_radius_visual_context', 'radius_km': RADIUS_KM,
           'affects_optimizer': False,
           'description': 'Shading shows approximate nearby priority context from user markers, clipped to their mapped geographic polygon. It is not observed damage, surveyed area, or additional assessment demand.'}

def containing_polygon(point, counties):
    for county in counties:
        g = county['geometry']
        polys = [g['coordinates']] if g['type'] == 'Polygon' else g['coordinates']
        for poly in polys:
            if ring_contains(point['lon'], point['lat'], poly[0]) and not any(ring_contains(point['lon'], point['lat'], h) for h in poly[1:]):
                return poly
    return None

def buffer_ring(point, radius_km=RADIUS_KM, segments=48):
    lat, lon = radians(point['lat']), radians(point['lon'])
    d = radius_km / 6371.0
    result = []
    for i in range(segments):
        b = 2*pi*i/segments
        y = asin(sin(lat)*cos(d) + cos(lat)*sin(d)*cos(b))
        x = lon + atan2(sin(b)*sin(d)*cos(lat), cos(d)-sin(lat)*sin(y))
        result.append([degrees(x), degrees(y)])
    return result + [result[0]]
