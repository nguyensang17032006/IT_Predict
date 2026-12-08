import csv, tempfile, unittest
from pathlib import Path
from learning_data.run_sync import sync, export
from learning_data.exporter import SCHEMAS
class ExportTests(unittest.TestCase):
    def test_tables(self):
        state={}
        v=dict(id='x',snippet=dict(title='Python programming tutorial',description='Learn Python programming',liveBroadcastContent='none',thumbnails={'high':{'url':'https://example.org/image.jpg'}}),contentDetails=dict(duration='PT1H'),status=dict(privacyStatus='public'))
        sync(state,'youtube',[v,v]); self.assertEqual(len(state),1)
        self.assertEqual(state['youtube:x']['data']['image_url'],'https://example.org/image.jpg')
        with tempfile.TemporaryDirectory() as d:
            out=Path(d); report=export(state,out); self.assertEqual(report['exported'],1)
            for name,fields in SCHEMAS.items():
                with (out/name).open(encoding='utf-8-sig') as f:
                    r=csv.DictReader(f); self.assertEqual(r.fieldnames,fields.split()); self.assertEqual(len(list(r)),0 if 'coursera_metadata' in name else 1)
            sync(state,'youtube',[],verified_missing=['x']); self.assertEqual(export(state,out)['exported'],0)
