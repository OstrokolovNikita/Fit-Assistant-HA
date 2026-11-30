"""Fit Assistant 0.7 protocol: capability discovery and strictly scoped commands.
No arbitrary service names/targets; all validation uses current HA state.
"""
import math

COLOR = frozenset(('hs','xy','rgb','rgbw','rgbww'))
CLIMATE = frozenset(('off','heat','cool','heat_cool','auto','dry','fan_only'))
EXTENDED = ('climate','cover','fan','scene','script','light')


def finite(v):
    try:
        return type(v) in (int,float) and math.isfinite(v)
    except (OverflowError, TypeError):
        return False


def bounded(v, lo, hi):
    return finite(v) and lo <= v <= hi


def choices(a):
    return list(dict.fromkeys(x for x in a if isinstance(x,str) and 0 < len(x) <= 40))[:24] if isinstance(a,(list,tuple,set,frozenset)) else []


def capabilities(entity, state, a):
    if state == 'unavailable' or (state == 'unknown' and not entity.startswith('scene.')):
        return {}
    domain = entity.partition('.')[0]
    f = a.get('supported_features',0)
    if isinstance(f, int) and not isinstance(f, bool):
        f = int(f)
    else:
        f = 0
    c = {}
    if domain == 'climate':
        modes = [x for x in choices(a.get('hvac_modes')) if x in CLIMATE]
        if modes: c['modes'] = modes
        if f & 1 and finite(a.get('min_temp')) and finite(a.get('max_temp')) and a['min_temp'] <= a['max_temp']:
            lo,hi=a['min_temp'],a['max_temp'];step=a.get('target_temp_step')
            c.update(min=lo,max=hi,step=step if finite(step) and step>0 else 1)
            if bounded(a.get('temperature'),lo,hi): c['target']=a['temperature']
        if finite(a.get('current_temperature')): c['current']=a['current_temperature']
        fans=choices(a.get('fan_modes'))
        if f & 8 and fans: c['fans']=fans;c['fan']=a.get('fan_mode') if a.get('fan_mode') in fans else ''
        c['on']=bool(f & 256);c['off']=bool(f & 128)
        if not (modes or 'min' in c or 'fans' in c or c['on'] or c['off']): return {}
    elif domain == 'cover':
        c.update(open=bool(f & 1),close=bool(f & 2),stop=bool(f & 8),position=bool(f & 4))
        if not any(c.values()): return {}
        if bounded(a.get('current_position'),0,100): c['value']=round(a['current_position'])
    elif domain == 'fan':
        c.update(on=bool(f & 32) or state=='off',off=bool(f & 16) or state=='on',speed=bool(f & 1))
        if c['speed'] and bounded(a.get('percentage'),0,100): c['value']=round(a['percentage'])
        if c['speed'] and finite(a.get('percentage_step')) and a['percentage_step']>0: c['step']=a['percentage_step']
        presets=choices(a.get('preset_modes'))
        if f & 8 and presets: c['presets']=presets;c['preset']=a.get('preset_mode') if a.get('preset_mode') in presets else ''
    elif domain == 'light':
        modes=choices(a.get('supported_color_modes'))
        if 'color_temp' in modes:
            lo=a.get('min_color_temp_kelvin');hi=a.get('max_color_temp_kelvin')
            if not finite(lo) and finite(a.get('max_mireds')) and a['max_mireds']>0: lo=round(1000000/a['max_mireds'])
            if not finite(hi) and finite(a.get('min_mireds')) and a['min_mireds']>0: hi=round(1000000/a['min_mireds'])
            if finite(lo) and finite(hi) and 1000<=lo<=hi<=20000:
                c.update(min=round(lo),max=round(hi))
                if bounded(a.get('color_temp_kelvin'),lo,hi): c['kelvin']=round(a['color_temp_kelvin'])
        if COLOR.intersection(modes):
            c['rgb']=True
            rgb=a.get('rgb_color')
            if isinstance(rgb,(list,tuple)) and len(rgb)==3 and all(bounded(x,0,255) for x in rgb): c['color']=[round(x) for x in rgb]
            hs=a.get('hs_color')
            if isinstance(hs,(list,tuple)) and len(hs)==2 and bounded(hs[0],0,360) and bounded(hs[1],0,100): c['hs']=[hs[0],hs[1]]
    elif domain in ('vacuum','media_player'):
        if domain=='vacuum':
            # Stable HA VacuumEntityFeature flags.
            flags=((8192,'start'),(4,'pause'),(8,'stop'),(16,'return_to_base'),(512,'locate'))
        else:
            flags=((128,'turn_on'),(256,'turn_off'),(16384,'media_play'),(1,'media_pause'),(4096,'media_stop'),(16,'media_previous_track'),(32,'media_next_track'),(1024,'volume_up'),(1024,'volume_down'))
        c['commands']=[name for mask,name in flags if f & mask]
        if domain=='media_player' and f & 4:
            c['speed']=True
            if bounded(a.get('volume_level'),0,1): c['value']=round(a['volume_level']*100)
        if not c['commands'] and not c.get('speed'): return {}
    elif domain in ('scene','script'):
        c['activate']=True
    if c: c['kind']=domain
    return c


def command(entity, state, attrs, body):
    """Returns (service, data), or None. Entity membership checked by caller."""
    if not isinstance(body,dict) or set(body)-{'entity','action','value'}: return None
    c=capabilities(entity,state,attrs); k=c.get('kind'); action=body.get('action'); v=body.get('value'); data={'entity_id':entity}
    if not isinstance(action,str): return None
    if k=='climate':
        if action=='set_temperature' and 'min' in c and bounded(v,c['min'],c['max']):
            # Allow decimal HA step (some equipment has 0.5°C); do not coerce unsupported ranges.
            data['temperature']=v
        elif action=='set_hvac_mode' and isinstance(v,str) and v in c.get('modes',[]): data['hvac_mode']=v
        elif action=='set_fan_mode' and isinstance(v,str) and v in c.get('fans',[]): data['fan_mode']=v
        elif action in ('turn_on','turn_off') and c.get('on' if action=='turn_on' else 'off') and 'value' not in body: pass
        else: return None
    elif k=='cover':
        if action=='set_cover_position' and c.get('position') and type(v) is int and 0<=v<=100: data['position']=v
        elif action in ('open_cover','close_cover','stop_cover') and c.get(action.split('_')[0]) and 'value' not in body: pass
        else: return None
    elif k=='fan':
        if action=='set_percentage' and c.get('speed') and type(v) is int and 0<=v<=100: data['percentage']=v
        elif action=='set_preset_mode' and isinstance(v,str) and v in c.get('presets',[]): data['preset_mode']=v
        elif action in ('turn_on','turn_off') and c.get('on' if action=='turn_on' else 'off') and 'value' not in body: pass
        else: return None
    elif k=='light':
        if action=='set_color_temp' and 'min' in c and type(v) is int and c['min']<=v<=c['max']: data['color_temp_kelvin']=v;action='turn_on'
        elif action=='set_hs_color' and c.get('rgb') and isinstance(v,list) and len(v)==2 and bounded(v[0],0,360) and bounded(v[1],0,100): data['hs_color']=v;action='turn_on'
        else: return None
    elif k in ('vacuum','media_player'):
        if action in c.get('commands',[]) and 'value' not in body: pass
        elif k=='media_player' and action=='volume_set' and c.get('speed') and type(v) is int and 0<=v<=100: data['volume_level']=v/100
        else: return None
    elif k in ('scene','script') and action=='activate' and 'value' not in body: action='turn_on'
    else: return None
    return action,data
