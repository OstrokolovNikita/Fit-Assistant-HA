import unittest
from pathlib import Path
import importlib.util

spec = importlib.util.spec_from_file_location("pairs", Path(__file__).resolve().parents[1]/"custom_components/fit_assistant/pairs.py")
p = importlib.util.module_from_spec(spec)
spec.loader.exec_module(p)

class PairsTest(unittest.TestCase):
    def setUp(self):
        self.a, self.b, self.c = 'switch.left','light.right','switch.third'
        self.opts = {'controls':[self.a,self.b,self.c], 'cards':{self.a:{'pair_with':self.b}}}
        self.items = [
            {'id':self.a,'name':'Switch','state':'on','_pairable':True},
            {'id':self.b,'name':'Right','state':'off','_pairable':True,'home':True},
            {'id':self.c,'name':'Third','state':'off','_pairable':True}]
    def test_explicit_only(self):
        self.assertEqual(len(p.group_cards(self.items,{'controls':self.opts['controls']})),3)
        a,c=p.group_cards(self.items,self.opts)
        self.assertTrue(a['home'])
        self.assertEqual(a['capabilities']['channels'],[{'id':self.a,'state':'on'},{'id':self.b,'state':'off'}])
        self.assertFalse(a['control'])
        self.assertEqual(c['id'],self.c)
    def test_two_independent_targets(self):
        grouped=p.group_cards(self.items,self.opts)
        for i,member in enumerate((self.a,self.b)):
            self.assertEqual(p.channel_target(grouped,self.opts['controls'],{'entity':self.a,'action':'set_channel','value':[i,'on']}),(member,'turn_on'))
    def test_denied_or_bad(self):
        grouped=p.group_cards(self.items,self.opts)
        for value in ([2,'on'],[True,'on'],[0,'toggle'],[0,'on',self.c],None):
            self.assertIsNone(p.channel_target(grouped,self.opts['controls'],{'entity':self.a,'action':'set_channel','value':value}))
        self.assertIsNone(p.channel_target(grouped,[self.a],{'entity':self.a,'action':'set_channel','value':[1,'on']}))
        self.assertIsNone(p.channel_target(grouped,self.opts['controls'],{'entity':self.b,'action':'set_channel','value':[0,'on']}))
    def test_offline_channel(self):
        self.items[0]['state']='unavailable'
        grouped=p.group_cards(self.items,self.opts)
        self.assertIsNone(p.channel_target(grouped,self.opts['controls'],{'entity':self.a,'action':'set_channel','value':[0,'on']}))
        self.assertEqual(p.channel_target(grouped,self.opts['controls'],{'entity':self.a,'action':'set_channel','value':[1,'on']}),(self.b,'turn_on'))
    def test_revoked_and_no_overlap(self):
        self.opts['cards'][self.c]={'pair_with':self.b}
        self.assertEqual(p.configured_pairs(self.opts,self.opts['controls']),{self.a:self.b})
        self.assertEqual(p.choices_for(self.c,self.opts,self.opts['controls']),[])
        self.assertEqual(p.choices_for(self.b,self.opts,self.opts['controls']),[])
        self.opts['controls'].remove(self.b)
        self.assertEqual(len(p.group_cards(self.items,self.opts)),3)
    def test_only_simple_keys(self):
        self.assertTrue(p.pairable(self.a,{}))
        self.assertTrue(p.pairable(self.b,{'supported_color_modes':['onoff']}))
        self.assertFalse(p.pairable(self.b,{'supported_color_modes':['brightness']}))
        self.assertFalse(p.pairable('cover.c',{}))

if __name__ == '__main__':
    unittest.main()
