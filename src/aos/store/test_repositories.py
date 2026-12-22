"""Read-only offline contract tests. Run python3 -B aos/store/test_repositories.py."""
from unittest import TestCase, main
from unittest.mock import patch
import os
import subprocess
import repositories as repo


class RepoTests(TestCase):
    def setUp(self):
        env = patch.dict(os.environ, LC_ALL='en_US.UTF-8')
        env.start()
        self.addCleanup(env.stop)

    def test_names_and_literal_query(self):
        for bad in (None, 'apt+', 'apt-', '--help', 'a:b', 'a/b', 'a\n', 'Gimp', 'a'*129):
            self.assertFalse(repo.valid_name(bad))
            self.assertEqual(repo.candidate(bad), '')
        for ok in ('libc6', 'libstdc++6', 'python3.13', 'google-chrome-stable'):
            self.assertTrue(repo.valid_name(ok))
        with patch.object(repo, '_run', return_value='a.b\nabc\na...\n') as run:
            self.assertEqual(repo.repo_search('--help'), [])
            self.assertEqual(repo.repo_search(''), [])
            with self.assertRaises(RuntimeError):
                repo.repo_search('.*')
            run.assert_called_once_with(repo._CACHE, 'pkgnames')
            with patch.object(repo, '_rows', side_effect=lambda names: names):
                self.assertEqual(repo.repo_search('.'), ['a.b', 'a...'])

    def test_bound_and_exact_first(self):
        data = '\n'.join(['libvlc', *['vlc-%d' % i for i in range(1000)], 'vlc'])
        with patch.object(repo, '_run', return_value=data), patch.object(repo, '_rows', side_effect=lambda names: names):
            names = repo.repo_search(' VLC ')
            self.assertEqual(len(names), 100)
            self.assertEqual(names[0], 'vlc')

    def test_configured_when_offline_and_private(self):
        def output(*argv):
            if '--no-release-info' in argv:
                return ('https://me:token@example.org/path?key=x\tstable\tmain\t$(TRUSTED)\n'
                        'file:/home/alice/packages\t./\t$(COMPONENT)\t$(TRUSTED)\n')
            return ''
        with patch.object(repo, '_run', side_effect=output):
            msg = repo.repository_sources()
            self.assertIn('example.org', msg)
            self.assertIn('Refresh with F5', msg)
            for hidden in ('token', 'key=x', 'alice', '/path'):
                self.assertNotIn(hidden, msg)
            with patch.dict(os.environ, LC_ALL='tr_TR.UTF-8'):
                self.assertIn('F5 ile yenileyin', repo.repository_sources())

    def test_candidate_requires_trusted_version_and_file(self):
        output = {
            'indextargets':'https://example.org/pub\tstable\tmain\tyes\n',
            'policy':'''apt:
  Installed: 1.3
  Candidate: 2.0
  Version table:
     2.0 500
        500 https://example.org/pub stable/main amd64 Packages
 *** 1.3 100
        100 /var/lib/dpkg/status
''',
            '--no-all-versions':'Package: apt\nVersion: 2.0\nFilename: pool/apt.deb\nDescription-en: package manager\n',
        }
        with patch.object(repo, '_run', side_effect=lambda *args: output[args[1]]):
            self.assertEqual(repo.candidate('apt'), '2.0')
            self.assertEqual(repo._rows(['apt'])[0]['installed'], '1.3')
            self.assertFalse(repo._rows(['apt'])[0]['removable'])
            output['indextargets'] = output['indextargets'].replace('yes','no')
            self.assertEqual(repo.candidate('apt'), '')
            output['indextargets'] = output['indextargets'].replace('no','yes')
            output['policy'] = output['policy'].replace('Candidate: 2.0','Candidate: 1.3')
            self.assertEqual(repo.candidate('apt'), '')
            output['policy'] = output['policy'].replace('Candidate: 1.3','Candidate: 2.0')
            output['--no-all-versions'] = 'Package: apt\nVersion: 2.0\n'
            self.assertEqual(repo.candidate('apt'), '')
            output['policy'] = 'virtual:\n  Installed: (none)\n  Candidate: (none)\n  Version table:\n'
            self.assertEqual(repo.candidate('virtual'), '')

    def test_diagnostics_omit_secrets(self):
        with patch.object(subprocess, 'run', side_effect=subprocess.TimeoutExpired('secret', 25)):
            with self.assertRaises(RuntimeError) as error:
                repo.repository_sources()
            self.assertNotIn('secret', str(error.exception))


if __name__ == '__main__':
    main()
