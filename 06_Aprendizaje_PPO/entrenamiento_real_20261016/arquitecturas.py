"""Arquitecturas de red para la ablación PPO (16-dic-2026).

Cada arquitectura es una lista de capas ocultas (neuronas, activación). Se aplica igual al actor y al crítico,
cada uno con su propia red. La capa de salida no cambia: el actor da las 12 correcciones (media de la gaussiana
de PPO, que luego se recorta a ±0,08 rad) y el crítico un valor.

    base  64 tanh → 64 tanh                       (la red de las políticas de la tesis, la de Stable-Baselines3)
    a1    128 tanh → 64 tanh → 32 tanh            (piramidal, todo tanh)
    a3    64 relu → 64 relu                       (la base con ReLU en lugar de tanh)
    a4    128 relu → 64 tanh                      (ancha con ReLU y cierre tanh)
    a5    128 relu → 64 relu → 32 tanh            (piramidal con ReLU y cierre tanh)

La clase vive en este módulo, y no en entrenar_ppo_real.py, para que las políticas guardadas se puedan cargar desde
cualquier programa (PPO.load busca la clase por su módulo).
"""
from torch import nn
from stable_baselines3.common.policies import ActorCriticPolicy

ARQUITECTURAS = {
    "base": [(64, "tanh"), (64, "tanh")],
    "a1": [(128, "tanh"), (64, "tanh"), (32, "tanh")],
    "a3": [(64, "relu"), (64, "relu")],
    "a4": [(128, "relu"), (64, "tanh")],
    "a5": [(128, "relu"), (64, "relu"), (32, "tanh")],
}
ACTIVACIONES = {"tanh": nn.Tanh, "relu": nn.ReLU}


def describir(nombre):
    return " → ".join(f"{n} {act}" for n, act in ARQUITECTURAS[nombre])


def _red(entradas, capas):
    modulos = []
    for n, act in capas:
        modulos += [nn.Linear(entradas, n), ACTIVACIONES[act]()]
        entradas = n
    return nn.Sequential(*modulos), entradas


class ExtractorMixto(nn.Module):
    """Igual que MlpExtractor de SB3 (actor y crítico separados), pero con una activación por capa."""

    def __init__(self, entradas, capas):
        super().__init__()
        self.policy_net, self.latent_dim_pi = _red(entradas, capas)
        self.value_net, self.latent_dim_vf = _red(entradas, capas)

    def forward(self, x):
        return self.policy_net(x), self.value_net(x)

    def forward_actor(self, x):
        return self.policy_net(x)

    def forward_critic(self, x):
        return self.value_net(x)


class PoliticaArquitectura(ActorCriticPolicy):
    def __init__(self, *args, arquitectura="base", **kwargs):
        self.arquitectura = arquitectura
        super().__init__(*args, **kwargs)

    def _build_mlp_extractor(self):
        self.mlp_extractor = ExtractorMixto(self.features_dim, ARQUITECTURAS[self.arquitectura])

    def _get_constructor_parameters(self):
        datos = super()._get_constructor_parameters()
        datos["arquitectura"] = self.arquitectura
        return datos
