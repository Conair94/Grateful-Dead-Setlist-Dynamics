"""Run reproducible count/transformer comparisons; default to chronological symbolic data."""
import argparse
from datetime import datetime, timezone
import importlib.metadata
import math
from pathlib import Path
import platform
import random
import subprocess
import time

import numpy as np
import torch
import torch.nn as nn

from setlist.io import ROOT, SOURCE_DB, write_json, sha256
from .dataset import load_corpus, PAD, START, END, SET_BREAK, ENCORE_BREAK, UNKNOWN, era_token
from .markov import UnigramModel, MarkovModel, ContextModel
from .transformer import SetlistTransformer


def summarize(records, first_song_id):
    """Pooled targets plus show-level NLL; NEW_SONG is reported separately."""
    result = {}
    for scope in ['all', 'song', 'known_song', 'new_song']:
        selected = [r for r in records if scope == 'all' or
                    (scope == 'song' and r['target'] >= first_song_id) or
                    (scope == 'known_song' and r['target'] > first_song_id) or
                    (scope == 'new_song' and r['target'] == first_song_id)]
        n = len(selected)
        groups = {}
        for row in selected:
            groups.setdefault(row['show_id'], []).append(row['nll'])
        mean = sum(r['nll'] for r in selected) / n if n else None
        result[scope] = {'n': n, 'top1': sum(r['top1'] for r in selected) / n if n else None,
                         'top5': sum(r['top5'] for r in selected) / n if n else None,
                         'nll': mean, 'ppl': math.exp(mean) if mean is not None else None,
                         'show_mean_nll': float(np.mean([np.mean(v) for v in groups.values()])) if groups else None}
    return result


def count_records(model, shows, *, save_odds=False):
    records = []
    for show in shows:
        for i in range(2, len(show['tokens'])):
            probs = model.next_distribution(show['tokens'][:i])
            ranking = np.argsort(-probs, kind='stable')[:min(5, len(model.output_ids))]
            target = show['tokens'][i]
            records.append({'show_id': show['show_id'], 'date': show['date'], 'position': i,
                            'target': target, 'source_target': show['source_tokens'][i],
                            'nll': -math.log(max(float(probs[target]), 1e-300)),
                            'top1': bool(ranking[0] == target), 'top5': bool(target in ranking)})
            if save_odds:
                records[-1]['ranked'] = [(int(t), float(probs[t])) for t in ranking]
    return records


def eval_count_model(model, shows, first_song_id):
    return summarize(count_records(model, shows), first_song_id)


def make_batch(shows, pad_id, device, max_len=128):
    length = max(len(s['tokens']) for s in shows) - 1
    if length > max_len:
        raise ValueError('Sequence exceeds configured max_len; choose and record a larger model context')
    x = torch.full((len(shows), length), pad_id, dtype=torch.long)
    y = torch.full_like(x, pad_id)
    for b, show in enumerate(shows):
        tokens = torch.tensor(show['tokens'], dtype=torch.long)
        x[b, :len(tokens) - 1], y[b, :len(tokens) - 1] = tokens[:-1], tokens[1:]
    return x.to(device), y.to(device)


@torch.no_grad()
def transformer_records(model, shows, device, batch_size=64, *, save_odds=False):
    model.eval()
    records = []
    for start in range(0, len(shows), batch_size):
        batch = shows[start:start + batch_size]
        x, _ = make_batch(batch, model.pad_id, device, model.max_len)
        logits = model(x)
        logp = torch.log_softmax(logits, -1).cpu()
        ranking = logits.topk(min(5, int(model.allowed_outputs.sum())), dim=-1).indices.cpu()
        if save_odds:
            top_probs = logp.gather(-1, ranking).exp()
        for b, show in enumerate(batch):
            for j in range(1, len(show['tokens']) - 1):
                target = show['tokens'][j + 1]
                top = ranking[b, j].tolist()
                records.append({'show_id': show['show_id'], 'date': show['date'], 'position': j + 1,
                                'target': target, 'source_target': show['source_tokens'][j + 1],
                                'nll': -logp[b, j, target].item(),
                                'top1': top[0] == target, 'top5': target in top})
                if save_odds:
                    records[-1]['ranked'] = list(zip(top, top_probs[b, j].tolist()))
    return records


def eval_transformer(model, shows, first_song_id, device, batch_size=64):
    return summarize(transformer_records(model, shows, device, batch_size), first_song_id)


def paired_date_bootstrap(a, b, first_song_id, seed=42, repeats=1000):
    """Paired date clusters preserve multiple shows per day; not a tour-independence claim."""
    def means(records):
        shows = {}
        for r in records:
            if r['target'] >= first_song_id:
                shows.setdefault((r['date'], r['show_id']), []).append(r['nll'])
        return {key: float(np.mean(vals)) for key, vals in shows.items()}
    left, right = means(a), means(b)
    if left.keys() != right.keys():
        raise ValueError('Paired comparisons require identical shows')
    dates = {}
    for key in left:
        dates.setdefault(key[0], []).append(left[key] - right[key])
    blocks = list(dates.values())
    if not blocks:
        return None
    sums = np.array([sum(v) for v in blocks])
    counts = np.array([len(v) for v in blocks])
    rng = np.random.default_rng(seed)
    samples = rng.integers(0, len(blocks), size=(repeats, len(blocks)))
    estimates = sums[samples].sum(1) / counts[samples].sum(1)
    return {'mean_nll_difference': float(sums.sum() / counts.sum()),
            'ci95': np.quantile(estimates, [.025, .975]).tolist(),
            'cluster': 'date', 'clusters': len(blocks), 'bootstrap_repeats': repeats}


def train_transformer(corpus, train_shows, val_shows, device, use_features=False,
                      epochs=60, batch_size=32, lr=3e-4, seed=42, model_config=None):
    if epochs < 1 or batch_size < 1:
        raise ValueError('Epochs and batch size must be positive')
    random.seed(seed)
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    config = {'vocab_size': corpus.vocab_size, 'max_len': 128,
              'pad_id': corpus.token_to_id[PAD], 'output_ids': corpus.output_ids,
              **(model_config or {})}
    model = SetlistTransformer(**config, feature_matrix=corpus.features if use_features else None).to(device)
    parameter_count = sum(p.numel() for p in model.parameters() if p.requires_grad)
    print(f'{parameter_count:,} trainable parameters on {device}', flush=True)
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=.01)
    loss_fn = nn.CrossEntropyLoss(ignore_index=-100, label_smoothing=.05)
    outputs = torch.tensor(corpus.output_ids, device=device)
    mapping = torch.full((corpus.vocab_size,), -100, dtype=torch.long, device=device)
    mapping[outputs] = torch.arange(len(outputs), device=device)
    best, best_state, bad, history = float('inf'), None, 0, []
    for epoch in range(epochs):
        epoch_start = time.perf_counter()
        model.train()
        order = rng.permutation(len(train_shows))
        for i in range(0, len(order), batch_size):
            batch = [train_shows[j] for j in order[i:i + batch_size]]
            x, y = make_batch(batch, model.pad_id, device, model.max_len)
            # Smooth only over legal targets; ignore era->START and padding consistently.
            logits = model(x).index_select(-1, outputs)
            loss = loss_fn(logits.reshape(-1, len(outputs)), mapping[y].reshape(-1))
            if not torch.isfinite(loss):
                raise ValueError('Nonfinite training loss')
            opt.zero_grad()
            loss.backward()
            torch.nn.utils.clip_grad_norm_(model.parameters(), 1.)
            opt.step()
        val = eval_transformer(model, val_shows, corpus.first_song_id, device)
        score = val['song']['show_mean_nll']
        seconds = time.perf_counter() - epoch_start
        history.append({'epoch': epoch + 1, 'validation': val, 'seconds': seconds})
        if score < best - 1e-4:
            best, bad = score, 0
            model.best_epoch = epoch + 1
            best_state = {k: v.detach().cpu().clone() for k, v in model.state_dict().items()}
        else:
            bad += 1
        print(f'epoch {epoch + 1}: validation show-mean song NLL {score:.4f} ({seconds:.2f} s)', flush=True)
        if bad >= 8:
            break
    model.load_state_dict(best_state)
    model.training_history = history
    return model


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--db', type=Path, default=SOURCE_DB)
    parser.add_argument('--split', choices=['temporal', 'random', 'era-stratified'], default='temporal')
    parser.add_argument('--calendar', choices=['era', 'year'], default='era')
    parser.add_argument('--vocabulary', choices=['training', 'catalog'], default='training')
    parser.add_argument('--features', action='store_true', help='Require reviewed dated features available before the training cutoff')
    parser.add_argument('--no-features', action='store_true', help='Compatibility flag; symbolic features are already the default')
    parser.add_argument('--refined-dir', type=Path, default=ROOT / 'data/refined')
    parser.add_argument('--counts-only', action='store_true')
    parser.add_argument('--architecture', choices=['default', 'tiny', 'medium'], default='default',
                        help='tiny: one layer, width 32, two heads, FFN 64, context 64; medium: two layers, width 48, four heads, FFN 96, context 64')
    parser.add_argument('--epochs', type=int, default=60)
    parser.add_argument('--seed', type=int, default=42)
    parser.add_argument('--device', default=None)
    parser.add_argument('--run-dir', type=Path)
    parser.add_argument('--save', type=Path, help='Optional additional checkpoint path; must not exist')
    args = parser.parse_args()
    if args.features and args.no_features:
        parser.error('Choose --features or --no-features')
    if args.epochs < 1 or (args.save and args.save.exists()):
        parser.error('Positive epochs and a new --save path are required')
    device = args.device or ('cuda' if torch.cuda.is_available() else 'mps' if torch.backends.mps.is_available() else 'cpu')
    run_dir = args.run_dir or ROOT / 'models/runs' / datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S%fZ')
    if run_dir.exists():
        parser.error('Use a new run directory to preserve previous experiments')
    corpus = load_corpus(args.db, args.refined_dir, args.features, args.split, args.seed, args.vocabulary, args.calendar)
    run_dir.mkdir(parents=True)
    sources = [*Path(__file__).parent.glob('*.py'), *ROOT.glob('setlist/*.py'), ROOT / 'pipeline/provenance.py']
    source_hashes = {str(p.relative_to(ROOT)): sha256(p) for p in sorted(sources)}
    train, val, test = [corpus.splits[k] for k in ['train', 'validation', 'test']]
    print(f'corpus: {len(corpus.shows)} eligible shows; splits {len(train)}/{len(val)}/{len(test)}', flush=True)
    models, selected = {}, {}
    for cls in [UnigramModel, MarkovModel, ContextModel]:
        choices = []
        for alpha in [.01, .1, 1.]:
            kwargs = {'break_ids': [corpus.token_to_id[SET_BREAK], corpus.token_to_id[ENCORE_BREAK]]} if cls is ContextModel else {}
            model = cls(corpus.vocab_size, corpus.output_ids, alpha=alpha, **kwargs).fit(train)
            score = eval_count_model(model, val, corpus.first_song_id)['song']['show_mean_nll']
            choices.append((score, alpha, model))
        score, alpha, models[cls.name] = min(choices, key=lambda c: c[0])
        selected[cls.name] = {'alpha': alpha, 'validation_show_mean_song_nll': score}
    neural_settings = {}
    predictions = {}
    start = time.perf_counter()
    if not args.counts_only:
        config = (dict(n_layers=1, d_model=32, n_heads=2, d_ff=64, max_len=64)
                  if args.architecture == 'tiny' else None)
        if args.architecture == 'medium':
            config = dict(n_layers=2, d_model=48, n_heads=4, d_ff=96, max_len=64)
        model = train_transformer(corpus, train, val, device, args.features, args.epochs,
                                  seed=args.seed, model_config=config)
        neural_settings = {'config': model.config, 'best_epoch': model.best_epoch,
                           'epochs_run': len(model.training_history),
                           'parameters': sum(p.numel() for p in model.parameters() if p.requires_grad),
                           'training_seconds': time.perf_counter() - start}
        predictions['transformer'] = transformer_records(model, test, device, save_odds=True)
        checkpoint = {'format_version': 2, 'config': model.config,
                      'state_dict': {k: v.cpu() for k, v in model.state_dict().items()},
                      'feature_matrix': model.song_features.cpu() if model.song_features is not None else None,
                      'vocab': corpus.vocab, 'titles': corpus.titles, 'manifest': corpus.manifest,
                      'best_epoch': model.best_epoch, 'feature_manifest': corpus.feature_manifest, 'training_history': model.training_history,
                      'seed': args.seed, 'checkpoint_kind': 'best validation model for inference; not optimizer-resumable'}
        torch.save(checkpoint, run_dir / 'checkpoint.pt')
        if args.save:
            args.save.parent.mkdir(parents=True, exist_ok=True)
            torch.save(checkpoint, args.save)
    model_seconds = time.perf_counter() - start
    predictions.update({name: count_records(model, test, save_odds=True) for name, model in models.items()})
    metrics = {name: summarize(rows, corpus.first_song_id) for name, rows in predictions.items()}
    comparisons = {f'{name}_minus_context-bigram': paired_date_bootstrap(rows, predictions['context-bigram'], corpus.first_song_id, args.seed)
                   for name, rows in predictions.items() if name != 'context-bigram'}
    git = subprocess.run(['git', 'rev-parse', 'HEAD'], cwd=ROOT, capture_output=True, text=True)
    status = subprocess.run(['git', 'status', '--porcelain'], cwd=ROOT, capture_output=True, text=True)
    if source_hashes != {str(p.relative_to(ROOT)): sha256(p) for p in sorted(sources)}:
        raise RuntimeError('Source files changed during training; the incomplete run must be repeated')
    manifest = {**corpus.manifest,
                'source_files_sha256': source_hashes,
                'neural_training': neural_settings,
                'training_settings': {'batch_size': 32, 'lr': .0003, 'weight_decay': .01, 'label_smoothing': .05, 'patience': 8}, 'features': corpus.feature_manifest, 'vocab': corpus.vocab,
                'selected_baselines': selected, 'arguments': {k: str(v) if isinstance(v, Path) else v for k, v in vars(args).items()},
                'python': platform.python_version(), 'platform': platform.platform(),
                'packages': {name: importlib.metadata.version(name) for name in ['numpy', 'torch']},
                'git_commit': git.stdout.strip(), 'working_tree_dirty': bool(status.stdout),
                'device': device, 'model_stage_seconds': round(model_seconds, 3)}
    write_json(run_dir / 'manifest.json', manifest, pretty=True)
    write_json(run_dir / 'metrics.json', {'models': metrics, 'paired_comparisons': comparisons}, pretty=True)
    write_json(run_dir / 'predictions.json', predictions)
    for name, m in metrics.items():
        print(f"{name}: song NLL={m['song']['nll']:.4f}, top5={m['song']['top5']:.3f}, known/new targets={m['known_song']['n']}/{m['new_song']['n']}")
    print(f'Run saved to {run_dir}')


if __name__ == '__main__':
    main()
