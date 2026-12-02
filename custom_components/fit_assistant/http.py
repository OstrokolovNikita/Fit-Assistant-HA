"""Small HTTPS API with independent revocable tokens; never accepts arbitrary HA services."""
import asyncio
import json
from aiohttp import web
from homeassistant.components.http import HomeAssistantView
from homeassistant.core import Context
from homeassistant.helpers import area_registry, device_registry, entity_registry
from .const import DOMAIN, MAX_ENTITIES, READ_DOMAINS
from .protocol import matches, action_allowed
from .layout import decorate
from .trend import get_trends, number
from .dimming import dimmable, level, service_data
from .extended import capabilities, command
from .groups import family, combine, target_bodies
from .route_hints import pairing_origin, normalize_origin
from .equipment import NEW_DOMAINS, GATES, enhance, equipment_command


def reply(data, status=200):
    return web.json_response(data, status=status, headers={"Cache-Control": "no-store"},
                             dumps=lambda value: json.dumps(value, separators=(",", ":")))


class BaseView(HomeAssistantView):
    requires_auth = False  # Explicit device auth on every protected endpoint below.

    def __init__(self, hass, hub):
        self.hass, self.hub = hass, hub

    def entries(self):
        return [e for e in self.hass.config_entries.async_entries(DOMAIN)
                if e.entry_id in self.hub['loaded']]

    def profile(self, request):
        token = request.headers.get('X-Fit-Token', '')
        return next((e for e in self.entries() if matches(token, e.options.get('token_hash'))), None)

    def items(self, entry, equipment=False):
        controls = entry.options.get('controls', [])
        entities = list(dict.fromkeys(entry.options.get('entities', []) + controls))[:MAX_ENTITIES]
        result = []
        er = entity_registry.async_get(self.hass)
        dr = device_registry.async_get(self.hass)
        ar = area_registry.async_get(self.hass)
        for entity in entities:
            if entity.partition('.')[0] not in READ_DOMAINS or (not equipment and entity.partition('.')[0] in NEW_DOMAINS):
                continue
            state = self.hass.states.get(entity)
            name = str(state.name if state else entity)[:60]
            value = str(state.state if state else 'unavailable')[:60]
            unit = str(state.attributes.get('unit_of_measurement') or '')[:15] if state else ''
            reg = er.async_get(entity)
            area_id = reg.area_id if reg else None
            if not area_id and reg and reg.device_id:
                device = dr.async_get(reg.device_id)
                area_id = device.area_id if device else None
            area = ar.async_get_area(area_id) if area_id else None
            item = {'id': entity, 'name': name, 'state': value, 'unit': unit,
                    '_area': area.name if area else '',
                    'control': action_allowed(entity, 'turn_on', controls) and value in ('on','off')}
            if item['control'] and state and dimmable(entity, state.attributes):
                item['dimmable'] = True
                item['brightness'] = level(state.attributes)
            if state and entity in controls:
                cap = capabilities(entity, value, state.attributes)
                if cap:
                    item['extended'] = True
                    item['capabilities'] = cap
            if state and entity.startswith('cover.'):
                pos = state.attributes.get('current_position')
                if type(pos) in (int, float) and 0 <= pos <= 100:
                    item['position'] = round(pos)
            item['_family'] = family(entity, state.attributes if state else {}) if entity in controls else ''
            result.append(item)
        result = decorate(result, entry.options)
        if equipment:
            for item in result:
                state = self.hass.states.get(item['id'])
                attrs = dict(state.attributes) if state else {}
                if item['id'].startswith(('climate.','water_heater.')):
                    units = getattr(getattr(getattr(self.hass,'config',None),'units',None),'temperature_unit',None)
                    if units in ('°C','°F'): attrs.setdefault('temperature_unit',str(units))
                enhance(item, attrs, entry.options, self.hass.states)
        return combine(result, entry.options)


class PairView(BaseView):
    url = '/api/fit_assistant/v1/pair'
    name = 'api:fit_assistant:pair'

    async def post(self, request):
        # A pending code grants no access. An admin may approve it for any existing profile.
        if not self.entries():
            return reply({'status': 'closed'}, 403)
        origin = ''
        if request.can_read_body:
            try:
                # Existing clients may send an empty body or {}. Bound the optional hint.
                try:
                    raw = await request.content.readexactly(1025)
                    return reply({'status': 'bad_request'}, 400)
                except asyncio.IncompleteReadError as exc:
                    raw = exc.partial
                body = json.loads(raw) if raw else {}
                if not isinstance(body, dict):
                    return reply({'status': 'bad_request'}, 400)
                origin = pairing_origin(body.get('origin'), request.host)
            except (ValueError, TypeError, UnicodeError):
                return reply({'status': 'bad_request'}, 400)
        result = self.hub['pool'].start(origin)
        if result is None:
            return reply({'status': 'rate_limited'}, 429)
        code, token = result
        return reply({'status': 'pending', 'code': code, 'token': token, 'expires_in': 600})


class DashboardView(BaseView):
    url = '/api/fit_assistant/v1/dashboard'
    name = 'api:fit_assistant:dashboard'

    async def get(self, request):
        # Token-free identity check before trying an alternate configured origin.
        probe = request.query.get('profile')
        if probe is not None and not request.headers.get('X-Fit-Token'):
            return reply({'status': 'match'} if any(e.entry_id == probe and e.options.get('token_hash') for e in self.entries()) else {'status': 'denied'},
                         200 if any(e.entry_id == probe and e.options.get('token_hash') for e in self.entries()) else 403)
        entry = self.profile(request)
        if entry is None:
            if self.hub['pool'].waiting(request.headers.get('X-Fit-Token','')):
                return reply({'status': 'pending'})
            return reply({'status': 'denied'}, 403)
        items = self.items(entry, request.headers.get('X-Fit-Features') == 'equipment1')
        requested = request.query.get("history", "")

        def history_key(item):
            return (item["id"], item.get("history_hours", 12), item["unit"])

        keys = [history_key(item) for item in items
                if item["id"].startswith("sensor.") and
                (requested == "all" or item["id"] == requested) and
                item.get("history_hours", 12) in (3, 6, 12, 24) and
                number(item["state"]) is not None]
        if keys:
            results = await get_trends(self.hass, self.hub, keys)
            # Reauthorize and recheck the allowed entities, units and periods.
            entry = self.profile(request)
            if entry is None:
                return reply({"status": "denied"}, 403)
            items = self.items(entry, request.headers.get('X-Fit-Features') == 'equipment1')
            for item in items:
                result = results.get(history_key(item))
                if result and number(item["state"]) is not None:
                    status, trend = result
                    item["history_status"] = status
                    if trend:
                        item["history"] = trend
        local = entry.options.get("internal_url") or getattr(getattr(self.hass, "config", None), "internal_url", "") or ""
        external = entry.options.get("external_url") or getattr(getattr(self.hass, "config", None), "external_url", "") or ""
        if not local:
            try:
                from homeassistant.helpers.network import get_url
                local = get_url(self.hass, allow_external=False, allow_cloud=False)
            except Exception:
                local = ""
        local = normalize_origin(local)
        external = normalize_origin(external)
        if not external.startswith("https://"):
            external = ""
        return reply({"status": "ok", "name": entry.title[:40], "items": items,
                      "language": entry.options.get("language", "ru"),
                      "keep_seconds": entry.options.get("keep_seconds", 15),
                      "profile_id": entry.entry_id,
                      "addresses": {"internal_url": local, "external_url": external}})


class ActionView(BaseView):
    url = '/api/fit_assistant/v1/action'
    name = 'api:fit_assistant:action'

    async def post(self, request):
        entry = self.profile(request)
        if entry is None:
            return reply({'status': 'denied'}, 403)
        if request.content_length is not None and request.content_length > 1024:
            return reply({'status': 'bad_request'}, 400)
        try:
            raw = bytearray()
            async with asyncio.timeout(5):
                async for chunk in request.content.iter_chunked(1024):
                    raw.extend(chunk)
                    if len(raw) > 1024:
                        return reply({'status': 'bad_request'}, 400)
            body = json.loads(raw)
        except (ValueError, UnicodeError, TimeoutError):
            return reply({'status': 'bad_request'}, 400)
        if not isinstance(body, dict):
            return reply({'status': 'bad_request'}, 400)
        # Recheck after awaiting input, in case the admin revoked or edited the profile.
        entry = self.profile(request)
        if entry is None:
            return reply({'status': 'denied'}, 403)
        entity, action = body.get('entity'), body.get('action')
        controls = entry.options.get('controls', [])
        if not isinstance(entity, str) or entity not in controls:
            return reply({'status': 'denied'}, 403)
        targets = target_bodies(self.items(entry, request.headers.get('X-Fit-Features') == 'equipment1'), controls, body)
        if not targets:
            return reply({'status': 'denied'}, 403)
        calls = []
        for target in targets:
            entity, action = target.get('entity'), target.get('action')
            state = self.hass.states.get(entity)
            equipment = request.headers.get('X-Fit-Features') == 'equipment1'
            if not equipment and entity.partition('.')[0] in NEW_DOMAINS:
                return reply({'status': 'denied'}, 403)
            if state is None or state.state == 'unavailable' or (state.state == 'unknown' and not entity.startswith('scene.')):
                return reply({'status': 'unavailable'}, 409)
            secure_gate = equipment and entity.startswith('cover.') and state.attributes.get('device_class') in GATES
            if secure_gate and (action == 'set_cover_position' or (action in ('open_cover','close_cover') and target.get('value') != 'confirm')):
                return reply({'status': 'bad_request'}, 400)
            if action_allowed(entity, action, controls):
                if state.state not in ('on', 'off') or set(target) - {'entity','action','brightness_pct'}:
                    return reply({'status': 'bad_request'}, 400)
                data = service_data(entity, action, state.attributes, target)
                if data is None:
                    return reply({'status': 'bad_request'}, 400)
            else:
                result = equipment_command(entity, state.state, state.attributes, target) if equipment else None
                if result is None:
                    result = command(entity, state.state, state.attributes, target)
                if result is None:
                    return reply({'status': 'bad_request'}, 400)
                action, data = result
            domain = entity.partition('.')[0]
            if not self.hass.services.has_service(domain, action):
                return reply({'status': 'unavailable'}, 409)
            calls.append((domain,action,data))
        # Validate every member first; one HA service call for common-domain commands.
        if len(calls)>1:
            domain,action,first=calls[0]
            payload={k:v for k,v in first.items() if k!='entity_id'}
            if all(d==domain and act==action and {k:v for k,v in data.items() if k!='entity_id'}==payload for d,act,data in calls):
                calls=[(domain,action,{**payload,'entity_id':[data['entity_id'] for _,_,data in calls]})]
        if entry.entry_id in self.hub['busy']:
            return reply({'status': 'busy'}, 409)
        self.hub['busy'].add(entry.entry_id)
        try:
            for domain, action, data in calls:
                await self.hass.services.async_call(domain, action, data, blocking=True, context=Context())
        except Exception:
            return reply({'status': 'service_failed'}, 502)
        finally:
            self.hub['busy'].discard(entry.entry_id)
        return reply({'status': 'ok', 'items': self.items(entry, request.headers.get('X-Fit-Features') == 'equipment1')})
