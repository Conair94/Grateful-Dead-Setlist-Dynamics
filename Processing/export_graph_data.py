"""Export source-linked graph edges, excluding ambiguous or explicitly partial sequences."""
import argparse
from pathlib import Path
import sys

if __package__ in (None, ''):
    sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from setlist.corpus import read_dataset
from setlist.io import ROOT, SOURCE_DB, write_json, compress_json


def export_graph_data(db_path=SOURCE_DB, output_path=ROOT / 'docs/data/graph_data.json'):
    dataset = read_dataset(db_path)
    nodes = [{'id': key, 'title': title, 'type': 'special'} for key, title in [
        ('START', 'Start of Recorded Sequence'), ('SET_BREAK', 'Recorded Set Break'),
        ('ENCORE_BREAK', 'Sourced Encore Break'), ('END', 'End of Recorded Sequence')]]
    nodes.extend({'id': s['song_id'], 'title': s['title'], 'type': 'song'} for s in dataset['songs'])
    edges = []
    for show in dataset['shows']:
        if not show['sequence_eligible']:
            continue
        for i, group in enumerate(show['sets']):
            entries = group['entries']
            n = len(entries)
            common = {'date': show['date'], 'show_id': show['show_id'], 'set_id': group['id'],
                      'set_sequence': group['ordinal'], 'set_type': group['type'],
                      'set_role': group['role'], 'role_status': group['role_status']}
            incoming = 'START' if i == 0 else ('ENCORE_BREAK' if group['role'] == 'encore' else 'SET_BREAK')
            if i == len(show['sets']) - 1:
                outgoing = 'END'
            else:
                outgoing = 'ENCORE_BREAK' if show['sets'][i + 1]['role'] == 'encore' else 'SET_BREAK'
            for j, entry in enumerate(entries):
                pos = j / (n - 1) if n > 1 else .5
                if j == 0:
                    edges.append({**common, 'source': incoming, 'target': entry['song_id'],
                                  'target_row_id': entry['id'], 'segue': False, 'target_pos': pos})
                if j + 1 < n:
                    following = entries[j + 1]
                    edges.append({**common, 'source': entry['song_id'], 'target': following['song_id'],
                                  'source_row_id': entry['id'], 'target_row_id': following['id'],
                                  'segue': entry['segue'] == 1, 'segue_known': entry['segue'] is not None,
                                  'source_pos': pos, 'target_pos': (j + 1) / (n - 1)})
                else:
                    edges.append({**common, 'source': entry['song_id'], 'target': outgoing,
                                  'source_row_id': entry['id'], 'segue': False, 'source_pos': pos})
    result = {'manifest': dataset['manifest'], 'nodes': nodes, 'edges': edges}
    write_json(output_path, result)
    compress_json(output_path)
    print(f'Exported {len(nodes)} nodes and {len(edges)} edges to {output_path}')
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=SOURCE_DB)
    parser.add_argument('--output', type=Path, default=ROOT / 'docs/data/graph_data.json')
    args = parser.parse_args()
    export_graph_data(args.db, args.output)


if __name__ == '__main__':
    main()
