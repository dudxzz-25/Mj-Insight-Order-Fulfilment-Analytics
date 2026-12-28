import tempfile, unittest, json, subprocess, sys, os
from pathlib import Path
from qa import run, compare_value
class QA(unittest.TestCase):
 def setUp(self):
    self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.root=Path(self.tmp.name)
    self.case={'name':'test','expected':'e.csv','actual':'a.csv','keys':[{'expected':'id','actual':'Key'}],
               'measures':[{'expected':'value','actual':'Value','abs_tol':'0.01','allow_blank':True}]}
 def execute(self,e,a):
    (self.root/'e.csv').write_text(e);(self.root/'a.csv').write_text(a)
    return run(self.case,self.root)[0]
 def test_tolerance(self): self.assertEqual(self.execute('id,value\n1,10\n','T[Key],[Value]\n1,10.01\n')['passed'],1)
 def test_exceeds(self): self.assertEqual(self.execute('id,value\n1,10\n','Key,Value\n1,10.011\n')['failed'],1)
 def test_duplicate(self):
    with self.assertRaisesRegex(ValueError,'duplicate key'): self.execute('id,value\n1,10\n','Key,Value\n1,10\n1,10\n')
 def test_missing_and_extra(self): self.assertEqual(self.execute('id,value\n1,10\n','Key,Value\n2,10\n')['failed'],2)
 def test_blanks(self): self.assertEqual(self.execute('id,value\n1,\n2,0\n','Key,Value\n1,\n2,\n')['failed'],1)
 def test_nonfinite(self): self.assertFalse(compare_value('NaN','NaN',{})[0])
 def test_text(self): self.assertTrue(compare_value('PASS','PASS',{'type':'text'})[0])
 def test_missing_column(self):
    with self.assertRaisesRegex(ValueError,'missing columns'): self.execute('id,value\n1,10\n','Key,Wrong\n1,10\n')
 def test_empty(self):
    with self.assertRaisesRegex(ValueError,'empty dataset'): self.execute('id,value\n','Key,Value\n1,10\n')
 def test_relative(self): self.assertTrue(compare_value('100','101',{'rel_tol':'.01'})[0])
 def test_brazilian_csv(self):
    self.case['actual_csv']={'delimiter':';'}
    self.case['actual_number_format']={'decimal_separator':',','thousands_separator':'.'}
    self.assertEqual(self.execute('id,value\n1,1234.56\n','Key;Value\n1;1.234,56\n')['passed'],1)
 def test_tsv(self):
    self.case['actual_csv']={'delimiter':'\t'}
    self.assertEqual(self.execute('id,value\n1,10\n','Key\tValue\n1\t10\n')['passed'],1)
 def test_locale_not_guessed(self):
    self.assertFalse(compare_value('1234.56','1.234,56',{})[0])
    self.assertFalse(compare_value('1234.56','12.34,56',{'actual_number_format':{'decimal_separator':',','thousands_separator':'.'}})[0])
 def test_percent_explicit(self):
    fmt={'decimal_separator':',','percent_as_fraction':True}
    self.assertTrue(compare_value('0.2032','20,32%',{'actual_number_format':fmt})[0])
    self.assertFalse(compare_value('0.2032','20,32',{'actual_number_format':fmt})[0])
 def test_per_metric_format_overrides_case(self):
    self.case['actual_csv']={'delimiter':';'}
    self.case['actual_number_format']={'decimal_separator':','}
    self.case['measures'][0]['actual_number_format']={'percent_as_fraction':True}
    self.assertEqual(self.execute('id,value\n1,0.2\n','Key;Value\n1;20,00%\n')['passed'],1)
 def test_invalid_delimiter(self):
    self.case['actual_csv']={'delimiter':'||'}
    with self.assertRaisesRegex(ValueError,'invalid CSV delimiter'):
        self.execute('id,value\n1,10\n','Key||Value\n1||10\n')
 def test_duplicate_normalized_measure(self):
    self.case['measures'].append({'expected':'T[value]','actual':'Other'})
    with self.assertRaisesRegex(ValueError,'duplicate measure expected column'):
        self.execute('id,value\n1,10\n','Key,Value\n1,10\n')
 def test_duplicate_key_mapping(self):
    self.case['keys'].append({'expected':'id','actual':'Key'})
    with self.assertRaisesRegex(ValueError,'duplicate key expected column'):
        self.execute('id,value\n1,10\n','Key,Value\n1,10\n')
 def test_invalid_measure_type(self):
    self.case['measures'][0]['type']='numbre'
    with self.assertRaisesRegex(ValueError,'unsupported measure type'):
        self.execute('id,value\n1,10\n','Key,Value\n1,10\n')
 def test_same_input_rejected(self):
    self.case['actual']='e.csv'
    with self.assertRaisesRegex(ValueError,'same file'):
        self.execute('id,value\n1,10\n','Key,Value\n1,10\n')
 def test_hardlinked_input_rejected(self):
    (self.root/'e.csv').write_text('id,value\n1,10\n')
    os.link(self.root/'e.csv',self.root/'a.csv')
    with self.assertRaisesRegex(ValueError,'same file'):
        run(self.case,self.root)
 def test_distinct_identical_files_allowed(self):
    self.case['keys']=[{'expected':'id'}]
    self.case['measures']=[{'expected':'value'}]
    self.assertEqual(self.execute('id,value\n1,10\n','id,value\n1,10\n')['passed'],1)
 def test_invalid_fraction_and_tolerance(self):
    self.assertEqual(self.execute('id,value\n1,10\n','Key,Value\n1,1/0\n')['failed'],1)
    self.case['measures'][0]['abs_tol']='1/0'
    with self.assertRaisesRegex(ValueError,'invalid abs_tol'):
        self.execute('id,value\n1,10\n','Key,Value\n1,10\n')
 def test_invalid_boolean(self):
    self.case['measures'][0]['allow_blank']='false'
    with self.assertRaisesRegex(ValueError,'allow_blank must be a boolean'):
        self.execute('id,value\n1,\n','Key,Value\n1,\n')
 def test_invalid_format(self):
    self.case['actual_number_format']={'decimal_separator':',','thousands_separator':','}
    with self.assertRaisesRegex(ValueError,'separators must differ'):
        self.execute('id,value\n1,10\n','Key,Value\n1,10\n')
 def cli(self,content):
    cfg=self.root/'config.json';cfg.write_text(content)
    return subprocess.run([sys.executable,str(Path(__file__).with_name('qa.py')),str(cfg),
        '--root',str(self.root),'--out',str(self.root/'report')],capture_output=True,text=True)
 def test_cli_fraction_produces_report(self):
    (self.root/'e.csv').write_text('id,value\n1,10\n')
    (self.root/'a.csv').write_text('Key,Value\n1,1/0\n')
    result=self.cli(json.dumps({'cases':[self.case]}))
    self.assertEqual(result.returncode,1)
    self.assertEqual(json.loads((self.root/'report/summary.json').read_text())[0]['failed'],1)
    self.assertIn('FAIL / BLOCKED',(self.root/'report/report.html').read_text())
    self.assertNotIn('Traceback',result.stderr)
    self.assertIn('case_01_details.csv',(self.root/'report/run_manifest.json').read_text())
 def test_cli_duplicate_json_property(self):
    result=self.cli('{"cases":[],"cases":[]}')
    self.assertEqual(result.returncode,1)
    self.assertIn('Duplicate JSON property',(self.root/'report/report.html').read_text())
 def test_cli_empty_config(self):
    result=self.cli('{"cases":[]}')
    self.assertEqual(result.returncode,1)
    self.assertIn('FAIL / BLOCKED',(self.root/'report/report.html').read_text())
 def test_cli_report_escapes_untrusted_values(self):
    self.case['measures'][0]['type']='text'
    (self.root/'e.csv').write_text('id,value\n1,OK\n')
    (self.root/'a.csv').write_text('Key,Value\n1,<script>alert(1)</script>\n')
    result=self.cli(json.dumps({'cases':[self.case]}))
    self.assertEqual(result.returncode,1)
    html=(self.root/'report/report.html').read_text()
    self.assertIn('&lt;script&gt;',html)
    self.assertNotIn('<script>',html)
if __name__=='__main__': unittest.main(verbosity=2)
