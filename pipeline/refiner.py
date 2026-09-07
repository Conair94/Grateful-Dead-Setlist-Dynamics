"""Build a new provenance-qualified catalog without debut-era normalization."""
import argparse
from pathlib import Path

from pipeline.coordinator import average_features, check_for_outliers
from pipeline.provenance import feature_status, load_feature_catalog, output_filename
from setlist.io import ROOT, write_json


def refine_song_data(data):
    """Retain all assertions; flagged or unreviewed vectors are not silently repaired."""
    result = dict(data)
    versions = data.get('raw_versions', [])
    issues = check_for_outliers(versions)
    if versions:
        result['average_features'] = average_features([v['features'] for v in versions])
    result.pop('normalized_features', None)
    result.pop('era', None)
    result.pop('refined_from_n_versions', None)
    result['outlier_flag'] = bool(issues) or bool(data.get('outlier_flag'))
    result['refinement'] = {'version': 2, 'method': 'all-version descriptive average; review before model use',
                            'normalization': 'none; fit transformations inside model training folds'}
    result['feature_status'] = feature_status(result)
    return result, issues


def refine(input_dir, output_dir):
    input_dir, output_dir = Path(input_dir), Path(output_dir)
    if input_dir.resolve() == output_dir.resolve() or output_dir.exists():
        raise ValueError('Choose a NEW refinement directory; previous feature snapshots are preserved')
    catalog = load_feature_catalog(input_dir)
    if not catalog:
        raise ValueError('No feature records in input directory')
    output_dir.mkdir(parents=True)
    review = []
    for title, data in catalog.items():
        result, issues = refine_song_data(data)
        write_json(output_dir / output_filename(title, 'refined'), result, pretty=True)
        if issues or result['feature_status'] != 'verified':
            review.append({'song_title': title, 'feature_status': result['feature_status'], 'reasons': issues or ['provenance_unverified']})
    write_json(output_dir / 'review_manifest.json', review, pretty=True)
    return review


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--input-dir', type=Path, default=ROOT / 'data/processed')
    parser.add_argument('--output-dir', type=Path, required=True)
    args = parser.parse_args()
    print(f'{len(refine(args.input_dir, args.output_dir))} records require review')


if __name__ == '__main__':
    main()
