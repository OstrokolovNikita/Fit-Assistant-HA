import importlib.util
import sys
import types
import unittest
from pathlib import Path

root = Path(__file__).resolve().parents[1]/'custom_components'/'fit_assistant'
pkg = types.ModuleType('fit_test')
pkg.__path__ = [str(root)]
sys.modules['fit_test'] = pkg
from fit_test.protocol import PairingPool, apply_pairing, digest
from fit_test.route_hints import pairing_origin, normalize_origin

class RoutesTest(unittest.TestCase):
    def test_approved_only(self):
        p = PairingPool()
        code, token = p.start(pairing_origin('https://ha.example','ha.example'))
        o = {'internal_url':'http://192.168.1.2:8123'}
        self.assertNotIn('external_url', o)
        self.assertIsNone(apply_pairing(o,p,code,False))
        self.assertEqual(o['external_url'],'https://ha.example')
        self.assertEqual(o['token_hash'],digest(token))
        self.assertEqual(o['internal_url'],'http://192.168.1.2:8123')
        self.assertEqual(apply_pairing(o,p,code,False),'invalid_code')
    def test_keep_configured(self):
        p = PairingPool()
        code, _ = p.start('https://new.example')
        o = {'external_url':'https://configured.example'}
        self.assertIsNone(apply_pairing(o,p,code,False))
        self.assertEqual(o['external_url'],'https://configured.example')
    def test_host_match(self):
        self.assertEqual(pairing_origin('https://ha.example:8443','ha.example:8443'),'https://ha.example:8443')
        self.assertEqual(pairing_origin('https://ha.example','ha.example:443'),'https://ha.example')
        self.assertEqual(pairing_origin('https://evil.example','ha.example'),'')
        self.assertEqual(pairing_origin('https://ha.example:8443','ha.example:443'),'')
    def test_invalid(self):
        for x in ['https://a/path','https://a?x','https://a@b','https://a:0','http://public.example','https://-a.example','https://a..b','https://a:99999']:
            self.assertEqual(pairing_origin(x,'a'),'')
    def test_lan(self):
        p = PairingPool()
        code,_ = p.start(pairing_origin('http://192.168.1.2:8123','192.168.1.2:8123'))
        o = {}
        self.assertIsNone(apply_pairing(o,p,code,False))
        self.assertEqual(o['internal_url'],'http://192.168.1.2:8123')
    def test_old_clients(self):
        p = PairingPool()
        code, token = p.start()
        self.assertEqual(p.consume(code), digest(token))
        code, token = p.start()
        o = {}
        self.assertIsNone(apply_pairing(o,p,code,False))
        self.assertEqual(o,{'token_hash':digest(token)})
if __name__ == '__main__':
    unittest.main()
