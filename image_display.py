from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass
from pathlib import Path
import random

import cv2
import numpy as np


@dataclass
class DifferenceArea:
    x: int
    y: int
    width: int
    height: int
    effect_name: str = "Not Applied"

    def is_overlapping(self, other: "DifferenceArea", gap: int = 12) -> bool:
        """Check whether this area is too close to another selected area."""
        return not (
            self.x + self.width + gap < other.x
            or other.x + other.width + gap < self.x
            or self.y + self.height + gap < other.y
            or other.y + other.height + gap < self.y
        )


class ImageEffect(ABC):
    """Base class for all image difference effects."""

    effect_name = "Image Effect"

    @abstractmethod
    def apply(self, image: np.ndarray, area: DifferenceArea, rng: random.Random) -> None:
        pass


class BlurEffect(ImageEffect):
    effect_name = "Blur"

    def apply(self, image: np.ndarray, area: DifferenceArea, rng: random.Random) -> None:
        selected_part = get_selected_area(image, area)
        kernel_size = rng.choice([5, 7, 9])

        blurred_part = cv2.GaussianBlur(selected_part, (kernel_size, kernel_size), 0)
        update_selected_area(image, area, blurred_part)


class BrightnessEffect(ImageEffect):
    effect_name = "Brightness Change"

    def apply(self, image: np.ndarray, area: DifferenceArea, rng: random.Random) -> None:
        selected_part = get_selected_area(image, area).astype(np.int16)
        brightness_value = rng.choice([-45, -35, 35, 45])

        changed_part = np.clip(selected_part + brightness_value, 0, 255).astype(np.uint8)
        update_selected_area(image, area, changed_part)


class ColorChangeEffect(ImageEffect):
    effect_name = "Color Change"

    def apply(self, image: np.ndarray, area: DifferenceArea, rng: random.Random) -> None:
        selected_part = get_selected_area(image, area)

        hsv_image = cv2.cvtColor(selected_part, cv2.COLOR_BGR2HSV)
        hue_change = rng.randint(18, 42)

        hsv_image[:, :, 0] = (hsv_image[:, :, 0].astype(np.int16) + hue_change) % 180

        changed_part = cv2.cvtColor(hsv_image.astype(np.uint8), cv2.COLOR_HSV2BGR)
        update_selected_area(image, area, changed_part)


class SaturationEffect(ImageEffect):
    effect_name = "Saturation Change"

    def apply(self, image: np.ndarray, area: DifferenceArea, rng: random.Random) -> None:
        selected_part = get_selected_area(image, area)

        hsv_image = cv2.cvtColor(selected_part, cv2.COLOR_BGR2HSV)
        saturation_change = rng.choice([-50, -35, 35, 50])

        hsv_image[:, :, 1] = np.clip(
            hsv_image[:, :, 1].astype(np.int16) + saturation_change,
            0,
            255
        )

        changed_part = cv2.cvtColor(hsv_image.astype(np.uint8), cv2.COLOR_HSV2BGR)
        update_selected_area(image, area, changed_part)


class NoiseEffect(ImageEffect):
    effect_name = "Noise"

    def apply(self, image: np.ndarray, area: DifferenceArea, rng: random.Random) -> None:
        selected_part = get_selected_area(image, area).astype(np.int16)

        noise_generator = np.random.default_rng(rng.randint(0, 999999))
        noise = noise_generator.normal(0, 18, selected_part.shape)

        noisy_part = np.clip(selected_part + noise, 0, 255).astype(np.uint8)
        update_selected_area(image, area, noisy_part)


@dataclass
class ImageDifferenceManager:
    original_image: np.ndarray | None = None
    edited_image: np.ndarray | None = None
    image_name: str = ""
    difference_areas: list[DifferenceArea] | None = None

    def load_image(self, image_path: str) -> None:
        """Load an image and automatically create a modified version."""
        image = cv2.imread(image_path, cv2.IMREAD_COLOR)

        if image is None:
            raise ValueError("Please select a valid JPG, PNG, or BMP image.")

        self.original_image = image
        self.edited_image, self.difference_areas = self.create_modified_image(image)
        self.image_name = Path(image_path).name

    def create_modified_image(self, image: np.ndarray) -> tuple[np.ndarray, list[DifferenceArea]]:
        """Create a copy of the image and apply random differences."""
        edited_copy = image.copy()
        rng = random.Random()

        effects: list[ImageEffect] = [
            BlurEffect(),
            BrightnessEffect(),
            ColorChangeEffect(),
            SaturationEffect(),
            NoiseEffect()
        ]

        areas = self.create_random_areas(edited_copy.shape, len(effects), rng)
        rng.shuffle(effects)

        for area, effect in zip(areas, effects):
            area.effect_name = effect.effect_name
            effect.apply(edited_copy, area, rng)

        return edited_copy, areas

    def create_random_areas(
        self,
        image_shape: tuple[int, ...],
        total_areas: int,
        rng: random.Random
    ) -> list[DifferenceArea]:
        """Create random non-overlapping areas for applying effects."""
        image_height, image_width = image_shape[:2]

        if image_width < 160 or image_height < 160:
            raise ValueError("The image must be at least 160 x 160 pixels.")

        selected_areas: list[DifferenceArea] = []
        attempts = 0

        while len(selected_areas) < total_areas and attempts < 1000:
            attempts += 1

            area_width = rng.randint(max(32, image_width // 12), max(45, image_width // 6))
            area_height = rng.randint(max(32, image_height // 12), max(45, image_height // 6))

            area_width = min(area_width, image_width - 24)
            area_height = min(area_height, image_height - 24)

            x_position = rng.randint(12, image_width - area_width - 12)
            y_position = rng.randint(12, image_height - area_height - 12)

            new_area = DifferenceArea(
                x=x_position,
                y=y_position,
                width=area_width,
                height=area_height
            )

            if all(not new_area.is_overlapping(area) for area in selected_areas):
                selected_areas.append(new_area)

        if len(selected_areas) != total_areas:
            raise ValueError("Could not create enough separate areas. Please use a larger image.")

        return selected_areas


def get_selected_area(image: np.ndarray, area: DifferenceArea) -> np.ndarray:
    """Return the selected rectangular part of the image."""
    return image[
        area.y: area.y + area.height,
        area.x: area.x + area.width
    ]


def update_selected_area(image: np.ndarray, area: DifferenceArea, new_pixels: np.ndarray) -> None:
    """Replace a selected part of the image with modified pixels."""
    image[
        area.y: area.y + area.height,
        area.x: area.x + area.width
    ] = new_pixels