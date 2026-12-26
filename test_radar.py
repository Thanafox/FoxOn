import unittest
import tempfile
from pathlib import Path
from unittest.mock import patch
import main
from settings import resolve
AI=resolve({'FOXON_AI_ENABLED':'on'},{'DEEPSEEK_API_KEY':'dummy'})

class RadarTests(unittest.TestCase):
    def test_cache(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d)/'cache.json'
            main.cache_sources([self.row()],{'新闻':1},self.now,p)
            rows=[]
            main.cache_sources(rows,{'新闻':'timeout'},self.now+86400,p)
            self.assertEqual(len(rows),1)
            rows=[]
            main.cache_sources(rows,{'新闻':'timeout'},self.now+259201,p)
            self.assertFalse(rows)

    now = 1800000000
    def row(self, age=1):
        return dict(ts=self.now-age, title='Claude AI', category='技术新闻', url='https://example.org/a',
                    body='摘要',source='新闻',detail='',heat=0)

    def test_window(self):
        for h in (24,48,72):
            rows = [self.row(t) for t in (-1,h*3600+1,h*3600)]
            self.assertEqual(main.select(rows,main.CFG,self.now-h*3600,self.now,[]),rows[-1:])

    @patch('main.resolve',new=lambda: resolve({},{}))
    def test_history(self):
        x=self.row()
        with tempfile.TemporaryDirectory() as d:
            def publish(t):
                return main.publish([x,dict(x,url=x['url']+'?ref=1')],{},t,72,main.CFG,Path(d),Path(d)/'db').read_text('utf8')
            self.assertEqual(publish(self.now).count('### '),1)
            self.assertEqual(publish(self.now).count('### '),1)
            self.assertEqual(publish(self.now+86400).count('### '),0)

    @patch('main.send_summary',side_effect=TimeoutError)
    def test_ai_fallback(self, request):
        cfg=main.CFG['ai']
        self.assertEqual(main.summarize([self.row()],cfg,AI)[0],{})
        request.assert_called_once()

    @patch('main.send_summary')
    def test_ai_summary(self,request):
        import json
        request.return_value.__enter__.return_value.read.return_value=json.dumps(
            {'choices':[{'message':{'content':'{"0":"中文摘要"}'}}]})
        result,_=main.summarize([self.row()],main.CFG['ai'],AI)
        self.assertEqual(result,{'0':'中文摘要'})
        request.assert_called_once()

    @patch('sources.collect',side_effect=lambda name,*args:[1] if name=='GitHub' else (_ for _ in ()).throw(TimeoutError()))
    def test_partial(self,collect):
        self.assertEqual(main.fetch(main.CFG,self.now)[0],[1])

if __name__=='__main__':
    unittest.main()
