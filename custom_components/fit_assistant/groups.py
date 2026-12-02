"""Presentation groups: stable anchor, ordered authorized members, live capabilities."""
from .pairs import pairable
from .extended import finite

FAMILIES = ('cover', 'climate', 'fan', 'light')


def family(entity, attrs):
    if pairable(entity, attrs):
        return 'pair'
    domain = entity.partition('.')[0]
    return domain if domain in FAMILIES else ''


def specs(options, families):
    controls = list(dict.fromkeys(options.get('controls', [])))
    cards = options.get('cards', {})
    out, used = {}, set()
    for anchor in controls:
        cfg = cards.get(anchor, {})
        other = cfg.get('group_members')
        if other is None:
            other = [cfg['pair_with']] if isinstance(cfg.get('pair_with'), str) else []
        if not isinstance(other, list) or not other or any(not isinstance(x, str) for x in other):
            continue
        members = [anchor, *other]
        kind = families.get(anchor)
        if (not kind or len(members) != len(set(members)) or len(members) > (3 if kind == 'pair' else 6)
                or any(x not in controls or x in used or families.get(x) != kind for x in members)):
            continue
        out[anchor] = members
        used.update(members)
    return out


def member_choices(anchor, options, families):
    groups = specs(options, families)
    if any(anchor in m[1:] for m in groups.values()):
        return []
    kind = families.get(anchor)
    if not kind:
        return []
    taken = {x for a, m in groups.items() if a != anchor for x in m}
    return [x for x in options.get('controls', []) if x != anchor and x not in taken and families.get(x) == kind]


def shared_caps(kind, members):
    cs = [m.get('capabilities') or {} for m in members]
    c = {'kind':kind}
    for k in ('open','close','stop','position','speed','on','off','rgb'):
        if all(x.get(k) is True for x in cs): c[k] = True
    for k in ('modes','fans','presets'):
        if all(isinstance(x.get(k), list) for x in cs):
            val = [v for v in cs[0][k] if all(v in x[k] for x in cs[1:])]
            if val: c[k] = val
    if all(finite(x.get('min')) and finite(x.get('max')) for x in cs):
        lo,hi = max(x['min'] for x in cs), min(x['max'] for x in cs)
        if lo <= hi:
            c.update(min=lo,max=hi)
            if kind == 'climate': c['step']=max(x.get('step',1) for x in cs)
    for k in ('target','current','kelvin','value'):
        vals = [x.get(k) for x in cs]
        if all(finite(v) for v in vals):
            if k == 'value': c[k]=round(sum(vals)/len(vals))
            elif all(v == vals[0] for v in vals): c[k]=vals[0]
    for k in ('fan','preset','hs','color'):
        v = cs[0].get(k)
        if v is not None and all(x.get(k)==v for x in cs): c[k]=v
    return c


def combine(items, options):
    items = [dict(i) for i in items]
    families = {i['id']:i.pop('_family','') for i in items}
    groups = specs(options, families)
    lookup = {i['id']:i for i in items}
    hidden = {x for m in groups.values() for x in m[1:]}
    result = []
    for item in items:
        anchor = item['id']
        item.pop('_pairable',None)
        if anchor in hidden: continue
        if anchor not in groups:
            result.append(item); continue
        members = [lookup[x] for x in groups[anchor]]
        kind = families[anchor]
        states = [m['state'] for m in members]
        item['home'] = any(m.get('home') for m in members)
        item['favorite'] = any(m.get('favorite') for m in members)
        item['extended'] = True
        if kind == 'pair':
            item['state'] = 'on' if 'on' in states else 'off' if all(s=='off' for s in states) else 'unavailable'
            item['control'] = False
            item.pop('brightness',None);item.pop('dimmable',None)
            item['capabilities'] = {'kind':'pair','channels':[{'id':m['id'],'state':s if s in ('on','off') else 'unavailable'} for m,s in zip(members, states)]}
        else:
            cap = shared_caps(kind,members)
            if kind == 'cover' and any(m.get('capabilities',{}).get('secure') for m in members):
                cap['secure']=True
                cap['position']=False
                cap['art']='door_on'
            if kind=='climate' and all(m.get('capabilities',{}).get('art','').startswith('thermostat_') for m in members):
                cap['art']='thermostat_off' if all(s=='off' for s in states) else 'thermostat_on'
            cap['members'] = [{'id':m['id'],'name':m['name'],'state':m['state'],'capabilities':m.get('capabilities') or {'kind':kind}} for m in members]
            item['capabilities']=cap
            item['state'] = states[0] if all(s==states[0] for s in states) else ('on' if kind=='light' and 'on' in states else 'mixed')
            if kind=='cover':
                if 'value' in cap:
                    item['position']=cap['value']
                    item['state']='closed' if cap['value']==0 else 'open'
                else: item.pop('position',None)
            if kind=='light':
                item['control']=all(m.get('control') for m in members)
                item['dimmable']=all(m.get('dimmable') for m in members)
                if all(finite(m.get('brightness')) for m in members): item['brightness']=round(sum(m['brightness'] for m in members)/len(members))
                else: item.pop('brightness',None)
                # Keep quick brightness/power for dim-only groups; no unusable RGB screen.
                item['extended']=any(m.get('capabilities',{}).get('rgb') or 'min' in m.get('capabilities',{}) for m in members)
        result.append(item)
    return result


def target_bodies(items, controls, body):
    """Return explicit member requests. No arbitrary service or target accepted."""
    if not isinstance(body,dict) or not isinstance(body.get('entity'),str) or body['entity'] not in controls:
        return None
    anchor=body['entity']
    cap=next((i.get('capabilities',{}) for i in items if i['id']==anchor),{})
    action=body.get('action')
    if not isinstance(action,str): return None
    if action=='set_channel':
        v=body.get('value'); ch=cap.get('channels',[])
        if set(body)!={'entity','action','value'} or cap.get('kind')!='pair' or not isinstance(v,list) or len(v)!=2 or type(v[0]) is not int or not 0<=v[0]<len(ch) or v[1] not in ('on','off'):
            return None
        return [{'entity':ch[v[0]]['id'],'action':'turn_'+v[1]}] if ch[v[0]]['id'] in controls and ch[v[0]]['state'] in ('on','off') else None
    members=cap.get('members')
    if action=='group_command':
        v=body.get('value')
        if set(body)!={'entity','action','value'} or not members or not isinstance(v,list) or len(v) not in (2,3) or not isinstance(v[1],str) or v[1] in ('group_command','set_channel'):
            return None
        chosen = members if type(v[0]) is int and v[0]==-1 else [m for m in members if m['id']==v[0]]
        if not chosen: return None
        return [dict(entity=m['id'],action=v[1],**({'value':v[2]} if len(v)==3 else {})) for m in chosen] if all(m['id'] in controls for m in chosen) else None
    if members:
        if not all(m['id'] in controls for m in members): return None
        return [{**body,'entity':m['id']} for m in members]
    return [body]
