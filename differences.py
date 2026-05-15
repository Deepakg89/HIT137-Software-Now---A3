import cv2
import numpy as np

class ImageAlteration:
    """
    Base class for image alterations. 
    Demonstrates encapsulation and provides a template for subclasses.
    """
    def __init__(self, name):
        self.name = name

    def apply(self, image, x, y, radius):
        """
        Template method to be overridden by subclasses.
        Demonstrates polymorphism.
        """
        pass

class ColorShift(ImageAlteration):
    """
    Shifts the color of a region.
    """
    def __init__(self):
        super().__init__("Color Shift")

    def apply(self, image, x, y, radius):
        roi = image[y-radius:y+radius, x-radius:x+radius]
        if roi.size == 0: return
        
        # Shift hue first, then add a light tint so black/white document
        # regions still show a visible colour-property change.
        hsv = cv2.cvtColor(roi, cv2.COLOR_BGR2HSV).astype(np.int16)
        hsv[:, :, 0] = (hsv[:, :, 0] + 30) % 180  # Shift hue
        hsv = np.clip(hsv, 0, 255).astype(np.uint8)
        shifted_roi = cv2.cvtColor(hsv, cv2.COLOR_HSV2BGR)
        tint = np.full_like(shifted_roi, (235, 245, 255))
        shifted_roi = cv2.addWeighted(shifted_roi, 0.82, tint, 0.18, 0)
        
        image[y-radius:y+radius, x-radius:x+radius] = shifted_roi

class BlurPatch(ImageAlteration):
    """
    Applies a blur effect to a region.
    """
    def __init__(self):
        super().__init__("Blur Patch")

    def apply(self, image, x, y, radius):
        roi = image[y-radius:y+radius, x-radius:x+radius]
        if roi.size == 0: return
        
        blurred_roi = cv2.GaussianBlur(roi, (15, 15), 0)
        image[y-radius:y+radius, x-radius:x+radius] = blurred_roi

class Pixelation(ImageAlteration):
    """
    Pixelates a small region.
    """
    def __init__(self):
        super().__init__("Pixelation")

    def apply(self, image, x, y, radius):
        roi = image[y-radius:y+radius, x-radius:x+radius]
        if roi.size == 0: return
        
        h, w = roi.shape[:2]
        # Resize to small and back to original
        temp = cv2.resize(roi, (w // 4, h // 4), interpolation=cv2.INTER_LINEAR)
        pixelated_roi = cv2.resize(temp, (w, h), interpolation=cv2.INTER_NEAREST)
        
        image[y-radius:y+radius, x-radius:x+radius] = pixelated_roi
