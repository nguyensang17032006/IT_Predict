import unittest
from learning_data.run_sync import sync
from learning_data.collectors.youtube_collector import duration_seconds

def course(id='x',title='Python programming tutorial'):
    return dict(id=id,name=title,slug=id,description='Learn Python programming',domainTypes=[],workload='2 hours')
class SyncTests(unittest.TestCase):
    def test_lifecycle(self):
        s={}; sync(s,'coursera',[course(),course()]); self.assertEqual(len(s),1)
        sync(s,'coursera',[course()]); self.assertEqual(s['coursera:x']['version'],1)
        sync(s,'coursera',[course(title='Python advanced programming')]); self.assertEqual(s['coursera:x']['version'],2); self.assertEqual(len(s['coursera:x']['history']),1)
        for _ in range(3): sync(s,'coursera',[course('y')],complete=True)
        self.assertEqual(s['coursera:x']['status'],'inactive')
        sync(s,'coursera',[course()]); self.assertEqual(s['coursera:x']['status'],'active')
    def test_partial(self):
        s={}; sync(s,'coursera',[course()]); sync(s,'coursera',[],complete=True); sync(s,'coursera',[course('y')]); self.assertEqual(s['coursera:x']['missing_count'],0)
    def test_youtube(self):
        s={}; v=dict(id='x',snippet=dict(title='Python programming tutorial',description='Learn Python',liveBroadcastContent='none'),contentDetails=dict(duration='PT1H30M'),status=dict(privacyStatus='public'))
        sync(s,'youtube',[v]); self.assertEqual(s['youtube:x']['data']['duration_seconds'],5400)
        for _ in range(3): sync(s,'youtube',[],verified_missing=['x'])
        self.assertEqual(s['youtube:x']['status'],'inactive'); sync(s,'youtube',[v]); self.assertEqual(s['youtube:x']['status'],'active')
    def test_duration(self):
        self.assertEqual(duration_seconds('PT2H3M4S'),7384); self.assertIsNone(duration_seconds('bad'))
    def test_invalid(self):
        s={}; c=course(); c['slug']=''; counts,_=sync(s,'coursera',[c]); self.assertEqual(counts['invalid_record'],1)
