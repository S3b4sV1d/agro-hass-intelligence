"""Definición compartida de arquitecturas y preprocesamiento para visión."""

from __future__ import annotations

import torch.nn as nn
from torchvision import models, transforms

INPUT_SIZE = 224
IMAGENET_MEAN = (0.485, 0.456, 0.406)
IMAGENET_STD = (0.229, 0.224, 0.225)


def get_eval_transform() -> transforms.Compose:
    """Transformación determinista para validación, test e inferencia."""
    return transforms.Compose(
        [
            transforms.Resize((INPUT_SIZE, INPUT_SIZE)),
            transforms.ToTensor(),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )


def get_train_transform() -> transforms.Compose:
    """Aumentos moderados para entrenamiento sin deformar lesiones foliares."""
    return transforms.Compose(
        [
            transforms.RandomHorizontalFlip(p=0.5),
            transforms.RandomVerticalFlip(p=0.3),
            transforms.RandomRotation(degrees=15),
            transforms.ColorJitter(brightness=0.15, contrast=0.15, saturation=0.1),
            transforms.Normalize(mean=IMAGENET_MEAN, std=IMAGENET_STD),
        ]
    )


def build_classifier(
    arch: str,
    num_classes: int = 2,
    dropout: float = 0.2,
    pretrained: bool = True,
    unfreeze_blocks: int = 2,
) -> nn.Module:
    """Construye MobileNetV3 o EfficientNet-B0 con cabeza binaria y congelamiento selectivo."""
    if arch == "mobilenet_v3_large":
        weights = models.MobileNet_V3_Large_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.mobilenet_v3_large(weights=weights)
        in_features = model.classifier[0].in_features
        hidden = model.classifier[0].out_features
        model.classifier = nn.Sequential(
            nn.Linear(in_features, hidden),
            nn.Hardswish(inplace=True),
            nn.Dropout(p=dropout, inplace=True),
            nn.Linear(hidden, num_classes),
        )
    elif arch == "mobilenet_v3_small":
        weights = models.MobileNet_V3_Small_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.mobilenet_v3_small(weights=weights)
        in_features = model.classifier[0].in_features
        hidden = model.classifier[0].out_features
        model.classifier = nn.Sequential(
            nn.Linear(in_features, hidden),
            nn.Hardswish(inplace=True),
            nn.Dropout(p=dropout, inplace=True),
            nn.Linear(hidden, num_classes),
        )
    elif arch == "efficientnet_b0":
        weights = models.EfficientNet_B0_Weights.IMAGENET1K_V1 if pretrained else None
        model = models.efficientnet_b0(weights=weights)
        in_features = model.classifier[1].in_features
        model.classifier = nn.Sequential(
            nn.Dropout(p=dropout, inplace=True),
            nn.Linear(in_features, num_classes),
        )
    else:
        raise ValueError(f"Arquitectura no soportada: {arch}")

    if pretrained:
        for param in model.features.parameters():
            param.requires_grad = False
        if unfreeze_blocks > 0:
            for block in list(model.features.children())[-unfreeze_blocks:]:
                for param in block.parameters():
                    param.requires_grad = True

    return model
