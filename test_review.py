import json
import re
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path
from app import export_error
from viewer import generate, PAGE


class ReviewTest(unittest.TestCase):
    def test_payload(self):
        data=dict(title='中文 </script><script>bad()</script>',note='A & B')
        with tempfile.TemporaryDirectory() as folder:
            generate(folder,data)
            html=Path(folder,'index.html').read_text(encoding='utf8')
            with self.assertRaises(ValueError):
                generate(folder,dict(duration=float('nan')))
        self.assertEqual(html.count('</script>'),2)
        payload=re.search(r'type="application/json">(.*?)</script>',html).group(1)
        self.assertEqual(json.loads(payload),data)

    @unittest.skipUnless(shutil.which('node'),'Node.js unavailable')
    def test_script_syntax(self):
        script=PAGE.split('<script>')[1].split('</script>')[0]
        subprocess.run(['node','--check'],input=script.encode(),check=True)

    def test_errors(self):
        self.assertIn('B 的时间减去 A',export_error('ValueError: 音频同步不可靠'))
        self.assertIn('正负号',export_error('没有可解码的重叠片段'))
        self.assertIn('models/download.py',export_error('yolox_s_basketball_800.onnx'))
        self.assertTrue(export_error(''))
