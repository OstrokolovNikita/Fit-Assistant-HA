import sys,types,unittest
from pathlib import Path
pkg=types.ModuleType('fit_test')
pkg.__path__=[str(Path(__file__).resolve().parents[1]/'custom_components'/'fit_assistant')]
sys.modules['fit_test']=pkg
from fit_test.groups import combine, target_bodies, member_choices
from fit_test.extended import command
class GroupTest(unittest.TestCase):
    def test_covers(self):
        ids=['cover.a','cover.b']
        opts={'controls':ids,'cards':{ids[0]:{'group_members':[ids[1]]}}}
        rows=[dict(id=x,name=x,state='open',position=v,_family='cover',capabilities=dict(kind='cover',open=True,close=True,stop=True,position=True,value=v)) for x,v in zip(ids,[20,80])]
        result=combine(rows,opts)
        self.assertEqual(len(result),1)
        self.assertEqual(result[0]['position'],50)
        body=dict(entity=ids[0],action='group_command',value=[-1,'set_cover_position',40])
        self.assertEqual([x['entity'] for x in target_bodies(result,ids,body)],ids)
        body['value'][0]=ids[1]
        self.assertEqual(target_bodies(result,ids,body),[dict(entity=ids[1],action='set_cover_position',value=40)])
        body['value'][0]='cover.not_allowed'
        self.assertIsNone(target_bodies(result,ids,body))
    def test_keys(self):
        ids=['switch.a','light.b','switch.c']
        opts={'controls':ids,'cards':{ids[0]:{'group_members':ids[1:]}}}
        rows=[dict(id=x,name=x,state='off',_family='pair') for x in ids]
        result=combine(rows,opts)
        self.assertEqual(len(result[0]['capabilities']['channels']),3)
        body=dict(entity=ids[0],action='set_channel',value=[2,'on'])
        self.assertEqual(target_bodies(result,ids,body),[dict(entity=ids[2],action='turn_on')])
        self.assertIsNone(target_bodies(result,ids[:2],body))
        self.assertEqual(len(combine(rows,{'controls':ids[:2],'cards':opts['cards']})),3)
    def test_independent_key_states_and_commands(self):
        from itertools import product
        for n in (2, 3):
            ids = [f'switch.key{i}' for i in range(n)]
            opts = {'controls':ids,'cards':{ids[0]:{'group_members':ids[1:]}}}
            for states in product(('off','on','unavailable'), repeat=n):
                with self.subTest(states=states):
                    rows = [dict(id=x,name=x,state=s,_family='pair') for x,s in zip(ids,states)]
                    result = combine(rows,opts)
                    self.assertEqual(len(result),1)
                    self.assertEqual(result[0]['state'], 'on' if 'on' in states else 'off' if all(s=='off' for s in states) else 'unavailable')
                    self.assertEqual(result[0]['capabilities']['channels'],[dict(id=x,state=s) for x,s in zip(ids,states)])
                    self.assertEqual([x['state'] for x in rows],list(states))
                    for i,s in enumerate(states):
                        want = 'on' if s=='off' else 'off'
                        body = dict(entity=ids[0],action='set_channel',value=[i,want])
                        self.assertEqual(target_bodies(result,ids,body), None if s=='unavailable' else [dict(entity=ids[i],action='turn_'+want)])
    def test_caps(self):
        self.assertEqual(command('vacuum.a','idle',{'supported_features':8192},{'entity':'vacuum.a','action':'start'}),('start',{'entity_id':'vacuum.a'}))
        self.assertIsNone(command('vacuum.a','idle',{'supported_features':8192},{'entity':'vacuum.a','action':'return_to_base'}))
        self.assertEqual(command('media_player.a','playing',{'supported_features':4},{'entity':'media_player.a','action':'volume_set','value':40}),('volume_set',{'entity_id':'media_player.a','volume_level':.4}))
    def test_legacy(self):
        ids=['switch.a','switch.b']
        rows=[dict(id=x,name=x,state='off',_family='pair') for x in ids]
        result=combine(rows,{'controls':ids,'cards':{ids[0]:{'pair_with':ids[1]}}})
        self.assertEqual(len(result),1)
        self.assertEqual(len(result[0]['capabilities']['channels']),2)
if __name__=='__main__': unittest.main()
