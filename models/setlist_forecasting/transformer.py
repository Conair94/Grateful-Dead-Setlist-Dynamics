"""Small causal (GPT-style) transformer for next-song prediction.

Design choices, sized for a ~45k-token corpus (tiny by language-model
standards -- the danger here is overfitting, not underfitting):

- decoder-only with a causal attention mask: each position can only attend
  to earlier songs in the show, which is exactly the forecasting setup.
- weight tying between the input embedding and the output projection,
  a standard small-data regularizer (Press & Wolf 2017).
- optional feature-augmented embeddings: token embedding + a linear
  projection of the song's reviewed, training-normalized acoustic descriptors, so sonically
  similar songs share embedding space even when one is rare.
- learned positional embeddings (shows are short; max ~64 positions).
"""
import math
import torch
import torch.nn as nn


class SetlistTransformer(nn.Module):
    def __init__(self, vocab_size, d_model=128, n_heads=4, n_layers=3,
                 d_ff=256, dropout=0.3, max_len=64,
                 feature_matrix=None, pad_id=0, output_ids=None):
        super().__init__()
        self.pad_id = pad_id
        self.max_len = max_len
        if output_ids is None:
            output_ids = [i for i in range(vocab_size) if i != pad_id]
        if not output_ids or pad_id in output_ids:
            raise ValueError('Output support must be nonempty and exclude padding')
        self.config = dict(vocab_size=vocab_size, d_model=d_model, n_heads=n_heads,
                           n_layers=n_layers, d_ff=d_ff, dropout=dropout,
                           max_len=max_len, pad_id=pad_id, output_ids=list(output_ids))
        allowed = torch.zeros(vocab_size, dtype=torch.bool)
        allowed[output_ids] = True
        self.register_buffer('allowed_outputs', allowed)

        self.token_emb = nn.Embedding(vocab_size, d_model, padding_idx=pad_id)
        self.pos_emb = nn.Embedding(max_len, d_model)
        self.drop = nn.Dropout(dropout)

        if feature_matrix is not None:
            feats = torch.as_tensor(feature_matrix, dtype=torch.float32)
            self.register_buffer("song_features", feats)
            self.feat_proj = nn.Linear(feats.shape[1], d_model)
        else:
            self.song_features = None
            self.feat_proj = None

        layer = nn.TransformerEncoderLayer(
            d_model=d_model, nhead=n_heads, dim_feedforward=d_ff,
            dropout=dropout, batch_first=True, norm_first=True)
        self.encoder = nn.TransformerEncoder(layer, num_layers=n_layers, enable_nested_tensor=False)
        self.norm = nn.LayerNorm(d_model)

        self.head = nn.Linear(d_model, vocab_size, bias=False)
        self.head.weight = self.token_emb.weight  # weight tying

    def forward(self, x):
        B, T = x.shape
        pos = torch.arange(T, device=x.device).unsqueeze(0)
        h = self.token_emb(x) + self.pos_emb(pos)
        if self.feat_proj is not None:
            h = h + self.feat_proj(self.song_features[x])
        h = self.drop(h)

        causal = torch.triu(torch.ones(T, T, dtype=torch.bool, device=x.device), diagonal=1)
        pad_mask = x == self.pad_id
        h = self.encoder(h, mask=causal, src_key_padding_mask=pad_mask,
                         is_causal=True)
        return self.head(self.norm(h)).masked_fill(~self.allowed_outputs, -torch.inf)

    @torch.no_grad()
    def generate(self, prefix_ids, end_id, max_new=40, temperature=1.0,
                 forbid_repeats=None, device="cpu"):
        """Sample a continuation. forbid_repeats: set of token ids that may
        appear at most once per show (the band rarely repeats a song)."""
        if temperature <= 0 or max_new < 0 or not prefix_ids:
            raise ValueError('Positive temperature, nonnegative length and a nonempty prefix are required')
        self.eval()
        seq = list(prefix_ids)
        seen = set(seq)
        for _ in range(max_new):
            x = torch.tensor([seq[-self.max_len:]], device=device)
            logits = self(x)[0, -1] / temperature
            if forbid_repeats:
                for tok in seen & forbid_repeats:
                    logits[tok] = -float("inf")
            logits[self.pad_id] = -float("inf")
            if not torch.isfinite(logits).any():
                raise ValueError('Generation constraints removed every candidate')
            probs = torch.softmax(logits, dim=-1)
            nxt = torch.multinomial(probs, 1).item()
            seq.append(nxt)
            seen.add(nxt)
            if nxt == end_id:
                break
        return seq


def load_checkpoint(path, device="cpu"):
    """Reload an inference checkpoint without inferring architecture from external data."""
    checkpoint = torch.load(path, map_location=device, weights_only=True)
    if checkpoint.get('format_version') != 2:
        raise ValueError('Legacy checkpoint lacks the required configuration; rerun training')
    model = SetlistTransformer(**checkpoint['config'], feature_matrix=checkpoint['feature_matrix']).to(device)
    model.load_state_dict(checkpoint['state_dict'])
    model.eval()
    return model, checkpoint
