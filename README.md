# HIT137 Assignment 3 - Image Loading and Display

Tkinter desktop application section for image loading and display. It lets the user choose a JPG, PNG, or BMP image from disk, loads it with OpenCV, creates five random modified regions, and displays both images side by side.

## Features

- Load an image from disk using a file picker.
- Support common image formats: JPG, PNG, and BMP.
- Display the original image on the left.
- Display the modified image on the right with five random OpenCV alterations.
- Use non-overlapping regions for the five differences.
- Apply a professional mix of differences: blur, brightness, colour shift, saturation, and noise.
- Resize images to fit the available window space while preserving aspect ratio.
- Show a clear status message when an image is loaded or cannot be read.

## Run

```bash
python -m pip install -r requirements.txt
python app.py
```

## Main Classes

- `ImageDifferenceManager` loads images with OpenCV and creates five modified regions.
- `SpotDifferenceApp` builds the Tkinter GUI and displays both images side by side.
