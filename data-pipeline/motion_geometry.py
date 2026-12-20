"""Explicit source serialization profiles; simulator mathematics stay unchanged."""
import json
import math

PROFILES = ('recorded', 'float64')


def export_state(simulator, profile='recorded'):
    if profile not in PROFILES:
        raise ValueError('Unknown coordinate precision profile')
    state = json.loads(json.dumps(simulator.export()))
    if profile == 'float64':
        vertices = {str(key): [float(value) for value in vertex.pos]
                    for key, vertex in simulator.vertices.items()}
        if vertices.keys() != state['vertices'].keys():
            raise ValueError('Simulator vertex identity mismatch')
        if any(len(point) != 2 or not all(math.isfinite(value) for value in point)
               for point in vertices.values()):
            raise ValueError('Invalid simulator coordinates')
        state['vertices'] = vertices
    return state
