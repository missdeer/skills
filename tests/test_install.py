"""Exercise installers in a disposable destination, never in the user profile."""
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import unittest


ROOT = Path(__file__).resolve().parents[1]


class InstallTests(unittest.TestCase):
    def setUp(self):
        self.temporary = tempfile.TemporaryDirectory(prefix='skill-install-')
        self.addCleanup(self.temporary.cleanup)
        self.root = Path(self.temporary.name)
        self.source = self.root / 'source'
        self.source.mkdir()
        for name in ('link.ps1', 'link.sh'):
            shutil.copyfile(ROOT / name, self.source / name)
        (self.source / 'example').mkdir()
        (self.source / 'example/SKILL.md').write_text('fixture', encoding='utf-8')
        (self.source / 'unrelated').mkdir()
        self.destination = self.root / 'destination'
        self.env = os.environ.copy()
        if os.name == 'nt':
            # Execute the actual function and installation statements, omitting profile setup.
            harness = self.root / 'install-test.ps1'
            harness.write_text('''param($Installer, $FixtureSource, $FixtureDestination)
$ErrorActionPreference = 'Stop'
$SrcDir = $FixtureSource
$AgentsDir = Join-Path $FixtureDestination '.agents/skills'
$ClaudeDir = Join-Path $FixtureDestination '.claude/skills'
$GeminiDir = Join-Path $FixtureDestination '.gemini/antigravity-cli/skills'
$ast = [System.Management.Automation.Language.Parser]::ParseFile($Installer, [ref]$null, [ref]$null)
$function = $ast.Find({ param($node) $node -is [System.Management.Automation.Language.FunctionDefinitionAst] -and $node.Name -eq 'Make-Link' }, $true)
. ([scriptblock]::Create($function.Extent.Text))
foreach ($statement in ($ast.EndBlock.Statements | Select-Object -Last 4)) {
    . ([scriptblock]::Create($statement.Extent.Text))
}
''', encoding='utf-8')
            self.command = ['pwsh', '-NoProfile', '-File', str(harness),
                            str(self.source / 'link.ps1'), str(self.source), str(self.destination)]
        else:
            # Reuse the shell function and loop, with destinations bound to fixtures.
            source = (self.source / 'link.sh').read_text(encoding='utf-8')
            function = source[source.index('make_link() {'):source.index('\nmkdir -p ')]
            loop = source[source.index('for skill in '):]
            harness = self.root / 'install-test.sh'
            harness.write_text('''set -euo pipefail
SRC_DIR="$1"
AGENTS_DIR="$2/.agents/skills"
CLAUDE_DIR="$2/.claude/skills"
GEMINI_DIR="$2/.gemini/antigravity-cli/skills"
''' + function + '\nmkdir -p "$AGENTS_DIR" "$CLAUDE_DIR" "$GEMINI_DIR"\n' + loop,
                               encoding='utf-8')
            self.command = ['bash', str(harness), str(self.source), str(self.destination)]

    def install(self):
        return subprocess.run(self.command, env=self.env, capture_output=True, text=True)

    def targets(self):
        return [self.destination / sub for sub in
                ('.agents/skills', '.claude/skills', '.gemini/antigravity-cli/skills')]

    def test_repeat_install_keeps_source_and_ignores_non_skills(self):
        for _ in range(2):
            result = self.install()
            self.assertEqual(result.returncode, 0, result.stderr)
            for target in self.targets():
                self.assertEqual((target / 'example/SKILL.md').read_text(), 'fixture')
                self.assertFalse((target / 'unrelated').exists())
            self.assertEqual((self.source / 'example/SKILL.md').read_text(), 'fixture')

    def test_non_link_directory_is_preserved(self):
        target = self.targets()[0] / 'example'
        target.mkdir(parents=True)
        sentinel = target / 'do-not-delete.txt'
        sentinel.write_text('keep', encoding='utf-8')
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(sentinel.read_text(), 'keep')
        self.assertIn('Refusing to replace non-link', result.stderr)

    def test_non_link_file_is_preserved(self):
        target = self.targets()[0] / 'example'
        target.parent.mkdir(parents=True)
        target.write_text('keep', encoding='utf-8')
        result = self.install()
        self.assertNotEqual(result.returncode, 0)
        self.assertEqual(target.read_text(), 'keep')


if __name__ == '__main__':
    unittest.main()
