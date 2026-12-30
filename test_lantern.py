from pathlib import Path
import tempfile
import unittest
from lantern import audit, html, read_csv, read_json, DEMO


def codes(a,b,arabic=True):
    return [i['code'] for i in audit({'k':a},{'k':b},arabic)['findings']]


class Checks(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.file = Path(tmp.name) / "data"

    def test_demo(self):
        result = audit(*DEMO)
        self.assertEqual((result['errors'], result['warnings']), (3,1))

    def test_reorder(self):
        self.assertEqual(codes('{0} {name}', '{name} ثم {0}'), [])

    def test_repeat(self):
        self.assertEqual(codes('{x}{x}', '{x}'), ['tokens'])

    def test_printf(self):
        self.assertEqual(codes('%s %d', '%d %s'), ['order'])

    def test_numbered(self):
        self.assertEqual(codes('%1$s %2$d','%2$d %1$s'), [])

    def test_markup(self):
        self.assertEqual(codes('<b><i>5</i></b>', '<b><i>5</b></i>'), ['markup'])

    def test_isolates(self):
        self.assertEqual(codes('{0}', '\u2066{0}\u2069'), [])
        self.assertEqual(codes('1', '\u202e1'), ['direction'])

    def test_empty(self):
        self.assertEqual(codes('Exit','  '), ['empty'])

    def test_script(self):
        self.assertEqual(codes('Exit','Quit',False), [])
        self.assertEqual(codes('Exit','Exit'), ['script'])

    def test_escaped(self):
        self.assertNotIn('<script>', html(audit({'<script>':'hi'}, {})))

    def test_nested(self):
        self.file.write_text('{"a/b":"one","a":{"b":"two"}}')
        self.assertEqual(len(read_json(self.file)),2)

    def test_duplicate(self):
        self.file.write_text('{"a":"one","a":"two"}')
        with self.assertRaises(ValueError):
            read_json(self.file)

    def test_csv(self):
        self.file.write_text('key,en,ar\na,"Hi, Ali",أهلا\n', encoding='utf-8-sig')
        self.assertEqual(read_csv(self.file,'en','ar')[0]['a'],'Hi, Ali')

    def test_duplicate_row(self):
        self.file.write_text('key,en,ar\na,b,c\na,d,e')
        with self.assertRaises(ValueError):
            read_csv(self.file,'en','ar')

    def test_percent(self):
        self.assertEqual(codes('50% discount','خصم 50%'),[])
