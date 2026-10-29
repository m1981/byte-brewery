"""Create a fresh isolated P2 demo; refuse any existing destination."""
from dataclasses import replace
import json
import os
from pathlib import Path
import subprocess
import sys

from vcs_lite.core.archive import ArchiveService
from vcs_lite.core.settings import SettingsStore
from vcs_lite.ui.notes import NoteStore


def main(folder):
    folder = Path(folder).resolve()
    folder.mkdir(parents=True, exist_ok=False)
    env = dict(os.environ, GIT_CONFIG_GLOBAL=os.devnull, GIT_CONFIG_NOSYSTEM='1',
               GIT_AUTHOR_NAME='Trial', GIT_AUTHOR_EMAIL='trial@example.invalid',
               GIT_COMMITTER_NAME='Trial', GIT_COMMITTER_EMAIL='trial@example.invalid')
    root = folder/'repos'
    for name in ('alpha', 'beta'):
        repo = root/name
        repo.mkdir(parents=True)
        for args in [('init', '-q', '-b', 'main'), ('config', 'user.name', 'Trial'),
                     ('config', 'user.email', 'trial@example.invalid')]:
            subprocess.run(['git', '-C', str(repo), *args], env=env, check=True, capture_output=True)
        (repo/'README.md').write_text(f'# {name}\nRepozytorium próby P2.\n')
        subprocess.run(['git', '-C', str(repo), 'add', 'README.md'], env=env, check=True, capture_output=True)
        subprocess.run(['git', '-C', str(repo), 'commit', '-qm', 'Trial fixture'], env=env, check=True, capture_output=True)
    report = {'scope': 'isolated fixtures only; not production or user acceptance', 'cohorts': {}}
    for cohort in ('pilot', 'control'):
        store = SettingsStore(folder/cohort/'settings.json')
        store.save(replace(store.load(), rootdir=str(root), repos=('alpha', 'beta', 'ghost')))
        service = ArchiveService(store)
        service.prepare(store.load())
        service.migrate_batch(store.load(), 1)
        NoteStore(store.path.parent/'notes').write(root/'alpha', 'Notatka alpha — zachowana po przywróceniu.\n')
        if cohort == 'pilot':
            service.enable(store.load())
            service.execute(store.load(), 'archive', str(root/'beta'), 'demo-archive-beta')
        current = store.load()
        report['cohorts'][cohort] = {'settings': str(store.path), 'generation': current.generation,
                                     'enabled': current.archive_enabled, 'retired': current.delete_retired,
                                     'active': current.repos, 'archived': current.archived_repos,
                                     'pending': json.loads(current.extra_json)['archive_v1']['pending']}
    (folder/'fixture.json').write_text(json.dumps(report, ensure_ascii=False, indent=2)+'\n')
    print(json.dumps(report, ensure_ascii=False, indent=2))


if __name__ == '__main__': main(sys.argv[1])
