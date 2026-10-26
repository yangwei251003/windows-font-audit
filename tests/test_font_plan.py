import importlib.util
import json
import os
from pathlib import Path
import subprocess
import sys
import tempfile
import unittest
import shutil

SCRIPTS = Path(__file__).resolve().parents[1] / 'scripts'
sys.path.insert(0,str(SCRIPTS))
from font_plan import read_plan, sha256
from backup_fonts import backup

class FontPlanTests(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory();self.addCleanup(self.temp.cleanup)
        self.root=Path(self.temp.name);self.fonts=self.root/'fonts';self.fonts.mkdir()
        self.source=self.fonts/'userfont.ttf';self.source.write_bytes(b'isolated fixture, not a real font')
        self.plan=self.root/'plan.txt';self.plan.write_text('userfont.ttf | User Font\n',encoding='utf8')
    def test_audit_has_no_writes(self):
        before={str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        rows=read_plan(self.plan,self.fonts)
        self.assertEqual(len(rows),1);self.assertEqual(rows[0]['sha256'],sha256(self.source))
        self.assertEqual(before,{str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()})
    def test_traversal_and_absolute_paths_rejected(self):
        for value in ('../outside.ttf',r'..\outside.ttf',str(self.source),r'C:\Windows\Fonts\userfont.ttf'):
            self.plan.write_text(value+' | Font\n',encoding='utf8')
            with self.assertRaises(ValueError):read_plan(self.plan,self.fonts)
    def test_protected_fonts_rejected(self):
        self.plan.write_text('arial.ttf | Arial\n',encoding='utf8')
        with self.assertRaises(ValueError):read_plan(self.plan,self.fonts)
    def test_duplicate_and_invalid_lines_rejected(self):
        for value in ('userfont.ttf | User\nuserfont.ttf | Other\n','not-a-plan\n','userfont.ttf | \n'):
            self.plan.write_text(value,encoding='utf8')
            with self.assertRaises(ValueError):read_plan(self.plan,self.fonts)
    def test_backup_hash_and_no_overwrite(self):
        destination=self.root/'backup';result=backup(self.plan,self.fonts,destination)
        self.assertTrue(result['verified']);self.assertEqual(sha256(destination/'userfont.ttf'),sha256(self.source))
        self.assertTrue((destination/'manifest.json').is_file())
        with self.assertRaises(FileExistsError):backup(self.plan,self.fonts,destination)
    def test_backup_inside_font_root_rejected(self):
        with self.assertRaises(ValueError):backup(self.plan,self.fonts,self.fonts/'backup')
    def test_symlink_escape_rejected(self):
        outside=self.root/'outside.ttf';outside.write_bytes(b'outside')
        link=self.fonts/'link.ttf'
        try:link.symlink_to(outside)
        except (OSError,NotImplementedError) as exc:self.skipTest(str(exc))
        self.plan.write_text('link.ttf | Link\n',encoding='utf8')
        with self.assertRaises(ValueError):read_plan(self.plan,self.fonts)
    def test_cli_requires_explicit_plan(self):
        p=subprocess.run([sys.executable,str(SCRIPTS/'audit_plan.py')],capture_output=True)
        self.assertNotEqual(p.returncode,0)
    def call_powershell(self,*args):
        shell=shutil.which('pwsh') or shutil.which('powershell')
        if not shell:self.skipTest('PowerShell unavailable')
        fake_windows=self.root/'fake-windows';fake_windows.mkdir()
        fake_fonts=fake_windows/'Fonts';fake_fonts.mkdir()
        (fake_fonts/'userfont.ttf').write_bytes(b'isolated fixture')
        env=os.environ.copy();env['WINDIR']=str(fake_windows)
        before={str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        process=subprocess.run([shell,'-NoProfile','-File',str(SCRIPTS/'unregister_and_schedule.ps1'),'-ListFile',str(self.plan),*args],env=env,capture_output=True,text=True,encoding='utf8',errors='replace')
        after={str(p.relative_to(self.root)):p.read_bytes() for p in self.root.rglob('*') if p.is_file()}
        self.assertEqual(before,after)
        return process
    def test_powershell_default_preview_has_no_file_writes(self):
        process=self.call_powershell()
        self.assertEqual(process.returncode,0,process.stderr)
        self.assertIn('PREVIEW ONLY',process.stdout)
    def test_powershell_apply_rejects_missing_confirmation(self):
        process=self.call_powershell('-Apply')
        self.assertNotEqual(process.returncode,0)
        self.assertIn('Explicit confirmation phrase',process.stderr)

if __name__=='__main__':unittest.main()
