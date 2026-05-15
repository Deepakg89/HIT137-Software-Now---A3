from __future__ import annotations

import tkinter as tk
from tkinter import filedialog, messagebox

import cv2
from PIL import Image, ImageTk

try:
    from .image_display import ImageDifferenceManager
except ImportError:
    from image_display import ImageDifferenceManager


class SpotDifferenceApp(tk.Tk):
    def __init__(self, image_state: ImageDifferenceManager | None = None) -> None:
        super().__init__()

        self.title("Spot the Difference")
        self.geometry("1180x760")
        self.minsize(920, 620)

        self.image_state = image_state or ImageDifferenceManager()

        self.original_image_preview: ImageTk.PhotoImage | None = None
        self.changed_image_preview: ImageTk.PhotoImage | None = None

        self.create_window_layout()
        self.show_status_message("Please load an image to start.")

    def create_window_layout(self) -> None:
        """Create the main user interface layout."""
        top_bar = tk.Frame(self, padx=14, pady=10)
        top_bar.pack(fill=tk.X)

        load_button = tk.Button(
            top_bar,
            text="Load Image",
            command=self.load_selected_image,
            width=14
        )
        load_button.pack(side=tk.LEFT)

        self.status_text = tk.StringVar()

        status_label = tk.Label(
            top_bar,
            textvariable=self.status_text,
            anchor="w",
            font=("Segoe UI", 11)
        )
        status_label.pack(side=tk.LEFT, padx=16, fill=tk.X, expand=True)

        image_frame = tk.Frame(self, padx=14, pady=10)
        image_frame.pack(fill=tk.BOTH, expand=True)

        image_frame.columnconfigure(0, weight=1)
        image_frame.columnconfigure(1, weight=1)
        image_frame.rowconfigure(1, weight=1)

        original_title = tk.Label(
            image_frame,
            text="Original Image",
            font=("Segoe UI", 12, "bold")
        )
        original_title.grid(row=0, column=0, sticky="w")

        changed_title = tk.Label(
            image_frame,
            text="Changed Image",
            font=("Segoe UI", 12, "bold")
        )
        changed_title.grid(row=0, column=1, sticky="w")

        self.original_canvas = self.create_image_canvas(image_frame)
        self.changed_canvas = self.create_image_canvas(image_frame)

        self.original_canvas.grid(row=1, column=0, sticky="nsew", padx=(0, 8), pady=(8, 0))
        self.changed_canvas.grid(row=1, column=1, sticky="nsew", padx=(8, 0), pady=(8, 0))

        self.original_canvas.bind("<Configure>", self.resize_images)
        self.changed_canvas.bind("<Configure>", self.resize_images)

    def create_image_canvas(self, parent: tk.Widget) -> tk.Canvas:
        """Create a canvas where an image will be displayed."""
        return tk.Canvas(
            parent,
            bg="#f4f4f4",
            highlightthickness=1,
            highlightbackground="#cccccc"
        )

    def load_selected_image(self) -> None:
        """Open file dialog and load the selected image."""
        image_path = filedialog.askopenfilename(
            title="Select an image",
            filetypes=[
                ("Image files", "*.jpg *.jpeg *.png *.bmp"),
                ("JPEG files", "*.jpg *.jpeg"),
                ("PNG files", "*.png"),
                ("Bitmap files", "*.bmp"),
            ],
        )

        if image_path == "":
            return

        try:
            self.image_state.load_image(image_path)
        except ValueError as error:
            messagebox.showerror("Image Loading Error", str(error))
            return

        file_name = self.image_state.image_name
        self.show_status_message(f"{file_name} loaded successfully. Five changes were added.")
        self.display_images()

    def show_status_message(self, message: str) -> None:
        """Update the message shown at the top of the window."""
        self.status_text.set(message)

    def resize_images(self, event: tk.Event | None = None) -> None:
        """Redraw images when the window or canvas size changes."""
        self.display_images()

    def display_images(self) -> None:
        """Display the original and changed images."""
        if self.image_state.original_image is None or self.image_state.edited_image is None:
            return

        self.original_image_preview = self.draw_image_on_canvas(
            self.original_canvas,
            self.image_state.original_image
        )

        self.changed_image_preview = self.draw_image_on_canvas(
            self.changed_canvas,
            self.image_state.edited_image
        )

    def draw_image_on_canvas(self, canvas: tk.Canvas, image_bgr) -> ImageTk.PhotoImage:
        """Resize an image properly and show it in the center of the canvas."""
        canvas_width = max(canvas.winfo_width(), 1)
        canvas_height = max(canvas.winfo_height(), 1)

        image_rgb = cv2.cvtColor(image_bgr, cv2.COLOR_BGR2RGB)
        pil_image = Image.fromarray(image_rgb)

        width_ratio = canvas_width / pil_image.width
        height_ratio = canvas_height / pil_image.height
        resize_ratio = min(width_ratio, height_ratio, 1.0)

        new_width = max(1, int(pil_image.width * resize_ratio))
        new_height = max(1, int(pil_image.height * resize_ratio))

        resized_image = pil_image.resize(
            (new_width, new_height),
            Image.Resampling.LANCZOS
        )

        preview_image = ImageTk.PhotoImage(resized_image)

        x_position = (canvas_width - new_width) // 2
        y_position = (canvas_height - new_height) // 2

        canvas.delete("all")
        canvas.create_image(x_position, y_position, image=preview_image, anchor=tk.NW)

        return preview_image


def main() -> None:
    app = SpotDifferenceApp()
    app.mainloop()


if __name__ == "__main__":
    main()
