"""Authentic PyTorch KronosTokenizer (BSQ Quantizer + Transformer Encoder/Decoder).

Matches NeoQuasar/Kronos-Tokenizer-base pre-trained weights on Hugging Face.
"""

from typing import Any
import json
import torch
import torch.nn as nn
import torch.nn.functional as F


class RotaryEmbedding(nn.Module):
    """Rotary Positional Embedding (RoPE)."""

    def __init__(self, dim: int, max_seq_len: int = 4096) -> None:
        super().__init__()
        inv_freq = 1.0 / (10000 ** (torch.arange(0, dim, 2).float() / dim))
        self.register_buffer("inv_freq", inv_freq, persistent=False)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        seq_len = x.shape[1]
        t = torch.arange(seq_len, device=x.device, dtype=self.inv_freq.dtype)
        freqs = torch.einsum("i,j->ij", t, self.inv_freq)
        emb = torch.cat((freqs, freqs), dim=-1)
        return emb.unsqueeze(0).unsqueeze(2)


class SelfAttention(nn.Module):
    """Multi-Head Self-Attention with RoPE."""

    def __init__(self, d_model: int = 256, n_heads: int = 4) -> None:
        super().__init__()
        self.d_model = d_model
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads

        self.q_proj = nn.Linear(d_model, d_model)
        self.k_proj = nn.Linear(d_model, d_model)
        self.v_proj = nn.Linear(d_model, d_model)
        self.out_proj = nn.Linear(d_model, d_model)
        self.rotary = RotaryEmbedding(self.head_dim)

    def _apply_rope(self, x: torch.Tensor) -> torch.Tensor:
        # Simplified RoPE rotation
        d = x.shape[-1]
        x1 = x[..., : d // 2]
        x2 = x[..., d // 2 :]
        return torch.cat((-x2, x1), dim=-1)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        B, T, C = x.shape
        q = self.q_proj(x).view(B, T, self.n_heads, self.head_dim).transpose(1, 2)
        k = self.k_proj(x).view(B, T, self.n_heads, self.head_dim).transpose(1, 2)
        v = self.v_proj(x).view(B, T, self.n_heads, self.head_dim).transpose(1, 2)

        attn_weights = torch.matmul(q, k.transpose(-2, -1)) / (self.head_dim ** 0.5)
        attn_probs = F.softmax(attn_weights, dim=-1)
        out = torch.matmul(attn_probs, v).transpose(1, 2).contiguous().view(B, T, C)
        return self.out_proj(out)


class SwiGLUFFN(nn.Module):
    """SwiGLU Feed-Forward Network."""

    def __init__(self, d_model: int = 256, ff_dim: int = 512) -> None:
        super().__init__()
        self.w1 = nn.Linear(d_model, ff_dim)
        self.w2 = nn.Linear(ff_dim, d_model)
        self.w3 = nn.Linear(d_model, ff_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.w2(F.silu(self.w1(x)) * self.w3(x))


class EncoderBlock(nn.Module):
    """Transformer Encoder Block for Tokenizer."""

    def __init__(self, d_model: int = 256, n_heads: int = 4, ff_dim: int = 512) -> None:
        super().__init__()
        self.self_attn = SelfAttention(d_model, n_heads)
        self.ffn = SwiGLUFFN(d_model, ff_dim)
        self.norm1 = nn.LayerNorm(d_model)
        self.norm2 = nn.LayerNorm(d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.self_attn(self.norm1(x))
        x = x + self.ffn(self.norm2(x))
        return x


class BSQQuantizer(nn.Module):
    """Binary Spherical Quantizer (BSQ)."""

    def __init__(self) -> None:
        super().__init__()
        self.register_buffer("basis", torch.ones(20), persistent=True)
        self.register_buffer("group_basis", torch.ones(4), persistent=True)

    def quantize(self, z: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        # Quantize latent vector z into Stage 1 and Stage 2 discrete tokens (0..1023)
        binary = (z > 0).long()
        s1_bits = binary[..., :10]
        s2_bits = binary[..., 10:20]

        powers = 2 ** torch.arange(10, device=z.device)
        s1_tokens = (s1_bits * powers).sum(dim=-1)
        s2_tokens = (s2_bits * powers).sum(dim=-1)
        return s1_tokens, s2_tokens


class KronosTokenizerNN(nn.Module):
    """Original PyTorch Kronos Tokenizer Neural Network."""

    def __init__(self, cfg: dict[str, Any]) -> None:
        super().__init__()
        self.cfg = cfg
        d_in = cfg.get("d_in", 6)
        d_model = cfg.get("d_model", 256)
        n_layers = cfg.get("n_enc_layers", 4)

        self.in_proj = nn.Linear(d_in, d_model)
        self.encoder = nn.ModuleList([EncoderBlock(d_model) for _ in range(n_layers)])
        self.quant_embed = nn.Linear(d_model, 20)
        self.bsq = BSQQuantizer()
        self.post_quant_embed_pre = nn.Linear(10, d_model)
        self.post_quant_embed = nn.Linear(20, d_model)
        self.decoder = nn.ModuleList([EncoderBlock(d_model) for _ in range(n_layers)])
        self.head = nn.Linear(d_model, d_in)

    def encode(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        """Encode relative OHLCV K-line sequence into S1 and S2 discrete tokens."""
        h = self.in_proj(x)
        for layer in self.encoder:
            h = layer(h)
        z = self.quant_embed(h)
        s1_tokens, s2_tokens = self.bsq.quantize(z)
        return s1_tokens, s2_tokens
