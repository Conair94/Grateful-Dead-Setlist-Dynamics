"""Offline syntax, documentation-link, and committed export-contract checks."""
import ast
import gzip
import json
from pathlib import Path
import sys
from urllib.parse import unquote

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from setlist.io import ROOT


def verify():
    ignored = {'.git', '.venv', 'venv', 'node_modules', '__pycache__'}
    for path in ROOT.rglob('*.py'):
        if not any(part in ignored for part in path.relative_to(ROOT).parts):
            ast.parse(path.read_text(), filename=str(path))
    documents = [ROOT/'README.md', ROOT/'PROJECT_TRACKER.md', ROOT/'CONTRIBUTING.md',
                 *ROOT.glob('research/**/*.md'), *ROOT.glob('models/setlist_forecasting/*.md')]
    links = 0
    for path in documents:
        text, pos = path.read_text(), 0
        while True:
            start = text.find('](', pos)
            if start < 0: break
            end, depth = start + 2, 1
            while end < len(text) and depth:
                if text[end] == '(': depth += 1
                elif text[end] == ')': depth -= 1
                end += 1
            target = text[start + 2:end - 1].strip().strip('<>'); pos = end
            if target.startswith(('https:', 'http:', 'mailto:', '#')): continue
            target = unquote(target.split('#')[0])
            if target and not (path.parent / target).exists():
                # The source database is intentionally not distributed in fresh clones.
                if (path.parent / target).resolve() != ROOT/'data/raw/grateful_dead.db':
                    raise ValueError(f'Broken local link in {path.relative_to(ROOT)}: {target}')
            links += 1
    for path in ROOT.glob('docs/data/*.json'):
        if json.loads(gzip.decompress(path.with_suffix('.json.gz').read_bytes())) != json.loads(path.read_text()):
            raise ValueError(f'Compressed export is stale: {path}')
    graph = json.loads((ROOT/'docs/data/graph_data.json').read_text())
    explorer = json.loads((ROOT/'docs/data/shows.json').read_text())
    shows = {s['id']: s for s in explorer['shows']}
    nodes = {n['id'] for n in graph['nodes']}
    assert len(shows) == len(explorer['shows']) == explorer['manifest']['shows']
    assert graph['manifest']['source_sha256'] == explorer['manifest']['source_sha256']
    eligible = {s['id'] for s in explorer['shows'] if s['sequence_eligible']}
    assert {e['show_id'] for e in graph['edges']} == eligible
    for edge in graph['edges']:
        assert edge['source'] in nodes and edge['target'] in nodes
        assert edge['date'] == shows[edge['show_id']]['date']
        assert edge['set_id'] in {s['id'] for s in shows[edge['show_id']]['sets']}
    for show in shows.values():
        for group in show['sets']:
            assert (group['type'] == 'epilogue') == (group['role'] == 'encore')
            for song, segue, row_id, position in group['songs']:
                assert 0 <= song < len(explorer['songs'])
                assert isinstance(row_id, int) and isinstance(position, int)
    for html in ROOT.glob('docs/*.html'):
        for asset in ['vendor/d3-7.9.0.min.js', 'view-utils.js']:
            assert asset in html.read_text() and (html.parent/asset).is_file()
    print(f'Python syntax, {links} local documentation links, gzip parity and cross-export identity checks passed')


if __name__ == '__main__':
    verify()
