import cv2
import random
from differences import ColorShift, BlurPatch, Pixelation

class DifferenceRegion:
    """
    Represents a single difference on the image.
    """
    def __init__(self, x, y, radius, alteration_type):
        self.x = x
        self.y = y
        self.radius = radius
        self.alteration_type = alteration_type
        self.found = False

    def is_hit(self, click_x, click_y):
        """Checks if a click is within the difference region."""
        distance = ((self.x - click_x)**2 + (self.y - click_y)**2)**0.5
        return distance <= self.radius * 1.5 # Allow some proximity leeway

class ImageProcessor:
    """
    Handles image loading, cloning, and programmatic alterations.
    """
    def __init__(self):
        self.original_image = None
        self.modified_image = None
        self.differences = []
        self.alterations = [ColorShift(), BlurPatch(), Pixelation()]
        self.last_error = ""

    def load_and_prepare(self, file_path):
        """
        Loads an image and generates 5 random differences.
        """
        self.last_error = ""
        img = cv2.imread(file_path)
        if img is None:
            self.last_error = "Could not load image. Please choose a JPG, PNG, or BMP file."
            return False

        # Resize if too large for standard screens
        max_h, max_w = 600, 800
        h, w = img.shape[:2]
        scaling = min(max_h / h, max_w / w, 1.0)
        if scaling < 1.0:
            img = cv2.resize(img, (int(w * scaling), int(h * scaling)))

        self.original_image = img
        self.modified_image = img.copy()
        self.differences = []

        h, w = self.modified_image.shape[:2]
        radius = self._choose_radius(w, h)
        if radius is None:
            self.last_error = "Image is too small. Please choose a larger image."
            return False
        
        points = self._generate_difference_points(self.original_image, radius, 5)
        if len(points) != 5:
            self.last_error = "Could not place 5 non-overlapping differences. Please choose a larger image."
            return False

        for x, y in points:
            alt = random.choice(self.alterations)
            alt.apply(self.modified_image, x, y, radius)
            self.differences.append(DifferenceRegion(x, y, radius, alt.name))

        return True

    def _choose_radius(self, width, height):
        shortest_side = min(width, height)
        if shortest_side < 80:
            return None
        return max(10, min(25, shortest_side // 10))

    def _generate_difference_points(self, image, radius, count):
        """
        Chooses detailed regions so generated differences are actually
        visible. Blank document/background areas are skipped whenever possible.
        """
        height, width = image.shape[:2]
        candidates = self._find_detailed_candidates(image, radius)
        points = self._choose_non_overlapping_points(candidates, radius, count)

        if len(points) < count:
            fallback_candidates = self._build_fallback_candidates(width, height, radius)
            points.extend(
                self._choose_non_overlapping_points(
                    fallback_candidates,
                    radius,
                    count - len(points),
                    existing_points=points
                )
            )

        return points

    def _find_detailed_candidates(self, image, radius):
        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)
        edges = cv2.Canny(gray, 50, 150)
        step = max(radius, 12)
        candidates = []

        for y in range(radius, gray.shape[0] - radius, step):
            for x in range(radius, gray.shape[1] - radius, step):
                roi = gray[y-radius:y+radius, x-radius:x+radius]
                edge_roi = edges[y-radius:y+radius, x-radius:x+radius]
                score = self._region_detail_score(roi, edge_roi)
                if score >= 18:
                    candidates.append((score + random.random() * 4, x, y))

        candidates.sort(reverse=True)
        return [(x, y) for _, x, y in candidates]

    def _region_detail_score(self, roi, edge_roi):
        ink_ratio = (roi < 245).sum() / roi.size
        edge_ratio = (edge_roi > 0).sum() / edge_roi.size
        return roi.std() + ink_ratio * 120 + edge_ratio * 80

    def _choose_non_overlapping_points(self, candidates, radius, count, existing_points=None):
        points = list(existing_points or [])
        chosen = []

        for x, y in candidates:
            if len(chosen) == count:
                break

            if not self._overlaps_existing_point(x, y, radius, points):
                points.append((x, y))
                chosen.append((x, y))

        return chosen

    def _build_fallback_candidates(self, width, height, radius):
        columns = 3
        rows = 2
        cell_width = width / columns
        cell_height = height / rows
        candidates = []

        for row in range(rows):
            for column in range(columns):
                min_x = int(column * cell_width + radius)
                max_x = int((column + 1) * cell_width - radius)
                min_y = int(row * cell_height + radius)
                max_y = int((row + 1) * cell_height - radius)

                if min_x <= max_x and min_y <= max_y:
                    candidates.append((random.randint(min_x, max_x), random.randint(min_y, max_y)))

        random.shuffle(candidates)
        return candidates

    def _overlaps_existing_point(self, x, y, radius, points):
        minimum_distance = radius * 3
        for existing_x, existing_y in points:
            distance = ((x - existing_x) ** 2 + (y - existing_y) ** 2) ** 0.5
            if distance < minimum_distance:
                return True
        return False

    def get_display_images(self):
        """Returns images converted for Tkinter usage (BGR to RGB)."""
        orig_rgb = cv2.cvtColor(self.original_image, cv2.COLOR_BGR2RGB)
        mod_rgb = cv2.cvtColor(self.modified_image, cv2.COLOR_BGR2RGB)
        return orig_rgb, mod_rgb

    def mark_difference(self, image, diff, color=(0, 0, 255)):
        """Draws a circle around a difference region."""
        # color is (B, G, R) in OpenCV
        cv2.circle(image, (diff.x, diff.y), diff.radius + 5, color, 2)
