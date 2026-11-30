"""Explicit, opt-in dual-key watch cards. No new HA entities or arbitrary service calls."""
NONE = '__none__'


def pairable(entity, attributes):
    if not isinstance(entity, str):
        return False
    domain = entity.partition('.')[0]
    if domain == 'switch':
        return True
    if domain != 'light':
        return False
    modes = attributes.get('supported_color_modes') or ()
    return set(modes) == {'onoff'}


def configured_pairs(options, eligible):
    """Every channel must be explicitly authorized. Stable ordering, no overlaps."""
    eligible = set(eligible)
    controls = list(dict.fromkeys(options.get('controls', [])))
    cards = options.get('cards', {})
    result, used = {}, set()
    for anchor in controls:
        other = cards.get(anchor, {}).get('pair_with')
        if (isinstance(other, str) and anchor != other and anchor in eligible
                and other in eligible and other in controls
                and anchor not in used and other not in used):
            result[anchor] = other
            used.update((anchor, other))
    return result


def choices_for(anchor, options, eligible):
    eligible = set(eligible)
    if anchor not in eligible or anchor not in options.get('controls', []):
        return []
    pairs = configured_pairs(options, eligible)
    if anchor in pairs.values():
        return []
    used = {member for left, right in pairs.items() if left != anchor for member in (left, right)}
    return [entity for entity in options.get('controls', [])
            if entity != anchor and entity in eligible and entity not in used]


def group_cards(items, options):
    items = [dict(item) for item in items]
    eligible = {item['id'] for item in items if item.pop('_pairable', False)}
    lookup = {item['id']: item for item in items}
    pairs = configured_pairs(options, eligible)
    hidden = set(pairs.values())
    result = []
    for item in items:
        entity = item['id']
        if entity in hidden:
            continue
        if entity in pairs:
            other = lookup[pairs[entity]]
            channels = [{'id': member['id'], 'state': member['state'] if member['state'] in ('on', 'off') else 'unavailable'} for member in (item, other)]
            states = [member['state'] for member in channels]
            item.update(state='on' if 'on' in states else 'off' if states == ['off','off'] else 'unavailable',
                        control=False, extended=True, capabilities={'kind': 'pair', 'channels': channels},
                        home=bool(item.get('home') or other.get('home')),
                        favorite=bool(item.get('favorite') or other.get('favorite')))
            item.pop('dimmable', None)
            item.pop('brightness', None)
        result.append(item)
    return result


def channel_target(items, controls, body):
    """Map only a currently visible, explicitly configured key to a member."""
    if not isinstance(body, dict) or set(body) != {'entity','action','value'} or body.get('action') != 'set_channel':
        return None
    value = body.get('value')
    if not isinstance(value, list) or len(value) != 2 or type(value[0]) is not int or value[0] not in (0,1) or value[1] not in ('on','off'):
        return None
    anchor = body.get('entity')
    if not isinstance(anchor, str) or anchor not in controls:
        return None
    for item in items:
        if item.get('id') != anchor:
            continue
        caps = item.get('capabilities') or {}
        channels = caps.get('channels')
        if caps.get('kind') != 'pair' or not isinstance(channels,list) or len(channels)!=2:
            return None
        member = channels[value[0]]
        entity = member.get('id')
        if entity not in controls or member.get('state') not in ('on','off'):
            return None
        return entity, 'turn_' + value[1]
    return None
