import importlib.util
import json
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch

SCRIPT = Path(__file__).resolve().parents[1] / 'tools/ocr/build_index.py'
spec = importlib.util.spec_from_file_location('build_index', SCRIPT)
builder = importlib.util.module_from_spec(spec); spec.loader.exec_module(builder)

class IndexTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory(); self.addCleanup(self.tmp.cleanup)
        root = Path(self.tmp.name)
        (root / 'cards/1-1').mkdir(parents=True)
        (root / 'cards/1-1/01.webp').touch()
        (root / 'tools/ocr/data').mkdir(parents=True)
        builder.ROOT = root; builder.DATA = root / 'tools/ocr/data'; builder.OUTPUT = root / 'search-index.json'
        base = json.dumps({'t': {'1-1': ['原始文字']}})
        mock = patch.object(builder.subprocess, 'check_output', return_value=base)
        mock.start(); self.addCleanup(mock.stop)

    def test_ocr_overrides_base_and_normalizes_display(self):
        (builder.DATA / '1-1.json').write_text(json.dumps({'1-1/01':'什麼 借着'}), encoding='utf-8')
        builder.build()
        self.assertEqual(json.loads(builder.OUTPUT.read_text())['t']['1-1'], ['甚麼 藉著'])

    def test_new_lesson_can_use_ocr_without_baseline_entry(self):
        (builder.ROOT / 'cards/2-1').mkdir()
        (builder.ROOT / 'cards/2-1/01.webp').touch()
        (builder.DATA / '2-1.json').write_text(json.dumps({'2-1/01': '新課內容'}), encoding='utf-8')
        builder.build()
        self.assertEqual(json.loads(builder.OUTPUT.read_text())['t']['2-1'], ['新課內容'])

    def test_missing_ocr_page_does_not_overwrite_output(self):
        (builder.DATA / '1-1.json').write_text('{}')
        builder.OUTPUT.write_text('unchanged')
        with self.assertRaises(ValueError): builder.build()
        self.assertEqual(builder.OUTPUT.read_text(), 'unchanged')

if __name__ == '__main__': unittest.main()
