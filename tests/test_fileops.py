import tempfile, unittest, json
from pathlib import Path
from fileops import organize
class OrganizerTests(unittest.TestCase):
    def test_dry_run_and_collision(self):
        with tempfile.TemporaryDirectory() as d:
            p=Path(d); (p/'note.bin').write_text('real test text\n'); (p/'Text').mkdir(); (p/'Text/note.bin').write_text('existing content'); (p/'link').symlink_to('/etc/passwd')
            self.assertEqual(organize(p)[0]['category'],'Text'); self.assertTrue((p/'note.bin').exists()); self.assertFalse((p/'.fileops-audit.jsonl').exists())
            result=organize(p,True); self.assertEqual(len(result),1); self.assertEqual((p/result[0]['destination']).read_text(),'real test text\n'); self.assertEqual((p/'Text/note.bin').read_text(),'existing content'); self.assertTrue((p/'link').is_symlink()); self.assertEqual(organize(p,True),[])
            self.assertEqual([json.loads(l)['state'] for l in (p/'.fileops-audit.jsonl').read_text().splitlines()],['planned','completed'])
    def test_unsafe_category(self):
        with tempfile.TemporaryDirectory() as d, tempfile.TemporaryDirectory() as other:
            p=Path(d); (p/'note').write_text('test content\n'); (p/'Text').symlink_to(other)
            with self.assertRaises(ValueError): organize(p,True)
            self.assertTrue((p/'note').exists()); self.assertEqual(list(Path(other).iterdir()),[])
