import io
import json
from contextlib import redirect_stdout
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from zipfile import ZipFile

import foxon
import main
import release
from settings import read_local, resolve, write_local


class SettingsTests(unittest.TestCase):
    def test_public_defaults(self):
        cfg = resolve(read_local(release.ROOT/'.env.example'),{})
        self.assertFalse(cfg.ai or cfg.auto or cfg.key)
        self.assertEqual(cfg.time,'08:00')

    def test_inputs(self):
        for t in ('00:00','23:59'):
            self.assertEqual(resolve({'FOXON_RUN_TIME':t},{}).time,t)
        for k,v in [('FOXON_RUN_TIME','24:00'),('FOXON_RUN_TIME','7:30'),
                    ('FOXON_AUTO_RUN','maybe'),('FOXON_AI_URL','http://other.example'),
                    ('FOXON_AI_URL','https://user:key@example.org'),
                    ('FOXON_AI_URL','https://example.org?key=foo')]:
            with self.subTest(k=k,v=v), self.assertRaises(ValueError):
                resolve({k:v},{})

    def test_override_and_key_isolation(self):
        user={'DEEPSEEK_API_KEY':'demo','FOXON_AI_ENABLED':'true'}
        cfg=resolve({'FOXON_AI_ENABLED':'off'},user)
        self.assertTrue(cfg.ai)
        self.assertEqual(cfg.key,'demo')
        self.assertNotIn('demo',repr(cfg))
        self.assertFalse(resolve({'FOXON_AI_URL':'https://example.org/v1'},user).key)
        other=resolve({'FOXON_AI_KEY':'private'},{'FOXON_AI_URL':'https://example.org'})
        self.assertFalse(other.key)

    @patch('main.send_summary')
    def test_compatible(self,send):
        send.return_value.__enter__.return_value.read.return_value=json.dumps(
            {'choices':[{'message':{'content':'{"0":"摘要"}'}}]})
        for url in ('https://example.org/v1','https://example.org/v1/chat/completions/'):
            cfg=resolve({'FOXON_AI_ENABLED':'on','FOXON_AI_URL':url,'FOXON_AI_MODEL':'test',
                         'FOXON_AI_KEY':'dummy'}, {})
            self.assertEqual(main.summarize([{'title':'test','body':'text'}],main.CFG['ai'],cfg)[0],{'0':'摘要'})
            req=send.call_args.args[0]
            self.assertEqual(req.full_url,'https://example.org/v1/chat/completions')
            self.assertEqual(req.get_header('Authorization'),'Bearer dummy')
            self.assertEqual(json.loads(req.data)['model'],'test')
            self.assertNotIn('thinking',json.loads(req.data))
        local=resolve({'FOXON_AI_ENABLED':'on','FOXON_AI_URL':'http://localhost:1234/v1'}, {})
        main.summarize([{'title':'test','body':'text'}],main.CFG['ai'],local)
        self.assertIsNone(send.call_args.args[0].get_header('Authorization'))

    @patch('main.send_summary')
    def test_disabled(self,send):
        for values in ({},{'FOXON_AI_ENABLED':'on'}):
            main.summarize([{}],main.CFG['ai'],resolve(values,{}))
        send.assert_not_called()

    def test_cli(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'.env'
            def invoke(*args):
                with patch('sys.argv',['foxon','config',*args]),redirect_stdout(io.StringIO()) as buf:
                    foxon.main()
                    self.assertNotIn('demo-key',buf.getvalue())
            with patch.dict('os.environ',{},clear=True), \
                 patch('foxon.read_local',lambda:read_local(p)), \
                 patch('foxon.write_local',lambda v:write_local(v,p)), \
                 patch('foxon.apply_schedule',return_value='ok') as task, \
                 patch('sys.stdin',io.StringIO('demo-key==\n')):
                invoke('--ai','on','--key-stdin','--url','https://example.org/v1','--model','test')
                task.assert_not_called()
                self.assertEqual(read_local(p)['FOXON_AI_KEY'],'demo-key==')
                invoke('--url','https://other.example.org')
                self.assertFalse(resolve(read_local(p),{}).key)
                invoke('--auto','on','--time','09:25')
                self.assertTrue(task.call_args.args[0].auto)
                self.assertEqual(task.call_args.args[0].time,'09:25')
                invoke('--auto','off')
                self.assertFalse(task.call_args.args[0].auto)
                self.assertEqual(task.call_args.args[0].time,'09:25')

    def test_package(self):
        with tempfile.TemporaryDirectory() as d,ZipFile(release.package(Path(d))) as z:
            self.assertIn(b'LicenseRef-MITNC-1.0', z.read('FoxOn/LICENSE'))
            for file in ('.env','history.sqlite3','cache.json','config.json'):
                self.assertNotIn('FoxOn/'+file,z.namelist())
            self.assertIsNone(z.testzip())
