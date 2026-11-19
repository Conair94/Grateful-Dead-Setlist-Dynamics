"""Look up neighbors or score a pair from the fitted setlist similarity index."""
import argparse
import json
from pathlib import Path
from math import sqrt
from scipy.sparse import load_npz


def resolve(rows, query):
    matches = [i for i, r in enumerate(rows) if query in (r['date'], r['show_id'])]
    if len(matches) != 1:
        identifiers = ', '.join(rows[i]['show_id'] for i in matches)
        raise ValueError(f'{query}: {len(matches)} eligible shows. Matching IDs: {identifiers}')
    return matches[0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('index', type=Path)
    parser.add_argument('show', help='Show ID or unambiguous YYYY-MM-DD')
    parser.add_argument('other', nargs='?', help='Second show ID or date for a pair comparison')
    args = parser.parse_args()
    rows = json.loads((args.index / 'neighbors.json').read_text())
    try:
        a = resolve(rows, args.show)
        if args.other is None:
            print(json.dumps(rows[a], indent=2))
            return
        b = resolve(rows, args.other)
    except ValueError as err:
        parser.error(str(err))
    index = json.loads((args.index / 'vector-index.json').read_text())
    assert all(index['show_ids'][i] == rows[i]['show_id'] for i in (a, b))
    vectors = load_npz(args.index / 'show-vectors.npz')
    similarity = min(1., float(vectors[a].multiply(vectors[b]).sum()))
    print(json.dumps({'shows': [rows[a]['show_id'], rows[b]['show_id']], 'cosine_similarity': similarity,
                      'euclidean_distance': sqrt(max(0., 2 - 2 * similarity))}, indent=2))


if __name__ == '__main__':
    main()
