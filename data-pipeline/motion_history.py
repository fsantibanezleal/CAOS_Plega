"""Resolve retained geometric actions without retaining inference or tool prose.

This module performs checkpoint bookkeeping only. Resolved actions still require
independent simulator replay and the compiler's geometric admission checks.
"""
from copy import deepcopy

ACTION_TOOLS = frozenset({'fold', 'unfold', 'rotate', 'flip', 'add_vertex'})
PARAMETERS = frozenset({'edge', 'direction', 'target', 'angle', 'axis', 'position'})


def resolve_history(events):
    nodes, checkpoints = {}, {}
    node_geometry, checkpoint_geometry = {}, {}
    geometry = None
    actions = []
    opened = None
    next_id = 0
    finished = None

    def close():
        nonlocal opened
        if opened is not None:
            nodes[opened] = deepcopy(actions)
            node_geometry[opened] = deepcopy(geometry)
            opened = None

    def ensure_open():
        nonlocal opened, next_id
        if opened is None:
            opened = f'n{next_id}'
            next_id += 1

    def restore(frame):
        nonlocal actions, geometry
        if frame not in checkpoints:
            raise ValueError(f'Unavailable checkpoint {frame}')
        actions = deepcopy(checkpoints[frame])
        geometry = deepcopy(checkpoint_geometry.get(frame))

    for event in events:
        kind = event.get('event')
        if kind in {'step_rollback_reset', 'step_timeout', 'hallucination_reset'}:
            close()
            frame = event.get('checkpoint_frame', event.get('restored_frame'))
            if frame is not None:
                restore(frame)
        elif kind == 'checkpoint_duplication':
            frame = event.get('source_frame', event.get('duplicated_from_frame'))
            if frame not in checkpoints:
                raise ValueError(f'Unavailable duplicate checkpoint {frame}')
            checkpoints[event['duplicated_to_frame']] = deepcopy(checkpoints[frame])
            checkpoint_geometry[event['duplicated_to_frame']] = deepcopy(checkpoint_geometry.get(frame))
        elif kind == 'comparator_selection':
            # A comparator can select the current, not-yet-saved attempt.
            close()
            chosen = event['chosen_node']
            if chosen not in nodes:
                raise ValueError(f'Unavailable selected attempt {chosen}')
            actions = deepcopy(nodes[chosen])
            geometry = deepcopy(node_geometry.get(chosen))
            checkpoints[event['frame_index']] = deepcopy(actions)
            checkpoint_geometry[event['frame_index']] = deepcopy(geometry)
        elif kind == 'finish':
            finished = event
        elif kind == 'tool_call':
            tool, parameters, result = event['tool'], event['input'], event['output']
            # The upstream controller closes the old attempt before restore
            # dispatch, even if that restore subsequently fails.
            if tool == 'restore_checkpoint':
                close()
            if not isinstance(result, dict) or not result.get('success'):
                continue
            if tool == 'restore_checkpoint':
                restore(parameters['frame_n'])
            elif tool in ACTION_TOOLS:
                ensure_open()
                geometry = None
                actions.append({'function': tool, 'params': {
                    key: deepcopy(value) for key, value in parameters.items()
                    if key in PARAMETERS
                }})
            elif tool == 'ask_critic':
                ensure_open()
                geometry = deepcopy(result.get('result_state_json', geometry))
                nodes[opened] = deepcopy(actions)
                node_geometry[opened] = deepcopy(geometry)
            elif tool == 'get_current_state':
                geometry = deepcopy(result.get('geometry', geometry))
            elif tool == 'save_checkpoint':
                ensure_open()
                close()
                checkpoints[parameters['frame_n']] = deepcopy(actions)
                checkpoint_geometry[parameters['frame_n']] = deepcopy(geometry)

    if not finished or finished.get('stop_reason') != 'all_frames_solved':
        raise ValueError('Source has no complete construction history')
    frames = finished.get('checkpoints', [])
    if not frames or any(frame not in checkpoints for frame in frames):
        raise ValueError('Final history references an unavailable checkpoint')
    result = deepcopy(checkpoints[max(frames)])
    if not result:
        raise ValueError('Empty construction history')
    return {'actions': result, 'final_geometry': deepcopy(checkpoint_geometry.get(max(frames)))}


def resolve_actions(events):
    return resolve_history(events)['actions']
