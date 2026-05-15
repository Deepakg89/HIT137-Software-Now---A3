import tkinter as tk
from tkinter import filedialog, messagebox
from PIL import Image, ImageTk
from logic import ImageProcessor

class SpotDifferenceApp:
    """
    Main Application class managing the GUI and user interaction.
    """
    def __init__(self, root):
        self.root = root
        self.root.title("Spot the Difference - HIT137 Group Assignment 3")
        self.root.geometry("1200x800")
        
        self.processor = ImageProcessor()
        self.total_score = 0
        self.mistakes = 0
        self.max_mistakes = 3
        self.game_over = False
        self.display_width = 0
        self.display_height = 0
        self.rendered_width = 0
        self.rendered_height = 0
        self.display_scale = 1.0
        self.last_render_area = None
        
        self._setup_ui()

    def _setup_ui(self):
        # Header Panel
        self.header = tk.Frame(self.root, pady=10)
        self.header.pack(fill=tk.X)
        
        self.load_btn = tk.Button(self.header, text="Load Image", command=self.load_image, font=("Arial", 12))
        self.load_btn.pack(side=tk.LEFT, padx=20)
        
        self.reveal_btn = tk.Button(self.header, text="Reveal All", command=self.reveal_all, state=tk.DISABLED, font=("Arial", 12))
        self.reveal_btn.pack(side=tk.LEFT, padx=10)
        
        self.stats_label = tk.Label(self.header, text="Remaining: 0 | Mistakes: 0 | Total Score: 0", font=("Arial", 14, "bold"))
        self.stats_label.pack(side=tk.RIGHT, padx=20)
        
        # Image Display Area
        self.display_area = tk.Frame(self.root)
        self.display_area.pack(expand=True, fill=tk.BOTH)
        
        self.left_panel = tk.Label(self.display_area, text="Original")
        self.left_panel.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
        
        self.right_panel = tk.Label(self.display_area, text="Modified")
        self.right_panel.pack(side=tk.LEFT, expand=True, fill=tk.BOTH)
        self.right_panel.bind("<Button-1>", self.handle_click)
        self.display_area.bind("<Configure>", self._handle_display_resize)

    def load_image(self):
        file_path = filedialog.askopenfilename(
            filetypes=[("Image files", "*.jpg *.jpeg *.png *.bmp")]
        )
        if not file_path:
            return
            
        if self.processor.load_and_prepare(file_path):
            self.mistakes = 0
            self.game_over = False
            self.reveal_btn.config(state=tk.NORMAL)
            self.root.update_idletasks()
            self.last_render_area = None
            self._update_display()
            self._update_stats()
        else:
            messagebox.showerror("Error", self.processor.last_error or "Could not load image.")

    def _update_display(self):
        orig_rgb, mod_rgb = self.processor.get_display_images()
        self.display_height, self.display_width = mod_rgb.shape[:2]

        panel_width, panel_height = self._get_available_panel_size()
        scale = min(panel_width / self.display_width, panel_height / self.display_height, 1.0)
        self.display_scale = max(scale, 0.01)
        self.rendered_width = max(1, int(self.display_width * self.display_scale))
        self.rendered_height = max(1, int(self.display_height * self.display_scale))
        
        orig_image = Image.fromarray(orig_rgb).resize((self.rendered_width, self.rendered_height), Image.Resampling.LANCZOS)
        mod_image = Image.fromarray(mod_rgb).resize((self.rendered_width, self.rendered_height), Image.Resampling.LANCZOS)
        self.tk_orig = ImageTk.PhotoImage(orig_image)
        self.tk_mod = ImageTk.PhotoImage(mod_image)
        
        self.left_panel.config(image=self.tk_orig, text="")
        self.right_panel.config(image=self.tk_mod, text="")

    def _get_available_panel_size(self):
        panel_width = self.display_area.winfo_width() // 2
        panel_height = self.display_area.winfo_height()

        if panel_width <= 1 or panel_height <= 1:
            panel_width = self.root.winfo_width() // 2
            panel_height = max(self.root.winfo_height() - self.header.winfo_height(), 1)

        return max(panel_width - 12, 1), max(panel_height - 12, 1)

    def _handle_display_resize(self, event):
        if self.processor.original_image is None:
            return

        render_area = (event.width // 2, event.height)
        if render_area == self.last_render_area:
            return

        self.last_render_area = render_area
        self._update_display()

    def _update_stats(self):
        remaining = sum(1 for d in self.processor.differences if not d.found)
        text = f"Remaining: {remaining} | Mistakes: {self.mistakes} | Total Score: {self.total_score}"
        self.stats_label.config(text=text)

    def handle_click(self, event):
        if self.game_over:
            return
        
        if not self.processor.differences or self.mistakes >= self.max_mistakes:
            return
            
        click_position = self._get_image_click_position(event)
        if click_position is None:
            return

        click_x, click_y = click_position
        found_any = False
        
        for diff in self.processor.differences:
            if not diff.found and diff.is_hit(click_x, click_y):
                diff.found = True
                found_any = True
                self.total_score += 1
                
                # Mark on both images
                self.processor.mark_difference(self.processor.original_image, diff, (0, 0, 255))
                self.processor.mark_difference(self.processor.modified_image, diff, (0, 0, 255))
                break
        
        if not found_any:
            self.mistakes += 1
            if self.mistakes >= self.max_mistakes:
                self.game_over = True
                self.reveal_btn.config(state=tk.DISABLED)
                found_count = sum(1 for d in self.processor.differences if d.found)
                self._reveal_unfound_differences()
                messagebox.showwarning(
                    "Game Over",
                    f"Too many mistakes! You found {found_count} of 5 differences. The remaining differences are shown in blue."
                )
        
        self._update_display()
        self._update_stats()
        
        # Check if all found
        remaining = sum(1 for d in self.processor.differences if not d.found)
        if found_any and remaining == 0:
            self.game_over = True
            self.reveal_btn.config(state=tk.DISABLED)
            messagebox.showinfo("Success", "Congratulations! You found all 5 differences!")

    def _get_image_click_position(self, event):
        image_x_offset = max((self.right_panel.winfo_width() - self.rendered_width) // 2, 0)
        image_y_offset = max((self.right_panel.winfo_height() - self.rendered_height) // 2, 0)
        rendered_x = event.x - image_x_offset
        rendered_y = event.y - image_y_offset

        if not (0 <= rendered_x < self.rendered_width and 0 <= rendered_y < self.rendered_height):
            return None

        click_x = int(rendered_x / self.display_scale)
        click_y = int(rendered_y / self.display_scale)
        return click_x, click_y

    def reveal_all(self):
        if not self.processor.differences:
            return
        
        self._reveal_unfound_differences()
        self.game_over = True
        self.reveal_btn.config(state=tk.DISABLED)
        self._update_display()
        self._update_stats()
        messagebox.showinfo("Game Ended", "All remaining differences have been revealed. Upload a new image to play again.")

    def _reveal_unfound_differences(self):
        for diff in self.processor.differences:
            if not diff.found:
                diff.found = True
                self.processor.mark_difference(self.processor.original_image, diff, (255, 0, 0))
                self.processor.mark_difference(self.processor.modified_image, diff, (255, 0, 0))



if __name__ == "__main__":
    root = tk.Tk()
    app = SpotDifferenceApp(root)
    root.mainloop()
