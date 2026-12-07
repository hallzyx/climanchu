"""Arquitectura DirectGFSConvNeXtUNet (exp08), idéntica a la del notebook de entrenamiento.

Única diferencia de implementación: los mapas estáticos (relieve, coordenadas) se
registran como buffers del módulo en lugar de variables globales. Los buffers no se
guardan en el state_dict (persistent=False), por lo que los pesos entrenados cargan igual.
"""
from __future__ import annotations

import math

import torch
import torch.nn as nn
import torch.nn.functional as F

from .features import IDX_T0, IDX_TM3, IDX_TP3, OFFSETS, Statics


class LayerNorm2d(nn.Module):
    def __init__(self, c, eps=1e-6):
        super().__init__()
        self.weight = nn.Parameter(torch.ones(c))
        self.bias = nn.Parameter(torch.zeros(c))
        self.eps = eps

    def forward(self, x):
        u = x.mean(1, keepdim=True)
        s = (x - u).pow(2).mean(1, keepdim=True)
        return self.weight[:, None, None] * ((x - u) / torch.sqrt(s + self.eps)) + self.bias[:, None, None]


class ConvNeXtFiLMBlock(nn.Module):
    def __init__(self, c, k=7, cond_dim=8, expand=2, dropout=0.08):
        super().__init__()
        self.dw = nn.Conv2d(c, c, kernel_size=k, padding=k // 2, groups=c)
        self.norm = LayerNorm2d(c)
        self.film = nn.Linear(cond_dim, c * 2)
        self.pw1 = nn.Conv2d(c, c * expand, 1)
        self.pw2 = nn.Conv2d(c * expand, c, 1)
        self.drop = nn.Dropout2d(dropout) if dropout > 0 else nn.Identity()
        self.gamma = nn.Parameter(1e-2 * torch.ones(1, c, 1, 1))

    def forward(self, x, cond):
        h = self.norm(self.dw(x))
        g, b = self.film(cond).chunk(2, dim=1)
        h = h * (1.0 + g[..., None, None]) + b[..., None, None]
        h = self.pw2(self.drop(F.gelu(self.pw1(h))))
        return x + self.gamma * h


class SpatialTransformerBlock(nn.Module):
    def __init__(self, c, heads=4, dropout=0.08):
        super().__init__()
        self.norm1 = nn.LayerNorm(c)
        self.attn = nn.MultiheadAttention(c, heads, dropout=dropout, batch_first=True)
        self.norm2 = nn.LayerNorm(c)
        self.mlp = nn.Sequential(nn.Linear(c, c * 2), nn.GELU(), nn.Dropout(dropout), nn.Linear(c * 2, c))

    def forward(self, x):
        B, C, H, W = x.shape
        t = x.flatten(2).transpose(1, 2)
        h = self.norm1(t)
        a, _ = self.attn(h, h, h, need_weights=False)
        t = t + a
        t = t + self.mlp(self.norm2(t))
        return t.transpose(1, 2).reshape(B, C, H, W)


class DirectGFSConvNeXtUNet(nn.Module):
    def __init__(self, statics: Statics, n_steps=len(OFFSETS), gfs_w=96, base_c=64, n_static=12, dropout=0.08):
        super().__init__()
        self.register_buffer("GRID", statics.grid, persistent=False)
        self.register_buffer("STATIC_WRF", statics.static_wrf, persistent=False)
        self.register_buffer("DZ_DX", statics.dz_dx, persistent=False)
        self.register_buffer("DZ_DY", statics.dz_dy, persistent=False)
        self.register_buffer("GFS_COORDS", statics.gfs_coords, persistent=False)

        cond_dim = 8
        in_gfs = n_steps * 8 + 16 + cond_dim + 2
        self.gfs_stem = nn.Sequential(nn.Conv2d(in_gfs, gfs_w, 3, padding=1), LayerNorm2d(gfs_w), nn.GELU())
        self.gfs_b1 = ConvNeXtFiLMBlock(gfs_w, k=5, cond_dim=cond_dim, dropout=dropout)
        self.gfs_b2 = ConvNeXtFiLMBlock(gfs_w, k=5, cond_dim=cond_dim, dropout=dropout)
        self.gfs_attn = SpatialTransformerBlock(gfs_w, heads=4, dropout=dropout)

        self.static_emb = nn.Parameter(torch.zeros(1, n_static, 70, 35))
        nn.init.normal_(self.static_emb, std=0.015)
        self.static_drop = nn.Dropout2d(0.15)

        in_wrf = gfs_w + 8 + 8 + 8 + 16 + 3 + 12 + cond_dim + n_static
        self.stem = nn.Sequential(nn.Conv2d(in_wrf, base_c, 3, padding=1), LayerNorm2d(base_c), nn.GELU())
        self.e1a = ConvNeXtFiLMBlock(base_c, k=7, cond_dim=cond_dim, dropout=dropout)
        self.e1b = ConvNeXtFiLMBlock(base_c, k=7, cond_dim=cond_dim, dropout=dropout)

        self.down1 = nn.Sequential(nn.Conv2d(base_c, base_c * 2, 2, stride=2), LayerNorm2d(base_c * 2))
        self.e2a = ConvNeXtFiLMBlock(base_c * 2, k=7, cond_dim=cond_dim, dropout=dropout)
        self.e2b = ConvNeXtFiLMBlock(base_c * 2, k=7, cond_dim=cond_dim, dropout=dropout)

        self.down2 = nn.Sequential(nn.Conv2d(base_c * 2, base_c * 3, 2, stride=2), LayerNorm2d(base_c * 3))
        self.e3a = ConvNeXtFiLMBlock(base_c * 3, k=5, cond_dim=cond_dim, dropout=dropout)

        self.down3 = nn.Sequential(nn.Conv2d(base_c * 3, base_c * 4, 2, stride=2), LayerNorm2d(base_c * 4))
        self.bot_t1 = SpatialTransformerBlock(base_c * 4, heads=8, dropout=dropout)
        self.bot_t2 = SpatialTransformerBlock(base_c * 4, heads=8, dropout=dropout)

        self.up3 = nn.Conv2d(base_c * 7, base_c * 3, 1)
        self.d3 = ConvNeXtFiLMBlock(base_c * 3, k=5, cond_dim=cond_dim, dropout=dropout)
        self.up2 = nn.Conv2d(base_c * 5, base_c * 2, 1)
        self.d2 = ConvNeXtFiLMBlock(base_c * 2, k=7, cond_dim=cond_dim, dropout=dropout)
        self.up1 = nn.Conv2d(base_c * 3, base_c, 1)
        self.d1a = ConvNeXtFiLMBlock(base_c, k=7, cond_dim=cond_dim, dropout=dropout)
        self.d1b = ConvNeXtFiLMBlock(base_c, k=7, cond_dim=cond_dim, dropout=dropout)

        self.head = nn.Sequential(nn.Conv2d(base_c + 12, base_c, 3, padding=1), nn.GELU(), nn.Conv2d(base_c, 4, 1))

    def forward(self, x, ctx, h):
        B, K = x.shape[0], x.shape[1]
        a1 = 2.0 * math.pi * h / 24.0
        a2 = 4.0 * math.pi * h / 24.0
        a3 = 6.0 * math.pi * h / 24.0
        lead = h / 24.0
        is00 = (h < 0.5).float()
        cond = torch.stack(
            [torch.sin(a1), torch.cos(a1), torch.sin(a2), torch.cos(a2), torch.sin(a3), torch.cos(a3), lead, is00],
            dim=1,
        )

        xg = x.permute(0, 1, 4, 2, 3).reshape(B, K * 8, 17, 13)
        cg = ctx.permute(0, 3, 1, 2)
        fg = self.gfs_stem(
            torch.cat([xg, cg, cond[..., None, None].expand(B, 8, 17, 13), self.GFS_COORDS.expand(B, -1, -1, -1)], 1)
        )
        fg = self.gfs_attn(self.gfs_b2(self.gfs_b1(fg, cond), cond))

        grid_b = self.GRID.expand(B, -1, -1, -1)
        f_up = F.grid_sample(fg, grid_b, mode="bilinear", align_corners=True)

        x0 = x[:, IDX_T0].permute(0, 3, 1, 2)
        d_prev = (x[:, IDX_T0] - x[:, IDX_TM3]).permute(0, 3, 1, 2)
        d_next = (x[:, IDX_TP3] - x[:, IDX_T0]).permute(0, 3, 1, 2)
        raw_up = F.grid_sample(torch.cat([x0, d_prev, d_next, cg], 1), grid_b, mode="bilinear", align_corners=True)

        u_up, v_up = raw_up[:, 2:3], raw_up[:, 3:4]
        orog = torch.cat(
            [u_up * self.DZ_DX + v_up * self.DZ_DY, -u_up * self.DZ_DY + v_up * self.DZ_DX, torch.sqrt(u_up**2 + v_up**2 + 1e-6)],
            1,
        )
        topo = self.STATIC_WRF.expand(B, -1, -1, -1)

        z = torch.cat(
            [f_up, raw_up, orog, topo, cond[..., None, None].expand(B, 8, 70, 35),
             self.static_drop(self.static_emb.expand(B, -1, -1, -1))],
            1,
        )
        z = F.pad(z, (2, 3, 1, 1), mode="replicate")

        s1 = self.e1b(self.e1a(self.stem(z), cond), cond)
        s2 = self.e2b(self.e2a(self.down1(s1), cond), cond)
        s3 = self.e3a(self.down2(s2), cond)
        b = self.bot_t2(self.bot_t1(self.down3(s3)))

        u3 = self.d3(self.up3(torch.cat([F.interpolate(b, size=s3.shape[-2:], mode="bilinear", align_corners=False), s3], 1)), cond)
        u2 = self.d2(self.up2(torch.cat([F.interpolate(u3, size=s2.shape[-2:], mode="bilinear", align_corners=False), s2], 1)), cond)
        u1 = self.d1b(self.d1a(self.up1(torch.cat([F.interpolate(u2, size=s1.shape[-2:], mode="bilinear", align_corners=False), s1], 1)), cond), cond)

        feat = u1[:, :, 1:71, 2:37]
        return self.head(torch.cat([feat, topo], 1)).permute(0, 2, 3, 1)
