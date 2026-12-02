import sys, types, unittest
from pathlib import Path
from types import SimpleNamespace
pkg=types.ModuleType('fit_test')
pkg.__path__=[str(Path(__file__).resolve().parents[1]/'custom_components'/'fit_assistant')]
sys.modules['fit_test']=pkg
from fit_test.equipment import enhance, new_caps, equipment_command

class EquipmentTests(unittest.TestCase):
    def test_humidity_limits_and_mode(self):
        a=dict(min_humidity=30,max_humidity=80,humidity=45,current_humidity=40,supported_features=1,available_modes=['auto'],mode='auto')
        e='humidifier.test'
        self.assertEqual(new_caps(e,'on',a)['target'],45)
        self.assertEqual(equipment_command(e,'on',a,dict(entity=e,action='set_humidity',value=50)),('set_humidity',dict(entity_id=e,humidity=50)))
        for v in (81,29,True,50.5,'50'):
            self.assertIsNone(equipment_command(e,'on',a,dict(entity=e,action='set_humidity',value=v)))
        self.assertIsNone(equipment_command(e,'on',a,dict(entity=e,action='set_mode',value='wrong')))
    def test_water_heater(self):
        e='water_heater.boiler'
        a=dict(supported_features=11,min_temp=35,max_temp=75,temperature=50,operation_list=['eco','off'])
        self.assertEqual(new_caps(e,'eco',a)['target'],50)
        self.assertEqual(equipment_command(e,'eco',a,dict(entity=e,action='set_operation_mode',value='off')),('set_operation_mode',dict(entity_id=e,operation_mode='off')))
    def test_lock_confirmation_and_pin(self):
        e='lock.front'
        b=dict(entity=e,action='unlock',value='confirm')
        self.assertEqual(equipment_command(e,'locked',{},b),('unlock',dict(entity_id=e)))
        self.assertIsNone(equipment_command(e,'locked',{'code_format':'required'},b))
        self.assertIsNone(equipment_command(e,'unlocked',{},b))
        self.assertIsNone(equipment_command(e,'locked',{},dict(entity=e,action='unlock')))
        self.assertIsNone(equipment_command(e,'jammed',{},b))
    def test_vacuum_speed(self):
        e='vacuum.robot'
        a=dict(supported_features=32,fan_speed_list=['quiet','max'])
        self.assertEqual(equipment_command(e,'cleaning',a,dict(entity=e,action='set_fan_speed',value='max')),('set_fan_speed',dict(entity_id=e,fan_speed='max')))
        self.assertIsNone(equipment_command(e,'cleaning',a,dict(entity=e,action='set_fan_speed',value='wrong')))
    def test_metrics_and_device_class(self):
        e='switch.socket';p='sensor.power';a={'device_class':'outlet'}
        item=dict(id=e,state='on',name='Socket',icon='auto',control=True)
        opts=dict(controls=[e],entities=[p],cards={e:{'power_entity':p}})
        states={p:SimpleNamespace(state='23.4',attributes={'device_class':'power','unit_of_measurement':'W'})}
        self.assertEqual(enhance(dict(item),a,opts,states)['capabilities']['power_text'],'23.4 W')
        self.assertNotIn('capabilities',enhance(dict(item),a,{**opts,'entities':[]},states))
        self.assertEqual(enhance(dict(id='binary_sensor.water',state='on',name='Water'),{'device_class':'moisture'},{},states)['display'],'Протечка')
    def test_direct_and_unavailable_meter(self):
        e='switch.relay';p='sensor.power'
        item=dict(id=e,state='on',name='Relay',icon='relay',control=True)
        opts=dict(controls=[e],entities=[p],cards={})
        self.assertEqual(enhance(dict(item),{'current_power_w':12.5},opts,{})['capabilities']['power_text'],'12.5 W')
        opts['cards'][e]={'power_entity':p}
        cap=enhance(dict(item),{},opts,{p:SimpleNamespace(state='unavailable',attributes={'device_class':'power','unit_of_measurement':'W'})})['capabilities']
        self.assertEqual(cap['kind'],'power')
        self.assertEqual(cap['power_text'],'')
    def test_gate_confirmation(self):
        e='cover.gate';a=dict(supported_features=1,device_class='gate')
        self.assertEqual(equipment_command(e,'closed',a,dict(entity=e,action='open_cover',value='confirm')),('open_cover',dict(entity_id=e)))
        self.assertIsNone(equipment_command(e,'closed',a,dict(entity=e,action='close_cover',value='confirm')))

if __name__=='__main__': unittest.main()
