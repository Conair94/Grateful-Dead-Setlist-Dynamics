"""Align five experiments by source identities and compute paired test comparisons."""
import argparse
import json
from pathlib import Path

from models.setlist_forecasting.dataset import load_corpus
from models.setlist_forecasting.train import paired_date_bootstrap, summarize
from models.setlist_forecasting.transformer import load_checkpoint
from setlist.io import write_json


def read(path):
    return json.loads(path.read_text())


def summarize_batch(batch, pilot):
    corp = load_corpus(split='era-stratified')
    base = read(pilot / 'predictions.json')
    reference = base['context-bigram']
    eligible = {s['show_id']: [j+1 for j,t in enumerate(s['tokens']) if t >= corp.first_song_id][:3]
                for s in corp.splits['test'] if sum(t >= corp.first_song_id for t in s['tokens']) >= 4}
    results = {}
    for name in ('context-bigram', 'tiny', 'year', 'capacity', 'trigram', 'position', 'blend'):
        dest = pilot if name in ('context-bigram', 'tiny') else batch / name
        if name in ('context-bigram', 'tiny', 'year', 'capacity'):
            manifest = read(dest / 'manifest.json')
            data = base if dest == pilot else read(dest / 'predictions.json')
            if name == 'context-bigram':
                rows = reference
                val = manifest['selected_baselines'][name]['validation_show_mean_song_nll']
                settings = {'alpha': manifest['selected_baselines'][name]['alpha']}
            else:
                rows = data['transformer']
                net, ckpt = load_checkpoint(dest / 'checkpoint.pt')
                ep = ckpt['best_epoch']
                val = ckpt['training_history'][ep-1]['validation']['song']['show_mean_nll']
                settings = {key:manifest['neural_training'][key] for key in
                            ('parameters','best_epoch','epochs_run','training_seconds')}
                assert sum(p.numel() for p in net.parameters()) == settings['parameters']
                assert ep == settings['best_epoch']
        else:
            fit = read(dest / 'fit.json')
            manifest, rows = fit['source'], read(dest / 'predictions.json')
            val = fit['validation_show_mean_song_nll']
            settings = {key:fit[key] for key in ('weight','elapsed_seconds')}
        assert manifest['split_ids'] == corp.manifest['split_ids']
        assert manifest['source_sha256'] == corp.manifest['source_sha256']
        # Year prefix uses a different vocabulary offset. Align every outcome by its original ID.
        aligned, positions = [], [[], [], []]
        for a,b in zip(rows, reference, strict=True):
            assert (a['show_id'], a['position'], a['source_target']) == (b['show_id'], b['position'], b['source_target'])
            row = dict(a, target=b['target'])
            aligned.append(row)
            for k, pos in enumerate(eligible.get(a['show_id'], [])):
                if a['position']==pos:
                    positions[k].append(row)
        total = summarize(aligned,corp.first_song_id)['song']
        assert total['n']==3810 and all(len(x)==197 for x in positions)
        results[name] = {'validation_show_mean_nll':val, 'settings':settings, 'test_song':total,
                         'minus_original_context':paired_date_bootstrap(aligned,reference,corp.first_song_id),
                         'next_after_opening': [summarize(x,corp.first_song_id)['song'] for x in positions]}
    write_json(batch / 'comparison.json',results,pretty=True)


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('batch',type=Path)
    parser.add_argument('pilot',type=Path)
    args = parser.parse_args()
    summarize_batch(args.batch,args.pilot)
