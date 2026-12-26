import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

import dashboard
import main


class DashboardTests(unittest.TestCase):
    def render(self, items, summaries):
        now=1800000000
        return main.render(items, {'GitHub':10}, now-48*3600, now, 17,
                           main.CFG, summaries, 'AI + 本地规则')

    def test_roundtrip(self):
        item=dict(source='GitHub',category='开源项目',title='[dev] a_b',url='https://github.com/a/b',
                  ts=1799999999,detail='新建 · Python · ★ 150',score=90,tags='工程开发、科研',body='Intro')
        data=dashboard.parse('demo.md', self.render([item],{'0':'测试_摘要'}))
        self.assertEqual(data['hours'],48)
        self.assertEqual(data['leads'],[item['url']])
        x,=data['items']
        self.assertEqual(x['title'],item['title'])
        self.assertEqual(x['detail'],item['detail'])
        self.assertEqual(x['summary'],'测试_摘要')
        self.assertEqual(x['tags'],['工程开发','科研'])
        self.assertFalse(dashboard.parse('demo.md', self.render([dict(item,url='javascript:alert(1)')],{}))['items'])

    def test_archive(self):
        with tempfile.TemporaryDirectory() as tmp,patch.object(dashboard,'REPORTS',Path(tmp)):
            for name in ['2026-01-01.md','2026-01-01-123456.md','notes.md']:
                (Path(tmp)/name).write_text(self.render([],{}),encoding='utf8')
            (Path(tmp)/'2026-01-03.md').write_text('incomplete',encoding='utf8')
            a=dashboard.archive()
            self.assertEqual(a['errors'],['2026-01-03.md'])
            self.assertEqual(len(a['reports']),2)
            self.assertEqual(a['reports'][0]['name'],'2026-01-01-123456.md')
            self.assertEqual(a['reports'][0]['total'],0)
