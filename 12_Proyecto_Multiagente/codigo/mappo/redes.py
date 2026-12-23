"""Redes del MAPPO de locomoción (docs/02_arquitectura_y_redes.md).

  · Actor de pata, COMPARTIDO por las 4 patas (cada una se distingue por su identificador en la observación):
        42 → 256 ReLU → 128 ReLU → 64 tanh → 4 medias  (+ log σ aprendido por acción)
  · Crítico central (solo para entrenar; ve todo el robot y la información privilegiada):
        188 → 512 ReLU → 256 ReLU → 128 tanh → 1
La última capa oculta es tanh: acota lo que llega a la salida. Las capas ocultas se pueden cambiar para la
comparación de candidatas A–D.
"""
from __future__ import annotations

import torch
from torch import nn

ACT = {"relu": nn.ReLU, "tanh": nn.Tanh, "elu": nn.ELU}


def mlp(entradas: int, capas: list, salida: int, ganancia_salida: float) -> nn.Sequential:
    mods, n = [], entradas
    for ancho, act in capas:
        lin = nn.Linear(n, ancho)
        nn.init.orthogonal_(lin.weight, 2 ** 0.5); nn.init.zeros_(lin.bias)
        mods += [lin, ACT[act]()]
        n = ancho
    fin = nn.Linear(n, salida)
    nn.init.orthogonal_(fin.weight, ganancia_salida); nn.init.zeros_(fin.bias)
    return nn.Sequential(*mods, fin)


CANDIDATAS = {
    "A": [(256, "relu"), (128, "tanh")],
    "B": [(256, "relu"), (128, "relu"), (64, "tanh")],          # la propuesta
    "C": [(512, "relu"), (256, "relu"), (128, "tanh")],
    "D": [(256, "elu"), (128, "elu"), (64, "elu")],
}
CRITICO = [(512, "relu"), (256, "relu"), (128, "tanh")]


class ActorPata(nn.Module):
    def __init__(self, dim_obs: int, dim_accion: int = 4, capas: list | None = None, log_std_inicial: float = -0.5):
        super().__init__()
        self.red = mlp(dim_obs, capas or CANDIDATAS["B"], dim_accion, 0.01)
        self.log_std = nn.Parameter(torch.full((dim_accion,), log_std_inicial))

    def distribucion(self, obs: torch.Tensor) -> torch.distributions.Normal:
        return torch.distributions.Normal(self.red(obs), self.log_std.exp().expand(obs.shape[:-1] + (self.log_std.numel(),)))


class CriticoCentral(nn.Module):
    def __init__(self, dim_obs: int, capas: list | None = None):
        super().__init__()
        self.red = mlp(dim_obs, capas or CRITICO, 1, 1.0)

    def forward(self, obs: torch.Tensor) -> torch.Tensor:
        return self.red(obs).squeeze(-1)


class Normalizador:
    """Media y desviación móviles (para observaciones y para el valor, como recomienda MAPPO)."""

    def __init__(self, forma, eps: float = 1e-4):
        self.media = torch.zeros(forma); self.var = torch.ones(forma); self.n = eps

    def actualizar(self, x: torch.Tensor):
        x = x.reshape(-1, *self.media.shape)
        m, v, k = x.mean(0), x.var(0, unbiased=False), x.shape[0]
        d = m - self.media; tot = self.n + k
        self.media = self.media + d * k / tot
        self.var = (self.var * self.n + v * k + d ** 2 * self.n * k / tot) / tot
        self.n = tot

    def __call__(self, x):
        return (x - self.media) / torch.sqrt(self.var + 1e-8)

    def desnormalizar(self, x):
        return x * torch.sqrt(self.var + 1e-8) + self.media

    def estado(self):
        return dict(media=self.media, var=self.var, n=self.n)

    def cargar(self, e):
        self.media, self.var, self.n = e["media"], e["var"], e["n"]
