# 3D Bin Packing Solution with Plotting

This project solves a 3D bin packing problem using Python. The solution involves packing a set of boxes into multiple bins of different sizes. The solution includes the option to visualize the packing results both in a 3D plot using Matplotlib and a more interactive 3D plot using Plotly.

## Features

- 3D bin packing solution using custom optimization techniques.
- Two types of visualizations: a static 3D plot (Matplotlib) and an interactive 3D plot (Plotly).
- Detailed box information on hover in the interactive Plotly visualization, including box dimensions, weight, and source/destination.
- Ability to save the resulting packing solution to a JSON file.

## Requirements

To run this project, you'll need to install the following dependencies:

- Python 3.8 or higher
- `matplotlib` (for 3D plotting)
- `plotly` (for interactive 3D plotting)
- `numpy` (for numerical operations)
- `random` (for random selection of colors)
- `datetime` (for performance tracking)
- `json` (for saving the results)
- `matplotlib.colors` (for color management)

You can install the necessary dependencies using pip:

```bash
pip install matplotlib plotly numpy
