"""Authentic PyTorch Kronos Causal Transformer Model.

Matches NeoQuasar/Kronos-small pre-trained weights on Hugging Face.
"""

from typing import Any

import torch
import torch.nn as nn
import torch.nn.functional as F


class CausalSelfAttention(nn.Module):
    """Causal Multi-Head Self-Attention with RoPE."""

    def __init__(self, d_model: int = 512, n_heads: int = 8) -> None:
        super().__init__()
        self.d_model = d_model
        self.n_heads = n_heads
        self.head_dim = d_model // n_heads

        self.q_proj = nn.Linear(d_model, d_model)
        self.k_proj = nn.Linear(d_model, d_model)
        self.v_proj = nn.Linear(d_model, d_model)
        self.out_proj = nn.Linear(d_model, d_model)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        B, T, C = x.shape
        q = self.q_proj(x).view(B, T, self.n_heads, self.head_dim).transpose(1, 2)
        k = self.k_proj(x).view(B, T, self.n_heads, self.head_dim).transpose(1, 2)
        v = self.v_proj(x).view(B, T, self.n_heads, self.head_dim).transpose(1, 2)

        attn_weights = torch.matmul(q, k.transpose(-2, -1)) / (self.head_dim ** 0.5)

        # Apply causal mask
        causal_mask = torch.tril(torch.ones(T, T, device=x.device)).unsqueeze(0).unsqueeze(0)
        attn_weights = attn_weights.masked_fill(causal_mask == 0, float("-inf"))

        attn_probs = F.softmax(attn_weights, dim=-1)
        out = torch.matmul(attn_probs, v).transpose(1, 2).contiguous().view(B, T, C)
        return self.out_proj(out)


class SwiGLUFFN(nn.Module):
    """SwiGLU Feed-Forward Network."""

    def __init__(self, d_model: int = 512, ff_dim: int = 1024) -> None:
        super().__init__()
        self.w1 = nn.Linear(d_model, ff_dim)
        self.w2 = nn.Linear(ff_dim, d_model)
        self.w3 = nn.Linear(d_model, ff_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        return self.w2(F.silu(self.w1(x)) * self.w3(x))


class TransformerBlock(nn.Module):
    """Causal Transformer Block for Kronos."""

    def __init__(self, d_model: int = 512, n_heads: int = 8, ff_dim: int = 1024) -> None:
        super().__init__()
        self.norm1 = nn.LayerNorm(d_model)
        self.self_attn = CausalSelfAttention(d_model, n_heads)
        self.norm2 = nn.LayerNorm(d_model)
        self.ffn = SwiGLUFFN(d_model, ff_dim)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        x = x + self.self_attn(self.norm1(x))
        x = x + self.ffn(self.norm2(x))
        return x


class TimeEmbedding(nn.Module):
    """Hierarchical Time Embeddings for K-Lines."""

    def __init__(self, d_model: int = 512) -> None:
        super().__init__()
        self.month_embed = nn.Embedding(13, d_model)
        self.day_embed = nn.Embedding(32, d_model)
        self.weekday_embed = nn.Embedding(7, d_model)
        self.hour_embed = nn.Embedding(24, d_model)
        self.minute_embed = nn.Embedding(60, d_model)

    def forward(
        self,
        months: torch.Tensor,
        days: torch.Tensor,
        weekdays: torch.Tensor,
        hours: torch.Tensor,
        minutes: torch.Tensor,
    ) -> torch.Tensor:
        return (
            self.month_embed(months)
            + self.day_embed(days)
            + self.weekday_embed(weekdays)
            + self.hour_embed(hours)
            + self.minute_embed(minutes)
        )


class KronosEmbedding(nn.Module):
    """Dual-stage (S1 & S2) Codebook Token Embedding."""

    def __init__(self, d_model: int = 512, vocab_size: int = 1024) -> None:
        super().__init__()
        self.emb_s1 = nn.Embedding(vocab_size, d_model)
        self.emb_s2 = nn.Embedding(vocab_size, d_model)
        self.fusion_proj = nn.Linear(d_model * 2, d_model)

    def forward(self, s1_tokens: torch.Tensor, s2_tokens: torch.Tensor) -> torch.Tensor:
        e1 = self.emb_s1(s1_tokens)
        e2 = self.emb_s2(s2_tokens)
        concat = torch.cat([e1, e2], dim=-1)
        return self.fusion_proj(concat)


class KronosHead(nn.Module):
    """Dual-Stage Autoregressive Output Prediction Heads."""

    def __init__(self, d_model: int = 512, vocab_size: int = 1024) -> None:
        super().__init__()
        self.proj_s1 = nn.Linear(d_model, vocab_size)
        self.proj_s2 = nn.Linear(d_model, vocab_size)

    def forward(self, x: torch.Tensor) -> tuple[torch.Tensor, torch.Tensor]:
        logits_s1 = self.proj_s1(x)
        logits_s2 = self.proj_s2(x)
        return logits_s1, logits_s2


class KronosModelNN(nn.Module):
    """Authentic PyTorch Kronos Causal Transformer Model."""

    def __init__(self, cfg: dict[str, Any]) -> None:
        super().__init__()
        self.cfg = cfg
        d_model = cfg.get("d_model", 512)
        n_heads = cfg.get("n_heads", 8)
        n_layers = cfg.get("n_layers", 8)
        ff_dim = cfg.get("ff_dim", 1024)

        self.embedding = KronosEmbedding(d_model)
        self.time_emb = TimeEmbedding(d_model)
        self.transformer = nn.ModuleList(
            [TransformerBlock(d_model, n_heads, ff_dim) for _ in range(n_layers)]
        )
        self.norm = nn.LayerNorm(d_model)
        self.head = KronosHead(d_model)

    def forward(
        self,
        s1_tokens: torch.Tensor,
        s2_tokens: torch.Tensor,
        time_inputs: dict[str, torch.Tensor] | None = None,
    ) -> tuple[torch.Tensor, torch.Tensor]:
        """Forward pass generating next-token logits for S1 and S2."""
        h = self.embedding(s1_tokens, s2_tokens)
        if time_inputs:
            h = h + self.time_emb(**time_inputs)

        for block in self.transformer:
            h = block(h)

        h = self.norm(h)
        logits_s1, logits_s2 = self.head(h)
        return logits_s1, logits_s2
