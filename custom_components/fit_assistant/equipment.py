"""Opt-in equipment protocol; no arbitrary services or sensor access."""
import math

NEW_DOMAINS = ('humidifier', 'water_heater', 'lock')
GATES = ('gate', 'garage')
SENSOR_ICONS = {'temperature':'temp','humidity':'humidity','pressure':'pressure',
                'atmospheric_pressure':'pressure','carbon_dioxide':'co2','battery':'battery',
                'power':'power','energy':'energy','illuminance':'lux','motion':'motion',
                'occupancy':'presence','presence':'presence','door':'door','window':'window',
                'opening':'door','garage_door':'door','moisture':'leak','smoke':'smoke',
                'gas':'smoke','carbon_monoxide':'smoke','lock':'lock'}
BINARY = {
    'door':('Открыто','Закрыто','Open','Closed'),
    'window':('Открыто','Закрыто','Open','Closed'),
    'opening':('Открыто','Закрыто','Open','Closed'),
    'garage_door':('Открыто','Закрыто','Open','Closed'),
    'motion':('Движение','Нет движения','Motion','Clear'),
    'occupancy':('Есть люди','Свободно','Occupied','Clear'),
    'presence':('Есть люди','Свободно','Present','Clear'),
    'moisture':('Протечка','Сухо','Leak','Dry'),
    'smoke':('Дым','Нет дыма','Smoke','Clear'),
    'gas':('Газ','Нет газа','Gas','Clear'),
    'carbon_monoxide':('Угарный газ','Норма','CO detected','Clear'),
    'battery':('Разряжена','Норма','Low battery','Normal'),
    'connectivity':('На связи','Нет связи','Connected','Disconnected'),
    'problem':('Проблема','Норма','Problem','Normal'),
    'lock':('Открыт','Заперт','Unlocked','Locked'),
    'tamper':('Вскрытие','Норма','Tamper','Normal'),
    'safety':('Опасность','Безопасно','Unsafe','Safe'),
}
STATES = {'locked':('Заперт','Locked'),'unlocked':('Отперт','Unlocked'),
          'locking':('Запирается','Locking'),'unlocking':('Отпирается','Unlocking'),
          'jammed':('Заклинило','Jammed'),'open':('Открыто','Open'),
          'cleaning':('Уборка','Cleaning'),'docked':('На базе','Docked'),
          'paused':('Пауза','Paused'),'returning':('На базу','Returning'),
          'idle':('Ожидание','Idle'),'error':('Ошибка','Error')}
METRIC_UNITS = {'power':('W','kW','MW'),'energy':('Wh','kWh','MWh','GWh'),'battery':('%',)}

def finite(v):
    try:
        return type(v) in (int,float) and math.isfinite(v)
    except (OverflowError,TypeError):
        return False

def number(v):
    try:
        n = float(v)
        return n if math.isfinite(n) else None
    except (ValueError,TypeError,OverflowError):
        return None

def metric_matches(state, kind):
    if state is None:
        return False
    attrs = state.attributes
    dc = attrs.get('device_class')
    unit = attrs.get('unit_of_measurement')
    return unit in METRIC_UNITS[kind] and (not dc or dc == kind)

def metric_text(state, kind):
    if not metric_matches(state,kind):
        return ''
    n = number(state.state)
    return (format(n,'.6g')+' '+state.attributes['unit_of_measurement'])[:24] if n is not None else ''

def choice_list(value):
    return list(dict.fromkeys(x for x in value if isinstance(x,str) and 0<len(x)<=40))[:24] if isinstance(value,(list,tuple)) else []

def flags(a):
    f = a.get('supported_features',0)
    return int(f) if isinstance(f,int) and not isinstance(f,bool) else 0

def range_data(c,a,lo_key,hi_key,target_key,current_key,step_key,unit,enabled):
    lo,hi = a.get(lo_key),a.get(hi_key)
    if enabled and finite(lo) and finite(hi) and lo<=hi:
        c.update(min=lo,max=hi)
        step=a.get(step_key)
        c['step']=step if finite(step) and step>0 else 1
        target=a.get(target_key)
        if finite(target) and lo<=target<=hi:
            c['target']=target
    cur=a.get(current_key)
    if finite(cur):
        c['current']=cur
    c['unit']=unit

def new_caps(entity,state,a):
    if state in ('unavailable','unknown'):
        return {}
    d=entity.partition('.')[0]
    f=flags(a)
    if d=='humidifier':
        c={'kind':'equipment','target_action':'set_humidity','mode_action':'set_mode',
           'on':True,'off':True,'art':'humidity_on'}
        range_data(c,a,'min_humidity','max_humidity','humidity','current_humidity','target_humidity_step','%',True)
        if 'min' in c:
            if not 0<=c['min']<=c['max']<=100:
                for key in ('min','max','target','step'): c.pop(key,None)
            else:
                c['step']=1
        modes=choice_list(a.get('available_modes')) if f&1 else []
        if modes:
            c['modes']=modes
            if a.get('mode') in modes: c['mode']=a['mode']
        return c
    if d=='water_heater':
        c={'kind':'equipment','target_action':'set_temperature','mode_action':'set_operation_mode',
           'on':bool(f&8),'off':bool(f&8),'art':'thermostat_off' if state=='off' else 'thermostat_on'}
        unit=a.get('temperature_unit')
        range_data(c,a,'min_temp','max_temp','temperature','current_temperature','target_temp_step',unit if unit in ('°C','°F') else '°',bool(f&1))
        modes=choice_list(a.get('operation_list')) if f&2 else []
        if modes:
            c['modes']=modes
            if state in modes: c['mode']=state
        return c
    if d=='lock':
        # Do not bypass code-protected locks or operate in a transitional state.
        if a.get('code_format') or state not in ('locked','unlocked'):
            return {}
        return {'kind':'lock','secure':True,'commands':['unlock'] if state=='locked' else ['lock'],
                'art':'lock_on' if state=='locked' else 'lock_off'}
    return {}

def equipment_command(entity,state,a,body):
    """Only explicit commands, with current capabilities rechecked at execution."""
    if set(body)-{'entity','action','value'} or state in ('unknown','unavailable'):
        return None
    action,v=body.get('action'),body.get('value')
    d=entity.partition('.')[0]
    data={'entity_id':entity}
    if d=='cover' and action in ('open_cover','close_cover') and v=='confirm':
        f=flags(a)
        if not f & (1 if action=='open_cover' else 2): return None
        return action,data
    if d=='vacuum' and action=='set_fan_speed' and flags(a)&32 and isinstance(v,str) and v in choice_list(a.get('fan_speed_list')):
        return action,{**data,'fan_speed':v}
    if d=='vacuum' and action=='clean_spot' and flags(a)&1024 and 'value' not in body:
        return action,data
    c=new_caps(entity,state,a)
    if d=='lock':
        return (action,data) if action in c.get('commands',[]) and v=='confirm' else None
    if c.get('kind')!='equipment':
        return None
    if action in ('turn_on','turn_off') and c.get('on' if action=='turn_on' else 'off') and 'value' not in body:
        return action,data
    if action==c.get('target_action') and 'min' in c and finite(v) and c['min']<=v<=c['max']:
        if d=='humidifier':
            return (action,{**data,'humidity':int(v)}) if v==int(v) and 0<=v<=100 else None
        return action,{**data,'temperature':v}
    if action==c.get('mode_action') and isinstance(v,str) and v in c.get('modes',[]):
        return action,{**data,('mode' if d=='humidifier' else 'operation_mode'):v}
    return None

def enhance(item,a,options,states):
    """Presentation enrichment only; metric sensors must already be authorized for reading."""
    d=item['id'].partition('.')[0]
    state=item['state'];dc=str(a.get('device_class') or '')
    ru=options.get('language','ru')=='ru'
    cfg=options.get('cards',{}).get(item['id'],{})
    explicit=cfg.get('icon','auto')!='auto'
    c=item.get('capabilities') or {}
    authorized=item['id'] in options.get('controls',[])
    if not explicit:
        icon=SENSOR_ICONS.get(dc) if d in ('sensor','binary_sensor') else None
        if d=='switch' and dc=='outlet': icon='socket'
        if d=='lock': icon='lock'
        if d=='humidifier': icon='humidity'
        if d=='water_heater': icon='thermostat'
        if d=='cover' and dc in GATES: icon='door'
        if d=='climate':
            modes=choice_list(a.get('hvac_modes'))
            if modes and 'heat' in modes and not set(modes)&{'cool','heat_cool','dry','fan_only'}: icon='thermostat'
        if d=='fan':
            name=(item['id']+' '+item['name']).lower()
            if 'purifier' in name or 'очистител' in name: icon='ac'
        if icon: item['icon']=icon
    if d=='binary_sensor' and state in ('on','off') and dc in BINARY:
        item['display']=BINARY[dc][(0 if ru else 2)+(state=='off')]
    if d=='lock' and state in STATES:
        item['display']=STATES[state][not ru]
    if authorized and state not in ('unknown','unavailable'):
        if d in NEW_DOMAINS:
            c=new_caps(item['id'],state,a)
            if c:
                item['extended']=True
                item['capabilities']=c
            if d in ('humidifier','water_heater'):
                target=c.get('target');cur=c.get('current')
                # Show measured value when available, otherwise clearly show target.
                val=cur if finite(cur) else target
                if finite(val):
                    prefix=('Выкл. · ' if ru else 'Off · ') if state=='off' else ('Вкл. · ' if ru else 'On · ')
                    item['display']=prefix+('' if finite(cur) else ('Цель ' if ru else 'Set '))+format(val,'.5g')+c.get('unit','')
                elif state=='off':
                    item['display']='Выключено' if ru else 'Off'
        if d=='climate' and item.get('icon')=='thermostat' and c.get('kind')=='climate':
            c['art']='thermostat_off' if state=='off' else 'thermostat_on'
            if a.get('temperature_unit') in ('°C','°F'): c['unit']=a['temperature_unit']
        if d=='lock' and c.get('kind')=='lock':
            c['summary']=item.get('display',state)
        if d=='cover' and dc in GATES and c.get('kind')=='cover':
            c['secure']=True
            c['position']=False
            c['art']='door_off' if state=='closed' else 'door_on'
        allowed=options.get('entities',[])
        def linked_id(kind):
            eid=cfg.get(kind+'_entity')
            return eid if isinstance(eid,str) and eid.startswith('sensor.') and eid in allowed else None
        def linked(kind):
            eid=linked_id(kind)
            return metric_text(states.get(eid),kind) if eid else ''
        def direct(keys, unit):
            for key in keys:
                value=number(a.get(key))
                if value is not None: return format(value,'.6g')+' '+unit
            return ''
        if d=='switch' and item.get('control'):
            power=linked('power') if linked_id('power') else direct(('current_power_w','power_w'),'W')
            energy=linked('energy') if linked_id('energy') else direct(('total_energy_kwh','energy_kwh'),'kWh')
            if power or energy or linked_id('power') or linked_id('energy'):
                # A switch grouped into keys keeps the original per-channel protocol.
                art='socket' if item.get('icon')=='socket' else 'relay'
                item['capabilities']={'kind':'power','on':True,'off':True,
                    'art':art+('_on' if state=='on' else '_off'),'power_text':power,'energy_text':energy}
                item['extended']=True
        if d=='vacuum':
            c=c or {'kind':'vacuum','commands':[]}
            fans=choice_list(a.get('fan_speed_list')) if flags(a)&32 else []
            if fans:
                c['fans']=fans
                if a.get('fan_speed') in fans: c['fan']=a['fan_speed']
            if flags(a)&1024 and 'clean_spot' not in c['commands']: c['commands'].append('clean_spot')
            batt=linked('battery')
            if not batt and finite(a.get('battery_level')) and 0<=a['battery_level']<=100:
                batt=format(a['battery_level'],'.4g')+'%'
            state_text=STATES.get(state,(state,state))[not ru]
            c.update(summary=state_text+(' · '+batt if batt else ''),detail=(str(c.get('fan',''))[:20]),art='vacuum_on')
            item['display']=c['summary']
            if c.get('commands') or fans:
                item['extended']=True;item['capabilities']=c
    return item
